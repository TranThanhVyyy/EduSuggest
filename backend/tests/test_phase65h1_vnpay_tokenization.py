"""GĐ6.5H.1 Comprehensive Security, Consent, Encryption & Lifecycle Tests for VNPay Tokenization."""
from __future__ import annotations

import base64
import os
import secrets
import uuid
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

from config.config import get_settings
from config.database import get_db
from main import app
from models import DangKyKhoaHoc, DonHang, NguoiDung, PhuongThucThanhToan, SuKienThanhToan, ThanhToan, VaiTro
from service import auth_service
from service.payment_providers import (
    build_vnpay_app_user_id,
    build_vnpay_token_hash_data,
    compute_vnpay_hmac_sha512,
)
from service.token_crypto import (
    TokenCryptoError,
    compute_token_fingerprint,
    decrypt_payment_token,
    encrypt_payment_token,
)

_TEST_KEY_V1 = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii")
_TEST_KEY_V2 = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii")
_TEST_VNPAY_SECRET = "TESTSECRET1234567890123456789012"
_TEST_TMN = "1JAMBSNH"


@pytest.fixture()
def token_env(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "app_env", "development")
    monkeypatch.setattr(s, "payment_mode", "SANDBOX")
    monkeypatch.setattr(s, "mock_payment_enabled", False)
    monkeypatch.setattr(s, "vnpay_sandbox_enabled", True)
    monkeypatch.setattr(s, "vnpay_tmn_code", _TEST_TMN)
    monkeypatch.setattr(s, "vnpay_hash_secret", SecretStr(_TEST_VNPAY_SECRET))
    monkeypatch.setattr(s, "vnpay_payment_url", "https://sandbox.vnpaytest.vn/paymentv2/vpcpay.html")
    monkeypatch.setattr(s, "vnpay_return_url", "http://127.0.0.1:5176/payment/vnpay/return")
    monkeypatch.setattr(s, "payment_token_encryption_key", SecretStr(_TEST_KEY_V1))
    monkeypatch.setattr(s, "payment_token_encryption_key_version", "v1")
    monkeypatch.setattr(s, "payment_token_encryption_previous_keys", None)

    base_url = s.database_url.get_secret_value()
    db_name = os.environ.get("EDUSUGGEST_TEST_DB_NAME", "EduSuggest_phase4_test")
    eng = create_engine(base_url.rsplit("/", 1)[0] + f"/{db_name}", pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=eng, autocommit=False, autoflush=False)

    def _override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    try:
        with TestClient(app) as client:
            yield {"client": client, "SessionLocal": SessionLocal, "engine": eng, "settings": s}
    finally:
        app.dependency_overrides.pop(get_db, None)
        eng.dispose()


def _register_learner(client: TestClient) -> tuple[int, str]:
    suf = uuid.uuid4().hex[:8]
    uname = f"tk_u_{suf}"
    r = client.post(
        "/api/auth/register",
        json={"tenTaiKhoan": uname, "email": f"{uname}@edusuggest.edu.vn", "matKhau": "TestPass123!", "hoTen": f"TK {suf}"},
    )
    assert r.status_code in (200, 201), r.text
    login = client.post("/api/auth/login", json={"tenTaiKhoan": uname, "matKhau": "TestPass123!"})
    assert login.status_code == 200
    body = login.json()
    return int(body["user"]["maNguoiDung"]), body["access_token"]


def _paid_courses(client: TestClient) -> list[int]:
    r = client.get("/api/courses?page=1&page_size=20")
    items = r.json() if isinstance(r.json(), list) else r.json().get("items", [])
    return [int(c["maKhoaHoc"]) for c in items if Decimal(str(c.get("gia") or 0)) > 0][:3]


def _sign_token_ipn(params: dict[str, str]) -> dict[str, str]:
    hd = build_vnpay_token_hash_data(params)
    sh = compute_vnpay_hmac_sha512(hd, _TEST_VNPAY_SECRET)
    return {**params, "vnp_secure_hash": sh}


def test_aes256_gcm_encryption_tampering_aad_and_key_rotation(token_env, monkeypatch):
    raw = "VNPAY_TOK_SECRET_ABC1234567890"
    ct, ver = encrypt_payment_token(raw, user_id=42, merchant_code=_TEST_TMN, payment_env="SANDBOX")
    assert ver == "v1"
    assert raw not in ct
    assert decrypt_payment_token(ct, user_id=42, merchant_code=_TEST_TMN, payment_env="SANDBOX") == raw

    # Cross-user AAD binding MUST fail
    with pytest.raises(TokenCryptoError):
        decrypt_payment_token(ct, user_id=99, merchant_code=_TEST_TMN, payment_env="SANDBOX")
    # Cross-merchant AAD binding MUST fail
    with pytest.raises(TokenCryptoError):
        decrypt_payment_token(ct, user_id=42, merchant_code="OTHERTMN", payment_env="SANDBOX")
    # Cross-environment AAD binding MUST fail
    with pytest.raises(TokenCryptoError):
        decrypt_payment_token(ct, user_id=42, merchant_code=_TEST_TMN, payment_env="LIVE")
    # Tampered ciphertext MUST fail
    tampered = ct[:-2] + ("AA" if not ct.endswith("AA") else "BB")
    with pytest.raises(TokenCryptoError):
        decrypt_payment_token(tampered, user_id=42, merchant_code=_TEST_TMN, payment_env="SANDBOX")

    # Key rotation: rotate active key to v2 while keeping v1 in previous keys -> old ciphertext still decrypts!
    s = token_env["settings"]
    monkeypatch.setattr(s, "payment_token_encryption_key", SecretStr(_TEST_KEY_V2))
    monkeypatch.setattr(s, "payment_token_encryption_key_version", "v2")
    monkeypatch.setattr(s, "payment_token_encryption_previous_keys", SecretStr(f"v1:{_TEST_KEY_V1}"))
    assert decrypt_payment_token(ct, user_id=42, merchant_code=_TEST_TMN, payment_env="SANDBOX") == raw

    # Missing/invalid key MUST fail closed
    monkeypatch.setattr(s, "payment_token_encryption_key", None)
    with pytest.raises(TokenCryptoError):
        encrypt_payment_token(raw, user_id=42, merchant_code=_TEST_TMN, payment_env="SANDBOX")


def test_full_tokenization_lifecycle_consent_idor_and_revocation(token_env, monkeypatch):
    client = token_env["client"]
    SessionLocal = token_env["SessionLocal"]
    cids = _paid_courses(client)
    assert len(cids) >= 2

    uid1, tok1 = _register_learner(client)
    uid2, tok2 = _register_learner(client)
    h1 = {"Authorization": f"Bearer {tok1}"}
    h2 = {"Authorization": f"Bearer {tok2}"}

    # 1. ADMIN & PROVIDER MUST be forbidden from /api/payment-methods (403)
    with SessionLocal() as db:
        admin_u = db.scalars(select(NguoiDung).join(VaiTro).where(VaiTro.tenVaiTro == "ADMIN", NguoiDung.trangThai == "ACTIVE")).first()
        admin_tok = auth_service.create_access_token(admin_u.maNguoiDung, admin_u.matKhau).encoded
    assert client.get("/api/payment-methods", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 403

    # 2. First payment with savePaymentMethod=True -> pay_and_create URL
    ord1 = client.post("/api/orders", json={"nguonTao": "BUY_NOW", "maKhoaHoc": cids[0]}, headers={**h1, "Idempotency-Key": f"ord1-{uuid.uuid4().hex[:8]}"})
    assert ord1.status_code == 201
    o1 = ord1.json()

    pay1 = client.post(
        f"/api/orders/{o1['maDonHang']}/payments",
        json={"congThanhToan": "VNPAY_SANDBOX", "savePaymentMethod": True, "xacNhanThanhToan": True, "tongTienXacNhan": str(o1["tongTien"])},
        headers={**h1, "Idempotency-Key": f"pay1-{uuid.uuid4().hex[:8]}"},
    )
    assert pay1.status_code == 201, pay1.text
    p1 = pay1.json()
    assert "token_ui/pay-create-token.html" in p1["paymentUrl"]

    # 3. Signed VNPay pay_and_create IPN -> Order PAID + Enrollment SANDBOX_PURCHASE + Encrypted Token Saved
    raw_vnp_token = f"VNPTK{uuid.uuid4().hex}"
    amt_x100 = str(int(Decimal(str(o1["tongTien"])) * 100))
    ipn_params = _sign_token_ipn({
        "vnp_command": "pay_and_create",
        "vnp_tmn_code": _TEST_TMN,
        "vnp_app_user_id": build_vnpay_app_user_id(uid1, "SANDBOX"),
        "vnp_txn_ref": p1["maGiaoDichNoiBo"],
        "vnp_amount": amt_x100,
        "vnp_response_code": "00",
        "vnp_transaction_status": "00",
        "vnp_transaction_no": f"TKP{uuid.uuid4().hex[:8]}",
        "vnp_bank_code": "NCB",
        "vnp_card_type": "01",
        "vnp_card_number": "970419******2198",
        "vnp_token": raw_vnp_token,
    })
    # Invalid signature MUST return RspCode 97
    bad_ipn = client.get("/api/payments/vnpay/ipn", params={**ipn_params, "vnp_secure_hash": "deadbeef"})
    assert bad_ipn.json()["RspCode"] == "97"

    good_ipn = client.get("/api/payments/vnpay/ipn", params=ipn_params)
    assert good_ipn.json()["RspCode"] == "00"

    # Duplicate IPN replay MUST return RspCode 02 (idempotent, no duplicate token!)
    dup_ipn = client.get("/api/payments/vnpay/ipn", params=ipn_params)
    assert dup_ipn.json()["RspCode"] == "02"

    # Verify Frontend list returns ONLY masked metadata (NEVER raw token or ciphertext)
    pm_list = client.get("/api/payment-methods", headers=h1)
    assert pm_list.status_code == 200
    items = pm_list.json()["items"]
    assert len(items) == 1
    assert items[0]["soTheChe"] == "•••• 2198"
    assert items[0]["laMacDinh"] is True
    assert raw_vnp_token not in pm_list.text
    assert "tokenMaHoa" not in pm_list.text
    pm_id = items[0]["maPhuongThucThanhToan"]

    # Verify PAYMENT_CONSENT_CONFIRMED audit event recorded without raw token
    with SessionLocal() as db:
        ev = db.scalars(select(SuKienThanhToan).where(SuKienThanhToan.maDonHang == o1["maDonHang"], SuKienThanhToan.loaiSuKien == "PAYMENT_CONSENT_CONFIRMED")).first()
        assert ev is not None
        assert raw_vnp_token not in str(ev.duLieuAnToan)

    # 4. Second purchase (Quick Checkout): missing consent -> 400; wrong amount -> 409; IDOR by user2 -> 403; valid -> token_pay URL!
    ord2 = client.post("/api/orders", json={"nguonTao": "BUY_NOW", "maKhoaHoc": cids[1]}, headers={**h1, "Idempotency-Key": f"ord2-{uuid.uuid4().hex[:8]}"})
    assert ord2.status_code == 201
    o2 = ord2.json()

    no_consent = client.post(
        f"/api/orders/{o2['maDonHang']}/payments",
        json={"congThanhToan": "VNPAY_SANDBOX", "maPhuongThuc": pm_id, "xacNhanThanhToan": False},
        headers={**h1, "Idempotency-Key": f"pay2-nc-{uuid.uuid4().hex[:8]}"},
    )
    assert no_consent.status_code == 400

    wrong_amt = client.post(
        f"/api/orders/{o2['maDonHang']}/payments",
        json={"congThanhToan": "VNPAY_SANDBOX", "maPhuongThuc": pm_id, "xacNhanThanhToan": True, "tongTienXacNhan": "1"},
        headers={**h1, "Idempotency-Key": f"pay2-wa-{uuid.uuid4().hex[:8]}"},
    )
    assert wrong_amt.status_code == 409

    # IDOR: user 2 tries to use user 1's saved payment method -> 403 Forbidden!
    ord_u2 = client.post("/api/orders", json={"nguonTao": "BUY_NOW", "maKhoaHoc": cids[1]}, headers={**h2, "Idempotency-Key": f"ordu2-{uuid.uuid4().hex[:8]}"})
    assert ord_u2.status_code == 201
    idor_try = client.post(
        f"/api/orders/{ord_u2.json()['maDonHang']}/payments",
        json={"congThanhToan": "VNPAY_SANDBOX", "maPhuongThuc": pm_id, "xacNhanThanhToan": True},
        headers={**h2, "Idempotency-Key": f"payu2-{uuid.uuid4().hex[:8]}"},
    )
    assert idor_try.status_code == 403

    # Valid Quick Checkout -> token_pay URL!
    pay2 = client.post(
        f"/api/orders/{o2['maDonHang']}/payments",
        json={"congThanhToan": "VNPAY_SANDBOX", "maPhuongThuc": pm_id, "xacNhanThanhToan": True, "tongTienXacNhan": str(o2["tongTien"])},
        headers={**h1, "Idempotency-Key": f"pay2-ok-{uuid.uuid4().hex[:8]}"},
    )
    assert pay2.status_code == 201, pay2.text
    assert "token_ui/payment-token.html" in pay2.json()["paymentUrl"]

    # 5. Unlink (DELETE) -> server-side VNPAY call:
    #    5a. If VNPAY requires interactive redirect -> immediately REVOKING (blocks token_pay!) -> IPN -> REVOKED
    from service import payment_method_service as _pms

    monkeypatch.setattr(
        _pms,
        "_execute_vnpay_token_remove_server_side",
        lambda url, **kw: ("REDIRECT", url, "Đang chuyển sang cổng VNPAY để xác nhận gỡ liên kết thẻ."),
    )
    rm = client.delete(f"/api/payment-methods/{pm_id}", headers=h1)
    assert rm.status_code == 200
    assert rm.json()["trangThai"] == "REVOKING"
    assert "token_ui/remove-token.html" in rm.json()["redirectUrl"]

    # Attempting to use REVOKING token MUST be blocked (409)!
    blocked_use = client.post(
        f"/api/orders/{o2['maDonHang']}/payments",
        json={"congThanhToan": "VNPAY_SANDBOX", "maPhuongThuc": pm_id, "xacNhanThanhToan": True},
        headers={**h1, "Idempotency-Key": f"pay2-rev-{uuid.uuid4().hex[:8]}"},
    )
    assert blocked_use.status_code == 409

    # 5b. Server-side authoritative VNPAY confirmation (00 or 84) -> REVOKED immediately without browser redirect!
    monkeypatch.setattr(
        _pms,
        "_execute_vnpay_token_remove_server_side",
        lambda url, **kw: ("REVOKED", None, "Đã gỡ liên kết thẻ."),
    )
    rm_done = client.delete(f"/api/payment-methods/{pm_id}", headers=h1)
    assert rm_done.status_code == 200
    assert rm_done.json()["trangThai"] == "REVOKED"
    assert rm_done.json()["redirectUrl"] is None
    assert client.get("/api/payment-methods", headers=h1).json()["items"] == []
    assert client.get(f"/api/orders/{o1['maDonHang']}", headers=h1).json()["trangThai"] == "PAID"
