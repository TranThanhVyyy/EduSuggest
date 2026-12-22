"""GĐ7.7 Personal Learner Dashboard Router."""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.dependencies import require_roles
from config.database import get_db
from models.entities import NguoiDung
from service import user_dashboard_service

router = APIRouter(tags=["user-dashboard"])


@router.get("/user/dashboard")
def get_my_learner_dashboard(
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    """Return aggregated personal learning dashboard strictly for the authenticated USER."""
    return user_dashboard_service.get_learner_dashboard(db, user)
