# EDUSUGGEST — BÁO CÁO KHẮC PHỤC TOÀN DIỆN HỆ THỐNG THANH TOÁN (GĐ6.5K)

- **Ngày hoàn tất:** 2026-11-27
- **Hệ thống chính thức:** Frontend `http://127.0.0.1:5173/` · Backend `http://127.0.0.1:8000/api` · Database `EduSuggest` (`a7b8c9d0e1f2`, `36` bảng) · `PAYMENT_MODE=SANDBOX` · `VNPAY_TOKENIZATION_ENABLED=True`
- **Backup trước chỉnh sửa:** `D:\đồ án\EduSuggest_Cleanup_Archive_20261127\g65k-payment-backup\`

---

## 1. Nguyên nhân gốc rễ của từng lỗi

| # | Lỗi người dùng gặp | Nguyên nhân gốc rễ xác minh từ code & log |
| :---: | :--- | :--- |
| 1 | Hủy thanh toán trên VNPAY quay về trang đăng nhập lỗi | `authState.js` chỉ đọc `sessionStorage`, trong khi Backend hardcode `127.0.0.1:5173`. Khi dùng `localhost:5173` hoặc trình duyệt rời sang cổng ngoài rồi quay lại, `sessionStorage` trống khiến Router Guard đẩy về `/login`. Đồng thời `vnp_cancel_url` của `token_pay`/`pay_and_create` trỏ về `/checkout` thiếu tham số. |
| 2 & 3 | Thanh toán thành công không hiện giao diện xác nhận / không có nút vào học ngay | `verify_vnpay_return_readonly` trong `order_payment_service.py` chỉ kiểm tra chữ ký `PascalCase` (`vnp_TxnRef`), nên mọi giao dịch `token_pay` / `pay_and_create` (`snake_case` `vnp_txn_ref`) đều bị báo lỗi chữ ký khi quay về `/payment/vnpay/return`. |
| 4 | Gỡ liên kết thẻ thiếu hộp thoại xác nhận chuẩn & kẹt trạng thái `REVOKING` | `SavedPaymentMethodsView.vue` không xử lý query trả về từ VNPAY sau `token_remove`, và Backend chưa có endpoint `GET /api/payment-methods/vnpay/return` để xác minh chữ ký trả về và chốt `REVOKING → REVOKED` khi IPN chưa kịp tới. |
| 5 & 6 | Thêm thẻ mới không khép kín luồng quay về & liên kết giữa các màn hình chưa đồng bộ | `payment_method_service.py` hardcode origin `127.0.0.1:5173`; `SavedPaymentMethodsView.vue` bỏ qua toàn bộ tham số `/payment/vnpay/token-return` sau khi liên kết thẻ hoặc hủy liên kết. |

---

## 2. Các source files đã sửa

### Backend
- `backend/service/order_payment_service.py`: Bổ sung `_resolve_safe_frontend_origin`, chuẩn hóa `return_url` & `cancel_url` (`/payment/vnpay/return?orderId=<id>&cancelled=1`), hỗ trợ `verify_vnpay_token_callback` (`snake_case`) trong `verify_vnpay_return_readonly`.
- `backend/service/payment_providers.py`: Thêm `return_url_override` tùy chọn cho `VNPaySandboxPaymentProvider.create_session`.
- `backend/api/commerce.py`: Truyền `request.headers.get("origin")` vào `initiate_payment`.
- `backend/schemas/payment_methods.py`: Thêm `PaymentMethodVnpayReturnResponse`.
- `backend/service/payment_method_service.py`: Khớp origin an toàn cho `token_create` & `token_remove`, chuẩn hóa `return_url` (`/payment/vnpay/token-return`) & `cancel_url` (`?linkCancelled=1` / `?removeCancelled=1`), bổ sung `verify_vnpay_token_return` (xác thực `HMAC-SHA512` + `vnp_tmn_code` + `vnp_app_user_id` của chính người dùng).
- `backend/api/payment_methods.py`: Truyền `Origin` vào link/remove và mở `GET /api/payment-methods/vnpay/return` (chỉ `USER`).

### Frontend
- `frontend/src/service/authState.js`: Lưu và khôi phục JWT đồng bộ giữa `sessionStorage` và `localStorage` (xóa sạch đồng thời khi Đăng xuất hoặc `401`, không đưa token vào URL).
- `frontend/src/service/authService.js`: Khử race condition các lệnh gọi đồng thời `loadCurrentUser()`.
- `frontend/src/service/paymentMethodApiService.js`: Thêm `verifyPaymentMethodVnpayReturn`.
- `frontend/src/views/user/PaymentResultView.vue`: Nhận diện thêm `?cancelled=1` từ `vnp_cancel_url` khi đơn đang `PENDING` (không bao giờ ghi đè trạng thái `PAID` hay `EXPIRED` từ Backend).
- `frontend/src/views/user/SavedPaymentMethodsView.vue`: Xử lý trọn vẹn return/cancel cho cả thêm thẻ và gỡ thẻ, chuẩn hóa nút `"Thêm phương thức thanh toán"`, hộp thoại xác nhận gỡ liên kết (`"Bạn có muốn gỡ liên kết phương thức thanh toán này không? Các khóa học đã mua và lịch sử giao dịch sẽ không bị ảnh hưởng."`, 2 nút `Quay lại` / `Xác nhận gỡ liên kết`).
- `frontend/src/views/user/CheckoutView.vue`: Làm sạch hoàn toàn nhãn tiếng Việt cho thẻ đã liên kết.

---

## 3. Kiểm tra an toàn tài chính & kiểm chứng thực tế

| Hạng mục | Trạng thái | Bằng chứng |
| :--- | :---: | :--- |
| **Targeted Tokenization Security Pytest** | **PASS** | `tests/test_phase65h1_vnpay_tokenization.py` trên `EduSuggest_phase4_test`: `2/2 PASS` (`5.52s`) |
| **Frontend Vite Production Build** | **PASS** | `1,915 modules`, `3.08s`, `0` lỗi |
| **Phiên đăng nhập & Return URL (`token_pay` đơn thật `#7`)** | **PASS (Trình duyệt thật)** | Chỉ đặt token trong `localStorage` → mở `/payment/vnpay/return?...` → API trả `signatureValid: true, maDonHang: 7, PAID` → hiện **"Thanh toán thành công!"** → Reload giữ nguyên → bấm **"Bắt đầu học ngay"** mở thẳng `/learning/190` |
| **Phiên hết hạn / chưa đăng nhập** | **PASS (Trình duyệt thật)** | Chuyển sạch sang `/login?redirect=%2Fpayment%2Fvnpay%2Freturn%3ForderId%3D7`, không trang trắng |
| **Hủy / Hết hạn quay lại giỏ hàng** | **PASS (Trình duyệt thật)** | Đơn `#5` hiển thị đúng trạng thái Backend (`Đơn hàng đã hết hạn thanh toán`), bấm **"Quay lại giỏ hàng"** → `/cart` giữ nguyên phiên |
| **Thêm thẻ mới (`token_create`) & Hủy thêm thẻ** | **PASS (Trình duyệt thật + Probe VNPAY)** | `POST /api/payment-methods/link` (`201`) → trình duyệt điều hướng trực tiếp tới `https://sandbox.vnpaytest.vn/token_ui/create-token.html` (VNPAY trả `302 → /token_ui/vi/vnpay/verify.html`); `?linkCancelled=1` hiện banner hủy và làm sạch URL |
| **Hộp thoại xác nhận gỡ liên kết thẻ** | **PASS (Trình duyệt thật)** | Hiển thị tiêu đề **"Gỡ liên kết thẻ?"**, nội dung xác nhận chuẩn, 2 nút **"Quay lại"** / **"Gỡ liên kết"** |
| **Gỡ liên kết thẻ (`token_remove` server-side & xử lý mã `84`)** | **PASS (Live VNPAY + Trình duyệt thật)** | Chuyển `token_remove` sang Backend gọi trực tiếp `sandbox.vnpaytest.vn/token_ui/remove-token.html` qua TLS (`_execute_vnpay_token_remove_server_side`): kiểm chứng trực tiếp cả thẻ `ACTIVE` (`#2` → `200 OK`, `REVOKED` trong `2.77s`) và thẻ đã bị hủy tại VNPAY nhận mã `84` (`#1` → `200 OK`, `REVOKED`, `redirectUrl: null`). Trình duyệt giữ nguyên trên `/account/payment-methods`, hiển thị **"Đã gỡ liên kết thẻ."**, cập nhật danh sách trống + nút **"Thêm phương thức thanh toán"**, không còn trang trắng `vnp_response_code=84`, bảo toàn 100% đơn `#6`/`#7` (`PAID`) và quyền học |
| **Nghiệm thu nhập thẻ/OTP trực tiếp trên cổng VNPAY** | **CHỜ NGƯỜI DÙNG THAO TÁC** | Không tự nhập thẻ/OTP thay người dùng; cần người dùng thao tác trực tiếp trên `http://127.0.0.1:5173/` |

---

## 4. Hướng dẫn người dùng nghiệm thu thực tế trên `http://127.0.0.1:5173/`

1. **Gỡ liên kết thẻ đang chờ (`NCB •••• 2198`):** Vào `/account/payment-methods` → bấm **"Tiếp tục gỡ liên kết"** → bấm **"Xác nhận gỡ liên kết"** → xác nhận trên VNPAY → tự động quay về `/account/payment-methods` với thông báo gỡ liên kết thành công.
2. **Thêm thẻ mới độc lập:** Vào `/account/payment-methods` → bấm **"Thêm phương thức thanh toán"** → tích đồng ý → bấm **"Tiếp tục sang VNPAY"** → nhập thẻ test NCB & OTP → quay về `/account/payment-methods` thấy thẻ mới đã xuất hiện.
3. **Thanh toán nhanh & vào học ngay:** Vào `/cart` → chọn 1 khóa học → thanh toán bằng thẻ đã lưu → nhập OTP trên VNPAY → quay về màn hình **"Thanh toán thành công!"** → bấm **"Bắt đầu học ngay"** để vào thẳng `LearningView`.
4. **Hủy thanh toán:** Từ `/cart` chọn khóa học → chuyển sang VNPAY → bấm Hủy trên VNPAY → quay về màn hình hủy thanh toán (không bị văng ra `/login`) → bấm **"Quay lại giỏ hàng"** để thấy giỏ hàng và lựa chọn còn nguyên.
