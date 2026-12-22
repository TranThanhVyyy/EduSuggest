"""Authorization and transaction coordination for private material files."""
from __future__ import annotations

from datetime import UTC, datetime

from fastapi import UploadFile
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from models import (
    BaiHoc,
    ChuyenGia,
    KhoaHoc,
    NguoiDung,
    NhaCungCapKhoaHoc,
    PhanCongKiemDuyet,
    TaiLieu,
)
from repository import workflow_repository
from service import assignment_lifecycle_service, eligibility_service
from service.private_file_storage import (
    LocalPrivateFileStorage,
    PrivateFileNotFoundError,
    StoredPrivateFile,
    is_internal_reference,
)
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
)


def _database_namespace(db: Session) -> str:
    return str(db.execute(text("SELECT current_database()")).scalar_one())


def _storage(db: Session) -> LocalPrivateFileStorage:
    return LocalPrivateFileStorage(_database_namespace(db))


def delete_managed_reference(db: Session, reference: str | None) -> None:
    _storage(db).delete(reference)


def _role_name(user: NguoiDung) -> str:
    return ((user.vaiTro.tenVaiTro if user.vaiTro else None) or "").upper()


def _get_material(db: Session, material_id: int, *, for_update: bool = False) -> TaiLieu:
    statement = select(TaiLieu).where(TaiLieu.maTaiLieu == material_id)
    if for_update:
        statement = statement.with_for_update(of=TaiLieu)
    material = db.scalars(statement).first()
    if material is None:
        raise WorkflowNotFoundError("Material was not found.")
    return material

def _assert_expert_current_eligibility(
    db: Session,
    *,
    expert_id: int,
    target_type: str,
    target_id: int,
    category_id: int | None,
) -> None:
    """ACC-15 read-time eligibility gates for private review content."""
    if category_id is None:
        raise WorkflowForbiddenError("The review target has no category.")
    eligibility_service.lock_expert_eligibility(db, expert_id)
    reasons = eligibility_service.current_assignment_ineligibility_reasons(
        db,
        expert_id=expert_id,
        target_type=target_type,  # type: ignore[arg-type]
        target_id=target_id,
        category_id=int(category_id),
    )
    if reasons:
        raise WorkflowForbiddenError(
            "Expert eligibility is no longer valid: " + ", ".join(reasons)
        )


class MaterialAuthRequiredError(WorkflowForbiddenError):
    """Raised when an unauthenticated guest requests a non-public material file."""


def is_standalone_material(material: TaiLieu) -> bool:
    """Authoritative scope check via FK relations only (never inferred from title/type)."""
    return material.maKhoaHoc is None and material.maBaiHoc is None


def is_public_standalone_material(material: TaiLieu) -> bool:
    """True iff the material is standalone, EXPERT-approved, and VISIBLE in the free library."""
    return (
        is_standalone_material(material)
        and material.trangThaiDuyet == "APPROVED"
        and material.trangThaiHienThi == "VISIBLE"
    )


def resolve_material_course_id(db: Session, material: TaiLieu) -> int | None:
    if material.maKhoaHoc is not None:
        return int(material.maKhoaHoc)
    if material.maBaiHoc is not None:
        lesson = db.get(BaiHoc, int(material.maBaiHoc))
        if lesson is not None and lesson.maKhoaHoc is not None:
            return int(lesson.maKhoaHoc)
    return None


def _check_material_read_access(
    db: Session, *, user: NguoiDung | None, material: TaiLieu
) -> None:
    """Unified access guard for reading/downloading a material (standalone or lesson-attached)."""
    # 1. Public standalone free library material: accessible to Guests and all authenticated roles.
    if is_public_standalone_material(material):
        return

    # 2. All other materials (lesson-attached, draft, pending, rejected, needs_revision, hidden)
    #    require authentication.
    if user is None:
        raise MaterialAuthRequiredError(
            "Vui lòng đăng nhập để truy cập tài liệu này."
        )

    role = _role_name(user)
    if role == "ADMIN":
        return

    if role == "PROVIDER":
        provider_id = db.scalar(
            select(NhaCungCapKhoaHoc.maNhaCungCap).where(
                NhaCungCapKhoaHoc.maNguoiDung == user.maNguoiDung
            )
        )
        if provider_id is None or int(provider_id) != int(material.maNhaCungCap or -1):
            raise WorkflowForbiddenError("Provider does not own this material.")
        return

    if role == "EXPERT":
        expert_id = db.scalar(
            select(ChuyenGia.maChuyenGia).where(
                ChuyenGia.maNguoiDung == user.maNguoiDung
            )
        )
        if expert_id is None:
            raise WorkflowForbiddenError("Expert profile is unavailable.")
        material_assignment_exists = db.scalar(
            select(PhanCongKiemDuyet.maPhanCong)
            .where(
                PhanCongKiemDuyet.maChuyenGia == expert_id,
                PhanCongKiemDuyet.maTaiLieu == material.maTaiLieu,
                PhanCongKiemDuyet.trangThai.in_(("ACCEPTED", "IN_PROGRESS")),
            )
            .limit(1)
        )
        resolved_course_id = resolve_material_course_id(db, material)
        target_type = "MATERIAL" if material_assignment_exists is not None else "COURSE"
        target_id = material.maTaiLieu if target_type == "MATERIAL" else resolved_course_id
        if target_id is None:
            raise WorkflowForbiddenError("Expert does not own an active assignment for this material.")
        if target_type == "COURSE":
            course = db.get(KhoaHoc, int(target_id))
            category_id = course.maDanhMuc if course is not None else None
        else:
            category_id = material.maDanhMuc
        expert, assignment, _ = assignment_lifecycle_service.require_owned_review_assignment(
            db,
            user_id=int(user.maNguoiDung),
            target_type=target_type,
            target_id=int(target_id),
            allowed_states={"ACCEPTED", "IN_PROGRESS"},
            require_current_round=True,
        )
        now = datetime.now(UTC).replace(tzinfo=None)
        if assignment.hanKiemDuyet is not None and now >= assignment.hanKiemDuyet:
            raise WorkflowForbiddenError("The review assignment has expired.")
        _assert_expert_current_eligibility(
            db,
            expert_id=int(expert.maChuyenGia),
            target_type=target_type,
            target_id=int(target_id),
            category_id=category_id,
        )
        return

    if role == "USER":
        # Unapproved or hidden materials are NEVER accessible to learners even if course is APPROVED.
        if material.trangThaiDuyet != "APPROVED" or material.trangThaiHienThi != "VISIBLE":
            raise WorkflowForbiddenError("Material is not approved and visible.")
        course_id = resolve_material_course_id(db, material)
        if course_id is not None:
            course = db.get(KhoaHoc, course_id)
            # Preserve ACTIVE learners' access when an APPROVED course is HIDDEN by Admin.
            if (
                course is None
                or course.trangThaiDuyet != "APPROVED"
                or workflow_repository.get_enrollment(
                    db, int(user.maNguoiDung), course_id, active_only=True
                )
                is None
            ):
                raise WorkflowForbiddenError(
                    "Đăng ký khóa học với quyền học hợp lệ trước khi truy cập tài liệu này."
                )
        return

    raise WorkflowForbiddenError("This role cannot access private material files.")


def can_user_read_material(
    db: Session, *, user: NguoiDung | None, material: TaiLieu
) -> bool:
    try:
        _check_material_read_access(db, user=user, material=material)
        return True
    except (WorkflowForbiddenError, WorkflowNotFoundError):
        return False


def authorize_private_file(
    db: Session, *, user: NguoiDung | None, material_id: int
) -> tuple[TaiLieu, StoredPrivateFile]:
    material = _get_material(db, material_id)
    if not is_internal_reference(material.duongDanTep):
        raise WorkflowNotFoundError("This material does not use managed private storage.")

    _check_material_read_access(db, user=user, material=material)

    try:
        stored = _storage(db).open(str(material.duongDanTep))
    except PrivateFileNotFoundError as exc:
        raise WorkflowNotFoundError("The private material file is unavailable.") from exc
    return material, stored


async def replace_provider_file(
    db: Session,
    *,
    user_id: int,
    material_id: int,
    upload: UploadFile,
) -> TaiLieu:
    provider_id = db.scalar(
        select(NhaCungCapKhoaHoc.maNhaCungCap).where(
            NhaCungCapKhoaHoc.maNguoiDung == user_id
        )
    )
    if provider_id is None:
        raise WorkflowForbiddenError("Provider profile is not configured.")
    material = _get_material(db, material_id, for_update=True)
    if int(material.maNhaCungCap or -1) != int(provider_id):
        raise WorkflowNotFoundError("Material was not found for this provider.")
    if material.trangThaiDuyet not in {"DRAFT", "NEEDS_REVISION"}:
        raise WorkflowConflictError(
            "Chỉ tài liệu ở trạng thái bản nháp hoặc yêu cầu chỉnh sửa mới được phép thay tệp."
        )

    storage = _storage(db)
    old_reference = material.duongDanTep
    stored = await storage.save_upload(upload)
    try:
        material.duongDanTep = stored.reference
        material.ngayCapNhat = datetime.now(UTC).replace(tzinfo=None)
        db.commit()
        db.refresh(material)
    except Exception:
        db.rollback()
        storage.delete(stored.reference)
        raise
    storage.delete(old_reference)
    return material
