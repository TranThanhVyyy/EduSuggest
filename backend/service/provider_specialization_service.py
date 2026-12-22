"""M7 Provider Specialization Control Service.

Authoritative permission source: NhaCungCapDanhMuc (trangThai = 'ACTIVE').
Legacy text columns (chuyenMon) are NEVER used for authorization decisions.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, joinedload

from models import (
    DanhMuc,
    DonXinNhaCungCap,
    DonXinNhaCungCapDanhMuc,
    KhoaHoc,
    NguoiDung,
    NhaCungCapDanhMuc,
    NhaCungCapKhoaHoc,
    VaiTro,
)
from repository import role_repository, user_repository, workflow_repository
from service import notification_service
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
)

PROVIDER_CATEGORY_NOT_AUTHORIZED_CODE = "PROVIDER_CATEGORY_NOT_AUTHORIZED"
PROVIDER_CATEGORY_NOT_AUTHORIZED_MSG = (
    "Bạn chưa được cấp quyền phát triển khóa học thuộc lĩnh vực này. "
    "Vui lòng đăng ký bổ sung chuyên môn."
)


class ProviderCategoryUnauthorizedError(WorkflowForbiddenError):
    """Raised when a provider attempts a write action outside their approved categories."""

    def __init__(self, message: str = PROVIDER_CATEGORY_NOT_AUTHORIZED_MSG) -> None:
        super().__init__(message)
        self.code = PROVIDER_CATEGORY_NOT_AUTHORIZED_CODE


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def validate_optional_https_url(raw: str | None) -> str | None:
    """Validate optional evidence URL (HTTPS only, no credentials, no local/SSRF targets)."""
    if raw is None:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    if len(cleaned) > 500:
        raise WorkflowConflictError("Liên kết minh chứng không được vượt quá 500 ký tự.")
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() != "https" or not parsed.netloc or not parsed.hostname:
        raise WorkflowConflictError("Liên kết minh chứng phải là URL HTTPS hợp lệ (bắt đầu bằng https://).")
    if parsed.username is not None or parsed.password is not None:
        raise WorkflowConflictError("Liên kết minh chứng không được chứa thông tin đăng nhập.")
    host = parsed.hostname.lower()
    if host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or host.endswith(".local"):
        raise WorkflowConflictError("Liên kết minh chứng không được trỏ tới địa chỉ nội bộ.")
    return cleaned


def _dedupe_category_ids(raw_ids: list[int] | None) -> list[int]:
    if not raw_ids:
        return []
    seen: set[int] = set()
    ordered: list[int] = []
    for cid in raw_ids:
        val = int(cid)
        if val <= 0:
            raise WorkflowConflictError("Mã danh mục chuyên môn không hợp lệ.")
        if val not in seen:
            seen.add(val)
            ordered.append(val)
    return ordered


def _load_valid_categories(db: Session, category_ids: list[int]) -> dict[int, DanhMuc]:
    if not category_ids:
        raise WorkflowConflictError("Vui lòng chọn ít nhất một lĩnh vực chuyên môn.")
    rows = list(
        db.scalars(select(DanhMuc).where(DanhMuc.maDanhMuc.in_(category_ids))).all()
    )
    by_id = {int(c.maDanhMuc): c for c in rows}
    missing = [cid for cid in category_ids if cid not in by_id]
    if missing:
        raise WorkflowConflictError(
            f"Danh mục chuyên môn không tồn tại trong hệ thống: {', '.join(str(x) for x in missing)}."
        )
    return by_id


def _sync_provider_display_text(db: Session, provider: NhaCungCapKhoaHoc) -> None:
    """Keep legacy display column NhaCungCapKhoaHoc.chuyenMon readable without ever using it for auth."""
    rows = db.execute(
        select(DanhMuc.tenDanhMuc)
        .join(NhaCungCapDanhMuc, NhaCungCapDanhMuc.maDanhMuc == DanhMuc.maDanhMuc)
        .where(
            NhaCungCapDanhMuc.maNhaCungCap == provider.maNhaCungCap,
            NhaCungCapDanhMuc.trangThai == "ACTIVE",
        )
        .order_by(DanhMuc.tenDanhMuc.asc())
    ).all()
    names = [str(r[0]).strip() for r in rows if r[0]]
    if names:
        provider.chuyenMon = ", ".join(names)[:255]


def get_provider_by_user_id(
    db: Session, user_id: int, *, for_update: bool = False
) -> NhaCungCapKhoaHoc | None:
    stmt = select(NhaCungCapKhoaHoc).where(NhaCungCapKhoaHoc.maNguoiDung == user_id)
    if for_update:
        stmt = stmt.with_for_update()
    return db.scalars(stmt).first()


def get_active_category_ids_for_provider(
    db: Session, provider_id: int
) -> set[int]:
    rows = db.scalars(
        select(NhaCungCapDanhMuc.maDanhMuc).where(
            NhaCungCapDanhMuc.maNhaCungCap == provider_id,
            NhaCungCapDanhMuc.trangThai == "ACTIVE",
        )
    ).all()
    return {int(cid) for cid in rows}


def list_active_categories_for_user(db: Session, user_id: int) -> list[DanhMuc]:
    provider = get_provider_by_user_id(db, user_id)
    if provider is None:
        return []
    return list(
        db.scalars(
            select(DanhMuc)
            .join(NhaCungCapDanhMuc, NhaCungCapDanhMuc.maDanhMuc == DanhMuc.maDanhMuc)
            .where(
                NhaCungCapDanhMuc.maNhaCungCap == provider.maNhaCungCap,
                NhaCungCapDanhMuc.trangThai == "ACTIVE",
            )
            .order_by(DanhMuc.tenDanhMuc.asc(), DanhMuc.maDanhMuc.asc())
        ).all()
    )


def require_provider_category_authorized(
    db: Session,
    *,
    provider_id: int,
    category_id: int | None,
    lock_provider: bool = False,
) -> None:
    """Enforce NhaCungCapDanhMuc ACTIVE permission; raises ProviderCategoryUnauthorizedError (403)."""
    if lock_provider:
        db.execute(
            select(NhaCungCapKhoaHoc.maNhaCungCap)
            .where(NhaCungCapKhoaHoc.maNhaCungCap == provider_id)
            .with_for_update()
        ).first()
    if category_id is None:
        raise ProviderCategoryUnauthorizedError()
    authorized = db.scalar(
        select(NhaCungCapDanhMuc.maQuyenDanhMuc).where(
            NhaCungCapDanhMuc.maNhaCungCap == provider_id,
            NhaCungCapDanhMuc.maDanhMuc == int(category_id),
            NhaCungCapDanhMuc.trangThai == "ACTIVE",
        )
    )
    if authorized is None:
        raise ProviderCategoryUnauthorizedError()


def _serialize_application_items(
    items: list[DonXinNhaCungCapDanhMuc],
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for it in sorted(items, key=lambda x: (x.maDanhMuc, x.maChiTiet)):
        out.append({
            "maChiTiet": int(it.maChiTiet),
            "maDanhMuc": int(it.maDanhMuc),
            "tenDanhMuc": it.danhMuc.tenDanhMuc if it.danhMuc else None,
            "trangThai": it.trangThai,
            "lyDoTuChoi": it.lyDoTuChoi,
            "maNguoiXuLy": it.maNguoiXuLy,
            "ngayXuLy": it.ngayXuLy,
        })
    return out


def serialize_application(
    app_obj: DonXinNhaCungCap, *, include_applicant: bool = False
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "maDon": int(app_obj.maDon),
        "maNguoiDung": int(app_obj.maNguoiDung),
        "loaiDon": app_obj.loaiDon or "INITIAL",
        "toChuc": app_obj.toChuc,
        "kinhNghiem": app_obj.kinhNghiem,
        "lyDoDangKy": app_obj.lyDoDangKy,
        "chuyenMon": app_obj.chuyenMon,
        "gioiThieu": app_obj.gioiThieu,
        "linkMinhChung": app_obj.linkMinhChung,
        "trangThai": app_obj.trangThai,
        "lyDoTuChoi": app_obj.lyDoTuChoi,
        "maNguoiXuLy": app_obj.maNguoiXuLy,
        "ngayGui": app_obj.ngayGui,
        "ngayXuLy": app_obj.ngayXuLy,
        "danhMucs": _serialize_application_items(list(app_obj.chiTietDanhMucs or [])),
    }
    if include_applicant:
        data["hoTen"] = app_obj.nguoiDung.hoTen if app_obj.nguoiDung else None
        data["email"] = app_obj.nguoiDung.email if app_obj.nguoiDung else None
        data["soDienThoai"] = app_obj.nguoiDung.soDienThoai if app_obj.nguoiDung else None
        data["tenTaiKhoan"] = app_obj.nguoiDung.tenTaiKhoan if app_obj.nguoiDung else None
    return data


def _load_application_full(
    db: Session, application_id: int, *, for_update: bool = False
) -> DonXinNhaCungCap | None:
    if for_update:
        # Lock only the primary row first (PostgreSQL forbids FOR UPDATE on outer joins)
        locked = db.scalar(
            select(DonXinNhaCungCap.maDon)
            .where(DonXinNhaCungCap.maDon == application_id)
            .with_for_update()
        )
        if locked is None:
            return None
    stmt = (
        select(DonXinNhaCungCap)
        .options(
            joinedload(DonXinNhaCungCap.nguoiDung).joinedload(NguoiDung.vaiTro),
            joinedload(DonXinNhaCungCap.chiTietDanhMucs).joinedload(DonXinNhaCungCapDanhMuc.danhMuc),
        )
        .where(DonXinNhaCungCap.maDon == application_id)
    )
    return db.scalars(stmt).unique().first()


def list_applications_full(
    db: Session,
    *,
    user_id: int | None = None,
    status: str | None = None,
    loai_don: str | None = None,
) -> list[DonXinNhaCungCap]:
    stmt = (
        select(DonXinNhaCungCap)
        .options(
            joinedload(DonXinNhaCungCap.nguoiDung).joinedload(NguoiDung.vaiTro),
            joinedload(DonXinNhaCungCap.chiTietDanhMucs).joinedload(DonXinNhaCungCapDanhMuc.danhMuc),
        )
        .order_by(DonXinNhaCungCap.ngayGui.desc(), DonXinNhaCungCap.maDon.desc())
    )
    if user_id is not None:
        stmt = stmt.where(DonXinNhaCungCap.maNguoiDung == user_id)
    if status is not None:
        if status not in {"PENDING", "APPROVED", "REJECTED"}:
            raise WorkflowConflictError("Trạng thái hồ sơ không hợp lệ.")
        stmt = stmt.where(DonXinNhaCungCap.trangThai == status)
    if loai_don is not None:
        if loai_don not in {"INITIAL", "ADD_SPECIALTY"}:
            raise WorkflowConflictError("Loại hồ sơ không hợp lệ.")
        stmt = stmt.where(DonXinNhaCungCap.loaiDon == loai_don)
    return list(db.scalars(stmt).unique().all())


def _notify_admins_of_application(db: Session, application: DonXinNhaCungCap) -> None:
    is_additional = application.loaiDon == "ADD_SPECIALTY"
    notification_service.notify_active_admins(
        db,
        notification_type="PROVIDER_APPLICATION_SUBMITTED",
        title="Yêu cầu bổ sung chuyên môn chờ duyệt" if is_additional else "Hồ sơ nhà phát triển khóa học chờ duyệt",
        body=(
            f"Hồ sơ #{application.maDon} đang chờ xét duyệt lĩnh vực bổ sung."
            if is_additional
            else f"Hồ sơ đăng ký #{application.maDon} đang chờ xét duyệt."
        ),
        event_key=f"PROVIDER_APPLICATION_SUBMITTED:{application.maDon}",
        payload={"maDon": int(application.maDon), "loaiDon": application.loaiDon, "trangThai": "PENDING"},
        now=application.ngayGui,
    )


def submit_initial_application(
    db: Session,
    user_id: int,
    *,
    so_dien_thoai: str,
    to_chuc: str,
    ma_danh_mucs: list[int],
    kinh_nghiem: str,
    gioi_thieu: str | None,
    ly_do_dang_ky: str,
    link_minh_chung: str | None = None,
) -> DonXinNhaCungCap:
    user = user_repository.get_by_id(db, user_id)
    if user is None:
        raise WorkflowNotFoundError("Không tìm thấy tài khoản người dùng.")
    role_name = (user.vaiTro.tenVaiTro if user.vaiTro else "").upper()
    if role_name != "USER":
        raise WorkflowForbiddenError("Chỉ tài khoản Học viên mới được gửi đơn đăng ký trở thành Nhà phát triển khóa học.")

    cat_ids = _dedupe_category_ids(ma_danh_mucs)
    cats_by_id = _load_valid_categories(db, cat_ids)
    safe_url = validate_optional_https_url(link_minh_chung)

    pending = db.scalar(
        select(DonXinNhaCungCap.maDon).where(
            DonXinNhaCungCap.maNguoiDung == user_id,
            DonXinNhaCungCap.loaiDon == "INITIAL",
            DonXinNhaCungCap.trangThai == "PENDING",
        )
    )
    if pending is not None:
        raise WorkflowConflictError("Bạn đang có một hồ sơ đăng ký Nhà phát triển chờ xét duyệt.")

    display_names = ", ".join(
        str(cats_by_id[cid].tenDanhMuc or "") for cid in cat_ids if cats_by_id[cid].tenDanhMuc
    )[:255]

    try:
        user.soDienThoai = so_dien_thoai
        application = DonXinNhaCungCap(
            maNguoiDung=user_id,
            loaiDon="INITIAL",
            toChuc=to_chuc,
            kinhNghiem=kinh_nghiem,
            lyDoDangKy=ly_do_dang_ky,
            chuyenMon=display_names or None,
            gioiThieu=gioi_thieu,
            linkMinhChung=safe_url,
            trangThai="PENDING",
            ngayGui=_now(),
        )
        db.add(application)
        db.flush()
        for cid in cat_ids:
            db.add(
                DonXinNhaCungCapDanhMuc(
                    maDon=application.maDon,
                    maDanhMuc=cid,
                    trangThai="PENDING",
                )
            )
        _notify_admins_of_application(db, application)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return _load_application_full(db, int(application.maDon))  # type: ignore[return-value]


def submit_additional_specialty_request(
    db: Session,
    user_id: int,
    *,
    ma_danh_mucs: list[int],
    kinh_nghiem: str,
    ly_do_dang_ky: str,
    to_chuc: str | None = None,
    link_minh_chung: str | None = None,
) -> DonXinNhaCungCap:
    provider = get_provider_by_user_id(db, user_id, for_update=True)
    if provider is None:
        raise WorkflowForbiddenError("Tài khoản chưa có hồ sơ Nhà phát triển khóa học.")

    cat_ids = _dedupe_category_ids(ma_danh_mucs)
    cats_by_id = _load_valid_categories(db, cat_ids)
    safe_url = validate_optional_https_url(link_minh_chung)

    # Reject any category already ACTIVE
    active_ids = get_active_category_ids_for_provider(db, int(provider.maNhaCungCap))
    dup_active = [cid for cid in cat_ids if cid in active_ids]
    if dup_active:
        names = ", ".join(str(cats_by_id[cid].tenDanhMuc or cid) for cid in dup_active)
        raise WorkflowConflictError(
            f"Bạn đã được cấp quyền chuyên môn cho lĩnh vực: {names}."
        )

    # Reject any category already PENDING in an open application
    pending_ids = {
        int(r)
        for r in db.scalars(
            select(DonXinNhaCungCapDanhMuc.maDanhMuc)
            .join(DonXinNhaCungCap, DonXinNhaCungCap.maDon == DonXinNhaCungCapDanhMuc.maDon)
            .where(
                DonXinNhaCungCap.maNguoiDung == user_id,
                DonXinNhaCungCap.trangThai == "PENDING",
                DonXinNhaCungCapDanhMuc.trangThai == "PENDING",
            )
        ).all()
    }
    dup_pending = [cid for cid in cat_ids if cid in pending_ids]
    if dup_pending:
        names = ", ".join(str(cats_by_id[cid].tenDanhMuc or cid) for cid in dup_pending)
        raise WorkflowConflictError(
            f"Lĩnh vực sau đang chờ xét duyệt, không thể gửi trùng: {names}."
        )

    display_names = ", ".join(
        str(cats_by_id[cid].tenDanhMuc or "") for cid in cat_ids if cats_by_id[cid].tenDanhMuc
    )[:255]
    org_name = (to_chuc or "").strip() or (provider.nguoiDung.hoTen if provider.nguoiDung else "Nhà phát triển khóa học")

    try:
        application = DonXinNhaCungCap(
            maNguoiDung=user_id,
            loaiDon="ADD_SPECIALTY",
            toChuc=org_name[:255],
            kinhNghiem=kinh_nghiem,
            lyDoDangKy=ly_do_dang_ky,
            chuyenMon=display_names or None,
            gioiThieu=None,
            linkMinhChung=safe_url,
            trangThai="PENDING",
            ngayGui=_now(),
        )
        db.add(application)
        db.flush()
        for cid in cat_ids:
            db.add(
                DonXinNhaCungCapDanhMuc(
                    maDon=application.maDon,
                    maDanhMuc=cid,
                    trangThai="PENDING",
                )
            )
        _notify_admins_of_application(db, application)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return _load_application_full(db, int(application.maDon))  # type: ignore[return-value]


def review_provider_application(
    db: Session,
    *,
    application_id: int,
    admin_user_id: int,
    approved_category_ids: list[int] | None = None,
    rejected_categories: list[dict[str, Any]] | None = None,
    general_reject_reason: str | None = None,
) -> DonXinNhaCungCap:
    """Transactional, idempotent full/partial review of an INITIAL or ADD_SPECIALTY application."""
    application = _load_application_full(db, application_id, for_update=True)
    if application is None:
        raise WorkflowNotFoundError("Không tìm thấy hồ sơ Nhà phát triển khóa học.")

    items_by_cat = {int(it.maDanhMuc): it for it in (application.chiTietDanhMucs or [])}
    if not items_by_cat:
        raise WorkflowConflictError(
            "Hồ sơ này chưa có danh sách lĩnh vực chuyên môn có cấu trúc. "
            "Không cho phép phê duyệt bỏ qua quy trình xét duyệt từng lĩnh vực."
        )

    approved_set = set(_dedupe_category_ids(approved_category_ids))
    rejected_map: dict[int, str] = {}
    for entry in rejected_categories or []:
        cid = int(entry["maDanhMuc"])
        reason = str(entry.get("lyDoTuChoi") or "").strip()
        if not reason:
            raise WorkflowConflictError(
                "Vui lòng nhập lý do từ chối cho từng lĩnh vực không đạt."
            )
        rejected_map[cid] = reason

    # Idempotency check if already decided
    if application.trangThai != "PENDING":
        existing_approved = {
            cid for cid, it in items_by_cat.items() if it.trangThai == "APPROVED"
        }
        existing_rejected = {
            cid for cid, it in items_by_cat.items() if it.trangThai == "REJECTED"
        }
        if approved_set == existing_approved and set(rejected_map.keys()) == existing_rejected:
            return application
        raise WorkflowConflictError("Hồ sơ này đã được xét duyệt trước đó.")

    overlap = approved_set & set(rejected_map.keys())
    if overlap:
        raise WorkflowConflictError("Một lĩnh vực không thể vừa được phê duyệt vừa bị từ chối.")

    unknown = (approved_set | set(rejected_map.keys())) - set(items_by_cat.keys())
    if unknown:
        raise WorkflowConflictError("Danh sách xét duyệt chứa lĩnh vực không thuộc hồ sơ này.")

    undecided = set(items_by_cat.keys()) - (approved_set | set(rejected_map.keys()))
    if undecided:
        raise WorkflowConflictError(
            "Mỗi lĩnh vực trong hồ sơ phải có quyết định phê duyệt hoặc từ chối rõ ràng."
        )

    user = user_repository.get_by_id(db, application.maNguoiDung)
    if user is None:
        raise WorkflowNotFoundError("Không tìm thấy tài khoản người nộp đơn.")

    now = _now()
    loai_don = (application.loaiDon or "INITIAL").upper()

    try:
        # 1. Update each category decision
        for cid, it in items_by_cat.items():
            it.maNguoiXuLy = admin_user_id
            it.ngayXuLy = now
            if cid in approved_set:
                it.trangThai = "APPROVED"
                it.lyDoTuChoi = None
            else:
                it.trangThai = "REJECTED"
                it.lyDoTuChoi = rejected_map[cid]

        # 2. If zero categories approved -> REJECT application, do NOT change role
        if not approved_set:
            combined_reason = (general_reject_reason or "").strip() or "; ".join(
                f"{items_by_cat[cid].danhMuc.tenDanhMuc if items_by_cat[cid].danhMuc else cid}: {reason}"
                for cid, reason in rejected_map.items()
            )
            application.trangThai = "REJECTED"
            application.lyDoTuChoi = combined_reason
            application.maNguoiXuLy = admin_user_id
            application.ngayXuLy = now
            db.commit()
            return _load_application_full(db, application_id)  # type: ignore[return-value]

        # 3. At least 1 category approved -> ensure provider profile & grant approved categories
        provider = get_provider_by_user_id(db, int(user.maNguoiDung), for_update=True)
        if loai_don == "INITIAL":
            provider_role = role_repository.get_by_name(db, "PROVIDER")
            if provider_role is None:
                raise WorkflowConflictError("Vai trò PROVIDER chưa được cấu hình.")
            current_role = (user.vaiTro.tenVaiTro if user.vaiTro else "").upper()
            if current_role == "USER":
                user.maVaiTro = provider_role.maVaiTro
            if provider is None:
                provider = NhaCungCapKhoaHoc(
                    maNguoiDung=user.maNguoiDung,
                    tieuSu=application.kinhNghiem,
                    chuyenMon=application.chuyenMon,
                )
                db.add(provider)
                db.flush()
        else:
            # ADD_SPECIALTY never changes user's role
            if provider is None:
                raise WorkflowConflictError("Tài khoản chưa có hồ sơ Nhà phát triển khóa học.")

        # 4. Grant or re-grant approved categories (preserving revoke history on re-grant!)
        for cid in sorted(approved_set):
            existing_perm = db.scalars(
                select(NhaCungCapDanhMuc)
                .where(
                    NhaCungCapDanhMuc.maNhaCungCap == provider.maNhaCungCap,
                    NhaCungCapDanhMuc.maDanhMuc == cid,
                )
                .with_for_update()
            ).first()
            if existing_perm is None:
                db.add(
                    NhaCungCapDanhMuc(
                        maNhaCungCap=provider.maNhaCungCap,
                        maDanhMuc=cid,
                        trangThai="ACTIVE",
                        maDonNguon=application.maDon,
                        maNguoiCapQuyen=admin_user_id,
                        ngayCapQuyen=now,
                    )
                )
            else:
                existing_perm.trangThai = "ACTIVE"
                existing_perm.maDonNguon = application.maDon
                existing_perm.maNguoiCapQuyen = admin_user_id
                existing_perm.ngayCapQuyen = now
                # Intentionally preserve previous ngayThuHoi / maNguoiThuHoi / lyDoThuHoi for audit trail

        db.flush()
        _sync_provider_display_text(db, provider)

        application.trangThai = "APPROVED"
        application.maNguoiXuLy = admin_user_id
        application.ngayXuLy = now
        if rejected_map:
            application.lyDoTuChoi = "; ".join(
                f"{items_by_cat[cid].danhMuc.tenDanhMuc if items_by_cat[cid].danhMuc else cid}: {reason}"
                for cid, reason in rejected_map.items()
            )
        else:
            application.lyDoTuChoi = None

        db.commit()
    except Exception:
        db.rollback()
        raise

    return _load_application_full(db, application_id)  # type: ignore[return-value]


def revoke_provider_category(
    db: Session,
    *,
    provider_id: int,
    category_id: int,
    admin_user_id: int,
    reason: str,
) -> dict[str, Any]:
    """Revoke a provider's active category permission and safely pause PENDING courses in that category."""
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise WorkflowConflictError("Vui lòng nhập lý do thu hồi quyền chuyên môn.")

    provider = db.scalars(
        select(NhaCungCapKhoaHoc)
        .where(NhaCungCapKhoaHoc.maNhaCungCap == provider_id)
        .with_for_update()
    ).first()
    if provider is None:
        raise WorkflowNotFoundError("Không tìm thấy hồ sơ Nhà phát triển khóa học.")

    perm = db.scalars(
        select(NhaCungCapDanhMuc)
        .where(
            NhaCungCapDanhMuc.maNhaCungCap == provider_id,
            NhaCungCapDanhMuc.maDanhMuc == category_id,
        )
        .with_for_update()
    ).first()
    if perm is None:
        raise WorkflowNotFoundError("Nhà phát triển chưa có quyền chuyên môn đối với danh mục này.")
    if perm.trangThai == "REVOKED":
        return {
            "maNhaCungCap": provider_id,
            "maDanhMuc": category_id,
            "trangThai": "REVOKED",
            "lyDoThuHoi": perm.lyDoThuHoi,
            "ngayThuHoi": perm.ngayThuHoi,
            "affectedPendingCourseIds": [],
            "idempotentReplay": True,
        }

    now = _now()
    affected_course_ids: list[int] = []
    try:
        perm.trangThai = "REVOKED"
        perm.maNguoiThuHoi = admin_user_id
        perm.ngayThuHoi = now
        perm.lyDoThuHoi = clean_reason

        # Pause any PENDING courses of this provider in this revoked category
        # (NEVER hide/delete existing APPROVED/VISIBLE courses or learner enrollments!)
        pending_courses = list(
            db.scalars(
                select(KhoaHoc)
                .where(
                    KhoaHoc.maNhaCungCap == provider_id,
                    KhoaHoc.maDanhMuc == category_id,
                    KhoaHoc.trangThaiDuyet == "PENDING",
                )
                .with_for_update()
            ).all()
        )
        for course in pending_courses:
            course.trangThaiDuyet = "NEEDS_REVISION"
            course.lyDoTuChoi = (
                "Quyền chuyên môn của Nhà phát triển đối với lĩnh vực này đã bị thu hồi. "
                "Vui lòng đăng ký bổ sung chuyên môn trước khi gửi duyệt lại."
            )
            course.ngayCapNhat = now
            affected_course_ids.append(int(course.maKhoaHoc))

        if affected_course_ids:
            # Cancel pending/retrying assignment queue jobs for paused courses (preserve historical assignments!)
            db.execute(
                text("""
                    UPDATE "HangDoiPhanCong"
                    SET "trangThai" = 'CANCELLED',
                        "ngayCapNhat" = :now
                    WHERE "maKhoaHoc" = ANY(:cids)
                      AND "trangThai" IN ('PENDING', 'RETRYING')
                """),
                {"cids": affected_course_ids, "now": now},
            )

        _sync_provider_display_text(db, provider)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "maNhaCungCap": provider_id,
        "maDanhMuc": category_id,
        "trangThai": "REVOKED",
        "lyDoThuHoi": clean_reason,
        "ngayThuHoi": now,
        "affectedPendingCourseIds": affected_course_ids,
        "idempotentReplay": False,
    }


def get_provider_specialties_overview(db: Session, user_id: int) -> dict[str, Any]:
    provider = get_provider_by_user_id(db, user_id)
    if provider is None:
        raise WorkflowForbiddenError("Tài khoản chưa có hồ sơ Nhà phát triển khóa học.")

    perms = list(
        db.scalars(
            select(NhaCungCapDanhMuc)
            .options(joinedload(NhaCungCapDanhMuc.danhMuc))
            .where(NhaCungCapDanhMuc.maNhaCungCap == provider.maNhaCungCap)
            .order_by(NhaCungCapDanhMuc.maDanhMuc.asc())
        ).all()
    )
    approved = [
        {
            "maQuyenDanhMuc": int(p.maQuyenDanhMuc),
            "maDanhMuc": int(p.maDanhMuc),
            "tenDanhMuc": p.danhMuc.tenDanhMuc if p.danhMuc else None,
            "ngayCapQuyen": p.ngayCapQuyen,
            "maDonNguon": p.maDonNguon,
        }
        for p in perms
        if p.trangThai == "ACTIVE"
    ]
    revoked = [
        {
            "maQuyenDanhMuc": int(p.maQuyenDanhMuc),
            "maDanhMuc": int(p.maDanhMuc),
            "tenDanhMuc": p.danhMuc.tenDanhMuc if p.danhMuc else None,
            "ngayThuHoi": p.ngayThuHoi,
            "lyDoThuHoi": p.lyDoThuHoi,
        }
        for p in perms
        if p.trangThai == "REVOKED"
    ]

    apps = list_applications_full(db, user_id=user_id)
    pending_requests = [serialize_application(a) for a in apps if a.trangThai == "PENDING"]
    rejected_items: list[dict[str, Any]] = []
    for a in apps:
        for it in a.chiTietDanhMucs or []:
            if it.trangThai == "REJECTED":
                rejected_items.append({
                    "maDon": int(a.maDon),
                    "loaiDon": a.loaiDon,
                    "maDanhMuc": int(it.maDanhMuc),
                    "tenDanhMuc": it.danhMuc.tenDanhMuc if it.danhMuc else None,
                    "lyDoTuChoi": it.lyDoTuChoi or a.lyDoTuChoi,
                    "ngayXuLy": it.ngayXuLy or a.ngayXuLy,
                })

    all_categories = [
        {"maDanhMuc": int(c.maDanhMuc), "tenDanhMuc": c.tenDanhMuc, "moTa": c.moTa}
        for c in workflow_repository.list_categories(db)
    ]

    return {
        "maNhaCungCap": int(provider.maNhaCungCap),
        "approvedCategories": approved,
        "revokedCategories": revoked,
        "pendingRequests": pending_requests,
        "rejectedItems": rejected_items,
        "allCategories": all_categories,
    }


def list_admin_provider_specialties(db: Session) -> list[dict[str, Any]]:
    providers = list(
        db.scalars(
            select(NhaCungCapKhoaHoc)
            .options(
                joinedload(NhaCungCapKhoaHoc.nguoiDung),
                joinedload(NhaCungCapKhoaHoc.danhMucQuyen).joinedload(NhaCungCapDanhMuc.danhMuc),
            )
            .order_by(NhaCungCapKhoaHoc.maNhaCungCap.asc())
        ).unique().all()
    )
    course_counts = {
        int(r[0]): int(r[1])
        for r in db.execute(
            select(KhoaHoc.maNhaCungCap, func.count(KhoaHoc.maKhoaHoc)).group_by(KhoaHoc.maNhaCungCap)
        ).all()
        if r[0] is not None
    }
    out: list[dict[str, Any]] = []
    for p in providers:
        perms = sorted(list(p.danhMucQuyen or []), key=lambda x: x.maDanhMuc)
        out.append({
            "maNhaCungCap": int(p.maNhaCungCap),
            "maNguoiDung": p.maNguoiDung,
            "tenTaiKhoan": p.nguoiDung.tenTaiKhoan if p.nguoiDung else None,
            "hoTen": p.nguoiDung.hoTen if p.nguoiDung else None,
            "email": p.nguoiDung.email if p.nguoiDung else None,
            "chuyenMonCu": p.chuyenMon,
            "soKhoaHoc": course_counts.get(int(p.maNhaCungCap), 0),
            "approvedCategories": [
                {
                    "maDanhMuc": int(x.maDanhMuc),
                    "tenDanhMuc": x.danhMuc.tenDanhMuc if x.danhMuc else None,
                    "ngayCapQuyen": x.ngayCapQuyen,
                    "maDonNguon": x.maDonNguon,
                }
                for x in perms
                if x.trangThai == "ACTIVE"
            ],
            "revokedCategories": [
                {
                    "maDanhMuc": int(x.maDanhMuc),
                    "tenDanhMuc": x.danhMuc.tenDanhMuc if x.danhMuc else None,
                    "ngayThuHoi": x.ngayThuHoi,
                    "lyDoThuHoi": x.lyDoThuHoi,
                }
                for x in perms
                if x.trangThai == "REVOKED"
            ],
        })
    return out
