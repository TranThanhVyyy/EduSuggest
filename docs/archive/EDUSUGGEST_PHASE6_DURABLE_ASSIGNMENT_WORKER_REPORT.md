# EDUSUGGEST – GĐ6.4C: DURABLE ASSIGNMENT WORKER ACCEPTANCE REPORT

- **Ngày kiểm chứng:** 2026-11-27
- **Phạm vi:** `backend/service/assignment_worker.py`, `backend/scripts/run_assignment_worker.py`, `backend/tests/test_phase383_abrupt_worker_recovery.py`, `backend/tests/test_phase38_worker_launcher_process.py`, `backend/tests/test_phase38_final_acceptance_concurrency.py`

## 1. Kết quả kiểm thử tiến trình Worker thực tế (OS Subprocesses)

Chạy kiểm thử trực tiếp trên `EDUSUGGEST_TEST_DB_NAME=EduSuggest_phase4_test` (35 bảng, `e5f6a7b8c9d0`):

| Bộ kiểm thử | Kịch bản kiểm chứng | Kết quả |
|---|---|---|
| `test_phase383_abrupt_worker_recovery.py` | Kill đột ngột (`TerminateProcess`) worker 1 sau khi claim job → worker 2 thu hồi stale lease sau 5s, tạo đúng **1 phân công**, fencing token chặn tuyệt đối worker 1 cũ ghi đè (`FENCED_OUT`), graceful `.stop` | **PASS** (3/3 lần chạy liên tiếp + trong full suite) |
| `test_phase38_worker_launcher_process.py` | Từ chối khởi chạy khi thiếu flag (`exit 2`), từ chối khi sai `--expected-database` (`exit 3`), chạy subprocess thật end-to-end | **PASS (3/3)** |
| `test_phase38_final_acceptance_concurrency.py` | Đua tranh giữa phân công thủ công ADMIN & worker đang xử lý job, lock ordering ARCH-05, không deadlock, không tạo phân công trùng | **PASS** |
| Concurrent Workers trên `edusuggest_phase64_staging` | 2 worker `p64-worker-A` & `p64-worker-B` chạy song song `SELECT FOR UPDATE SKIP LOCKED` → đúng 1 worker claim | **PASS** |

## 2. Kiểm tra tiến trình mồ côi & Blocker Production Worker Allowlist

- **Kiểm tra tiến trình OS:** Đã dừng sạch tiến trình mồ côi GĐ3 (`stage-0056473c`), xác nhận **`0`** tiến trình worker nền tranh chấp giữa các môi trường.
- **Phát hiện quan trọng cho GĐ6.4D (`run_assignment_worker.py:36`):**
  - `ALLOWED_TEST_DATABASES = frozenset({"EduSuggest_phase3_test", "EduSuggest_phase4_test"})` hiện **cố ý chặn `"EduSuggest"` (`exit code 3`, `worker_db_guard_abort`)** và được bảo vệ bởi test `test_worker_launcher_aborts_on_wrong_expected_db`.
  - Theo đúng ràng buộc mục 18 GĐ6.4 (*"Không bỏ qua allowlist hoặc database safety guard để ép worker chạy. Nếu cần thay đổi cơ chế bảo vệ Production worker ngoài phạm vi hiện tại, dừng và xin phê duyệt riêng"*), **chưa tự ý sửa allowlist này và chưa bật worker trên Production**.
