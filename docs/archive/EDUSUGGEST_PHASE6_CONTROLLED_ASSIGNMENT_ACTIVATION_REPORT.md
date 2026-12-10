# EDUSUGGEST – GĐ6.4D: CONTROLLED PRODUCTION ASSIGNMENT ACTIVATION & BLOCKER REPORT

- **Ngày đánh giá:** 2026-11-27
- **Trạng thái kích hoạt Production:** **GIỮ NGUYÊN TRẠNG AN TOÀN (CHƯA KÍCH HOẠT WORKER PRODUCTION — DỪNG XIN PHÊ DUYỆT RIÊNG CHO PRODUCTION WORKER ALLOWLIST THEO MỤC 18)**
- **Manifest Feature Flags & Rollback:** [`docs/reports/phase64-feature-flags-and-rollback-manifest.json`](./phase64-feature-flags-and-rollback-manifest.json)

## 1. Tổng hợp kết quả các cổng nghiệm thu GĐ6.4A–C

| Cổng nghiệm thu | Kết quả | Bằng chứng |
|---|---|---|
| GĐ6.4A – Expert Data Readiness & 24-Category Matrix | **PASS** | `13` chuyên gia `VERIFIED`/`ACTIVE`, `24/24` danh mục phủ sóng (`65` capacity) |
| GĐ6.4A – Production Backlog Activation Dry-Run | **PASS** | `0` queue jobs, `0` overdue assignments, `0` retroactive violations |
| GĐ6.4B – Automatic Assignment & E2E Staging (`8005`/`5178`) | **PASS** | Provider submit → 2 concurrent workers → IDOR 403 → Decline+Violation+Reassign → `NEEDS_REVISION` → Resubmit → `APPROVED` + Playwright 4 views `0px` overflow |
| GĐ6.4C – Durable Worker, Concurrency, Accountability & Private File | **PASS** | `14/14` targeted pytest PASS (`23.52s`), `0` worker mồ côi |
| Full Backend Regression & Frontend Build | **PASS** | `274/274` Backend PASS (`0` FAIL), Vite build PASS (`1.83s`), Recommendation Production warm `p50 = 101.71 ms` không đổi |
| **GĐ6.4D – Production Worker Safety Guard Check** | **BLOCKED (BY DESIGN)** | Xem mục 2 bên dưới |

## 2. Nguyên nhân dừng kích hoạt Production (Production Worker Safety Guard Blocker)

Kiểm toán trực tiếp `backend/scripts/run_assignment_worker.py` (dòng 35–36 & 135–144):
```python
EXPECTED_TEST_DATABASE = "EduSuggest_phase3_test"
ALLOWED_TEST_DATABASES = frozenset({"EduSuggest_phase3_test", "EduSuggest_phase4_test"})
...
if args.expected_database not in ALLOWED_TEST_DATABASES:
    emit(logger, logging.CRITICAL, "worker_db_guard_abort", ...)
    return 3
```
- Trình khởi chạy `run_assignment_worker.py` từ GĐ3.8.1 **cố tình chặn database `"EduSuggest"` (`exit code 3`)**, và test `tests/test_phase38_worker_launcher_process.py::test_worker_launcher_aborts_on_wrong_expected_db` kiểm chứng chặt chẽ hành vi chặn này.
- Đồng thời `run_assignment_worker.py` yêu cầu cả 3 flag `AUTO_ASSIGNMENT_WORKFLOW_ENABLED=True`, `AUTO_ASSIGNMENT_WORKER_ENABLED=True`, `ACCOUNTABILITY_ENABLED=True`.
- Tuân thủ tuyệt đối ràng buộc mục 18 của yêu cầu GĐ6.4:
  > *"Không bỏ qua allowlist hoặc database safety guard để ép worker chạy. Nếu cần thay đổi cơ chế bảo vệ Production worker ngoài phạm vi hiện tại, dừng và xin phê duyệt riêng."*

## 3. Trạng thái Production hiện tại (Bảo toàn 100%)

- **Frontend:** `http://127.0.0.1:5173/` — hoạt động bình thường.
- **Backend:** `http://127.0.0.1:8000/api` — `AUTO_ASSIGNMENT_WORKFLOW_ENABLED=False`, `AUTO_ASSIGNMENT_WORKER_ENABLED=False`, `ACCOUNTABILITY_ENABLED=False`, `COMMERCE_ENROLLMENT_GATE_ENABLED=True`, `MOCK_PAYMENT_ENABLED=False`, `VNPAY_SANDBOX_ENABLED=False`.
- **Worker Production đang chạy:** **`0`** tiến trình.
- **Database `EduSuggest`:** 35 bảng, `e5f6a7b8c9d0`, `120` khóa học, `421` bài học, `243` tài liệu, `150 LEGACY ACTIVE`, `300` lịch sử học tập — **nguyên vẹn 100%**.

## 4. Đề xuất phương án xin phê duyệt

1. **Phương án A (Nếu muốn bật Automatic Assignment & Worker trên Production ngay):** Phê duyệt bổ sung cờ tường minh `--allow-production-database` (chỉ chấp nhận khi `APP_ENV=production` + `--expected-database EduSuggest` + đủ 3 Feature Flags, vẫn giữ mặc định fail-closed để `test_worker_launcher_aborts_on_wrong_expected_db` PASS 100%) vào `run_assignment_worker.py`, sau đó backup & bật 1 Production Worker trên `EduSuggest`.
2. **Phương án B:** Giữ Production Automatic Assignment ở trạng thái **Ready-to-Activate (Staging Verified 100%)** và chuyển thẳng sang **GĐ6.5 — VNPay Sandbox Acceptance**.
