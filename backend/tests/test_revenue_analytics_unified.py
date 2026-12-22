"""Targeted integrity & RBAC tests for unified read-only revenue analytics (ALL / SANDBOX / LEGACY)."""
from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from config.database import SessionLocal
from main import app
from models import (
    DangKyKhoaHoc,
    DonHang,
    NguoiDung,
    NhaCungCapKhoaHoc,
    PhanChiaDoanhThu,
)
from service import revenue_analytics_service
from utils.security import create_access_token


def _token_for(db, username: str) -> str:
    user = db.scalar(select(NguoiDung).where(NguoiDung.tenTaiKhoan == username))
    assert user is not None, f"Missing user {username}"
    return create_access_token(
        user_id=int(user.maNguoiDung),
        password_hash=user.matKhau,
    ).encoded


def test_unified_analytics_read_only_integrity_and_idempotency():
    db = SessionLocal()
    try:
        # Baseline counts before calling analytics
        orders_before = db.scalar(select(func.count(DonHang.maDonHang)))
        splits_before = db.scalar(select(func.count(PhanChiaDoanhThu.maPhanChia)))
        order18 = db.get(DonHang, 18)
        dk260 = db.get(DangKyKhoaHoc, 260)
        assert order18 is not None and order18.trangThai == "PAID"
        assert dk260 is not None and dk260.trangThaiQuyenHoc == "ACTIVE"

        # Call twice to verify idempotency and zero DB writes
        first_all = revenue_analytics_service.admin_analytics(db, source="ALL")
        second_all = revenue_analytics_service.admin_analytics(db, source="ALL")
        sandbox_only = revenue_analytics_service.admin_analytics(db, source="SANDBOX")
        legacy_only = revenue_analytics_service.admin_analytics(db, source="LEGACY")

        assert first_all["tongQuan"] == second_all["tongQuan"]
        assert db.scalar(select(func.count(DonHang.maDonHang))) == orders_before
        assert db.scalar(select(func.count(PhanChiaDoanhThu.maPhanChia))) == splits_before

        # Accounting invariant: provider + expert + platform == gross for every source
        for report in (first_all, sandbox_only, legacy_only):
            tq = report["tongQuan"]
            assert tq["khopPhanChia"] is True
            assert (
                Decimal(tq["phanNhaPhatTrien"])
                + Decimal(tq["phanChuyenGia"])
                + Decimal(tq["phanNenTang"])
            ) == Decimal(tq["doanhThu"])

        # ALL == SANDBOX + LEGACY (no double counting of Order #18 or any paid order)
        assert first_all["tongQuan"]["doanhThu"] == (
            sandbox_only["tongQuan"]["doanhThu"] + legacy_only["tongQuan"]["doanhThu"]
        )
        assert first_all["tongQuan"]["soLuot"] == (
            sandbox_only["tongQuan"]["soLuot"] + legacy_only["tongQuan"]["soLuot"]
        )
        # No double counting of Order #18 (399,000 VND)
        records = revenue_analytics_service.collect_revenue_records(db)
        order18_recs = [r for r in records if r["ref"] == "DH#18"]
        assert len(order18_recs) == 1
        assert order18_recs[0]["gross"] == Decimal("399000")
        assert order18_recs[0]["provider"] == Decimal("319200")
        assert order18_recs[0]["expert"] == Decimal("19950")
        assert order18_recs[0]["platform"] == Decimal("59850")
    finally:
        db.close()


def test_unified_analytics_rbac_and_provider_privacy():
    db = SessionLocal()
    try:
        tok_user = _token_for(db, "linhphuong123")
        tok_prov = _token_for(db, "tranphuctk")
        tok_exp = _token_for(db, "thanhvytk")
        tok_admin = _token_for(db, "admin")
    finally:
        db.close()

    with TestClient(app) as client:
        # USER strictly blocked from all 3 analytics endpoints
        for ep in ("/api/provider/analytics/revenue", "/api/expert/analytics/revenue", "/api/admin/analytics/revenue"):
            r = client.get(ep, headers={"Authorization": f"Bearer {tok_user}"})
            assert r.status_code == 403

        # PROVIDER sees only own revenue/share — NEVER expert or platform share
        r_prov = client.get("/api/provider/analytics/revenue?source=ALL", headers={"Authorization": f"Bearer {tok_prov}"})
        assert r_prov.status_code == 200
        body = r_prov.json()
        assert "phanChuyenGia" not in body["tongQuan"]
        assert "phanNenTang" not in body["tongQuan"]
        assert Decimal(str(body["tongQuan"]["doanhThuXacNhan"])) == Decimal("399000")
        assert Decimal(str(body["tongQuan"]["doanhThuLichSu"])) == Decimal("4389000")
        assert Decimal(str(body["tongQuan"]["doanhThu"])) == Decimal("4788000")
        assert Decimal(str(body["tongQuan"]["thuNhapCuaBan"])) == Decimal("3830400")
        # Provider blocked from admin & expert analytics
        assert client.get("/api/admin/analytics/revenue", headers={"Authorization": f"Bearer {tok_prov}"}).status_code == 403
        assert client.get("/api/expert/analytics/revenue", headers={"Authorization": f"Bearer {tok_prov}"}).status_code == 403

        # EXPERT sees own confirmed & historical commission
        r_exp = client.get("/api/expert/analytics/revenue?source=ALL", headers={"Authorization": f"Bearer {tok_exp}"})
        assert r_exp.status_code == 200
        eb = r_exp.json()
        assert Decimal(str(eb["tongQuan"]["hoaHongXacNhan"])) == Decimal("19950")
        assert Decimal(str(eb["tongQuan"]["hoaHongLichSu"])) == Decimal("0")
        assert client.get("/api/admin/analytics/revenue", headers={"Authorization": f"Bearer {tok_exp}"}).status_code == 403

        # ADMIN sees all 8 providers & exact 3-party split
        r_adm = client.get("/api/admin/analytics/revenue?source=ALL", headers={"Authorization": f"Bearer {tok_admin}"})
        assert r_adm.status_code == 200
        ab = r_adm.json()
        assert ab["tongQuan"]["khopPhanChia"] is True
        assert len(ab["theoNhaPhatTrien"]) == 8
