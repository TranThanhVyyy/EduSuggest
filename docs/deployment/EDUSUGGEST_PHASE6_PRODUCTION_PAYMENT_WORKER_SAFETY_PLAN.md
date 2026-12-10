# EDUSUGGEST – GĐ6.5G: PRODUCTION PAYMENT RECONCILIATION WORKER SAFETY PLAN

**Trạng thái hiện tại:** **CHƯA KÍCH HOẠT TRÊN PRODUCTION** (`PAYMENT_RECONCILIATION_WORKER_ENABLED=False`; [`run_payment_reconciliation_worker.py`](file:///D:/đồ án/EduSuggest/backend/scripts/run_payment_reconciliation_worker.py) giữ nguyên `ALLOWED_TEST_DATABASES = frozenset({"EduSuggest_phase4_test", "EduSuggest_phase47a2_rehearsal"})`, chặn cứng `EduSuggest` với `exit 3`).  
**Mục đích:** Trình phương án nâng cấp Safety Guard chuyên biệt cho nghiệp vụ tài chính để xin phê duyệt riêng trước khi mở quyền chạy trên Production `EduSuggest`.

---

## 1. So sánh & Mở rộng Safety Guard cho `run_payment_reconciliation_worker.py`

Kế thừa mô hình đã nghiệm thu ở GĐ6.4D (`run_assignment_worker.py`), bổ sung các lớp bảo vệ đặc thù tài chính:

| Lớp bảo vệ | Yêu cầu kỹ thuật bắt buộc (Fail-Closed) |
|---|---|
| **1. Exact Database Verification** | Mặc định chỉ cho phép `ALLOWED_TEST_DATABASES`. Chạy vào `EduSuggest` bắt buộc truyền đồng thời `--allow-production-database` + `--expected-database EduSuggest` + `APP_ENV=production` + xác minh SQL `current_database() == 'EduSuggest'`. Cấm tuyệt đối wildcard/substring. |
| **2. Schema Revision Guard** | Khớp chính xác `alembic_version == 'f6a7b8c9d0e1'` + `verify_database_schema_compatibility(require_marketplace_tables=True)` (đủ 35 bảng và 4 cột `moiTruongThanhToan`). |
| **3. Explicit Production Authorization** | Yêu cầu đồng thời `PAYMENT_RECONCILIATION_WORKER_ENABLED=True` + `FINANCIAL_INTEGRITY_WORKFLOW_ENABLED=True`. Mặc định `PAYMENT_AUTO_GATEWAY_QUERY_ENABLED=False` và `PAYMENT_AUTO_RESTORE_ENABLED=False` (chế độ chỉ quét & cảnh báo ADMIN trước khi bật tự động). |
| **4. `PAYMENT_MODE` Validation** | Worker đọc `resolve_payment_mode()`: từ chối khởi chạy (`exit 5`) nếu `PAYMENT_MODE=DISABLED`; khi `PAYMENT_MODE=SANDBOX` chỉ xử lý các task gắn với `ThanhToan.moiTruongThanhToan == 'SANDBOX'`; khi `PAYMENT_MODE=LIVE` chỉ xử lý `'LIVE'`. |
| **5. Transaction & Provider Environment Isolation** | Trước mỗi lệnh QueryDR hoặc Refund, kiểm tra chéo `task → ThanhToan.moiTruongThanhToan == provider_env`. **Cấm cứng** dùng VNPay Sandbox API cho giao dịch `LIVE` hoặc ngược lại. |
| **6. Lease & Fencing Token** | Giữ nguyên `FOR UPDATE SKIP LOCKED`, `claimToken`, `leaseGeneration` tăng đơn điệu và kiểm tra `leaseGeneration` trong mệnh đề `WHERE` khi commit kết quả để chống stale worker ghi đè. |
| **7. Refund Idempotency & UNKNOWN Refund Safety** | Không bao giờ tự động gửi lệnh `refund` lần 2 khi `HoanTienNgoaiLe.trangThai == 'UNKNOWN'`. Chỉ được phép chạy `QUERY_UNKNOWN_REFUND` (chỉ đọc) hoặc leo thang `ESCALATED_ADMIN`. |
| **8. Graceful Shutdown & Control Files** | Bắt `SIGINT`/`SIGTERM`, hoàn tất transaction hiện tại trước khi thoát, quản lý PID/heartbeat trong `backend/logs/prod-payment-worker/` kèm 3 ops scripts (`prod_payment_worker_start/status/stop.ps1`). |
| **9. Monitoring & Emergency Stop** | JSON logs có cấu trúc (0 secrets), cảnh báo ngay khi xuất hiện `DEAD_LETTER`, `ESCALATED_ADMIN`, `UNKNOWN_REFUND` hoặc `EXCESS_PAYMENT`; hỗ trợ cờ dừng khẩn cấp bằng file `STOP` hoặc `PAYMENT_RECONCILIATION_WORKER_ENABLED=False`. |

---

## 2. Lộ trình triển khai sau khi được phê duyệt

1. **Bước 1 (Code + Tests):** Nâng cấp `run_payment_reconciliation_worker.py` theo bảng trên + bổ sung bộ test `test_phase65h_production_payment_worker_safety_guard.py` (tương tự 14 test GĐ6.4D).
2. **Bước 2 (Dry-Run & Mode Chỉ Quét):** Chạy `prod-payment-worker-01` trên `EduSuggest` ở chế độ bảo thủ (`PAYMENT_AUTO_GATEWAY_QUERY_ENABLED=False`, `PAYMENT_AUTO_RESTORE_ENABLED=False`) để xác minh polling sạch 20 chu kỳ không lỗi.
3. **Bước 3 (Bật QueryDR tự động):** Chỉ bật `PAYMENT_AUTO_GATEWAY_QUERY_ENABLED=True` sau khi VNPay xác nhận `QueryDR` trả `RspCode=00` ổn định.
