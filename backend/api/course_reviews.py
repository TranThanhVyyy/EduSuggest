"""GĐ7.6 Learner Course Reviews & Ratings API Endpoints."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from api.dependencies import require_roles
from config.database import get_db
from models.entities import NguoiDung
from service import course_review_service

router = APIRouter(tags=["Course Reviews"])


class LearnerReviewUpsertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    soSao: int = Field(..., ge=1, le=5)
    noiDung: str | None = Field(default=None, max_length=2000)


class ProviderReplyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phanHoiNhaPhatTrien: str = Field(..., min_length=1, max_length=2000)


class AdminHideReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lyDoAn: str = Field(..., min_length=1, max_length=500)


def _run(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except course_review_service.CourseReviewBadRequestError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except course_review_service.CourseReviewForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except course_review_service.CourseReviewNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except course_review_service.CourseReviewConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# PUBLIC: Course Reviews & Star Distribution (also readable by Expert as reference)
# ---------------------------------------------------------------------------
@router.get("/courses/{course_id}/reviews")
def get_public_course_reviews(
    course_id: int,
    db: Annotated[Session, Depends(get_db)],
    star: int | None = Query(default=None, ge=1, le=5),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50, alias="pageSize"),
):
    return _run(
        course_review_service.get_public_course_reviews,
        db,
        course_id,
        star=star,
        page=page,
        page_size=page_size,
    )


# ---------------------------------------------------------------------------
# USER (Learner): Eligibility, Create/Edit & Remove Own Review
# ---------------------------------------------------------------------------
@router.get("/courses/{course_id}/reviews/me")
def get_my_course_review_eligibility(
    course_id: int,
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(course_review_service.get_learner_review_eligibility, db, user, course_id)


@router.put("/courses/{course_id}/reviews/me")
def upsert_my_course_review(
    course_id: int,
    payload: LearnerReviewUpsertRequest,
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(
        course_review_service.upsert_learner_course_review,
        db,
        user,
        course_id,
        so_sao=payload.soSao,
        noi_dung=payload.noiDung,
    )


@router.delete("/courses/{course_id}/reviews/me")
def remove_my_course_review(
    course_id: int,
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(course_review_service.remove_learner_course_review, db, user, course_id)


# ---------------------------------------------------------------------------
# PROVIDER: Owner-Scoped Course Reviews & Reply Management
# ---------------------------------------------------------------------------
@router.get("/provider/course-reviews")
def list_provider_course_reviews(
    provider: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
    course_id: int | None = Query(default=None, gt=0, alias="courseId"),
    star: int | None = Query(default=None, ge=1, le=5),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
):
    return _run(
        course_review_service.list_provider_course_reviews,
        db,
        provider,
        course_id=course_id,
        star=star,
        page=page,
        page_size=page_size,
    )


@router.put("/provider/course-reviews/{review_id}/reply")
def reply_provider_course_review(
    review_id: int,
    payload: ProviderReplyRequest,
    provider: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(
        course_review_service.reply_to_course_review,
        db,
        provider,
        review_id,
        phan_hoi=payload.phanHoiNhaPhatTrien,
    )


@router.delete("/provider/course-reviews/{review_id}/reply")
def delete_provider_course_review_reply(
    review_id: int,
    provider: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(course_review_service.remove_provider_reply, db, provider, review_id)


# ---------------------------------------------------------------------------
# ADMIN: Course Reviews Moderation (Hide with Reason / Restore)
# ---------------------------------------------------------------------------
@router.get("/admin/course-reviews")
def list_admin_course_reviews(
    _admin: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    status_filter: str | None = Query(default=None, alias="status"),
    star: int | None = Query(default=None, ge=1, le=5),
    course_id: int | None = Query(default=None, gt=0, alias="courseId"),
    q: str | None = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
):
    return _run(
        course_review_service.list_admin_course_reviews,
        db,
        status_filter=status_filter,
        star=star,
        course_id=course_id,
        q=q,
        page=page,
        page_size=page_size,
    )


@router.patch("/admin/course-reviews/{review_id}/hide")
def hide_admin_course_review(
    review_id: int,
    payload: AdminHideReviewRequest,
    admin: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(
        course_review_service.admin_hide_course_review,
        db,
        admin,
        review_id,
        ly_do=payload.lyDoAn,
    )


@router.patch("/admin/course-reviews/{review_id}/restore")
def restore_admin_course_review(
    review_id: int,
    admin: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(course_review_service.admin_restore_course_review, db, admin, review_id)
