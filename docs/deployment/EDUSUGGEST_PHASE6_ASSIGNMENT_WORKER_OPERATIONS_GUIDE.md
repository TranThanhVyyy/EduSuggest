# EDUSUGGEST – GĐ6.4D: PRODUCTION ASSIGNMENT WORKER OPERATIONS GUIDE

- **Ngày ban hành:** 2026-11-27
- **Phạm vi:** Vận hành **1 Production Assignment Worker** (`prod-assignment-worker-01`) cho `EduSuggest` (`127.0.0.1:8000` / `5173`).

## 1. Script vận hành chuẩn (Không lưu mật khẩu plaintext)

Toàn bộ script dùng `$PSScriptRoot` (an toàn với đường dẫn tiếng Việt) và đọc `DATABASE_URL` từ `.env` hiện có:

- **Khởi chạy:** `D:\đồ án\EduSuggest\backend\scripts\prod_assignment_worker_start.ps1`
  - Tham số mặc định: `-WorkerId prod-assignment-worker-01`, `-PollInterval 5.0`, `-LeaseSeconds 60` (tùy chọn `-DisableAccountability` nếu muốn chạy worker khi tắt Accountability).
- **Kiểm tra trạng thái:** `D:\đồ án\EduSuggest\backend\scripts\prod_assignment_worker_status.ps1`
  - Hiển thị nội dung file `worker-<pid>.pid` và tiến trình OS `python.exe` có `--allow-production-database`.
- **Dừng an toàn (Graceful Stop):** `D:\đồ án\EduSuggest\backend\scripts\prod_assignment_worker_stop.ps1`
  - Chỉ ghi file `worker-<pid>.stop` cho PID có `database == "EduSuggest"`, chờ worker hoàn tất chu kỳ/lease hiện tại và tự thoát (`exit 0`), sau đó in lại trạng thái kiểm chứng.

## 2. Đường dẫn Log & Control Files

- **Control Directory:** `D:\đồ án\EduSuggest\backend\logs\prod-assignment-worker\`
- **Structured JSONL Log:** `prod-assignment-worker-01.jsonl` (ghi rõ `worker_started`, `worker_tick_completed`, `worker_stop_requested`, `worker_stopped`, `worker_tick_failed_retrying`).
- **PID Metadata File:** `worker-<pid>.pid` (chứa `pid`, `worker_id`, `started_at`, `database`).

## 3. Hạn chế vận hành cần lưu ý (Minh bạch theo Mục 6)

- Hiện tại worker chạy dạng tiến trình nền độc lập trong phiên vận hành (không cài Windows Service hay Scheduled Task ngoài phạm vi được duyệt).
- **Sau khi khởi động lại máy chủ (reboot), worker KHÔNG tự động khởi chạy lại** — người vận hành cần chạy lại `prod_assignment_worker_start.ps1` và xác nhận bằng `prod_assignment_worker_status.ps1`.

## 4. Quy trình Emergency Stop & Rollback (Mục 15)

1. Khởi động lại Backend `8000` với `AUTO_ASSIGNMENT_WORKFLOW_ENABLED=False` để ngừng nhận job mới.
2. Chạy `prod_assignment_worker_stop.ps1` để worker dừng an toàn sau khi hoàn tất lease hiện hành.
3. Đặt `AUTO_ASSIGNMENT_WORKER_ENABLED=False` và `ACCOUNTABILITY_ENABLED=False`.
4. **Không** xóa `HangDoiPhanCong`, **không** reset database, **không** thu hồi hàng loạt nhiệm vụ đã phân công hợp lệ, **không** xóa `NhatKyKyLuatChuyenGia`.
