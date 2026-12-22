"""GĐ7.3 Excel (.xlsx) Course Import & Public Catalog Summary API endpoints."""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.dependencies import require_roles
from config.database import get_db
from models import NguoiDung
from service import course_excel_import_service
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
)

router = APIRouter(tags=["course-import"])


def _handle(fn, *args, **kwargs):
    from fastapi.responses import JSONResponse
    from service.provider_specialization_service import ProviderCategoryUnauthorizedError

    try:
        return fn(*args, **kwargs)
    except ProviderCategoryUnauthorizedError as exc:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": str(exc), "code": exc.code},
        )
    except WorkflowNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except WorkflowForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except WorkflowConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/catalog/summary")
def get_public_catalog_summary(db: Annotated[Session, Depends(get_db)]) -> dict[str, int]:
    """Exact live counts of public categories, APPROVED/VISIBLE courses & materials (never capped by limit=100)."""
    row = db.execute(text("""
        SELECT
            (SELECT COUNT(*) FROM "DanhMuc") AS "totalCategories",
            (SELECT COUNT(*) FROM "KhoaHoc" WHERE "trangThaiDuyet" = 'APPROVED' AND "trangThaiHienThi" = 'VISIBLE') AS "visibleCourses",
            (SELECT COUNT(*) FROM "TaiLieu" WHERE "trangThaiDuyet" = 'APPROVED' AND "trangThaiHienThi" = 'VISIBLE' AND "maKhoaHoc" IS NULL AND "maBaiHoc" IS NULL) AS "visibleMaterials"
    """)).mappings().first()
    return {
        "totalCategories": int(row["totalCategories"] or 0),
        "visibleCourses": int(row["visibleCourses"] or 0),
        "visibleMaterials": int(row["visibleMaterials"] or 0),
    }


@router.get("/provider/courses/import/template")
def download_excel_import_template(
    _user: Annotated[NguoiDung, Depends(require_roles("PROVIDER", "ADMIN"))],
) -> Response:
    content = course_excel_import_service.generate_excel_template_bytes()
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="EduSuggest-UTE-Course-Import-Template.xlsx"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/provider/courses/import/validate")
async def validate_excel_course_import(
    user: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
) -> dict[str, Any]:
    raw = await file.read()
    return _handle(
        course_excel_import_service.validate_excel_course_workbook,
        db,
        user.maNguoiDung,
        raw,
        file.filename or "",
    )


@router.post("/provider/courses/import/commit", status_code=status.HTTP_201_CREATED)
async def commit_excel_course_import(
    user: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
    idempotencyKey: str | None = Form(default=None),
) -> dict[str, Any]:
    raw = await file.read()
    return _handle(
        course_excel_import_service.commit_excel_course_import,
        db,
        user.maNguoiDung,
        raw,
        file.filename or "",
        idempotencyKey,
    )
