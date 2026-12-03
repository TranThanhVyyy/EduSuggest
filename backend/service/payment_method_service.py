"""GĐ6.5H.1 Saved Payment Methods & VNPay Tokenization Business Service.

Enforces:
- Strict USER ownership (zero IDOR, zero ADMIN/PROVIDER token access).
- AES-256-GCM encryption + AAD binding to (user_id, merchant, payment_env).
- Strict SANDBOX/LIVE environment and Merchant isolation.
- Atomic default-method switching (FOR UPDATE row lock + partial unique index).
- Safe unlinking lifecycle: ACTIVE -> REVOKING (immediately blocks token_pay) -> REVOKED (after VNPay confirmation).
- Never exposes raw token or ciphertext to callers/Frontend/logs.
"""
from __future__ import annotations

from datetime import UTC, datetime
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from config.config import get_settings
from models import NguoiDung, PhuongThucThanhToan
from schemas.payment_methods import (
    LinkPaymentMethodRequest,
    LinkPaymentMethodResponse,
    PaymentMethodVnpayReturnResponse,
    RemovePaymentMethodResponse,
    SavedPaymentMethodListResponse,
    SavedPaymentMethodResponse,
)
from service import financial_event_service
from service.commerce_service import (
    CommerceBadRequestError,
    CommerceConflictError,
    CommerceForbiddenError,
    CommerceNotFoundError,
    _assert_active_learner,
)
from service.payment_providers import (
    PaymentProviderError,
    PaymentSignatureError,
    build_vnpay_app_user_id,
    build_vnpay_token_create_url,
    build_vnpay_token_remove_url,
    is_vnpay_sandbox_configured,
    resolve_payment_mode,
    verify_vnpay_token_callback,
)
from service.token_crypto import (
    TokenCryptoError,
    compute_token_fingerprint,
    decrypt_payment_token,
    encrypt_payment_token,
    mask_card_number,
)


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _to_safe_response(row: PhuongThucThanhToan) -> SavedPaymentMethodResponse:
    return SavedPaymentMethodResponse(
        maPhuongThucThanhToan=row.maPhuongThucThanhToan,
        congThanhToan=row.congThanhToan,
        moiTruongThanhToan=row.moiTruongThanhToan,
        soTheChe=row.soTheChe,
        maNganHang=row.maNganHang,
        loaiThe=row.loaiThe,
        laMacDinh=bool(row.laMacDinh),
        trangThai=row.trangThai,
        thoiDiemDongYLuu=row.thoiDiemDongYLuu,
        ngayTao=row.ngayTao,
        ngayThuHoi=row.ngayThuHoi,
    )


def is_tokenization_enabled() -> bool:
    return bool(get_settings().vnpay_tokenization_enabled)


def assert_tokenization_enabled() -> None:
    if not is_tokenization_enabled():
        raise CommerceForbiddenError(
            "Tính năng lưu phương thức thanh toán và thanh toán nhanh VNPay Tokenization hiện đang tạm tắt."
        )


def _active_token_env_and_merchant() -> tuple[str, str, str]:
    mode = resolve_payment_mode()
    if mode == "SANDBOX":
        if not is_vnpay_sandbox_configured():
            raise CommerceForbiddenError("VNPay Sandbox chưa được kích hoạt trên môi trường này.")
        tmn = (get_settings().vnpay_tmn_code or "").strip()
        return "SANDBOX", "VNPAY_SANDBOX", tmn
    if mode == "LIVE":
        raise CommerceForbiddenError("VNPay Live chưa được kích hoạt trong giai đoạn hiện tại.")
    raise CommerceForbiddenError("Cổng thanh toán hiện đang tắt (PAYMENT_MODE=DISABLED).")


def list_my_payment_methods(db: Session, user: NguoiDung) -> SavedPaymentMethodListResponse:
    _assert_active_learner(user)
    mode = resolve_payment_mode()
    if mode not in {"SANDBOX", "LIVE"}:
        return SavedPaymentMethodListResponse(paymentMode=mode, items=[])
    rows = list(
        db.scalars(
            select(PhuongThucThanhToan)
            .where(
                PhuongThucThanhToan.maNguoiDung == user.maNguoiDung,
                PhuongThucThanhToan.moiTruongThanhToan == mode,
                PhuongThucThanhToan.trangThai != "REVOKED",
            )
            .order_by(PhuongThucThanhToan.laMacDinh.desc(), PhuongThucThanhToan.ngayTao.desc())
        ).all()
    )
    return SavedPaymentMethodListResponse(
        paymentMode=mode,
        items=[_to_safe_response(r) for r in rows],
    )


def _resolve_safe_frontend_origin(request_origin: str | None) -> str:
    """Match localhost vs 127.0.0.1 on configured frontend port so browser auth survives VNPAY redirect."""
    from urllib.parse import urlparse

    settings = get_settings()
    configured = (settings.frontend_url or "http://127.0.0.1:5173").strip().rstrip("/")
    if not request_origin:
        return configured
    try:
        cfg = urlparse(configured)
        req = urlparse(request_origin.strip().rstrip("/"))
        local_hosts = {"127.0.0.1", "localhost"}
        if (
            req.scheme in {"http", "https"}
            and req.scheme == cfg.scheme
            and req.port == cfg.port
            and (req.hostname or "").lower() in local_hosts
            and (cfg.hostname or "").lower() in local_hosts
        ):
            return f"{req.scheme}://{req.netloc}"
    except Exception:
        pass
    return configured


def initiate_link_payment_method(
    db: Session,
    user: NguoiDung,
    payload: LinkPaymentMethodRequest,
    *,
    client_ip: str = "127.0.0.1",
    request_origin: str | None = None,
) -> LinkPaymentMethodResponse:
    _assert_active_learner(user)
    assert_tokenization_enabled()
    if not payload.dongYLuuPhuongThuc:
        raise CommerceBadRequestError(
            "Bạn phải chủ động đồng ý lưu phương thức thanh toán trước khi liên kết."
        )
    env_name, gateway_code, _tmn = _active_token_env_and_merchant()
    frontend_base = _resolve_safe_frontend_origin(request_origin)
    txn_ref = f"TKLINK-{_utc_now().strftime('%Y%m%d%H%M%S')}-U{user.maNguoiDung}-{uuid.uuid4().hex[:6].upper()}"
    url = build_vnpay_token_create_url(
        user_id=user.maNguoiDung,
        payment_env=env_name,
        txn_ref=txn_ref,
        return_url=f"{frontend_base}/payment/vnpay/token-return",
        cancel_url=f"{frontend_base}/account/payment-methods?linkCancelled=1",
        card_type=payload.loaiThe,
        bank_code=payload.maNganHang,
        client_ip=client_ip,
    )
    return LinkPaymentMethodResponse(
        redirectUrl=url,
        txnRef=txn_ref,
        congThanhToan=gateway_code,
        moiTruongThanhToan=env_name,
        ghiChu="Chuyển hướng sang cổng VNPAY để liên kết thẻ an toàn — không phát sinh giao dịch trừ tiền.",
    )


def set_default_payment_method(
    db: Session, user: NguoiDung, method_id: int
) -> SavedPaymentMethodResponse:
    _assert_active_learner(user)
    env_name, _gw, _tmn = _active_token_env_and_merchant()
    rows = list(
        db.scalars(
            select(PhuongThucThanhToan)
            .where(
                PhuongThucThanhToan.maNguoiDung == user.maNguoiDung,
                PhuongThucThanhToan.moiTruongThanhToan == env_name,
            )
            .order_by(PhuongThucThanhToan.maPhuongThucThanhToan.asc())
            .with_for_update()
        ).all()
    )
    target = next((r for r in rows if int(r.maPhuongThucThanhToan) == int(method_id)), None)
    if target is None:
        raise CommerceNotFoundError("Không tìm thấy phương thức thanh toán thuộc tài khoản của bạn.")
    if target.trangThai != "ACTIVE":
        raise CommerceConflictError(
            f"Chỉ có thể đặt làm mặc định phương thức đang hoạt động (hiện tại: {target.trangThai})."
        )
    now = _utc_now()
    for r in rows:
        if r.laMacDinh and int(r.maPhuongThucThanhToan) != int(method_id):
            r.laMacDinh = False
            r.ngayCapNhat = now
    db.flush()
    target.laMacDinh = True
    target.ngayCapNhat = now
    db.commit()
    db.refresh(target)
    return _to_safe_response(target)


def _promote_next_default_if_needed(db: Session, *, user_id: int, payment_env: str, now: datetime) -> None:
    """If user has no default ACTIVE method left, promote the newest ACTIVE method atomically."""
    active_rows = list(
        db.scalars(
            select(PhuongThucThanhToan)
            .where(
                PhuongThucThanhToan.maNguoiDung == user_id,
                PhuongThucThanhToan.moiTruongThanhToan == payment_env,
                PhuongThucThanhToan.trangThai == "ACTIVE",
            )
            .order_by(PhuongThucThanhToan.ngayTao.desc())
            .with_for_update()
        ).all()
    )
    if active_rows and not any(bool(r.laMacDinh) for r in active_rows):
        active_rows[0].laMacDinh = True
        active_rows[0].ngayCapNhat = now


def _execute_vnpay_token_remove_server_side(
    remove_url: str,
    *,
    return_url_prefix: str,
    expected_app_uid: str,
) -> tuple[str, str | None, str]:
    """Call VNPAY remove-token.html directly over TLS from Backend.
    Returns (outcome, redirect_url, message) where outcome in {'REVOKED', 'REDIRECT', 'FAILED'}.
    """
    import urllib.error
    import urllib.request
    from urllib.parse import parse_qs, urljoin, urlparse

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(remove_url, headers={"User-Agent": "EduSuggest-Backend/1.0"})
    try:
        with opener.open(req, timeout=15) as resp:
            status_code = getattr(resp, "status", 200)
            body = resp.read(2048).decode("utf-8", errors="replace").strip()
            location = resp.headers.get("Location") or ""
    except urllib.error.HTTPError as he:
        status_code = he.code
        location = he.headers.get("Location") or ""
        try:
            body = he.read(2048).decode("utf-8", errors="replace").strip()
        except Exception:
            body = ""
    except Exception:
        return (
            "FAILED",
            None,
            "Không thể kết nối cổng VNPAY để xác nhận gỡ liên kết. Thẻ đã được khóa sử dụng để đảm bảo an toàn, vui lòng thử lại sau.",
        )

    # Case 1: Redirect response from VNPAY
    if status_code in {301, 302, 303, 307, 308} and location:
        abs_loc = urljoin(remove_url, location)
        if abs_loc.startswith(return_url_prefix):
            parsed_q = {k: v[0] for k, v in parse_qs(urlparse(abs_loc).query, keep_blank_values=True).items() if v}
            try:
                tk = verify_vnpay_token_callback(parsed_q)
                cb_uid = str(tk.get("app_user_id") or "").strip()
                if cb_uid and cb_uid != expected_app_uid:
                    return ("FAILED", None, "Phản hồi từ cổng VNPAY không khớp với tài khoản hiện tại.")
                code = str(tk.get("response_code") or "").strip()
                if code in {"00", "84"}:
                    return ("REVOKED", None, "Đã gỡ liên kết thẻ.")
                return (
                    "FAILED",
                    None,
                    "Cổng VNPAY chưa xác nhận gỡ liên kết thẻ. Thẻ đã được khóa sử dụng an toàn, vui lòng thử lại sau.",
                )
            except (PaymentSignatureError, PaymentProviderError):
                return ("FAILED", None, "Không thể xác thực phản hồi từ cổng VNPAY. Vui lòng thử lại sau.")
        # Interactive VNPAY confirmation page (only allow sandbox.vnpaytest.vn / sandbox.vnpayment.vn)
        if abs_loc.startswith(("https://sandbox.vnpaytest.vn/", "https://sandbox.vnpayment.vn/")):
            return ("REDIRECT", abs_loc, "Đang chuyển sang cổng VNPAY để xác nhận gỡ liên kết thẻ.")
        return ("FAILED", None, "Phản hồi điều hướng từ VNPAY không hợp lệ. Vui lòng thử lại sau.")

    # Case 2: Direct HTTP 200 query-string response from VNPAY (e.g. vnp_response_code=00 or 84)
    if status_code == 200 and body:
        parsed_body = {k: v[0] for k, v in parse_qs(body, keep_blank_values=True).items() if v}
        code = str(parsed_body.get("vnp_response_code") or parsed_body.get("vnp_ResponseCode") or "").strip()
        if code in {"00", "84"}:
            return ("REVOKED", None, "Đã gỡ liên kết thẻ.")

    return (
        "FAILED",
        None,
        "Không thể xác nhận gỡ liên kết thẻ lúc này. Thẻ đã được khóa sử dụng để đảm bảo an toàn, vui lòng thử lại sau.",
    )


def initiate_remove_payment_method(
    db: Session,
    user: NguoiDung,
    method_id: int,
    *,
    client_ip: str = "127.0.0.1",
    request_origin: str | None = None,
) -> RemovePaymentMethodResponse:
    """Atomically lock method -> transition ACTIVE/REVOKING -> REVOKING (immediately blocks token_pay),
    call VNPAY token_remove server-side over TLS, and finalize REVOKED on authoritative VNPAY confirmation (00 or 84).
    NEVER deletes order/payment/enrollment history!
    """
    _assert_active_learner(user)
    env_name, _gw, tmn = _active_token_env_and_merchant()
    row = db.scalars(
        select(PhuongThucThanhToan)
        .where(
            PhuongThucThanhToan.maPhuongThucThanhToan == method_id,
            PhuongThucThanhToan.maNguoiDung == user.maNguoiDung,
            PhuongThucThanhToan.moiTruongThanhToan == env_name,
        )
        .with_for_update()
    ).first()
    if row is None:
        raise CommerceNotFoundError("Không tìm thấy phương thức thanh toán thuộc tài khoản của bạn.")
    if row.trangThai == "REVOKED":
        return RemovePaymentMethodResponse(
            maPhuongThucThanhToan=row.maPhuongThucThanhToan,
            trangThai="REVOKED",
            redirectUrl=None,
            thongDiep="Đã gỡ liên kết thẻ.",
        )

    now = _utc_now()
    row.trangThai = "REVOKING"
    row.laMacDinh = False
    row.ngayCapNhat = now
    db.commit()

    try:
        raw_token = decrypt_payment_token(
            row.tokenMaHoa,
            user_id=row.maNguoiDung,
            merchant_code=row.maMerchant,
            payment_env=row.moiTruongThanhToan,
        )
    except TokenCryptoError as exc:
        raise CommerceConflictError(str(exc)) from exc

    if row.maMerchant != tmn:
        raise CommerceConflictError("Merchant của phương thức thanh toán không khớp cấu hình hiện tại.")

    frontend_base = _resolve_safe_frontend_origin(request_origin)
    txn_ref = f"TKRM-{now.strftime('%Y%m%d%H%M%S')}-PM{row.maPhuongThucThanhToan}-{uuid.uuid4().hex[:6].upper()}"
    return_url_prefix = f"{frontend_base}/payment/vnpay/token-return"
    url = build_vnpay_token_remove_url(
        user_id=user.maNguoiDung,
        payment_env=env_name,
        txn_ref=txn_ref,
        raw_token=raw_token,
        return_url=f"{return_url_prefix}?removeTxn={txn_ref}&pmId={row.maPhuongThucThanhToan}",
        cancel_url=f"{frontend_base}/account/payment-methods?removeCancelled=1&pmId={row.maPhuongThucThanhToan}",
        client_ip=client_ip,
    )

    outcome, next_redirect, msg = _execute_vnpay_token_remove_server_side(
        url,
        return_url_prefix=return_url_prefix,
        expected_app_uid=build_vnpay_app_user_id(user.maNguoiDung, env_name),
    )

    if outcome == "REVOKED":
        done_at = _utc_now()
        locked = db.scalars(
            select(PhuongThucThanhToan)
            .where(PhuongThucThanhToan.maPhuongThucThanhToan == method_id)
            .with_for_update()
        ).first()
        if locked is not None:
            locked.trangThai = "REVOKED"
            locked.laMacDinh = False
            locked.ngayThuHoi = done_at
            locked.ngayCapNhat = done_at
        _promote_next_default_if_needed(db, user_id=user.maNguoiDung, payment_env=env_name, now=done_at)
        db.commit()
        return RemovePaymentMethodResponse(
            maPhuongThucThanhToan=method_id,
            trangThai="REVOKED",
            redirectUrl=None,
            thongDiep=msg,
        )

    if outcome == "REDIRECT" and next_redirect:
        return RemovePaymentMethodResponse(
            maPhuongThucThanhToan=method_id,
            trangThai="REVOKING",
            redirectUrl=next_redirect,
            thongDiep=msg,
        )

    raise CommerceConflictError(msg)


def verify_vnpay_token_return(
    db: Session,
    user: NguoiDung,
    query_params: dict[str, str],
) -> PaymentMethodVnpayReturnResponse:
    """Verify HMAC-SHA512 signed VNPAY return for token_create / token_remove and reconcile user's saved method safely."""
    _assert_active_learner(user)
    env_name, gateway_code, _tmn = _active_token_env_and_merchant()
    try:
        tk = verify_vnpay_token_callback(query_params)
    except PaymentSignatureError:
        return PaymentMethodVnpayReturnResponse(
            signatureValid=False,
            outcome="FAILED",
            thongDiep="Không thể xác thực chữ ký phản hồi từ VNPAY.",
        )
    except PaymentProviderError as exc:
        return PaymentMethodVnpayReturnResponse(
            signatureValid=False,
            outcome="FAILED",
            thongDiep=str(exc),
        )

    expected_app_uid = build_vnpay_app_user_id(user.maNguoiDung, env_name)
    cb_app_uid = str(tk.get("app_user_id") or "").strip()
    if cb_app_uid and cb_app_uid != expected_app_uid:
        return PaymentMethodVnpayReturnResponse(
            signatureValid=False,
            command=str(tk.get("command") or ""),
            outcome="FAILED",
            vnpResponseCode=str(tk.get("response_code") or ""),
            thongDiep="Phản hồi từ VNPAY không khớp với tài khoản hiện tại.",
        )

    cmd = str(tk.get("command") or "").strip().lower()
    resp_code = str(tk.get("response_code") or "").strip()

    if resp_code == "24":
        return PaymentMethodVnpayReturnResponse(
            signatureValid=True,
            command=cmd,
            outcome="CANCELLED",
            vnpResponseCode=resp_code,
            thongDiep=(
                "Bạn đã hủy thao tác liên kết thẻ tại cổng VNPAY."
                if cmd == "token_create"
                else "Bạn đã hủy thao tác gỡ liên kết thẻ tại cổng VNPAY."
            ),
        )

    if cmd == "token_create":
        if resp_code == "00" and tk.get("raw_token"):
            saved = save_verified_token_for_user(
                db,
                user_id=user.maNguoiDung,
                gateway_code=gateway_code,
                payment_env=env_name,
                merchant_code=str(tk["tmn_code"]),
                raw_token=str(tk["raw_token"]),
                masked_card=tk.get("card_number"),  # type: ignore[arg-type]
                bank_code=tk.get("bank_code"),  # type: ignore[arg-type]
                card_type=tk.get("card_type"),  # type: ignore[arg-type]
            )
            db.commit()
            db.refresh(saved)
            return PaymentMethodVnpayReturnResponse(
                signatureValid=True,
                command=cmd,
                outcome="LINKED",
                vnpResponseCode=resp_code,
                thongDiep="Đã liên kết phương thức thanh toán.",
                method=_to_safe_response(saved),
            )
        return PaymentMethodVnpayReturnResponse(
            signatureValid=True,
            command=cmd,
            outcome="FAILED",
            vnpResponseCode=resp_code,
            thongDiep="Liên kết phương thức thanh toán chưa thành công. Vui lòng thử lại.",
        )

    if cmd == "token_remove":
        if resp_code == "00":
            pm_id_raw = str(query_params.get("pmId") or "").strip()
            stmt = select(PhuongThucThanhToan).where(
                PhuongThucThanhToan.maNguoiDung == user.maNguoiDung,
                PhuongThucThanhToan.moiTruongThanhToan == env_name,
                PhuongThucThanhToan.trangThai == "REVOKING",
            )
            if pm_id_raw.isdigit():
                stmt = stmt.where(PhuongThucThanhToan.maPhuongThucThanhToan == int(pm_id_raw))
            revoking = list(db.scalars(stmt.with_for_update()).all())
            now = _utc_now()
            for r in revoking:
                r.trangThai = "REVOKED"
                r.laMacDinh = False
                r.ngayThuHoi = now
                r.ngayCapNhat = now
            db.commit()
            return PaymentMethodVnpayReturnResponse(
                signatureValid=True,
                command=cmd,
                outcome="REMOVED",
                vnpResponseCode=resp_code,
                thongDiep="Đã gỡ liên kết phương thức thanh toán thành công.",
            )
        return PaymentMethodVnpayReturnResponse(
            signatureValid=True,
            command=cmd,
            outcome="FAILED",
            vnpResponseCode=resp_code,
            thongDiep="Không thể xác nhận gỡ liên kết thẻ tại VNPAY. Phương thức vẫn đang bị khóa an toàn.",
        )

    return PaymentMethodVnpayReturnResponse(
        signatureValid=True,
        command=cmd,
        outcome="FAILED",
        vnpResponseCode=resp_code,
        thongDiep="Phản hồi từ VNPAY không thuộc nghiệp vụ quản lý phương thức thanh toán.",
    )


def save_verified_token_for_user(
    db: Session,
    *,
    user_id: int,
    gateway_code: str,
    payment_env: str,
    merchant_code: str,
    raw_token: str,
    masked_card: str | None,
    bank_code: str | None,
    card_type: str | None,
    consent_policy_version: str = "v1.0-sandbox",
    now: datetime | None = None,
) -> PhuongThucThanhToan:
    """Encrypt and idempotently persist a VNPay-verified token. Never logs plaintext token."""
    ts = now or _utc_now()
    fp = compute_token_fingerprint(
        raw_token,
        user_id=user_id,
        merchant_code=merchant_code,
        payment_env=payment_env,
    )
    existing = db.scalars(
        select(PhuongThucThanhToan)
        .where(
            PhuongThucThanhToan.maNguoiDung == user_id,
            PhuongThucThanhToan.moiTruongThanhToan == payment_env,
            PhuongThucThanhToan.tokenFingerprint == fp,
            PhuongThucThanhToan.trangThai.in_(("ACTIVE", "REVOKING")),
        )
        .with_for_update()
    ).first()
    if existing is not None:
        return existing

    ct, key_ver = encrypt_payment_token(
        raw_token,
        user_id=user_id,
        merchant_code=merchant_code,
        payment_env=payment_env,
    )
    has_default = db.scalars(
        select(PhuongThucThanhToan.maPhuongThucThanhToan)
        .where(
            PhuongThucThanhToan.maNguoiDung == user_id,
            PhuongThucThanhToan.moiTruongThanhToan == payment_env,
            PhuongThucThanhToan.laMacDinh.is_(True),
            PhuongThucThanhToan.trangThai == "ACTIVE",
        )
        .limit(1)
    ).first() is not None

    row = PhuongThucThanhToan(
        maNguoiDung=user_id,
        congThanhToan=gateway_code,
        moiTruongThanhToan=payment_env,
        maMerchant=merchant_code,
        appUserId=build_vnpay_app_user_id(user_id, payment_env),
        tokenMaHoa=ct,
        tokenFingerprint=fp,
        phienBanKhoaMaHoa=key_ver,
        soTheChe=mask_card_number(masked_card),
        maNganHang=(bank_code or "").strip().upper() or None,
        loaiThe=(card_type or "").strip() or None,
        laMacDinh=(not has_default),
        trangThai="ACTIVE",
        thoiDiemDongYLuu=ts,
        phienBanChinhSachLuu=consent_policy_version,
        ngayTao=ts,
        ngayCapNhat=ts,
    )
    db.add(row)
    db.flush()
    return row


def get_active_owned_method_for_payment(
    db: Session,
    *,
    user_id: int,
    method_id: int,
    expected_env: str,
    expected_merchant: str,
) -> tuple[PhuongThucThanhToan, str]:
    """Row-lock and strictly verify ownership, ACTIVE status, merchant, environment, and decrypt token with AAD."""
    row = db.scalars(
        select(PhuongThucThanhToan)
        .where(PhuongThucThanhToan.maPhuongThucThanhToan == method_id)
        .with_for_update()
    ).first()
    if row is None or int(row.maNguoiDung) != int(user_id):
        raise CommerceForbiddenError("Phương thức thanh toán không tồn tại hoặc không thuộc tài khoản của bạn.")
    if row.trangThai != "ACTIVE":
        raise CommerceConflictError(
            f"Phương thức thanh toán hiện không khả dụng ({row.trangThai}). Vui lòng chọn phương thức khác."
        )
    if row.moiTruongThanhToan != expected_env:
        raise CommerceForbiddenError(
            f"Không thể dùng phương thức thanh toán môi trường {row.moiTruongThanhToan} cho giao dịch {expected_env}."
        )
    if row.maMerchant != expected_merchant:
        raise CommerceForbiddenError("Phương thức thanh toán không khớp Merchant hiện tại.")
    try:
        raw_token = decrypt_payment_token(
            row.tokenMaHoa,
            user_id=user_id,
            merchant_code=expected_merchant,
            payment_env=expected_env,
        )
    except TokenCryptoError as exc:
        raise CommerceConflictError(str(exc)) from exc
    return row, raw_token
