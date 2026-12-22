"""Google Identity Services (OIDC) & Linked Account Endpoints."""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from api.dependencies import AuthenticatedPrincipal, get_current_principal
from config.database import get_db
from schemas.auth import LoginResponse, UserResponse
from service import google_auth_service
from service.google_auth_service import GoogleAuthError

router = APIRouter(prefix="/auth", tags=["auth-google"])


class GoogleTokenRequest(BaseModel):
    credential: str = Field(min_length=10)
    nonce: str = Field(min_length=8)


class GoogleRegisterRequest(BaseModel):
    registrationToken: str = Field(min_length=10)
    tenTaiKhoan: str = Field(min_length=3, max_length=50)
    hoTen: str = Field(min_length=1, max_length=255)
    soDienThoai: str | None = Field(default=None, max_length=20)
    dongYDieuKhoan: bool = False


class GoogleConfirmLinkRequest(BaseModel):
    linkToken: str = Field(min_length=10)
    tenTaiKhoan: str = Field(min_length=3, max_length=50)
    matKhau: str = Field(min_length=1, max_length=128)


class GoogleProfileLinkRequest(BaseModel):
    credential: str = Field(min_length=10)
    nonce: str = Field(min_length=8)
    matKhauHienTai: str | None = Field(default=None, max_length=128)


class GoogleUnlinkRequest(BaseModel):
    matKhauHienTai: str = Field(min_length=1, max_length=128)


class SetupPasswordRequest(BaseModel):
    credential: str = Field(min_length=10)
    nonce: str = Field(min_length=8)
    matKhauMoi: str = Field(min_length=8, max_length=128)


def _client_ip(request: Request) -> str:
    return (request.client.host if request.client else "unknown") or "unknown"


@router.get("/google/config")
def get_google_config() -> dict[str, Any]:
    return google_auth_service.get_google_public_config()


@router.post("/google/challenge")
def create_google_challenge(request: Request) -> dict[str, Any]:
    try:
        google_auth_service.enforce_rate_limit(f"challenge:{_client_ip(request)}")
        return google_auth_service.create_google_challenge()
    except GoogleAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/google")
def google_sign_in(
    payload: GoogleTokenRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    try:
        google_auth_service.enforce_rate_limit(f"signin:{_client_ip(request)}")
        result = google_auth_service.authenticate_with_google(
            db, credential=payload.credential, nonce=payload.nonce
        )
    except GoogleAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    if result["status"] == "AUTHENTICATED":
        user = result["user"]
        token = result["token"]
        return {
            "status": "AUTHENTICATED",
            "access_token": token.encoded,
            "token_type": "bearer",
            "expires_in": token.expires_in,
            "user": UserResponse.from_user(user).model_dump(),
        }
    return result


@router.post("/google/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED)
def google_complete_register(
    payload: GoogleRegisterRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> LoginResponse:
    try:
        google_auth_service.enforce_rate_limit(f"register:{_client_ip(request)}")
        user, token = google_auth_service.complete_google_registration(
            db,
            registration_token=payload.registrationToken,
            ten_tai_khoan=payload.tenTaiKhoan,
            ho_ten=payload.hoTen,
            so_dien_thoai=payload.soDienThoai,
            dong_y_dieu_khoan=payload.dongYDieuKhoan,
        )
    except GoogleAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return LoginResponse(
        access_token=token.encoded,
        expires_in=token.expires_in,
        user=UserResponse.from_user(user),
    )


@router.post("/google/link/confirm", response_model=LoginResponse)
def google_confirm_existing_link(
    payload: GoogleConfirmLinkRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> LoginResponse:
    try:
        google_auth_service.enforce_rate_limit(f"link_confirm:{_client_ip(request)}")
        user, token = google_auth_service.confirm_google_link_with_credentials(
            db,
            link_token=payload.linkToken,
            ten_tai_khoan=payload.tenTaiKhoan,
            mat_khau=payload.matKhau,
        )
    except GoogleAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return LoginResponse(
        access_token=token.encoded,
        expires_in=token.expires_in,
        user=UserResponse.from_user(user),
    )


@router.get("/linked-accounts")
def get_my_linked_accounts(
    principal: Annotated[AuthenticatedPrincipal, Depends(get_current_principal)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return google_auth_service.get_linked_accounts_status(db, principal.user)


@router.post("/google/link")
def link_google_authenticated(
    payload: GoogleProfileLinkRequest,
    request: Request,
    principal: Annotated[AuthenticatedPrincipal, Depends(get_current_principal)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    try:
        google_auth_service.enforce_rate_limit(f"link_auth:{_client_ip(request)}")
        return google_auth_service.link_google_for_authenticated_user(
            db,
            user=principal.user,
            credential=payload.credential,
            nonce=payload.nonce,
            current_password=payload.matKhauHienTai,
        )
    except GoogleAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.delete("/google/unlink")
def unlink_google_authenticated(
    payload: GoogleUnlinkRequest,
    principal: Annotated[AuthenticatedPrincipal, Depends(get_current_principal)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    try:
        return google_auth_service.unlink_google_for_authenticated_user(
            db,
            user=principal.user,
            current_password=payload.matKhauHienTai,
        )
    except GoogleAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/password/setup", response_model=LoginResponse)
def setup_password_for_google_account(
    payload: SetupPasswordRequest,
    request: Request,
    principal: Annotated[AuthenticatedPrincipal, Depends(get_current_principal)],
    db: Annotated[Session, Depends(get_db)],
) -> LoginResponse:
    try:
        google_auth_service.enforce_rate_limit(f"pwd_setup:{_client_ip(request)}")
        user, token = google_auth_service.setup_password_for_google_user(
            db,
            user=principal.user,
            credential=payload.credential,
            nonce=payload.nonce,
            new_password=payload.matKhauMoi,
        )
    except GoogleAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return LoginResponse(
        access_token=token.encoded,
        expires_in=token.expires_in,
        user=UserResponse.from_user(user),
    )
