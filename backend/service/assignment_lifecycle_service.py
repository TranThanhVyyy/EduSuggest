"""GĐ3.3B Assignment Lifecycle Service, Centralized Ownership Guard (SEC-02 Closure),
Automatic Reassignment, and ADMIN Exception Handling.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from models import (
    BaiHoc,
    ChuyenGia,
    DanhGiaChuyenGia,
    HangDoiPhanCong,
    KhoaHoc,
    NguoiDung,
    NhaCungCapKhoaHoc,
    PhanCongKiemDuyet,
    TaiLieu,
)
from repository import assignment_repository
from schemas.assignment import TargetType
from service import assignment_queue_service, notification_service
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
    _require_verified_expert,
)

MAX_DRAFT_JSON_BYTES = 65_536
VALID_DECLINE_REASONS = {
    "WORKLOAD_PERSONAL",
    "CONFLICT_OF_INTEREST",
    "SYSTEM_MISASSIGNMENT",
    "TECHNICAL_ISSUE",
    "OTHER",
}


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _material_access_reference(material: TaiLieu) -> str | None:
    value = material.duongDanTep
    if value and value.startswith("private://materials/"):
        return f"/api/materials/{int(material.maTaiLieu)}/file"
    return value


def _allowed_actions_for_assignment(pc: PhanCongKiemDuyet, now: datetime) -> list[str]:
    if pc.trangThai == "ASSIGNED":
        if now < pc.hanTiepNhan:
            return ["accept", "decline"]
        return []
    if pc.trangThai == "ACCEPTED":
        return ["start", "save_draft", "decide"]
    if pc.trangThai == "IN_PROGRESS":
        return ["save_draft", "decide"]
    return []


def _is_overdue_review(pc: PhanCongKiemDuyet, now: datetime) -> bool:
    return (
        pc.trangThai in ("ACCEPTED", "IN_PROGRESS")
        and pc.hanKiemDuyet is not None
        and now >= pc.hanKiemDuyet
    )


def _target_type_and_id(pc: PhanCongKiemDuyet) -> tuple[TargetType, int]:
    if pc.maKhoaHoc is not None:
        return "COURSE", int(pc.maKhoaHoc)
    return "MATERIAL", int(pc.maTaiLieu)


def require_owned_review_assignment(
    db: Session,
    *,
    user_id: int,
    assignment_id: int | None = None,
    target_type: TargetType | None = None,
    target_id: int | None = None,
    allowed_states: set[str] | None = None,
    require_current_round: bool = False,
    require_current_eligibility: bool = False,
    for_update: bool = False,
) -> tuple[ChuyenGia, PhanCongKiemDuyet, KhoaHoc | TaiLieu]:
    """Centralized SEC-02 Ownership Guard.

    Enforces:
      1. Role EXPERT, account ACTIVE, password changed, profile VERIFIED (SEC-01).
      2. Assignment exists and belongs to the authenticated expert (never leaks others' data).
      3. Optional target_type/target_id match.
      4. Optional allowed_states match.
      5. Optional current review round match.
    """
    # Lock target first if target_id is known and for_update=True (ARCH-05 ordering!)
    target: KhoaHoc | TaiLieu | None = None
    if target_type is not None and target_id is not None:
        target, _ = assignment_repository.get_target(
            db, target_type, target_id, for_update=for_update
        )
        if target is None:
            raise WorkflowNotFoundError("Không tìm thấy nội dung kiểm duyệt.")

    expert = _require_verified_expert(db, user_id, for_update=for_update)

    stmt = select(PhanCongKiemDuyet)
    if assignment_id is not None:
        stmt = stmt.where(PhanCongKiemDuyet.maPhanCong == assignment_id)
    elif target_type is not None and target_id is not None:
        col = (
            PhanCongKiemDuyet.maKhoaHoc
            if target_type == "COURSE"
            else PhanCongKiemDuyet.maTaiLieu
        )
        stmt = stmt.where(
            col == target_id,
            PhanCongKiemDuyet.maChuyenGia == expert.maChuyenGia,
        ).order_by(PhanCongKiemDuyet.maPhanCong.desc())
    else:
        raise WorkflowNotFoundError("Thiếu thông tin phân công kiểm duyệt.")

    if for_update:
        stmt = stmt.with_for_update()

    pc = db.scalars(stmt.execution_options(populate_existing=True)).first()
    if pc is None or int(pc.maChuyenGia) != int(expert.maChuyenGia):
        # Consistent 403/404 without revealing whether another expert owns this ID
        raise WorkflowForbiddenError(
            "Bạn không có nhiệm vụ kiểm duyệt hợp lệ đối với nội dung này."
        )

    pc_type, pc_target_id = _target_type_and_id(pc)
    if target_type is not None and pc_type != target_type:
        raise WorkflowForbiddenError("Loại đối tượng không khớp với nhiệm vụ được giao.")
    if target_id is not None and pc_target_id != target_id:
        raise WorkflowForbiddenError("Đối tượng không khớp với nhiệm vụ được giao.")

    if target is None:
        target, _ = assignment_repository.get_target(
            db, pc_type, pc_target_id, for_update=for_update
        )
        if target is None:
            raise WorkflowNotFoundError("Không tìm thấy nội dung gắn với nhiệm vụ.")

    if require_current_round:
        cur_round = int(target.soVongKiemDuyetHienTai or 0)
        if int(pc.soVongKiemDuyet) != cur_round:
            raise WorkflowConflictError(
                "Nhiệm vụ thuộc vòng kiểm duyệt cũ và không còn hiệu lực."
            )

    if allowed_states is not None and pc.trangThai not in allowed_states:
        raise WorkflowConflictError(
            f"Trạng thái nhiệm vụ ({pc.trangThai}) không cho phép thực hiện thao tác này."
        )

    if require_current_eligibility:
        from service import eligibility_service

        eligibility_service.lock_expert_eligibility(db, int(expert.maChuyenGia))
        reasons = eligibility_service.current_assignment_ineligibility_reasons(
            db,
            expert_id=int(expert.maChuyenGia),
            target_type=pc_type,
            target_id=pc_target_id,
            category_id=int(pc.maDanhMuc),
        )
        if reasons:
            raise WorkflowForbiddenError(
                "Expert eligibility is no longer valid: " + ", ".join(reasons)
            )

    return expert, pc, target


def _serialize_expert_summary(
    pc: PhanCongKiemDuyet, title: str | None, now: datetime
) -> dict[str, Any]:
    t_type, t_id = _target_type_and_id(pc)
    return {
        "maPhanCong": int(pc.maPhanCong),
        "loaiDoiTuong": t_type,
        "maDoiTuong": t_id,
        "tieuDeDoiTuong": title,
        "maDanhMuc": int(pc.maDanhMuc),
        "soVongKiemDuyet": int(pc.soVongKiemDuyet),
        "trangThai": pc.trangThai,
        "phuongThucPhanCong": pc.phuongThucPhanCong,
        "diemPhuHop": float(pc.diemPhuHop) if pc.diemPhuHop is not None else None,
        "lyDoPhanCong": pc.lyDoPhanCong,
        "ngayPhanCong": pc.ngayPhanCong,
        "hanTiepNhan": pc.hanTiepNhan,
        "hanKiemDuyet": pc.hanKiemDuyet,
        "ngayChapNhan": pc.ngayChapNhan,
        "ngayBatDau": pc.ngayBatDau,
        "ngayHoanThanh": pc.ngayHoanThanh,
        "isOverdueReview": _is_overdue_review(pc, now),
        "allowedActions": _allowed_actions_for_assignment(pc, now),
    }


def list_my_assignments(
    db: Session,
    user_id: int,
    *,
    status: str | None = None,
    target_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    expert = _require_verified_expert(db, user_id)
    ts = now or _utc_now()
    stmt = (
        select(PhanCongKiemDuyet)
        .options(
            joinedload(PhanCongKiemDuyet.khoaHoc),
            joinedload(PhanCongKiemDuyet.taiLieu),
        )
        .where(PhanCongKiemDuyet.maChuyenGia == expert.maChuyenGia)
    )
    if status:
        stmt = stmt.where(PhanCongKiemDuyet.trangThai == status)
    if target_type == "COURSE":
        stmt = stmt.where(PhanCongKiemDuyet.maKhoaHoc.is_not(None))
    elif target_type == "MATERIAL":
        stmt = stmt.where(PhanCongKiemDuyet.maTaiLieu.is_not(None))

    rows = list(
        db.scalars(
            stmt.order_by(PhanCongKiemDuyet.ngayPhanCong.desc(), PhanCongKiemDuyet.maPhanCong.desc())
            .offset(offset)
            .limit(min(limit, 100))
        ).unique().all()
    )
    results = []
    for pc in rows:
        title = (
            pc.khoaHoc.tieuDe
            if pc.khoaHoc is not None
            else (pc.taiLieu.tieuDe if pc.taiLieu is not None else None)
        )
        results.append(_serialize_expert_summary(pc, title, ts))
    return results


def get_my_assignment_detail(
    db: Session,
    user_id: int,
    assignment_id: int,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Section 45 Access Matrix strictly enforced by assignment state."""
    ts = now or _utc_now()
    _, pc, target = require_owned_review_assignment(
        db, user_id=user_id, assignment_id=assignment_id
    )
    t_type, _ = _target_type_and_id(pc)
    data = _serialize_expert_summary(pc, target.tieuDe, ts)
    data["chiTietDiem"] = pc.chiTietDiem
    data["banNhapDanhGia"] = (
        pc.banNhapDanhGia if pc.trangThai in ("ACCEPTED", "IN_PROGRESS", "COMPLETED") else None
    )
    data["noiDungKiemDuyet"] = None
    data["ketQuaDanhGia"] = None

    # Full private content ONLY when ACCEPTED or IN_PROGRESS on current review round
    if pc.trangThai in ("ACCEPTED", "IN_PROGRESS") and int(pc.soVongKiemDuyet) == int(
        target.soVongKiemDuyetHienTai or 0
    ):
        if t_type == "COURSE":
            assert isinstance(target, KhoaHoc)
            lessons = list(
                db.scalars(
                    select(BaiHoc)
                    .where(BaiHoc.maKhoaHoc == target.maKhoaHoc)
                    .order_by(BaiHoc.thuTu.asc(), BaiHoc.maBaiHoc.asc())
                ).all()
            )
            linked_mats = list(
                db.scalars(
                    select(TaiLieu).where(TaiLieu.maKhoaHoc == target.maKhoaHoc)
                ).all()
            )
            data["noiDungKiemDuyet"] = {
                "maKhoaHoc": target.maKhoaHoc,
                "tieuDe": target.tieuDe,
                "moTa": target.moTa,
                "trinhDo": target.trinhDo,
                "thoiLuong": target.thoiLuong,
                "baiHocs": [
                    {
                        "maBaiHoc": b.maBaiHoc,
                        "tieuDe": b.tieuDe,
                        "noiDung": b.noiDung,
                        "duongDanVideo": b.duongDanVideo,
                        "thuTu": b.thuTu,
                    }
                    for b in lessons
                ],
                "taiLieus": [
                    {
                        "maTaiLieu": m.maTaiLieu,
                        "tieuDe": m.tieuDe,
                        "loai": m.loai,
                        "duongDanTep": _material_access_reference(m),
                    }
                    for m in linked_mats
                ],
            }
        else:
            assert isinstance(target, TaiLieu)
            data["noiDungKiemDuyet"] = {
                "maTaiLieu": target.maTaiLieu,
                "tieuDe": target.tieuDe,
                "moTa": target.moTa,
                "loai": target.loai,
                "duongDanTep": _material_access_reference(target),
            }
    elif pc.trangThai == "COMPLETED":
        review = db.scalars(
            select(DanhGiaChuyenGia).where(DanhGiaChuyenGia.maPhanCong == pc.maPhanCong)
        ).first()
        if review is not None:
            data["ketQuaDanhGia"] = {
                "maDanhGia": review.maDanhGia,
                "trangThai": review.trangThai,
                "noiDungDanhGia": review.noiDungDanhGia,
                "ghiChu": review.ghiChu,
                "ngayTao": review.ngayTao.isoformat() if review.ngayTao else None,
            }

    return data


def accept_assignment(
    db: Session,
    user_id: int,
    assignment_id: int,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Section 31: Accept ASSIGNED assignment before hanTiepNhan (idempotent on ACCEPTED)."""
    ts = now or _utc_now()
    # Pre-read target_type/id so ARCH-05 locks target BEFORE expert & assignment
    pc_probe = db.get(PhanCongKiemDuyet, assignment_id)
    if pc_probe is None:
        raise WorkflowForbiddenError("Bạn không có nhiệm vụ kiểm duyệt hợp lệ.")
    t_type, t_id = _target_type_and_id(pc_probe)

    _, pc, target = require_owned_review_assignment(
        db,
        user_id=user_id,
        assignment_id=assignment_id,
        target_type=t_type,
        target_id=t_id,
        allowed_states={"ASSIGNED", "ACCEPTED"},
        require_current_round=True,
        require_current_eligibility=True,
        for_update=True,
    )
    if target.trangThaiDuyet != "PENDING":
        raise WorkflowConflictError("Nội dung không còn ở trạng thái chờ kiểm duyệt.")

    # Idempotent accept: never extend deadline if already ACCEPTED
    if pc.trangThai == "ACCEPTED":
        return _serialize_expert_summary(pc, target.tieuDe, ts)

    if ts >= pc.hanTiepNhan:
        raise WorkflowConflictError(
            "Nhiệm vụ đã quá hạn tiếp nhận và không thể chấp nhận."
        )

    cfg = assignment_repository.get_singleton_config(db)
    pc.trangThai = "ACCEPTED"
    pc.ngayChapNhan = ts
    pc.hanKiemDuyet = ts + timedelta(hours=int(cfg.hanKiemDuyetGio))
    pc.ngayCapNhat = ts
    notification_service.mark_assignment_notifications_read(
        db, user_id=user_id, assignment_id=assignment_id, now=ts
    )
    db.commit()
    return _serialize_expert_summary(pc, target.tieuDe, ts)


def decline_assignment(
    db: Session,
    user_id: int,
    assignment_id: int,
    *,
    reason_code: str,
    explanation: str,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Section 32: Decline ASSIGNED assignment -> DECLINED + durable REASSIGN_DECLINED."""
    ts = now or _utc_now()
    if reason_code not in VALID_DECLINE_REASONS:
        raise WorkflowConflictError("Mã lý do từ chối không hợp lệ.")
    clean_reason = (explanation or "").strip()
    if len(clean_reason) < 5:
        raise WorkflowConflictError("Vui lòng nhập lý do từ chối rõ ràng (tối thiểu 5 ký tự).")

    pc_probe = db.get(PhanCongKiemDuyet, assignment_id)
    if pc_probe is None:
        raise WorkflowForbiddenError("Bạn không có nhiệm vụ kiểm duyệt hợp lệ.")
    t_type, t_id = _target_type_and_id(pc_probe)

    _, pc, target = require_owned_review_assignment(
        db,
        user_id=user_id,
        assignment_id=assignment_id,
        target_type=t_type,
        target_id=t_id,
        allowed_states={"ASSIGNED"},
        require_current_round=True,
        for_update=True,
    )
    if ts >= pc.hanTiepNhan:
        raise WorkflowConflictError("Nhiệm vụ đã quá hạn tiếp nhận.")

    pc.trangThai = "DECLINED"
    pc.maLyDoTuChoi = reason_code
    pc.lyDoTuChoi = clean_reason
    pc.ngayCapNhat = ts
    cfg = assignment_repository.get_singleton_config(db)
    # Preserve immutable terminal evidence in chiTietDiem for GĐ3.4/GĐ3.5 Accountability (ACC-11)
    details = dict(pc.chiTietDiem or {})
    details["accountabilityEvent"] = {
        "eventType": "DECLINED_ASSIGNMENT",
        "reasonCode": reason_code,
        "explanation": clean_reason,
        "occurredAt": ts.isoformat(),
        "expertId": int(pc.maChuyenGia),
        "policySnapshot": {
            "tinhViPhamHetHan": bool(cfg.tinhViPhamHetHan),
            "khoangThongKeGio": int(cfg.khoangThongKeGio),
            "nguongCanhBao": int(cfg.nguongCanhBao),
            "nguongKhoaTaiKhoan": int(cfg.nguongKhoaTaiKhoan),
            "tuDongKhoa": bool(cfg.tuDongKhoa),
        },
    }
    pc.chiTietDiem = details
    db.flush()

    if target.trangThaiDuyet == "PENDING":
        try:
            assignment_queue_service.enqueue_assignment_job(
                db,
                target_type=t_type,
                target_id=t_id,
                review_round=int(pc.soVongKiemDuyet),
                event_type="REASSIGN_DECLINED",
                source_assignment_id=int(pc.maPhanCong),
                now=ts,
            )
        except assignment_queue_service.QueueValidationError:
            target_label = "Tài liệu" if t_type == "MATERIAL" else "Khóa học"
            notification_service.notify_active_admins(
                db,
                notification_type="ASSIGNMENT_REASSIGN_LIMIT",
                title="Đạt giới hạn tái phân công sau khi chuyên gia từ chối",
                body=f"{target_label} đã đạt giới hạn tái phân công, cần Quản trị viên xử lý thủ công.",
                event_key=f"REASSIGN_LIMIT:{t_type}:{t_id}:R{pc.soVongKiemDuyet}",
                now=ts,
            )

    db.commit()

    # GĐ3.4 fail-closed Accountability hook: record DECLINED_ASSIGNMENT & durable revocation if auto-locked
    from service import accountability_service

    if accountability_service.is_accountability_enabled():
        acc_res = accountability_service.record_violation_for_assignment(
            db,
            assignment_id=int(pc.maPhanCong),
            violation_type="DECLINED_ASSIGNMENT",
            now=ts,
            commit=True,
        )
        if acc_res.autoLocked:
            accountability_service.reconcile_locked_expert_assignments(
                db, expert_id=int(pc.maChuyenGia), now=ts, commit=True
            )

    return _serialize_expert_summary(pc, target.tieuDe, ts)


def start_assignment_review(
    db: Session,
    user_id: int,
    assignment_id: int,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Section 36: Transition ACCEPTED -> IN_PROGRESS and record ngayBatDau."""
    ts = now or _utc_now()
    pc_probe = db.get(PhanCongKiemDuyet, assignment_id)
    if pc_probe is None:
        raise WorkflowForbiddenError("Bạn không có nhiệm vụ kiểm duyệt hợp lệ.")
    t_type, t_id = _target_type_and_id(pc_probe)

    _, pc, target = require_owned_review_assignment(
        db,
        user_id=user_id,
        assignment_id=assignment_id,
        target_type=t_type,
        target_id=t_id,
        allowed_states={"ACCEPTED", "IN_PROGRESS"},
        require_current_round=True,
        require_current_eligibility=True,
        for_update=True,
    )
    if pc.trangThai == "ACCEPTED":
        pc.trangThai = "IN_PROGRESS"
        pc.ngayBatDau = ts
        pc.ngayCapNhat = ts
        db.commit()
    return _serialize_expert_summary(pc, target.tieuDe, ts)


def save_assignment_draft(
    db: Session,
    user_id: int,
    assignment_id: int,
    *,
    draft_data: dict[str, Any],
    now: datetime | None = None,
) -> dict[str, Any]:
    """Section 36: Save private review draft without creating official DanhGiaChuyenGia."""
    ts = now or _utc_now()
    encoded = json.dumps(draft_data, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_DRAFT_JSON_BYTES:
        raise WorkflowConflictError("Bản nháp đánh giá vượt quá kích thước cho phép (64KB).")

    pc_probe = db.get(PhanCongKiemDuyet, assignment_id)
    if pc_probe is None:
        raise WorkflowForbiddenError("Bạn không có nhiệm vụ kiểm duyệt hợp lệ.")
    t_type, t_id = _target_type_and_id(pc_probe)

    _, pc, target = require_owned_review_assignment(
        db,
        user_id=user_id,
        assignment_id=assignment_id,
        target_type=t_type,
        target_id=t_id,
        allowed_states={"ACCEPTED", "IN_PROGRESS"},
        require_current_round=True,
        require_current_eligibility=True,
        for_update=True,
    )
    pc.banNhapDanhGia = draft_data
    pc.ngayCapNhat = ts
    db.commit()
    return _serialize_expert_summary(pc, target.tieuDe, ts)


def submit_assignment_decision(
    db: Session,
    user_id: int,
    assignment_id: int,
    *,
    trang_thai: str,
    noi_dung_danh_gia: str | None = None,
    ghi_chu: str | None = None,
    diem_ky_thuat: Decimal | None = None,
    diem_noi_dung: Decimal | None = None,
    now: datetime | None = None,
) -> tuple[KhoaHoc | TaiLieu, DanhGiaChuyenGia, PhanCongKiemDuyet]:
    """Section 37: Atomic Review Completion (DanhGiaChuyenGia + target + COMPLETED + wake-up)."""
    ts = now or _utc_now()
    if trang_thai not in {"APPROVED", "REJECTED", "NEEDS_REVISION"}:
        raise WorkflowConflictError("Quyết định kiểm duyệt không hợp lệ.")
    note = (ghi_chu or "").strip() or (noi_dung_danh_gia or "").strip() or None
    if trang_thai != "APPROVED" and not note:
        raise WorkflowConflictError(
            "Bắt buộc nhập nhận xét hoặc ghi chú khi từ chối hoặc yêu cầu chỉnh sửa."
        )

    pc_probe = db.get(PhanCongKiemDuyet, assignment_id)
    if pc_probe is None:
        raise WorkflowForbiddenError("Bạn không có nhiệm vụ kiểm duyệt hợp lệ.")
    t_type, t_id = _target_type_and_id(pc_probe)

    expert, pc, target = require_owned_review_assignment(
        db,
        user_id=user_id,
        assignment_id=assignment_id,
        target_type=t_type,
        target_id=t_id,
        allowed_states={"ACCEPTED", "IN_PROGRESS"},
        require_current_round=True,
        require_current_eligibility=True,
        for_update=True,
    )
    if target.trangThaiDuyet != "PENDING":
        raise WorkflowConflictError("Nội dung không còn ở trạng thái chờ kiểm duyệt.")

    review = DanhGiaChuyenGia(
        maKhoaHoc=t_id if t_type == "COURSE" else None,
        maTaiLieu=t_id if t_type == "MATERIAL" else None,
        maChuyenGia=expert.maChuyenGia,
        maPhanCong=pc.maPhanCong,
        noiDungDanhGia=noi_dung_danh_gia,
        diemKyThuat=diem_ky_thuat,
        diemNoiDung=diem_noi_dung,
        ghiChu=ghi_chu,
        trangThai=trang_thai,
        ngayTao=ts,
    )
    db.add(review)

    # Never auto-publish on APPROVED (remains HIDDEN until explicit publish step)
    target.trangThaiDuyet = trang_thai
    target.trangThaiHienThi = "HIDDEN"
    target.ngayCapNhat = ts
    if trang_thai == "APPROVED":
        target.maNguoiDuyet = user_id
        target.ngayDuyet = ts
        target.lyDoTuChoi = None
    else:
        target.maNguoiDuyet = None
        target.ngayDuyet = None
        target.lyDoTuChoi = note

    pc.trangThai = "COMPLETED"
    pc.ngayHoanThanh = ts
    pc.ngayCapNhat = ts
    db.flush()

    # GĐ7.5B + GĐ8.3: Grant expert commission entitlement & activate valid DRAFT quizzes atomically on APPROVED course review
    if t_type == "COURSE" and trang_thai == "APPROVED" and isinstance(target, KhoaHoc):
        from service import quiz_service, revenue_sharing_service

        try:
            revenue_sharing_service.grant_expert_commission_entitlement(
                db,
                course=target,
                review=review,
                expert=expert,
                now=ts,
            )
        except revenue_sharing_service.RevenueConflictError as exc:
            raise WorkflowConflictError(str(exc)) from exc

        quiz_service.activate_course_quizzes_on_approval(
            db,
            course_id=int(target.maKhoaHoc),
            now=ts,
        )

    # Cancel any leftover open jobs for this target and wake WAITING_ELIGIBLE jobs (capacity freed!)
    assignment_queue_service.cancel_open_jobs_for_target(
        db,
        target_type=t_type,
        target_id=t_id,
        reason=f"Review completed with outcome {trang_thai}",
        now=ts,
    )
    assignment_queue_service.wake_waiting_eligible_jobs(db, limit=10, now=ts)

    # Notify PROVIDER idempotently
    if target.maNhaCungCap is not None:
        prov_uid = db.scalar(
            select(NhaCungCapKhoaHoc.maNguoiDung).where(
                NhaCungCapKhoaHoc.maNhaCungCap == target.maNhaCungCap
            )
        )
        if prov_uid is not None:
            target_label = "Khóa học" if t_type == "COURSE" else "Tài liệu"
            outcome_vi = {
                "APPROVED": "Phê duyệt học thuật",
                "NEEDS_REVISION": "Yêu cầu chỉnh sửa",
                "REJECTED": "Từ chối nội dung",
            }.get(trang_thai, trang_thai)
            target_title = (getattr(target, "tieuDe", None) or "").strip()
            body_text = (
                f'{target_label} "{target_title}" đã được kiểm duyệt với kết quả: {outcome_vi}.'
                if target_title
                else f"{target_label} của bạn đã được kiểm duyệt với kết quả: {outcome_vi}."
            )
            notification_service.create_notification_idempotent(
                db,
                recipient_user_id=int(prov_uid),
                notification_type="REVIEW_COMPLETED",
                title="Nội dung của bạn đã có kết quả kiểm duyệt",
                body=body_text,
                event_key=f"REVIEW_DONE:{pc.maPhanCong}",
                payload={
                    "maPhanCong": int(pc.maPhanCong),
                    "loaiDoiTuong": t_type,
                    "maDoiTuong": t_id,
                    "ketQua": trang_thai,
                },
                now=ts,
            )

    db.commit()
    db.refresh(target)
    db.refresh(review)
    db.refresh(pc)
    return target, review, pc


# =====================================================================
# ADMIN Monitoring & Exception Handling
# =====================================================================
def _serialize_admin_assignment(pc: PhanCongKiemDuyet, now: datetime) -> dict[str, Any]:
    t_type, t_id = _target_type_and_id(pc)
    title = (
        pc.khoaHoc.tieuDe
        if pc.khoaHoc is not None
        else (pc.taiLieu.tieuDe if pc.taiLieu is not None else None)
    )
    expert_name = (
        pc.chuyenGia.nguoiDung.hoTen
        if pc.chuyenGia is not None and pc.chuyenGia.nguoiDung is not None
        else None
    )
    cat_name = pc.danhMuc.tenDanhMuc if pc.danhMuc is not None else None
    return {
        "maPhanCong": int(pc.maPhanCong),
        "loaiDoiTuong": t_type,
        "maDoiTuong": t_id,
        "tieuDeDoiTuong": title,
        "maChuyenGia": int(pc.maChuyenGia),
        "tenChuyenGia": expert_name,
        "maDanhMuc": int(pc.maDanhMuc),
        "tenDanhMuc": cat_name,
        "maChuyenMonKhop": pc.maChuyenMonKhop,
        "soVongKiemDuyet": int(pc.soVongKiemDuyet),
        "phuongThucPhanCong": pc.phuongThucPhanCong,
        "trangThai": pc.trangThai,
        "diemPhuHop": float(pc.diemPhuHop) if pc.diemPhuHop is not None else None,
        "chiTietDiem": pc.chiTietDiem,
        "lyDoPhanCong": pc.lyDoPhanCong,
        "ngayPhanCong": pc.ngayPhanCong,
        "hanTiepNhan": pc.hanTiepNhan,
        "hanKiemDuyet": pc.hanKiemDuyet,
        "ngayChapNhan": pc.ngayChapNhan,
        "ngayBatDau": pc.ngayBatDau,
        "ngayHoanThanh": pc.ngayHoanThanh,
        "maLyDoTuChoi": pc.maLyDoTuChoi,
        "lyDoTuChoi": pc.lyDoTuChoi,
        "lyDoHuy": pc.lyDoHuy,
        "isOverdueReview": _is_overdue_review(pc, now),
    }


def admin_list_assignments(
    db: Session,
    *,
    status: str | None = None,
    target_type: str | None = None,
    expert_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    ts = now or _utc_now()
    stmt = select(PhanCongKiemDuyet).options(
        joinedload(PhanCongKiemDuyet.khoaHoc),
        joinedload(PhanCongKiemDuyet.taiLieu),
        joinedload(PhanCongKiemDuyet.chuyenGia).joinedload(ChuyenGia.nguoiDung),
        joinedload(PhanCongKiemDuyet.danhMuc),
    )
    if status:
        stmt = stmt.where(PhanCongKiemDuyet.trangThai == status)
    if target_type == "COURSE":
        stmt = stmt.where(PhanCongKiemDuyet.maKhoaHoc.is_not(None))
    elif target_type == "MATERIAL":
        stmt = stmt.where(PhanCongKiemDuyet.maTaiLieu.is_not(None))
    if expert_id is not None:
        stmt = stmt.where(PhanCongKiemDuyet.maChuyenGia == expert_id)
    rows = list(
        db.scalars(
            stmt.order_by(PhanCongKiemDuyet.ngayPhanCong.desc(), PhanCongKiemDuyet.maPhanCong.desc())
            .offset(offset)
            .limit(min(limit, 100))
        ).unique().all()
    )
    return [_serialize_admin_assignment(pc, ts) for pc in rows]


def admin_get_assignment_detail(
    db: Session, assignment_id: int, *, now: datetime | None = None
) -> dict[str, Any]:
    ts = now or _utc_now()
    pc = db.scalars(
        select(PhanCongKiemDuyet)
        .options(
            joinedload(PhanCongKiemDuyet.khoaHoc),
            joinedload(PhanCongKiemDuyet.taiLieu),
            joinedload(PhanCongKiemDuyet.chuyenGia).joinedload(ChuyenGia.nguoiDung),
            joinedload(PhanCongKiemDuyet.danhMuc),
        )
        .where(PhanCongKiemDuyet.maPhanCong == assignment_id)
    ).first()
    if pc is None:
        raise WorkflowNotFoundError("Không tìm thấy phân công kiểm duyệt.")
    return _serialize_admin_assignment(pc, ts)


def admin_list_queue_jobs(
    db: Session,
    *,
    status: str | None = None,
    target_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    from sqlalchemy import case
    from models import BaiHoc, NhaCungCapKhoaHoc

    status_priority = case(
        (HangDoiPhanCong.trangThai == "WAITING_ELIGIBLE", 0),
        (HangDoiPhanCong.trangThai == "FAILED", 1),
        (HangDoiPhanCong.trangThai == "RETRYING", 2),
        (HangDoiPhanCong.trangThai == "PENDING", 3),
        (HangDoiPhanCong.trangThai == "PROCESSING", 4),
        (HangDoiPhanCong.trangThai == "DONE", 5),
        (HangDoiPhanCong.trangThai == "CANCELLED", 6),
        else_=7,
    )

    stmt = select(HangDoiPhanCong)
    if status:
        stmt = stmt.where(HangDoiPhanCong.trangThai == status)
    if target_type:
        stmt = stmt.where(HangDoiPhanCong.loaiDoiTuong == target_type)
    jobs = list(
        db.scalars(
            stmt.order_by(
                status_priority.asc(),
                HangDoiPhanCong.ngayTao.desc(),
                HangDoiPhanCong.maCongViec.desc(),
            )
            .offset(offset)
            .limit(min(limit, 100))
        ).all()
    )
    if not jobs:
        return []

    course_ids = list({int(j.maKhoaHoc) for j in jobs if j.maKhoaHoc is not None})
    material_ids = list({int(j.maTaiLieu) for j in jobs if j.maTaiLieu is not None})

    course_map: dict[int, KhoaHoc] = {}
    lesson_count_map: dict[int, int] = {}
    if course_ids:
        courses = list(
            db.scalars(
                select(KhoaHoc)
                .options(
                    joinedload(KhoaHoc.danhMuc),
                    joinedload(KhoaHoc.nhaCungCap).joinedload(NhaCungCapKhoaHoc.nguoiDung),
                )
                .where(KhoaHoc.maKhoaHoc.in_(course_ids))
            )
            .unique()
            .all()
        )
        course_map = {int(c.maKhoaHoc): c for c in courses}
        lesson_count_map = {
            int(cid): int(cnt)
            for cid, cnt in db.execute(
                select(BaiHoc.maKhoaHoc, func.count(BaiHoc.maBaiHoc))
                .where(BaiHoc.maKhoaHoc.in_(course_ids))
                .group_by(BaiHoc.maKhoaHoc)
            ).all()
        }

    material_map: dict[int, TaiLieu] = {}
    if material_ids:
        materials = list(
            db.scalars(
                select(TaiLieu)
                .options(
                    joinedload(TaiLieu.baiHoc)
                    .joinedload(BaiHoc.khoaHoc)
                    .joinedload(KhoaHoc.danhMuc)
                )
                .where(TaiLieu.maTaiLieu.in_(material_ids))
            )
            .unique()
            .all()
        )
        material_map = {int(m.maTaiLieu): m for m in materials}

    out: list[dict[str, Any]] = []
    for job in jobs:
        title = None
        category_name = None
        provider_name = None
        lesson_count = None
        level = None
        price = None

        if job.maKhoaHoc is not None and int(job.maKhoaHoc) in course_map:
            c = course_map[int(job.maKhoaHoc)]
            title = c.tieuDe
            category_name = c.danhMuc.tenDanhMuc if c.danhMuc else None
            if c.nhaCungCap and c.nhaCungCap.nguoiDung:
                provider_name = c.nhaCungCap.nguoiDung.hoTen or c.nhaCungCap.nguoiDung.tenTaiKhoan
            lesson_count = lesson_count_map.get(int(job.maKhoaHoc), 0)
            level = c.trinhDo
            price = float(c.gia) if c.gia is not None else None
        elif job.maTaiLieu is not None and int(job.maTaiLieu) in material_map:
            m = material_map[int(job.maTaiLieu)]
            title = m.tieuDe
            if m.baiHoc and m.baiHoc.khoaHoc and m.baiHoc.khoaHoc.danhMuc:
                category_name = m.baiHoc.khoaHoc.danhMuc.tenDanhMuc

        out.append(
            {
                "maCongViec": int(job.maCongViec),
                "loaiDoiTuong": job.loaiDoiTuong,
                "maKhoaHoc": job.maKhoaHoc,
                "maTaiLieu": job.maTaiLieu,
                "tieuDeDoiTuong": title,
                "tenDanhMuc": category_name,
                "tenNhaCungCap": provider_name,
                "soLuongBaiHoc": lesson_count,
                "trinhDo": level,
                "gia": price,
                "soVongKiemDuyet": int(job.soVongKiemDuyet),
                "loaiSuKien": job.loaiSuKien,
                "maPhanCongNguon": job.maPhanCongNguon,
                "khoaChongTrung": job.khoaChongTrung,
                "trangThai": job.trangThai,
                "uuTien": int(job.uuTien),
                "soLanThu": int(job.soLanThu),
                "soLanThuToiDa": int(job.soLanThuToiDa),
                "thoiDiemChayTiepTheo": job.thoiDiemChayTiepTheo,
                "maWorker": job.maWorker,
                "leaseGeneration": int(job.leaseGeneration),
                "hanXuLy": job.hanXuLy,
                "lyDoCho": job.lyDoCho,
                "loiGanNhat": job.loiGanNhat,
                "ngayTao": job.ngayTao,
                "ngayCapNhat": job.ngayCapNhat,
            }
        )
    return out


def admin_get_workload_summary(db: Session) -> list[dict[str, Any]]:
    cfg = assignment_repository.get_singleton_config(db)
    experts = list(
        db.scalars(
            select(ChuyenGia)
            .options(joinedload(ChuyenGia.nguoiDung).joinedload(NguoiDung.vaiTro))
            .order_by(ChuyenGia.maChuyenGia.asc())
        ).unique().all()
    )
    load_rows = db.execute(
        select(
            PhanCongKiemDuyet.maChuyenGia,
            func.count(PhanCongKiemDuyet.maPhanCong),
        )
        .where(PhanCongKiemDuyet.trangThai.in_(assignment_repository.ACTIVE_ASSIGNMENT_STATUSES))
        .group_by(PhanCongKiemDuyet.maChuyenGia)
    ).all()
    load_map = {int(eid): int(cnt) for eid, cnt in load_rows}
    out = []
    for e in experts:
        if e.nguoiDung is None or (e.nguoiDung.vaiTro and e.nguoiDung.vaiTro.tenVaiTro != "EXPERT"):
            continue
        out.append(
            {
                "maChuyenGia": int(e.maChuyenGia),
                "maNguoiDung": int(e.maNguoiDung),
                "hoTen": e.nguoiDung.hoTen,
                "trangThaiTaiKhoan": e.nguoiDung.trangThai,
                "trangThaiHoSo": e.trangThaiHoSo,
                "activeAssignments": load_map.get(int(e.maChuyenGia), 0),
                "maxAssignments": int(cfg.gioiHanTaiToiDa),
            }
        )
    return out


def admin_cancel_assignment(
    db: Session,
    admin_user_id: int,
    assignment_id: int,
    *,
    reason: str,
    requeue: bool = True,
    now: datetime | None = None,
) -> dict[str, Any]:
    """ADMIN cancels an active assignment, preserves draft, optionally enqueues REASSIGN_CANCELLED."""
    ts = now or _utc_now()
    clean_reason = (reason or "").strip()
    if len(clean_reason) < 5:
        raise WorkflowConflictError("Bắt buộc nhập lý do thu hồi (tối thiểu 5 ký tự).")

    pc_probe = db.get(PhanCongKiemDuyet, assignment_id)
    if pc_probe is None:
        raise WorkflowNotFoundError("Không tìm thấy phân công kiểm duyệt.")
    t_type, t_id = _target_type_and_id(pc_probe)

    target, _ = assignment_repository.get_target(db, t_type, t_id, for_update=True)
    pc = db.scalars(
        select(PhanCongKiemDuyet)
        .where(PhanCongKiemDuyet.maPhanCong == assignment_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).first()
    if pc is None:
        raise WorkflowNotFoundError("Không tìm thấy phân công kiểm duyệt.")
    if pc.trangThai not in ("ASSIGNED", "ACCEPTED", "IN_PROGRESS"):
        raise WorkflowConflictError(
            f"Chỉ có thể thu hồi nhiệm vụ đang hoạt động (hiện tại: {pc.trangThai})."
        )

    pc.trangThai = "CANCELLED"
    pc.lyDoHuy = clean_reason
    pc.ngayCapNhat = ts
    details = dict(pc.chiTietDiem or {})
    details["cancellationEvent"] = {
        "cancelledByAdminId": admin_user_id,
        "reason": clean_reason,
        "occurredAt": ts.isoformat(),
    }
    pc.chiTietDiem = details
    db.flush()

    if requeue and target is not None and target.trangThaiDuyet == "PENDING":
        try:
            assignment_queue_service.enqueue_assignment_job(
                db,
                target_type=t_type,
                target_id=t_id,
                review_round=int(pc.soVongKiemDuyet),
                event_type="REASSIGN_CANCELLED",
                source_assignment_id=int(pc.maPhanCong),
                now=ts,
            )
        except assignment_queue_service.QueueValidationError:
            pass

    if pc.chuyenGia and pc.chuyenGia.maNguoiDung:
        notification_service.create_notification_idempotent(
            db,
            recipient_user_id=int(pc.chuyenGia.maNguoiDung),
            notification_type="ASSIGNMENT_CANCELLED",
            title="Nhiệm vụ kiểm duyệt đã bị thu hồi",
            body=f"Nhiệm vụ #{pc.maPhanCong} đã được Quản trị viên thu hồi. Lý do: {clean_reason}",
            event_key=f"ASSIGN_CANCELLED:{pc.maPhanCong}",
            payload={"maPhanCong": int(pc.maPhanCong)},
            now=ts,
        )

    db.commit()
    return _serialize_admin_assignment(pc, ts)


def admin_retry_queue_job(
    db: Session,
    admin_user_id: int,
    job_id: int,
    *,
    now: datetime | None = None,
) -> HangDoiPhanCong:
    """ADMIN retries a FAILED or WAITING_ELIGIBLE job without bypassing reassignment cap."""
    ts = now or _utc_now()
    src_job = db.get(HangDoiPhanCong, job_id)
    if src_job is None:
        raise WorkflowNotFoundError("Không tìm thấy công việc trong hàng đợi.")

    t_type: TargetType = src_job.loaiDoiTuong  # type: ignore[assignment]
    t_id = int(src_job.maKhoaHoc if t_type == "COURSE" else src_job.maTaiLieu)
    target, _ = assignment_repository.get_target(db, t_type, t_id, for_update=True)
    if target is None or target.trangThaiDuyet != "PENDING":
        raise WorkflowConflictError("Nội dung không còn ở trạng thái PENDING.")

    cur_round = int(target.soVongKiemDuyetHienTai or 0)
    if cur_round < 1:
        raise WorkflowConflictError("Nội dung chưa có vòng kiểm duyệt hợp lệ.")

    if assignment_repository.get_active_assignment(db, t_type, t_id) is not None:
        raise WorkflowConflictError("Nội dung đã có phân công đang hoạt động.")

    try:
        new_job, _ = assignment_queue_service.enqueue_assignment_job(
            db,
            target_type=t_type,
            target_id=t_id,
            review_round=cur_round,
            event_type="ADMIN_RETRY",
            priority=1,
            now=ts,
        )
    except assignment_queue_service.QueueValidationError as exc:
        raise WorkflowConflictError(str(exc)) from exc

    db.commit()
    db.refresh(new_job)
    return new_job


def bootstrap_legacy_pending_course(
    db: Session,
    course_id: int,
    *,
    now: datetime | None = None,
) -> tuple[KhoaHoc, HangDoiPhanCong]:
    """Controlled legacy bootstrap (Section 58) for rehearsal on test DB ONLY.

    Transitions legacy PENDING/HIDDEN course with round=0 -> round=1 + idempotent SUBMIT job.
    """
    ts = now or _utc_now()
    course, _ = assignment_repository.get_target(db, "COURSE", course_id, for_update=True)
    if course is None:
        raise WorkflowNotFoundError("Không tìm thấy khóa học.")
    assert isinstance(course, KhoaHoc)
    if course.trangThaiDuyet != "PENDING":
        raise WorkflowConflictError("Khóa học không ở trạng thái PENDING.")
    if course.maDanhMuc is None:
        raise WorkflowConflictError("Khóa học thiếu danh mục hợp lệ.")
    if int(course.soVongKiemDuyetHienTai or 0) == 0:
        course.soVongKiemDuyetHienTai = 1
        course.ngayCapNhat = ts
        db.flush()
    job, _ = assignment_queue_service.enqueue_assignment_job(
        db,
        target_type="COURSE",
        target_id=course.maKhoaHoc,
        review_round=int(course.soVongKiemDuyetHienTai),
        event_type="SUBMIT",
        now=ts,
    )
    db.commit()
    db.refresh(course)
    db.refresh(job)
    return course, job


# =====================================================================
# GĐ3.6 Admin System Config (CauHinhPhanCong) & Expert Management Overview
# =====================================================================
def admin_get_assignment_config(db: Session):
    return assignment_repository.get_singleton_config(db)


def admin_update_assignment_config(
    db: Session,
    *,
    admin_user_id: int,
    updates: dict[str, Any],
    now: datetime | None = None,
):
    """Update CauHinhPhanCong singleton under FOR UPDATE lock without altering historical data."""
    from models import CauHinhPhanCong

    ts = now or _utc_now()
    cfg = db.scalars(
        select(CauHinhPhanCong)
        .where(CauHinhPhanCong.maCauHinh == 1)
        .with_for_update()
    ).first()
    if cfg is None:
        raise WorkflowNotFoundError("Không tìm thấy bản ghi cấu hình phân công (CauHinhPhanCong #1).")

    new_warn = updates.get("nguongCanhBao", cfg.nguongCanhBao)
    new_lock = updates.get("nguongKhoaTaiKhoan", cfg.nguongKhoaTaiKhoan)
    if new_lock <= new_warn:
        raise WorkflowConflictError("Ngưỡng khóa tài khoản phải lớn hơn ngưỡng cảnh báo.")

    allowed_fields = (
        "gioiHanTaiToiDa",
        "hanTiepNhanGio",
        "hanKiemDuyetGio",
        "soLanTaiPhanCongToiDa",
        "khoangThongKeGio",
        "nguongCanhBao",
        "nguongKhoaTaiKhoan",
        "thoiGianTamNgungToiDaNgay",
        "tinhViPhamHetHan",
        "tuDongKhoa",
        "uuTienTuyetDoiChuyenMonChinh",
    )
    for field in allowed_fields:
        if field in updates and updates[field] is not None:
            setattr(cfg, field, updates[field])
    cfg.maNguoiCapNhat = admin_user_id
    cfg.ngayCapNhat = ts
    db.commit()
    db.refresh(cfg)
    return cfg


def admin_get_expert_overview(
    db: Session, *, now: datetime | None = None
) -> dict[str, Any]:
    """Real-time PostgreSQL aggregation for ADMIN Expert Management Dashboard (zero mock data)."""
    from models import ViPhamChuyenGia, YeuCauTamNgungChuyenGia
    from service import accountability_service

    ts = now or _utc_now()
    experts = list(
        db.scalars(
            select(ChuyenGia)
            .options(joinedload(ChuyenGia.nguoiDung).joinedload(NguoiDung.vaiTro))
        ).unique().all()
    )
    expert_rows = [
        e
        for e in experts
        if e.nguoiDung is not None
        and e.nguoiDung.vaiTro is not None
        and e.nguoiDung.vaiTro.tenVaiTro == "EXPERT"
    ]

    total_experts = len(expert_rows)
    verified_experts = sum(1 for e in expert_rows if (e.trangThaiHoSo or "").upper() == "VERIFIED")
    pending_ver_experts = sum(
        1 for e in expert_rows if (e.trangThaiHoSo or "").upper() in ("PENDING", "PENDING_VERIFICATION", "UNVERIFIED", "DRAFT")
    )
    locked_experts = sum(1 for e in expert_rows if (e.nguoiDung.trangThai or "").upper() == "LOCKED")

    paused_expert_ids = set(
        db.scalars(
            select(YeuCauTamNgungChuyenGia.maChuyenGia).where(
                YeuCauTamNgungChuyenGia.trangThai == "APPROVED",
                YeuCauTamNgungChuyenGia.ngayBatDau <= ts,
                YeuCauTamNgungChuyenGia.ngayKetThuc > ts,
            )
        ).all()
    )
    paused_experts = len(paused_expert_ids)

    active_working_ids = set(
        db.scalars(
            select(PhanCongKiemDuyet.maChuyenGia).where(
                PhanCongKiemDuyet.trangThai.in_(assignment_repository.ACTIVE_ASSIGNMENT_STATUSES)
            )
        ).all()
    )
    active_working_experts = len(active_working_ids)

    # Assignment breakdown
    pc_counts = db.execute(
        select(PhanCongKiemDuyet.trangThai, func.count(PhanCongKiemDuyet.maPhanCong)).group_by(
            PhanCongKiemDuyet.trangThai
        )
    ).all()
    assignment_breakdown = {str(st): int(cnt) for st, cnt in pc_counts}
    active_assignments = sum(
        assignment_breakdown.get(st, 0) for st in assignment_repository.ACTIVE_ASSIGNMENT_STATUSES
    )

    overdue_assignments = int(
        db.scalar(
            select(func.count(PhanCongKiemDuyet.maPhanCong)).where(
                (
                    (PhanCongKiemDuyet.trangThai == "ASSIGNED")
                    & (PhanCongKiemDuyet.hanTiepNhan <= ts)
                )
                | (
                    PhanCongKiemDuyet.trangThai.in_(("ACCEPTED", "IN_PROGRESS"))
                    & PhanCongKiemDuyet.hanKiemDuyet.is_not(None)
                    & (PhanCongKiemDuyet.hanKiemDuyet <= ts)
                )
            )
        )
        or 0
    )

    # Queue breakdown
    q_counts = db.execute(
        select(HangDoiPhanCong.trangThai, func.count(HangDoiPhanCong.maCongViec)).group_by(
            HangDoiPhanCong.trangThai
        )
    ).all()
    queue_breakdown = {str(st): int(cnt) for st, cnt in q_counts}
    pending_queue_jobs = sum(
        queue_breakdown.get(st, 0) for st in ("PENDING", "RETRYING", "WAITING_ELIGIBLE", "PROCESSING")
    )

    pending_violations = int(
        db.scalar(
            select(func.count(ViPhamChuyenGia.maViPham)).where(
                ViPhamChuyenGia.trangThaiXuLy == "PENDING_REVIEW"
            )
        )
        or 0
    )
    pending_avail = int(
        db.scalar(
            select(func.count(YeuCauTamNgungChuyenGia.maYeuCau)).where(
                YeuCauTamNgungChuyenGia.trangThai == "PENDING"
            )
        )
        or 0
    )

    # Discipline level breakdown across experts
    discipline_breakdown = {"NORMAL": 0, "WARNING": 0, "FINAL_WARNING": 0, "LOCKED": 0}
    for e in expert_rows:
        if (e.nguoiDung.trangThai or "").upper() == "LOCKED":
            discipline_breakdown["LOCKED"] += 1
        else:
            s = accountability_service.get_expert_accountability_summary(
                db, expert_id=int(e.maChuyenGia), now=ts
            )
            lvl = s["disciplineLevel"]
            discipline_breakdown[lvl] = discipline_breakdown.get(lvl, 0) + 1

    return {
        "totalExperts": total_experts,
        "verifiedExperts": verified_experts,
        "pendingVerificationExperts": pending_ver_experts,
        "activeWorkingExperts": active_working_experts,
        "pausedExperts": paused_experts,
        "lockedExperts": locked_experts,
        "activeAssignments": active_assignments,
        "overdueAssignments": overdue_assignments,
        "pendingQueueJobs": pending_queue_jobs,
        "pendingViolations": pending_violations,
        "pendingAvailabilityRequests": pending_avail,
        "assignmentStatusBreakdown": assignment_breakdown,
        "queueStatusBreakdown": queue_breakdown,
        "disciplineLevelBreakdown": discipline_breakdown,
        "evaluatedAt": ts,
    }


# =====================================================================
# Queue Health, Worker Runtime Verification & Admin Recovery Operations
# =====================================================================
def _is_pid_running(pid: int) -> bool:
    if pid <= 0:
        return False
    import os
    import sys

    if sys.platform == "win32":
        import ctypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        handle = ctypes.windll.kernel32.OpenProcess(
            PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid)
        )
        if not handle:
            return False
        try:
            exit_code = ctypes.c_ulong()
            if ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return int(exit_code.value) == STILL_ACTIVE
            return False
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _inspect_assignment_worker_runtime() -> dict[str, Any]:
    """Read real OS process PID & JSONL heartbeat from prod-assignment-worker control dir."""
    import json
    from pathlib import Path

    backend_dir = Path(__file__).resolve().parents[1]
    control_dir = backend_dir / "logs" / "prod-assignment-worker"
    worker_running = False
    worker_id = None
    worker_pid = None
    last_heartbeat_at = None
    last_event = None

    if control_dir.exists():
        for pid_file in sorted(control_dir.glob("worker-*.pid")):
            try:
                raw = pid_file.read_text(encoding="utf-8").strip()
                if not raw:
                    continue
                if raw.startswith("{"):
                    data = json.loads(raw)
                    pid = int(data.get("pid") or 0)
                    wid = str(data.get("worker_id") or pid_file.stem.replace("worker-", ""))
                else:
                    pid = int(raw.splitlines()[0].strip())
                    wid = pid_file.stem.replace("worker-", "")
                if _is_pid_running(pid):
                    worker_running = True
                    worker_id = wid
                    worker_pid = pid
                    break
            except Exception:
                continue

        log_candidates = sorted(
            control_dir.glob("*.jsonl"),
            key=lambda p: p.stat().st_mtime if p.exists() else 0,
            reverse=True,
        )
        for log_file in log_candidates:
            try:
                lines = [
                    ln.strip()
                    for ln in log_file.read_text(encoding="utf-8", errors="ignore").splitlines()
                    if ln.strip()
                ]
                if lines:
                    last_rec = json.loads(lines[-1])
                    last_heartbeat_at = last_rec.get("timestamp")
                    last_event = last_rec.get("event")
                    if not worker_id:
                        worker_id = last_rec.get("worker_id") or log_file.stem
                    break
            except Exception:
                continue

    return {
        "workerRunning": worker_running,
        "workerId": worker_id,
        "workerPid": worker_pid,
        "lastHeartbeatAt": last_heartbeat_at,
        "lastEvent": last_event,
    }


def admin_get_queue_health(db: Session, *, now: datetime | None = None) -> dict[str, Any]:
    """Real-time PostgreSQL queue consistency & worker status diagnostics."""
    from config.config import get_settings
    from models import ChuyenGiaChuyenMon, ChuyenMon, NhaCungCapKhoaHoc, VaiTro

    ts = now or _utc_now()
    settings = get_settings()

    q_counts = {
        str(st): int(cnt)
        for st, cnt in db.execute(
            select(HangDoiPhanCong.trangThai, func.count(HangDoiPhanCong.maCongViec)).group_by(
                HangDoiPhanCong.trangThai
            )
        ).all()
    }

    stale_processing = int(
        db.scalar(
            select(func.count(HangDoiPhanCong.maCongViec)).where(
                HangDoiPhanCong.trangThai == "PROCESSING",
                HangDoiPhanCong.hanXuLy.is_not(None),
                HangDoiPhanCong.hanXuLy <= ts,
            )
        )
        or 0
    )

    open_course_ids = set(
        int(x)
        for x in db.scalars(
            select(HangDoiPhanCong.maKhoaHoc).where(
                HangDoiPhanCong.loaiDoiTuong == "COURSE",
                HangDoiPhanCong.maKhoaHoc.is_not(None),
                HangDoiPhanCong.trangThai.in_(assignment_queue_service.OPEN_QUEUE_STATUSES),
            )
        ).all()
    )
    active_course_ids = set(
        int(x)
        for x in db.scalars(
            select(PhanCongKiemDuyet.maKhoaHoc).where(
                PhanCongKiemDuyet.maKhoaHoc.is_not(None),
                PhanCongKiemDuyet.trangThai.in_(assignment_repository.ACTIVE_ASSIGNMENT_STATUSES),
            )
        ).all()
    )
    pending_courses = list(
        db.scalars(select(KhoaHoc).where(KhoaHoc.trangThaiDuyet == "PENDING")).all()
    )
    missing_recoverable = 0
    missing_needs_resubmit = 0
    for c in pending_courses:
        cid = int(c.maKhoaHoc)
        if cid in open_course_ids or cid in active_course_ids:
            continue
        if int(c.soVongKiemDuyetHienTai or 0) >= 1:
            missing_recoverable += 1
        else:
            missing_needs_resubmit += 1

    # Count verified active experts with at least one active specialty
    verified_eligible_experts = int(
        db.scalar(
            select(func.count(func.distinct(ChuyenGia.maChuyenGia)))
            .join(NguoiDung, ChuyenGia.maNguoiDung == NguoiDung.maNguoiDung)
            .join(VaiTro, NguoiDung.maVaiTro == VaiTro.maVaiTro)
            .join(ChuyenGiaChuyenMon, ChuyenGiaChuyenMon.maChuyenGia == ChuyenGia.maChuyenGia)
            .join(ChuyenMon, ChuyenMon.maChuyenMon == ChuyenGiaChuyenMon.maChuyenMon)
            .where(
                func.upper(VaiTro.tenVaiTro) == "EXPERT",
                func.upper(NguoiDung.trangThai) == "ACTIVE",
                ChuyenGia.trangThaiHoSo == "VERIFIED",
                ChuyenMon.trangThai == "ACTIVE",
            )
        )
        or 0
    )

    worker_runtime = _inspect_assignment_worker_runtime()
    pending_cnt = q_counts.get("PENDING", 0)
    processing_cnt = q_counts.get("PROCESSING", 0)
    retrying_cnt = q_counts.get("RETRYING", 0)
    waiting_cnt = q_counts.get("WAITING_ELIGIBLE", 0)
    done_cnt = q_counts.get("DONE", 0)
    failed_cnt = q_counts.get("FAILED", 0)
    cancelled_cnt = q_counts.get("CANCELLED", 0)

    return {
        "pending": pending_cnt,
        "processing": processing_cnt,
        "retrying": retrying_cnt,
        "waitingEligible": waiting_cnt,
        "done": done_cnt,
        "failed": failed_cnt,
        "cancelled": cancelled_cnt,
        "totalOpen": pending_cnt + processing_cnt + retrying_cnt + waiting_cnt,
        "staleProcessing": stale_processing,
        "missingQueueTotal": missing_recoverable + missing_needs_resubmit,
        "missingQueueRecoverable": missing_recoverable,
        "missingQueueNeedsResubmit": missing_needs_resubmit,
        "needsIntervention": failed_cnt + stale_processing + missing_needs_resubmit,
        "verifiedEligibleExperts": verified_eligible_experts,
        "autoAssignmentWorkflowEnabled": bool(settings.auto_assignment_workflow_enabled),
        "worker": worker_runtime,
        "evaluatedAt": ts,
    }


def _has_verified_submission_evidence(db: Session, course: KhoaHoc, review_round: int) -> bool:
    """Strict fail-closed check: soVongKiemDuyetHienTai >= 1 alone is NOT sufficient proof
    of a real provider submission (bulk-seeded rows may carry round=1 with ngayCapNhat == ngayTao
    and zero workflow history). Require at least one real prior workflow record (a prior
    HangDoiPhanCong job, a prior PhanCongKiemDuyet, or a prior DanhGiaChuyenGia)."""
    cid = int(course.maKhoaHoc)
    prior_job = db.scalar(
        select(func.count(HangDoiPhanCong.maCongViec)).where(
            HangDoiPhanCong.loaiDoiTuong == "COURSE",
            HangDoiPhanCong.maKhoaHoc == cid,
        )
    )
    if int(prior_job or 0) > 0:
        return True
    prior_pc = db.scalar(
        select(func.count(PhanCongKiemDuyet.maPhanCong)).where(
            PhanCongKiemDuyet.maKhoaHoc == cid,
        )
    )
    if int(prior_pc or 0) > 0:
        return True
    prior_dg = db.scalar(
        select(func.count(DanhGiaChuyenGia.maDanhGia)).where(
            DanhGiaChuyenGia.maKhoaHoc == cid,
        )
    )
    if int(prior_dg or 0) > 0:
        return True
    return False


def admin_recover_course_queue_job(
    db: Session,
    *,
    admin_user_id: int,
    course_id: int,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Fail-closed recovery: ONLY recover a missing queue job when the PENDING course has
    BOTH review_round >= 1 AND real corroborating submission/workflow evidence."""
    from models import BaiHoc

    ts = now or _utc_now()
    course, _ = assignment_repository.get_target(db, "COURSE", course_id, for_update=True)
    if course is None:
        raise WorkflowNotFoundError("Không tìm thấy khóa học.")
    assert isinstance(course, KhoaHoc)
    if course.trangThaiDuyet != "PENDING":
        raise WorkflowConflictError(
            f"Khóa học #{course_id} đang ở trạng thái {course.trangThaiDuyet}, không ở trạng thái chờ duyệt (PENDING)."
        )
    review_round = int(course.soVongKiemDuyetHienTai or 0)
    if review_round < 1:
        raise WorkflowConflictError(
            f"Khóa học #{course_id} chưa có vòng kiểm duyệt hợp lệ (vòng hiện tại = 0). "
            "Không thể tự tạo lệnh phân công; hãy yêu cầu Nhà phát triển khóa học gửi duyệt lại."
        )
    if not _has_verified_submission_evidence(db, course, review_round):
        raise WorkflowConflictError(
            f"Khóa học #{course_id} thiếu bằng chứng gửi kiểm duyệt hợp lệ trong lịch sử nghiệp vụ "
            "(chỉ có vòng=1 từ dữ liệu nạp sẵn, không có lịch sử tác vụ/phân công/đánh giá). "
            "Từ chối tự khôi phục (fail-closed); hãy yêu cầu Nhà phát triển khóa học gửi duyệt lại."
        )
    if course.maDanhMuc is None:
        raise WorkflowConflictError("Khóa học chưa có danh mục hợp lệ.")
    lesson_count = int(
        db.scalar(select(func.count(BaiHoc.maBaiHoc)).where(BaiHoc.maKhoaHoc == course_id)) or 0
    )
    if lesson_count < 1:
        raise WorkflowConflictError("Khóa học chưa có bài học nào để kiểm duyệt.")
    if assignment_repository.get_active_assignment(db, "COURSE", course_id) is not None:
        raise WorkflowConflictError("Khóa học đã có chuyên gia phụ trách đang hoạt động.")

    submit_ts = course.ngayCapNhat or course.ngayTao or ts
    try:
        job, _ = assignment_queue_service.enqueue_assignment_job(
            db,
            target_type="COURSE",
            target_id=int(course.maKhoaHoc),
            review_round=review_round,
            event_type="SUBMIT",
            now=submit_ts,
        )
        db.commit()
    except assignment_queue_service.QueueValidationError as exc:
        db.rollback()
        raise WorkflowConflictError(str(exc)) from exc
    except Exception:
        db.rollback()
        raise

    items = admin_list_queue_jobs(db, target_type="COURSE", limit=100, offset=0)
    for item in items:
        if item["maCongViec"] == int(job.maCongViec):
            return item
    return {
        "maCongViec": int(job.maCongViec),
        "loaiDoiTuong": job.loaiDoiTuong,
        "maKhoaHoc": job.maKhoaHoc,
        "maTaiLieu": job.maTaiLieu,
        "soVongKiemDuyet": int(job.soVongKiemDuyet),
        "loaiSuKien": job.loaiSuKien,
        "maPhanCongNguon": job.maPhanCongNguon,
        "khoaChongTrung": job.khoaChongTrung,
        "trangThai": job.trangThai,
        "uuTien": int(job.uuTien),
        "soLanThu": int(job.soLanThu),
        "soLanThuToiDa": int(job.soLanThuToiDa),
        "thoiDiemChayTiepTheo": job.thoiDiemChayTiepTheo,
        "maWorker": job.maWorker,
        "leaseGeneration": int(job.leaseGeneration),
        "hanXuLy": job.hanXuLy,
        "lyDoCho": job.lyDoCho,
        "loiGanNhat": job.loiGanNhat,
        "ngayTao": job.ngayTao,
        "ngayCapNhat": job.ngayCapNhat,
    }


def admin_request_course_resubmit(
    db: Session,
    *,
    admin_user_id: int,
    course_id: int,
    reason: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Transition a legacy PENDING (round=0) course without valid submission to NEEDS_REVISION
    and notify its Provider so they can review and resubmit atomically."""
    ts = now or _utc_now()
    course, owner_uid = assignment_repository.get_target(db, "COURSE", course_id, for_update=True)
    if course is None:
        raise WorkflowNotFoundError("Không tìm thấy khóa học.")
    assert isinstance(course, KhoaHoc)
    if course.trangThaiDuyet != "PENDING":
        raise WorkflowConflictError(
            f"Khóa học #{course_id} không ở trạng thái chờ duyệt (hiện tại: {course.trangThaiDuyet})."
        )
    if assignment_repository.get_active_assignment(db, "COURSE", course_id) is not None:
        raise WorkflowConflictError("Khóa học đã có phân công chuyên gia đang hoạt động.")

    clean_reason = (reason or "").strip() or (
        "Khóa học chưa có bằng chứng gửi kiểm duyệt hợp lệ trong quy trình tự động. "
        "Vui lòng rà soát nội dung và gửi duyệt lại để hệ thống phân công chuyên gia kiểm duyệt."
    )
    try:
        course.trangThaiDuyet = "NEEDS_REVISION"
        course.trangThaiHienThi = "HIDDEN"
        course.lyDoTuChoi = clean_reason[:500]
        course.ngayCapNhat = ts
        if owner_uid is not None:
            notification_service.create_notification_idempotent(
                db,
                recipient_user_id=int(owner_uid),
                notification_type="COURSE_RESUBMIT_REQUIRED",
                title=f"Cần gửi kiểm duyệt lại khóa học: {course.tieuDe}",
                body=clean_reason,
                event_key=f"ADMIN_REQUEST_RESUBMIT:COURSE:{course_id}:{int(ts.timestamp())}",
                payload={"courseId": int(course_id), "adminUserId": int(admin_user_id)},
                now=ts,
            )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "maKhoaHoc": int(course.maKhoaHoc),
        "tieuDe": course.tieuDe,
        "trangThaiDuyet": course.trangThaiDuyet,
        "lyDoTuChoi": course.lyDoTuChoi,
        "notifiedProviderUserId": owner_uid,
    }


def admin_preview_target_candidates(
    db: Session,
    *,
    target_type: TargetType,
    target_id: int,
) -> dict[str, Any]:
    """Read-only preview of eligible experts and exclusion reasons for Admin inspection."""
    from service import assignment_service

    preview = assignment_service.rank_candidates(db, target_type, target_id)
    expert_ids = [c.maChuyenGia for c in preview.rankedCandidates] + [
        e.maChuyenGia for e in preview.excludedCandidates
    ]
    name_map: dict[int, str] = {}
    if expert_ids:
        rows = (
            db.scalars(
                select(ChuyenGia)
                .options(joinedload(ChuyenGia.nguoiDung))
                .where(ChuyenGia.maChuyenGia.in_(expert_ids))
            )
            .unique()
            .all()
        )
        for cg in rows:
            if cg.nguoiDung:
                name_map[int(cg.maChuyenGia)] = cg.nguoiDung.hoTen or cg.nguoiDung.tenTaiKhoan
    return {
        "targetType": target_type,
        "targetId": target_id,
        "categoryId": preview.categoryId,
        "reviewRound": preview.reviewRound,
        "targetError": preview.targetReason.value if preview.targetReason else None,
        "eligibleCount": len(preview.rankedCandidates),
        "eligibleCandidates": [
            {
                "maChuyenGia": c.maChuyenGia,
                "hoTen": name_map.get(c.maChuyenGia, f"Chuyên gia #{c.maChuyenGia}"),
                "matchType": c.score.matchType,
                "matchedSpecialtyName": c.score.matchedSpecialtyName,
                "activeAssignments": c.score.activeAssignments,
                "maxAssignments": c.score.maxAssignments,
                "totalScore": float(c.score.totalScore),
            }
            for c in preview.rankedCandidates
        ],
        "excludedCount": len(preview.excludedCandidates),
        "excludedSample": [
            {
                "maChuyenGia": e.maChuyenGia,
                "hoTen": name_map.get(e.maChuyenGia, f"Chuyên gia #{e.maChuyenGia}"),
                "reasons": [r.value for r in e.reasons],
            }
            for e in preview.excludedCandidates[:15]
        ],
    }
