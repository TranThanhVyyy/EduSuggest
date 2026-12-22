# VNPAY PAYMENT ROOT CAUSE REPORT — LỖI "CHỜ VNPAY" (P0)

**Ngày điều tra & xử lý:** 2026-12-11  
**Hệ thống:** EduSuggest-UTE (`http://localhost:5173` / `http://127.0.0.1:8000`)  
**Cổng thanh toán:** VNPAY Sandbox (`https://sandbox.vnpaytest.vn/paymentv2/vpcpay.html`)

---

## 1. Hiện tượng & Bối cảnh Tái hiện
- Khi Học viên (`linhphuong123`) tạo đơn hàng VNPAY Sandbox, hoàn tất hoặc quay trở về từ cổng VNPAY về Return URL `http://localhost:5173/payment/vnpay/return?...`, giao diện hiển thị trạng thái **"Đang xác minh thanh toán / Hệ thống đang chờ xác nhận cuối cùng từ VNPAY"** và bị treo ở `PENDING` dù đã chờ hết vòng polling (20 giây).
- Đối soát 4 đơn hàng trước đó trong `EduSuggest`:

| Mã đơn (`maDonHang`) | Mã hiển thị | Học viên | Khóa học | Số tiền | `DonHang.trangThai` | `ThanhToan.trangThai` | `daThuTien` | `hanThanhToan` (UTC) | Kết quả QueryDR trực tiếp |
|---|---|---|---|---:|---|---|---|---|---|
| `#14` | `ORD-20261211-01183FE6` | `#27` (`linhphuong123`) | `#5` | `599.000 đ` | `PENDING` | `PENDING` | `False` | `2026-12-11 09:38:17` (đã quá hạn) | `HTTP 200`, `vnp_ResponseCode=99` (chưa hoàn tất tại cổng) |
| `#15` | `ORD-20261211-C8B9D64F` | `#27` (`linhphuong123`) | `#5` | `599.000 đ` | `PENDING` | `PENDING` | `False` | `2026-12-11 09:39:23` (đã quá hạn) | `HTTP 200`, `vnp_ResponseCode=99` (chưa hoàn tất tại cổng) |
| `#16` | `ORD-20261211-2171B3C6` | `#27` (`linhphuong123`) | `#5` | `599.000 đ` | `PENDING` | `PENDING` | `False` | `2026-12-11 09:39:39` (đã quá hạn) | `HTTP 200`, `vnp_ResponseCode=99` (chưa hoàn tất tại cổng) |
| `#17` | `ORD-20261211-AF747815` | `#27` (`linhphuong123`) | `#5` | `599.000 đ` | `PENDING` | `PENDING` | `False` | `2026-12-11 09:39:51` (đã quá hạn) | `HTTP 200`, `vnp_ResponseCode=99` (chưa hoàn tất tại cổng) |

*(Cả 4 đơn đều chỉ dừng ở `"stage": "INITIATED"`, `recon_tasks=0`, `refund_ex=0`, `PhanChiaDoanhThu=0`, chưa thu tiền — không tự sửa bằng SQL.)*

---

## 2. Nguyên nhân Gốc (3 nguyên nhân đồng thời)
1. **Localhost không thể nhận VNPAY IPN từ Internet:** Backend chạy tại `http://127.0.0.1:8000`, nên máy chủ VNPAY Sandbox bên ngoài (`sandbox.vnpaytest.vn`) **không thể gọi IPN callback** vào địa chỉ loopback nội bộ.
2. **Return URL được thiết kế Read-Only nhưng chưa có bước gọi VNPAY QueryDR Server-to-Server:**
   - `GET /api/payments/vnpay/return` (`verify_vnpay_return_readonly`) tuân thủ đúng chuẩn bảo mật *không tự cấp quyền học từ query params trình duyệt*.
   - Tuy nhiên, hệ thống chưa thực hiện HTTPS POST server-to-server tới VNPAY QueryDR API (`https://sandbox.vnpaytest.vn/merchant_webapi/api/transaction`) khi IPN chưa tới, dẫn đến đơn hàng bị kẹt ở `PENDING` mãi mãi.
3. **Lệch cấu hình URL QueryDR mặc định (`sandbox.vnpayment.vn` vs `sandbox.vnpaytest.vn`):**
   - `config.py` đọc `VNPAY_QUERYDR_URL` mặc định là `sandbox.vnpayment.vn`, trong khi `.env.vnpay-staging` dùng `VNPAY_PAYMENT_URL` và `VNPAY_API_URL` trỏ về `sandbox.vnpaytest.vn`.

---

## 3. Giải pháp Đã Triển khai (Đúng Chuẩn Bảo mật VNPAY v2.1.0)
- **Không** đánh dấu `PAID` dựa trên `vnp_ResponseCode=00` ở Return URL trình duyệt.
- **Không** mở tunnel công khai cho toàn bộ Backend, **không** sửa `.env`, **không** thay đổi schema DB.
- **Đã triển khai:**
  1. `backend/service/payment_providers.py`:
     - Bổ sung `resolve_vnpay_querydr_url()` tự động khớp host VNPAY đang chạy (`VNPAY_API_URL` / suy diễn từ `VNPAY_PAYMENT_URL`, chỉ cho phép allowlist `sandbox.vnpayment.vn`, `sandbox.vnpaytest.vn`, `pay.vnpay.vn`).
     - Bổ sung `execute_vnpay_querydr(...)` gửi HTTPS POST JSON đúng chuẩn pipe-delimited HMAC-SHA512 của VNPAY v2.1.0, xác minh chữ ký phản hồi bằng `verify_vnpay_querydr_response(...)`, đối chiếu `vnp_TmnCode`, `vnp_TxnRef`, `vnp_Amount` (chia 100) và lọc bỏ `vnp_SecureHash`.
  2. `backend/service/order_payment_service.py` & `backend/api/commerce.py`:
     - Bổ sung `sync_vnpay_order_via_querydr` và endpoint `POST /api/orders/{order_id}/verify-payment` (`require_roles("USER")`, kiểm tra quyền sở hữu đơn hàng, thực thi HTTPS QueryDR ngoài DB lock).
     - Chỉ khi QueryDR trả chữ ký hợp lệ + `vnp_ResponseCode == '00'` + `vnp_TransactionStatus == '00'` mới gọi qua `_apply_verified_callback` (nguyên tử 10 bước: `ThanhToan=PAID` → `DonHang=PAID` → `DangKyKhoaHoc=ACTIVE` → `PhanChiaDoanhThu 80/5/15` → thông báo).
     - Nếu QueryDR báo thất bại (`02/04/07/09`) → cập nhật `FAILED`; nếu chưa `PAID` và quá hạn `hanThanhToan` → cập nhật `EXPIRED`, chấm dứt hoàn toàn tình trạng treo `PENDING`.
  3. `frontend/src/service/commerceApiService.js`, `PaymentResultView.vue`, `OrderDetailView.vue`:
     - Tự động gọi `POST /api/orders/{order_id}/verify-payment` khi quay về Return URL mà đơn còn `PENDING`, và bổ sung nút **"Kiểm tra lại thanh toán"** trên cả trang kết quả và trang chi tiết đơn hàng.

---

## 4. Kết quả Kiểm chứng
- **Kiểm thử tự động trên DB cô lập (`backend/tests/test_phase90_vnpay_querydr_sync.py`):** **`5/5 PASS`** (`3.35s`):
  - `test_01`: QueryDR `00/00` chữ ký hợp lệ → `PAID`, cấp `DangKyKhoaHoc ACTIVE`, ghi sổ `PhanChiaDoanhThu` đúng `399.000 đ` (idempotent khi gọi lại lần 2).
  - `test_02`: QueryDR chữ ký sai → Fail-Closed, giữ `PENDING`, không cấp quyền học.
  - `test_03`: QueryDR `02` (thất bại) → cập nhật `FAILED`.
  - `test_04`: Đơn quá hạn chưa thu tiền → cập nhật `EXPIRED`.
  - `test_05`: Học viên khác gọi `/verify-payment` → `403/404` (chặn IDOR).
- **Nghiệm thu giao dịch VNPAY Sandbox sống với tài khoản `linhphuong123`:** **CHỜ CHỦ DỰ ÁN XÁC NHẬN THANH TOÁN TRỰC TIẾP TRÊN CỔNG VNPAY SANDBOX** (không tự báo `LIVE PAYMENT PASS` trước khi có giao dịch xác nhận thật của người dùng).
