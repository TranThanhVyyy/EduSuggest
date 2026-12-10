"""GĐ7.3 Learning Tools API endpoints for Admin, Provider, Expert and Learner."""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from api.dependencies import require_roles
from config.database import get_db
from models import NguoiDung
from service import learning_tool_service
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
)

router = APIRouter(tags=["learning-tools"])


class ToolPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tenCongCu: str = Field(..., min_length=2, max_length=160)
    moTa: str | None = Field(default=None, max_length=2000)
    trangChuChinhThuc: str | None = Field(default=None, max_length=500)
    duongDanTaiXuong: str | None = Field(default=None, max_length=500)
    huongDanCaiDatChung: str | None = Field(default=None, max_length=4000)


class ToolStatusPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    trangThai: str = Field(..., pattern="^(ACTIVE|INACTIVE)$")


class CourseToolAttachPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    maCongCu: int
    maBaiHoc: int | None = None
    phienBanYeuCau: str | None = Field(default=None, max_length=100)
    mucDichSuDung: str | None = Field(default=None, max_length=1000)
    mucDoYeuCau: str = Field(default="REQUIRED", pattern="^(REQUIRED|RECOMMENDED)$")
    huongDanRieng: str | None = Field(default=None, max_length=2000)
    lenhCaiDat: str | None = Field(default=None, max_length=1000)
    thuTu: int = Field(default=1, ge=1)


def _handle(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except WorkflowNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except WorkflowForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except WorkflowConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


# ---- Public / Learner ----
@router.get("/courses/{course_id}/tools")
def get_public_course_tools(
    course_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> list[dict[str, Any]]:
    return _handle(learning_tool_service.get_public_course_tools, db, course_id)


# ---- Provider ----
@router.get("/provider/learning-tools")
def list_provider_available_tools(
    _user: Annotated[NguoiDung, Depends(require_roles("PROVIDER", "ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    q: str | None = Query(default=None),
) -> list[dict[str, Any]]:
    return learning_tool_service.list_tools(db, active_only=True, q=q)


@router.get("/provider/courses/{course_id}/tools")
def list_provider_course_tools(
    course_id: int,
    user: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
) -> list[dict[str, Any]]:
    return _handle(learning_tool_service.get_provider_course_tools, db, user.maNguoiDung, course_id)


@router.post("/provider/courses/{course_id}/tools", status_code=status.HTTP_201_CREATED)
def attach_provider_course_tool(
    course_id: int,
    payload: CourseToolAttachPayload,
    user: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return _handle(
        learning_tool_service.attach_provider_course_tool,
        db,
        user.maNguoiDung,
        course_id,
        ma_cong_cu=payload.maCongCu,
        ma_bai_hoc=payload.maBaiHoc,
        phien_ban_yeu_cau=payload.phienBanYeuCau,
        muc_dich_su_dung=payload.mucDichSuDung,
        muc_do_yeu_cau=payload.mucDoYeuCau,
        huong_dan_rieng=payload.huongDanRieng,
        lenh_cai_dat=payload.lenhCaiDat,
        thu_tu=payload.thuTu,
    )


@router.delete("/provider/courses/{course_id}/tools/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_provider_course_tool(
    course_id: int,
    link_id: int,
    user: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    _handle(learning_tool_service.delete_provider_course_tool, db, user.maNguoiDung, course_id, link_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---- Expert ----
@router.get("/expert/courses/{course_id}/tools")
def list_expert_course_tools(
    course_id: int,
    _user: Annotated[NguoiDung, Depends(require_roles("EXPERT", "ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
) -> list[dict[str, Any]]:
    return learning_tool_service.list_course_tools(db, course_id, include_inactive=True)


# ---- Admin ----
@router.get("/admin/learning-tools")
def list_admin_tools(
    _user: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    q: str | None = Query(default=None),
) -> list[dict[str, Any]]:
    return learning_tool_service.list_tools(db, active_only=False, q=q)


@router.post("/admin/learning-tools", status_code=status.HTTP_201_CREATED)
def create_admin_tool(
    payload: ToolPayload,
    _user: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return _handle(
        learning_tool_service.create_tool,
        db,
        ten_cong_cu=payload.tenCongCu,
        mo_ta=payload.moTa,
        trang_chu=payload.trangChuChinhThuc,
        duong_dan_tai=payload.duongDanTaiXuong,
        huong_dan_chung=payload.huongDanCaiDatChung,
    )


@router.put("/admin/learning-tools/{tool_id}")
def update_admin_tool(
    tool_id: int,
    payload: ToolPayload,
    _user: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return _handle(
        learning_tool_service.update_tool,
        db,
        tool_id,
        ten_cong_cu=payload.tenCongCu,
        mo_ta=payload.moTa,
        trang_chu=payload.trangChuChinhThuc,
        duong_dan_tai=payload.duongDanTaiXuong,
        huong_dan_chung=payload.huongDanCaiDatChung,
    )


@router.patch("/admin/learning-tools/{tool_id}/status")
def update_admin_tool_status(
    tool_id: int,
    payload: ToolStatusPayload,
    _user: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return _handle(learning_tool_service.set_tool_status, db, tool_id, payload.trangThai)


@router.delete("/admin/learning-tools/{tool_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_tool(
    tool_id: int,
    _user: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    _handle(learning_tool_service.delete_tool, db, tool_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
