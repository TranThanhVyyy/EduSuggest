"""GĐ7.5B Revenue Sharing & Expert Commission API Endpoints.

Strict RBAC:
- EXPERT: strictly own earnings (/api/expert/commissions/*), Sandbox vs Live separated.
- ADMIN: policy management & 3-party reconciliation (/api/admin/revenue/*).
- USER (Learner): strictly blocked (403 Forbidden).
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from api.dependencies import require_roles
from config.database import get_db
from models.entities import NguoiDung
from service import revenue_analytics_service, revenue_sharing_service

router = APIRouter(tags=["Revenue Sharing & Expert Commissions"])


class PolicyCreateRequest(BaseModel):
    tyLeNhaPhatTrien: Decimal = Field(..., ge=Decimal("0"), le=Decimal("100"))
    tyLeChuyenGia: Decimal = Field(..., ge=Decimal("0"), le=Decimal("100"))
    tyLeNenTang: Decimal = Field(..., ge=Decimal("0"), le=Decimal("100"))
    ngayHieuLuc: datetime
    ghiChu: str | None = Field(default=None, max_length=1000)
    kichHoatNgay: bool = False


def _run(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except revenue_sharing_service.RevenueBadRequestError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except revenue_sharing_service.RevenueConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except revenue_sharing_service.RevenueNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except revenue_sharing_service.RevenueForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# EXPERT: Own Commission Summary, By-Course & Immutable Ledger
# ---------------------------------------------------------------------------
@router.get("/expert/commissions/summary")
def get_expert_commission_summary(
    expert_user: Annotated[NguoiDung, Depends(require_roles("EXPERT"))],
    db: Annotated[Session, Depends(get_db)],
    env: Literal["SANDBOX", "LIVE"] = Query(default="SANDBOX"),
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
):
    return _run(
        revenue_sharing_service.get_expert_commission_summary,
        db,
        expert_user,
        env=env,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/expert/commissions/by-course")
def get_expert_commission_by_course(
    expert_user: Annotated[NguoiDung, Depends(require_roles("EXPERT"))],
    db: Annotated[Session, Depends(get_db)],
    env: Literal["SANDBOX", "LIVE"] = Query(default="SANDBOX"),
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
):
    return _run(
        revenue_sharing_service.get_expert_commission_by_course,
        db,
        expert_user,
        env=env,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/expert/commissions/ledger")
def get_expert_commission_ledger(
    expert_user: Annotated[NguoiDung, Depends(require_roles("EXPERT"))],
    db: Annotated[Session, Depends(get_db)],
    env: Literal["SANDBOX", "LIVE"] = Query(default="SANDBOX"),
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
):
    return _run(
        revenue_sharing_service.get_expert_commission_ledger,
        db,
        expert_user,
        env=env,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )


# ---------------------------------------------------------------------------
# ADMIN: Policy Configuration & 3-Party Revenue Reconciliation
# ---------------------------------------------------------------------------
@router.get("/admin/revenue/policies")
def list_revenue_policies(
    _admin: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(revenue_sharing_service.list_policies, db)


@router.post("/admin/revenue/policies", status_code=status.HTTP_201_CREATED)
def create_revenue_policy(
    payload: PolicyCreateRequest,
    admin: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(
        revenue_sharing_service.create_policy,
        db,
        admin,
        provider_pct=payload.tyLeNhaPhatTrien,
        expert_pct=payload.tyLeChuyenGia,
        platform_pct=payload.tyLeNenTang,
        effective_at=payload.ngayHieuLuc,
        note=payload.ghiChu,
        activate_now=payload.kichHoatNgay,
    )


@router.patch("/admin/revenue/policies/{policy_id}/activate")
def activate_revenue_policy(
    policy_id: int,
    admin: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    return _run(revenue_sharing_service.activate_policy, db, admin, policy_id)


@router.get("/admin/revenue/reconciliation")
def get_admin_revenue_reconciliation(
    _admin: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    env: Literal["SANDBOX", "LIVE"] = Query(default="SANDBOX"),
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
):
    return _run(
        revenue_sharing_service.get_admin_revenue_reconciliation,
        db,
        env=env,
        date_from=date_from,
        date_to=date_to,
    )


# ---------------------------------------------------------------------------
# UNIFIED READ-ONLY REVENUE ANALYTICS (ALL / SANDBOX / LEGACY)
# ---------------------------------------------------------------------------
@router.get("/provider/analytics/revenue")
def get_provider_revenue_analytics(
    provider_user: Annotated[NguoiDung, Depends(require_roles("PROVIDER"))],
    db: Annotated[Session, Depends(get_db)],
    source: Literal["ALL", "SANDBOX", "LEGACY"] = Query(default="ALL"),
):
    try:
        return revenue_analytics_service.provider_analytics(db, provider_user, source=source)
    except revenue_analytics_service.AnalyticsForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.get("/expert/analytics/revenue")
def get_expert_revenue_analytics(
    expert_user: Annotated[NguoiDung, Depends(require_roles("EXPERT"))],
    db: Annotated[Session, Depends(get_db)],
    source: Literal["ALL", "SANDBOX", "LEGACY"] = Query(default="ALL"),
):
    return revenue_analytics_service.expert_analytics(db, expert_user, source=source)


@router.get("/admin/analytics/revenue")
def get_admin_revenue_analytics(
    _admin: Annotated[NguoiDung, Depends(require_roles("ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    source: Literal["ALL", "SANDBOX", "LEGACY"] = Query(default="ALL"),
):
    return revenue_analytics_service.admin_analytics(db, source=source)
