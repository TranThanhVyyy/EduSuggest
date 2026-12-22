"""GĐ7.4 Course Content Similarity API endpoints (Provider & Expert)."""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from api.dependencies import require_roles
from config.database import get_db
from models import NguoiDung
from service import course_similarity_service, workflow_service
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
)

router = APIRouter(tags=["course-similarity"])


class LessonSimilarityInput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    tieuDe: str | None = Field(default=None, max_length=300)
    noiDung: str | None = Field(default=None, max_length=4000)


class ProviderSimilarityCheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    maKhoaHoc: int | None = None
    tieuDe: str | None = Field(default=None, max_length=300)
    moTa: str | None = Field(default=None, max_length=8000)
    mucTieu: str | None = Field(default=None, max_length=4000)
    kienThucTienQuyet: str | None = Field(default=None, max_length=4000)
    ketQuaDatDuoc: str | None = Field(default=None, max_length=4000)
    baiHocs: list[LessonSimilarityInput] = Field(default_factory=list, max_length=100)
    topK: int = Field(default=5, ge=1, le=5)


def _handle(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except WorkflowNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except WorkflowForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except WorkflowConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/provider/courses/check-similarity")
def check_provider_course_similarity(
    payload: ProviderSimilarityCheckRequest,
    user: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    owner_provider_id = course_similarity_service.resolve_provider_id_for_user(db, user.maNguoiDung)
    if owner_provider_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản chưa có hồ sơ Nhà phát triển khóa học hợp lệ.",
        )

    exclude_id: int | None = None
    lessons_payload = [l.model_dump() for l in payload.baiHocs]

    if payload.maKhoaHoc is not None:
        # Enforce ownership (anti-IDOR) and pull saved lessons if client didn't send them
        course = _handle(workflow_service.get_provider_course, db, user.maNguoiDung, payload.maKhoaHoc)
        exclude_id = int(course.maKhoaHoc)
        if not lessons_payload and course.baiHocs:
            lessons_payload = [
                {"tieuDe": l.tieuDe, "noiDung": l.noiDung}
                for l in course.baiHocs
            ]

    return course_similarity_service.evaluate_course_similarity(
        db,
        viewer_role="PROVIDER",
        viewer_user_id=user.maNguoiDung,
        owner_provider_id=owner_provider_id,
        exclude_course_id=exclude_id,
        title=payload.tieuDe,
        description=payload.moTa,
        objectives=payload.mucTieu,
        prerequisites=payload.kienThucTienQuyet,
        outcomes=payload.ketQuaDatDuoc,
        lessons=lessons_payload,
        top_k=payload.topK,
    )


@router.get("/expert/courses/{course_id}/similarity")
def get_expert_course_similarity(
    course_id: int,
    user: Annotated[NguoiDung, Depends(require_roles("EXPERT", "ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    topK: int = Query(default=5, ge=1, le=5),
) -> dict[str, Any]:
    from sqlalchemy import text

    role = (user.vaiTro.tenVaiTro if getattr(user, "vaiTro", None) else "EXPERT").upper()
    if role == "EXPERT":
        # GĐ7.5A security hardening: Expert may only inspect similarity for courses assigned to or reviewed by them
        authorized = db.execute(
            text("""
                SELECT 1
                FROM "ChuyenGia" cg
                WHERE cg."maNguoiDung" = :uid
                  AND (
                    EXISTS (
                        SELECT 1 FROM "PhanCongKiemDuyet" pc
                        WHERE pc."maChuyenGia" = cg."maChuyenGia"
                          AND pc."maKhoaHoc" = :cid
                          AND pc."trangThai" IN ('ASSIGNED', 'ACCEPTED', 'IN_PROGRESS', 'COMPLETED')
                    )
                    OR EXISTS (
                        SELECT 1 FROM "DanhGiaChuyenGia" dg
                        WHERE dg."maChuyenGia" = cg."maChuyenGia"
                          AND dg."maKhoaHoc" = :cid
                    )
                  )
            """),
            {"uid": user.maNguoiDung, "cid": course_id},
        ).scalar()
        if not authorized:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn chỉ được xem phân tích nội dung tương tự cho khóa học thuộc nhiệm vụ kiểm duyệt của mình.",
            )

    return _handle(
        course_similarity_service.evaluate_existing_course_similarity,
        db,
        course_id,
        viewer_role=role,
        viewer_user_id=user.maNguoiDung,
        top_k=topK,
    )
