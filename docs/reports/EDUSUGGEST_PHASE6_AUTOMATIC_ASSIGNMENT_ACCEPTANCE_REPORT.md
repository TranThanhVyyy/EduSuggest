# EDUSUGGEST – GĐ6.4B: AUTOMATIC ASSIGNMENT ACCEPTANCE REPORT

- **Ngày nghiệm thu:** 2026-11-27
- **Môi trường staging cô lập:** DB `edusuggest_phase64_staging` (clone từ `EduSuggest`, 35 bảng, `e5f6a7b8c9d0`), Backend `http://127.0.0.1:8005/api`, Frontend `http://127.0.0.1:5178/`, Private Storage `backend/private_storage/edusuggest_phase64_staging`
- **Feature Flags Staging:** `AUTO_ASSIGNMENT_WORKFLOW_ENABLED=True`, `AUTO_ASSIGNMENT_WORKER_ENABLED=True`, `ACCOUNTABILITY_ENABLED=True`
- **Artifacts:** [`media/phase64-staging/phase64bc_acceptance_results.json`](../../media/phase64-staging/phase64bc_acceptance_results.json)

## 1. Tổng hợp kết quả kiểm thử nghiệp vụ Phân công Tự động & Kiểm duyệt

| Kịch bản | Mô tả & Bằng chứng thực tế | Kết quả |
|---|---|---|
| **S01 – Provider Submission** | Tạo khóa học `#220` + bài học, gửi duyệt 2 lần (`submit1=200`, `submit2=403` idempotent), tạo đúng **`1` job** trong `HangDoiPhanCong`, ẩn công khai (`404`), chặn tự duyệt (`404`) | **PASS** |
| **S02 – 2 Concurrent Workers** | `p64-worker-A` & `p64-worker-B` chạy song song `SELECT FOR UPDATE SKIP LOCKED` → chỉ 1 worker claim thành công (`claimed=1`), tạo đúng **`1` phân công** (`PC#4`, `ID #36`, điểm `94.00/100`) | **PASS** |
| **S03 – Expert IDOR Guard** | Chuyên gia không được phân công gọi `GET` / `POST /accept` vào nhiệm vụ của chuyên gia khác → bị chặn **`403 Forbidden`** | **PASS** |
| **S04 – Decline + Violation + Auto-Reassign** | Chuyên gia `#36` từ chối (`WORKLOAD_PERSONAL`) → `200 OK`, ghi nhận **`1` vi phạm `CONFIRMED`**, worker tự động phân công lại cho chuyên gia kế tiếp (`PC#5`, `ID #30`, `82.00 điểm`) | **PASS** |
| **S05 – Full Lifecycle & Resubmission** | Vòng 1 `accept=200` → `start=200` → `NEEDS_REVISION=200` (vẫn ẩn công khai `404`) → Provider sửa & `resubmit=200` → Vòng 2 (`PC#6`, `84.00 điểm`) `accept=200` → `start=200` → `APPROVED=200` (giữ nguyên **3 bản ghi lịch sử phân công**, không ghi đè, giữ ẩn cho đến khi xuất bản tường minh) | **PASS** |
| **S06 – Eligibility & No Wrong-Specialty Fallback** | Danh mục không có chuyên môn phù hợp trả `0` ứng viên (không phân công sai chuyên môn); chuyên gia `DRAFT` bị loại tuyệt đối (`draft_excluded=true`) | **PASS** |
| **S07 – ADMIN Monitoring & RBAC** | `GET /admin/assignments`, `/queue`, `/accountability/experts`, `/config` đều `200 OK` cho ADMIN; USER bị chặn **`403`** | **PASS** |
| **Kịch bản mở rộng (Pytest GĐ3.2–GĐ3.8)** | Workload limit 5, On-Leave, Locked, Overdue Accept/Review, Manual ADMIN Assignment, Concurrent Race (`test_assignment_engine_postgres.py`, `test_phase37`, `test_phase38`) | **PASS 100%** |

## 2. Xác minh Private File Authorization & RBAC

- `tests/test_private_file_security.py` trên `EduSuggest_phase4_test`: **PASS 100%** (kiểm chứng đủ ma trận Guest, USER, Owner PROVIDER, Other PROVIDER, Assigned EXPERT, Unassigned EXPERT, Revoked EXPERT, ADMIN, IDOR & Path Traversal).
- Trên staging `8005`: Guest truy cập `/api/materials/254/file` bị chặn `401`, Path Traversal `/media/courses/../../.env` bị chặn `404`.
