"""GĐ7.6 Learner Course Reviews & Ratings Service.

Strict business & security rules:
- Strictly separate from DanhGiaChuyenGia (expert academic review).
- Eligibility: USER role + ACTIVE DangKyKhoaHoc + >= 30% completed lessons (computed strictly on Backend;
  for M2 quiz-required lessons, video completion alone does NOT count until quiz is passed).
- One active/historical record per (maNguoiDung, maKhoaHoc) enforced by UNIQUE(maNguoiDung, maKhoaHoc).
- Revoked enrollment: cannot create or edit review; CAN still remove own review.
- Admin-hidden review (HIDDEN): learner CANNOT bypass moderation by editing or re-submitting!
- Public stats & listing: strictly exclude REMOVED and HIDDEN; return avgRating=None when count=0;
  never expose email, phone, or private user fields; single GROUP BY batch query (zero N+1).
- Provider: strictly owner-scoped reply/edit/remove reply; cannot edit stars, learner comment, or hide/delete.
- Admin: search/filter, hide with mandatory reason, restore; cannot edit stars.
"""
from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from models.entities import (
    BaiHoc,
    DangKyKhoaHoc,
    DanhGiaKhoaHoc,
    KhoaHoc,
    LichSuHocTap,
    NguoiDung,
    NhaCungCapKhoaHoc,
)

MIN_COMPLETION_PERCENT = 30.0
MAX_COMMENT_LENGTH = 2000
MAX_REPLY_LENGTH = 2000
MAX_REASON_LENGTH = 500

_HTML_TAG_RE = re.compile(r"<[^>]*>")
_SCRIPT_EVENT_RE = re.compile(r"(?i)(javascript:|on\w+\s*=|<\s*script|<\s*/\s*script)")


class CourseReviewError(Exception):
    """Base error for course review operations."""


class CourseReviewBadRequestError(CourseReviewError):
    """Validation / XSS / bounds error (HTTP 400)."""


class CourseReviewForbiddenError(CourseReviewError):
    """Permission / eligibility / IDOR error (HTTP 403)."""


class CourseReviewNotFoundError(CourseReviewError):
    """Resource not found (HTTP 404)."""


class CourseReviewConflictError(CourseReviewError):
    """State conflict (e.g. moderated HIDDEN review, duplicate race) (HTTP 409)."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def sanitize_review_text(raw: str | None, *, max_length: int, field_label: str) -> str | None:
    if raw is None:
        return None
    text_val = raw.strip()
    if not text_val:
        return None
    if _SCRIPT_EVENT_RE.search(text_val) or _HTML_TAG_RE.search(text_val):
        raise CourseReviewBadRequestError(
            f"{field_label} không được chứa thẻ HTML, mã script hoặc nội dung không an toàn."
        )
    if len(text_val) > max_length:
        raise CourseReviewBadRequestError(
            f"{field_label} không được vượt quá {max_length} ký tự (hiện tại: {len(text_val)})."
        )
    # Remove null bytes / non-printable control chars (preserve newline/tab)
    cleaned = "".join(ch for ch in text_val if ch in ("\n", "\t") or ord(ch) >= 32)
    return html.unescape(cleaned).strip() or None


def _safe_display_name(user: NguoiDung | None) -> str:
    if user is None:
        return "Học viên EduSuggest-UTE"
    name = (user.hoTen or "").strip()
    return name if name else "Học viên EduSuggest-UTE"


def _is_lesson_completed(lesson: BaiHoc, history: LichSuHocTap | None) -> bool:
    if history is None:
        return False
    # Authoritative completion flag from M1/M2:
    # For M2 quiz-required lessons, video reaching 100% does NOT set daHoanThanh=True
    # until the learner passes the required quiz!
    if bool(getattr(lesson, "yeuCauKiemTra", False)):
        return bool(history.daHoanThanh)
    if bool(history.daHoanThanh):
        return True
    # Preserve valid legacy completion history for non-quiz lessons
    td = str(history.tienDo or "").strip().upper()
    return td in {"COMPLETED", "100", "100.0", "100.00"}


def _compute_learner_progress(
    db: Session, *, user_id: int, course_id: int
) -> tuple[int, int, float]:
    lessons = list(
        db.scalars(select(BaiHoc).where(BaiHoc.maKhoaHoc == course_id)).all()
    )
    total_lessons = len(lessons)
    if total_lessons == 0:
        return 0, 0, 0.0

    histories = list(
        db.scalars(
            select(LichSuHocTap).where(
                LichSuHocTap.maNguoiDung == user_id,
                LichSuHocTap.maKhoaHoc == course_id,
            )
        ).all()
    )
    hist_by_lesson = {int(h.maBaiHoc): h for h in histories if h.maBaiHoc is not None}

    completed = sum(
        1 for lsn in lessons if _is_lesson_completed(lsn, hist_by_lesson.get(int(lsn.maBaiHoc)))
    )
    pct = round((completed / total_lessons) * 100.0, 1)
    return total_lessons, completed, pct


def _serialize_review(
    review: DanhGiaKhoaHoc,
    *,
    include_moderation: bool = False,
    include_course_title: bool = False,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "maDanhGia": int(review.maDanhGia),
        "maKhoaHoc": int(review.maKhoaHoc),
        "tenHienThiHocVien": _safe_display_name(review.nguoiDung),
        "soSao": int(review.soSao),
        "noiDung": review.noiDung,
        "trangThai": review.trangThai,
        "phanHoiNhaPhatTrien": review.phanHoiNhaPhatTrien,
        "ngayPhanHoi": review.ngayPhanHoi,
        "ngayTao": review.ngayTao,
        "ngayCapNhat": review.ngayCapNhat,
    }
    if include_course_title and review.khoaHoc is not None:
        data["tieuDeKhoaHoc"] = review.khoaHoc.tieuDe
        data["anhBiaKhoaHoc"] = review.khoaHoc.hinhAnh
    if include_moderation:
        data["maNguoiDung"] = int(review.maNguoiDung)
        data["lyDoAn"] = review.lyDoAn
        data["maNguoiXuLy"] = review.maNguoiXuLy
        data["tenNguoiXuLy"] = review.nguoiXuLy.hoTen if review.nguoiXuLy else None
        data["ngayXuLy"] = review.ngayXuLy
        data["maNguoiPhanHoi"] = review.maNguoiPhanHoi
    return data


# ---------------------------------------------------------------------------
# 1. Batch & Single Public Rating Aggregation (ZERO N+1!)
# ---------------------------------------------------------------------------
def get_course_rating_summaries_batch(
    db: Session, course_ids: list[int]
) -> dict[int, dict[str, Any]]:
    """Single GROUP BY query returning {course_id: {avg, count}} for VISIBLE reviews only."""
    unique_ids = sorted({int(cid) for cid in course_ids if cid is not None})
    if not unique_ids:
        return {}

    rows = db.execute(
        select(
            DanhGiaKhoaHoc.maKhoaHoc,
            func.count(DanhGiaKhoaHoc.maDanhGia),
            func.avg(DanhGiaKhoaHoc.soSao),
        )
        .where(
            DanhGiaKhoaHoc.maKhoaHoc.in_(unique_ids),
            DanhGiaKhoaHoc.trangThai == "VISIBLE",
        )
        .group_by(DanhGiaKhoaHoc.maKhoaHoc)
    ).all()

    result: dict[int, dict[str, Any]] = {}
    for cid, cnt, avg_val in rows:
        c_int = int(cnt or 0)
        result[int(cid)] = {
            "soLuotDanhGia": c_int,
            "diemDanhGiaTrungBinh": round(float(avg_val), 1) if c_int > 0 and avg_val is not None else None,
        }
    return result


def get_public_course_reviews(
    db: Session,
    course_id: int,
    *,
    star: int | None = None,
    page: int = 1,
    page_size: int = 10,
) -> dict[str, Any]:
    course = db.get(KhoaHoc, course_id)
    if course is None:
        raise CourseReviewNotFoundError("Không tìm thấy khóa học.")

    safe_page = max(1, int(page))
    safe_size = min(50, max(1, int(page_size)))
    if star is not None and (star < 1 or star > 5):
        raise CourseReviewBadRequestError("Bộ lọc số sao phải từ 1 đến 5.")

    # Distribution & overall stats across ALL VISIBLE reviews for this course
    dist_rows = db.execute(
        select(DanhGiaKhoaHoc.soSao, func.count(DanhGiaKhoaHoc.maDanhGia))
        .where(
            DanhGiaKhoaHoc.maKhoaHoc == course_id,
            DanhGiaKhoaHoc.trangThai == "VISIBLE",
        )
        .group_by(DanhGiaKhoaHoc.soSao)
    ).all()
    distribution = {str(s): 0 for s in range(1, 6)}
    total_visible = 0
    star_sum = 0
    for s_val, cnt in dist_rows:
        c_int = int(cnt or 0)
        distribution[str(int(s_val))] = c_int
        total_visible += c_int
        star_sum += int(s_val) * c_int

    avg_rating = round(star_sum / total_visible, 1) if total_visible > 0 else None

    # Filtered paginated list
    filters = [
        DanhGiaKhoaHoc.maKhoaHoc == course_id,
        DanhGiaKhoaHoc.trangThai == "VISIBLE",
    ]
    if star is not None:
        filters.append(DanhGiaKhoaHoc.soSao == star)

    filtered_total = int(
        db.scalar(select(func.count(DanhGiaKhoaHoc.maDanhGia)).where(*filters)) or 0
    )
    items = list(
        db.scalars(
            select(DanhGiaKhoaHoc)
            .options(joinedload(DanhGiaKhoaHoc.nguoiDung))
            .where(*filters)
            .order_by(DanhGiaKhoaHoc.ngayTao.desc(), DanhGiaKhoaHoc.maDanhGia.desc())
            .offset((safe_page - 1) * safe_size)
            .limit(safe_size)
        )
        .unique()
        .all()
    )

    return {
        "maKhoaHoc": int(course_id),
        "diemDanhGiaTrungBinh": avg_rating,
        "soLuotDanhGia": total_visible,
        "phanBoSao": distribution,
        "boLocSao": star,
        "total": filtered_total,
        "page": safe_page,
        "pageSize": safe_size,
        "items": [_serialize_review(r) for r in items],
    }


# ---------------------------------------------------------------------------
# 2. Learner Eligibility, Upsert, Edit & Remove
# ---------------------------------------------------------------------------
def get_learner_review_eligibility(
    db: Session, user: NguoiDung, course_id: int
) -> dict[str, Any]:
    course = db.get(KhoaHoc, course_id)
    if course is None:
        raise CourseReviewNotFoundError("Không tìm thấy khóa học.")

    enrollment = db.scalars(
        select(DangKyKhoaHoc).where(
            DangKyKhoaHoc.maNguoiDung == user.maNguoiDung,
            DangKyKhoaHoc.maKhoaHoc == course_id,
        )
    ).first()

    existing = db.scalars(
        select(DanhGiaKhoaHoc)
        .options(joinedload(DanhGiaKhoaHoc.nguoiDung))
        .where(
            DanhGiaKhoaHoc.maNguoiDung == user.maNguoiDung,
            DanhGiaKhoaHoc.maKhoaHoc == course_id,
        )
    ).first()

    total_lessons, completed_lessons, progress_pct = _compute_learner_progress(
        db, user_id=int(user.maNguoiDung), course_id=course_id
    )

    is_enrolled = enrollment is not None
    enrollment_status = enrollment.trangThaiQuyenHoc if enrollment is not None else None
    is_active = enrollment_status == "ACTIVE"
    meets_progress = total_lessons > 0 and progress_pct >= MIN_COMPLETION_PERCENT
    is_admin_hidden = existing is not None and existing.trangThai == "HIDDEN"

    can_create = False
    can_edit = False
    can_remove = bool(existing is not None and existing.trangThai == "VISIBLE")
    reason: str | None = None

    if is_admin_hidden:
        reason = "Đánh giá của bạn đã bị Quản trị viên ẩn do vi phạm quy định nội dung nên không thể chỉnh sửa."
    elif not is_enrolled:
        reason = "Bạn cần đăng ký và học ít nhất 30% số bài học hợp lệ của khóa học để gửi đánh giá."
    elif not is_active:
        reason = "Quyền học của bạn cho khóa học này hiện không còn hiệu lực nên không thể tạo mới hoặc chỉnh sửa đánh giá."
    elif total_lessons == 0:
        reason = "Khóa học chưa có bài học hợp lệ để xác minh tiến độ đánh giá."
    elif not meets_progress:
        reason = (
            f"Bạn đã hoàn thành {completed_lessons}/{total_lessons} bài học ({progress_pct}%). "
            f"Cần đạt tối thiểu {int(MIN_COMPLETION_PERCENT)}% số bài học hợp lệ (bao gồm vượt qua bài kiểm tra bắt buộc nếu có) để đánh giá."
        )
    else:
        if existing is None or existing.trangThai == "REMOVED":
            can_create = True
        elif existing.trangThai == "VISIBLE":
            can_edit = True

    return {
        "maKhoaHoc": int(course_id),
        "duDieuKien": can_create or can_edit,
        "coTheTaoMoi": can_create,
        "coTheChinhSua": can_edit,
        "coTheGo": can_remove,
        "trangThaiQuyenHoc": enrollment_status,
        "tongSoBaiHoc": total_lessons,
        "soBaiHocHoanThanh": completed_lessons,
        "phanTramHoanThanh": progress_pct,
        "nguongToiThieu": int(MIN_COMPLETION_PERCENT),
        "lyDoChuaDuDieuKien": reason,
        "danhGiaCuaToi": _serialize_review(existing) if existing is not None else None,
    }


def upsert_learner_course_review(
    db: Session,
    user: NguoiDung,
    course_id: int,
    *,
    so_sao: int,
    noi_dung: str | None = None,
) -> dict[str, Any]:
    if not isinstance(so_sao, int) or so_sao < 1 or so_sao > 5:
        raise CourseReviewBadRequestError("Số sao đánh giá phải là số nguyên từ 1 đến 5.")

    clean_comment = sanitize_review_text(
        noi_dung, max_length=MAX_COMMENT_LENGTH, field_label="Nội dung nhận xét"
    )

    course = db.get(KhoaHoc, course_id)
    if course is None:
        raise CourseReviewNotFoundError("Không tìm thấy khóa học.")

    enrollment = db.scalars(
        select(DangKyKhoaHoc)
        .where(
            DangKyKhoaHoc.maNguoiDung == user.maNguoiDung,
            DangKyKhoaHoc.maKhoaHoc == course_id,
        )
        .with_for_update()
    ).first()
    if enrollment is None:
        raise CourseReviewForbiddenError(
            "Bạn chưa đăng ký khóa học này nên không thể gửi đánh giá."
        )
    if enrollment.trangThaiQuyenHoc != "ACTIVE":
        raise CourseReviewForbiddenError(
            "Quyền học của bạn đã bị thu hồi hoặc không còn hiệu lực; không thể tạo mới hoặc chỉnh sửa đánh giá."
        )

    total_lessons, completed_lessons, progress_pct = _compute_learner_progress(
        db, user_id=int(user.maNguoiDung), course_id=course_id
    )
    if total_lessons == 0 or progress_pct < MIN_COMPLETION_PERCENT:
        raise CourseReviewForbiddenError(
            f"Bạn mới hoàn thành {completed_lessons}/{total_lessons} bài học ({progress_pct}%). "
            f"Cần hoàn thành tối thiểu {int(MIN_COMPLETION_PERCENT)}% số bài học hợp lệ (bao gồm bài kiểm tra bắt buộc nếu có) để đánh giá."
        )

    now = _utc_now()
    existing = db.scalars(
        select(DanhGiaKhoaHoc)
        .options(joinedload(DanhGiaKhoaHoc.nguoiDung))
        .where(
            DanhGiaKhoaHoc.maNguoiDung == user.maNguoiDung,
            DanhGiaKhoaHoc.maKhoaHoc == course_id,
        )
        .with_for_update(of=DanhGiaKhoaHoc)
    ).first()

    if existing is not None:
        if existing.trangThai == "HIDDEN":
            raise CourseReviewConflictError(
                "Đánh giá của bạn đang bị Quản trị viên ẩn kiểm duyệt; không thể chỉnh sửa để khôi phục hiển thị."
            )
        existing.soSao = so_sao
        existing.noiDung = clean_comment
        existing.trangThai = "VISIBLE"
        existing.ngayCapNhat = now
        db.commit()
        db.refresh(existing)
        return _serialize_review(existing)

    review = DanhGiaKhoaHoc(
        maNguoiDung=int(user.maNguoiDung),
        maKhoaHoc=int(course_id),
        soSao=so_sao,
        noiDung=clean_comment,
        trangThai="VISIBLE",
        ngayTao=now,
        ngayCapNhat=now,
    )
    try:
        db.add(review)
        db.commit()
        db.refresh(review)
        review.nguoiDung = user
        return _serialize_review(review)
    except IntegrityError:
        # Handle concurrent first-time insert race cleanly via UNIQUE(maNguoiDung, maKhoaHoc)
        db.rollback()
        existing_race = db.scalars(
            select(DanhGiaKhoaHoc)
            .options(joinedload(DanhGiaKhoaHoc.nguoiDung))
            .where(
                DanhGiaKhoaHoc.maNguoiDung == user.maNguoiDung,
                DanhGiaKhoaHoc.maKhoaHoc == course_id,
            )
            .with_for_update(of=DanhGiaKhoaHoc)
        ).first()
        if existing_race is None:
            raise CourseReviewConflictError("Xung đột khi lưu đánh giá, vui lòng thử lại.")
        if existing_race.trangThai == "HIDDEN":
            raise CourseReviewConflictError(
                "Đánh giá của bạn đang bị Quản trị viên ẩn kiểm duyệt; không thể chỉnh sửa."
            )
        existing_race.soSao = so_sao
        existing_race.noiDung = clean_comment
        existing_race.trangThai = "VISIBLE"
        existing_race.ngayCapNhat = now
        db.commit()
        db.refresh(existing_race)
        return _serialize_review(existing_race)


def remove_learner_course_review(
    db: Session, user: NguoiDung, course_id: int
) -> dict[str, Any]:
    """Allow learner to remove own review (even if enrollment was later revoked!)."""
    existing = db.scalars(
        select(DanhGiaKhoaHoc)
        .options(joinedload(DanhGiaKhoaHoc.nguoiDung))
        .where(
            DanhGiaKhoaHoc.maNguoiDung == user.maNguoiDung,
            DanhGiaKhoaHoc.maKhoaHoc == course_id,
        )
        .with_for_update(of=DanhGiaKhoaHoc)
    ).first()
    if existing is None:
        raise CourseReviewNotFoundError("Bạn chưa có đánh giá nào cho khóa học này.")
    if existing.trangThai == "HIDDEN":
        raise CourseReviewConflictError(
            "Đánh giá này đang được Quản trị viên giữ ở trạng thái ẩn kiểm duyệt."
        )
    if existing.trangThai == "REMOVED":
        return _serialize_review(existing)

    existing.trangThai = "REMOVED"
    existing.ngayCapNhat = _utc_now()
    db.commit()
    db.refresh(existing)
    return _serialize_review(existing)


# ---------------------------------------------------------------------------
# 3. Provider Review Management (Owner-Scoped Only; Reply/Edit/Remove Reply)
# ---------------------------------------------------------------------------
def _require_provider_profile(db: Session, user: NguoiDung) -> NhaCungCapKhoaHoc:
    prov = db.scalars(
        select(NhaCungCapKhoaHoc).where(NhaCungCapKhoaHoc.maNguoiDung == user.maNguoiDung)
    ).first()
    if prov is None:
        raise CourseReviewForbiddenError("Tài khoản chưa có hồ sơ Nhà phát triển khóa học.")
    return prov


def list_provider_course_reviews(
    db: Session,
    provider_user: NguoiDung,
    *,
    course_id: int | None = None,
    star: int | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    prov = _require_provider_profile(db, provider_user)
    safe_page = max(1, int(page))
    safe_size = min(100, max(1, int(page_size)))

    owned_courses = list(
        db.scalars(
            select(KhoaHoc)
            .where(KhoaHoc.maNhaCungCap == prov.maNhaCungCap)
            .order_by(KhoaHoc.maKhoaHoc.desc())
        ).all()
    )
    owned_ids = [int(c.maKhoaHoc) for c in owned_courses]
    if not owned_ids:
        return {
            "diemDanhGiaTrungBinh": None,
            "tongSoDanhGia": 0,
            "danhSachKhoaHoc": [],
            "total": 0,
            "page": safe_page,
            "pageSize": safe_size,
            "items": [],
        }

    if course_id is not None and int(course_id) not in owned_ids:
        raise CourseReviewForbiddenError(
            "Bạn không có quyền xem đánh giá của khóa học thuộc đơn vị khác."
        )

    # Summary across provider's VISIBLE reviews
    sum_row = db.execute(
        select(func.count(DanhGiaKhoaHoc.maDanhGia), func.avg(DanhGiaKhoaHoc.soSao)).where(
            DanhGiaKhoaHoc.maKhoaHoc.in_(owned_ids),
            DanhGiaKhoaHoc.trangThai == "VISIBLE",
        )
    ).first()
    total_visible = int(sum_row[0] or 0) if sum_row else 0
    avg_rating = round(float(sum_row[1]), 1) if total_visible > 0 and sum_row[1] is not None else None

    filters = [
        DanhGiaKhoaHoc.maKhoaHoc.in_(owned_ids),
        DanhGiaKhoaHoc.trangThai == "VISIBLE",
    ]
    if course_id is not None:
        filters.append(DanhGiaKhoaHoc.maKhoaHoc == course_id)
    if star is not None:
        filters.append(DanhGiaKhoaHoc.soSao == star)

    total_filtered = int(
        db.scalar(select(func.count(DanhGiaKhoaHoc.maDanhGia)).where(*filters)) or 0
    )
    rows = list(
        db.scalars(
            select(DanhGiaKhoaHoc)
            .options(joinedload(DanhGiaKhoaHoc.nguoiDung), joinedload(DanhGiaKhoaHoc.khoaHoc))
            .where(*filters)
            .order_by(DanhGiaKhoaHoc.ngayTao.desc(), DanhGiaKhoaHoc.maDanhGia.desc())
            .offset((safe_page - 1) * safe_size)
            .limit(safe_size)
        )
        .unique()
        .all()
    )

    return {
        "diemDanhGiaTrungBinh": avg_rating,
        "tongSoDanhGia": total_visible,
        "danhSachKhoaHoc": [
            {"maKhoaHoc": int(c.maKhoaHoc), "tieuDe": c.tieuDe, "anhBia": c.hinhAnh}
            for c in owned_courses
        ],
        "total": total_filtered,
        "page": safe_page,
        "pageSize": safe_size,
        "items": [_serialize_review(r, include_course_title=True) for r in rows],
    }


def reply_to_course_review(
    db: Session,
    provider_user: NguoiDung,
    review_id: int,
    *,
    phan_hoi: str,
) -> dict[str, Any]:
    prov = _require_provider_profile(db, provider_user)
    clean_reply = sanitize_review_text(
        phan_hoi, max_length=MAX_REPLY_LENGTH, field_label="Nội dung phản hồi"
    )
    if not clean_reply:
        raise CourseReviewBadRequestError("Vui lòng nhập nội dung phản hồi.")

    review = db.scalars(
        select(DanhGiaKhoaHoc)
        .options(joinedload(DanhGiaKhoaHoc.khoaHoc), joinedload(DanhGiaKhoaHoc.nguoiDung))
        .where(DanhGiaKhoaHoc.maDanhGia == review_id)
        .with_for_update(of=DanhGiaKhoaHoc)
    ).first()
    if review is None:
        raise CourseReviewNotFoundError("Không tìm thấy đánh giá khóa học.")
    if review.khoaHoc is None or int(review.khoaHoc.maNhaCungCap or 0) != int(prov.maNhaCungCap):
        raise CourseReviewForbiddenError(
            "Bạn chỉ được phản hồi đánh giá thuộc khóa học do mình sở hữu."
        )
    if review.trangThai != "VISIBLE":
        raise CourseReviewConflictError("Chỉ có thể phản hồi đánh giá đang hiển thị công khai.")

    now = _utc_now()
    review.phanHoiNhaPhatTrien = clean_reply
    review.maNguoiPhanHoi = int(provider_user.maNguoiDung)
    review.ngayPhanHoi = now
    review.ngayCapNhat = now
    db.commit()
    db.refresh(review)
    return _serialize_review(review, include_course_title=True)


def remove_provider_reply(
    db: Session,
    provider_user: NguoiDung,
    review_id: int,
) -> dict[str, Any]:
    prov = _require_provider_profile(db, provider_user)
    review = db.scalars(
        select(DanhGiaKhoaHoc)
        .options(joinedload(DanhGiaKhoaHoc.khoaHoc), joinedload(DanhGiaKhoaHoc.nguoiDung))
        .where(DanhGiaKhoaHoc.maDanhGia == review_id)
        .with_for_update(of=DanhGiaKhoaHoc)
    ).first()
    if review is None:
        raise CourseReviewNotFoundError("Không tìm thấy đánh giá khóa học.")
    if review.khoaHoc is None or int(review.khoaHoc.maNhaCungCap or 0) != int(prov.maNhaCungCap):
        raise CourseReviewForbiddenError(
            "Bạn chỉ được gỡ phản hồi trên đánh giá thuộc khóa học do mình sở hữu."
        )

    review.phanHoiNhaPhatTrien = None
    review.maNguoiPhanHoi = None
    review.ngayPhanHoi = None
    review.ngayCapNhat = _utc_now()
    db.commit()
    db.refresh(review)
    return _serialize_review(review, include_course_title=True)


# ---------------------------------------------------------------------------
# 4. Admin Review Moderation (Search, Filter, Hide with Reason, Restore)
# ---------------------------------------------------------------------------
def list_admin_course_reviews(
    db: Session,
    *,
    status_filter: str | None = None,
    star: int | None = None,
    course_id: int | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    safe_page = max(1, int(page))
    safe_size = min(100, max(1, int(page_size)))

    stmt = (
        select(DanhGiaKhoaHoc)
        .join(KhoaHoc, DanhGiaKhoaHoc.maKhoaHoc == KhoaHoc.maKhoaHoc)
        .join(NguoiDung, DanhGiaKhoaHoc.maNguoiDung == NguoiDung.maNguoiDung)
        .options(
            joinedload(DanhGiaKhoaHoc.nguoiDung),
            joinedload(DanhGiaKhoaHoc.khoaHoc),
            joinedload(DanhGiaKhoaHoc.nguoiXuLy),
        )
    )
    count_stmt = (
        select(func.count(DanhGiaKhoaHoc.maDanhGia))
        .join(KhoaHoc, DanhGiaKhoaHoc.maKhoaHoc == KhoaHoc.maKhoaHoc)
        .join(NguoiDung, DanhGiaKhoaHoc.maNguoiDung == NguoiDung.maNguoiDung)
    )

    conditions = []
    if status_filter and status_filter.upper() in {"VISIBLE", "REMOVED", "HIDDEN"}:
        conditions.append(DanhGiaKhoaHoc.trangThai == status_filter.upper())
    if star is not None:
        conditions.append(DanhGiaKhoaHoc.soSao == star)
    if course_id is not None:
        conditions.append(DanhGiaKhoaHoc.maKhoaHoc == course_id)
    if q and q.strip():
        like = f"%{q.strip()}%"
        conditions.append(
            or_(
                KhoaHoc.tieuDe.ilike(like),
                NguoiDung.hoTen.ilike(like),
                DanhGiaKhoaHoc.noiDung.ilike(like),
                DanhGiaKhoaHoc.phanHoiNhaPhatTrien.ilike(like),
            )
        )

    if conditions:
        stmt = stmt.where(*conditions)
        count_stmt = count_stmt.where(*conditions)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(DanhGiaKhoaHoc.ngayCapNhat.desc(), DanhGiaKhoaHoc.maDanhGia.desc())
            .offset((safe_page - 1) * safe_size)
            .limit(safe_size)
        )
        .unique()
        .all()
    )

    return {
        "total": total,
        "page": safe_page,
        "pageSize": safe_size,
        "items": [
            _serialize_review(r, include_moderation=True, include_course_title=True)
            for r in rows
        ],
    }


def admin_hide_course_review(
    db: Session, admin_user: NguoiDung, review_id: int, *, ly_do: str
) -> dict[str, Any]:
    clean_reason = sanitize_review_text(
        ly_do, max_length=MAX_REASON_LENGTH, field_label="Lý do ẩn đánh giá"
    )
    if not clean_reason:
        raise CourseReviewBadRequestError("Bắt buộc nhập lý do khi ẩn đánh giá vi phạm.")

    review = db.scalars(
        select(DanhGiaKhoaHoc)
        .options(
            joinedload(DanhGiaKhoaHoc.nguoiDung),
            joinedload(DanhGiaKhoaHoc.khoaHoc),
            joinedload(DanhGiaKhoaHoc.nguoiXuLy),
        )
        .where(DanhGiaKhoaHoc.maDanhGia == review_id)
        .with_for_update(of=DanhGiaKhoaHoc)
    ).first()
    if review is None:
        raise CourseReviewNotFoundError("Không tìm thấy đánh giá khóa học.")

    now = _utc_now()
    review.trangThai = "HIDDEN"
    review.lyDoAn = clean_reason
    review.maNguoiXuLy = int(admin_user.maNguoiDung)
    review.ngayXuLy = now
    review.ngayCapNhat = now
    db.commit()
    db.refresh(review)
    return _serialize_review(review, include_moderation=True, include_course_title=True)


def admin_restore_course_review(
    db: Session, admin_user: NguoiDung, review_id: int
) -> dict[str, Any]:
    review = db.scalars(
        select(DanhGiaKhoaHoc)
        .options(
            joinedload(DanhGiaKhoaHoc.nguoiDung),
            joinedload(DanhGiaKhoaHoc.khoaHoc),
            joinedload(DanhGiaKhoaHoc.nguoiXuLy),
        )
        .where(DanhGiaKhoaHoc.maDanhGia == review_id)
        .with_for_update(of=DanhGiaKhoaHoc)
    ).first()
    if review is None:
        raise CourseReviewNotFoundError("Không tìm thấy đánh giá khóa học.")
    if review.trangThai != "HIDDEN":
        raise CourseReviewConflictError("Chỉ có thể khôi phục đánh giá đang ở trạng thái ẩn (HIDDEN).")

    now = _utc_now()
    review.trangThai = "VISIBLE"
    review.maNguoiXuLy = int(admin_user.maNguoiDung)
    review.ngayXuLy = now
    review.ngayCapNhat = now
    db.commit()
    db.refresh(review)
    return _serialize_review(review, include_moderation=True, include_course_title=True)
