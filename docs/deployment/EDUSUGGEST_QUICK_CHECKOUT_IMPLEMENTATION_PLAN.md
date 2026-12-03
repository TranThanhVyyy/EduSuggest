# EDUSUGGEST – GĐ6.5H: QUICK CHECKOUT IMPLEMENTATION PLAN (CHỜ PHÊ DUYỆT)

**Mục tiêu:** Triển khai trọn vẹn VNPay Tokenization (`token_create`, `pay_and_create`, `token_pay`, `token_remove`), quản lý phương thức thanh toán đã lưu và Quick Checkout có xác nhận + OTP trên EduSuggest mà không gián đoạn Marketplace hay Automatic Assignment Worker.

---

## 1. Lộ trình triển khai theo 5 giai đoạn an toàn

### Giai đoạn 1 — Migration & Crypto Layer (`a7b8c9d0e1f2`)
- Tạo migration Alembic `a7b8c9d0e1f2_saved_payment_methods_tokenization.py` (kế thừa `f6a7b8c9d0e1`).
- Bổ sung `backend/service/token_crypto.py` (AES-256-GCM + HMAC-SHA256 fingerprint, khóa từ env riêng `PAYMENT_TOKEN_ENCRYPTION_KEY`, không ghi vào `.env` chính thức).
- Cập nhật `models/entities.py`, `config/schema_guard.py`, `scripts/run_assignment_worker.py`.
- Chạy Migration Rehearsal trên DB độc lập (`upgrade → downgrade → reupgrade`).

### Giai đoạn 2 — VNPay Tokenization Provider & Backend APIs
- Mở rộng `backend/service/payment_providers.py` với `VNPayTokenizationService`:
  - `build_token_create_url(...)` → `https://sandbox.vnpaytest.vn/token_ui/create-token.html`
  - `build_pay_and_create_url(...)` → `https://sandbox.vnpaytest.vn/token_ui/pay-create-token.html`
  - `build_token_pay_url(...)` → `https://sandbox.vnpaytest.vn/token_ui/payment-token.html`
  - `build_token_remove_url(...)` → `https://sandbox.vnpaytest.vn/token_ui/remove-token.html`
  - `verify_token_callback(...)` (xác minh `vnp_secure_hash` HMAC-SHA512 cho `snake_case` payload).
- Tạo router `backend/api/payment_methods.py` (chỉ role `USER`, kiểm tra ownership nghiêm ngặt):
  - `GET /api/payment-methods` (chỉ trả thẻ của user trong `PAYMENT_MODE` hiện tại, đã che số thẻ)
  - `POST /api/payment-methods/link` (`token_create`, yêu cầu `consentSaveMethod=true`)
  - `PATCH /api/payment-methods/{id}/default`
  - `DELETE /api/payment-methods/{id}` (`REVOKING` → `token_remove`, không xóa lịch sử đơn hàng)
- Mở rộng `POST /api/orders/{id}/payments`: hỗ trợ `savePaymentMethod: bool = False`, `paymentMethodId: int | None = None`, `orderConsentConfirmed: bool = True`, ghi `PAYMENT_CONSENT_CONFIRMED` vào `SuKienThanhToan`.
- Cập nhật `GET /api/payments/vnpay/ipn`: xử lý đồng thời IPN của `pay`, `pay_and_create`, `token_pay`, `token_create`, `token_remove` (nếu `pay_and_create` trả thanh toán thành công nhưng lưu token lỗi → vẫn cấp quyền học hợp lệ!).

### Giai đoạn 3 — Frontend UI/UX (`CheckoutView`, `UserPaymentMethodsView`, `PaymentResultView`)
- `CheckoutView.vue`: checkbox mặc định tắt *"Lưu phương thức thanh toán cho lần mua sau"*, danh sách phương thức đã lưu (`NCB •••• 2198`, badge `Mặc định`, tùy chọn *"Sử dụng phương thức thanh toán khác"*), banner Sandbox rõ ràng.
- `UserPaymentMethodsView.vue` (`/account/payment-methods`): xem, liên kết mới, đặt mặc định, hủy liên kết (kèm xử lý trạng thái `REVOKING` / `UNAVAILABLE`).
- `PaymentResultView.vue`: hiển thị rõ trạng thái lưu thẻ (đã lưu thành công / thanh toán thành công nhưng chưa lưu được thẻ).

### Giai đoạn 4 — Acceptance Tests & Full Regression (`100% PASS`)
- Bổ sung bộ test `backend/tests/test_phase65h_vnpay_tokenization.py` kiểm thử đủ 18 kịch bản Mục 11 (lần đầu không lưu, lần đầu có lưu, lần hai dùng token, hủy giao dịch, OTP fail, token hết hạn/thu hồi, IDOR dùng thẻ user khác, Sandbox/Live isolation, đổi giá 409, duplicate request/IPN, chữ ký sai, refund & reconciliation, persistence sau restart).
- Chạy Full Backend Regression (`296 + new tests` 100% PASS) + Frontend Vite Build PASS + Playwright E2E.

### Giai đoạn 5 — Controlled Production Deployment & Live Sandbox Verification (`5173`/`8000`)
- Backup `EduSuggest` + restore verify → migrate `a7b8c9d0e1f2` → khởi động lại `8000` & `prod-assignment-worker-01` → nghiệm thu Live VNPay Sandbox `pay_and_create` (lần 1 nhập thẻ NCB) → `token_pay` (lần 2 chỉ chọn `NCB •••• 2198` + OTP) → `token_remove`.
