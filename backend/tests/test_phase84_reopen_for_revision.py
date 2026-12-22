"""GĐ8.4 / GĐ9 PostgreSQL targeted tests for reopen_provider_course_for_revision
and enrolled learner access preservation when Admin hides a course.

Strictly runs ONLY against EduSuggest_phase4_test (refuses to run on EduSuggest).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal
import os
import threading
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, delete, select, text
from sqlalchemy.orm import Session, sessionmaker

from config.config import get_settings
from config.database import get_db
from main import app
from models import (
    BaiHoc,
    ChiTietDonHang,
    DangKyKhoaHoc,
    DanhMuc,
    DonHang,
    HoanTienNgoaiLe,
    KhoaHoc,
    LichSuHocTap,
    NguoiDung,
    NhaCungCapKhoaHoc,
    SuKienThanhToan,
    TacVuDoiSoatThanhToan,
    ThanhToan,
    VaiTro,
)
from schemas.commerce import OrderCreateRequest
from service import (
    order_payment_service,
    quiz_service,
    recommendation_service,
    workflow_service,
)
from service.payment_providers import CallbackVerificationResult
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
)
from utils.security import create_access_token, hash_password


def _phase4_test_url() -> str:
    raw = os.environ.get("PHASE4_TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not raw:
        raw = get_settings().database_url.get_secret_value()
    if raw.endswith("/EduSuggest"):
        raw = raw.rsplit("/", 1)[0] + "/EduSuggest_phase4_test"
    if not raw.endswith("/EduSuggest_phase4_test"):
        pytest.skip("GĐ8.4/GĐ9 reopen tests require EduSuggest_phase4_test database.")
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


@pytest.fixture()
def test_env(session_factory):
    """Create isolated fixture entities per test and clean up strictly afterward."""
    tag = uuid.uuid4().hex[:8]
    created_user_ids: list[int] = []
    created_provider_ids: list[int] = []
    created_course_ids: list[int] = []
    created_order_ids: list[int] = []

    db = session_factory()
    try:
        roles = {
            r.tenVaiTro: r.maVaiTro
            for r in db.scalars(select(VaiTro)).all()
        }
        cat = db.scalars(select(DanhMuc).order_by(DanhMuc.maDanhMuc.asc())).first()
        assert cat is not None, "Test DB needs at least one DanhMuc."
        now = datetime.now(UTC).replace(tzinfo=None)
        pw = hash_password("TestPass123!")

        def make_user(role_name: str, suffix: str) -> NguoiDung:
            u = NguoiDung(
                tenTaiKhoan=f"g9_{suffix}_{tag}",
                email=f"g9_{suffix}_{tag}@test.local",
                matKhau=pw,
                hoTen=f"G9 {suffix} {tag}",
                maVaiTro=roles[role_name],
                trangThai="ACTIVE",
                batBuocDoiMatKhau=False,
            )
            db.add(u)
            db.flush()
            created_user_ids.append(int(u.maNguoiDung))
            return u

        owner_user = make_user("PROVIDER", "prov_owner")
        other_provider_user = make_user("PROVIDER", "prov_other")
        learner_user = make_user("USER", "learner")
        expert_user = make_user("EXPERT", "expert")
        admin_user = make_user("ADMIN", "admin")

        from models import NhaCungCapDanhMuc

        prov_owner = NhaCungCapKhoaHoc(
            maNguoiDung=owner_user.maNguoiDung,
            chuyenMon=f"IT Owner {tag}",
        )
        prov_other = NhaCungCapKhoaHoc(
            maNguoiDung=other_provider_user.maNguoiDung,
            chuyenMon=f"IT Other {tag}",
        )
        db.add_all([prov_owner, prov_other])
        db.flush()
        db.add(
            NhaCungCapDanhMuc(
                maNhaCungCap=prov_owner.maNhaCungCap,
                maDanhMuc=cat.maDanhMuc,
                trangThai="ACTIVE",
                ngayCapQuyen=now,
            )
        )
        db.flush()
        created_provider_ids.extend([int(prov_owner.maNhaCungCap), int(prov_other.maNhaCungCap)])

        def make_course(
            *,
            price: Decimal = Decimal("0"),
            approval: str = "APPROVED",
            visibility: str = "VISIBLE",
            title_suffix: str = "main",
        ) -> tuple[KhoaHoc, BaiHoc]:
            c = KhoaHoc(
                tieuDe=f"Khóa học G9 Reopen {title_suffix} {tag}",
                moTa="Nội dung khóa học chuẩn kiểm thử GĐ9.",
                trinhDo="CoBan",
                maDanhMuc=cat.maDanhMuc,
                maNhaCungCap=prov_owner.maNhaCungCap,
                gia=price,
                trangThaiDuyet=approval,
                trangThaiHienThi=visibility,
                ngayTao=now,
                ngayCapNhat=now,
            )
            db.add(c)
            db.flush()
            created_course_ids.append(int(c.maKhoaHoc))
            lesson = BaiHoc(
                maKhoaHoc=c.maKhoaHoc,
                tieuDe=f"Bài 1 {title_suffix}",
                noiDung="Lý thuyết cơ bản.",
                thuTu=1,
                thoiLuong=15,
                thoiLuongVideoGiay=120,
                yeuCauKiemTra=False,
            )
            db.add(lesson)
            db.flush()
            return c, lesson

        db.commit()

        def auth_headers(u: NguoiDung, _role_name: str) -> dict[str, str]:
            tok = create_access_token(u.maNguoiDung, u.matKhau).encoded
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
            "tag": tag,
            "db": db,
            "session_factory": session_factory,
            "client": client,
            "owner_user": owner_user,
            "other_provider_user": other_provider_user,
            "learner_user": learner_user,
            "expert_user": expert_user,
            "admin_user": admin_user,
            "prov_owner": prov_owner,
            "make_course": make_course,
            "auth_headers": auth_headers,
            "created_order_ids": created_order_ids,
        }
    finally:
        app.dependency_overrides.pop(get_db, None)
        db.close()
        cleanup = session_factory()
        try:
            if created_course_ids:
                order_ids = list(
                    cleanup.scalars(
                        select(ChiTietDonHang.maDonHang).where(
                            ChiTietDonHang.maKhoaHoc.in_(created_course_ids)
                        )
                    ).all()
                )
                all_oids = sorted(set(order_ids + created_order_ids))
                if all_oids:
                    pay_ids = list(
                        cleanup.scalars(
                            select(ThanhToan.maThanhToan).where(
                                ThanhToan.maDonHang.in_(all_oids)
                            )
                        ).all()
                    )
                    if pay_ids:
                        has_immutable_events = bool(
                            cleanup.scalar(
                                select(SuKienThanhToan.maSuKien)
                                .where(SuKienThanhToan.maThanhToan.in_(pay_ids))
                                .limit(1)
                            )
                        )
                        if has_immutable_events:
                            # Respect append-only financial audit ledger (SuKienThanhToan)
                            cleanup.commit()
                            return
                        cleanup.execute(
                            text('DELETE FROM "BaoCaoSuCoThanhToan" WHERE "maThanhToan" = ANY(:pids)'),
                            {"pids": pay_ids},
                        )
                        cleanup.execute(
                            delete(TacVuDoiSoatThanhToan).where(
                                TacVuDoiSoatThanhToan.maThanhToan.in_(pay_ids)
                            )
                        )
                        cleanup.execute(
                            delete(HoanTienNgoaiLe).where(
                                HoanTienNgoaiLe.maThanhToan.in_(pay_ids)
                            )
                        )
                        cleanup.execute(
                            delete(ThanhToan).where(ThanhToan.maThanhToan.in_(pay_ids))
                        )
                    cleanup.execute(
                        delete(ChiTietDonHang).where(ChiTietDonHang.maDonHang.in_(all_oids))
                    )
                    cleanup.execute(delete(DonHang).where(DonHang.maDonHang.in_(all_oids)))
                cleanup.execute(
                    delete(LichSuHocTap).where(LichSuHocTap.maKhoaHoc.in_(created_course_ids))
                )
                cleanup.execute(
                    delete(DangKyKhoaHoc).where(DangKyKhoaHoc.maKhoaHoc.in_(created_course_ids))
                )
                cleanup.execute(
                    delete(BaiHoc).where(BaiHoc.maKhoaHoc.in_(created_course_ids))
                )
                cleanup.execute(
                    delete(KhoaHoc).where(KhoaHoc.maKhoaHoc.in_(created_course_ids))
                )
            if created_provider_ids:
                cleanup.execute(
                    delete(NhaCungCapKhoaHoc).where(
                        NhaCungCapKhoaHoc.maNhaCungCap.in_(created_provider_ids)
                    )
                )
            if created_user_ids:
                cleanup.execute(
                    delete(NguoiDung).where(NguoiDung.maNguoiDung.in_(created_user_ids))
                )
            cleanup.commit()
        finally:
            cleanup.close()


def _insert_order_with_payment(
    db: Session,
    *,
    buyer_id: int,
    provider_id: int,
    course: KhoaHoc,
    order_status: str = "PENDING",
    expires_at: datetime,
    payment_status: str = "PENDING",
    da_thu_tien: bool = False,
    response_meta: dict | None = None,
) -> tuple[DonHang, ThanhToan]:
    now = datetime.now(UTC).replace(tzinfo=None)
    code = f"G9ORD{uuid.uuid4().hex[:10].upper()}"
    order = DonHang(
        maSoDonHang=code,
        maNguoiDung=buyer_id,
        tongTien=course.gia or Decimal("200000"),
        donViTienTe="VND",
        trangThai=order_status,
        nguonTao="BUY_NOW",
        moiTruongThanhToan="SANDBOX",
        khoaChongTrung=f"g9:idem:{uuid.uuid4().hex}",
        hanThanhToan=expires_at,
        ngayTao=now,
        ngayCapNhat=now,
    )
    db.add(order)
    db.flush()
    db.add(
        ChiTietDonHang(
            maDonHang=order.maDonHang,
            maKhoaHoc=course.maKhoaHoc,
            maNhaCungCap=provider_id,
            tieuDeSnapshot=course.tieuDe,
            giaTaiThoiDiemMua=course.gia or Decimal("200000"),
            ngayTao=now,
        )
    )
    payment = ThanhToan(
        maDonHang=order.maDonHang,
        maNguoiDung=buyer_id,
        maGiaoDichNoiBo=f"G9TXN{uuid.uuid4().hex[:10].upper()}",
        khoaChongTrung=f"g9:pay:{uuid.uuid4().hex}",
        congThanhToan="VNPAY_SANDBOX",
        moiTruongThanhToan="SANDBOX",
        soTien=course.gia or Decimal("200000"),
        donViTienTe="VND",
        trangThai=payment_status,
        daThuTien=da_thu_tien,
        duLieuPhanHoiAnToan=response_meta or {},
        ngayTao=now,
        ngayCapNhat=now,
    )
    db.add(payment)
    db.flush()
    return order, payment


# 1 & 2. RBAC & Ownership checks
def test_01_rbac_and_non_owner_provider_forbidden(test_env):
    db = test_env["db"]
    client = test_env["client"]
    course, _ = test_env["make_course"](title_suffix="rbac")
    db.commit()

    # Non-owning PROVIDER -> 403
    r_other = client.post(
        f"/api/provider/courses/{course.maKhoaHoc}/reopen-for-revision",
        headers=test_env["auth_headers"](test_env["other_provider_user"], "PROVIDER"),
    )
    assert r_other.status_code == 403

    # USER, EXPERT, ADMIN -> 403
    for key, role in (
        ("learner_user", "USER"),
        ("expert_user", "EXPERT"),
        ("admin_user", "ADMIN"),
    ):
        resp = client.post(
            f"/api/provider/courses/{course.maKhoaHoc}/reopen-for-revision",
            headers=test_env["auth_headers"](test_env[key], role),
        )
        assert resp.status_code == 403, f"Expected 403 for {role}, got {resp.status_code}"


# 3. Unexpired PENDING order -> 409 Conflict
def test_02_blocked_when_unexpired_pending_order_exists(test_env):
    db = test_env["db"]
    course, _ = test_env["make_course"](price=Decimal("300000"), title_suffix="pending_open")
    now = datetime.now(UTC).replace(tzinfo=None)
    _insert_order_with_payment(
        db,
        buyer_id=test_env["learner_user"].maNguoiDung,
        provider_id=test_env["prov_owner"].maNhaCungCap,
        course=course,
        order_status="PENDING",
        expires_at=now + timedelta(minutes=15),
    )
    db.commit()

    with pytest.raises(WorkflowConflictError):
        workflow_service.reopen_provider_course_for_revision(
            db, test_env["owner_user"].maNguoiDung, course.maKhoaHoc
        )


# 4. Expired PENDING order (no captured funds, no reconciliation) -> allowed
def test_03_allowed_when_only_expired_pending_order_exists(test_env):
    db = test_env["db"]
    course, _ = test_env["make_course"](price=Decimal("300000"), title_suffix="pending_exp")
    now = datetime.now(UTC).replace(tzinfo=None)
    _insert_order_with_payment(
        db,
        buyer_id=test_env["learner_user"].maNguoiDung,
        provider_id=test_env["prov_owner"].maNhaCungCap,
        course=course,
        order_status="PENDING",
        expires_at=now - timedelta(minutes=30),
        payment_status="PENDING",
        da_thu_tien=False,
    )
    db.commit()

    reopened = workflow_service.reopen_provider_course_for_revision(
        db, test_env["owner_user"].maNguoiDung, course.maKhoaHoc
    )
    assert reopened.trangThaiDuyet == "NEEDS_REVISION"
    assert reopened.trangThaiHienThi == "HIDDEN"


# 5. Active reconciliation task / open refund exception / captured payment -> 409 Conflict
def test_04_blocked_when_payment_under_reconciliation_or_captured(test_env):
    db = test_env["db"]
    now = datetime.now(UTC).replace(tzinfo=None)

    # Case 5a: Open TacVuDoiSoatThanhToan
    c1, _ = test_env["make_course"](price=Decimal("250000"), title_suffix="recon_task")
    o1, p1 = _insert_order_with_payment(
        db,
        buyer_id=test_env["learner_user"].maNguoiDung,
        provider_id=test_env["prov_owner"].maNhaCungCap,
        course=c1,
        order_status="EXPIRED",
        expires_at=now - timedelta(hours=1),
        payment_status="FAILED",
        da_thu_tien=False,
    )
    db.add(
        TacVuDoiSoatThanhToan(
            maDonHang=o1.maDonHang,
            maThanhToan=p1.maThanhToan,
            loaiTacVu="RETRY_CAPTURED_UNAPPLIED",
            trangThai="PENDING",
            khoaChongTrung=f"g9:recon:{uuid.uuid4().hex}",
            thoiDiemChayTiepTheo=now,
            ngayTao=now,
            ngayCapNhat=now,
        )
    )
    db.commit()
    with pytest.raises(WorkflowConflictError):
        workflow_service.reopen_provider_course_for_revision(
            db, test_env["owner_user"].maNguoiDung, c1.maKhoaHoc
        )

    # Case 5b: Captured funds with OPEN reconciliationStatus metadata
    c2, _ = test_env["make_course"](price=Decimal("250000"), title_suffix="recon_meta")
    _insert_order_with_payment(
        db,
        buyer_id=test_env["learner_user"].maNguoiDung,
        provider_id=test_env["prov_owner"].maNhaCungCap,
        course=c2,
        order_status="EXPIRED",
        expires_at=now - timedelta(hours=1),
        payment_status="PENDING",
        da_thu_tien=True,
        response_meta={"reconciliationRequired": True, "reconciliationStatus": "OPEN"},
    )
    db.commit()
    with pytest.raises(WorkflowConflictError):
        workflow_service.reopen_provider_course_for_revision(
            db, test_env["owner_user"].maNguoiDung, c2.maKhoaHoc
        )


# 6. Late payment callback arriving after course reopened -> goes to reconciliation, NO enrollment granted
def test_05_late_payment_callback_after_reopen_records_reconciliation_not_enrollment(test_env):
    db = test_env["db"]
    now = datetime.now(UTC).replace(tzinfo=None)
    course, _ = test_env["make_course"](price=Decimal("350000"), title_suffix="late_cb")
    order, payment = _insert_order_with_payment(
        db,
        buyer_id=test_env["learner_user"].maNguoiDung,
        provider_id=test_env["prov_owner"].maNhaCungCap,
        course=course,
        order_status="PENDING",
        expires_at=now - timedelta(minutes=10),
        payment_status="PENDING",
        da_thu_tien=False,
    )
    db.commit()

    # Provider safely reopens because order already expired and no funds captured
    reopened = workflow_service.reopen_provider_course_for_revision(
        db, test_env["owner_user"].maNguoiDung, course.maKhoaHoc
    )
    assert reopened.trangThaiDuyet == "NEEDS_REVISION"
    assert reopened.trangThaiHienThi == "HIDDEN"

    # Late successful gateway callback arrives afterwards
    verified = CallbackVerificationResult(
        gateway="VNPAY_SANDBOX",
        is_simulated=True,
        internal_txn_ref=payment.maGiaoDichNoiBo,
        gateway_txn_id=f"VNP{uuid.uuid4().hex[:8].upper()}",
        order_id=order.maDonHang,
        amount=Decimal("350000"),
        currency="VND",
        outcome="PAID",
        response_code="00",
        signature_valid=True,
        safe_payload={"vnp_ResponseCode": "00"},
    )
    cb_resp = order_payment_service._apply_verified_callback(
        db, verified, expected_gateway="VNPAY_SANDBOX"
    )
    assert cb_resp.canDoiSoat is True

    # Strictly NO ACTIVE enrollment granted on the under-revision course
    enr = db.scalar(
        select(DangKyKhoaHoc).where(
            DangKyKhoaHoc.maNguoiDung == test_env["learner_user"].maNguoiDung,
            DangKyKhoaHoc.maKhoaHoc == course.maKhoaHoc,
        )
    )
    assert enr is None


# 7. Active enrollment including 100%-completed learner -> 409 Conflict
def test_06_blocked_when_active_completed_learner_exists(test_env):
    db = test_env["db"]
    now = datetime.now(UTC).replace(tzinfo=None)
    course, _ = test_env["make_course"](price=Decimal("0"), title_suffix="completed_enr")
    db.add(
        DangKyKhoaHoc(
            maNguoiDung=test_env["learner_user"].maNguoiDung,
            maKhoaHoc=course.maKhoaHoc,
            trangThaiQuyenHoc="ACTIVE",
            nguonCapQuyen="FREE",
            tienDo=Decimal("100.00"),
            ngayDangKy=now,
            ngayHoanThanh=now,
        )
    )
    db.commit()

    with pytest.raises(WorkflowConflictError):
        workflow_service.reopen_provider_course_for_revision(
            db, test_env["owner_user"].maNguoiDung, course.maKhoaHoc
        )


# 8. Two concurrent reopen requests -> exactly 1 succeeds, 1 raises 409
def test_07_concurrent_reopen_requests_only_one_succeeds(test_env):
    db = test_env["db"]
    sf = test_env["session_factory"]
    course, _ = test_env["make_course"](title_suffix="conc_reopen")
    db.commit()

    barrier = threading.Barrier(2)
    owner_uid = test_env["owner_user"].maNguoiDung
    cid = course.maKhoaHoc

    def worker():
        s = sf()
        try:
            barrier.wait(timeout=5)
            workflow_service.reopen_provider_course_for_revision(s, owner_uid, cid)
            return "OK"
        except WorkflowConflictError:
            return "CONFLICT"
        finally:
            s.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: worker(), range(2)))

    assert results.count("OK") == 1
    assert results.count("CONFLICT") == 1


# 9. Concurrent learner enrollment/purchase vs provider reopen -> mutually exclusive invariant
def test_08_concurrent_enroll_and_reopen_never_violates_invariant(test_env):
    db = test_env["db"]
    sf = test_env["session_factory"]
    course, _ = test_env["make_course"](price=Decimal("0"), title_suffix="conc_enroll")
    db.commit()

    barrier = threading.Barrier(2)
    owner_uid = test_env["owner_user"].maNguoiDung
    learner_uid = test_env["learner_user"].maNguoiDung
    cid = course.maKhoaHoc

    def do_reopen():
        s = sf()
        try:
            barrier.wait(timeout=5)
            workflow_service.reopen_provider_course_for_revision(s, owner_uid, cid)
            return "REOPENED"
        except WorkflowConflictError:
            return "REOPEN_BLOCKED"
        finally:
            s.close()

    def do_enroll():
        s = sf()
        try:
            barrier.wait(timeout=5)
            workflow_service.enroll_user_in_course(s, learner_uid, cid)
            return "ENROLLED"
        except (WorkflowNotFoundError, WorkflowConflictError):
            return "ENROLL_BLOCKED"
        finally:
            s.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(do_reopen)
        f2 = pool.submit(do_enroll)
        r_reopen, r_enroll = f1.result(), f2.result()

    # Strictly NEVER both succeed!
    assert not (r_reopen == "REOPENED" and r_enroll == "ENROLLED")

    verify_db = sf()
    try:
        c_state = verify_db.get(KhoaHoc, cid)
        active_cnt = int(
            verify_db.scalar(
                select(text("count(*)")).select_from(DangKyKhoaHoc).where(
                    DangKyKhoaHoc.maKhoaHoc == cid,
                    DangKyKhoaHoc.trangThaiQuyenHoc == "ACTIVE",
                )
            )
            or 0
        )
        if c_state.trangThaiDuyet == "NEEDS_REVISION":
            assert active_cnt == 0
        else:
            assert c_state.trangThaiDuyet == "APPROVED" and active_cnt == 1
    finally:
        verify_db.close()


# 9b. Concurrent paid create_order vs provider reopen -> mutually exclusive invariant
def test_09_concurrent_create_order_and_reopen_never_violates_invariant(test_env):
    db = test_env["db"]
    sf = test_env["session_factory"]
    course, _ = test_env["make_course"](price=Decimal("400000"), title_suffix="conc_order")
    db.commit()

    barrier = threading.Barrier(2)
    owner_uid = test_env["owner_user"].maNguoiDung
    learner_uid = test_env["learner_user"].maNguoiDung
    cid = course.maKhoaHoc

    def do_reopen():
        s = sf()
        try:
            barrier.wait(timeout=5)
            workflow_service.reopen_provider_course_for_revision(s, owner_uid, cid)
            return "REOPENED"
        except WorkflowConflictError:
            return "REOPEN_BLOCKED"
        finally:
            s.close()

    def do_order():
        s = sf()
        try:
            learner = s.get(NguoiDung, learner_uid)
            barrier.wait(timeout=5)
            order_resp, _ = order_payment_service.create_order(
                s,
                learner,
                OrderCreateRequest(nguonTao="BUY_NOW", maKhoaHoc=cid),
                idempotency_key=f"g9-conc-ord-{uuid.uuid4().hex}",
            )
            test_env["created_order_ids"].append(int(order_resp.maDonHang))
            return "ORDERED"
        except Exception:
            return "ORDER_BLOCKED"
        finally:
            s.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(do_reopen)
        f2 = pool.submit(do_order)
        r_reopen, r_order = f1.result(), f2.result()

    assert not (r_reopen == "REOPENED" and r_order == "ORDERED")


# 10. Rollback transaction cleanly when commit fails
def test_10_rollback_on_commit_error_leaves_course_unchanged(test_env):
    db = test_env["db"]
    sf = test_env["session_factory"]
    course, _ = test_env["make_course"](title_suffix="rollback")
    db.commit()

    s = sf()
    try:
        with patch.object(s, "commit", side_effect=RuntimeError("Simulated DB commit failure")):
            with pytest.raises(RuntimeError, match="Simulated DB commit failure"):
                workflow_service.reopen_provider_course_for_revision(
                    s, test_env["owner_user"].maNguoiDung, course.maKhoaHoc
                )
    finally:
        s.close()

    check = sf()
    try:
        persisted = check.get(KhoaHoc, course.maKhoaHoc)
        assert persisted.trangThaiDuyet == "APPROVED"
        assert persisted.trangThaiHienThi == "VISIBLE"
    finally:
        check.close()


# 11. Cache invalidation & exclusion from catalog/recommendations after reopen
def test_11_reopen_invalidates_recommendation_cache_and_hides_from_catalog(test_env):
    db = test_env["db"]
    course, _ = test_env["make_course"](title_suffix="cache_inv")
    db.commit()

    # Warm public lookup
    assert workflow_service.get_user_course(db, course.maKhoaHoc).maKhoaHoc == course.maKhoaHoc

    with patch.object(
        recommendation_service,
        "invalidate_recommendation_cache",
        wraps=recommendation_service.invalidate_recommendation_cache,
    ) as spy_inv:
        workflow_service.reopen_provider_course_for_revision(
            db, test_env["owner_user"].maNguoiDung, course.maKhoaHoc
        )
        assert spy_inv.called

    # Excluded from public catalog lookup
    with pytest.raises(WorkflowNotFoundError):
        workflow_service.get_user_course(db, course.maKhoaHoc)


# 12. Existing ACTIVE learner continues learning & taking quiz when Admin hides course (APPROVED + HIDDEN)
def test_12_enrolled_learner_keeps_access_when_admin_hides_approved_course(test_env):
    db = test_env["db"]
    now = datetime.now(UTC).replace(tzinfo=None)
    course, lesson = test_env["make_course"](price=Decimal("199000"), title_suffix="admin_hide")
    db.add(
        DangKyKhoaHoc(
            maNguoiDung=test_env["learner_user"].maNguoiDung,
            maKhoaHoc=course.maKhoaHoc,
            trangThaiQuyenHoc="ACTIVE",
            nguonCapQuyen="PURCHASE",
            moiTruongThanhToan="SANDBOX",
            tienDo=Decimal("0.00"),
            ngayDangKy=now,
        )
    )
    db.commit()

    # Admin hides course from public catalog (APPROVED + HIDDEN)
    workflow_service.set_course_visibility(db, course.maKhoaHoc, "HIDDEN")

    # Public catalog blocks new visitors/buyers
    with pytest.raises(WorkflowNotFoundError):
        workflow_service.get_user_course(db, course.maKhoaHoc)

    # Enrolled learner STILL accesses learning view, updates progress, checks progress, and loads quiz
    learner_uid = test_env["learner_user"].maNguoiDung
    learning_course, _ = workflow_service.get_user_learning_course(
        db, learner_uid, course.maKhoaHoc
    )
    assert learning_course.maKhoaHoc == course.maKhoaHoc

    prog = workflow_service.update_user_lesson_progress(
        db,
        learner_uid,
        course.maKhoaHoc,
        lesson.maBaiHoc,
        vi_tri_xem_cuoi_giay=60,
    )
    assert prog["viTriXaNhatGiay"] == 60

    total, completed, pct, _ = workflow_service.get_user_progress(
        db, learner_uid, course.maKhoaHoc
    )
    assert total == 1 and completed == 0 and pct == 0

    quiz_payload = quiz_service.get_active_lesson_quiz_for_learner(
        db, learner_uid, course.maKhoaHoc, lesson.maBaiHoc
    )
    assert quiz_payload["hasQuiz"] is False

    # Non-enrolled user is strictly denied learning access (403 Forbidden)
    with pytest.raises(WorkflowForbiddenError):
        workflow_service.get_user_learning_course(
            db, test_env["other_provider_user"].maNguoiDung, course.maKhoaHoc
        )
