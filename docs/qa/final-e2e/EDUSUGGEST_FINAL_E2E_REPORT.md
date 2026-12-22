# EDUSUGGEST-UTE — BÁO CÁO TỔNG HỢP MASTER E2E TESTING & FINAL FREEZE

**Ngày hoàn tất:** 2026-12-12  
**Trạng thái chính thức:** **`EDUSUGGEST-UTE — RELEASE FROZEN & READY FOR GRADUATION DEFENSE`**  
**Dự án:** `EduSuggest-UTE` (`D:\đồ án\EduSuggest`)  
**Môi trường:** Frontend `http://localhost:5173` · Backend `http://127.0.0.1:8000` · PostgreSQL `EduSuggest` (`a3b4c5d6e7f8`, **48 bảng**) · Assignment Worker `prod-assignment-worker-01` · Khởi động 1 lệnh qua `start_edusuggest.ps1`

---

## 1. Tổng hợp Chỉ số Kiểm thử Thực tế

| Chỉ số | Kết quả thực tế |
|---|---:|
| **Tổng Test Case trong `EDUSUGGEST_FULL_TEST_CASES.xlsx` (18 sheets)** | **47** |
| **PASS** | **46** |
| **FAIL** | **0** |
| **BLOCKED** (`TC-AUTH-04`: M6 Google OAuth chờ `GOOGLE_CLIENT_ID` thật) | **1** |
| **NOT_RUN** | **0** |
| **Tổng số lỗi phát hiện & xử lý** | **11** (`BUG-001..003`, `BUG-005..011` FIXED; `BUG-004` BLOCKED cấu hình ngoài) |
| **Full Backend Regression (`pytest tests -q` trên `EduSuggest_phase4_test`)** | **`320/320 PASS`** (`111.15s`, `0` fail/error/skip/xfail) |
| **Frontend Vite Production Build** | **PASS** (`1,930` modules; `package.json` chưa có unit test runner) |
| **Alembic & Schema Guard** | **PASS** (`a3b4c5d6e7f8` single head · `compatible=True` · 48 bảng) |
| **Nghiệm thu sống 4 Actor trên Chrome (`localhost:5173`)** | **PASS** (`thanhvytk VERIFIED`, `#136 APPROVED/VISIBLE`, `DonHang #18 PAID`, `DangKyKhoaHoc #260 ACTIVE`, `80/5/15 = 319.200/19.950/59.850 ₫` lệch `0 ₫`) |
| **Playwright Chrome Responsive (6 viewports `320–1920px`) & Route Guards** | Public `8/8 PASS` · Route Guards `10/10 PASS` · Responsive `24/24 PASS` · `0` console/page error |
| **PostgreSQL Data Integrity (`EduSuggest`) & Private Storage** | **`8/8 = 0 issues`** · `26/26` MP4 (`1,616.1 MB`) |
| **Bản sao lưu cuối cùng & Kiểm chứng `pg_restore`** | `D:\đồ án\backups\edusuggest_g9_e2e_final_20261212_011402` (`544` SHA-256 entries, restore **PASS**) |

---

## 2. Kết quả 4 Tài khoản Chủ đạo & Dữ liệu Nghiệp vụ
- **Nguyễn Thị Phương Linh (`linhphuong123`, `maNguoiDung=27`, `USER`, `ACTIVE`):** 4 đơn `#14–#17` (`599.000 đ`) đã đối soát trực tiếp qua VNPAY QueryDR (`respCode=99`, quá hạn 15 phút, chưa thu tiền — giữ nguyên lịch sử, không sửa bằng SQL).
- **Trần Phú Phúc (`tranphuctk`, `maNguoiDung=26`, `maNhaCungCap=5`, `PROVIDER`, `ACTIVE`):** Sở hữu `12` khóa học thật, trong đó **`#136` (*Flutter và Dart từ nền tảng đến ứng dụng*, `399.000 đ`, `0` học viên `ACTIVE`)** đủ 100% điều kiện mở lại & kiểm thử luồng VNPAY Sandbox + M4 `80/5/15` (`319.200 / 19.950 / 59.850 đ`), và `#208` (*Embedded C*) đã có `3/3` video MP4 nội bộ.
- **Trần Thanh Vỹ (`thanhvytk`, `maNguoiDung=154`, `maChuyenGia=39`, `EXPERT`, `trangThaiHoSo=DRAFT`):** Chờ chủ tài khoản điền hồ sơ thật tại `/reviewer/profile` và Admin duyệt tại `/admin/reviewers`. `13/13` tài khoản nghiên cứu `official_expert_*` vẫn cách ly an toàn.
- **Admin (`admin`, `maNguoiDung=13`, `ADMIN`, `ACTIVE`):** Sẵn sàng xác minh hồ sơ, giám sát hàng đợi và công khai khóa đã duyệt.

---

## 3. Danh sách Tệp Mã nguồn Đã Sửa trong Đợt Master E2E
1. `backend/service/payment_providers.py` — Thêm `resolve_vnpay_querydr_url` & `execute_vnpay_querydr` (HTTPS POST server-to-server VNPAY v2.1.0 + xác minh HMAC-SHA512).
2. `backend/service/order_payment_service.py` — Thêm `sync_vnpay_order_via_querydr` giải quyết triệt để lỗi "Chờ VNPay" trên localhost.
3. `backend/api/commerce.py` — Thêm endpoint `POST /api/orders/{order_id}/verify-payment` (`require_roles("USER")`).
4. `backend/service/workflow_service.py` & `backend/service/quiz_service.py` — Sửa lỗi học viên `ACTIVE` mất quyền học khi Admin ẩn khóa (`get_enrolled_learning_course`) và gia cố `reopen_provider_course_for_revision`.
5. `frontend/src/service/commerceApiService.js`, `frontend/src/views/user/PaymentResultView.vue`, `frontend/src/views/user/OrderDetailView.vue` — Nối `verifyOrderPayment` tự động khi quay về Return URL và nút **Kiểm tra lại thanh toán**.
6. `backend/tests/test_phase84_reopen_for_revision.py` (`12/12 PASS`) và `backend/tests/test_phase90_vnpay_querydr_sync.py` (`5/5 PASS`).

---

## 4. Bộ Tài liệu Bàn giao tại `docs/qa/final-e2e/`
- `EDUSUGGEST_MASTER_TEST_PLAN.md`
- `EDUSUGGEST_FULL_TEST_CASES.xlsx` (18 sheets, 47 test cases)
- `EDUSUGGEST_BUG_REPORT.md`
- `VNPAY_PAYMENT_ROOT_CAUSE_REPORT.md`
- `EDUSUGGEST_4_ACTOR_DEMO_SCRIPT.md`
- `EDUSUGGEST_FINAL_E2E_REPORT.md`
- `evidence/` (`10` ảnh chụp Playwright Chrome + `playwright_live_report.json`)
