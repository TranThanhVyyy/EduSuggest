# EDUSUGGEST – GĐ6.5: VNPAY CONFIGURATION & PROTOCOL READINESS REPORT

**Ngày kiểm toán:** 2026-11-27  
**Môi trường kiểm toán:** Production `EduSuggest` (`127.0.0.1:5173` / `127.0.0.1:8000`) — **100% READ ONLY**; Staging Marketplace (`127.0.0.1:5176` / `127.0.0.1:8003`, DB `EduSuggest_phase4_test`).  
**Kết luận phân loại:**
- **VNPay API v2.1.0 Protocol Compliance (Codebase):** **PASS** (`100%` khớp tài liệu chính thức VNPay Sandbox v2.1.0)
- **VNPay Sandbox Configuration Readiness (`.env`):** **BLOCKED (Chưa cấu hình thông tin Merchant Sandbox & Public HTTPS IPN URL)**

---

## 1. Kiểm tra trạng thái cấu hình hiện tại (Secrets Masked — 0 rò rỉ)

Kết quả đọc `backend/config/config.py` (không xuất bất kỳ giá trị bí mật nào):

| Biến cấu hình | Trạng thái hiện tại | Yêu cầu để chạy Live VNPay Sandbox | Đánh giá |
|---|---|---|---|
| `APP_ENV` (Production `8000`) | `production` | Bắt buộc `development` / `staging` trên môi trường Sandbox (`payment_providers.py` chủ động chặn Sandbox trên `production`) | **PASS (An toàn)** |
| `VNPAY_SANDBOX_ENABLED` | `False` | `True` (chỉ trên môi trường Staging/Demo Sandbox) | **OFF (Đúng baseline)** |
| `VNPAY_TMN_CODE` | `None` (chưa cấu hình) | Mã Terminal Sandbox do VNPay cấp (ví dụ 8 ký tự) | **MISSING (BLOCKED)** |
| `VNPAY_HASH_SECRET` | `configured=False` (`length=0`) | Khóa bí mật HMAC-SHA512 do VNPay cấp (chỉ lưu trong `.env` cục bộ, không đưa vào Git/chat) | **MISSING (BLOCKED)** |
| `VNPAY_PAYMENT_URL` | `https://sandbox.vnpayment.vn/paymentv2/vpcpay.html` | Endpoint VNPay Sandbox v2.1.0 | **PASS** |
| `VNPAY_API_URL` | `https://sandbox.vnpayment.vn/merchant_webapi/api/transaction` | Endpoint QueryDR & Refund v2.1.0 | **PASS** |
| `VNPAY_RETURN_URL` | `None` (fallback `FRONTEND_URL + /payment/vnpay/return`) | URL trình duyệt quay về Frontend (ví dụ `http://127.0.0.1:5176/payment/vnpay/return` hoặc HTTPS staging) | **CHƯA KHAI BÁO TƯỜNG MINH** |
| `VNPAY_IPN_URL` | `None` | URL **Public HTTPS** mà máy chủ VNPay gọi về `GET /api/payments/vnpay/ipn` (localhost không thể nhận IPN từ Internet) | **MISSING (BLOCKED)** |
| `MOCK_PAYMENT_ENABLED` (Prod `8000`) | `False` | Luôn `False` trên Production | **PASS (An toàn)** |
| `COMMERCE_ENROLLMENT_GATE_ENABLED` (Prod `8000`) | `True` | Luôn `True` (đóng COM-01) | **PASS** |
| `PAYMENT_RECONCILIATION_WORKER_ENABLED` (Prod `8000`) | `False` | Luôn `False` khi chưa kích hoạt cổng thanh toán Production | **PASS (An toàn)** |

---

## 2. Đối chiếu mã nguồn `payment_providers.py` với tài liệu chính thức VNPay API v2.1.0

Đối chiếu từng tham số trong [`backend/service/payment_providers.py`](file:///D:/đồ án/EduSuggest/backend/service/payment_providers.py) với đặc tả chính thức VNPay (`sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html` và `truy-van-hoan-tien/querydr&refund.html`):

| Hạng mục đặc tả VNPay v2.1.0 | Cài đặt trong EduSuggest (`payment_providers.py`) | Kết quả |
|---|---|---|
| `vnp_Version` | `"2.1.0"` | **PASS** |
| `vnp_Command` (Pay) | `"pay"` | **PASS** |
| Payment Gateway URL | `https://sandbox.vnpayment.vn/paymentv2/vpcpay.html` | **PASS** |
| Merchant Transaction API URL | `https://sandbox.vnpayment.vn/merchant_webapi/api/transaction` | **PASS** |
| Ký chữ ký URL Pay / Return / IPN | Sắp xếp key tăng dần, mã hóa URL `urllib.parse.quote_plus`, nối `k=v&...`, ký `HMAC-SHA512` (hex lowercase), so sánh hằng thời gian `hmac.compare_digest` | **PASS** |
| Quy đổi số tiền | `int(Decimal(amount) * 100)` (VND × 100, không sai số dấu phẩy động) | **PASS** |
| Múi giờ & định dạng thời gian | `ZoneInfo("Asia/Ho_Chi_Minh")` (`GMT+7`), `YYYYMMDDHHmmss` (`vnp_CreateDate`, `vnp_ExpireDate`) | **PASS** |
| Điều kiện xác nhận giao dịch thành công (`HARDEN-01`) | Yêu cầu đồng thời **CẢ HAI**: `vnp_ResponseCode == "00"` **VÀ** `vnp_TransactionStatus == "00"`, chữ ký hợp lệ, đúng `vnp_TmnCode`, đúng `vnp_TxnRef` và đúng `vnp_Amount` | **PASS** |
| Chuỗi ký QueryDR (`vnp_Command=querydr`) | Pipe-delimited `vnp_RequestId\|vnp_Version\|vnp_Command\|vnp_TmnCode\|vnp_TxnRef\|vnp_TransactionDate\|vnp_CreateDate\|vnp_IpAddr\|vnp_OrderInfo` + `HMAC-SHA512` | **PASS** |
| Chuỗi ký Refund (`vnp_Command=refund`) | Pipe-delimited `vnp_RequestId\|vnp_Version\|vnp_Command\|vnp_TmnCode\|vnp_TransactionType\|vnp_TxnRef\|vnp_Amount\|vnp_TransactionNo\|vnp_TransactionDate\|vnp_CreateBy\|vnp_CreateDate\|vnp_IpAddr\|vnp_OrderInfo` + `HMAC-SHA512` | **PASS** |
| Phản hồi chuẩn IPN (`RspCode`) | Trả JSON `{"RspCode": "00"|"01"|"02"|"04"|"97"|"99", "Message": "..."}` đúng đặc tả VNPay | **PASS** |
| Chống bật Sandbox trên Production | `VNPaySandboxProvider` chủ động từ chối khởi tạo nếu `APP_ENV == "production"` | **PASS** |

---

## 3. Ranh giới an toàn và bảo mật trong GĐ6.5

- **Không bịa credentials:** Không tự sinh `VNPAY_TMN_CODE` hay `VNPAY_HASH_SECRET` giả để ghi vào `.env`.
- **Không tự mở Public Tunnel:** Không tự chạy ngrok / Cloudflare Tunnel khi chưa có phê duyệt của chủ dự án.
- **Không chạm Production `EduSuggest`:** Toàn bộ Feature Flags trên `http://127.0.0.1:8000/api/commerce/capabilities` giữ nguyên (`mockPaymentEnabled: false`, `vnpaySandboxEnabled: false`, `enrollmentGateEnabled: true`), và Production Assignment Worker `prod-assignment-worker-01` (`PID 32604`) hoạt động bình thường không bị gián đoạn.
