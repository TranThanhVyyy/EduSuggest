"""GĐ6.5F.1 Regression tests: VNPay Sandbox provider selection, allowlisted host, and Mock/VNPay mutual exclusion."""
from __future__ import annotations

import os
import uuid
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config.config import get_settings
from config.database import get_db
from main import app
from service.payment_providers import is_vnpay_sandbox_configured


@pytest.fixture()
def staging_client():
    base_url = get_settings().database_url.get_secret_value()
    test_db_name = os.environ.get("EDUSUGGEST_TEST_DB_NAME", "EduSuggest_phase4_test")
    test_url = base_url.rsplit("/", 1)[0] + f"/{test_db_name}"
    eng = create_engine(test_url, pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=eng, autocommit=False, autoflush=False)

    def _override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.pop(get_db, None)
        eng.dispose()


def _make_learner(client: TestClient) -> str:
    suffix = uuid.uuid4().hex[:8]
    uname = f"p65f1_u_{suffix}"
    res = client.post(
        "/api/auth/register",
        json={
            "tenTaiKhoan": uname,
            "email": f"{uname}@edusuggest.edu.vn",
            "matKhau": "TestPass123!",
            "hoTen": f"Learner {suffix}",
        },
    )
    assert res.status_code in (200, 201), res.text
    login = client.post("/api/auth/login", json={"tenTaiKhoan": uname, "matKhau": "TestPass123!"})
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


def _first_paid_course_id(client: TestClient) -> int:
    res = client.get("/api/courses?page=1&page_size=20")
    assert res.status_code == 200
    items = res.json() if isinstance(res.json(), list) else res.json().get("items", [])
    for c in items:
        if Decimal(str(c.get("gia") or 0)) > 0:
            return int(c["maKhoaHoc"])
    pytest.fail("No paid course available in test DB")


def test_vnpay_sandbox_only_accepts_vnpaytest_and_blocks_mock(staging_client, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "app_env", "development")
    monkeypatch.setattr(s, "mock_payment_enabled", False)
    monkeypatch.setattr(s, "vnpay_sandbox_enabled", True)
    monkeypatch.setattr(s, "vnpay_tmn_code", "TESTTMN1")
    monkeypatch.setattr(s, "vnpay_hash_secret", SecretStr("TESTSECRET1234567890123456789012"))
    monkeypatch.setattr(s, "vnpay_return_url", "http://127.0.0.1:5176/payment/vnpay/return")
    monkeypatch.setattr(s, "vnpay_payment_url", "https://sandbox.vnpaytest.vn/paymentv2/vpcpay.html")

    assert is_vnpay_sandbox_configured() is True

    caps = staging_client.get("/api/commerce/capabilities").json()
    assert caps["mockPaymentEnabled"] is False
    assert caps["vnpaySandboxEnabled"] is True

    token = _make_learner(staging_client)
    hdrs = {"Authorization": f"Bearer {token}"}
    cid = _first_paid_course_id(staging_client)

    ord_res = staging_client.post(
        "/api/orders",
        json={"nguonTao": "BUY_NOW", "maKhoaHoc": cid},
        headers={**hdrs, "Idempotency-Key": f"ord-{uuid.uuid4().hex[:10]}"},
    )
    assert ord_res.status_code == 201, ord_res.text
    oid = ord_res.json()["maDonHang"]

    # Mock payment MUST be rejected when mockPaymentEnabled=False
    mock_try = staging_client.post(
        f"/api/orders/{oid}/payments",
        json={"congThanhToan": "MOCK_SANDBOX"},
        headers={**hdrs, "Idempotency-Key": f"pay-m-{uuid.uuid4().hex[:10]}"},
    )
    assert mock_try.status_code in (400, 403), mock_try.text

    # Invalid provider MUST be rejected
    bad_try = staging_client.post(
        f"/api/orders/{oid}/payments",
        json={"congThanhToan": "INVALID_GW"},
        headers={**hdrs, "Idempotency-Key": f"pay-b-{uuid.uuid4().hex[:10]}"},
    )
    assert bad_try.status_code in (400, 422), bad_try.text

    # VNPay Sandbox MUST succeed and return signed sandbox.vnpaytest.vn URL
    vnp_res = staging_client.post(
        f"/api/orders/{oid}/payments",
        json={"congThanhToan": "VNPAY_SANDBOX"},
        headers={**hdrs, "Idempotency-Key": f"pay-v-{uuid.uuid4().hex[:10]}"},
    )
    assert vnp_res.status_code == 201, vnp_res.text
    body = vnp_res.json()
    assert body["congThanhToan"] == "VNPAY_SANDBOX"
    assert body["paymentUrl"].startswith("https://sandbox.vnpaytest.vn/paymentv2/vpcpay.html?")
    assert "vnp_SecureHash=" in body["paymentUrl"]


def test_both_gateways_off_blocks_all_payments(staging_client, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "mock_payment_enabled", False)
    monkeypatch.setattr(s, "vnpay_sandbox_enabled", False)

    caps = staging_client.get("/api/commerce/capabilities").json()
    assert caps["mockPaymentEnabled"] is False
    assert caps["vnpaySandboxEnabled"] is False

    token = _make_learner(staging_client)
    hdrs = {"Authorization": f"Bearer {token}"}
    cid = _first_paid_course_id(staging_client)

    ord_res = staging_client.post(
        "/api/orders",
        json={"nguonTao": "BUY_NOW", "maKhoaHoc": cid},
        headers={**hdrs, "Idempotency-Key": f"ord-{uuid.uuid4().hex[:10]}"},
    )
    assert ord_res.status_code == 201
    oid = ord_res.json()["maDonHang"]

    for gw in ("MOCK_SANDBOX", "VNPAY_SANDBOX"):
        r = staging_client.post(
            f"/api/orders/{oid}/payments",
            json={"congThanhToan": gw},
            headers={**hdrs, "Idempotency-Key": f"pay-{gw[:3]}-{uuid.uuid4().hex[:8]}"},
        )
        assert r.status_code in (400, 403), r.text


def test_vnpay_rejects_unlisted_host_to_prevent_open_redirect(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "app_env", "development")
    monkeypatch.setattr(s, "vnpay_sandbox_enabled", True)
    monkeypatch.setattr(s, "vnpay_tmn_code", "TESTTMN1")
    monkeypatch.setattr(s, "vnpay_hash_secret", SecretStr("TESTSECRET1234567890123456789012"))
    monkeypatch.setattr(s, "vnpay_return_url", "http://127.0.0.1:5176/payment/vnpay/return")
    monkeypatch.setattr(s, "vnpay_payment_url", "https://evil.example.com/vpcpay.html")
    assert is_vnpay_sandbox_configured() is False
