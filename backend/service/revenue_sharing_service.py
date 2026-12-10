"""GĐ7.5B 3-Party Revenue Sharing & Expert Commission Service.

Approved business rules (EDUSUGGEST_G75A_REVENUE_SHARING_AND_EXPERT_COMMISSION_DESIGN.md):
- Policy v1: 80% Provider (Nhà phát triển khóa học) / 5% Expert (Chuyên gia kiểm duyệt) / 15% Platform (EduSuggest-UTE).
- Option A for NO_ELIGIBLE_EXPERT: 80% Provider / 0% Expert / 20% Platform with explicit reason NO_ELIGIBLE_EXPERT.
- Basis: ChiTietDonHang.giaTaiThoiDiemMua (before VNPAY fee & tax), strictly Decimal VND, ROUND_HALF_UP,
  with rounding remainder absorbed by PLATFORM so Provider + Expert + Platform == base_amount (0 VND error).
- Immutable append-only ledger (PhanChiaDoanhThu): SALE_RECOGNITION and REFUND_REVERSAL only.
- Strict separation between SANDBOX and LIVE environments.
- Zero backfill for pre-M4 orders; non-retroactive policies; COI guard (Provider cannot self-approve).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, joinedload

from models.entities import (
    ChiTietDonHang,
    ChinhSachHoaHong,
    ChuyenGia,
    DanhGiaChuyenGia,
    DonHang,
    HoanTienNgoaiLe,
    KhoaHoc,
    NguoiDung,
    NhaCungCapKhoaHoc,
    PhanChiaDoanhThu,
    QuyenHuongHoaHong,
    SuKienThanhToan,
    ThanhToan,
)

HUNDRED = Decimal("100.00")
ZERO = Decimal("0")
ONE_VND = Decimal("1")

DEFAULT_PROVIDER_PCT = Decimal("80.00")
DEFAULT_EXPERT_PCT = Decimal("5.00")
DEFAULT_PLATFORM_PCT = Decimal("15.00")

NO_ELIGIBLE_EXPERT_REASON = "NO_ELIGIBLE_EXPERT"
NON_REVERSIBLE_REFUND_SCOPES = frozenset({"EXCESS_PAYMENT", "PARTIAL_OVERCHARGE"})
NON_REVERSIBLE_INCIDENT_TYPES = frozenset({"DUPLICATE_CHARGE"})


class RevenueSharingError(Exception):
    """Base domain error for revenue sharing operations."""


class RevenueBadRequestError(RevenueSharingError):
    """Raised when input rates/dates/parameters violate invariants."""


class RevenueConflictError(RevenueSharingError):
    """Raised on policy overlap, COI violation, or invalid state transition."""


class RevenueNotFoundError(RevenueSharingError):
    """Raised when a policy or entitlement resource is not found."""


class RevenueForbiddenError(RevenueSharingError):
    """Raised when actor lacks permission to view or modify financial records."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _normalize_dt(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def normalize_payment_env(raw_env: str | None) -> str:
    val = (raw_env or "SANDBOX").strip().upper()
    if val == "LIVE":
        return "LIVE"
    return "SANDBOX"


def _round_vnd(value: Decimal) -> Decimal:
    return value.quantize(ONE_VND, rounding=ROUND_HALF_UP)


def compute_three_party_split(
    base_amount: Decimal,
    *,
    provider_pct: Decimal,
    expert_pct: Decimal,
    has_eligible_expert: bool,
) -> dict[str, Any]:
    """Compute exact integer VND split with zero float usage and 0 VND rounding error."""
    base = _round_vnd(Decimal(base_amount))
    if base <= ZERO:
        raise RevenueBadRequestError("Số tiền cơ sở phân chia phải lớn hơn 0.")

    p_pct = Decimal(provider_pct).quantize(Decimal("0.01"))
    e_pct = Decimal(expert_pct).quantize(Decimal("0.01"))
    if p_pct < ZERO or e_pct < ZERO or (p_pct + e_pct) > HUNDRED:
        raise RevenueBadRequestError("Tỷ lệ phân chia không hợp lệ.")

    provider_share = _round_vnd(base * p_pct / HUNDRED)

    if has_eligible_expert and e_pct > ZERO:
        expert_share = _round_vnd(base * e_pct / HUNDRED)
        platform_share = base - provider_share - expert_share
        platform_pct = (HUNDRED - p_pct - e_pct).quantize(Decimal("0.01"))
        no_expert_reason = None
    else:
        expert_share = ZERO
        platform_share = base - provider_share
        platform_pct = (HUNDRED - p_pct).quantize(Decimal("0.01"))
        no_expert_reason = NO_ELIGIBLE_EXPERT_REASON

    if platform_share < ZERO:
        # Defensive clamp in extreme rounding edge cases
        provider_share += platform_share
        platform_share = ZERO

    assert provider_share + expert_share + platform_share == base, (
        f"Accounting invariant violated: {provider_share} + {expert_share} + {platform_share} != {base}"
    )

    return {
        "baseAmount": base,
        "providerPct": p_pct,
        "expertPct": e_pct if has_eligible_expert else Decimal("0.00"),
        "platformPct": platform_pct,
        "providerShare": provider_share,
        "expertShare": expert_share,
        "platformShare": platform_share,
        "noExpertReason": no_expert_reason,
    }


# ---------------------------------------------------------------------------
# 1. Commission Policy Management (ChinhSachHoaHong)
# ---------------------------------------------------------------------------
def ensure_default_policy_v1(
    db: Session,
    *,
    effective_at: datetime | None = None,
    creator_user_id: int | None = None,
) -> ChinhSachHoaHong:
    """Seed Policy v1 (80/5/15, ACTIVE) idempotently if no policies exist yet."""
    existing = db.scalars(
        select(ChinhSachHoaHong).order_by(ChinhSachHoaHong.phienBan.asc())
    ).first()
    if existing is not None:
        return existing

    now = _utc_now()
    eff = _normalize_dt(effective_at) or now
    policy = ChinhSachHoaHong(
        phienBan=1,
        tyLeNhaPhatTrien=DEFAULT_PROVIDER_PCT,
        tyLeChuyenGia=DEFAULT_EXPERT_PCT,
        tyLeNenTang=DEFAULT_PLATFORM_PCT,
        ngayHieuLuc=eff,
        trangThai="ACTIVE",
        ghiChu="Chính sách phân chia doanh thu phiên bản 1 (GĐ7.5B): 80% Nhà phát triển / 5% Chuyên gia / 15% EduSuggest-UTE.",
        maNguoiTao=creator_user_id,
        ngayTao=now,
        ngayCapNhat=now,
    )
    db.add(policy)
    db.flush()
    return policy


def resolve_policy_for_timestamp(db: Session, ts: datetime) -> ChinhSachHoaHong | None:
    """Resolve the active/historical policy effective at timestamp `ts` (strictly non-retroactive)."""
    norm_ts = _normalize_dt(ts) or _utc_now()
    return db.scalars(
        select(ChinhSachHoaHong)
        .where(
            ChinhSachHoaHong.trangThai.in_(("ACTIVE", "RETIRED")),
            ChinhSachHoaHong.ngayHieuLuc <= norm_ts,
        )
        .order_by(ChinhSachHoaHong.ngayHieuLuc.desc(), ChinhSachHoaHong.phienBan.desc())
    ).first()


def list_policies(db: Session) -> list[dict[str, Any]]:
    policies = list(
        db.scalars(
            select(ChinhSachHoaHong)
            .options(joinedload(ChinhSachHoaHong.nguoiTao))
            .order_by(ChinhSachHoaHong.phienBan.desc())
        )
        .unique()
        .all()
    )
    usage_rows = db.execute(
        select(
            PhanChiaDoanhThu.maChinhSach,
            func.count(PhanChiaDoanhThu.maPhanChia),
        ).group_by(PhanChiaDoanhThu.maChinhSach)
    ).all()
    usage_map = {int(r[0]): int(r[1]) for r in usage_rows}

    result: list[dict[str, Any]] = []
    for p in policies:
        used_count = usage_map.get(int(p.maChinhSach), 0)
        result.append(
            {
                "maChinhSach": int(p.maChinhSach),
                "phienBan": int(p.phienBan),
                "tyLeNhaPhatTrien": Decimal(p.tyLeNhaPhatTrien),
                "tyLeChuyenGia": Decimal(p.tyLeChuyenGia),
                "tyLeNenTang": Decimal(p.tyLeNenTang),
                "ngayHieuLuc": p.ngayHieuLuc,
                "trangThai": p.trangThai,
                "ghiChu": p.ghiChu,
                "maNguoiTao": p.maNguoiTao,
                "tenNguoiTao": p.nguoiTao.hoTen if p.nguoiTao else None,
                "soButToanDaApDung": used_count,
                "coTheKichHoat": p.trangThai == "DRAFT",
                "ngayTao": p.ngayTao,
                "ngayCapNhat": p.ngayCapNhat,
            }
        )
    return result


def create_policy(
    db: Session,
    admin_user: NguoiDung,
    *,
    provider_pct: Decimal,
    expert_pct: Decimal,
    platform_pct: Decimal,
    effective_at: datetime,
    note: str | None = None,
    activate_now: bool = False,
) -> dict[str, Any]:
    p_pct = Decimal(provider_pct).quantize(Decimal("0.01"))
    e_pct = Decimal(expert_pct).quantize(Decimal("0.01"))
    pl_pct = Decimal(platform_pct).quantize(Decimal("0.01"))

    if p_pct < ZERO or e_pct < ZERO or pl_pct < ZERO:
        raise RevenueBadRequestError("Các tỷ lệ phân chia không được âm.")
    if (p_pct + e_pct + pl_pct) != HUNDRED:
        raise RevenueBadRequestError(
            f"Tổng tỷ lệ 3 bên phải bằng đúng 100.00% (hiện tại: {p_pct + e_pct + pl_pct}%)."
        )

    now = _utc_now()
    eff = _normalize_dt(effective_at)
    if eff is None:
        raise RevenueBadRequestError("Vui lòng chọn thời điểm bắt đầu hiệu lực.")
    if eff < now - timedelta(minutes=1):
        raise RevenueBadRequestError(
            "Không thể đặt ngày hiệu lực trong quá khứ (chính sách mới không áp dụng hồi tố)."
        )

    max_ver = db.scalar(select(func.max(ChinhSachHoaHong.phienBan))) or 0
    policy = ChinhSachHoaHong(
        phienBan=int(max_ver) + 1,
        tyLeNhaPhatTrien=p_pct,
        tyLeChuyenGia=e_pct,
        tyLeNenTang=pl_pct,
        ngayHieuLuc=eff,
        trangThai="DRAFT",
        ghiChu=(note or "").strip() or None,
        maNguoiTao=admin_user.maNguoiDung,
        ngayTao=now,
        ngayCapNhat=now,
    )
    db.add(policy)
    db.flush()

    if activate_now:
        _activate_policy_in_tx(db, policy, now=now)

    db.commit()
    db.refresh(policy)
    return {
        "maChinhSach": int(policy.maChinhSach),
        "phienBan": int(policy.phienBan),
        "tyLeNhaPhatTrien": Decimal(policy.tyLeNhaPhatTrien),
        "tyLeChuyenGia": Decimal(policy.tyLeChuyenGia),
        "tyLeNenTang": Decimal(policy.tyLeNenTang),
        "ngayHieuLuc": policy.ngayHieuLuc,
        "trangThai": policy.trangThai,
        "ghiChu": policy.ghiChu,
        "maNguoiTao": policy.maNguoiTao,
        "tenNguoiTao": admin_user.hoTen,
        "soButToanDaApDung": 0,
        "coTheKichHoat": policy.trangThai == "DRAFT",
        "ngayTao": policy.ngayTao,
        "ngayCapNhat": policy.ngayCapNhat,
    }


def _activate_policy_in_tx(
    db: Session, policy: ChinhSachHoaHong, *, now: datetime
) -> None:
    if policy.trangThai != "DRAFT":
        raise RevenueConflictError("Chỉ có thể kích hoạt chính sách ở trạng thái DRAFT.")

    used_count = db.scalar(
        select(func.count(PhanChiaDoanhThu.maPhanChia)).where(
            PhanChiaDoanhThu.maChinhSach == policy.maChinhSach
        )
    ) or 0
    if used_count > 0:
        raise RevenueConflictError("Chính sách đã được sử dụng trong giao dịch, không thể chỉnh sửa.")

    # Ensure strictly no overlapping ACTIVE policy at the same effective timestamp
    same_ts = db.scalars(
        select(ChinhSachHoaHong).where(
            ChinhSachHoaHong.trangThai == "ACTIVE",
            ChinhSachHoaHong.ngayHieuLuc == policy.ngayHieuLuc,
            ChinhSachHoaHong.maChinhSach != policy.maChinhSach,
        )
    ).first()
    if same_ts is not None:
        raise RevenueConflictError(
            f"Đã tồn tại chính sách ACTIVE (phiên bản {same_ts.phienBan}) tại cùng thời điểm hiệu lực."
        )

    latest_active = db.scalars(
        select(ChinhSachHoaHong)
        .where(ChinhSachHoaHong.trangThai == "ACTIVE")
        .order_by(ChinhSachHoaHong.ngayHieuLuc.desc(), ChinhSachHoaHong.phienBan.desc())
    ).first()
    if latest_active is not None and policy.ngayHieuLuc < latest_active.ngayHieuLuc:
        raise RevenueConflictError(
            f"Ngày hiệu lực mới phải lớn hơn chính sách đang hiệu lực (phiên bản {latest_active.phienBan}) để không gây hồi tố."
        )

    # Retire prior ACTIVE policies only if the new policy is already in effect (<= now)
    if policy.ngayHieuLuc <= now:
        prior_actives = list(
            db.scalars(
                select(ChinhSachHoaHong).where(
                    ChinhSachHoaHong.trangThai == "ACTIVE",
                    ChinhSachHoaHong.ngayHieuLuc < policy.ngayHieuLuc,
                )
            ).all()
        )
        for old_p in prior_actives:
            old_p.trangThai = "RETIRED"
            old_p.ngayCapNhat = now

    policy.trangThai = "ACTIVE"
    policy.ngayCapNhat = now
    db.flush()


def activate_policy(
    db: Session, admin_user: NguoiDung, policy_id: int
) -> dict[str, Any]:
    policy = db.scalars(
        select(ChinhSachHoaHong)
        .options(joinedload(ChinhSachHoaHong.nguoiTao))
        .where(ChinhSachHoaHong.maChinhSach == policy_id)
        .with_for_update(of=ChinhSachHoaHong)
    ).first()
    if policy is None:
        raise RevenueNotFoundError("Không tìm thấy chính sách hoa hồng.")

    now = _utc_now()
    _activate_policy_in_tx(db, policy, now=now)
    db.commit()
    db.refresh(policy)
    return {
        "maChinhSach": int(policy.maChinhSach),
        "phienBan": int(policy.phienBan),
        "tyLeNhaPhatTrien": Decimal(policy.tyLeNhaPhatTrien),
        "tyLeChuyenGia": Decimal(policy.tyLeChuyenGia),
        "tyLeNenTang": Decimal(policy.tyLeNenTang),
        "ngayHieuLuc": policy.ngayHieuLuc,
        "trangThai": policy.trangThai,
        "ghiChu": policy.ghiChu,
        "maNguoiTao": policy.maNguoiTao,
        "tenNguoiTao": policy.nguoiTao.hoTen if policy.nguoiTao else admin_user.hoTen,
        "soButToanDaApDung": 0,
        "coTheKichHoat": False,
        "ngayTao": policy.ngayTao,
        "ngayCapNhat": policy.ngayCapNhat,
    }


# ---------------------------------------------------------------------------
# 2. Expert Commission Entitlement (QuyenHuongHoaHong)
# ---------------------------------------------------------------------------
def grant_expert_commission_entitlement(
    db: Session,
    *,
    course: KhoaHoc,
    review: DanhGiaChuyenGia,
    expert: ChuyenGia,
    now: datetime | None = None,
) -> QuyenHuongHoaHong | None:
    """Create ACTIVE QuyenHuongHoaHong atomically when an expert APPROVES a course review.

    - Enforces COI guard (Provider cannot self-approve own course).
    - Supersedes any previous ACTIVE entitlement for the course while preserving historical transactions.
    - Returns None for non-APPROVED reviews.
    """
    if review.trangThai != "APPROVED":
        return None
    if review.maKhoaHoc is None or int(review.maKhoaHoc) != int(course.maKhoaHoc):
        return None

    # Conflict of Interest (COI) check: provider cannot self-approve to earn expert commission
    if course.maNhaCungCap is not None:
        provider_user_id = db.scalar(
            select(NhaCungCapKhoaHoc.maNguoiDung).where(
                NhaCungCapKhoaHoc.maNhaCungCap == course.maNhaCungCap
            )
        )
        if provider_user_id is not None and int(provider_user_id) == int(expert.maNguoiDung):
            raise RevenueConflictError(
                "Xung đột lợi ích: Nhà phát triển khóa học không được tự kiểm duyệt khóa học của chính mình."
            )

    existing_for_review = db.scalars(
        select(QuyenHuongHoaHong).where(QuyenHuongHoaHong.maDanhGia == review.maDanhGia)
    ).first()
    if existing_for_review is not None:
        return existing_for_review

    ts = _normalize_dt(now) or _utc_now()

    # Supersede prior ACTIVE entitlement for this course (partial unique index on maKhoaHoc WHERE trangThai='ACTIVE')
    prior_actives = list(
        db.scalars(
            select(QuyenHuongHoaHong)
            .where(
                QuyenHuongHoaHong.maKhoaHoc == course.maKhoaHoc,
                QuyenHuongHoaHong.trangThai == "ACTIVE",
            )
            .with_for_update()
        ).all()
    )
    for prior in prior_actives:
        prior.trangThai = "SUPERSEDED"
        prior.hieuLucDen = ts if ts >= prior.hieuLucTu else prior.hieuLucTu
    db.flush()

    content_version = max(1, int(getattr(course, "soVongKiemDuyetHienTai", 1) or 1))
    entitlement = QuyenHuongHoaHong(
        maKhoaHoc=int(course.maKhoaHoc),
        maChuyenGia=int(expert.maChuyenGia),
        maDanhGia=int(review.maDanhGia),
        phienBanNoiDung=content_version,
        trangThai="ACTIVE",
        hieuLucTu=ts,
        hieuLucDen=None,
        ngayTao=ts,
    )
    db.add(entitlement)
    db.flush()
    return entitlement


def resolve_entitlement_for_course_at(
    db: Session,
    *,
    course_id: int,
    anchor_ts: datetime,
    provider_user_id: int | None,
) -> tuple[QuyenHuongHoaHong | None, ChuyenGia | None]:
    """Resolve the valid QuyenHuongHoaHong for `course_id` effective at `anchor_ts` (order creation time)."""
    norm_ts = _normalize_dt(anchor_ts) or _utc_now()
    row = db.scalars(
        select(QuyenHuongHoaHong)
        .options(joinedload(QuyenHuongHoaHong.chuyenGia))
        .where(
            QuyenHuongHoaHong.maKhoaHoc == course_id,
            QuyenHuongHoaHong.trangThai.in_(("ACTIVE", "SUPERSEDED")),
            QuyenHuongHoaHong.hieuLucTu <= norm_ts,
            or_(
                QuyenHuongHoaHong.hieuLucDen.is_(None),
                QuyenHuongHoaHong.hieuLucDen > norm_ts,
            ),
        )
        .order_by(QuyenHuongHoaHong.hieuLucTu.desc(), QuyenHuongHoaHong.maQuyenHuong.desc())
    ).first()
    if row is None or row.chuyenGia is None:
        return None, None
    # Defense-in-depth COI guard
    if provider_user_id is not None and int(row.chuyenGia.maNguoiDung) == int(provider_user_id):
        return None, None
    return row, row.chuyenGia


# ---------------------------------------------------------------------------
# 3. Atomic Revenue Recognition (Called inside Payment Activation TX)
# ---------------------------------------------------------------------------
def record_revenue_splits_for_order(
    db: Session,
    *,
    order: DonHang,
    payment: ThanhToan,
    payment_event_id: int | None = None,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Record immutable SALE_RECOGNITION ledger entries atomically inside the caller's transaction.

    - Strictly idempotent via UNIQUE(khoaChongTrung) + ON CONFLICT DO NOTHING.
    - Anchors policy & expert entitlement lookup to `order.ngayTao` so late callbacks NEVER
      alter the rate or beneficiary established when checkout was initiated.
    - Skips free items (giaTaiThoiDiemMua <= 0) and non-PAID orders.
    """
    if order.trangThai != "PAID" or payment.trangThai != "PAID":
        return []
    if not payment.daThuTien or not payment.daXacMinhChuKy:
        return []

    ts = _normalize_dt(now) or _utc_now()
    anchor_ts = _normalize_dt(order.ngayTao) or _normalize_dt(order.ngayThanhToan) or ts
    policy = resolve_policy_for_timestamp(db, anchor_ts)
    if policy is None:
        # Order predates Policy v1 effective_at (non-retroactive)
        return []

    env = normalize_payment_env(order.moiTruongThanhToan or payment.moiTruongThanhToan)
    items = list(
        db.scalars(
            select(ChiTietDonHang)
            .where(ChiTietDonHang.maDonHang == order.maDonHang)
            .order_by(ChiTietDonHang.maChiTietDonHang.asc())
        ).all()
    )
    if not items:
        return []

    provider_ids = {int(i.maNhaCungCap) for i in items if i.maNhaCungCap is not None}
    provider_user_map: dict[int, int] = {}
    if provider_ids:
        prov_rows = db.execute(
            select(NhaCungCapKhoaHoc.maNhaCungCap, NhaCungCapKhoaHoc.maNguoiDung).where(
                NhaCungCapKhoaHoc.maNhaCungCap.in_(provider_ids)
            )
        ).all()
        provider_user_map = {int(r[0]): int(r[1]) for r in prov_rows if r[1] is not None}

    inserted_rows: list[dict[str, Any]] = []
    for item in items:
        base_amount = Decimal(item.giaTaiThoiDiemMua or 0)
        if base_amount <= ZERO:
            continue

        provider_user_id = provider_user_map.get(int(item.maNhaCungCap))
        entitlement, expert = resolve_entitlement_for_course_at(
            db,
            course_id=int(item.maKhoaHoc),
            anchor_ts=anchor_ts,
            provider_user_id=provider_user_id,
        )
        has_eligible_expert = entitlement is not None and expert is not None

        split = compute_three_party_split(
            base_amount,
            provider_pct=Decimal(policy.tyLeNhaPhatTrien),
            expert_pct=Decimal(policy.tyLeChuyenGia),
            has_eligible_expert=has_eligible_expert,
        )

        entries = [
            {
                "maChiTietDonHang": int(item.maChiTietDonHang),
                "maDonHang": int(order.maDonHang),
                "maThanhToan": int(payment.maThanhToan),
                "maSuKienThanhToan": payment_event_id,
                "maHoanTien": None,
                "maPhanChiaGoc": None,
                "maChinhSach": int(policy.maChinhSach),
                "maQuyenHuong": int(entitlement.maQuyenHuong) if has_eligible_expert else None,
                "vaiTroHuong": "PROVIDER",
                "maNguoiHuong": provider_user_id,
                "loaiButToan": "SALE_RECOGNITION",
                "moiTruongThanhToan": env,
                "soTienCoSo": split["baseAmount"],
                "tyLeApDung": split["providerPct"],
                "soTienPhanChia": split["providerShare"],
                "lyDoKhongCoChuyenGia": split["noExpertReason"],
                "khoaChongTrung": f"SALE:{item.maChiTietDonHang}:PROVIDER",
                "ngayTao": ts,
            }
        ]

        if has_eligible_expert and split["expertShare"] > ZERO:
            entries.append(
                {
                    "maChiTietDonHang": int(item.maChiTietDonHang),
                    "maDonHang": int(order.maDonHang),
                    "maThanhToan": int(payment.maThanhToan),
                    "maSuKienThanhToan": payment_event_id,
                    "maHoanTien": None,
                    "maPhanChiaGoc": None,
                    "maChinhSach": int(policy.maChinhSach),
                    "maQuyenHuong": int(entitlement.maQuyenHuong),
                    "vaiTroHuong": "EXPERT",
                    "maNguoiHuong": int(expert.maNguoiDung),
                    "loaiButToan": "SALE_RECOGNITION",
                    "moiTruongThanhToan": env,
                    "soTienCoSo": split["baseAmount"],
                    "tyLeApDung": split["expertPct"],
                    "soTienPhanChia": split["expertShare"],
                    "lyDoKhongCoChuyenGia": None,
                    "khoaChongTrung": f"SALE:{item.maChiTietDonHang}:EXPERT",
                    "ngayTao": ts,
                }
            )

        entries.append(
            {
                "maChiTietDonHang": int(item.maChiTietDonHang),
                "maDonHang": int(order.maDonHang),
                "maThanhToan": int(payment.maThanhToan),
                "maSuKienThanhToan": payment_event_id,
                "maHoanTien": None,
                "maPhanChiaGoc": None,
                "maChinhSach": int(policy.maChinhSach),
                "maQuyenHuong": int(entitlement.maQuyenHuong) if has_eligible_expert else None,
                "vaiTroHuong": "PLATFORM",
                "maNguoiHuong": None,
                "loaiButToan": "SALE_RECOGNITION",
                "moiTruongThanhToan": env,
                "soTienCoSo": split["baseAmount"],
                "tyLeApDung": split["platformPct"],
                "soTienPhanChia": split["platformShare"],
                "lyDoKhongCoChuyenGia": split["noExpertReason"],
                "khoaChongTrung": f"SALE:{item.maChiTietDonHang}:PLATFORM",
                "ngayTao": ts,
            }
        )

        stmt = (
            pg_insert(PhanChiaDoanhThu)
            .values(entries)
            .on_conflict_do_nothing(index_elements=["khoaChongTrung"])
            .returning(
                PhanChiaDoanhThu.maPhanChia,
                PhanChiaDoanhThu.vaiTroHuong,
                PhanChiaDoanhThu.soTienPhanChia,
            )
        )
        res = db.execute(stmt).all()
        for r in res:
            inserted_rows.append(
                {
                    "maPhanChia": int(r[0]),
                    "vaiTroHuong": str(r[1]),
                    "soTienPhanChia": Decimal(r[2]),
                }
            )

    return inserted_rows


# ---------------------------------------------------------------------------
# 4. Atomic Refund Revenue Reversal (Called inside Confirmed Refund TX)
# ---------------------------------------------------------------------------
def record_refund_revenue_reversals(
    db: Session,
    *,
    refund_row: HoanTienNgoaiLe | None,
    order: DonHang,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Record proportional or full REFUND_REVERSAL ledger entries atomically.

    - NEVER reverses when refund is not CONFIRMED ('REFUNDED').
    - NEVER reverses for duplicate capture / excess payment / overcharge refunds
      where the valid paid order and enrollment remain intact.
    - Strictly enforces cumulative reversal cap <= original split per ledger entry.
    - Strictly idempotent via UNIQUE(khoaChongTrung) = REFUND:<maHoanTien>:<maPhanChiaGoc>.
    """
    if refund_row is None or refund_row.trangThai != "REFUNDED":
        return []
    if (
        refund_row.phamViHoan in NON_REVERSIBLE_REFUND_SCOPES
        or refund_row.loaiSuCo in NON_REVERSIBLE_INCIDENT_TYPES
    ):
        return []

    originals = list(
        db.scalars(
            select(PhanChiaDoanhThu)
            .where(
                PhanChiaDoanhThu.maDonHang == order.maDonHang,
                PhanChiaDoanhThu.loaiButToan == "SALE_RECOGNITION",
            )
            .order_by(
                PhanChiaDoanhThu.maChiTietDonHang.asc(),
                PhanChiaDoanhThu.maPhanChia.asc(),
            )
        ).all()
    )
    if not originals:
        return []

    orig_ids = [int(o.maPhanChia) for o in originals]
    prior_rev_rows = db.execute(
        select(
            PhanChiaDoanhThu.maPhanChiaGoc,
            func.coalesce(func.sum(func.abs(PhanChiaDoanhThu.soTienPhanChia)), 0),
        )
        .where(
            PhanChiaDoanhThu.maPhanChiaGoc.in_(orig_ids),
            PhanChiaDoanhThu.loaiButToan == "REFUND_REVERSAL",
        )
        .group_by(PhanChiaDoanhThu.maPhanChiaGoc)
    ).all()
    already_reversed: dict[int, Decimal] = {
        int(r[0]): Decimal(r[1]) for r in prior_rev_rows if r[0] is not None
    }

    remaining_by_orig: dict[int, Decimal] = {}
    total_original = ZERO
    total_remaining = ZERO
    for o in originals:
        orig_amt = Decimal(o.soTienPhanChia)
        rem = max(ZERO, orig_amt - already_reversed.get(int(o.maPhanChia), ZERO))
        remaining_by_orig[int(o.maPhanChia)] = rem
        total_original += orig_amt
        total_remaining += rem

    if total_remaining <= ZERO:
        return []

    refund_target = min(_round_vnd(Decimal(refund_row.soTienHoan)), total_remaining)
    if refund_target <= ZERO:
        return []

    ts = _normalize_dt(now) or _utc_now()
    reversals_to_insert: list[dict[str, Any]] = []

    if refund_target >= total_remaining:
        # Full remaining reversal
        for o in originals:
            rem = remaining_by_orig[int(o.maPhanChia)]
            if rem <= ZERO:
                continue
            reversals_to_insert.append(
                _build_reversal_dict(o, refund_row=refund_row, amount_positive=rem, ts=ts)
            )
    else:
        # Proportional partial reversal with cumulative cap & 0 VND rounding remainder on PLATFORM
        # Group originals by order item
        by_item: dict[int, list[PhanChiaDoanhThu]] = defaultdict(list)
        for o in originals:
            by_item[int(o.maChiTietDonHang)].append(o)

        item_ids = list(by_item.keys())
        item_rems = {
            iid: sum((remaining_by_orig[int(o.maPhanChia)] for o in by_item[iid]), ZERO)
            for iid in item_ids
        }
        allocated_total = ZERO
        item_targets: dict[int, Decimal] = {}
        for idx, iid in enumerate(item_ids):
            if idx == len(item_ids) - 1:
                t = min(refund_target - allocated_total, item_rems[iid])
            else:
                t = min(
                    _round_vnd(refund_target * item_rems[iid] / total_remaining),
                    item_rems[iid],
                    refund_target - allocated_total,
                )
            item_targets[iid] = max(ZERO, t)
            allocated_total += item_targets[iid]

        for iid in item_ids:
            target_for_item = item_targets[iid]
            if target_for_item <= ZERO:
                continue
            item_rows = by_item[iid]
            item_orig_sum = sum((Decimal(o.soTienPhanChia) for o in item_rows), ZERO)
            if item_orig_sum <= ZERO:
                continue

            # Order: PROVIDER, EXPERT first (ROUND_HALF_UP), PLATFORM absorbs ±1 VND remainder
            non_platform = [o for o in item_rows if o.vaiTroHuong != "PLATFORM"]
            platform_rows = [o for o in item_rows if o.vaiTroHuong == "PLATFORM"]
            item_allocated = ZERO
            alloc_map: dict[int, Decimal] = {}

            for o in non_platform:
                rem = remaining_by_orig[int(o.maPhanChia)]
                raw_share = _round_vnd(target_for_item * Decimal(o.soTienPhanChia) / item_orig_sum)
                alloc = min(raw_share, rem, target_for_item - item_allocated)
                alloc = max(ZERO, alloc)
                alloc_map[int(o.maPhanChia)] = alloc
                item_allocated += alloc

            leftover = target_for_item - item_allocated
            for o in platform_rows:
                rem = remaining_by_orig[int(o.maPhanChia)]
                alloc = min(leftover, rem)
                alloc = max(ZERO, alloc)
                alloc_map[int(o.maPhanChia)] = alloc
                leftover -= alloc

            # If platform cap left 1+ VND, spill safely to any other row with remaining headroom
            if leftover > ZERO:
                for o in non_platform:
                    oid = int(o.maPhanChia)
                    headroom = remaining_by_orig[oid] - alloc_map.get(oid, ZERO)
                    if headroom > ZERO and leftover > ZERO:
                        add = min(headroom, leftover)
                        alloc_map[oid] = alloc_map.get(oid, ZERO) + add
                        leftover -= add

            for o in item_rows:
                amt = alloc_map.get(int(o.maPhanChia), ZERO)
                if amt > ZERO:
                    reversals_to_insert.append(
                        _build_reversal_dict(o, refund_row=refund_row, amount_positive=amt, ts=ts)
                    )

    if not reversals_to_insert:
        return []

    stmt = (
        pg_insert(PhanChiaDoanhThu)
        .values(reversals_to_insert)
        .on_conflict_do_nothing(index_elements=["khoaChongTrung"])
        .returning(
            PhanChiaDoanhThu.maPhanChia,
            PhanChiaDoanhThu.vaiTroHuong,
            PhanChiaDoanhThu.soTienPhanChia,
        )
    )
    res = db.execute(stmt).all()
    return [
        {
            "maPhanChia": int(r[0]),
            "vaiTroHuong": str(r[1]),
            "soTienPhanChia": Decimal(r[2]),
        }
        for r in res
    ]


def _build_reversal_dict(
    original: PhanChiaDoanhThu,
    *,
    refund_row: HoanTienNgoaiLe,
    amount_positive: Decimal,
    ts: datetime,
) -> dict[str, Any]:
    return {
        "maChiTietDonHang": int(original.maChiTietDonHang),
        "maDonHang": int(original.maDonHang),
        "maThanhToan": int(original.maThanhToan),
        "maSuKienThanhToan": original.maSuKienThanhToan,
        "maHoanTien": int(refund_row.maHoanTien),
        "maPhanChiaGoc": int(original.maPhanChia),
        "maChinhSach": int(original.maChinhSach),
        "maQuyenHuong": original.maQuyenHuong,
        "vaiTroHuong": original.vaiTroHuong,
        "maNguoiHuong": original.maNguoiHuong,
        "loaiButToan": "REFUND_REVERSAL",
        "moiTruongThanhToan": original.moiTruongThanhToan,
        "soTienCoSo": Decimal(original.soTienCoSo),
        "tyLeApDung": Decimal(original.tyLeApDung),
        "soTienPhanChia": -_round_vnd(amount_positive),
        "lyDoKhongCoChuyenGia": original.lyDoKhongCoChuyenGia,
        "khoaChongTrung": f"REFUND:{refund_row.maHoanTien}:{original.maPhanChia}",
        "ngayTao": ts,
    }


# ---------------------------------------------------------------------------
# 5. Expert Commission Queries (Strictly Own Earnings, Sandbox vs Live)
# ---------------------------------------------------------------------------
def _apply_date_filters(stmt, date_from: datetime | None, date_to: datetime | None):
    if date_from is not None:
        stmt = stmt.where(PhanChiaDoanhThu.ngayTao >= _normalize_dt(date_from))
    if date_to is not None:
        stmt = stmt.where(PhanChiaDoanhThu.ngayTao <= _normalize_dt(date_to))
    return stmt


def get_expert_commission_summary(
    db: Session,
    user: NguoiDung,
    *,
    env: str = "SANDBOX",
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> dict[str, Any]:
    norm_env = normalize_payment_env(env)
    stmt = (
        select(PhanChiaDoanhThu, ChiTietDonHang.maKhoaHoc)
        .join(ChiTietDonHang, PhanChiaDoanhThu.maChiTietDonHang == ChiTietDonHang.maChiTietDonHang)
        .where(
            PhanChiaDoanhThu.vaiTroHuong == "EXPERT",
            PhanChiaDoanhThu.maNguoiHuong == user.maNguoiDung,
            PhanChiaDoanhThu.moiTruongThanhToan == norm_env,
        )
    )
    stmt = _apply_date_filters(stmt, date_from, date_to)
    rows = db.execute(stmt).all()

    gross = ZERO
    reversal = ZERO
    sale_order_items: set[int] = set()
    courses_with_revenue: set[int] = set()
    adjustment_count = 0

    for entry, course_id in rows:
        amt = Decimal(entry.soTienPhanChia)
        if entry.loaiButToan == "SALE_RECOGNITION":
            gross += amt
            sale_order_items.add(int(entry.maChiTietDonHang))
            courses_with_revenue.add(int(course_id))
        else:
            reversal += abs(amt)
            adjustment_count += 1

    active_entitlements = db.scalar(
        select(func.count(QuyenHuongHoaHong.maQuyenHuong))
        .join(ChuyenGia, QuyenHuongHoaHong.maChuyenGia == ChuyenGia.maChuyenGia)
        .where(
            ChuyenGia.maNguoiDung == user.maNguoiDung,
            QuyenHuongHoaHong.trangThai == "ACTIVE",
        )
    ) or 0

    return {
        "moiTruongThanhToan": norm_env,
        "tongHoaHongGop": gross,
        "dieuChinhHoanTien": reversal,
        "tongHoaHongThuan": gross - reversal,
        "soKhoaHocPhatSinhDoanhThu": len(courses_with_revenue),
        "soKhoaHocDangHuongQuyen": int(active_entitlements),
        "soLuotBanHopLe": len(sale_order_items),
        "soButToanDieuChinh": adjustment_count,
        "donViTienTe": "VND",
        "ghiChuMoiTruong": (
            "Số liệu môi trường thử nghiệm (VNPAY Sandbox) chỉ phục vụ kiểm chứng nghiệp vụ, không phải số dư tiền thật và không thể rút."
            if norm_env == "SANDBOX"
            else "Số liệu giao dịch thực (LIVE). Hệ thống hiện chỉ ghi nhận sổ cái hoa hồng, chưa kích hoạt chi trả tự động."
        ),
    }


def get_expert_commission_by_course(
    db: Session,
    user: NguoiDung,
    *,
    env: str = "SANDBOX",
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> list[dict[str, Any]]:
    norm_env = normalize_payment_env(env)
    stmt = (
        select(PhanChiaDoanhThu, ChiTietDonHang, KhoaHoc.tieuDe)
        .join(ChiTietDonHang, PhanChiaDoanhThu.maChiTietDonHang == ChiTietDonHang.maChiTietDonHang)
        .join(KhoaHoc, ChiTietDonHang.maKhoaHoc == KhoaHoc.maKhoaHoc)
        .where(
            PhanChiaDoanhThu.vaiTroHuong == "EXPERT",
            PhanChiaDoanhThu.maNguoiHuong == user.maNguoiDung,
            PhanChiaDoanhThu.moiTruongThanhToan == norm_env,
        )
    )
    stmt = _apply_date_filters(stmt, date_from, date_to)
    rows = db.execute(stmt).all()

    by_course: dict[int, dict[str, Any]] = {}
    for entry, item, course_title in rows:
        cid = int(item.maKhoaHoc)
        bucket = by_course.setdefault(
            cid,
            {
                "maKhoaHoc": cid,
                "tieuDeKhoaHoc": course_title or item.tieuDeSnapshot,
                "soLuotBanHopLe": 0,
                "doanhThuCoSo": ZERO,
                "hoaHongGop": ZERO,
                "dieuChinhHoanTien": ZERO,
                "hoaHongThuan": ZERO,
                "tyLeApDungGanNhat": Decimal(entry.tyLeApDung),
                "lanGhiNhanGanNhat": entry.ngayTao,
            },
        )
        amt = Decimal(entry.soTienPhanChia)
        if entry.loaiButToan == "SALE_RECOGNITION":
            bucket["soLuotBanHopLe"] += 1
            bucket["doanhThuCoSo"] += Decimal(entry.soTienCoSo)
            bucket["hoaHongGop"] += amt
        else:
            bucket["dieuChinhHoanTien"] += abs(amt)
        bucket["hoaHongThuan"] = bucket["hoaHongGop"] - bucket["dieuChinhHoanTien"]
        if entry.ngayTao > bucket["lanGhiNhanGanNhat"]:
            bucket["lanGhiNhanGanNhat"] = entry.ngayTao
            bucket["tyLeApDungGanNhat"] = Decimal(entry.tyLeApDung)

    return sorted(by_course.values(), key=lambda x: x["hoaHongThuan"], reverse=True)


def get_expert_commission_ledger(
    db: Session,
    user: NguoiDung,
    *,
    env: str = "SANDBOX",
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    norm_env = normalize_payment_env(env)
    safe_page = max(1, int(page))
    safe_size = min(100, max(1, int(page_size)))

    base_stmt = (
        select(PhanChiaDoanhThu, ChiTietDonHang, DonHang.maSoDonHang, ChinhSachHoaHong.phienBan)
        .join(ChiTietDonHang, PhanChiaDoanhThu.maChiTietDonHang == ChiTietDonHang.maChiTietDonHang)
        .join(DonHang, PhanChiaDoanhThu.maDonHang == DonHang.maDonHang)
        .join(ChinhSachHoaHong, PhanChiaDoanhThu.maChinhSach == ChinhSachHoaHong.maChinhSach)
        .where(
            PhanChiaDoanhThu.vaiTroHuong == "EXPERT",
            PhanChiaDoanhThu.maNguoiHuong == user.maNguoiDung,
            PhanChiaDoanhThu.moiTruongThanhToan == norm_env,
        )
    )
    base_stmt = _apply_date_filters(base_stmt, date_from, date_to)

    count_stmt = select(func.count(PhanChiaDoanhThu.maPhanChia)).where(
        PhanChiaDoanhThu.vaiTroHuong == "EXPERT",
        PhanChiaDoanhThu.maNguoiHuong == user.maNguoiDung,
        PhanChiaDoanhThu.moiTruongThanhToan == norm_env,
    )
    count_stmt = _apply_date_filters(count_stmt, date_from, date_to)
    total = int(db.scalar(count_stmt) or 0)

    rows = db.execute(
        base_stmt.order_by(PhanChiaDoanhThu.ngayTao.desc(), PhanChiaDoanhThu.maPhanChia.desc())
        .offset((safe_page - 1) * safe_size)
        .limit(safe_size)
    ).all()

    items = [
        {
            "maPhanChia": int(entry.maPhanChia),
            "maDonHang": int(entry.maDonHang),
            "maSoDonHang": ma_so_don_hang,
            "maChiTietDonHang": int(entry.maChiTietDonHang),
            "maKhoaHoc": int(item.maKhoaHoc),
            "tieuDeKhoaHoc": item.tieuDeSnapshot,
            "loaiButToan": entry.loaiButToan,
            "moiTruongThanhToan": entry.moiTruongThanhToan,
            "soTienCoSo": Decimal(entry.soTienCoSo),
            "tyLeApDung": Decimal(entry.tyLeApDung),
            "soTienPhanChia": Decimal(entry.soTienPhanChia),
            "phienBanChinhSach": int(policy_ver),
            "maHoanTien": entry.maHoanTien,
            "maPhanChiaGoc": entry.maPhanChiaGoc,
            "ngayTao": entry.ngayTao,
        }
        for entry, item, ma_so_don_hang, policy_ver in rows
    ]
    return {
        "moiTruongThanhToan": norm_env,
        "total": total,
        "page": safe_page,
        "pageSize": safe_size,
        "items": items,
    }


# ---------------------------------------------------------------------------
# 6. Provider Revenue Breakdown Helper (Used by commerce_admin_service)
# ---------------------------------------------------------------------------
def get_provider_split_breakdown(
    db: Session,
    *,
    provider_id: int,
    env: str | None = None,
) -> dict[str, Any]:
    """Compute post-M4 split metrics per item and overall for a Provider, separating pre-M4 orders."""
    stmt = (
        select(PhanChiaDoanhThu, ChinhSachHoaHong.phienBan)
        .join(ChiTietDonHang, PhanChiaDoanhThu.maChiTietDonHang == ChiTietDonHang.maChiTietDonHang)
        .join(ChinhSachHoaHong, PhanChiaDoanhThu.maChinhSach == ChinhSachHoaHong.maChinhSach)
        .where(ChiTietDonHang.maNhaCungCap == provider_id)
    )
    if env is not None:
        stmt = stmt.where(PhanChiaDoanhThu.moiTruongThanhToan == normalize_payment_env(env))

    rows = db.execute(stmt).all()
    by_item: dict[int, dict[str, Any]] = {}
    totals = {
        "thuNhapNhaPhatTrienGop": ZERO,
        "thuNhapNhaPhatTrienThuan": ZERO,
        "hoaHongChuyenGiaGop": ZERO,
        "hoaHongChuyenGiaThuan": ZERO,
        "phiNenTangGop": ZERO,
        "phiNenTangThuan": ZERO,
        "dieuChinhHoanTienNhaPhatTrien": ZERO,
        "soMucCoPhanChiaM4": 0,
    }

    for entry, policy_ver in rows:
        iid = int(entry.maChiTietDonHang)
        bucket = by_item.setdefault(
            iid,
            {
                "coPhanChiaM4": True,
                "phienBanChinhSach": int(policy_ver),
                "lyDoKhongCoChuyenGia": None,
                "thuNhapNhaPhatTrien": ZERO,
                "hoaHongChuyenGia": ZERO,
                "phiNenTang": ZERO,
                "dieuChinhHoanTien": ZERO,
                "tyLeNhaPhatTrien": None,
                "tyLeChuyenGia": None,
                "tyLeNenTang": None,
            },
        )
        amt = Decimal(entry.soTienPhanChia)
        if entry.lyDoKhongCoChuyenGia:
            bucket["lyDoKhongCoChuyenGia"] = entry.lyDoKhongCoChuyenGia

        if entry.loaiButToan == "SALE_RECOGNITION":
            if entry.vaiTroHuong == "PROVIDER":
                bucket["thuNhapNhaPhatTrien"] += amt
                bucket["tyLeNhaPhatTrien"] = Decimal(entry.tyLeApDung)
                totals["thuNhapNhaPhatTrienGop"] += amt
                totals["thuNhapNhaPhatTrienThuan"] += amt
            elif entry.vaiTroHuong == "EXPERT":
                bucket["hoaHongChuyenGia"] += amt
                bucket["tyLeChuyenGia"] = Decimal(entry.tyLeApDung)
                totals["hoaHongChuyenGiaGop"] += amt
                totals["hoaHongChuyenGiaThuan"] += amt
            elif entry.vaiTroHuong == "PLATFORM":
                bucket["phiNenTang"] += amt
                bucket["tyLeNenTang"] = Decimal(entry.tyLeApDung)
                totals["phiNenTangGop"] += amt
                totals["phiNenTangThuan"] += amt
        else:
            # REFUND_REVERSAL (negative amount)
            bucket["dieuChinhHoanTien"] += abs(amt)
            if entry.vaiTroHuong == "PROVIDER":
                bucket["thuNhapNhaPhatTrien"] += amt
                totals["thuNhapNhaPhatTrienThuan"] += amt
                totals["dieuChinhHoanTienNhaPhatTrien"] += abs(amt)
            elif entry.vaiTroHuong == "EXPERT":
                bucket["hoaHongChuyenGia"] += amt
                totals["hoaHongChuyenGiaThuan"] += amt
            elif entry.vaiTroHuong == "PLATFORM":
                bucket["phiNenTang"] += amt
                totals["phiNenTangThuan"] += amt

    totals["soMucCoPhanChiaM4"] = len(by_item)
    return {"totals": totals, "byItem": by_item}


# ---------------------------------------------------------------------------
# 7. Admin 3-Party Reconciliation & Expert Commission Overview
# ---------------------------------------------------------------------------
def get_admin_revenue_reconciliation(
    db: Session,
    *,
    env: str = "SANDBOX",
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> dict[str, Any]:
    norm_env = normalize_payment_env(env)
    env_filter_values = ("SANDBOX", "MOCK") if norm_env == "SANDBOX" else ("LIVE",)

    # 1. Ledger totals in selected environment
    ledger_stmt = (
        select(
            PhanChiaDoanhThu,
            ChiTietDonHang,
            DonHang.maSoDonHang,
            ChinhSachHoaHong.phienBan,
            NguoiDung.hoTen,
            NguoiDung.email,
        )
        .join(ChiTietDonHang, PhanChiaDoanhThu.maChiTietDonHang == ChiTietDonHang.maChiTietDonHang)
        .join(DonHang, PhanChiaDoanhThu.maDonHang == DonHang.maDonHang)
        .join(ChinhSachHoaHong, PhanChiaDoanhThu.maChinhSach == ChinhSachHoaHong.maChinhSach)
        .outerjoin(NguoiDung, PhanChiaDoanhThu.maNguoiHuong == NguoiDung.maNguoiDung)
        .where(PhanChiaDoanhThu.moiTruongThanhToan == norm_env)
    )
    ledger_stmt = _apply_date_filters(ledger_stmt, date_from, date_to)
    ledger_rows = db.execute(
        ledger_stmt.order_by(PhanChiaDoanhThu.ngayTao.desc(), PhanChiaDoanhThu.maPhanChia.desc())
    ).all()

    provider_net = ZERO
    expert_net = ZERO
    platform_net = ZERO
    total_sale_ledger = ZERO
    total_reversal_ledger = ZERO
    ledger_order_ids: set[int] = set()
    no_expert_courses: dict[int, dict[str, Any]] = {}
    expert_totals: dict[int, dict[str, Any]] = {}
    recent_ledger: list[dict[str, Any]] = []

    for entry, item, ma_so_don, policy_ver, recipient_name, recipient_email in ledger_rows:
        amt = Decimal(entry.soTienPhanChia)
        ledger_order_ids.add(int(entry.maDonHang))

        if entry.loaiButToan == "SALE_RECOGNITION":
            total_sale_ledger += amt
        else:
            total_reversal_ledger += abs(amt)

        if entry.vaiTroHuong == "PROVIDER":
            provider_net += amt
        elif entry.vaiTroHuong == "EXPERT":
            expert_net += amt
            if entry.maNguoiHuong is not None:
                uid = int(entry.maNguoiHuong)
                eb = expert_totals.setdefault(
                    uid,
                    {
                        "maNguoiDung": uid,
                        "hoTen": recipient_name or f"Chuyên gia #{uid}",
                        "email": recipient_email,
                        "hoaHongGop": ZERO,
                        "dieuChinhHoanTien": ZERO,
                        "hoaHongThuan": ZERO,
                        "soLuotBan": 0,
                        "khoaHocIds": set(),
                    },
                )
                if entry.loaiButToan == "SALE_RECOGNITION":
                    eb["hoaHongGop"] += amt
                    eb["soLuotBan"] += 1
                    eb["khoaHocIds"].add(int(item.maKhoaHoc))
                else:
                    eb["dieuChinhHoanTien"] += abs(amt)
                eb["hoaHongThuan"] = eb["hoaHongGop"] - eb["dieuChinhHoanTien"]
        elif entry.vaiTroHuong == "PLATFORM":
            platform_net += amt
            if (
                entry.loaiButToan == "SALE_RECOGNITION"
                and entry.lyDoKhongCoChuyenGia == NO_ELIGIBLE_EXPERT_REASON
            ):
                cid = int(item.maKhoaHoc)
                nc = no_expert_courses.setdefault(
                    cid,
                    {
                        "maKhoaHoc": cid,
                        "tieuDeKhoaHoc": item.tieuDeSnapshot,
                        "soLuotBan": 0,
                        "tongDoanhThuCoSo": ZERO,
                        "lyDo": "Chưa có chuyên gia đủ điều kiện hưởng hoa hồng (áp dụng Phương án A: 80% / 0% / 20%)",
                        "maLyDo": NO_ELIGIBLE_EXPERT_REASON,
                    },
                )
                nc["soLuotBan"] += 1
                nc["tongDoanhThuCoSo"] += Decimal(entry.soTienCoSo)

        if len(recent_ledger) < 50:
            recent_ledger.append(
                {
                    "maPhanChia": int(entry.maPhanChia),
                    "maDonHang": int(entry.maDonHang),
                    "maSoDonHang": ma_so_don,
                    "maChiTietDonHang": int(entry.maChiTietDonHang),
                    "maKhoaHoc": int(item.maKhoaHoc),
                    "tieuDeKhoaHoc": item.tieuDeSnapshot,
                    "vaiTroHuong": entry.vaiTroHuong,
                    "maNguoiHuong": entry.maNguoiHuong,
                    "tenNguoiHuong": recipient_name
                    or ("EduSuggest-UTE" if entry.vaiTroHuong == "PLATFORM" else None),
                    "loaiButToan": entry.loaiButToan,
                    "moiTruongThanhToan": entry.moiTruongThanhToan,
                    "soTienCoSo": Decimal(entry.soTienCoSo),
                    "tyLeApDung": Decimal(entry.tyLeApDung),
                    "soTienPhanChia": amt,
                    "phienBanChinhSach": int(policy_ver),
                    "lyDoKhongCoChuyenGia": entry.lyDoKhongCoChuyenGia,
                    "ngayTao": entry.ngayTao,
                }
            )

    # 2. Compare against PAID/REFUNDED orders in same environment (separate pre-M4 vs post-M4)
    order_stmt = select(DonHang).where(
        DonHang.trangThai.in_(("PAID", "REFUNDED")),
        DonHang.moiTruongThanhToan.in_(env_filter_values),
    )
    if date_from is not None:
        order_stmt = order_stmt.where(DonHang.ngayTao >= _normalize_dt(date_from))
    if date_to is not None:
        order_stmt = order_stmt.where(DonHang.ngayTao <= _normalize_dt(date_to))
    orders = list(db.scalars(order_stmt).all())

    total_paid_orders_all = ZERO
    total_paid_orders_post_m4 = ZERO
    total_paid_orders_pre_m4 = ZERO
    pre_m4_order_count = 0
    post_m4_order_count = 0

    for o in orders:
        amt = Decimal(o.tongTien or 0)
        if o.trangThai == "PAID":
            total_paid_orders_all += amt
        if int(o.maDonHang) in ledger_order_ids:
            post_m4_order_count += 1
            if o.trangThai == "PAID":
                total_paid_orders_post_m4 += amt
        else:
            pre_m4_order_count += 1
            if o.trangThai == "PAID":
                total_paid_orders_pre_m4 += amt

    ledger_net_total = provider_net + expert_net + platform_net
    reconciliation_delta = total_paid_orders_post_m4 - ledger_net_total

    active_policy = resolve_policy_for_timestamp(db, _utc_now())

    return {
        "moiTruongThanhToan": norm_env,
        "chinhSachHienHanh": (
            {
                "maChinhSach": int(active_policy.maChinhSach),
                "phienBan": int(active_policy.phienBan),
                "tyLeNhaPhatTrien": Decimal(active_policy.tyLeNhaPhatTrien),
                "tyLeChuyenGia": Decimal(active_policy.tyLeChuyenGia),
                "tyLeNenTang": Decimal(active_policy.tyLeNenTang),
                "ngayHieuLuc": active_policy.ngayHieuLuc,
            }
            if active_policy is not None
            else None
        ),
        "tongDoanhThuDonHangPaid": total_paid_orders_all,
        "tongDoanhThuTruocM4": total_paid_orders_pre_m4,
        "soDonTruocM4": pre_m4_order_count,
        "tongDoanhThuSauM4": total_paid_orders_post_m4,
        "soDonSauM4": post_m4_order_count,
        "tongPhanChiaGop": total_sale_ledger,
        "tongDieuChinhHoanTien": total_reversal_ledger,
        "tongPhanChiaThuan": ledger_net_total,
        "chenhLechDoiSoat": reconciliation_delta,
        "phanNhaPhatTrienThuan": provider_net,
        "phanChuyenGiaThuan": expert_net,
        "phanNenTangThuan": platform_net,
        "donViTienTe": "VND",
        "hoaHongTheoChuyenGia": [
            {
                "maNguoiDung": v["maNguoiDung"],
                "hoTen": v["hoTen"],
                "email": v["email"],
                "soKhoaHoc": len(v["khoaHocIds"]),
                "soLuotBan": v["soLuotBan"],
                "hoaHongGop": v["hoaHongGop"],
                "dieuChinhHoanTien": v["dieuChinhHoanTien"],
                "hoaHongThuan": v["hoaHongThuan"],
            }
            for v in sorted(expert_totals.values(), key=lambda x: x["hoaHongThuan"], reverse=True)
        ],
        "khoaHocKhongCoChuyenGia": sorted(
            no_expert_courses.values(),
            key=lambda x: x["tongDoanhThuCoSo"],
            reverse=True,
        ),
        "butToanGanDay": recent_ledger,
    }
