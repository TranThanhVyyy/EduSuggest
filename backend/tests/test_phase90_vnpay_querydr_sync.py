"""GĐ9 P0 PostgreSQL targeted tests for server-to-server VNPay QueryDR verification
(POST /api/orders/{order_id}/verify-payment).

Strictly runs ONLY against EduSuggest_phase4_test (refuses to run on EduSuggest).
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
import os
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

from config.config import get_settings
from config.database import get_db
from main import app
from models import (
    BaiHoc,
    ChiTietDonHang,
    DangKyKhoaHoc,
    DanhMuc,
    DonHang,
    KhoaHoc,
    NguoiDung,
    NhaCungCapKhoaHoc,
    PhanChiaDoanhThu,
    ThanhToan,
    VaiTro,
)
from service import order_payment_service, payment_providers
from utils.security import create_access_token, hash_password


def _phase4_test_url() -> str:
    raw = os.environ.get("PHASE4_TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not raw:
        raw = get_settings().database_url.get_secret_value()
    if raw.endswith("/EduSuggest"):
        raw = raw.rsplit("/", 1)[0] + "/EduSuggest_phase4_test"
    if not raw.endswith("/EduSuggest_phase4_test"):
        pytest.skip("GĐ9 VNPay QueryDR tests require EduSuggest_phase4_test database.")
    return raw


@pytest.fixture(scope="module")
def pg_engine():
    url = _phase4_test_url()
    engine = create_engine(url, pool_pre_ping=True)
    with engine.connect() as conn:
        db_name = conn.execute(text("SELECT current_database()")).scalar_one()
        assert db_name == "EduSuggest_phase4_test", f"Refusing to run on {db_name}"
    yield engine
    engine.dispose()


@pytest.fixture()
def vnpay_env(pg_engine, monkeypatch):
    monkeypatch.setenv("PAYMENT_MODE", "SANDBOX")
    monkeypatch.setenv("VNPAY_SANDBOX_ENABLED", "True")
    monkeypatch.setenv("ALLOW_PRODUCTION_VNPAY_SANDBOX", "True")
    monkeypatch.setenv("VNPAY_TMN_CODE", "TESTTMN1")
    monkeypatch.setenv("VNPAY_HASH_SECRET", "TESTSECRETKEY1234567890ABCDEF123456")
    monkeypatch.setenv("VNPAY_RETURN_URL", "http://localhost:5173/payment/vnpay/return")
    get_settings.cache_clear()

    SessionLocal = sessionmaker(bind=pg_engine, autocommit=False, autoflush=False)
    db = SessionLocal()
    tag = uuid.uuid4().hex[:8]
    now = datetime.now(UTC).replace(tzinfo=None)
    roles = {r.tenVaiTro: r.maVaiTro for r in db.scalars(select(VaiTro)).all()}
    cat = db.scalars(select(DanhMuc).order_by(DanhMuc.maDanhMuc.asc())).first()
    pw = hash_password("TestPass123!")

    def make_user(role_name: str, suffix: str) -> NguoiDung:
        u = NguoiDung(
            tenTaiKhoan=f"g9qdr_{suffix}_{tag}",
            email=f"g9qdr_{suffix}_{tag}@test.local",
            matKhau=pw,
            hoTen=f"G9 QDR {suffix}",
            maVaiTro=roles[role_name],
            trangThai="ACTIVE",
            batBuocDoiMatKhau=False,
        )
        db.add(u)
        db.flush()
        return u

    prov_u = make_user("PROVIDER", "prov")
    buyer = make_user("USER", "buyer")
    other_buyer = make_user("USER", "other")
    prov = NhaCungCapKhoaHoc(maNguoiDung=prov_u.maNguoiDung, chuyenMon="Mobile")
    db.add(prov)
    db.flush()

    course = KhoaHoc(
        tieuDe=f"Khóa học G9 QueryDR {tag}",
        moTa="Khóa học kiểm thử QueryDR VNPAY.",
        trinhDo="CoBan",
        maDanhMuc=cat.maDanhMuc,
        maNhaCungCap=prov.maNhaCungCap,
        gia=Decimal("399000"),
        trangThaiDuyet="APPROVED",
        trangThaiHienThi="VISIBLE",
        ngayTao=now,
        ngayCapNhat=now,
    )
    db.add(course)
    db.flush()
    db.add(
        BaiHoc(
            maKhoaHoc=course.maKhoaHoc,
            tieuDe="Bài 1",
            noiDung="Nội dung",
            thuTu=1,
            thoiLuong=10,
        )
    )
    db.commit()

    def make_pending_order(*, expired: bool = False) -> tuple[DonHang, ThanhToan]:
        exp = now - timedelta(minutes=20) if expired else now + timedelta(minutes=15)
        ord_row = DonHang(
            maSoDonHang=f"G9QDR{uuid.uuid4().hex[:10].upper()}",
            maNguoiDung=buyer.maNguoiDung,
            tongTien=Decimal("399000"),
            donViTienTe="VND",
            trangThai="PENDING",
            nguonTao="BUY_NOW",
            moiTruongThanhToan="SANDBOX",
            khoaChongTrung=f"g9qdr:ord:{uuid.uuid4().hex}",
            hanThanhToan=exp,
            ngayTao=now,
            ngayCapNhat=now,
        )
        db.add(ord_row)
        db.flush()
        db.add(
            ChiTietDonHang(
                maDonHang=ord_row.maDonHang,
                maKhoaHoc=course.maKhoaHoc,
                maNhaCungCap=prov.maNhaCungCap,
                tieuDeSnapshot=course.tieuDe,
                giaTaiThoiDiemMua=Decimal("399000"),
                ngayTao=now,
            )
        )
        pay_row = ThanhToan(
            maDonHang=ord_row.maDonHang,
            maNguoiDung=buyer.maNguoiDung,
            maGiaoDichNoiBo=f"G9TXN{uuid.uuid4().hex[:10].upper()}",
            khoaChongTrung=f"g9qdr:pay:{uuid.uuid4().hex}",
            congThanhToan="VNPAY_SANDBOX",
            moiTruongThanhToan="SANDBOX",
            soTien=Decimal("399000"),
            donViTienTe="VND",
            trangThai="PENDING",
            daThuTien=False,
            duLieuPhanHoiAnToan={"stage": "INITIATED"},
            ngayTao=now,
            ngayCapNhat=now,
        )
        db.add(pay_row)
        db.commit()
        return ord_row, pay_row

    def override_get_db():
        s = SessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    def auth_headers(u: NguoiDung) -> dict[str, str]:
        return {"Authorization": f"Bearer {create_access_token(u.maNguoiDung, u.matKhau).encoded}"}

    try:
        yield {
            "db": db,
            "client": client,
            "buyer": buyer,
            "other_buyer": other_buyer,
            "course": course,
            "make_pending_order": make_pending_order,
            "auth_headers": auth_headers,
        }
    finally:
        app.dependency_overrides.pop(get_db, None)
        db.close()
        get_settings.cache_clear()


def test_01_querydr_paid_promotes_order_grants_enrollment_and_splits_revenue(vnpay_env):
    db = vnpay_env["db"]
    client = vnpay_env["client"]
    order, payment = vnpay_env["make_pending_order"](expired=False)

    mock_qdr = {
        "signature_valid": True,
        "response_code": "00",
        "transaction_status": "00",
        "amount_vnd": Decimal("399000"),
        "gateway_txn_id": f"VNP{uuid.uuid4().hex[:10].upper()}",
        "message": "Success",
        "safe_payload": {"vnp_ResponseCode": "00", "vnp_TransactionStatus": "00"},
    }
    with patch.object(payment_providers, "execute_vnpay_querydr", return_value=mock_qdr):
        r1 = client.post(
            f"/api/orders/{order.maDonHang}/verify-payment",
            headers=vnpay_env["auth_headers"](vnpay_env["buyer"]),
        )
        assert r1.status_code == 200, r1.text
        assert r1.json()["trangThai"] == "PAID"

        # Idempotent replay -> stays PAID without duplicate enrollment or revenue ledger
        r2 = client.post(
            f"/api/orders/{order.maDonHang}/verify-payment",
            headers=vnpay_env["auth_headers"](vnpay_env["buyer"]),
        )
        assert r2.status_code == 200
        assert r2.json()["trangThai"] == "PAID"

    db.expire_all()
    enr = db.scalar(
        select(DangKyKhoaHoc).where(
            DangKyKhoaHoc.maNguoiDung == vnpay_env["buyer"].maNguoiDung,
            DangKyKhoaHoc.maKhoaHoc == vnpay_env["course"].maKhoaHoc,
            DangKyKhoaHoc.trangThaiQuyenHoc == "ACTIVE",
        )
    )
    assert enr is not None
    splits = list(
        db.scalars(
            select(PhanChiaDoanhThu).where(PhanChiaDoanhThu.maDonHang == order.maDonHang)
        ).all()
    )
    # Per-beneficiary M4 ledger rows (PROVIDER 80% + PLATFORM 20% when NO_ELIGIBLE_EXPERT)
    assert len(splits) == 2
    assert sum(Decimal(sp.soTienPhanChia) for sp in splits) == Decimal("399000")


def test_02_querydr_invalid_signature_fails_closed_no_enrollment(vnpay_env):
    db = vnpay_env["db"]
    client = vnpay_env["client"]
    order, _ = vnpay_env["make_pending_order"](expired=False)

    mock_qdr = {
        "signature_valid": False,
        "response_code": "00",
        "transaction_status": "00",
        "amount_vnd": Decimal("399000"),
        "gateway_txn_id": "VNPFAKE",
        "message": "Tampered",
        "safe_payload": {},
    }
    with patch.object(payment_providers, "execute_vnpay_querydr", return_value=mock_qdr):
        r = client.post(
            f"/api/orders/{order.maDonHang}/verify-payment",
            headers=vnpay_env["auth_headers"](vnpay_env["buyer"]),
        )
        assert r.status_code == 200
        assert r.json()["trangThai"] == "PENDING"

    db.expire_all()
    enr = db.scalar(
        select(DangKyKhoaHoc).where(
            DangKyKhoaHoc.maNguoiDung == vnpay_env["buyer"].maNguoiDung,
            DangKyKhoaHoc.maKhoaHoc == vnpay_env["course"].maKhoaHoc,
        )
    )
    assert enr is None


def test_03_querydr_failed_status_marks_order_failed_not_stuck_pending(vnpay_env):
    client = vnpay_env["client"]
    order, _ = vnpay_env["make_pending_order"](expired=False)

    mock_qdr = {
        "signature_valid": True,
        "response_code": "00",
        "transaction_status": "02",
        "amount_vnd": Decimal("399000"),
        "gateway_txn_id": f"VNPF{uuid.uuid4().hex[:8].upper()}",
        "message": "Transaction failed",
        "safe_payload": {"vnp_TransactionStatus": "02"},
    }
    with patch.object(payment_providers, "execute_vnpay_querydr", return_value=mock_qdr):
        r = client.post(
            f"/api/orders/{order.maDonHang}/verify-payment",
            headers=vnpay_env["auth_headers"](vnpay_env["buyer"]),
        )
        assert r.status_code == 200
        assert r.json()["trangThai"] == "FAILED"


def test_04_querydr_expired_unpaid_order_transitions_to_expired(vnpay_env):
    client = vnpay_env["client"]
    order, _ = vnpay_env["make_pending_order"](expired=True)

    mock_qdr = {
        "signature_valid": False,
        "response_code": "91",
        "transaction_status": "",
        "amount_vnd": None,
        "gateway_txn_id": None,
        "message": "Transaction not found",
        "safe_payload": {"vnp_ResponseCode": "91"},
    }
    with patch.object(payment_providers, "execute_vnpay_querydr", return_value=mock_qdr):
        r = client.post(
            f"/api/orders/{order.maDonHang}/verify-payment",
            headers=vnpay_env["auth_headers"](vnpay_env["buyer"]),
        )
        assert r.status_code == 200
        assert r.json()["trangThai"] == "EXPIRED"


def test_05_other_user_cannot_verify_someone_elses_order_idor_blocked(vnpay_env):
    client = vnpay_env["client"]
    order, _ = vnpay_env["make_pending_order"](expired=False)

    r = client.post(
        f"/api/orders/{order.maDonHang}/verify-payment",
        headers=vnpay_env["auth_headers"](vnpay_env["other_buyer"]),
    )
    assert r.status_code in (403, 404)


def test_06_querydr_code_99_never_marks_expired_or_failed_and_enforces_cooldown(vnpay_env):
    client = vnpay_env["client"]
    order, _ = vnpay_env["make_pending_order"](expired=True)
    order_payment_service._querydr_last_called_at.pop(int(order.maDonHang), None)

    mock_qdr = {
        "signature_valid": False,
        "response_code": "99",
        "transaction_status": "",
        "amount_vnd": None,
        "gateway_txn_id": None,
        "message": "Unexpected error",
        "safe_payload": {"vnp_ResponseCode": "99"},
    }
    with patch.object(payment_providers, "execute_vnpay_querydr", return_value=mock_qdr) as spy_qdr:
        r1 = client.post(
            f"/api/orders/{order.maDonHang}/verify-payment",
            headers=vnpay_env["auth_headers"](vnpay_env["buyer"]),
        )
        assert r1.status_code == 200
        # Strictly NEVER mark EXPIRED or FAILED on indeterminate ResponseCode=99
        assert r1.json()["trangThai"] == "PENDING"
        assert spy_qdr.call_count == 1

        # Immediate second call within cooldown must NOT hit VNPay again
        r2 = client.post(
            f"/api/orders/{order.maDonHang}/verify-payment",
            headers=vnpay_env["auth_headers"](vnpay_env["buyer"]),
        )
        assert r2.status_code == 200
        assert spy_qdr.call_count == 1


def test_07_expired_order_with_captured_querydr_00_opens_reconciliation_never_dropped(vnpay_env):
    db = vnpay_env["db"]
    client = vnpay_env["client"]
    order, payment = vnpay_env["make_pending_order"](expired=True)
    order_payment_service._querydr_last_called_at.pop(int(order.maDonHang), None)

    mock_qdr = {
        "signature_valid": True,
        "response_code": "00",
        "transaction_status": "00",
        "amount_vnd": Decimal("399000"),
        "gateway_txn_id": f"VNPL{uuid.uuid4().hex[:8].upper()}",
        "message": "Success",
        "safe_payload": {"vnp_ResponseCode": "00", "vnp_TransactionStatus": "00"},
    }
    with patch.object(payment_providers, "execute_vnpay_querydr", return_value=mock_qdr):
        r = client.post(
            f"/api/orders/{order.maDonHang}/verify-payment",
            headers=vnpay_env["auth_headers"](vnpay_env["buyer"]),
        )
        assert r.status_code == 200

    db.expire_all()
    refreshed_pay = db.get(ThanhToan, payment.maThanhToan)
    # Captured funds on an expired order MUST be preserved for reconciliation (daThuTien=True)
    assert refreshed_pay.daThuTien is True
    assert bool((refreshed_pay.duLieuPhanHoiAnToan or {}).get("reconciliationRequired")) is True


def _signed_vnpay_return_params(txn_ref: str, amount_vnd: Decimal, *, txn_no: str, resp_code: str = "00", txn_status: str = "00") -> dict[str, str]:
    params = {
        "vnp_Amount": str(int(amount_vnd) * 100),
        "vnp_BankCode": "NCB",
        "vnp_CardType": "ATM",
        "vnp_OrderInfo": "Thanh toan test",
        "vnp_PayDate": "20261212011000",
        "vnp_ResponseCode": resp_code,
        "vnp_TmnCode": "TESTTMN1",
        "vnp_TransactionNo": txn_no,
        "vnp_TransactionStatus": txn_status,
        "vnp_TxnRef": txn_ref,
    }
    hash_data = payment_providers.build_vnpay_hash_data(params)
    params["vnp_SecureHash"] = payment_providers.compute_vnpay_hmac_sha512(
        hash_data, "TESTSECRETKEY1234567890ABCDEF123456"
    )
    return params


def test_08_sandbox_return_settlement_when_flag_enabled(vnpay_env, monkeypatch):
    monkeypatch.setenv("ALLOW_SANDBOX_RETURN_SETTLEMENT", "True")
    db = vnpay_env["db"]
    client = vnpay_env["client"]
    order, payment = vnpay_env["make_pending_order"](expired=False)

    # Tampered signature -> rejected, order stays PENDING
    bad = _signed_vnpay_return_params(payment.maGiaoDichNoiBo, Decimal("399000"), txn_no=f"VNPB{uuid.uuid4().hex[:6]}")
    bad["vnp_Amount"] = "10000"
    r_bad = client.get("/api/payments/vnpay/return", params=bad, headers=vnpay_env["auth_headers"](vnpay_env["buyer"]))
    assert r_bad.status_code == 200
    assert r_bad.json()["signatureValid"] is False

    # Valid HMAC-SHA512 signed 00/00 -> settles to PAID + ACTIVE enrollment
    ok = _signed_vnpay_return_params(payment.maGiaoDichNoiBo, Decimal("399000"), txn_no=f"VNPK{uuid.uuid4().hex[:6]}")
    r_ok = client.get("/api/payments/vnpay/return", params=ok, headers=vnpay_env["auth_headers"](vnpay_env["buyer"]))
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["signatureValid"] is True
    assert body["trangThaiDonHangHienTai"] == "PAID"

    db.expire_all()
    assert db.get(DonHang, order.maDonHang).trangThai == "PAID"


def test_09_sandbox_return_stays_readonly_when_flag_disabled(vnpay_env, monkeypatch):
    monkeypatch.delenv("ALLOW_SANDBOX_RETURN_SETTLEMENT", raising=False)
    db = vnpay_env["db"]
    client = vnpay_env["client"]
    order, payment = vnpay_env["make_pending_order"](expired=False)

    ok = _signed_vnpay_return_params(payment.maGiaoDichNoiBo, Decimal("399000"), txn_no=f"VNPR{uuid.uuid4().hex[:6]}")
    r_ok = client.get("/api/payments/vnpay/return", params=ok, headers=vnpay_env["auth_headers"](vnpay_env["buyer"]))
    assert r_ok.status_code == 200
    assert r_ok.json()["signatureValid"] is True
    assert r_ok.json()["trangThaiDonHangHienTai"] == "PENDING"
    db.expire_all()
    assert db.get(DonHang, order.maDonHang).trangThai == "PENDING"


def test_10_return_plus_ipn_plus_querydr_never_duplicates_enrollment_or_revenue(vnpay_env, monkeypatch):
    monkeypatch.setenv("ALLOW_SANDBOX_RETURN_SETTLEMENT", "True")
    db = vnpay_env["db"]
    client = vnpay_env["client"]
    order, payment = vnpay_env["make_pending_order"](expired=False)
    txn_no = f"VNPM{uuid.uuid4().hex[:8].upper()}"
    params = _signed_vnpay_return_params(payment.maGiaoDichNoiBo, Decimal("399000"), txn_no=txn_no)

    # 1. Return Settlement
    r1 = client.get("/api/payments/vnpay/return", params=params, headers=vnpay_env["auth_headers"](vnpay_env["buyer"]))
    assert r1.status_code == 200 and r1.json()["trangThaiDonHangHienTai"] == "PAID"

    # 2. Duplicate IPN arrival -> VNPay official RspCode '02' (Order already confirmed)
    r2 = client.get("/api/payments/vnpay/ipn", params=params)
    assert r2.status_code == 200 and r2.json()["RspCode"] in {"00", "02"}

    # 3. Subsequent QueryDR sync
    r3 = client.post(
        f"/api/orders/{order.maDonHang}/verify-payment",
        headers=vnpay_env["auth_headers"](vnpay_env["buyer"]),
    )
    assert r3.status_code == 200 and r3.json()["trangThai"] == "PAID"

    db.expire_all()
    enr_cnt = len(
        list(
            db.scalars(
                select(DangKyKhoaHoc).where(
                    DangKyKhoaHoc.maNguoiDung == vnpay_env["buyer"].maNguoiDung,
                    DangKyKhoaHoc.maKhoaHoc == vnpay_env["course"].maKhoaHoc,
                )
            ).all()
        )
    )
    splits = list(
        db.scalars(
            select(PhanChiaDoanhThu).where(PhanChiaDoanhThu.maDonHang == order.maDonHang)
        ).all()
    )
    assert enr_cnt == 1
    assert len(splits) == 2
    assert sum(Decimal(sp.soTienPhanChia) for sp in splits) == Decimal("399000")
