"""GĐ6.5H.1 AES-256-GCM Payment Token Encryption & Purpose-Separated HMAC-SHA256 Fingerprinting.

Security guarantees:
- Independent PAYMENT_TOKEN_ENCRYPTION_KEY (never reuses SECRET_KEY or VNPAY_HASH_SECRET).
- Random 96-bit nonce per encryption (never reused).
- Associated Authenticated Data (AAD) binds ciphertext strictly to (user_id, merchant_code, payment_env).
- Versioned ciphertext format `v1:<nonce_b64>:<ct_b64>` supporting zero-downtime key rotation via
  PAYMENT_TOKEN_ENCRYPTION_PREVIOUS_KEYS (`v0:<b64>,...`).
- Fail-closed if key is missing, invalid length, or tampered.
- Never logs plaintext tokens or encryption keys.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from config.config import get_settings


class TokenCryptoError(RuntimeError):
    """Fail-closed exception for missing/invalid encryption keys or tampered ciphertext."""


def _decode_32byte_key(raw: str, *, label: str) -> bytes:
    cleaned = (raw or "").strip()
    if not cleaned:
        raise TokenCryptoError(f"{label} chưa được cấu hình (fail-closed).")
    try:
        key_bytes = base64.urlsafe_b64decode(cleaned.encode("ascii"))
    except Exception as exc:
        raise TokenCryptoError(f"{label} không phải chuỗi base64 hợp lệ.") from exc
    if len(key_bytes) != 32:
        raise TokenCryptoError(f"{label} phải đúng 32 bytes (AES-256), nhận {len(key_bytes)} bytes.")
    return key_bytes


def _get_active_key() -> tuple[str, bytes]:
    settings = get_settings()
    secret_obj = getattr(settings, "payment_token_encryption_key", None)
    raw = secret_obj.get_secret_value() if secret_obj is not None else ""
    key = _decode_32byte_key(raw, label="PAYMENT_TOKEN_ENCRYPTION_KEY")
    # Guard against accidentally reusing JWT SECRET_KEY or VNPAY_HASH_SECRET
    jwt_sec = settings.secret_key.get_secret_value().encode("utf-8")
    if hmac.compare_digest(key, hashlib.sha256(jwt_sec).digest()) or raw.strip() == settings.secret_key.get_secret_value().strip():
        raise TokenCryptoError("PAYMENT_TOKEN_ENCRYPTION_KEY phải độc lập với SECRET_KEY.")
    vnp_sec = settings.vnpay_hash_secret.get_secret_value().strip() if settings.vnpay_hash_secret else ""
    if vnp_sec and raw.strip() == vnp_sec:
        raise TokenCryptoError("PAYMENT_TOKEN_ENCRYPTION_KEY phải độc lập với VNPAY_HASH_SECRET.")
    version = (getattr(settings, "payment_token_encryption_key_version", "v1") or "v1").strip()
    if not version or ":" in version:
        raise TokenCryptoError("PAYMENT_TOKEN_ENCRYPTION_KEY_VERSION không hợp lệ.")
    return version, key


def _get_keyring() -> dict[str, bytes]:
    active_ver, active_key = _get_active_key()
    ring: dict[str, bytes] = {active_ver: active_key}
    settings = get_settings()
    prev_obj = getattr(settings, "payment_token_encryption_previous_keys", None)
    prev_raw = prev_obj.get_secret_value().strip() if prev_obj is not None else ""
    if prev_raw:
        for entry in prev_raw.split(","):
            item = entry.strip()
            if not item or ":" not in item:
                continue
            ver, b64 = item.split(":", 1)
            ver = ver.strip()
            if ver and ver not in ring:
                ring[ver] = _decode_32byte_key(b64.strip(), label=f"PAYMENT_TOKEN_ENCRYPTION_PREVIOUS_KEYS[{ver}]")
    return ring


def _build_aad(*, user_id: int, merchant_code: str, payment_env: str) -> bytes:
    canonical = f"edusuggest:pm:v1|u:{int(user_id)}|m:{merchant_code.strip()}|e:{payment_env.strip().upper()}"
    return canonical.encode("utf-8")


def encrypt_payment_token(
    raw_token: str,
    *,
    user_id: int,
    merchant_code: str,
    payment_env: str,
) -> tuple[str, str]:
    """Encrypt raw VNPay token with AES-256-GCM + AAD binding. Returns (ciphertext, key_version)."""
    clean_tok = (raw_token or "").strip()
    if len(clean_tok) < 8:
        raise TokenCryptoError("Token thanh toán không hợp lệ để mã hóa.")
    version, key = _get_active_key()
    nonce = secrets.token_bytes(12)
    aad = _build_aad(user_id=user_id, merchant_code=merchant_code, payment_env=payment_env)
    ct = AESGCM(key).encrypt(nonce, clean_tok.encode("utf-8"), aad)
    payload = f"{version}:{base64.urlsafe_b64encode(nonce).decode('ascii')}:{base64.urlsafe_b64encode(ct).decode('ascii')}"
    return payload, version


def decrypt_payment_token(
    ciphertext: str,
    *,
    user_id: int,
    merchant_code: str,
    payment_env: str,
) -> str:
    """Decrypt AES-256-GCM ciphertext and verify AAD binding (user, merchant, environment)."""
    parts = (ciphertext or "").strip().split(":")
    if len(parts) != 3:
        raise TokenCryptoError("Định dạng ciphertext token không hợp lệ.")
    version, nonce_b64, ct_b64 = parts
    ring = _get_keyring()
    key = ring.get(version)
    if key is None:
        raise TokenCryptoError(f"Không tìm thấy khóa giải mã cho phiên bản '{version}'.")
    try:
        nonce = base64.urlsafe_b64decode(nonce_b64.encode("ascii"))
        ct = base64.urlsafe_b64decode(ct_b64.encode("ascii"))
        aad = _build_aad(user_id=user_id, merchant_code=merchant_code, payment_env=payment_env)
        plain = AESGCM(key).decrypt(nonce, ct, aad)
        return plain.decode("utf-8")
    except InvalidTag as exc:
        raise TokenCryptoError("Xác thực toàn vẹn token thất bại (ciphertext bị sửa đổi hoặc sai ngữ cảnh user/merchant/env).") from exc
    except Exception as exc:
        raise TokenCryptoError("Không thể giải mã token thanh toán.") from exc


def compute_token_fingerprint(
    raw_token: str,
    *,
    user_id: int,
    merchant_code: str,
    payment_env: str,
) -> str:
    """Compute irreversible HMAC-SHA256 fingerprint using a purpose-separated derived subkey."""
    _, active_key = _get_active_key()
    fp_key = hmac.new(active_key, b"edusuggest:token-fingerprint-subkey:v1", hashlib.sha256).digest()
    msg = f"{int(user_id)}|{merchant_code.strip()}|{payment_env.strip().upper()}|{raw_token.strip()}".encode("utf-8")
    return hmac.new(fp_key, msg, hashlib.sha256).hexdigest()


def mask_card_number(raw_masked: str | None) -> str:
    """Ensure card number is strictly masked (never returns full PAN)."""
    cleaned = (raw_masked or "").strip()
    digits = "".join(ch for ch in cleaned if ch.isdigit())
    if len(digits) >= 4:
        return f"•••• {digits[-4:]}"
    return "••••"
