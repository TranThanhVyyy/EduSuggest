# EDUSUGGEST – GĐ6.5F: PAYMENT_MODE ARCHITECTURE & IMPLEMENTATION REPORT

**Ngày hoàn tất:** 2026-11-27  
**Tệp trọng tâm:** [`config.py`](file:///D:/đồ án/EduSuggest/backend/config/config.py), [`payment_providers.py`](file:///D:/đồ án/EduSuggest/backend/service/payment_providers.py), [`order_payment_service.py`](file:///D:/đồ án/EduSuggest/backend/service/order_payment_service.py), [`start_production_with_vnpay_sandbox.ps1`](file:///D:/đồ án/EduSuggest/backend/scripts/start_production_with_vnpay_sandbox.ps1).

---

## 1. Kiến trúc 3 chế độ tường minh (`PAYMENT_MODE`)

| Chế độ | Hành vi | Điều kiện an toàn |
|---|---|---|
| **`DISABLED`** *(mặc định fail-closed)* | Tắt toàn bộ cổng thanh toán trực tuyến | Kể cả khi `.env` có credentials, hệ thống vẫn chặn khởi tạo thanh toán |
| **`SANDBOX`** | Kích hoạt VNPay Sandbox (`https://sandbox.vnpaytest.vn/` hoặc `https://sandbox.vnpayment.vn/`) | Trên `APP_ENV=production`, bắt buộc đồng thời `PAYMENT_MODE=SANDBOX` + `ALLOW_PRODUCTION_VNPAY_SANDBOX=True` + `VNPAY_SANDBOX_ENABLED=True` + credentials hợp lệ + host trong allowlist. `MOCK_PAYMENT_ENABLED` luôn bị khóa cứng `False` trên Production |
| **`LIVE`** | Chế độ kinh doanh tiền thật tương lai | Mặc định fail-closed chưa khả dụng; chủ động từ chối mọi Sandbox credentials và Sandbox URL |

## 2. Cô lập cấu hình & Bảo mật

- **Không sửa `.env` chính thức:** [`start_production_with_vnpay_sandbox.ps1`](file:///D:/đồ án/EduSuggest/backend/scripts/start_production_with_vnpay_sandbox.ps1) chỉ nạp đúng danh sách allowlist 6 khóa `VNPAY_*` từ `backend/.env.vnpay-staging` (đã có trong `.gitignore`), tuyệt đối không ghi đè `DATABASE_URL` Production và không in `VNPAY_HASH_SECRET` ra log.
- **Return URL Production:** `http://127.0.0.1:5173/payment/vnpay/return` (khớp Vue Router `PaymentResultView.vue`).
- **Chống open redirect & fallback sai cổng:** [`CheckoutView.vue`](file:///D:/đồ án/EduSuggest/frontend/src/views/user/CheckoutView.vue) và [`OrderDetailView.vue`](file:///D:/đồ án/EduSuggest/frontend/src/views/user/OrderDetailView.vue) luôn gọi `loadCommerceCapabilities(true)`, chỉ cho phép chuyển hướng tới host trong allowlist VNPay Sandbox và không bao giờ rơi sang `/payment/mock-sandbox`.
