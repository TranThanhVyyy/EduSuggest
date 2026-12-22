"""Unified read-only revenue analytics for PROVIDER / EXPERT / ADMIN dashboards.

Two strictly separated sources, combined only for statistics:

* ``SANDBOX`` (confirmed): order items of ``DonHang.trangThai = 'PAID'``. When an immutable
  ``PhanChiaDoanhThu`` SALE_RECOGNITION ledger exists for the item, its exact amounts are used.
  Orders that predate the commission policy have no ledger; their 3-party split is shown as an
  estimate (``isEstimated``) and is never written to the ledger.
* ``LEGACY`` (historical, estimated): ``DangKyKhoaHoc`` rows with ``nguonCapQuyen = 'LEGACY'``,
  ``trangThaiQuyenHoc = 'ACTIVE'``, no linked order, on paid courses, and not already covered by a
  PAID order of the same learner/course. Value = current course price (no historical price exists),
  timestamp = real ``ngayDangKy``. Expert share only when a real ``QuyenHuongHoaHong`` covers the
  enrollment date; otherwise 80/0/20 (NO_ELIGIBLE_EXPERT).

Nothing here writes to the database, creates orders/payments, or touches payout/reconciliation.
Running it repeatedly always yields identical figures.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import (
    ChiTietDonHang,
    ChinhSachHoaHong,
    ChuyenGia,
    DangKyKhoaHoc,
    DanhMuc,
    DonHang,
    KhoaHoc,
    NguoiDung,
    NhaCungCapKhoaHoc,
    PhanChiaDoanhThu,
    QuyenHuongHoaHong,
)
from service.revenue_sharing_service import (
    DEFAULT_EXPERT_PCT,
    DEFAULT_PROVIDER_PCT,
    compute_three_party_split,
)

ZERO = Decimal("0")
VALID_SOURCES = ("ALL", "SANDBOX", "LEGACY")
SOURCE_NOTE = (
    "Tổng hợp gồm giao dịch VNPay Sandbox đã xác nhận và doanh thu quy đổi từ lượt đăng ký trả phí "
    "lịch sử. Doanh thu lịch sử được quy đổi theo học phí hiện tại, chỉ phục vụ thống kê, "
    "không phải số tiền đã thu và không tham gia đối soát hay chi trả."
)


class AnalyticsForbiddenError(Exception):
    pass


def _normalize_source(source: str | None) -> str:
    val = (source or "ALL").strip().upper()
    return val if val in VALID_SOURCES else "ALL"


def _active_policy_rates(db: Session) -> tuple[Decimal, Decimal]:
    policy = db.scalars(
        select(ChinhSachHoaHong)
        .where(ChinhSachHoaHong.trangThai == "ACTIVE")
        .order_by(ChinhSachHoaHong.ngayHieuLuc.desc())
    ).first()
    if policy is None:
        return DEFAULT_PROVIDER_PCT, DEFAULT_EXPERT_PCT
    return Decimal(policy.tyLeNhaPhatTrien), Decimal(policy.tyLeChuyenGia)


def _load_entitlements(db: Session) -> dict[int, list[tuple[datetime, datetime | None, int | None]]]:
    rows = db.execute(
        select(
            QuyenHuongHoaHong.maKhoaHoc,
            QuyenHuongHoaHong.hieuLucTu,
            QuyenHuongHoaHong.hieuLucDen,
            ChuyenGia.maNguoiDung,
        )
        .join(ChuyenGia, ChuyenGia.maChuyenGia == QuyenHuongHoaHong.maChuyenGia)
        .where(QuyenHuongHoaHong.trangThai.in_(("ACTIVE", "REVOKED", "EXPIRED")))
    ).all()
    out: dict[int, list[tuple[datetime, datetime | None, int | None]]] = defaultdict(list)
    for course_id, start, end, expert_uid in rows:
        out[int(course_id)].append((start, end, int(expert_uid) if expert_uid else None))
    return out


def _expert_for(entitlements, course_id: int, ts: datetime | None) -> int | None:
    if ts is None:
        return None
    for start, end, expert_uid in entitlements.get(course_id, []):
        if start and start <= ts and (end is None or ts < end):
            return expert_uid
    return None


def _course_meta(db: Session) -> dict[int, dict[str, Any]]:
    rows = db.execute(
        select(
            KhoaHoc.maKhoaHoc,
            KhoaHoc.tieuDe,
            KhoaHoc.gia,
            KhoaHoc.maNhaCungCap,
            KhoaHoc.maDanhMuc,
            DanhMuc.tenDanhMuc,
            NhaCungCapKhoaHoc.maNguoiDung,
            NguoiDung.hoTen,
        )
        .outerjoin(DanhMuc, DanhMuc.maDanhMuc == KhoaHoc.maDanhMuc)
        .outerjoin(NhaCungCapKhoaHoc, NhaCungCapKhoaHoc.maNhaCungCap == KhoaHoc.maNhaCungCap)
        .outerjoin(NguoiDung, NguoiDung.maNguoiDung == NhaCungCapKhoaHoc.maNguoiDung)
    ).all()
    return {
        int(cid): {
            "maKhoaHoc": int(cid),
            "tieuDe": title or f"Khóa học #{cid}",
            "gia": Decimal(price or 0),
            "maNhaCungCap": int(pid) if pid is not None else None,
            "maDanhMuc": int(cat_id) if cat_id is not None else None,
            "tenDanhMuc": cat_name or "Chưa phân loại",
            "maNguoiDungNhaPhatTrien": int(puid) if puid is not None else None,
            "tenNhaPhatTrien": pname or (f"Nhà phát triển #{pid}" if pid else "Không xác định"),
        }
        for cid, title, price, pid, cat_id, cat_name, puid, pname in rows
    }


def collect_revenue_records(db: Session) -> list[dict[str, Any]]:
    """Return one normalized record per recognized sale (confirmed) or legacy paid enrollment."""
    courses = _course_meta(db)
    entitlements = _load_entitlements(db)
    provider_pct, expert_pct = _active_policy_rates(db)
    records: list[dict[str, Any]] = []

    # --- Source 1: confirmed PAID orders (VNPay Sandbox) -------------------------------
    paid_items = db.execute(
        select(
            ChiTietDonHang.maChiTietDonHang,
            ChiTietDonHang.maKhoaHoc,
            ChiTietDonHang.giaTaiThoiDiemMua,
            DonHang.maDonHang,
            DonHang.maSoDonHang,
            DonHang.maNguoiDung,
            DonHang.ngayThanhToan,
            DonHang.ngayTao,
        )
        .join(DonHang, DonHang.maDonHang == ChiTietDonHang.maDonHang)
        .where(DonHang.trangThai == "PAID")
    ).all()
    item_ids = [int(r[0]) for r in paid_items]
    ledger: dict[int, dict[str, Any]] = defaultdict(
        lambda: {"PROVIDER": ZERO, "EXPERT": ZERO, "PLATFORM": ZERO, "expertUserId": None}
    )
    if item_ids:
        for item_id, role, beneficiary, amount in db.execute(
            select(
                PhanChiaDoanhThu.maChiTietDonHang,
                PhanChiaDoanhThu.vaiTroHuong,
                PhanChiaDoanhThu.maNguoiHuong,
                PhanChiaDoanhThu.soTienPhanChia,
            ).where(PhanChiaDoanhThu.maChiTietDonHang.in_(item_ids))
        ).all():
            entry = ledger[int(item_id)]
            entry[role] = entry.get(role, ZERO) + Decimal(amount or 0)
            if role == "EXPERT" and beneficiary:
                entry["expertUserId"] = int(beneficiary)

    paid_pairs: set[tuple[int, int]] = set()
    for item_id, course_id, price, order_id, order_code, buyer_id, paid_at, created_at in paid_items:
        cid = int(course_id)
        meta = courses.get(cid)
        if meta is None:
            continue
        paid_pairs.add((int(buyer_id), cid))
        base = Decimal(price or 0)
        if base <= ZERO:
            continue
        ts = paid_at or created_at
        if int(item_id) in ledger:
            entry = ledger[int(item_id)]
            prov, exp_, plat = entry["PROVIDER"], entry["EXPERT"], entry["PLATFORM"]
            expert_uid = entry["expertUserId"]
            estimated = False
        else:
            split = compute_three_party_split(
                base, provider_pct=provider_pct, expert_pct=expert_pct, has_eligible_expert=False
            )
            prov, exp_, plat = split["providerShare"], split["expertShare"], split["platformShare"]
            expert_uid = None
            estimated = True
        records.append(
            {
                "source": "SANDBOX",
                "ref": f"DH#{int(order_id)}",
                "maHienThi": order_code or f"DH#{int(order_id)}",
                "maKhoaHoc": cid,
                "maNguoiHoc": int(buyer_id),
                "ngay": ts,
                "gross": base,
                "provider": prov,
                "expert": exp_,
                "platform": plat,
                "expertUserId": expert_uid,
                "isEstimated": estimated,
                **{k: meta[k] for k in ("maNhaCungCap", "maDanhMuc", "tenDanhMuc", "tieuDe", "tenNhaPhatTrien")},
            }
        )

    # --- Source 2: legacy paid enrollments (historical, estimated) ---------------------
    legacy_rows = db.execute(
        select(DangKyKhoaHoc.maDangKy, DangKyKhoaHoc.maNguoiDung, DangKyKhoaHoc.maKhoaHoc, DangKyKhoaHoc.ngayDangKy)
        .where(
            DangKyKhoaHoc.nguonCapQuyen == "LEGACY",
            DangKyKhoaHoc.trangThaiQuyenHoc == "ACTIVE",
            DangKyKhoaHoc.maDonHang.is_(None),
        )
        .order_by(DangKyKhoaHoc.maDangKy.asc())
    ).all()
    seen_legacy: set[tuple[int, int]] = set()
    for enroll_id, learner_id, course_id, enrolled_at in legacy_rows:
        cid = int(course_id)
        meta = courses.get(cid)
        if meta is None or meta["gia"] <= ZERO:
            continue
        pair = (int(learner_id), cid)
        if pair in paid_pairs or pair in seen_legacy:
            continue
        seen_legacy.add(pair)
        expert_uid = _expert_for(entitlements, cid, enrolled_at)
        split = compute_three_party_split(
            meta["gia"],
            provider_pct=provider_pct,
            expert_pct=expert_pct,
            has_eligible_expert=expert_uid is not None,
        )
        records.append(
            {
                "source": "LEGACY",
                "ref": f"DK#{int(enroll_id)}",
                "maHienThi": f"ORD-{enrolled_at.strftime('%Y%m%d') if enrolled_at else 'HIST'}-{int(enroll_id):04d}",
                "maKhoaHoc": cid,
                "maNguoiHoc": int(learner_id),
                "ngay": enrolled_at,
                "gross": split["baseAmount"],
                "provider": split["providerShare"],
                "expert": split["expertShare"],
                "platform": split["platformShare"],
                "expertUserId": expert_uid,
                "isEstimated": True,
                **{k: meta[k] for k in ("maNhaCungCap", "maDanhMuc", "tenDanhMuc", "tieuDe", "tenNhaPhatTrien")},
            }
        )
    return records


# ---------------------------------------------------------------------------
# Aggregation helpers
# ---------------------------------------------------------------------------
def _series(records: Iterable[dict], fmt: str, amount_key: str) -> list[dict[str, Any]]:
    buckets: dict[str, dict[str, Any]] = {}
    for r in records:
        if r["ngay"] is None:
            continue
        key = r["ngay"].strftime(fmt)
        b = buckets.setdefault(key, {"ky": key, "sandbox": ZERO, "legacy": ZERO, "tong": ZERO, "soLuot": 0})
        amt = r[amount_key]
        b["sandbox" if r["source"] == "SANDBOX" else "legacy"] += amt
        b["tong"] += amt
        b["soLuot"] += 1
    return [buckets[k] for k in sorted(buckets)]


def _time_series(records: list[dict], amount_key: str) -> dict[str, list[dict[str, Any]]]:
    return {
        "theoNgay": _series(records, "%Y-%m-%d", amount_key)[-60:],
        "theoThang": _series(records, "%Y-%m", amount_key),
        "theoNam": _series(records, "%Y", amount_key),
    }


def _group(records: list[dict], key: str, label_key: str, amount_keys: tuple[str, ...]) -> list[dict[str, Any]]:
    groups: dict[Any, dict[str, Any]] = {}
    for r in records:
        gid = r.get(key)
        g = groups.setdefault(
            gid,
            {"ma": gid, "ten": r.get(label_key), "soLuotSandbox": 0, "soLuotLichSu": 0, "hocVien": set(),
             **{k: ZERO for k in amount_keys}},
        )
        g["soLuotSandbox" if r["source"] == "SANDBOX" else "soLuotLichSu"] += 1
        g["hocVien"].add(r["maNguoiHoc"])
        for k in amount_keys:
            g[k] += r[k]
    out = []
    for g in groups.values():
        g["soHocVien"] = len(g.pop("hocVien"))
        g["soLuot"] = g["soLuotSandbox"] + g["soLuotLichSu"]
        out.append(g)
    out.sort(key=lambda x: (x[amount_keys[0]], x["soLuot"]), reverse=True)
    return out


def _totals(records: list[dict]) -> dict[str, Any]:
    t = {
        "doanhThu": sum((r["gross"] for r in records), ZERO),
        "phanNhaPhatTrien": sum((r["provider"] for r in records), ZERO),
        "phanChuyenGia": sum((r["expert"] for r in records), ZERO),
        "phanNenTang": sum((r["platform"] for r in records), ZERO),
        "soLuotXacNhan": sum(1 for r in records if r["source"] == "SANDBOX"),
        "soLuotLichSu": sum(1 for r in records if r["source"] == "LEGACY"),
        "doanhThuXacNhan": sum((r["gross"] for r in records if r["source"] == "SANDBOX"), ZERO),
        "doanhThuLichSu": sum((r["gross"] for r in records if r["source"] == "LEGACY"), ZERO),
        "soHocVien": len({r["maNguoiHoc"] for r in records}),
    }
    t["soLuot"] = t["soLuotXacNhan"] + t["soLuotLichSu"]
    t["khopPhanChia"] = (t["phanNhaPhatTrien"] + t["phanChuyenGia"] + t["phanNenTang"]) == t["doanhThu"]
    return t


def _filter(records: list[dict], source: str) -> list[dict]:
    return records if source == "ALL" else [r for r in records if r["source"] == source]


# ---------------------------------------------------------------------------
# Actor-scoped public API
# ---------------------------------------------------------------------------
def provider_analytics(db: Session, user: NguoiDung, *, source: str = "ALL") -> dict[str, Any]:
    provider = db.scalars(
        select(NhaCungCapKhoaHoc).where(NhaCungCapKhoaHoc.maNguoiDung == user.maNguoiDung)
    ).first()
    if provider is None:
        raise AnalyticsForbiddenError("Tài khoản chưa có hồ sơ Nhà phát triển khóa học.")
    src = _normalize_source(source)
    all_records = [r for r in collect_revenue_records(db) if r["maNhaCungCap"] == provider.maNhaCungCap]
    records = _filter(all_records, src)
    totals = _totals(records)
    # Provider sees only own revenue & own share (no expert/platform breakdown).
    summary = {
        "doanhThu": totals["doanhThu"],
        "thuNhapCuaBan": totals["phanNhaPhatTrien"],
        "soLuot": totals["soLuot"],
        "soLuotXacNhan": totals["soLuotXacNhan"],
        "soLuotLichSu": totals["soLuotLichSu"],
        "doanhThuXacNhan": totals["doanhThuXacNhan"],
        "doanhThuLichSu": totals["doanhThuLichSu"],
        "soHocVien": totals["soHocVien"],
    }
    courses = [
        {k: v for k, v in g.items() if k in (
            "ma", "ten", "soLuot", "soLuotSandbox", "soLuotLichSu", "soHocVien", "gross", "provider")}
        for g in _group(records, "maKhoaHoc", "tieuDe", ("gross", "provider"))
    ]
    history = [
        {
            "maThamChieu": r.get("maHienThi") or r["ref"],
            "maKhoaHoc": r["maKhoaHoc"],
            "tieuDe": r["tieuDe"],
            "giaBan": r["gross"],
            "thuNhapCuaBan": r["provider"],
            "tyLeHuong": int((r["provider"] * Decimal("100") / r["gross"]).quantize(Decimal("1"))) if r["gross"] > ZERO else 0,
            "thoiGian": r["ngay"],
        }
        for r in sorted(records, key=lambda x: x["ngay"] or datetime.min, reverse=True)
    ]
    return {
        "nguon": src,
        "ghiChuNguon": SOURCE_NOTE,
        "tongQuan": summary,
        "bieuDo": _time_series(records, "gross"),
        "theoKhoaHoc": courses,
        "khoaHocDoanhThuCaoNhat": courses[0] if courses else None,
        "lichSu": history,
    }


def expert_analytics(db: Session, user: NguoiDung, *, source: str = "ALL") -> dict[str, Any]:
    from models import DanhGiaChuyenGia

    src = _normalize_source(source)
    expert = db.scalars(select(ChuyenGia).where(ChuyenGia.maNguoiDung == user.maNguoiDung)).first()
    reviewed_course_ids: set[int] = set()
    if expert is not None:
        reviewed_course_ids = {
            int(cid)
            for (cid,) in db.execute(
                select(DanhGiaChuyenGia.maKhoaHoc).where(
                    DanhGiaChuyenGia.maChuyenGia == expert.maChuyenGia,
                    DanhGiaChuyenGia.maKhoaHoc.is_not(None),
                )
            ).all()
        }
        entitled_course_ids = {
            int(cid)
            for (cid,) in db.execute(
                select(QuyenHuongHoaHong.maKhoaHoc).where(QuyenHuongHoaHong.maChuyenGia == expert.maChuyenGia)
            ).all()
        }
    else:
        entitled_course_ids = set()

    all_records = collect_revenue_records(db)
    own = [r for r in _filter(all_records, src) if r["expertUserId"] == user.maNguoiDung]
    entitled_sales = [r for r in _filter(all_records, src) if r["maKhoaHoc"] in entitled_course_ids]
    by_course = [
        {k: v for k, v in g.items() if k in ("ma", "ten", "soLuot", "soLuotSandbox", "soLuotLichSu", "expert", "gross")}
        for g in _group(own, "maKhoaHoc", "tieuDe", ("expert", "gross"))
    ]
    return {
        "nguon": src,
        "ghiChuNguon": SOURCE_NOTE,
        "tongQuan": {
            "soKhoaHocDaKiemDuyet": len(reviewed_course_ids),
            "soKhoaHocDuDieuKienHoaHong": len(entitled_course_ids),
            "soLuotMuaDuDieuKien": len(entitled_sales),
            "hoaHongXacNhan": sum((r["expert"] for r in own if r["source"] == "SANDBOX" and not r["isEstimated"]), ZERO),
            "hoaHongLichSu": sum((r["expert"] for r in own if r["source"] == "LEGACY"), ZERO),
            "tongHoaHong": sum((r["expert"] for r in own), ZERO),
        },
        "bieuDo": _time_series(own, "expert"),
        "theoKhoaHoc": by_course,
    }


def admin_analytics(db: Session, *, source: str = "ALL") -> dict[str, Any]:
    src = _normalize_source(source)
    records = _filter(collect_revenue_records(db), src)
    amounts = ("gross", "provider", "expert", "platform")
    return {
        "nguon": src,
        "ghiChuNguon": SOURCE_NOTE,
        "tongQuan": _totals(records),
        "bieuDo": _time_series(records, "gross"),
        "theoNhaPhatTrien": _group(records, "maNhaCungCap", "tenNhaPhatTrien", amounts),
        "theoDanhMuc": _group(records, "maDanhMuc", "tenDanhMuc", amounts),
        "khoaHocBanChay": _group(records, "maKhoaHoc", "tieuDe", amounts)[:10],
    }
