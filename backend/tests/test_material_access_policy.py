"""Learning Material Access & Business Rules — Targeted Security & Policy Tests.

Strictly runs ONLY against EduSuggest_phase4_test (refuses to run on production EduSuggest).
Covers Section IX of the Material Standardization specification:
- Standalone free public library access (Guest & Learner)
- Unapproved/hidden/draft/rejected material protection
- Lesson-attached material gating by ACTIVE enrollment (free & paid courses)
- APPROVED + HIDDEN course preserving ACTIVE learner access
- Revoked enrollment immediately losing file & recommendation access
- Unapproved material inside an APPROVED course staying blocked
- Provider & Expert cross-access / IDOR prevention
- Public library, catalog summary, and Recommendation Engine standalone isolation
- Provider create/unlink never auto-publishing
"""
from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
import os
from pathlib import Path
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, delete, select, text
from sqlalchemy.orm import sessionmaker

from config.config import get_settings
from config.database import get_db
from main import app
from models import (
    BaiHoc,
    ChuyenGia,
    DangKyKhoaHoc,
    DanhMuc,
    KhoaHoc,
    NguoiDung,
    NhaCungCapKhoaHoc,
    TaiLieu,
    VaiTro,
)
from service import recommendation_service
from service.private_file_storage import LocalPrivateFileStorage
from utils.security import create_access_token, hash_password


def _phase4_test_url() -> str:
    raw = os.environ.get("PHASE4_TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not raw:
        raw = get_settings().database_url.get_secret_value()
    if raw.endswith("/EduSuggest"):
        raw = raw.rsplit("/", 1)[0] + "/EduSuggest_phase4_test"
    if not raw.endswith("/EduSuggest_phase4_test"):
        pytest.skip("Material policy tests require EduSuggest_phase4_test database.")
    return raw


@pytest.fixture(scope="module")
def pg_engine():
    url = _phase4_test_url()
    engine = create_engine(url, pool_pre_ping=True, pool_size=6, max_overflow=6)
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


@pytest.fixture()
def test_env(session_factory):
    """Create isolated test users, courses, lessons, materials & private files; clean up strictly after test."""
    tag = uuid.uuid4().hex[:8]
    created_users: list[int] = []
    created_providers: list[int] = []
    created_experts: list[int] = []
    created_courses: list[int] = []
    created_lessons: list[int] = []
    created_materials: list[int] = []
    created_enrollments: list[int] = []
    created_files: list[str] = []

    storage = LocalPrivateFileStorage("EduSuggest_phase4_test")

    def _create_private_file(name: str, body: bytes) -> str:
        file_id = uuid.uuid4().hex
        ref = f"private://materials/{file_id}"
        target_dir = storage.objects_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / f"{file_id}.bin").write_bytes(body)
        import json

        meta = {
            "object_id": file_id,
            "original_name": name,
            "content_type": "application/pdf",
            "size": len(body),
        }
        (target_dir / f"{file_id}.json").write_text(json.dumps(meta), encoding="utf-8")
        created_files.append(ref)
        return ref

    with session_factory() as db:
        roles = {
            r.tenVaiTro.upper(): r.maVaiTro
            for r in db.scalars(select(VaiTro)).all()
        }
        cat = db.scalars(select(DanhMuc).order_by(DanhMuc.maDanhMuc)).first()
        assert cat is not None

        def _mk_user(role_name: str, suffix: str) -> NguoiDung:
            u = NguoiDung(
                tenTaiKhoan=f"matpol_{suffix}_{tag}",
                matKhau=hash_password("TestPass123!"),
                hoTen=f"Test {suffix} {tag}",
                email=f"matpol_{suffix}_{tag}@example.test",
                soDienThoai="0901234567",
                maVaiTro=roles[role_name],
                trangThai="ACTIVE",
            )
            db.add(u)
            db.flush()
            created_users.append(int(u.maNguoiDung))
            return u

        learner = _mk_user("USER", "learner")
        other_learner = _mk_user("USER", "other")
        prov1_user = _mk_user("PROVIDER", "prov1")
        prov2_user = _mk_user("PROVIDER", "prov2")
        expert_user = _mk_user("EXPERT", "expert")
        admin_user = _mk_user("ADMIN", "admin")

        p1 = NhaCungCapKhoaHoc(
            maNguoiDung=prov1_user.maNguoiDung,
            tieuSu=f"Org1 {tag}",
        )
        p2 = NhaCungCapKhoaHoc(
            maNguoiDung=prov2_user.maNguoiDung,
            tieuSu=f"Org2 {tag}",
        )
        db.add_all([p1, p2])
        db.flush()
        created_providers.extend([int(p1.maNhaCungCap), int(p2.maNhaCungCap)])

        exp = ChuyenGia(
            maNguoiDung=expert_user.maNguoiDung,
            chuyenMon="CNTT",
        )
        db.add(exp)
        db.flush()
        created_experts.append(int(exp.maChuyenGia))

        now = datetime.now(UTC).replace(tzinfo=None)
        free_course = KhoaHoc(
            tieuDe=f"Khóa miễn phí {tag}",
            moTa="Khóa miễn phí kiểm thử chính sách tài liệu",
            maDanhMuc=cat.maDanhMuc,
            maNhaCungCap=p1.maNhaCungCap,
            gia=Decimal("0"),
            trangThaiDuyet="APPROVED",
            trangThaiHienThi="VISIBLE",
            ngayTao=now,
            ngayCapNhat=now,
        )
        paid_course = KhoaHoc(
            tieuDe=f"Khóa trả phí {tag}",
            moTa="Khóa trả phí kiểm thử chính sách tài liệu",
            maDanhMuc=cat.maDanhMuc,
            maNhaCungCap=p1.maNhaCungCap,
            gia=Decimal("299000"),
            trangThaiDuyet="APPROVED",
            trangThaiHienThi="VISIBLE",
            ngayTao=now,
            ngayCapNhat=now,
        )
        draft_course = KhoaHoc(
            tieuDe=f"Khóa nháp {tag}",
            moTa="Khóa bản nháp kiểm thử tạo tài liệu",
            maDanhMuc=cat.maDanhMuc,
            maNhaCungCap=p1.maNhaCungCap,
            gia=Decimal("0"),
            trangThaiDuyet="DRAFT",
            trangThaiHienThi="HIDDEN",
            ngayTao=now,
            ngayCapNhat=now,
        )
        db.add_all([free_course, paid_course, draft_course])
        db.flush()
        created_courses.extend(
            [int(free_course.maKhoaHoc), int(paid_course.maKhoaHoc), int(draft_course.maKhoaHoc)]
        )

        free_lesson = BaiHoc(
            maKhoaHoc=free_course.maKhoaHoc,
            tieuDe=f"Bài 1 miễn phí {tag}",
            thuTu=1,
            thoiLuong=10,
        )
        paid_lesson = BaiHoc(
            maKhoaHoc=paid_course.maKhoaHoc,
            tieuDe=f"Bài 1 trả phí {tag}",
            thuTu=1,
            thoiLuong=15,
        )
        draft_lesson = BaiHoc(
            maKhoaHoc=draft_course.maKhoaHoc,
            tieuDe=f"Bài 1 nháp {tag}",
            thuTu=1,
            thoiLuong=10,
        )
        db.add_all([free_lesson, paid_lesson, draft_lesson])
        db.flush()
        created_lessons.extend(
            [int(free_lesson.maBaiHoc), int(paid_lesson.maBaiHoc), int(draft_lesson.maBaiHoc)]
        )

        ref_standalone_pub = _create_private_file("standalone_pub.pdf", b"%PDF-1.4 standalone-pub")
        ref_standalone_draft = _create_private_file("standalone_draft.pdf", b"%PDF-1.4 standalone-draft")
        ref_standalone_hidden = _create_private_file("standalone_hidden.pdf", b"%PDF-1.4 standalone-hidden")
        ref_free_lesson = _create_private_file("free_lesson.pdf", b"%PDF-1.4 free-lesson")
        ref_paid_lesson = _create_private_file("paid_lesson.pdf", b"%PDF-1.4 paid-lesson")
        ref_paid_unapproved = _create_private_file("paid_unapproved.pdf", b"%PDF-1.4 paid-unapproved")

        m_standalone_pub = TaiLieu(
            maNhaCungCap=p1.maNhaCungCap,
            maDanhMuc=cat.maDanhMuc,
            tieuDe=f"Tài liệu độc lập công khai {tag}",
            moTa="Tài liệu mở miễn phí",
            loai="PDF",
            duongDanTep=ref_standalone_pub,
            trangThaiDuyet="APPROVED",
            trangThaiHienThi="VISIBLE",
            ngayTao=now,
            ngayCapNhat=now,
        )
        m_standalone_draft = TaiLieu(
            maNhaCungCap=p1.maNhaCungCap,
            maDanhMuc=cat.maDanhMuc,
            tieuDe=f"Tài liệu độc lập nháp {tag}",
            moTa="Chưa duyệt",
            loai="PDF",
            duongDanTep=ref_standalone_draft,
            trangThaiDuyet="DRAFT",
            trangThaiHienThi="HIDDEN",
            ngayTao=now,
            ngayCapNhat=now,
        )
        m_standalone_hidden = TaiLieu(
            maNhaCungCap=p1.maNhaCungCap,
            maDanhMuc=cat.maDanhMuc,
            tieuDe=f"Tài liệu độc lập ẩn {tag}",
            moTa="Đã ẩn",
            loai="PDF",
            duongDanTep=ref_standalone_hidden,
            trangThaiDuyet="APPROVED",
            trangThaiHienThi="HIDDEN",
            ngayTao=now,
            ngayCapNhat=now,
        )
        m_free_lesson = TaiLieu(
            maNhaCungCap=p1.maNhaCungCap,
            maKhoaHoc=free_course.maKhoaHoc,
            maBaiHoc=free_lesson.maBaiHoc,
            maDanhMuc=cat.maDanhMuc,
            tieuDe=f"Tài liệu bài học miễn phí {tag}",
            moTa="Đi theo quyền học khóa miễn phí",
            loai="PDF",
            duongDanTep=ref_free_lesson,
            trangThaiDuyet="APPROVED",
            trangThaiHienThi="VISIBLE",
            ngayTao=now,
            ngayCapNhat=now,
        )
        m_paid_lesson = TaiLieu(
            maNhaCungCap=p1.maNhaCungCap,
            maKhoaHoc=paid_course.maKhoaHoc,
            maBaiHoc=paid_lesson.maBaiHoc,
            maDanhMuc=cat.maDanhMuc,
            tieuDe=f"Tài liệu bài học trả phí {tag}",
            moTa="Đi theo quyền học khóa trả phí",
            loai="PDF",
            duongDanTep=ref_paid_lesson,
            trangThaiDuyet="APPROVED",
            trangThaiHienThi="VISIBLE",
            ngayTao=now,
            ngayCapNhat=now,
        )
        m_paid_unapproved = TaiLieu(
            maNhaCungCap=p1.maNhaCungCap,
            maKhoaHoc=paid_course.maKhoaHoc,
            maBaiHoc=paid_lesson.maBaiHoc,
            maDanhMuc=cat.maDanhMuc,
            tieuDe=f"Tài liệu bài học chưa duyệt {tag}",
            moTa="Pending dù khóa đã APPROVED",
            loai="PDF",
            duongDanTep=ref_paid_unapproved,
            trangThaiDuyet="PENDING",
            trangThaiHienThi="HIDDEN",
            ngayTao=now,
            ngayCapNhat=now,
        )
        db.add_all(
            [
                m_standalone_pub,
                m_standalone_draft,
                m_standalone_hidden,
                m_free_lesson,
                m_paid_lesson,
                m_paid_unapproved,
            ]
        )
        db.flush()
        created_materials.extend(
            [
                int(m_standalone_pub.maTaiLieu),
                int(m_standalone_draft.maTaiLieu),
                int(m_standalone_hidden.maTaiLieu),
                int(m_free_lesson.maTaiLieu),
                int(m_paid_lesson.maTaiLieu),
                int(m_paid_unapproved.maTaiLieu),
            ]
        )

        # Grant ACTIVE enrollment on paid_course ONLY to `learner`
        enr_paid = DangKyKhoaHoc(
            maNguoiDung=learner.maNguoiDung,
            maKhoaHoc=paid_course.maKhoaHoc,
            ngayDangKy=now,
            tienDo=Decimal("0"),
            trangThaiQuyenHoc="ACTIVE",
        )
        db.add(enr_paid)
        db.flush()
        created_enrollments.append(int(enr_paid.maDangKy))
        db.commit()

        env = {
            "tag": tag,
            "cat_id": int(cat.maDanhMuc),
            "learner_id": int(learner.maNguoiDung),
            "other_learner_id": int(other_learner.maNguoiDung),
            "tokens": {
                "learner": create_access_token(user_id=int(learner.maNguoiDung), password_hash=learner.matKhau).encoded,
                "other": create_access_token(user_id=int(other_learner.maNguoiDung), password_hash=other_learner.matKhau).encoded,
                "prov1": create_access_token(user_id=int(prov1_user.maNguoiDung), password_hash=prov1_user.matKhau).encoded,
                "prov2": create_access_token(user_id=int(prov2_user.maNguoiDung), password_hash=prov2_user.matKhau).encoded,
                "expert": create_access_token(user_id=int(expert_user.maNguoiDung), password_hash=expert_user.matKhau).encoded,
                "admin": create_access_token(user_id=int(admin_user.maNguoiDung), password_hash=admin_user.matKhau).encoded,
            },
            "courses": {
                "free": int(free_course.maKhoaHoc),
                "paid": int(paid_course.maKhoaHoc),
                "draft": int(draft_course.maKhoaHoc),
            },
            "lessons": {
                "free": int(free_lesson.maBaiHoc),
                "paid": int(paid_lesson.maBaiHoc),
                "draft": int(draft_lesson.maBaiHoc),
            },
            "materials": {
                "standalone_pub": int(m_standalone_pub.maTaiLieu),
                "standalone_draft": int(m_standalone_draft.maTaiLieu),
                "standalone_hidden": int(m_standalone_hidden.maTaiLieu),
                "free_lesson": int(m_free_lesson.maTaiLieu),
                "paid_lesson": int(m_paid_lesson.maTaiLieu),
                "paid_unapproved": int(m_paid_unapproved.maTaiLieu),
            },
            "enr_paid_id": int(enr_paid.maDangKy),
            "extra_materials": [],
        }

    def _override_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    recommendation_service.invalidate_recommendation_cache()
    try:
        yield TestClient(app), env, session_factory
    finally:
        app.dependency_overrides.pop(get_db, None)
        recommendation_service.invalidate_recommendation_cache()
        with session_factory() as db:
            all_mat_ids = created_materials + env["extra_materials"]
            if all_mat_ids:
                db.execute(delete(TaiLieu).where(TaiLieu.maTaiLieu.in_(all_mat_ids)))
            if created_enrollments or created_users:
                db.execute(
                    delete(DangKyKhoaHoc).where(
                        DangKyKhoaHoc.maNguoiDung.in_(created_users)
                    )
                )
            if created_lessons:
                db.execute(delete(BaiHoc).where(BaiHoc.maBaiHoc.in_(created_lessons)))
            if created_courses:
                db.execute(delete(KhoaHoc).where(KhoaHoc.maKhoaHoc.in_(created_courses)))
            if created_experts:
                db.execute(delete(ChuyenGia).where(ChuyenGia.maChuyenGia.in_(created_experts)))
            if created_providers:
                db.execute(
                    delete(NhaCungCapKhoaHoc).where(
                        NhaCungCapKhoaHoc.maNhaCungCap.in_(created_providers)
                    )
                )
            if created_users:
                db.execute(delete(NguoiDung).where(NguoiDung.maNguoiDung.in_(created_users)))
            db.commit()
        for ref in created_files:
            storage.delete(ref)


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_public_library_and_guest_standalone_access(test_env):
    client, env, _ = test_env
    mats = env["materials"]

    # 1. Public library strictly returns standalone APPROVED+VISIBLE only
    res = client.get("/api/materials", params={"query": env["tag"], "page_size": 50})
    assert res.status_code == 200
    body = res.json()
    ids = {item["maTaiLieu"] for item in body["items"]}
    assert mats["standalone_pub"] in ids
    assert mats["standalone_draft"] not in ids
    assert mats["standalone_hidden"] not in ids
    assert mats["free_lesson"] not in ids
    assert mats["paid_lesson"] not in ids
    assert mats["paid_unapproved"] not in ids

    # Every item returned in public catalog has no course/lesson link & exposes fileUrl to Guest
    pub_item = next(i for i in body["items"] if i["maTaiLieu"] == mats["standalone_pub"])
    assert pub_item["maKhoaHoc"] is None
    assert pub_item["maBaiHoc"] is None
    assert pub_item["duongDanTep"] == f"/api/materials/{mats['standalone_pub']}/file"

    # 2. Guest can read & download standalone public material directly
    detail = client.get(f"/api/materials/{mats['standalone_pub']}")
    assert detail.status_code == 200
    assert detail.json()["duongDanTep"] == f"/api/materials/{mats['standalone_pub']}/file"

    file_res = client.get(f"/api/materials/{mats['standalone_pub']}/file")
    assert file_res.status_code == 200
    assert file_res.content == b"%PDF-1.4 standalone-pub"

    # 3. Catalog summary visibleMaterials counts standalone only
    summary = client.get("/api/catalog/summary").json()
    all_pub = client.get("/api/materials", params={"page_size": 1}).json()
    assert summary["visibleMaterials"] == all_pub["total"]


def test_guest_and_unenrolled_blocked_on_unapproved_hidden_and_lesson_materials(test_env):
    client, env, _ = test_env
    mats = env["materials"]
    tok = env["tokens"]

    # Unapproved / hidden standalone: 404 detail, 401 guest /file, 403 learner /file
    for key in ("standalone_draft", "standalone_hidden", "paid_unapproved"):
        mid = mats[key]
        assert client.get(f"/api/materials/{mid}").status_code == 404
        assert client.get(f"/api/materials/{mid}/file").status_code == 401
        assert client.get(f"/api/materials/{mid}/file", headers=_auth(tok["learner"])).status_code == 403

    # Lesson-attached APPROVED+VISIBLE: Guest gets safe metadata (NO duongDanTep) & 401 on /file
    for key in ("free_lesson", "paid_lesson"):
        mid = mats[key]
        det = client.get(f"/api/materials/{mid}")
        assert det.status_code == 200
        assert det.json()["duongDanTep"] is None
        assert client.get(f"/api/materials/{mid}/file").status_code == 401

    # Unenrolled learner gets NO duongDanTep & 403 on /file for both free & paid courses
    for key in ("free_lesson", "paid_lesson"):
        mid = mats[key]
        det = client.get(f"/api/materials/{mid}", headers=_auth(tok["other"]))
        assert det.status_code == 200
        assert det.json()["duongDanTep"] is None
        assert client.get(f"/api/materials/{mid}/file", headers=_auth(tok["other"])).status_code == 403

    # Public course detail does NOT leak lesson materials to unenrolled user
    cdet = client.get(f"/api/courses/{env['courses']['paid']}", headers=_auth(tok["other"]))
    assert cdet.status_code == 200
    assert cdet.json()["baiHocs"] == []


def test_free_and_paid_enrollment_and_hidden_course_and_revocation(test_env):
    client, env, session_factory = test_env
    mats = env["materials"]
    tok = env["tokens"]

    # 1. Free course: unenrolled -> 403; enroll -> 200
    assert (
        client.get(f"/api/materials/{mats['free_lesson']}/file", headers=_auth(tok["learner"])).status_code
        == 403
    )
    enr_res = client.post(
        f"/api/courses/{env['courses']['free']}/enrollments",
        headers=_auth(tok["learner"]),
    )
    assert enr_res.status_code == 201
    ok_free = client.get(
        f"/api/materials/{mats['free_lesson']}/file",
        headers=_auth(tok["learner"]),
    )
    assert ok_free.status_code == 200
    assert ok_free.content == b"%PDF-1.4 free-lesson"

    # 2. Paid course: enrolled ACTIVE learner -> 200 on approved material, 403 on unapproved material
    ok_paid = client.get(
        f"/api/materials/{mats['paid_lesson']}/file",
        headers=_auth(tok["learner"]),
    )
    assert ok_paid.status_code == 200
    assert ok_paid.content == b"%PDF-1.4 paid-lesson"
    assert (
        client.get(f"/api/materials/{mats['paid_unapproved']}/file", headers=_auth(tok["learner"])).status_code
        == 403
    )

    # 3. Admin hides APPROVED paid course -> ACTIVE learner STILL accesses material & course recommendations!
    with session_factory() as db:
        c = db.get(KhoaHoc, env["courses"]["paid"])
        c.trangThaiHienThi = "HIDDEN"
        db.commit()

    still_ok = client.get(
        f"/api/materials/{mats['paid_lesson']}/file",
        headers=_auth(tok["learner"]),
    )
    assert still_ok.status_code == 200
    rec_hidden = client.get(
        "/api/recommendations/materials",
        params={"course_id": env["courses"]["paid"]},
        headers=_auth(tok["learner"]),
    )
    assert rec_hidden.status_code == 200
    assert any(i["maTaiLieu"] == mats["paid_lesson"] for i in rec_hidden.json()["items"])

    # Unenrolled user on hidden course gets 404 on detail & 403 on /file
    assert (
        client.get(f"/api/materials/{mats['paid_lesson']}", headers=_auth(tok["other"])).status_code
        == 404
    )
    assert (
        client.get(f"/api/materials/{mats['paid_lesson']}/file", headers=_auth(tok["other"])).status_code
        == 403
    )

    # 4. Revoke learner's enrollment -> immediate 403 on /file and course recommendations
    with session_factory() as db:
        e = db.get(DangKyKhoaHoc, env["enr_paid_id"])
        e.trangThaiQuyenHoc = "REVOKED"
        db.commit()

    assert (
        client.get(f"/api/materials/{mats['paid_lesson']}/file", headers=_auth(tok["learner"])).status_code
        == 403
    )
    assert (
        client.get(
            "/api/recommendations/materials",
            params={"course_id": env["courses"]["paid"]},
            headers=_auth(tok["learner"]),
        ).status_code
        == 403
    )


def test_provider_expert_admin_idor_and_write_hardening(test_env):
    client, env, session_factory = test_env
    mats = env["materials"]
    tok = env["tokens"]

    # Owning provider -> 200; other provider -> 403; unassigned expert -> 403; admin -> 200
    assert (
        client.get(f"/api/materials/{mats['standalone_draft']}/file", headers=_auth(tok["prov1"])).status_code
        == 200
    )
    assert (
        client.get(f"/api/materials/{mats['standalone_draft']}/file", headers=_auth(tok["prov2"])).status_code
        == 403
    )
    assert (
        client.get(f"/api/materials/{mats['standalone_draft']}/file", headers=_auth(tok["expert"])).status_code
        == 403
    )
    assert (
        client.get(f"/api/materials/{mats['standalone_draft']}/file", headers=_auth(tok["admin"])).status_code
        == 200
    )

    # Creating a lesson-attached material always starts DRAFT + HIDDEN
    create_res = client.post(
        f"/api/provider/courses/{env['courses']['draft']}/lessons/{env['lessons']['draft']}/materials",
        headers=_auth(tok["prov1"]),
        json={
            "tieuDe": f"New lesson mat {env['tag']}",
            "duongDanTep": "https://example.org/doc.pdf",
            "loai": "PDF",
        },
    )
    assert create_res.status_code == 201
    new_mat = create_res.json()
    env["extra_materials"].append(new_mat["maTaiLieu"])
    assert new_mat["trangThaiDuyet"] == "DRAFT"
    assert new_mat["trangThaiHienThi"] == "HIDDEN"

    # Unlinking from lesson/course NEVER auto-publishes
    unlink_res = client.put(
        f"/api/provider/materials/{new_mat['maTaiLieu']}",
        headers=_auth(tok["prov1"]),
        json={"maKhoaHoc": None, "maBaiHoc": None},
    )
    assert unlink_res.status_code == 200
    unlinked = unlink_res.json()
    assert unlinked["maKhoaHoc"] is None
    assert unlinked["maBaiHoc"] is None
    assert unlinked["trangThaiDuyet"] == "DRAFT"
    assert unlinked["trangThaiHienThi"] == "HIDDEN"


def test_recommendations_standalone_isolation(test_env):
    client, env, _ = test_env
    mats = env["materials"]
    tok = env["tokens"]

    # Standalone recommendation endpoint NEVER returns lesson-attached materials
    rec = client.get(
        "/api/recommendations/materials",
        params={"limit": 20},
        headers=_auth(tok["learner"]),
    )
    assert rec.status_code == 200
    for item in rec.json()["items"]:
        assert item["maKhoaHoc"] is None
        assert item["maBaiHoc"] is None

    # Similar materials for a lesson-attached material -> 404 (not in standalone library)
    sim_lesson = client.get(
        f"/api/materials/{mats['paid_lesson']}/similar",
        headers=_auth(tok["learner"]),
    )
    assert sim_lesson.status_code == 404

    # Similar materials for a standalone public material -> 200 and all results standalone
    sim_pub = client.get(
        f"/api/materials/{mats['standalone_pub']}/similar",
        headers=_auth(tok["learner"]),
    )
    assert sim_pub.status_code == 200
    for item in sim_pub.json():
        assert item["maKhoaHoc"] is None
        assert item["maBaiHoc"] is None
