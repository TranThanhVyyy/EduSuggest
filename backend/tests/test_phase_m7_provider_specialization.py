"""M7 Provider Specialization Control — Targeted Tests (TC01–TC22 + 6 Security/Concurrency checks).

Strictly runs ONLY against EduSuggest_phase4_test (refuses to run on production EduSuggest).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal
import io
import os
import uuid
from unittest.mock import patch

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
    DangKyKhoaHoc,
    DanhMuc,
    DonXinNhaCungCap,
    DonXinNhaCungCapDanhMuc,
    KhoaHoc,
    NguoiDung,
    NhaCungCapDanhMuc,
    NhaCungCapKhoaHoc,
    VaiTro,
)
from service import (
    course_similarity_service,
    provider_specialization_service,
    recommendation_service,
)
from utils.security import create_access_token, hash_password


def _phase4_test_url() -> str:
    raw = os.environ.get("PHASE4_TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not raw:
        raw = get_settings().database_url.get_secret_value()
    if raw.endswith("/EduSuggest"):
        raw = raw.rsplit("/", 1)[0] + "/EduSuggest_phase4_test"
    if not raw.endswith("/EduSuggest_phase4_test"):
        pytest.skip("M7 tests require EduSuggest_phase4_test database.")
    return raw


@pytest.fixture(scope="module")
def pg_engine():
    url = _phase4_test_url()
    engine = create_engine(url, pool_pre_ping=True, pool_size=10, max_overflow=10)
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


def _make_xlsx(category_id: int, title: str = "Khóa học Excel M7") -> bytes:
    wb = openpyxl.Workbook()
    ws_kh = wb.active
    ws_kh.title = "KhoaHoc"
    ws_kh.append([
        "tieuDe", "maDanhMuc", "moTa", "gia", "trinhDo",
        "thoiLuong", "mucTieu", "doiTuong", "kienThucTienQuyet", "ketQuaDatDuoc",
    ])
    ws_kh.append([
        title, category_id, "Mô tả khóa học kiểm thử M7.", 0, "BEGINNER", 120,
        "Mục tiêu", "Học viên", "", "Kết quả",
    ])
    ws_bh = wb.create_sheet("BaiHoc")
    ws_bh.append(["maThamChieuBaiHoc", "thuTu", "tieuDe", "noiDung", "loaiNoiDung"])
    ws_bh.append(["BH01", 1, "Bài 1", "Nội dung bài 1", "MIXED"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.fixture()
def m7_env(session_factory):
    tag = uuid.uuid4().hex[:8]
    created_user_ids: list[int] = []
    created_provider_ids: list[int] = []
    created_course_ids: list[int] = []

    db = session_factory()
    try:
        roles = {r.tenVaiTro: r.maVaiTro for r in db.scalars(select(VaiTro)).all()}
        cats = list(db.scalars(select(DanhMuc).order_by(DanhMuc.maDanhMuc.asc())).all())
        assert len(cats) >= 3, "Need at least 3 DanhMuc rows in test DB."
        now = datetime.now(UTC).replace(tzinfo=None)
        pw = hash_password("TestPass123!")

        def make_user(role_name: str, suffix: str) -> NguoiDung:
            u = NguoiDung(
                maVaiTro=roles[role_name],
                hoTen=f"M7 {suffix}",
                email=f"m7_{suffix}_{tag}@example.test",
                matKhau=pw,
                soDienThoai="0901234567",
                tenTaiKhoan=f"m7_{suffix}_{tag}",
                trangThai="ACTIVE",
            )
            db.add(u)
            db.flush()
            created_user_ids.append(int(u.maNguoiDung))
            return u

        def make_provider(suffix: str, approved_cat_ids: list[int] | None = None) -> tuple[NguoiDung, NhaCungCapKhoaHoc]:
            u = make_user("PROVIDER", suffix)
            p = NhaCungCapKhoaHoc(
                maNguoiDung=u.maNguoiDung,
                tieuSu="Provider M7 fixture",
                chuyenMon=None,
            )
            db.add(p)
            db.flush()
            created_provider_ids.append(int(p.maNhaCungCap))
            for cid in approved_cat_ids or []:
                db.add(
                    NhaCungCapDanhMuc(
                        maNhaCungCap=p.maNhaCungCap,
                        maDanhMuc=int(cid),
                        trangThai="ACTIVE",
                        ngayCapQuyen=now,
                    )
                )
            db.flush()
            return u, p

        def make_course(
            provider: NhaCungCapKhoaHoc,
            category_id: int,
            *,
            title: str = "Khóa M7",
            review_status: str | None = None,
            visibility: str = "HIDDEN",
            with_lesson: bool = True,
        ) -> KhoaHoc:
            c = KhoaHoc(
                maNhaCungCap=provider.maNhaCungCap,
                maDanhMuc=category_id,
                tieuDe=title,
                moTa="Mô tả khóa M7",
                gia=Decimal("0"),
                trinhDo="BEGINNER",
                thoiLuong=90,
                trangThaiDuyet=review_status,
                trangThaiHienThi=visibility,
                ngayTao=now,
                ngayCapNhat=now,
            )
            db.add(c)
            db.flush()
            created_course_ids.append(int(c.maKhoaHoc))
            if with_lesson:
                db.add(
                    BaiHoc(
                        maKhoaHoc=c.maKhoaHoc,
                        tieuDe="Bài học 1",
                        noiDung="Nội dung bài học",
                        thuTu=1,
                        loaiNoiDung="TEXT",
                        ngayTao=now,
                    )
                )
                db.flush()
            return c

        def token_for(user: NguoiDung) -> dict[str, str]:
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
            "session_factory": session_factory,
            "client": client,
            "cats": [int(c.maDanhMuc) for c in cats[:4]],
            "make_user": make_user,
            "make_provider": make_provider,
            "make_course": make_course,
            "token_for": token_for,
        }
    finally:
        app.dependency_overrides.pop(get_db, None)
        db.rollback()
        try:
            if created_user_ids:
                extra_pids = [
                    int(r[0])
                    for r in db.execute(
                        select(NhaCungCapKhoaHoc.maNhaCungCap).where(
                            NhaCungCapKhoaHoc.maNguoiDung.in_(created_user_ids)
                        )
                    ).all()
                ]
                for pid in extra_pids:
                    if pid not in created_provider_ids:
                        created_provider_ids.append(pid)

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

            if created_course_ids:
                db.execute(delete(DangKyKhoaHoc).where(DangKyKhoaHoc.maKhoaHoc.in_(created_course_ids)))
                db.execute(delete(BaiHoc).where(BaiHoc.maKhoaHoc.in_(created_course_ids)))
                db.execute(delete(KhoaHoc).where(KhoaHoc.maKhoaHoc.in_(created_course_ids)))
            if created_provider_ids:
                db.execute(delete(NhaCungCapDanhMuc).where(NhaCungCapDanhMuc.maNhaCungCap.in_(created_provider_ids)))
            if created_user_ids:
                don_ids = [
                    int(r[0])
                    for r in db.execute(
                        select(DonXinNhaCungCap.maDon).where(
                            DonXinNhaCungCap.maNguoiDung.in_(created_user_ids)
                        )
                    ).all()
                ]
                if don_ids:
                    db.execute(delete(DonXinNhaCungCapDanhMuc).where(DonXinNhaCungCapDanhMuc.maDon.in_(don_ids)))
                    db.execute(delete(DonXinNhaCungCap).where(DonXinNhaCungCap.maDon.in_(don_ids)))
            if created_provider_ids:
                db.execute(delete(NhaCungCapKhoaHoc).where(NhaCungCapKhoaHoc.maNhaCungCap.in_(created_provider_ids)))
            if created_user_ids:
                db.execute(delete(NguoiDung).where(NguoiDung.maNguoiDung.in_(created_user_ids)))
            db.commit()
        finally:
            db.close()


def test_tc01_tc02_tc03_tc04_initial_application_validation(m7_env):
    """TC01 (1 cat), TC02 (multi cats), TC03 (0 cats rejected), TC04 (non-existent cat rejected)."""
    db, client, cats = m7_env["db"], m7_env["client"], m7_env["cats"]
    u1 = m7_env["make_user"]("USER", "tc01")
    u2 = m7_env["make_user"]("USER", "tc02")
    u3 = m7_env["make_user"]("USER", "tc03")
    db.commit()

    # TC03: empty maDanhMucs -> 422
    r3 = client.post(
        "/api/provider/applications",
        headers=m7_env["token_for"](u3),
        json={
            "soDienThoai": "0901234567",
            "toChuc": "UTE",
            "maDanhMucs": [],
            "kinhNghiem": "3 năm giảng dạy",
            "lyDoDangKy": "Chia sẻ kiến thức",
        },
    )
    assert r3.status_code == 422

    # TC04: non-existent category ID -> 409
    r4 = client.post(
        "/api/provider/applications",
        headers=m7_env["token_for"](u3),
        json={
            "soDienThoai": "0901234567",
            "toChuc": "UTE",
            "maDanhMucs": [999999],
            "kinhNghiem": "3 năm giảng dạy",
            "lyDoDangKy": "Chia sẻ kiến thức",
        },
    )
    assert r4.status_code == 409

    # TC01: single valid category + valid HTTPS link
    r1 = client.post(
        "/api/provider/applications",
        headers=m7_env["token_for"](u1),
        json={
            "soDienThoai": "0901234567",
            "toChuc": "UTE",
            "maDanhMucs": [cats[0]],
            "kinhNghiem": "5 năm Web",
            "lyDoDangKy": "Đóng góp học liệu",
            "linkMinhChung": "https://example.com/cv-u1",
        },
    )
    assert r1.status_code == 201
    assert len(r1.json()["danhMucs"]) == 1
    assert r1.json()["danhMucs"][0]["maDanhMuc"] == cats[0]

    # TC02: multiple valid categories
    r2 = client.post(
        "/api/provider/applications",
        headers=m7_env["token_for"](u2),
        json={
            "soDienThoai": "0901234567",
            "toChuc": "UTE",
            "maDanhMucs": [cats[0], cats[1], cats[2]],
            "kinhNghiem": "5 năm đa lĩnh vực",
            "lyDoDangKy": "Xây dựng lộ trình học",
        },
    )
    assert r2.status_code == 201
    assert {c["maDanhMuc"] for c in r2.json()["danhMucs"]} == {cats[0], cats[1], cats[2]}


def test_tc05_tc06_tc07_full_partial_and_reject_review(m7_env):
    """TC05 full approval, TC06 partial approval, TC07 full rejection keeps USER role."""
    db, client, cats = m7_env["db"], m7_env["client"], m7_env["cats"]
    admin = m7_env["make_user"]("ADMIN", "admin_rev")
    u_full = m7_env["make_user"]("USER", "full")
    u_part = m7_env["make_user"]("USER", "part")
    u_rej = m7_env["make_user"]("USER", "rej")
    db.commit()

    def apply(user, cat_ids):
        r = client.post(
            "/api/provider/applications",
            headers=m7_env["token_for"](user),
            json={
                "soDienThoai": "0901234567",
                "toChuc": "UTE",
                "maDanhMucs": cat_ids,
                "kinhNghiem": "Kinh nghiệm thực tế",
                "lyDoDangKy": "Đăng ký giảng dạy",
            },
        )
        assert r.status_code == 201
        return r.json()["maDon"]

    d_full = apply(u_full, [cats[0], cats[1]])
    d_part = apply(u_part, [cats[0], cats[1], cats[2]])
    d_rej = apply(u_rej, [cats[0], cats[1]])

    # TC05: approve all
    rf = client.post(
        f"/api/admin/provider-applications/{d_full}/review",
        headers=m7_env["token_for"](admin),
        json={"approvedCategoryIds": [cats[0], cats[1]], "rejectedCategories": []},
    )
    assert rf.status_code == 200
    assert rf.json()["trangThai"] == "APPROVED"
    cats_full = client.get("/api/provider/categories", headers=m7_env["token_for"](u_full)).json()
    assert {c["maDanhMuc"] for c in cats_full} == {cats[0], cats[1]}

    # TC06: partial approval (approve cats[0], cats[1]; reject cats[2] with reason)
    rp = client.post(
        f"/api/admin/provider-applications/{d_part}/review",
        headers=m7_env["token_for"](admin),
        json={
            "approvedCategoryIds": [cats[0], cats[1]],
            "rejectedCategories": [{"maDanhMuc": cats[2], "lyDoTuChoi": "Chưa đủ minh chứng lĩnh vực này"}],
        },
    )
    assert rp.status_code == 200
    assert rp.json()["trangThai"] == "APPROVED"
    cats_part = client.get("/api/provider/categories", headers=m7_env["token_for"](u_part)).json()
    assert {c["maDanhMuc"] for c in cats_part} == {cats[0], cats[1]}

    # TC07: reject all -> stays USER, 0 permissions
    rr = client.post(
        f"/api/admin/provider-applications/{d_rej}/review",
        headers=m7_env["token_for"](admin),
        json={
            "approvedCategoryIds": [],
            "rejectedCategories": [
                {"maDanhMuc": cats[0], "lyDoTuChoi": "Thiếu minh chứng"},
                {"maDanhMuc": cats[1], "lyDoTuChoi": "Thiếu minh chứng"},
            ],
        },
    )
    assert rr.status_code == 200
    assert rr.json()["trangThai"] == "REJECTED"
    db.expire_all()
    u_rej_fresh = db.get(NguoiDung, u_rej.maNguoiDung)
    assert u_rej_fresh.vaiTro.tenVaiTro == "USER"


def test_tc08_tc09_tc10_tc11_tc14_course_and_lesson_authorization(m7_env):
    """TC08 allowed create, TC09/TC10 unauthorized create (403), TC11 change category (403), TC14 submit unauthorized (403)."""
    db, client, cats = m7_env["db"], m7_env["client"], m7_env["cats"]
    u_prov, prov = m7_env["make_provider"]("authz", approved_cat_ids=[cats[0]])
    legacy_unauth = m7_env["make_course"](prov, cats[1], title="Khóa cũ ngoài chuyên môn")
    db.commit()

    # /provider/categories returns ONLY cats[0] (TC09 UI dropdown scope)
    r_cats = client.get("/api/provider/categories", headers=m7_env["token_for"](u_prov))
    assert r_cats.status_code == 200
    assert [c["maDanhMuc"] for c in r_cats.json()] == [cats[0]]

    # TC08: create in authorized category -> 201
    r_ok = client.post(
        "/api/provider/courses",
        headers=m7_env["token_for"](u_prov),
        json={"maDanhMuc": cats[0], "tieuDe": "Khóa hợp lệ M7", "moTa": "Mô tả", "gia": 0, "trinhDo": "BEGINNER", "thoiLuong": 60},
    )
    assert r_ok.status_code == 201
    cid_ok = r_ok.json()["maKhoaHoc"]

    # TC10: create in unauthorized category via direct API -> 403 PROVIDER_CATEGORY_NOT_AUTHORIZED
    r_bad = client.post(
        "/api/provider/courses",
        headers=m7_env["token_for"](u_prov),
        json={"maDanhMuc": cats[1], "tieuDe": "Khóa trái quyền", "moTa": "Mô tả", "gia": 0, "trinhDo": "BEGINNER", "thoiLuong": 60},
    )
    assert r_bad.status_code == 403
    assert r_bad.json()["code"] == "PROVIDER_CATEGORY_NOT_AUTHORIZED"

    # TC11: update course category to unauthorized category -> 403
    r_upd = client.put(
        f"/api/provider/courses/{cid_ok}",
        headers=m7_env["token_for"](u_prov),
        json={"maDanhMuc": cats[1]},
    )
    assert r_upd.status_code == 403
    assert r_upd.json()["code"] == "PROVIDER_CATEGORY_NOT_AUTHORIZED"

    # TC14: submit legacy course in unauthorized category -> 403
    r_sub = client.post(
        f"/api/provider/courses/{legacy_unauth.maKhoaHoc}/submit",
        headers=m7_env["token_for"](u_prov),
    )
    assert r_sub.status_code == 403
    assert r_sub.json()["code"] == "PROVIDER_CATEGORY_NOT_AUTHORIZED"

    # Lesson write on unauthorized legacy course -> 403
    r_les = client.post(
        f"/api/provider/courses/{legacy_unauth.maKhoaHoc}/lessons",
        headers=m7_env["token_for"](u_prov),
        json={"tieuDe": "Bài mới", "noiDung": "Nội dung", "thuTu": 2},
    )
    assert r_les.status_code == 403
    assert r_les.json()["code"] == "PROVIDER_CATEGORY_NOT_AUTHORIZED"


def test_tc12_tc13_excel_import_authorization(m7_env):
    """TC12 Excel import authorized category PASS; TC13 unauthorized category -> 403."""
    db, client, cats = m7_env["db"], m7_env["client"], m7_env["cats"]
    u_prov, _prov = m7_env["make_provider"]("excel", approved_cat_ids=[cats[0]])
    db.commit()

    # TC12: authorized category -> validate 200 & commit 201
    xlsx_ok = _make_xlsx(cats[0], "Khóa Excel hợp lệ M7")
    rv_ok = client.post(
        "/api/provider/courses/import/validate",
        headers=m7_env["token_for"](u_prov),
        files={"file": ("ok.xlsx", xlsx_ok, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert rv_ok.status_code == 200
    assert rv_ok.json()["valid"] is True

    rc_ok = client.post(
        "/api/provider/courses/import/commit",
        headers=m7_env["token_for"](u_prov),
        files={"file": ("ok.xlsx", xlsx_ok, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert rc_ok.status_code == 201

    # TC13: unauthorized category -> validate 403 & commit 403
    xlsx_bad = _make_xlsx(cats[1], "Khóa Excel trái quyền")
    rv_bad = client.post(
        "/api/provider/courses/import/validate",
        headers=m7_env["token_for"](u_prov),
        files={"file": ("bad.xlsx", xlsx_bad, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert rv_bad.status_code == 403
    assert rv_bad.json()["code"] == "PROVIDER_CATEGORY_NOT_AUTHORIZED"

    rc_bad = client.post(
        "/api/provider/courses/import/commit",
        headers=m7_env["token_for"](u_prov),
        files={"file": ("bad.xlsx", xlsx_bad, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert rc_bad.status_code == 403
    assert rc_bad.json()["code"] == "PROVIDER_CATEGORY_NOT_AUTHORIZED"


def test_tc15_tc16_tc17_tc18_additional_specialty_and_no_self_approve(m7_env):
    """TC15 request additional, TC16 blocked while PENDING, TC17 allowed after approval, TC18 cannot self-approve or bypass via profile."""
    db, client, cats = m7_env["db"], m7_env["client"], m7_env["cats"]
    admin = m7_env["make_user"]("ADMIN", "admin_add")
    u_prov, _prov = m7_env["make_provider"]("add", approved_cat_ids=[cats[0]])
    db.commit()

    # TC15: request additional category cats[1]
    r_req = client.post(
        "/api/provider/specialties/requests",
        headers=m7_env["token_for"](u_prov),
        json={
            "maDanhMucs": [cats[1]],
            "kinhNghiem": "3 năm phát triển Backend",
            "lyDoDangKy": "Mở rộng khóa học Backend",
            "linkMinhChung": "https://example.com/portfolio",
        },
    )
    assert r_req.status_code == 201
    don_id = r_req.json()["maDon"]

    # Duplicate PENDING request for same category -> 409
    r_dup = client.post(
        "/api/provider/specialties/requests",
        headers=m7_env["token_for"](u_prov),
        json={"maDanhMucs": [cats[1]], "kinhNghiem": "Test", "lyDoDangKy": "Test"},
    )
    assert r_dup.status_code == 409

    # TC16: still cannot create course in cats[1] while PENDING
    r_blocked = client.post(
        "/api/provider/courses",
        headers=m7_env["token_for"](u_prov),
        json={"maDanhMuc": cats[1], "tieuDe": "Khóa đang chờ duyệt chuyên môn", "moTa": "Mô tả", "gia": 0, "trinhDo": "BEGINNER", "thoiLuong": 60},
    )
    assert r_blocked.status_code == 403

    # TC18: provider cannot self-approve (403) and profile update cannot bypass chuyenMon
    r_self = client.post(
        f"/api/admin/provider-applications/{don_id}/review",
        headers=m7_env["token_for"](u_prov),
        json={"approvedCategoryIds": [cats[1]], "rejectedCategories": []},
    )
    assert r_self.status_code == 403

    client.put(
        "/api/provider/profile",
        headers=m7_env["token_for"](u_prov),
        json={"chuyenMon": "Tất cả mọi lĩnh vực", "tieuSu": "Giới thiệu mới"},
    )
    r_still_blocked = client.post(
        "/api/provider/courses",
        headers=m7_env["token_for"](u_prov),
        json={"maDanhMuc": cats[1], "tieuDe": "Thử vượt quyền qua profile", "moTa": "Mô tả", "gia": 0, "trinhDo": "BEGINNER", "thoiLuong": 60},
    )
    assert r_still_blocked.status_code == 403

    # TC17: Admin approves -> provider can now create course in cats[1]
    r_app = client.post(
        f"/api/admin/provider-applications/{don_id}/review",
        headers=m7_env["token_for"](admin),
        json={"approvedCategoryIds": [cats[1]], "rejectedCategories": []},
    )
    assert r_app.status_code == 200

    # Idempotent repeat review -> 200, no duplicate grant
    r_app_again = client.post(
        f"/api/admin/provider-applications/{don_id}/review",
        headers=m7_env["token_for"](admin),
        json={"approvedCategoryIds": [cats[1]], "rejectedCategories": []},
    )
    assert r_app_again.status_code == 200

    r_now_ok = client.post(
        "/api/provider/courses",
        headers=m7_env["token_for"](u_prov),
        json={"maDanhMuc": cats[1], "tieuDe": "Khóa hợp lệ sau khi duyệt chuyên môn", "moTa": "Mô tả", "gia": 0, "trinhDo": "BEGINNER", "thoiLuong": 60},
    )
    assert r_now_ok.status_code == 201


def test_tc19_tc20_revoke_pending_queue_regrant_and_non_regression(m7_env):
    """TC19 enrollment preserved, TC20 Recommendation & Course Similarity unaffected, revoke pauses PENDING & preserves history on re-grant."""
    db, client, cats = m7_env["db"], m7_env["client"], m7_env["cats"]
    admin = m7_env["make_user"]("ADMIN", "admin_rvk")
    learner = m7_env["make_user"]("USER", "learner_rvk")
    u_prov, prov = m7_env["make_provider"]("rvk", approved_cat_ids=[cats[0]])

    c_approved = m7_env["make_course"](prov, cats[0], title="Khóa đã công khai M7", review_status="APPROVED", visibility="VISIBLE")
    c_pending = m7_env["make_course"](prov, cats[0], title="Khóa đang chờ duyệt M7", review_status="PENDING", visibility="HIDDEN")
    now = datetime.now(UTC).replace(tzinfo=None)
    db.add(
        DangKyKhoaHoc(
            maNguoiDung=learner.maNguoiDung,
            maKhoaHoc=c_approved.maKhoaHoc,
            ngayDangKy=now,
            nguonCapQuyen="FREE",
            trangThaiQuyenHoc="ACTIVE",
            moiTruongThanhToan=None,
        )
    )
    db.commit()

    # Revoke cats[0]
    r_rvk = client.post(
        f"/api/admin/providers/{prov.maNhaCungCap}/specialties/{cats[0]}/revoke",
        headers=m7_env["token_for"](admin),
        json={"lyDoThuHoi": "Hết hiệu lực chứng chỉ"},
    )
    assert r_rvk.status_code == 200
    assert c_pending.maKhoaHoc in r_rvk.json()["affectedPendingCourseIds"]

    db.expire_all()
    # PENDING course was paused to NEEDS_REVISION; APPROVED course & learner enrollment remain untouched (TC19)
    assert db.get(KhoaHoc, c_pending.maKhoaHoc).trangThaiDuyet == "NEEDS_REVISION"
    assert db.get(KhoaHoc, c_approved.maKhoaHoc).trangThaiDuyet == "APPROVED"
    assert db.get(KhoaHoc, c_approved.maKhoaHoc).trangThaiHienThi == "VISIBLE"
    enroll = db.scalars(select(DangKyKhoaHoc).where(DangKyKhoaHoc.maKhoaHoc == c_approved.maKhoaHoc)).first()
    assert enroll.trangThaiQuyenHoc == "ACTIVE"

    # Re-apply & re-grant preserves previous revoke history!
    r_re = client.post(
        "/api/provider/specialties/requests",
        headers=m7_env["token_for"](u_prov),
        json={"maDanhMucs": [cats[0]], "kinhNghiem": "Đã gia hạn chứng chỉ", "lyDoDangKy": "Cấp lại quyền"},
    )
    assert r_re.status_code == 201
    r_re_app = client.post(
        f"/api/admin/provider-applications/{r_re.json()['maDon']}/review",
        headers=m7_env["token_for"](admin),
        json={"approvedCategoryIds": [cats[0]], "rejectedCategories": []},
    )
    assert r_re_app.status_code == 200
    db.expire_all()
    perm = db.scalars(
        select(NhaCungCapDanhMuc).where(
            NhaCungCapDanhMuc.maNhaCungCap == prov.maNhaCungCap,
            NhaCungCapDanhMuc.maDanhMuc == cats[0],
        )
    ).first()
    assert perm.trangThai == "ACTIVE"
    assert perm.ngayThuHoi is not None  # previous revoke history preserved!
    assert perm.lyDoThuHoi == "Hết hiệu lực chứng chỉ"

    # TC20: Recommendation & Course Similarity OWNER_ONLY remain intact
    rec = recommendation_service.recommend_courses(db, user_id=learner.maNguoiDung, limit=5)
    assert len(rec.items) > 0
    sim = course_similarity_service.evaluate_existing_course_similarity(
        db, c_approved.maKhoaHoc, viewer_role="PROVIDER", viewer_user_id=u_prov.maNguoiDung, top_k=5
    )
    assert sim["scope"] == "OWNER_ONLY"


def test_tc21_tc22_legacy_approve_guard_rollback_and_concurrency(m7_env):
    """Legacy /approve cannot bypass structured items; TC21 rollback on error; TC22 concurrent revoke vs create."""
    db, client, cats, sf = m7_env["db"], m7_env["client"], m7_env["cats"], m7_env["session_factory"]
    admin = m7_env["make_user"]("ADMIN", "admin_cc")
    u_legacy = m7_env["make_user"]("USER", "legacy_app")
    u_prov, prov = m7_env["make_provider"]("conc", approved_cat_ids=[cats[0]])
    now = datetime.now(UTC).replace(tzinfo=None)

    # Legacy text-only DonXinNhaCungCap with 0 DonXinNhaCungCapDanhMuc items
    legacy_don = DonXinNhaCungCap(
        maNguoiDung=u_legacy.maNguoiDung,
        loaiDon="INITIAL",
        toChuc="Old Org",
        kinhNghiem="Old Exp",
        lyDoDangKy="Old Reason",
        chuyenMon="Free text",
        trangThai="PENDING",
        ngayGui=now,
    )
    db.add(legacy_don)
    db.commit()

    # Legacy /approve must reject (409) when no structured categories exist
    r_leg = client.post(
        f"/api/admin/provider-applications/{legacy_don.maDon}/approve",
        headers=m7_env["token_for"](admin),
    )
    assert r_leg.status_code == 409

    # TC21: Rollback atomicity when commit fails during review
    u_rb = m7_env["make_user"]("USER", "rb")
    db.commit()
    r_sub = client.post(
        "/api/provider/applications",
        headers=m7_env["token_for"](u_rb),
        json={
            "soDienThoai": "0901234567",
            "toChuc": "UTE",
            "maDanhMucs": [cats[0]],
            "kinhNghiem": "Exp",
            "lyDoDangKy": "Reason",
        },
    )
    don_rb = r_sub.json()["maDon"]
    s_rb = sf()
    try:
        with patch.object(s_rb, "commit", side_effect=RuntimeError("Simulated DB commit failure")):
            with pytest.raises(RuntimeError):
                provider_specialization_service.review_provider_application(
                    s_rb,
                    application_id=don_rb,
                    admin_user_id=admin.maNguoiDung,
                    approved_category_ids=[cats[0]],
                    rejected_categories=[],
                )
    finally:
        s_rb.close()
    db.expire_all()
    assert db.get(DonXinNhaCungCap, don_rb).trangThai == "PENDING"
    assert db.get(NguoiDung, u_rb.maNguoiDung).vaiTro.tenVaiTro == "USER"

    # TC22: Concurrent revoke vs course creation — must serialize cleanly without DB corruption
    def do_revoke():
        s = sf()
        try:
            return provider_specialization_service.revoke_provider_category(
                s,
                provider_id=prov.maNhaCungCap,
                category_id=cats[0],
                admin_user_id=admin.maNguoiDung,
                reason="Concurrent revoke",
            )
        finally:
            s.close()

    def do_create():
        from schemas.workflow import CourseCreateRequest
        from service import workflow_service

        s = sf()
        try:
            c = workflow_service.create_provider_course(
                s,
                u_prov.maNguoiDung,
                CourseCreateRequest(
                    maDanhMuc=cats[0],
                    tieuDe="Khóa đồng thời TC22",
                    moTa="Mô tả",
                    gia=Decimal("0"),
                    trinhDo="BEGINNER",
                    thoiLuong=60,
                ),
            )
            return ("CREATED", int(c.maKhoaHoc))
        except provider_specialization_service.ProviderCategoryUnauthorizedError:
            return ("BLOCKED_403", None)
        finally:
            s.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(do_revoke)
        f2 = pool.submit(do_create)
        res_rvk = f1.result()
        res_create = f2.result()

    assert res_rvk["trangThai"] == "REVOKED"
    assert res_create[0] in ("CREATED", "BLOCKED_403")
    # After revoke completes, a subsequent create MUST ALWAYS be blocked 403
    r_after = client.post(
        "/api/provider/courses",
        headers=m7_env["token_for"](u_prov),
        json={"maDanhMuc": cats[0], "tieuDe": "Sau thu hồi", "moTa": "Mô tả", "gia": 0, "trinhDo": "BEGINNER", "thoiLuong": 60},
    )
    assert r_after.status_code == 403
