# EDUSUGGEST – GĐ6.4D: PRODUCTION ASSIGNMENT ACTIVATION REPORT

- **Ngày kích hoạt:** 2026-11-27
- **Trạng thái thực tế trên Production:** **`PRODUCTION WORKER RUNNING – READY FOR VALID SUBMISSIONS`**
- **Hệ thống chính thức:**
  - Frontend: `http://127.0.0.1:5173/` (`HTTP 200 OK`)
  - Backend: `http://127.0.0.1:8000/api` (`HTTP 200 OK`, `APP_ENV=production`, `DEBUG=False`)
  - Database: `EduSuggest` (35 bảng, revision `e5f6a7b8c9d0`)
  - Production Assignment Worker: **`prod-assignment-worker-01`** (`PID 32604`, khởi chạy qua launcher chính thức `scripts/run_assignment_worker.py --allow-production-database --expected-database EduSuggest`)

## 1. Sao lưu & Restore Verification trước kích hoạt (`backups/phase64d-pre-activation-20261127/`)

- `EduSuggest.pre-phase64d.dump` (`254,962 bytes`, SHA-256 `24bc369e...`) — **Restore Verify PASS** trên DB tạm `edusuggest_phase64d_backup_verify` (35 bảng, `e5f6a7b8c9d0`, `150 LEGACY ACTIVE`, `300` lịch sử; đã xóa DB tạm sau kiểm tra).
- `private-storage-pre-phase64d.zip` (`121,157 bytes`, `242` tệp).
- `worker-launcher-and-ops-phase64d.zip` (`7,288 bytes`, 5 tệp launcher & ops scripts).
- Manifest chi tiết: [`media/phase64d-activation/phase64d_backup_and_dryrun_manifest.json`](../../media/phase64d-activation/phase64d_backup_and_dryrun_manifest.json).

## 2. Feature Flags Before / After trên Production (`8000` & Worker)

| Feature Flag | Trước GĐ6.4D | Sau GĐ6.4D (LIVE) | Ghi chú |
|---|---|---|---|
| `AUTO_ASSIGNMENT_WORKFLOW_ENABLED` | `False` | **`True`** | Kích hoạt phân công tự động |
| `AUTO_ASSIGNMENT_WORKER_ENABLED` | `False` | **`True`** | 1 Worker `prod-assignment-worker-01` (`PID 32604`) |
| `ACCOUNTABILITY_ENABLED` | `False` | **`True`** | Đã xác nhận `0` nhiệm vụ quá hạn / `0` vi phạm hồi tố |
| `COMMERCE_ENROLLMENT_GATE_ENABLED` | `True` | **`True`** | Giữ nguyên |
| `MOCK_PAYMENT_ENABLED` | `False` | **`False`** | Giữ nguyên OFF |
| `VNPAY_SANDBOX_ENABLED` | `False` | **`False`** | Giữ nguyên OFF |
| `FINANCIAL_INTEGRITY_WORKFLOW_ENABLED` | `False` | **`False`** | Giữ nguyên OFF |
| `PAYMENT_RECONCILIATION_WORKER_ENABLED` | `False` | **`False`** | Giữ nguyên OFF (không mở rộng quyền worker tài chính) |
