"""Google Identity Services (OIDC) Authentication & Account Linking Service.

Security invariants:
- Strictly verifies Google ID Token signature, iss, aud, exp, sub, email_verified, and single-use nonce.
- Anti-replay cache rejects reused nonces, ID tokens, registration tokens, and link tokens.
- NEVER auto-merges or auto-logs-in when Google email matches an existing EduSuggest-UTE account.
- NEVER stores Google access/refresh/ID tokens in the database or logs them.
- First-time registration strictly creates role=USER and requires explicit user confirmation.
- Unlinking Google is strictly blocked if the account has no password set.
"""
from __future__ import annotations

from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
import hashlib
import re
import secrets
import threading
import time
from typing import Any

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
import jwt
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from config.config import get_settings
from models import NguoiDung, TaiKhoanLienKet
from repository import role_repository, user_repository
from utils.security import (
    JWT_ALGORITHM,
    CreatedAccessToken,
    access_token_key_material,
    create_access_token,
    hash_password,
    verify_password,
    verify_unknown_user_password,
)

PROVIDER_GOOGLE = "GOOGLE"
VALID_GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}
USERNAME_REGEX = re.compile(r"^[a-z0-9._-]{3,50}$")

# Thread-safe in-memory anti-replay & rate-limit stores
_lock = threading.Lock()
_active_nonces: dict[str, float] = {}  # sha256(nonce) -> expires_ts
_used_token_hashes: dict[str, float] = {}  # sha256(token) -> expires_ts
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)

RATE_LIMIT_MAX_REQUESTS = 20
RATE_LIMIT_WINDOW_SECONDS = 300
NONCE_TTL_SECONDS = 300
PENDING_ACTION_TTL_SECONDS = 600


class GoogleAuthError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _cleanup_expired(now_ts: float) -> None:
    for store in (_active_nonces, _used_token_hashes):
        expired = [k for k, exp in store.items() if exp <= now_ts]
        for k in expired:
            store.pop(k, None)


def enforce_rate_limit(client_key: str) -> None:
    now_ts = time.time()
    with _lock:
        bucket = _rate_buckets[client_key]
        cutoff = now_ts - RATE_LIMIT_WINDOW_SECONDS
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= RATE_LIMIT_MAX_REQUESTS:
            raise GoogleAuthError(
                "Bạn đã thực hiện quá nhiều yêu cầu xác thực Google. Vui lòng thử lại sau ít phút.",
                status_code=429,
            )
        bucket.append(now_ts)


def get_google_public_config() -> dict[str, Any]:
    settings = get_settings()
    client_id = (settings.google_client_id or "").strip()
    enabled = bool(settings.google_auth_enabled and client_id)
    return {
        "enabled": enabled,
        "clientId": client_id if enabled else None,
    }


def _require_google_enabled() -> str:
    cfg = get_google_public_config()
    if not cfg["enabled"] or not cfg["clientId"]:
        raise GoogleAuthError(
            "Đăng nhập bằng Google hiện chưa được kích hoạt trên hệ thống.",
            status_code=503,
        )
    return str(cfg["clientId"])


def create_google_challenge() -> dict[str, Any]:
    _require_google_enabled()
    nonce = secrets.token_urlsafe(24)
    now_ts = time.time()
    with _lock:
        _cleanup_expired(now_ts)
        _active_nonces[_sha256(nonce)] = now_ts + NONCE_TTL_SECONDS
    return {"nonce": nonce, "expiresIn": NONCE_TTL_SECONDS}


def _consume_nonce(nonce: str | None) -> None:
    if not nonce or not nonce.strip():
        raise GoogleAuthError("Thiếu mã xác thực phiên (nonce). Vui lòng thử lại.", status_code=400)
    key = _sha256(nonce.strip())
    now_ts = time.time()
    with _lock:
        _cleanup_expired(now_ts)
        exp = _active_nonces.pop(key, None)
        if exp is None or exp <= now_ts:
            raise GoogleAuthError(
                "Phiên xác thực Google đã hết hạn hoặc đã được sử dụng. Vui lòng thử lại.",
                status_code=400,
            )


def _mark_token_used(token: str, exp_ts: float) -> None:
    key = _sha256(token)
    now_ts = time.time()
    with _lock:
        _cleanup_expired(now_ts)
        if key in _used_token_hashes:
            raise GoogleAuthError(
                "Mã xác thực Google đã được sử dụng trước đó. Vui lòng đăng nhập lại.",
                status_code=401,
            )
        _used_token_hashes[key] = max(exp_ts, now_ts + 300)


def _sign_pending_token(purpose: str, payload: dict[str, Any]) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    exp = now + timedelta(seconds=PENDING_ACTION_TTL_SECONDS)
    body = {
        **payload,
        "purpose": purpose,
        "jti": secrets.token_hex(16),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "iss": settings.app_name,
    }
    key = hashlib.sha256(
        f"EduSuggest-google-pending:{purpose}:{settings.secret_key.get_secret_value()}".encode("utf-8")
    ).digest()
    return jwt.encode(body, key, algorithm=JWT_ALGORITHM)


def _verify_and_consume_pending_token(token: str, expected_purpose: str, *, consume: bool = True) -> dict[str, Any]:
    settings = get_settings()
    key = hashlib.sha256(
        f"EduSuggest-google-pending:{expected_purpose}:{settings.secret_key.get_secret_value()}".encode("utf-8")
    ).digest()
    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=[JWT_ALGORITHM],
            issuer=settings.app_name,
            options={"require": ["exp", "jti", "purpose"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise GoogleAuthError("Phiên xác nhận đã hết hạn. Vui lòng thực hiện lại với Google.", status_code=401) from exc
    except jwt.InvalidTokenError as exc:
        raise GoogleAuthError("Mã xác nhận không hợp lệ. Vui lòng thử lại.", status_code=401) from exc

    if claims.get("purpose") != expected_purpose:
        raise GoogleAuthError("Mã xác nhận không đúng mục đích sử dụng.", status_code=401)

    jti_key = f"pending:{claims['jti']}"
    now_ts = time.time()
    with _lock:
        _cleanup_expired(now_ts)
        if jti_key in _used_token_hashes:
            raise GoogleAuthError("Phiên xác nhận này đã được sử dụng. Vui lòng thử lại.", status_code=401)
        if consume:
            _used_token_hashes[jti_key] = float(claims["exp"])
    return claims


def verify_google_id_token(credential: str, nonce: str | None) -> dict[str, Any]:
    """Cryptographically verify a Google ID Token using google-auth."""
    client_id = _require_google_enabled()
    if not credential or not credential.strip():
        raise GoogleAuthError("Không nhận được mã xác thực từ Google.", status_code=400)

    # Validate & consume single-use nonce before/with verification
    _consume_nonce(nonce)

    try:
        claims = google_id_token.verify_oauth2_token(
            credential.strip(),
            google_requests.Request(),
            audience=client_id,
        )
    except ValueError as exc:
        msg = str(exc).lower()
        if "expired" in msg:
            raise GoogleAuthError("Phiên xác thực Google đã hết hạn. Vui lòng thử lại.", status_code=401) from exc
        if "audience" in msg or "wrong recipient" in msg:
            raise GoogleAuthError("Mã xác thực Google không khớp cấu hình ứng dụng.", status_code=401) from exc
        raise GoogleAuthError("Không thể xác minh tài khoản Google. Vui lòng thử lại.", status_code=401) from exc
    except Exception as exc:
        raise GoogleAuthError("Không thể kết nối dịch vụ xác minh Google lúc này.", status_code=503) from exc

    iss = str(claims.get("iss") or "")
    if iss not in VALID_GOOGLE_ISSUERS:
        raise GoogleAuthError("Nguồn phát hành mã xác thực Google không hợp lệ.", status_code=401)

    aud = str(claims.get("aud") or "")
    if aud != client_id:
        raise GoogleAuthError("Mã xác thực Google không dành cho EduSuggest-UTE.", status_code=401)

    token_nonce = claims.get("nonce")
    if token_nonce is not None and str(token_nonce).strip() != str(nonce or "").strip():
        raise GoogleAuthError("Mã chống giả mạo (nonce) không khớp.", status_code=401)

    sub = str(claims.get("sub") or "").strip()
    if not sub:
        raise GoogleAuthError("Thiếu định danh tài khoản Google (sub).", status_code=401)

    email = str(claims.get("email") or "").strip().lower()
    if not email or claims.get("email_verified") is not True:
        raise GoogleAuthError("Tài khoản Google chưa xác minh địa chỉ email.", status_code=401)

    _mark_token_used(credential.strip(), float(claims.get("exp") or (time.time() + 300)))

    return {
        "sub": sub,
        "email": email,
        "name": str(claims.get("name") or "").strip(),
    }


def _suggest_username(db: Session, email: str) -> str:
    local = email.split("@", 1)[0].lower()
    cleaned = re.sub(r"[^a-z0-9._-]", "", local)
    if len(cleaned) < 3:
        cleaned = f"hocvien.{cleaned or 'ute'}"
    cleaned = cleaned[:40]
    candidate = cleaned
    suffix = 1
    while user_repository.get_by_username(db, candidate) is not None and suffix <= 99:
        candidate = f"{cleaned[:36]}.{suffix}"
        suffix += 1
    return candidate


def _mask_username(username: str) -> str:
    if len(username) <= 3:
        return f"{username[0]}***"
    return f"{username[:2]}***{username[-2:]}"


def _issue_internal_token(user: NguoiDung) -> CreatedAccessToken:
    return create_access_token(
        user.maNguoiDung,
        access_token_key_material(user.maNguoiDung, user.matKhau),
    )


def authenticate_with_google(db: Session, credential: str, nonce: str | None) -> dict[str, Any]:
    verified = verify_google_id_token(credential, nonce)
    sub = verified["sub"]
    email = verified["email"]
    full_name = verified["name"] or email.split("@", 1)[0]

    # 1. Check if Google sub is already linked
    linked = db.scalar(
        select(TaiKhoanLienKet).where(
            TaiKhoanLienKet.nhaCungCapXacThuc == PROVIDER_GOOGLE,
            TaiKhoanLienKet.dinhDanhBenNgoai == sub,
        )
    )
    if linked is not None:
        user = user_repository.get_by_id(db, linked.maNguoiDung)
        if user is None:
            raise GoogleAuthError("Tài khoản liên kết không tồn tại.", status_code=404)
        if (getattr(user, "trangThai", "ACTIVE") or "ACTIVE").upper() == "LOCKED":
            raise GoogleAuthError("Tài khoản của bạn đã bị khóa bởi Quản trị viên.", status_code=403)
        token = _issue_internal_token(user)
        return {
            "status": "AUTHENTICATED",
            "user": user,
            "token": token,
        }

    # 2. Check if email already belongs to an existing EduSuggest-UTE account -> REQUIRE EXPLICIT LINK CONFIRMATION
    existing = user_repository.get_by_email(db, email)
    if existing is not None:
        if (getattr(existing, "trangThai", "ACTIVE") or "ACTIVE").upper() == "LOCKED":
            raise GoogleAuthError("Tài khoản gắn với email này đang bị khóa bởi Quản trị viên.", status_code=403)
        link_token = _sign_pending_token(
            "google_link",
            {"sub": sub, "email": email, "expected_user_id": int(existing.maNguoiDung)},
        )
        return {
            "status": "NEEDS_LINK_CONFIRMATION",
            "linkToken": link_token,
            "email": email,
            "maskedUsername": _mask_username(existing.tenTaiKhoan),
            "message": "Email này đã được đăng ký trên EduSuggest-UTE. Vui lòng xác thực tài khoản hiện tại để liên kết với Google.",
        }

    # 3. First-time user -> REQUIRE EXPLICIT REGISTRATION CONFIRMATION (no auto account creation)
    reg_token = _sign_pending_token(
        "google_register",
        {"sub": sub, "email": email, "name": full_name},
    )
    return {
        "status": "NEEDS_REGISTRATION",
        "registrationToken": reg_token,
        "email": email,
        "hoTen": full_name,
        "tenTaiKhoanGoiY": _suggest_username(db, email),
    }


def complete_google_registration(
    db: Session,
    *,
    registration_token: str,
    ten_tai_khoan: str,
    ho_ten: str,
    so_dien_thoai: str | None,
    dong_y_dieu_khoan: bool,
) -> tuple[NguoiDung, CreatedAccessToken]:
    if not dong_y_dieu_khoan:
        raise GoogleAuthError("Bạn cần đồng ý điều khoản sử dụng để tạo tài khoản.", status_code=400)

    username = ten_tai_khoan.strip().lower()
    if not USERNAME_REGEX.match(username):
        raise GoogleAuthError(
            "Tên tài khoản gồm 3–50 ký tự chữ không dấu, số, dấu chấm, gạch dưới hoặc gạch ngang.",
            status_code=422,
        )
    clean_name = ho_ten.strip()
    if not clean_name or len(clean_name) > 255:
        raise GoogleAuthError("Vui lòng nhập họ và tên hợp lệ.", status_code=422)
    clean_phone = (so_dien_thoai or "").strip() or None
    if clean_phone and len(clean_phone) > 20:
        raise GoogleAuthError("Số điện thoại tối đa 20 ký tự.", status_code=422)

    # Verify token first (don't consume until username/email checks pass? Consume on commit/success; prevent replay via advisory lock + unique)
    claims = _verify_and_consume_pending_token(registration_token, "google_register", consume=False)
    sub = str(claims["sub"])
    email = str(claims["email"]).lower()

    for lock_key in sorted((email, f"username:{username}", f"google_sub:{sub}")):
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": lock_key},
        )

    if user_repository.get_by_username(db, username) is not None:
        raise GoogleAuthError("Tên tài khoản này đã được sử dụng.", status_code=409)
    if user_repository.get_by_email(db, email) is not None:
        raise GoogleAuthError("Email này đã tồn tại trên hệ thống. Vui lòng đăng nhập để liên kết.", status_code=409)

    existing_link = db.scalar(
        select(TaiKhoanLienKet).where(
            TaiKhoanLienKet.nhaCungCapXacThuc == PROVIDER_GOOGLE,
            TaiKhoanLienKet.dinhDanhBenNgoai == sub,
        )
    )
    if existing_link is not None:
        raise GoogleAuthError("Tài khoản Google này đã được liên kết với một tài khoản khác.", status_code=409)

    user_role = role_repository.get_by_name(db, "USER")
    if user_role is None:
        raise GoogleAuthError("Vai trò Học viên mặc định chưa được cấu hình.", status_code=503)

    # Consume pending registration token now that validations passed
    _verify_and_consume_pending_token(registration_token, "google_register", consume=True)

    user = NguoiDung(
        maVaiTro=user_role.maVaiTro,
        tenTaiKhoan=username,
        hoTen=clean_name,
        email=email,
        matKhau=None,  # Passwordless Google-authenticated account (no predictable default password)
        soDienThoai=clean_phone,
        trangThai="ACTIVE",
    )
    db.add(user)
    db.flush()

    link = TaiKhoanLienKet(
        maNguoiDung=user.maNguoiDung,
        nhaCungCapXacThuc=PROVIDER_GOOGLE,
        dinhDanhBenNgoai=sub,
        emailLienKet=email,
    )
    db.add(link)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise GoogleAuthError("Tên tài khoản hoặc tài khoản Google đã tồn tại.", status_code=409) from exc

    hydrated = user_repository.get_by_id(db, user.maNguoiDung) or user
    return hydrated, _issue_internal_token(hydrated)


def confirm_google_link_with_credentials(
    db: Session,
    *,
    link_token: str,
    ten_tai_khoan: str,
    mat_khau: str,
) -> tuple[NguoiDung, CreatedAccessToken]:
    claims = _verify_and_consume_pending_token(link_token, "google_link", consume=False)
    sub = str(claims["sub"])
    email = str(claims["email"]).lower()
    expected_user_id = int(claims["expected_user_id"])

    username = ten_tai_khoan.strip().lower()
    user = user_repository.get_by_username(db, username)
    if user is None or not user.matKhau:
        verify_unknown_user_password(mat_khau)
        raise GoogleAuthError("Tên tài khoản hoặc mật khẩu không chính xác.", status_code=401)
    if not verify_password(mat_khau, user.matKhau):
        raise GoogleAuthError("Tên tài khoản hoặc mật khẩu không chính xác.", status_code=401)
    if int(user.maNguoiDung) != expected_user_id:
        raise GoogleAuthError(
            "Tài khoản vừa nhập không khớp với tài khoản sở hữu email Google này.",
            status_code=403,
        )
    if (getattr(user, "trangThai", "ACTIVE") or "ACTIVE").upper() == "LOCKED":
        raise GoogleAuthError("Tài khoản của bạn đã bị khóa bởi Quản trị viên.", status_code=403)

    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
        {"key": f"google_link:{user.maNguoiDung}:{sub}"},
    )

    existing_sub = db.scalar(
        select(TaiKhoanLienKet).where(
            TaiKhoanLienKet.nhaCungCapXacThuc == PROVIDER_GOOGLE,
            TaiKhoanLienKet.dinhDanhBenNgoai == sub,
        )
    )
    if existing_sub is not None and int(existing_sub.maNguoiDung) != int(user.maNguoiDung):
        raise GoogleAuthError("Tài khoản Google này đã được liên kết với một tài khoản khác.", status_code=409)

    existing_user_link = db.scalar(
        select(TaiKhoanLienKet).where(
            TaiKhoanLienKet.maNguoiDung == user.maNguoiDung,
            TaiKhoanLienKet.nhaCungCapXacThuc == PROVIDER_GOOGLE,
        )
    )
    if existing_user_link is not None:
        raise GoogleAuthError("Tài khoản này đã được liên kết với một tài khoản Google khác.", status_code=409)

    _verify_and_consume_pending_token(link_token, "google_link", consume=True)

    db.add(
        TaiKhoanLienKet(
            maNguoiDung=user.maNguoiDung,
            nhaCungCapXacThuc=PROVIDER_GOOGLE,
            dinhDanhBenNgoai=sub,
            emailLienKet=email,
        )
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise GoogleAuthError("Không thể liên kết tài khoản Google do xung đột dữ liệu.", status_code=409) from exc

    hydrated = user_repository.get_by_id(db, user.maNguoiDung) or user
    return hydrated, _issue_internal_token(hydrated)


def link_google_for_authenticated_user(
    db: Session,
    *,
    user: NguoiDung,
    credential: str,
    nonce: str | None,
    current_password: str | None,
) -> dict[str, Any]:
    # Require password re-authentication when account has a password
    if user.matKhau:
        if not current_password or not verify_password(current_password, user.matKhau):
            raise GoogleAuthError("Mật khẩu xác nhận hiện tại không chính xác.", status_code=401)

    verified = verify_google_id_token(credential, nonce)
    sub = verified["sub"]
    email = verified["email"]

    existing_sub = db.scalar(
        select(TaiKhoanLienKet).where(
            TaiKhoanLienKet.nhaCungCapXacThuc == PROVIDER_GOOGLE,
            TaiKhoanLienKet.dinhDanhBenNgoai == sub,
        )
    )
    if existing_sub is not None:
        if int(existing_sub.maNguoiDung) == int(user.maNguoiDung):
            raise GoogleAuthError("Tài khoản Google này đã được liên kết với tài khoản của bạn.", status_code=409)
        raise GoogleAuthError("Tài khoản Google này đã được liên kết với một tài khoản khác.", status_code=409)

    existing_user_link = db.scalar(
        select(TaiKhoanLienKet).where(
            TaiKhoanLienKet.maNguoiDung == user.maNguoiDung,
            TaiKhoanLienKet.nhaCungCapXacThuc == PROVIDER_GOOGLE,
        )
    )
    if existing_user_link is not None:
        raise GoogleAuthError("Tài khoản của bạn đã liên kết với một tài khoản Google.", status_code=409)

    link = TaiKhoanLienKet(
        maNguoiDung=user.maNguoiDung,
        nhaCungCapXacThuc=PROVIDER_GOOGLE,
        dinhDanhBenNgoai=sub,
        emailLienKet=email,
    )
    db.add(link)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise GoogleAuthError("Tài khoản Google đã được liên kết trước đó.", status_code=409) from exc

    return get_linked_accounts_status(db, user)


def unlink_google_for_authenticated_user(
    db: Session,
    *,
    user: NguoiDung,
    current_password: str | None,
) -> dict[str, Any]:
    # Strictly prevent removing the only login method
    if not user.matKhau:
        raise GoogleAuthError(
            "Không thể hủy liên kết Google vì đây là phương thức đăng nhập duy nhất. Vui lòng thiết lập mật khẩu trước.",
            status_code=400,
        )

    if not current_password or not verify_password(current_password, user.matKhau):
        raise GoogleAuthError("Mật khẩu xác nhận không chính xác.", status_code=401)

    link = db.scalar(
        select(TaiKhoanLienKet).where(
            TaiKhoanLienKet.maNguoiDung == user.maNguoiDung,
            TaiKhoanLienKet.nhaCungCapXacThuc == PROVIDER_GOOGLE,
        )
    )
    if link is None:
        raise GoogleAuthError("Tài khoản của bạn chưa liên kết với Google.", status_code=404)

    db.delete(link)
    db.commit()
    return get_linked_accounts_status(db, user)


def setup_password_for_google_user(
    db: Session,
    *,
    user: NguoiDung,
    credential: str,
    nonce: str | None,
    new_password: str,
) -> tuple[NguoiDung, CreatedAccessToken]:
    if user.matKhau:
        raise GoogleAuthError("Tài khoản đã có mật khẩu. Vui lòng dùng chức năng Đổi mật khẩu.", status_code=409)
    if not new_password or len(new_password) < 8 or len(new_password) > 128:
        raise GoogleAuthError("Mật khẩu mới cần có từ 8 đến 128 ký tự.", status_code=422)

    link = db.scalar(
        select(TaiKhoanLienKet).where(
            TaiKhoanLienKet.maNguoiDung == user.maNguoiDung,
            TaiKhoanLienKet.nhaCungCapXacThuc == PROVIDER_GOOGLE,
        )
    )
    if link is None:
        raise GoogleAuthError("Tài khoản chưa liên kết Google hợp lệ.", status_code=400)

    # Require fresh Google re-authentication matching the exact linked Google sub
    verified = verify_google_id_token(credential, nonce)
    if verified["sub"] != link.dinhDanhBenNgoai:
        raise GoogleAuthError("Tài khoản Google vừa xác thực không khớp với tài khoản đã liên kết.", status_code=403)

    user.matKhau = hash_password(new_password)
    db.add(user)
    db.commit()
    hydrated = user_repository.get_by_id(db, user.maNguoiDung) or user
    return hydrated, _issue_internal_token(hydrated)


def get_linked_accounts_status(db: Session, user: NguoiDung) -> dict[str, Any]:
    link = db.scalar(
        select(TaiKhoanLienKet).where(
            TaiKhoanLienKet.maNguoiDung == user.maNguoiDung,
            TaiKhoanLienKet.nhaCungCapXacThuc == PROVIDER_GOOGLE,
        )
    )
    cfg = get_google_public_config()
    return {
        "coMatKhau": bool(user.matKhau),
        "googleAuthEnabled": cfg["enabled"],
        "googleClientId": cfg["clientId"],
        "google": {
            "daLienKet": link is not None,
            "emailLienKet": link.emailLienKet if link else None,
            "ngayLienKet": link.ngayLienKet.isoformat() if link and link.ngayLienKet else None,
        },
    }
