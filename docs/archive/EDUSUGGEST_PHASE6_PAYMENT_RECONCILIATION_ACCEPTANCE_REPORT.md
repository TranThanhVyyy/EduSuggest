# EDUSUGGEST – GĐ6.5: PAYMENT RECONCILIATION & DURABLE WORKER ACCEPTANCE REPORT

**Ngày nghiệm thu:** 2026-11-27  
**Phạm vi:** `PaymentReconciliationWorker`, hàng đợi bền vững `HangDoiDoiSoatThanhToan`, cơ chế lease/fencing/stale-lease recovery, và Safety Guard của [`backend/scripts/run_payment_reconciliation_worker.py`](file:///D:/đồ án/EduSuggest/backend/scripts/run_payment_reconciliation_worker.py).  
**Kết quả chung:** **PASS (100% kiểm thử Staging & Safety Guard PASS; Worker Production giữ nguyên OFF an toàn)**.

---

## 1. Kiểm chứng kiến trúc Durable Payment Reconciliation Worker

Tất cả các bộ kiểm thử liên quan (`test_phase47a1_durable_payment_recovery.py`, `test_phase47a2_standalone_payment_worker.py`) đều **PASS 100%** trong đợt chạy `47/47 PASS` trên `EduSuggest_phase4_test`:

| Cơ chế bền vững | Kiểm chứng thực tế | Kết quả |
|---|---|---|
| **Hàng đợi DB-backed (`HangDoiDoiSoatThanhToan`)** | Hàng đợi tồn tại trên PostgreSQL, có unique constraint chống enqueue trùng job mở cho cùng `maThanhToan` + `loaiTacVu` | **PASS** |
| **Claim nguyên tử (`FOR UPDATE SKIP LOCKED`)** | 2 worker chạy đồng thời chỉ có đúng 1 worker nhận job; không xử lý trùng lặp | **PASS** |
| **Lease & Fencing Token (`fencingToken`)** | Worker giữ lease quá hạn hoặc bị ghi đè fencing token không thể commit kết quả cũ lên giao dịch | **PASS** |
| **Stale Lease Recovery** | Khi worker chết đột ngột giữa chừng, job hết `leaseExpiresAt` được thu hồi an toàn và retry với exponential backoff | **PASS** |
| **Dead-Letter Queue (`DEAD_LETTER`)** | Vượt `soLanThuToiDa` tự động chuyển `DEAD_LETTER`, giữ lại thông báo lỗi cuối cho ADMIN xử lý | **PASS** |
| **Chế độ bảo thủ (`PAYMENT_AUTO_GATEWAY_QUERY_ENABLED` / `PAYMENT_AUTO_RESTORE_ENABLED`)** | Cả hai cờ mặc định `False`; không tự gọi cổng ngoài và không tự khôi phục quyền học nếu không được bật tường minh | **PASS** |

---

## 2. Kiểm chứng Safety Guard của Payment Reconciliation Worker

Kiểm tra trực tiếp [`backend/scripts/run_payment_reconciliation_worker.py`](file:///D:/đồ án/EduSuggest/backend/scripts/run_payment_reconciliation_worker.py):
- `ALLOWED_TEST_DATABASES = frozenset({"EduSuggest_phase4_test", "EduSuggest_phase47a2_rehearsal"})`
- Chạy vào Production DB `EduSuggest` bị **chặn cứng (`exit 3`)** theo nguyên tắc fail-closed.
- Không mở rộng cờ `--allow-production-database` cho Payment Worker trong GĐ6.5 vì **cả Mock Payment và VNPay trên Production đều đang OFF** (đúng yêu cầu Mục 12).
- Trên Production `8000`: `PAYMENT_RECONCILIATION_WORKER_ENABLED=False`, `PAYMENT_AUTO_GATEWAY_QUERY_ENABLED=False`, `PAYMENT_AUTO_RESTORE_ENABLED=False`, `FINANCIAL_INTEGRITY_WORKFLOW_ENABLED=False`.

---

## 3. Khả năng đối soát khi có sự cố thực tế

1. **IPN thất lạc / chậm:** Người học có thể bấm *"Báo cáo sự cố thanh toán"* trên `/orders/:id` hoặc ADMIN xem trong tab **"Đối soát & Hoàn tiền"** tại `/admin/commerce`.
2. **QueryDR đối soát với cổng thanh toán:** Service hỗ trợ đối soát qua QueryDR (đã vượt qua test vector v2.1.0; live call chờ Sandbox credentials).
3. **Khôi phục quyền học an toàn (`adminActivateReconciliation`):** Chỉ ADMIN mới có quyền khôi phục quyền học sau khi xác minh chứng từ thu tiền, ghi đầy đủ `SuKienThanhToan` append-only và nhật ký kiểm toán.
