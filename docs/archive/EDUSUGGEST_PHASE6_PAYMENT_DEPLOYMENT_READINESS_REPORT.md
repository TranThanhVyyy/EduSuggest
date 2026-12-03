# EDUSUGGEST – GĐ6.5: PAYMENT DEPLOYMENT READINESS REPORT

**Ngày lập báo cáo:** 2026-11-27  
**Mục đích:** Tách bạch rõ ràng mức độ sẵn sàng giữa **(A) Môi trường Sandbox Demo phục vụ bảo vệ đồ án** và **(B) Môi trường Production Thanh toán thực tế** (KHÔNG triển khai trong GĐ6.5).

---

## 1. Phương án A — Môi trường Sandbox Demo (Phục vụ bảo vệ đồ án)

| Tiêu chí | Hiện trạng | Hành động cần thiết để chạy Demo |
|---|---|---|
| **Hạ tầng Staging cô lập** | **SẴN SÀNG** (`5176`/`8003`, DB `EduSuggest_phase4_test`) | Đã hoạt động ổn định, không đụng Production `5173`/`8000` |
| **Chế độ Demo 1: Mock Payment Offline** | **SẴN SÀNG NGAY** (`MOCK_PAYMENT_ENABLED=True` trên `8003`) | Có thể demo ngay toàn bộ luồng Wishlist → Cart → Checkout → Mock Pay → Enrollment → Admin Commerce → Provider Sales → Exception Refund không cần Internet |
| **Chế độ Demo 2: Live VNPay Sandbox** | **CHỜ CẤU HÌNH CREDENTIALS** | Chủ dự án đăng ký `sandbox.vnpayment.vn/devreg/`, điền `VNPAY_TMN_CODE`, `VNPAY_HASH_SECRET`, mở HTTPS tunnel cho `VNPAY_IPN_URL` khi demo |
| **An toàn dữ liệu Production** | **BẢO ĐẢM 100%** | Production `EduSuggest` vẫn giữ `mockPaymentEnabled=false`, `vnpaySandboxEnabled=false`, `enrollmentGateEnabled=true` |

---

## 2. Phương án B — Thanh toán Production thực tế (KHÔNG triển khai trong GĐ6.5)

Để đưa thanh toán tiền thật lên Production trong tương lai (sau đồ án), bắt buộc phải hoàn tất thêm **7 điều kiện tiên quyết** ngoài phạm vi GĐ6.5:

1. **Hợp đồng Merchant VNPay Production** (pháp nhân doanh nghiệp/hộ kinh doanh, mã `TMN_CODE` & `HASH_SECRET` môi trường live `pay.vnpay.vn`, quy trình kiểm duyệt đối tác VNPay).
2. **Triển khai Backend/Frontend trên máy chủ Public HTTPS chính thức** (TLS 1.2/1.3, tên miền thật, chứng chỉ SSL hợp lệ, IP allowlist cho endpoint IPN).
3. **Bổ sung `VNPayProductionProvider`** tách biệt hoàn toàn khỏi `VNPaySandboxProvider` (không tái sử dụng cờ Sandbox cho tiền thật).
4. **Nâng cấp Safety Guard cho `run_payment_reconciliation_worker.py`** tương tự mô hình `--allow-production-database` đã áp dụng cho Assignment Worker ở GĐ6.4D, kèm giám sát cảnh báo (`DEAD_LETTER`, `LATE_PAYMENT_NEEDS_REVIEW`, `EXCESS_PAYMENT`).
5. **Bật `FINANCIAL_INTEGRITY_WORKFLOW_ENABLED=True`** cùng quy trình đối soát định kỳ cuối ngày với sao kê cổng thanh toán.
6. **Quy trình bảo mật bí mật chuẩn Production** (Secret Manager / KMS, rotation định kỳ `VNPAY_HASH_SECRET`, tách quyền truy cập DB).
7. **Kế hoạch pháp lý & kế toán** (chính sách hoàn tiền công khai, xuất hóa đơn điện tử, đối soát chi trả Provider).

---

## 3. Khuyến nghị bước tiếp theo

- **Nếu ưu tiên demo đầy đủ thanh toán VNPay thật khi bảo vệ đồ án:** Thực hiện theo [`EDUSUGGEST_VNPAY_SANDBOX_SETUP_GUIDE.md`](file:///D:/đồ án/EduSuggest/docs/reports/EDUSUGGEST_VNPAY_SANDBOX_SETUP_GUIDE.md) trên Staging `5176`/`8003`, sau đó chạy phiên nghiệm thu Live Sandbox ngắn (15 phút).
- **Nếu chuyển ngay sang giai đoạn tiếp theo (GĐ6.6 / Hoàn thiện tổng thể & Đóng gói báo cáo đồ án):** Hệ thống hiện đã sẵn sàng demo toàn bộ luồng thương mại bằng Mock Payment trên Staging `5176`/`8003`, trong khi Production `5173`/`8000` vận hành an toàn với Marketplace + Enrollment Gate + Automatic Expert Assignment + Production Assignment Worker.
