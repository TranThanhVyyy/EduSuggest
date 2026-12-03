"""GĐ6.5H.1 Saved Payment Methods API (strict USER-only ownership; zero raw token exposure)."""
from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from api.dependencies import require_roles
from config.database import get_db
from models import NguoiDung
from schemas.payment_methods import (
    LinkPaymentMethodRequest,
    LinkPaymentMethodResponse,
    PaymentMethodVnpayReturnResponse,
    RemovePaymentMethodResponse,
    SavedPaymentMethodListResponse,
    SavedPaymentMethodResponse,
)
from service import payment_method_service
from service.commerce_service import (
    CommerceBadRequestError,
    CommerceConflictError,
    CommerceForbiddenError,
    CommerceNotFoundError,
)

router = APIRouter(prefix="/payment-methods", tags=["payment-methods"])


def _run(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except CommerceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CommerceForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except CommerceConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except CommerceBadRequestError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("", response_model=SavedPaymentMethodListResponse)
def list_my_payment_methods(
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
) -> SavedPaymentMethodListResponse:
    return _run(payment_method_service.list_my_payment_methods, db, user)


@router.post("/link", response_model=LinkPaymentMethodResponse, status_code=status.HTTP_201_CREATED)
def link_new_payment_method(
    payload: LinkPaymentMethodRequest,
    request: Request,
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
) -> LinkPaymentMethodResponse:
    client_ip = (
        request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        or (request.client.host if request.client else "127.0.0.1")
    )
    return _run(
        payment_method_service.initiate_link_payment_method,
        db,
        user,
        payload,
        client_ip=client_ip,
        request_origin=request.headers.get("origin"),
    )


@router.get("/vnpay/return", response_model=PaymentMethodVnpayReturnResponse)
def verify_payment_method_vnpay_return(
    request: Request,
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
) -> PaymentMethodVnpayReturnResponse:
    return _run(
        payment_method_service.verify_vnpay_token_return,
        db,
        user,
        dict(request.query_params),
    )


@router.patch("/{method_id}/default", response_model=SavedPaymentMethodResponse)
def set_default_payment_method(
    method_id: int,
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
) -> SavedPaymentMethodResponse:
    return _run(payment_method_service.set_default_payment_method, db, user, method_id)


@router.delete("/{method_id}", response_model=RemovePaymentMethodResponse)
def remove_payment_method(
    method_id: int,
    request: Request,
    user: Annotated[NguoiDung, Depends(require_roles("USER"))],
    db: Annotated[Session, Depends(get_db)],
) -> RemovePaymentMethodResponse:
    client_ip = (
        request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        or (request.client.host if request.client else "127.0.0.1")
    )
    return _run(
        payment_method_service.initiate_remove_payment_method,
        db,
        user,
        method_id,
        client_ip=client_ip,
        request_origin=request.headers.get("origin"),
    )
