"""M2 Quiz Assessment API endpoints (Learner GET anti-leak + POST Backend grading)."""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from api.dependencies import require_roles
from config.database import get_db
from models import NguoiDung
from service import quiz_service
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
    WorkflowPaymentRequiredError,
)

router = APIRouter(tags=["quizzes"])


class QuizAnswerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    maCauHoi: int
    danhSachMaLuaChon: list[int] = Field(default_factory=list)


class QuizSubmitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answers: list[QuizAnswerInput] = Field(default_factory=list)


def _handle(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except WorkflowNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except WorkflowPaymentRequiredError as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from exc
    except WorkflowForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except WorkflowConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/learning/courses/{course_id}/lessons/{lesson_id}/quiz")
def get_lesson_quiz(
    course_id: int,
    lesson_id: int,
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return _handle(quiz_service.get_active_lesson_quiz_for_learner, db, user.maNguoiDung, course_id, lesson_id)


@router.post("/learning/courses/{course_id}/lessons/{lesson_id}/quiz/submit")
def submit_lesson_quiz(
    course_id: int,
    lesson_id: int,
    payload: QuizSubmitRequest,
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return _handle(
        quiz_service.submit_lesson_quiz,
        db,
        user.maNguoiDung,
        course_id,
        lesson_id,
        [a.model_dump() for a in payload.answers],
    )


class QuizOptionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    noiDung: str = Field(..., min_length=1, max_length=1000)
    laDapAnDung: bool = False


class QuizQuestionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    noiDungCauHoi: str = Field(..., min_length=1, max_length=2000)
    loaiCauHoi: str = Field(default="SINGLE_CHOICE")
    giaiThich: str | None = Field(default=None, max_length=2000)
    luaChons: list[QuizOptionInput] = Field(..., min_length=2)


class ProviderQuizUpsertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tieuDe: str = Field(..., min_length=2, max_length=255)
    moTa: str | None = Field(default=None, max_length=2000)
    diemDatPhanTram: float = Field(default=80.0, gt=0, le=100)
    soLanLamToiDa: int | None = Field(default=None, gt=0)
    cauHois: list[QuizQuestionInput] = Field(..., min_length=1)


@router.get("/provider/courses/{course_id}/lessons/{lesson_id}/quiz")
def get_provider_lesson_quiz(
    course_id: int,
    lesson_id: int,
    user: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return _handle(quiz_service.get_provider_lesson_quiz, db, user.maNguoiDung, course_id, lesson_id)


@router.put("/provider/courses/{course_id}/lessons/{lesson_id}/quiz")
def upsert_provider_lesson_quiz(
    course_id: int,
    lesson_id: int,
    payload: ProviderQuizUpsertRequest,
    user: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return _handle(
        quiz_service.upsert_provider_lesson_quiz,
        db,
        user.maNguoiDung,
        course_id,
        lesson_id,
        tieu_de=payload.tieuDe,
        mo_ta=payload.moTa,
        diem_dat_phan_tram=payload.diemDatPhanTram,
        so_lan_lam_toi_da=payload.soLanLamToiDa,
        cau_hois=[q.model_dump() for q in payload.cauHois],
    )


@router.get("/expert/courses/{course_id}/lessons/{lesson_id}/quiz")
def get_expert_lesson_quiz(
    course_id: int,
    lesson_id: int,
    user: Annotated[NguoiDung, Depends(require_roles("EXPERT", "ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return _handle(quiz_service.get_expert_lesson_quiz, db, course_id, lesson_id)
