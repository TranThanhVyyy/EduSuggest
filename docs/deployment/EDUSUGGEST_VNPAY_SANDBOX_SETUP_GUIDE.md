# HƯỚNG DẪN CẤU HÌNH VNPAY SANDBOX CHO EDUSUGGEST

Tài liệu này hướng dẫn từng bước cách đăng ký tài khoản **VNPay Sandbox** và cấu hình vào môi trường **Staging / Demo bảo vệ đồ án** của EduSuggest một cách an toàn, không rò rỉ khóa bí mật và không ảnh hưởng hệ thống Production.

---

## 1. Đăng ký tài khoản VNPay Sandbox (Miễn phí)

1. Truy cập trang đăng ký Sandbox chính thức của VNPay: `https://sandbox.vnpayment.vn/devreg/`
2. Điền thông tin cá nhân/nhóm đồ án và email nhận thông tin kết nối.
3. Mở email từ VNPay để nhận 2 thông số quan trọng:
   - **`vnp_TmnCode`** (Mã Terminal Website — thường gồm 8 ký tự chữ/số)
   - **`vnp_HashSecret`** (Chuỗi bí mật ký HMAC-SHA512)
4. **Nguyên tắc bảo mật tuyệt đối:**
   - **KHÔNG** gửi `VNPAY_HASH_SECRET` vào cửa sổ chat, báo cáo, ảnh chụp màn hình hoặc commit lên Git.
   - Chỉ tự nhập trực tiếp vào tệp `.env` cục bộ của môi trường Staging/Demo.

---

## 2. Cấu hình Public HTTPS cho VNPay IPN (Chỉ bật khi cần test IPN thật)

Máy chủ VNPay trên Internet không thể gọi vào `http://127.0.0.1:8003`. Để nhận IPN thật từ VNPay Sandbox:
1. Chuẩn bị một URL HTTPS công khai trỏ về Staging Backend (ví dụ qua domain staging HTTPS hoặc tunnel có kiểm soát như Cloudflare Tunnel / ngrok khi bạn chủ động mở phiên test).
2. Đường dẫn IPN chuẩn của EduSuggest là:
   ```text
   https://<domain-staging-cua-ban>/api/payments/vnpay/ipn
   ```
3. Đăng nhập cổng quản trị VNPay Merchant Sandbox (`https://sandbox.vnpayment.vn/merchantv2/`) và khai báo URL IPN trên (hoặc sử dụng đúng URL khi test).

---

## 3. Các biến môi trường cần điền vào Staging `.env` (KHÔNG điền vào Production `.env`)

> **Lưu ý:** `backend/service/payment_providers.py` chủ động chặn VNPay Sandbox nếu `APP_ENV=production`. Luôn chạy VNPay Sandbox trên môi trường `APP_ENV=development` hoặc `APP_ENV=staging` với database tách biệt (ví dụ `EduSuggest_phase4_test`).

```dotenv
# Môi trường Staging/Demo Sandbox (KHÔNG dùng APP_ENV=production)
APP_ENV=development
FRONTEND_URL=http://127.0.0.1:5176
BACKEND_URL=http://127.0.0.1:8003

# Bật VNPay Sandbox, tắt Mock Payment khi test luồng VNPay thật
COMMERCE_ENROLLMENT_GATE_ENABLED=True
MOCK_PAYMENT_ENABLED=False
VNPAY_SANDBOX_ENABLED=True
FINANCIAL_INTEGRITY_WORKFLOW_ENABLED=True

# Thông số do VNPay cấp (tự điền cục bộ, không chia sẻ)
VNPAY_TMN_CODE=<MA_TMN_CODE_CUA_BAN>
VNPAY_HASH_SECRET=<CHUOI_HASH_SECRET_CUA_BAN>

# Endpoint VNPay Sandbox v2.1.0 (mặc định đã khớp)
VNPAY_PAYMENT_URL=https://sandbox.vnpayment.vn/paymentv2/vpcpay.html
VNPAY_API_URL=https://sandbox.vnpayment.vn/merchant_webapi/api/transaction

# Callback URLs
VNPAY_RETURN_URL=http://127.0.0.1:5176/payment/vnpay/return
VNPAY_IPN_URL=https://<domain-staging-cua-ban>/api/payments/vnpay/ipn
```

---

## 4. Thẻ test chính thức của VNPay Sandbox

Khi chuyển hướng sang cổng `sandbox.vnpayment.vn`, chọn **Ngân hàng NCB** và dùng thông tin thẻ test công khai của VNPay:
- **Số thẻ:** `9704198526191432198`
- **Tên chủ thẻ:** `NGUYEN VAN A`
- **Ngày phát hành:** `07/15`
- **Mật khẩu OTP:** `123456`

---

## 5. Checklist nghiệm thu Live Sandbox sau khi cấu hình

1. Kiểm tra `GET http://127.0.0.1:8003/api/commerce/capabilities` trả `vnpaySandboxEnabled: true`.
2. Đăng nhập tài khoản học viên Staging → chọn khóa có phí → **Mua ngay** → chọn **VNPay Sandbox** → chuyển hướng sang `sandbox.vnpayment.vn`.
3. Nhập thẻ test NCB + OTP `123456` → quay về `/payment/vnpay/return`.
4. Xác nhận server nhận `GET /api/payments/vnpay/ipn` trả `{"RspCode": "00", "Message": "Confirm Success"}`.
5. Kiểm tra `/orders` hiển thị `PAID`, học viên vào học được ngay bài giảng (`DangKyHoc ACTIVE`), `/admin/commerce` và `/provider/sales` cập nhật đúng doanh thu.
6. Kiểm tra kịch bản hủy thanh toán (`vnp_ResponseCode=24`) → đơn không chuyển `PAID` và không cấp quyền học.
