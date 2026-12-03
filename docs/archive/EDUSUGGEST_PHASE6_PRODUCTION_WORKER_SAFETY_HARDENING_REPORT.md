# EDUSUGGEST – GĐ6.4D: PRODUCTION WORKER SAFETY HARDENING REPORT

- **Ngày thực hiện:** 2026-11-27
- **Phạm vi mã nguồn:** [`backend/scripts/run_assignment_worker.py`](../../backend/scripts/run_assignment_worker.py), [`backend/repository/workflow_repository.py`](../../backend/repository/workflow_repository.py), [`backend/tests/test_phase64d_production_worker_safety_guard.py`](../../backend/tests/test_phase64d_production_worker_safety_guard.py)

## 1. So sánh Safety Guard Cũ (GĐ3.8.1) vs. Mới (GĐ6.4D)

| Khía cạnh | Cơ chế cũ (GĐ3.8.1) | Cơ chế mới (GĐ6.4D – Fail-Closed + Explicit Opt-In) |
|---|---|---|
| Mặc định | Chỉ cho phép `ALLOWED_TEST_DATABASES` (`EduSuggest_phase3_test`, `EduSuggest_phase4_test`) | **Giữ nguyên fail-closed mặc định**; chạy `EduSuggest` không có cờ → **ABORT (`exit 3`)** |
| Cờ Production | Không hỗ trợ | Bổ sung cờ tường minh `--allow-production-database` |
| Điều kiện Production bắt buộc | N/A | **Đồng thời thỏa mãn:** `--allow-production-database` + `APP_ENV=production` + `--expected-database EduSuggest` + `DATABASE_URL` target == `EduSuggest` + `current_database() == 'EduSuggest'` + `alembic_version == 'e5f6a7b8c9d0'` + `verify_database_schema_compatibility(require_marketplace_tables=True)` PASS + `AUTO_ASSIGNMENT_WORKFLOW_ENABLED=True` + `AUTO_ASSIGNMENT_WORKER_ENABLED=True` + `worker_id` hợp lệ (`^[A-Za-z0-9._-]{3,80}$`) |
| Dùng sai cờ Production trên DB test | N/A | **ABORT (`exit 3`, `production_flag_disallowed_for_non_production_db`)** |
| Wildcard / Substring DB | Chặn | **Chặn tuyệt đối** (so khớp chính xác `==`) |
| Phụ thuộc `ACCOUNTABILITY_ENABLED` | Bắt buộc bật cùng worker | **Độc lập** — `AssignmentQueueWorker` đã có guard `if accountability_service.is_accountability_enabled():`, nên có thể tắt Accountability mà không chặn worker |
| Bảo mật log | `hide_parameters=True` | Không bao giờ log mật khẩu DB, connection URL chứa secrets hay JWT |

## 2. Giải trình minh bạch về Staging `edusuggest_phase64_staging` (Mục 4)

- Trong GĐ6.4B, kịch bản kiểm thử trên `edusuggest_phase64_staging` đã gọi trực tiếp class `AssignmentQueueWorker(SessionLocal, expected_db_name="edusuggest_phase64_staging")` trong tiến trình Python kiểm thử (in-process), **không** chạy qua launcher `run_assignment_worker.py` (vốn vẫn chặn mọi DB ngoài `ALLOWED_TEST_DATABASES` để bảo toàn tính fail-closed).
- `test_09_unlisted_database_aborts` trong bộ test mới xác nhận launcher vẫn từ chối `edusuggest_phase64_staging` (`exit 3`).

## 3. Kết quả 14 Test Safety Guard & Full Regression Gate

- **14/14** test trong `test_phase64d_production_worker_safety_guard.py`: **PASS 100%** (bao phủ đủ 14 điều kiện Mục 5, không ghi vào Production thật).
- **Test gốc `test_worker_launcher_aborts_on_wrong_expected_db`:** giữ nguyên 100%, **PASS**.
- **Sửa lỗi phát hiện trong regression gate:** Trong `workflow_repository.py`, `get_public_course` có `joinedload` ngoài + `with_for_update()` gây lỗi PostgreSQL `FOR UPDATE cannot be applied to the nullable side of an outer join` → sửa chuẩn thành `with_for_update(of=KhoaHoc)`.
- **Full Backend Regression (`EDUSUGGEST_TEST_DB_NAME=EduSuggest_phase4_test`):** **`288/288 PASS` (`107.09s`, `0 FAIL`, `0 SKIPPED`)**.
- **Frontend Vite Production Build:** **`✓ 1912 modules transformed. ✓ built in 2.02s` — 0 lỗi**.
