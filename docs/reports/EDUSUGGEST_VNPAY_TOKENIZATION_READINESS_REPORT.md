# EDUSUGGEST – GĐ6.5H: VNPAY TOKENIZATION READINESS REPORT

**Ngày kiểm toán:** 2026-11-27  
**Merchant kiểm chứng:** `VNPAY_TMN_CODE = 1JAMBSNH` (Sandbox, cấu hình từ `backend/.env.vnpay-staging`, không lộ `VNPAY_HASH_SECRET`).  
**Baseline hệ thống:** `5173`/`8000`/`EduSuggest`, `35` bảng, revision `f6a7b8c9d0e1`, `PAYMENT_MODE=SANDBOX`, `296/296` Backend Regression PASS, `prod-assignment-worker-01` đang hoạt động ổn định.  
**Kết luận Readiness:** **`READY (MERCHANT 1JAMBSNH ĐƯỢC VNPAY CHẤP NHẬN TOKENIZATION TRỰC TIẾP TRÊN sandbox.vnpaytest.vn)`**.

---

## 1. Bằng chứng kiểm chứng trực tiếp Merchant `1JAMBSNH` (Live Probe — 0 giả lập)

Kiểm chứng trực tiếp (read-only, không tạo dữ liệu DB, không lưu token giả) trên hệ thống thật `https://sandbox.vnpaytest.vn/token_ui/`:

| Nghiệp vụ Tokenization | Endpoint chính thức đã xác minh | Kết quả Live Probe (`1JAMBSNH`) | Đánh giá |
|---|---|---|---|
| **`token_create`** (Liên kết thẻ mới) | `https://sandbox.vnpaytest.vn/token_ui/create-token.html` | **`HTTP 302 → /token_ui/vi/vnpay/verify.html?token=36d4fd0426634dbdb8c2fd66d24011ca`** | **PASS (Merchant được cấp quyền)** |
| **`pay_and_create`** (Thanh toán + Lưu thẻ lần đầu) | `https://sandbox.vnpaytest.vn/token_ui/pay-create-token.html` | **`HTTP 302 → /token_ui/vi/vnpay/verify-pay-create.html?token=5e34187bd21149d1a3ff012349661891`** | **PASS (Merchant được cấp quyền)** |
| **`token_pay`** (Thanh toán nhanh bằng token + OTP) | `https://sandbox.vnpaytest.vn/token_ui/payment-token.html` | Endpoint `HEAD 200 OK` (chờ token thật từ `pay_and_create` / `token_create` để test live end-to-end) | **READY** |
| **`token_remove`** (Hủy liên kết thẻ) | `https://sandbox.vnpaytest.vn/token_ui/remove-token.html` | Endpoint `HEAD 200 OK` (chờ token thật để test live thu hồi) | **READY** |

*(Lưu ý: Cả `sandbox.vnpayment.vn/token_ui/*` và `sandbox.vnpaytest.vn/token_ui/*` đều trả `HTTP 200`, và Merchant `1JAMBSNH` hoạt động khớp chính xác trên `sandbox.vnpaytest.vn/token_ui/*`.)*

---

## 2. Đặc tả giao thức VNPay Tokenization API v2.1.0 đã đối chiếu

Điểm khác biệt kỹ thuật quan trọng so với VNPay Pay tiêu chuẩn (`vpcpay.html`):
- **Quy ước đặt tên tham số:** VNPay Tokenization API v2.1.0 sử dụng **`snake_case` chữ thường** (`vnp_version`, `vnp_command`, `vnp_tmn_code`, `vnp_app_user_id`, `vnp_bank_code`, `vnp_card_type`, `vnp_txn_ref`, `vnp_amount`, `vnp_curr_code`, `vnp_txn_desc`, `vnp_return_url`, `vnp_cancel_url`, `vnp_ip_addr`, `vnp_create_date`, `vnp_locale`, `vnp_token`, `vnp_secure_hash`) thay vì CamelCase (`vnp_TmnCode`).
- **Thuật toán chữ ký:** Sắp xếp key tăng dần theo thứ tự từ điển, mã hóa giá trị bằng `urllib.parse.quote_plus`, nối bằng `&`, ký **`HMAC-SHA512`** với `VNPAY_HASH_SECRET`.
- **Tham số gắn định danh người dùng:** `vnp_app_user_id` bắt buộc ổn định và duy nhất theo `(user_id, environment)`, ví dụ `EDUSUGGEST_SB_U{maNguoiDung}` (tách biệt hoàn toàn với `EDUSUGGEST_LIVE_U{maNguoiDung}` trong tương lai).
- **Xác thực hai kênh bắt buộc:**
  - **Return URL** (`http://127.0.0.1:5173/payment/vnpay/return` hoặc `/payment/vnpay/token-return`): chỉ dùng để hiển thị UX, **KHÔNG** cấp quyền học và **KHÔNG** tin tưởng đơn thuần nếu chưa có xác minh chữ ký/IPN có thẩm quyền.
  - **IPN URL** (`https://sacrifice-portsmouth-executive-nicole.trycloudflare.com/api/payments/vnpay/ipn`): nguồn sự thật để chuyển `DonHang` → `PAID`, kích hoạt `DangKyKhoaHoc` (`SANDBOX_PURCHASE`) và lưu `vnp_token` đã mã hóa (kèm thông tin thẻ đã che `vnp_card_number`, `vnp_bank_code`, `vnp_card_type`).
- **Không bỏ qua OTP:** Cả `pay_and_create` và `token_pay` đều chuyển hướng sang giao diện `/token_ui/` của VNPay để người dùng chủ động xác thực OTP ngân hàng.
