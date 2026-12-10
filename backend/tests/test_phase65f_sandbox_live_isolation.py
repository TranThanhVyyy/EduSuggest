"""GĐ6.5F Regression tests: Sandbox/Live schema constraints, PAYMENT_MODE, Enrollment upgrade, Revenue & Refund isolation, Worker guard."""
from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
import pytest
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from config.config import get_settings
from config.schema_guard import REQUIRED_ALEMBIC_REVISION, verify_database_schema_compatibility
from models import DangKyKhoaHoc, DonHang, HoanTienNgoaiLe, KhoaHoc, NguoiDung, ThanhToan, VaiTro
from scripts.run_assignment_worker import REQUIRED_PRODUCTION_ALEMBIC_REVISION
from service.commerce_service import _evaluate_purchasability
from service.payment_providers import (
    gateway_to_payment_env,
    is_vnpay_sandbox_configured,
    resolve_payment_mode,
)


def _test_engine():
    base_url = get_settings().database_url.get_secret_value()
    db_name = os.environ.get("EDUSUGGEST_TEST_DB_NAME", "EduSuggest_phase4_test")
    return create_engine(base_url.rsplit("/", 1)[0] + f"/{db_name}", pool_pre_ping=True)


def test_schema_guard_and_assignment_worker_aligned_to_f6a7b8c9d0e1():
    assert REQUIRED_ALEMBIC_REVISION == "e1f2a3b4c5d6"
    assert REQUIRED_PRODUCTION_ALEMBIC_REVISION == REQUIRED_ALEMBIC_REVISION
    eng = _test_engine()
    try:
        res = verify_database_schema_compatibility(eng, require_marketplace_tables=True)
        assert res["compatible"] is True
        assert res["requiredRevision"] == REQUIRED_ALEMBIC_REVISION
        with eng.connect() as c:
            rev = c.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            assert rev == REQUIRED_ALEMBIC_REVISION
            tbl_count = c.execute(
                text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'")
            ).scalar_one()
            assert tbl_count == 46
    finally:
        eng.dispose()


def test_payment_mode_fail_closed_and_production_opt_in_guard(monkeypatch):
    s = get_settings()
    # 1. Production with credentials ONLY (no PAYMENT_MODE=SANDBOX / no ALLOW_PRODUCTION_VNPAY_SANDBOX) -> BLOCKED
    monkeypatch.setattr(s, "app_env", "production")
    monkeypatch.setattr(s, "payment_mode", "DISABLED")
    monkeypatch.setattr(s, "allow_production_vnpay_sandbox", False)
    monkeypatch.setattr(s, "vnpay_sandbox_enabled", True)
    monkeypatch.setattr(s, "vnpay_tmn_code", "1JAMBSNH")
    monkeypatch.setattr(s, "vnpay_hash_secret", SecretStr("TESTSECRET1234567890123456789012"))
    monkeypatch.setattr(s, "vnpay_return_url", "http://127.0.0.1:5173/payment/vnpay/return")
    monkeypatch.setattr(s, "vnpay_payment_url", "https://sandbox.vnpaytest.vn/paymentv2/vpcpay.html")
    assert resolve_payment_mode() == "DISABLED"
    assert is_vnpay_sandbox_configured() is False

    # 2. Production with PAYMENT_MODE=SANDBOX but allow_production_vnpay_sandbox=False -> STILL BLOCKED
    monkeypatch.setattr(s, "payment_mode", "SANDBOX")
    assert is_vnpay_sandbox_configured() is False

    # 3. Production with explicit PAYMENT_MODE=SANDBOX + allow_production_vnpay_sandbox=True -> ALLOWED
    monkeypatch.setattr(s, "allow_production_vnpay_sandbox", True)
    assert resolve_payment_mode() == "SANDBOX"
    assert is_vnpay_sandbox_configured() is True

    # 4. PAYMENT_MODE=LIVE NEVER accepts Sandbox provider or Sandbox credentials
    monkeypatch.setattr(s, "payment_mode", "LIVE")
    assert resolve_payment_mode() == "LIVE"
    assert is_vnpay_sandbox_configured() is False


def test_gateway_to_payment_env_mapping():
    assert gateway_to_payment_env("MOCK_SANDBOX") == "MOCK"
    assert gateway_to_payment_env("VNPAY_SANDBOX") == "SANDBOX"
    assert gateway_to_payment_env("VNPAY_LIVE") == "LIVE"


def test_sandbox_enrollment_does_not_block_future_live_purchase_but_blocks_duplicate_sandbox():
    course = KhoaHoc(
        maKhoaHoc=999999,
        tieuDe="Test Course",
        gia=Decimal("599000"),
        trangThaiDuyet="APPROVED",
        trangThaiHienThi="VISIBLE",
    )
    sandbox_enr = DangKyKhoaHoc(
        maNguoiDung=1,
        maKhoaHoc=999999,
        nguonCapQuyen="SANDBOX_PURCHASE",
        moiTruongThanhToan="SANDBOX",
        trangThaiQuyenHoc="ACTIVE",
    )
    # In SANDBOX mode -> already owned, cannot re-buy
    ok_sb, reason_sb, _, _ = _evaluate_purchasability(course, sandbox_enr, target_payment_env="SANDBOX")
    assert ok_sb is False
    assert "sở hữu" in (reason_sb or "")

    # In LIVE mode -> SANDBOX_PURCHASE MUST NOT block real-money LIVE purchase!
    ok_live, reason_live, price_live, is_re = _evaluate_purchasability(course, sandbox_enr, target_payment_env="LIVE")
    assert ok_live is True
    assert reason_live is None
    assert price_live == Decimal("599000")
    assert is_re is True

    # LEGACY enrollment ALWAYS blocks purchase even in LIVE mode
    legacy_enr = DangKyKhoaHoc(
        maNguoiDung=1,
        maKhoaHoc=999999,
        nguonCapQuyen="LEGACY",
        moiTruongThanhToan=None,
        trangThaiQuyenHoc="ACTIVE",
    )
    ok_leg, _, _, _ = _evaluate_purchasability(course, legacy_enr, target_payment_env="LIVE")
    assert ok_leg is False


def test_db_check_constraint_rejects_gateway_environment_mismatch():
    eng = _test_engine()
    SessionLocal = sessionmaker(bind=eng)
    now = datetime.now(UTC).replace(tzinfo=None)
    try:
        with SessionLocal() as db:
            user = db.query(NguoiDung).join(VaiTro).filter(VaiTro.tenVaiTro == "USER").first()
            assert user is not None
            order = DonHang(
                maSoDonHang=f"ORD-T-{uuid.uuid4().hex[:8].upper()}",
                maNguoiDung=user.maNguoiDung,
                nguonTao="BUY_NOW",
                tongTien=Decimal("100000"),
                donViTienTe="VND",
                trangThai="PENDING",
                moiTruongThanhToan="SANDBOX",
                khoaChongTrung=f"ord:test:{uuid.uuid4().hex[:10]}",
                hanThanhToan=now + timedelta(minutes=15),
                ngayTao=now,
                ngayCapNhat=now,
            )
            db.add(order)
            db.flush()

            # Attempt to insert VNPAY_SANDBOX with moiTruongThanhToan='LIVE' -> MUST fail DB CHECK!
            bad_pay = ThanhToan(
                maDonHang=order.maDonHang,
                maNguoiDung=user.maNguoiDung,
                congThanhToan="VNPAY_SANDBOX",
                moiTruongThanhToan="LIVE",
                maGiaoDichNoiBo=f"TXN-BAD-{uuid.uuid4().hex[:8]}",
                soTien=Decimal("100000"),
                donViTienTe="VND",
                trangThai="PENDING",
                khoaChongTrung=f"pay:bad:{uuid.uuid4().hex[:10]}",
                ngayTao=now,
                ngayCapNhat=now,
            )
            db.add(bad_pay)
            with pytest.raises(IntegrityError):
                db.flush()
            db.rollback()
    finally:
        eng.dispose()
