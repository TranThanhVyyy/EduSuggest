"""Owner-scoped Course Similarity (TF-IDF + Cosine) targeted tests — TC01 through TC14.

Strictly runs ONLY against EduSuggest_phase4_test (refuses to run on production EduSuggest).
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
import io
import os
import uuid

from fastapi.testclient import TestClient
import openpyxl
import pytest
from sqlalchemy import create_engine, delete, select, text
from sqlalchemy.orm import sessionmaker

from config.config import get_settings
from config.database import get_db
from main import app
from models import (
    BaiHoc,
    ChuyenGia,
    DanhMuc,
    KhoaHoc,
    NguoiDung,
    NhaCungCapKhoaHoc,
    PhanCongKiemDuyet,
    VaiTro,
)
from service import course_similarity_service, recommendation_service
from utils.security import create_access_token, hash_password


def _phase4_test_url() -> str:
    raw = os.environ.get("PHASE4_TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not raw:
        raw = get_settings().database_url.get_secret_value()
    if raw.endswith("/EduSuggest"):
        raw = raw.rsplit("/", 1)[0] + "/EduSuggest_phase4_test"
    if not raw.endswith("/EduSuggest_phase4_test"):
        pytest.skip("Owner-scoped similarity tests require EduSuggest_phase4_test database.")
    return raw


@pytest.fixture(scope="module")
def pg_engine():
    url = _phase4_test_url()
    engine = create_engine(url, pool_pre_ping=True, pool_size=8, max_overflow=8)
    with engine.connect() as conn:
        db_name = conn.execute(text("SELECT current_database()")).scalar_one()
        assert db_name == "EduSuggest_phase4_test", f"Refusing to run on {db_name}"
        rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert rev == "b4c5d6e7f8a9", f"Unexpected revision {rev}"
    yield engine
    engine.dispose()


@pytest.fixture()
def session_factory(pg_engine):
    return sessionmaker(bind=pg_engine, autocommit=False, autoflush=False)


def _make_xlsx_bytes(
    *,
    title: str,
    category_id: int,
    description: str,
    objectives: str = "",
    outcomes: str = "",
    lessons: list[tuple[str, str]] | None = None,
) -> bytes:
    wb = openpyxl.Workbook()
    ws_kh = wb.active
    ws_kh.title = "KhoaHoc"
    ws_kh.append([
        "tieuDe", "maDanhMuc", "moTa", "gia", "trinhDo",
        "thoiLuong", "mucTieu", "doiTuong", "kienThucTienQuyet", "ketQuaDatDuoc",
    ])
    ws_kh.append([
        title, category_id, description, 0, "BEGINNER", 120,
        objectives, "Sinh viên CNTT", "", outcomes,
    ])
    ws_bh = wb.create_sheet("BaiHoc")
    ws_bh.append(["maThamChieuBaiHoc", "thuTu", "tieuDe", "noiDung", "loaiNoiDung"])
    for idx, (lt, lc) in enumerate(lessons or [], start=1):
        ws_bh.append([f"BH{idx:02d}", idx, lt, lc, "MIXED"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.fixture()
def sim_env(session_factory):
    """Create isolated providers, experts, learner, courses and clean up strictly afterward."""
    tag = uuid.uuid4().hex[:8]
    created_user_ids: list[int] = []
    created_provider_ids: list[int] = []
    created_expert_ids: list[int] = []
    created_course_ids: list[int] = []
    created_assignment_ids: list[int] = []

    course_similarity_service.invalidate_similarity_cache()

    db = session_factory()
    try:
        roles = {r.tenVaiTro: r.maVaiTro for r in db.scalars(select(VaiTro)).all()}
        cat = db.scalars(select(DanhMuc).order_by(DanhMuc.maDanhMuc.asc())).first()
        assert cat is not None
        now = datetime.now(UTC).replace(tzinfo=None)
        pw = hash_password("TestPass123!")

        def make_user(role_name: str, suffix: str) -> NguoiDung:
            u = NguoiDung(
                maVaiTro=roles[role_name],
                hoTen=f"Sim Test {suffix}",
                email=f"sim_{suffix}_{tag}@example.test",
                matKhau=pw,
                tenTaiKhoan=f"sim_{suffix}_{tag}",
                trangThai="ACTIVE",
            )
            db.add(u)
            db.flush()
            created_user_ids.append(int(u.maNguoiDung))
            return u

        def make_provider(suffix: str) -> tuple[NguoiDung, NhaCungCapKhoaHoc]:
            from models import NhaCungCapDanhMuc

            u = make_user("PROVIDER", suffix)
            p = NhaCungCapKhoaHoc(
                maNguoiDung=u.maNguoiDung,
                tieuSu=f"Provider fixture {suffix} {tag}",
                chuyenMon="CNTT",
            )
            db.add(p)
            db.flush()
            db.add(
                NhaCungCapDanhMuc(
                    maNhaCungCap=p.maNhaCungCap,
                    maDanhMuc=cat.maDanhMuc,
                    trangThai="ACTIVE",
                    ngayCapQuyen=now,
                )
            )
            db.flush()
            created_provider_ids.append(int(p.maNhaCungCap))
            return u, p

        def make_expert(suffix: str) -> tuple[NguoiDung, ChuyenGia]:
            u = make_user("EXPERT", suffix)
            cg = ChuyenGia(
                maNguoiDung=u.maNguoiDung,
                chuyenMon="CNTT",
                tieuSu=f"Expert fixture {suffix}",
                soNamKinhNghiem=5,
                trangThaiHoSo="VERIFIED",
            )
            db.add(cg)
            db.flush()
            created_expert_ids.append(int(cg.maChuyenGia))
            return u, cg

        def make_course(
            provider: NhaCungCapKhoaHoc,
            *,
            title: str,
            description: str,
            objectives: str = "",
            outcomes: str = "",
            review_status: str | None = "APPROVED",
            visibility: str = "VISIBLE",
            lessons: list[tuple[str, str]] | None = None,
        ) -> KhoaHoc:
            c = KhoaHoc(
                maNhaCungCap=provider.maNhaCungCap,
                maDanhMuc=cat.maDanhMuc,
                tieuDe=title,
                moTa=description,
                mucTieu=objectives or None,
                ketQuaDatDuoc=outcomes or None,
                gia=Decimal("0"),
                trinhDo="BEGINNER",
                thoiLuong=180,
                trangThaiDuyet=review_status,
                trangThaiHienThi=visibility,
                ngayTao=now,
                ngayCapNhat=now,
            )
            db.add(c)
            db.flush()
            created_course_ids.append(int(c.maKhoaHoc))
            for idx, (lt, lc) in enumerate(lessons or [], start=1):
                bh = BaiHoc(
                    maKhoaHoc=c.maKhoaHoc,
                    tieuDe=lt,
                    noiDung=lc,
                    thuTu=idx,
                    loaiNoiDung="TEXT",
                    ngayTao=now,
                )
                db.add(bh)
            db.flush()
            return c

        def assign_expert(expert: ChuyenGia, course: KhoaHoc) -> PhanCongKiemDuyet:
            pc = PhanCongKiemDuyet(
                maChuyenGia=expert.maChuyenGia,
                maKhoaHoc=course.maKhoaHoc,
                maDanhMuc=cat.maDanhMuc,
                soVongKiemDuyet=1,
                phuongThucPhanCong="AUTO",
                trangThai="ASSIGNED",
                ngayPhanCong=now,
                hanTiepNhan=now + timedelta(hours=24),
                hanKiemDuyet=now + timedelta(hours=72),
                ngayCapNhat=now,
            )
            db.add(pc)
            db.flush()
            created_assignment_ids.append(int(pc.maPhanCong))
            return pc

        def token_for(user: NguoiDung, role_name: str) -> dict[str, str]:
            tok = create_access_token(
                user_id=int(user.maNguoiDung),
                password_hash=user.matKhau,
            ).encoded
            return {"Authorization": f"Bearer {tok}"}

        def override_get_db():
            s = session_factory()
            try:
                yield s
            finally:
                s.close()

        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)

        yield {
            "db": db,
            "client": client,
            "cat_id": int(cat.maDanhMuc),
            "make_user": make_user,
            "make_provider": make_provider,
            "make_expert": make_expert,
            "make_course": make_course,
            "assign_expert": assign_expert,
            "token_for": token_for,
            "created_course_ids": created_course_ids,
        }
    finally:
        app.dependency_overrides.pop(get_db, None)
        db.rollback()
        try:
            # Also clean up any courses created via API during the test
            if created_provider_ids:
                extra_cids = [
                    int(r[0])
                    for r in db.execute(
                        select(KhoaHoc.maKhoaHoc).where(
                            KhoaHoc.maNhaCungCap.in_(created_provider_ids)
                        )
                    ).all()
                ]
                for cid in extra_cids:
                    if cid not in created_course_ids:
                        created_course_ids.append(cid)

            if created_assignment_ids:
                db.execute(
                    delete(PhanCongKiemDuyet).where(
                        PhanCongKiemDuyet.maPhanCong.in_(created_assignment_ids)
                    )
                )
            if created_course_ids:
                db.execute(delete(BaiHoc).where(BaiHoc.maKhoaHoc.in_(created_course_ids)))
                db.execute(delete(KhoaHoc).where(KhoaHoc.maKhoaHoc.in_(created_course_ids)))
            if created_expert_ids:
                db.execute(delete(ChuyenGia).where(ChuyenGia.maChuyenGia.in_(created_expert_ids)))
            if created_provider_ids:
                db.execute(
                    delete(NhaCungCapKhoaHoc).where(
                        NhaCungCapKhoaHoc.maNhaCungCap.in_(created_provider_ids)
                    )
                )
            if created_user_ids:
                db.execute(delete(NguoiDung).where(NguoiDung.maNguoiDung.in_(created_user_ids)))
            db.commit()
        finally:
            course_similarity_service.invalidate_similarity_cache()
            db.close()


_K8S_TITLE = "Triển khai Kubernetes và Docker Swarm cho Microservices"
_K8S_DESC = "Hướng dẫn chi tiết đóng gói container Docker, cấu hình Pod, Deployment, Service và Helm Chart trên Kubernetes."
_K8S_LESSONS = [
    ("Kiến trúc Kubernetes Cluster và Pod", "Tìm hiểu kube-apiserver, etcd, scheduler, kubelet và cấu hình Pod YAML."),
    ("Triển khai Helm Chart và Ingress Controller", "Đóng gói ứng dụng microservices bằng Helm, cấu hình TLS Ingress và autoscaling HPA."),
]


def test_tc01_own_duplicate_detected(sim_env):
    """TC01: Provider A creates a course similar to A's own existing course -> high similarity detected."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc01_a")
    c_a = sim_env["make_course"](
        prov_a,
        title=_K8S_TITLE,
        description=_K8S_DESC,
        lessons=_K8S_LESSONS,
    )
    db.commit()

    resp = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={
            "tieuDe": _K8S_TITLE,
            "moTa": _K8S_DESC,
            "baiHocs": [{"tieuDe": t, "noiDung": c} for t, c in _K8S_LESSONS],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["scope"] == "OWNER_ONLY"
    assert data["ownerProviderId"] == prov_a.maNhaCungCap
    assert data["warningLevel"] in ("HIGH", "DUPLICATE_REVIEW")
    assert data["maxScore"] >= 0.90
    assert any(m["maKhoaHoc"] == c_a.maKhoaHoc for m in data["matches"])
    assert data["hiddenSimilarCount"] == 0
    assert "đã tạo" in data["warningMessage"]


def test_tc02_other_provider_identical_course_excluded(sim_env):
    """TC02: Provider A creates a course identical to Provider B's course -> B's course never appears."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc02_a")
    _user_b, prov_b = sim_env["make_provider"]("tc02_b")

    # A has an unrelated course; B has the exact identical K8s course
    sim_env["make_course"](
        prov_a,
        title="Thiết kế giao diện Figma và Prototyping",
        description="Thiết kế wireframe, design token, auto-layout và component trong Figma.",
    )
    c_b = sim_env["make_course"](
        prov_b,
        title=_K8S_TITLE,
        description=_K8S_DESC,
        lessons=_K8S_LESSONS,
    )
    db.commit()

    resp = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={
            "tieuDe": _K8S_TITLE,
            "moTa": _K8S_DESC,
            "baiHocs": [{"tieuDe": t, "noiDung": c} for t, c in _K8S_LESSONS],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["evaluatedCorpusSize"] == 1
    assert all(m["maKhoaHoc"] != c_b.maKhoaHoc for m in data["matches"])
    assert data["hiddenSimilarCount"] == 0
    assert data["hasHiddenSimilar"] is False
    assert data["warningLevel"] == "NONE"


def test_tc03_editing_course_excludes_self(sim_env):
    """TC03: Provider A edits an existing course -> self course is excluded from matches."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc03_a")
    c1 = sim_env["make_course"](prov_a, title=_K8S_TITLE, description=_K8S_DESC, lessons=_K8S_LESSONS)
    sim_env["make_course"](
        prov_a,
        title="Kế toán quản trị và phân tích báo cáo tài chính",
        description="Phân tích bảng cân đối kế toán, lưu chuyển tiền tệ và chỉ số tài chính doanh nghiệp.",
    )
    db.commit()

    resp = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={
            "maKhoaHoc": c1.maKhoaHoc,
            "tieuDe": _K8S_TITLE,
            "moTa": _K8S_DESC,
            "baiHocs": [{"tieuDe": t, "noiDung": c} for t, c in _K8S_LESSONS],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["comparedCourseCount"] == 1
    assert all(m["maKhoaHoc"] != c1.maKhoaHoc for m in data["matches"])
    assert data["warningLevel"] == "NONE"


def test_tc04_single_course_editing_shows_no_comparable(sim_env):
    """TC04: Provider with only 1 course editing it -> shows no other courses to compare."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc04_a")
    c1 = sim_env["make_course"](prov_a, title=_K8S_TITLE, description=_K8S_DESC)
    db.commit()

    resp = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={"maKhoaHoc": c1.maKhoaHoc, "tieuDe": _K8S_TITLE, "moTa": _K8S_DESC},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["hasComparableCourses"] is False
    assert data["comparedCourseCount"] == 0
    assert data["matches"] == []
    assert data["warningMessage"] == "Bạn chưa có khóa học khác để đối chiếu nội dung."


def test_tc05_provider_with_zero_courses_no_error(sim_env):
    """TC05: Provider with 0 courses creating a new course -> empty comparison, no error."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, _prov_a = sim_env["make_provider"]("tc05_a")
    db.commit()

    resp = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={"tieuDe": _K8S_TITLE, "moTa": _K8S_DESC},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["hasComparableCourses"] is False
    assert data["comparedCourseCount"] == 0
    assert data["matches"] == []
    assert data["warningMessage"] == "Bạn chưa có khóa học khác để đối chiếu nội dung."


def test_tc06_draft_own_course_included(sim_env):
    """TC06: Own DRAFT course is included in comparison scope."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc06_a")
    c_draft = sim_env["make_course"](
        prov_a,
        title=_K8S_TITLE,
        description=_K8S_DESC,
        review_status="DRAFT",
        visibility="HIDDEN",
    )
    db.commit()

    resp = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={"tieuDe": _K8S_TITLE, "moTa": _K8S_DESC},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert any(m["maKhoaHoc"] == c_draft.maKhoaHoc for m in data["matches"])
    assert data["warningLevel"] in ("HIGH", "DUPLICATE_REVIEW")


def test_tc07_hidden_and_rejected_own_courses_included(sim_env):
    """TC07: Own HIDDEN and REJECTED courses are still detected."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc07_a")
    c_hidden = sim_env["make_course"](
        prov_a,
        title=_K8S_TITLE,
        description=_K8S_DESC,
        review_status="APPROVED",
        visibility="HIDDEN",
    )
    c_rejected = sim_env["make_course"](
        prov_a,
        title=_K8S_TITLE + " nâng cao",
        description=_K8S_DESC,
        review_status="REJECTED",
        visibility="HIDDEN",
    )
    db.commit()

    resp = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={"tieuDe": _K8S_TITLE, "moTa": _K8S_DESC},
    )
    assert resp.status_code == 200
    matched_ids = {m["maKhoaHoc"] for m in resp.json()["matches"]}
    assert c_hidden.maKhoaHoc in matched_ids
    assert c_rejected.maKhoaHoc in matched_ids


def test_tc08_idor_other_provider_course_rejected(sim_env):
    """TC08: Provider A passing Provider B's maKhoaHoc is rejected (403/404); extra providerId forbidden (422)."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, _prov_a = sim_env["make_provider"]("tc08_a")
    _user_b, prov_b = sim_env["make_provider"]("tc08_b")
    c_b = sim_env["make_course"](prov_b, title=_K8S_TITLE, description=_K8S_DESC)
    db.commit()

    resp = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={"maKhoaHoc": c_b.maKhoaHoc, "tieuDe": _K8S_TITLE, "moTa": _K8S_DESC},
    )
    assert resp.status_code in (403, 404)

    resp_extra = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={"maNhaCungCap": prov_b.maNhaCungCap, "tieuDe": _K8S_TITLE},
    )
    assert resp_extra.status_code == 422


def test_tc09_expert_sees_only_owner_scope_and_enforces_assignment(sim_env):
    """TC09: Assigned Expert sees similarity strictly within course owner's catalog; unassigned Expert gets 403."""
    db, client = sim_env["db"], sim_env["client"]
    _ua, prov_a = sim_env["make_provider"]("tc09_a")
    _ub, prov_b = sim_env["make_provider"]("tc09_b")
    exp_assigned_u, exp_assigned = sim_env["make_expert"]("tc09_exp1")
    exp_other_u, _exp_other = sim_env["make_expert"]("tc09_exp2")

    c_a1 = sim_env["make_course"](prov_a, title=_K8S_TITLE, description=_K8S_DESC, review_status="PENDING", visibility="HIDDEN")
    c_a2 = sim_env["make_course"](prov_a, title="Triển khai Kubernetes và Docker thực chiến", description=_K8S_DESC)
    c_b = sim_env["make_course"](prov_b, title=_K8S_TITLE, description=_K8S_DESC)
    sim_env["assign_expert"](exp_assigned, c_a1)
    db.commit()

    # Unassigned expert -> 403
    r_forbid = client.get(
        f"/api/expert/courses/{c_a1.maKhoaHoc}/similarity",
        headers=sim_env["token_for"](exp_other_u, "EXPERT"),
    )
    assert r_forbid.status_code == 403

    # Assigned expert -> 200, only compares within prov_a (sees c_a2, NEVER c_b)
    r_ok = client.get(
        f"/api/expert/courses/{c_a1.maKhoaHoc}/similarity",
        headers=sim_env["token_for"](exp_assigned_u, "EXPERT"),
    )
    assert r_ok.status_code == 200
    data = r_ok.json()
    assert data["scope"] == "OWNER_ONLY"
    assert data["ownerProviderId"] == prov_a.maNhaCungCap
    matched_ids = {m["maKhoaHoc"] for m in data["matches"]}
    assert c_a2.maKhoaHoc in matched_ids
    assert c_b.maKhoaHoc not in matched_ids
    assert c_a1.maKhoaHoc not in matched_ids
    assert data["hiddenSimilarCount"] == 0


def test_tc10_switching_providers_no_cache_leakage(sim_env):
    """TC10: Switching between Provider A and Provider B never leaks cache or matches."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc10_a")
    user_b, prov_b = sim_env["make_provider"]("tc10_b")

    c_a = sim_env["make_course"](prov_a, title=_K8S_TITLE, description=_K8S_DESC)
    c_b = sim_env["make_course"](
        prov_b,
        title="Phân tích dữ liệu tài chính bằng R và Tidyverse",
        description="Xử lý chuỗi thời gian, ggplot2 và mô hình định lượng bằng ngôn ngữ R.",
    )
    db.commit()

    ra = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={"tieuDe": _K8S_TITLE, "moTa": _K8S_DESC},
    ).json()
    rb = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_b, "PROVIDER"),
        json={"tieuDe": _K8S_TITLE, "moTa": _K8S_DESC},
    ).json()

    assert ra["ownerProviderId"] == prov_a.maNhaCungCap
    assert rb["ownerProviderId"] == prov_b.maNhaCungCap
    assert any(m["maKhoaHoc"] == c_a.maKhoaHoc for m in ra["matches"])
    assert all(m["maKhoaHoc"] != c_a.maKhoaHoc for m in rb["matches"])
    assert all(m["maKhoaHoc"] != c_b.maKhoaHoc for m in ra["matches"])


def test_tc11_excel_import_validate_owner_scoped(sim_env):
    """TC11: Excel import validate returns owner-scoped similarity (detects own, ignores others)."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc11_a")
    _user_b, prov_b = sim_env["make_provider"]("tc11_b")

    c_a = sim_env["make_course"](prov_a, title=_K8S_TITLE, description=_K8S_DESC, lessons=_K8S_LESSONS)
    c_b = sim_env["make_course"](prov_b, title=_K8S_TITLE, description=_K8S_DESC, lessons=_K8S_LESSONS)
    db.commit()

    xlsx = _make_xlsx_bytes(
        title=_K8S_TITLE,
        category_id=sim_env["cat_id"],
        description=_K8S_DESC,
        lessons=_K8S_LESSONS,
    )
    resp = client.post(
        "/api/provider/courses/import/validate",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        files={"file": ("k8s.xlsx", xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["valid"] is True
    sim = body["similarity"]
    assert sim is not None
    assert sim["scope"] == "OWNER_ONLY"
    matched_ids = {m["maKhoaHoc"] for m in sim["matches"]}
    assert c_a.maKhoaHoc in matched_ids
    assert c_b.maKhoaHoc not in matched_ids


def test_tc12_other_provider_insert_does_not_alter_corpus_or_score(sim_env):
    """TC12: Adding identical courses to Provider B does NOT alter Provider A's IDF or similarity score."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc12_a")
    _user_b, prov_b = sim_env["make_provider"]("tc12_b")

    sim_env["make_course"](prov_a, title=_K8S_TITLE, description=_K8S_DESC, lessons=_K8S_LESSONS)
    sim_env["make_course"](
        prov_a,
        title="Quản trị hệ thống Linux và Bash Shell",
        description="Quản trị dịch vụ systemd, quyền truy cập và tự động hóa tác vụ với Bash.",
    )
    db.commit()

    payload = {
        "tieuDe": "Triển khai Kubernetes và Container Docker",
        "moTa": "Cấu hình Pod, Deployment và Helm Chart cho hệ thống microservices.",
    }
    before = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json=payload,
    ).json()

    # Insert 3 identical courses under Provider B
    for i in range(3):
        sim_env["make_course"](
            prov_b,
            title=f"{_K8S_TITLE} bản {i}",
            description=_K8S_DESC,
            lessons=_K8S_LESSONS,
        )
    db.commit()

    after = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json=payload,
    ).json()

    assert before["evaluatedCorpusSize"] == after["evaluatedCorpusSize"] == 2
    assert before["maxScore"] == after["maxScore"]
    assert [m["score"] for m in before["matches"]] == [m["score"] for m in after["matches"]]


def test_tc13_recommendation_engine_remains_platform_wide(sim_env):
    """TC13: Recommendation Engine still recommends public courses across multiple providers."""
    db = sim_env["db"]
    learner = sim_env["make_user"]("USER", "tc13_learner")
    db.commit()

    rec = recommendation_service.recommend_courses(
        db,
        user_id=learner.maNguoiDung,
        limit=10,
    )
    items = rec.items if hasattr(rec, "items") else rec.get("items", [])
    assert len(items) > 0
    course_ids = [
        int(item.maKhoaHoc if hasattr(item, "maKhoaHoc") else item["maKhoaHoc"])
        for item in items
    ]
    provider_ids = {
        int(r[0])
        for r in db.execute(
            select(KhoaHoc.maNhaCungCap).where(KhoaHoc.maKhoaHoc.in_(course_ids))
        ).all()
    }
    assert len(provider_ids) >= 2, f"Expected multi-provider recommendations, got {provider_ids}"


def test_tc14_high_similarity_does_not_block_saving_draft(sim_env):
    """TC14: Saving a new draft course succeeds even when similarity is >= 90%."""
    db, client = sim_env["db"], sim_env["client"]
    user_a, prov_a = sim_env["make_provider"]("tc14_a")
    sim_env["make_course"](prov_a, title=_K8S_TITLE, description=_K8S_DESC)
    db.commit()

    sim_resp = client.post(
        "/api/provider/courses/check-similarity",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={"tieuDe": _K8S_TITLE, "moTa": _K8S_DESC},
    )
    assert sim_resp.status_code == 200
    assert sim_resp.json()["warningLevel"] == "DUPLICATE_REVIEW"

    # Draft creation must NOT be blocked
    create_resp = client.post(
        "/api/provider/courses",
        headers=sim_env["token_for"](user_a, "PROVIDER"),
        json={
            "maDanhMuc": sim_env["cat_id"],
            "tieuDe": _K8S_TITLE,
            "moTa": _K8S_DESC,
            "gia": 0,
            "trinhDo": "BEGINNER",
            "thoiLuong": 120,
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["tieuDe"] == _K8S_TITLE
