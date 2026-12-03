# EDUSUGGEST – HƯỚNG DẪN CHUYỂN ĐỔI SANG VNPAY LIVE (KINH DOANH THẬT)

Tài liệu này mô tả quy trình chuyển đổi có kiểm soát từ `PAYMENT_MODE=SANDBOX` sang `PAYMENT_MODE=LIVE` trên cùng hệ thống EduSuggest và database `EduSuggest` mà **không cần xây dựng lại Marketplace hay reset database**.

---

## 1. Điều kiện tiên quyết bắt buộc trước khi bật `PAYMENT_MODE=LIVE`

1. **Hợp đồng Merchant VNPay Production chính thức:** Nhận `VNPAY_LIVE_TMN_CODE`, `VNPAY_LIVE_HASH_SECRET`, endpoint `https://pay.vnpay.vn/vpcpay.html` và API `https://pay.vnpay.vn/merchant_webapi/api/transaction`. Tuyệt đối không dùng credential Sandbox cho `LIVE`.
2. **Hạ tầng tên miền Public HTTPS chính thức** (TLS 1.2/1.3, không dùng Quick Tunnel) cho cả Website, Return URL và IPN URL.
3. **Cài đặt `VNPayLivePaymentProvider`** (`gateway_code="VNPAY_LIVE"`, `moiTruongThanhToan="LIVE"`) tách biệt khỏi `VNPaySandboxPaymentProvider`.
4. **Nâng cấp Safety Guard cho `run_payment_reconciliation_worker.py`** (`--allow-production-database`, tương tự Assignment Worker) và bật giám sát cảnh báo `DEAD_LETTER` / `UNKNOWN` / `EXCESS_PAYMENT`.

---

## 2. Quy trình cắt chuyển (Cutover Checklist)

1. Đặt `PAYMENT_MODE=DISABLED` để ngừng phát sinh đơn hàng Sandbox mới.
2. Chờ hết hạn (`15 phút`) hoặc đối soát hoàn tất toàn bộ đơn `DonHang` có `moiTruongThanhToan='SANDBOX'` và `trangThai='PENDING'`.
3. Backup toàn bộ database `EduSuggest` (`pg_dump -Fc`) + xác minh SHA-256 & restore.
4. Giữ nguyên 100% dữ liệu lịch sử Sandbox (`DonHang`, `ThanhToan`, `HoanTienNgoaiLe`, `SuKienThanhToan`) để kiểm toán — doanh thu thật (`LIVE`) được lọc độc lập qua `moiTruongThanhToan='LIVE'`.
5. Nhờ schema `f6a7b8c9d0e1`:
   - `150 LEGACY ACTIVE` được bảo toàn nguyên vẹn (`moiTruongThanhToan IS NULL`).
   - Người học đã từng mua thử bằng Sandbox (`nguonCapQuyen='SANDBOX_PURCHASE'`) **không bị chặn** khi mua bằng tiền thật ở chế độ `LIVE` và sẽ được nâng cấp sang `nguonCapQuyen='PURCHASE'`, `moiTruongThanhToan='LIVE'` mà không mất tiến độ học tập.
6. Nạp cấu hình Live từ Secret Manager, đặt `PAYMENT_MODE=LIVE`, `ALLOW_PRODUCTION_VNPAY_SANDBOX=False`, `VNPAY_SANDBOX_ENABLED=False`, khởi động lại Backend và nghiệm thu 1 giao dịch thật giá trị nhỏ + đối soát sao kê VNPay.
