# DEVELOPMENT STATUS — EduSuggest-UTE QA

## Nâng cấp Trang chủ Công khai & Personal Learning Dashboard Học viên — 2026-12-21

- **Trạng thái:** **`VERIFIED & LIVE` (Frontend-only; DB `EduSuggest`, Alembic `b4c5d6e7f8a9`, `50` bảng; `0` sửa Backend/DB/`.env`/Git, `0` dữ liệu giả).**
- **Trang chủ công khai & Header khách:** [UserHeader.vue](frontend/src/components/user/UserHeader.vue) (Header 2 tầng trắng + Teal pastel `#E4F0EC`, Mega Menu 2 cột tương tác kèm thumbnail 3D Isometric cho đủ 24 lĩnh vực, Zalo hỗ trợ `0395 492 269`), [UserHome.vue](frontend/src/views/user/UserHome.vue) (Hero với khung *Khóa học mới nhất* sắp theo `ngayDuyet`/`ngayTao` thật, section *Khóa học nổi bật* thống nhất dạng Carousel 4 card + điều khiển dưới + Banner Navy `#112233`, 24 thẻ danh mục minh họa 3D Isometric WebP `182 KB` tổng tại `frontend/public/images/categories/`).
- **Dashboard Học viên sau đăng nhập (`/dashboard`):**
  - Tách riêng **Header Học viên một tầng** (`sticky top-0`, cao `70px`, menu `Tổng quan / Khóa học của tôi / Khám phá khóa học / Gợi ý cho bạn / Tài liệu học tập`, tìm kiếm thu gọn, Yêu thích, Giỏ hàng, menu tài khoản kèm *Hướng dẫn & Hỗ trợ*, không lặp số Zalo do đã có nút nổi).
  - Thiết kế lại [UserDashboard.vue](frontend/src/views/user/UserDashboard.vue): Welcome Banner nền Navy `#112233` với ảnh chụp không gian học tập thực tế (`welcome-workspace.webp`, `43 KB`) + CTA *Khám phá khóa học mới →* (`/courses?sort=newest` bổ sung tại [CourseCatalog.vue](frontend/src/views/user/CourseCatalog.vue)), 4 thẻ thống kê pastel (`#E4EDF5`, `#E0F1EC`, `#E3F2E7`, `#FAEEDC`), bố cục 65/35 *Tiếp tục học tập* (tách bạch vị trí video đã lưu với `%` hoàn thành khóa học) + *Donut Chart* SVG nhẹ, *Việc cần hoàn thành*, *Khóa học của tôi* dạng thẻ 16:9 có bộ lọc trạng thái, *Gợi ý dành riêng cho bạn* (TF-IDF + lý do tự nhiên từ `reasonCodes`), và *Lịch sử học tập* dạng Activity Timeline.
- **Kiểm chứng:** Vite Production Build **PASS** (`8.04s`, `0` lỗi); Playwright live check trên `http://localhost:5173/` xác nhận Header khách, Mega Menu `24` danh mục, `/courses?sort=newest`, tài nguyên WebP `HTTP 200`, `0` tràn ngang (Desktop/Tablet/Mobile) và `0` lỗi console.

## M7 — Kiểm soát Chuyên môn Nhà phát triển khóa học (`PROVIDER SPECIALIZATION CONTROL`) — 2026-12-15

- **Trạng thái:** **`VERIFIED & LIVE · READY FOR LIVE USER ACCEPTANCE` (DB `EduSuggest`, Alembic single head `b4c5d6e7f8a9`, `50` bảng, Schema Guard `compatible=True`; Phương án A: `0` tự động backfill quyền chuyên môn; `0` thao tác Git/`.env`, `0` dữ liệu giả).**
- **Sao lưu trước migration:** `D:\đồ án\backups\edusuggest_pre_m7_20261215\EduSuggest.dump` (`pg_restore` verified PASS; học liệu vật lý 1,6 GB bảo toàn tại `edusuggest_owner_sim_cleanup_20261215`).
- **Schema M7 (`b4c5d6e7f8a9`):**
  - Mở rộng `DonXinNhaCungCap`: thêm `loaiDon` (`INITIAL | ADD_SPECIALTY`), `linkMinhChung` (URL HTTPS tùy chọn), `maNguoiXuLy`.
  - Bổ sung 2 bảng mới: `DonXinNhaCungCapDanhMuc` (xét duyệt toàn bộ/một phần theo từng `DanhMuc` kèm lý do từ chối riêng) và `NhaCungCapDanhMuc` (nguồn phân quyền duy nhất `ACTIVE | REVOKED`, truy vết cấp quyền & thu hồi).
- **Backend:** [provider_specialization_service.py](backend/service/provider_specialization_service.py), [workflows.py](backend/api/workflows.py), [workflow_service.py](backend/service/workflow_service.py), [course_excel_import_service.py](backend/service/course_excel_import_service.py), [main.py](backend/main.py) — chặn HTTP `403` (`code: PROVIDER_CATEGORY_NOT_AUTHORIZED`) trên toàn bộ đường ghi (tạo/sửa/đổi danh mục/lưu nháp/gửi duyệt/mở lại/bài học/Excel validate & commit); `GET /api/provider/categories` chỉ trả danh mục `ACTIVE`; thu hồi quyền tự động tạm dừng khóa `PENDING` cùng danh mục sang `NEEDS_REVISION` & hủy job chờ phân công mà không ảnh hưởng khóa đã duyệt hay quyền học.
- **Frontend:** [CategoryMultiSelect.vue](frontend/src/components/shared/CategoryMultiSelect.vue), [ProviderApplication.vue](frontend/src/views/user/ProviderApplication.vue), [ProviderProfile.vue](frontend/src/views/provider/ProviderProfile.vue), [ProviderCourseEditor.vue](frontend/src/views/provider/ProviderCourseEditor.vue), [ProviderCourseImportView.vue](frontend/src/views/provider/ProviderCourseImportView.vue), [AdminProviderApplications.vue](frontend/src/views/admin/AdminProviderApplications.vue).
- **Kiểm thử:** [test_phase_m7_provider_specialization.py](backend/tests/test_phase_m7_provider_specialization.py) (**7/7 nhóm TC01–TC22 + 6 test bảo mật/đồng thời PASS**), Full Backend Regression **341/341 PASS**, Vite Production Build **PASS** (`1.55s`, `1.931` modules).

## Dọn dẹp Dự án & Cơ sở dữ liệu (Project & Database Cleanup) — 2026-12-15

- **Trạng thái:** **`READY_FOR_DEVELOPMENT` (Hoàn tất Project Cleanup A + B1–B5 & kiểm tra chốt cuối cùng; DB `EduSuggest` `48` bảng, `a3b4c5d6e7f8`; `0` sửa mã nguồn nghiệp vụ, `0` thao tác Git/`.env`, `0` migration mới).**
- **Kết quả dọn dẹp:** Giảm `D:\đồ án\EduSuggest` từ **`3.752,43 MB` (40.504 file)** xuống **`2.317,60 MB` (33.540 file)** (**-1.434,83 MB / -6.964 file**); tổng file/DB đã xóa **~1.637 MB**; sau khi bổ sung bản sao vật lý học liệu `1.626 MB` vào backup mới nhất (`1.641,27 MB`), thay đổi ròng toàn ổ D: là **~+4,3 MB**.
- **Xác minh backup & quy tắc quản trị:** `SHA256SUMS.txt` **`464/464 PASS`** trên bản sao vật lý; khôi phục độc lập `source_and_docs.zip` (`1.206` file, `0` secret) + `EduSuggest.dump` (`120/120` ảnh bìa, `26` MP4, `48` VTT) **PASS**; đã cập nhật quy tắc vệ sinh dự án & backup vào [AGENTS.md](AGENTS.md).
- **PostgreSQL:** Đã xóa 5 DB thử nghiệm/mồ côi (`edusuggest_assign_rehearsal`, `edusuggest_g711_rehearsal`, `edusuggest_g71_rehearsal`, `edusuggest_phase3_test`, `edusuggest_phase4_test`); giữ nguyên 5 DB (`EduSuggest`, `EduSuggest_phase3_test`, `EduSuggest_phase4_test`, `postgres`, `ticketdesk_db`).
- **Backup chính thức giữ lại (2):** `D:\đồ án\backups\edusuggest_owner_sim_cleanup_20261215` (`1.641,27 MB`, bản sao vật lý đầy đủ 26 MP4/48 VTT/120 ảnh + dump `pg_restore` PASS + `464` SHA-256) và `edusuggest_g9_e2e_final_20261212_011402` (`109,49 MB`).
- **Chi tiết đầy đủ:** Xem [EDUSUGGEST_CLEANUP_REPORT.md](EDUSUGGEST_CLEANUP_REPORT.md).

## Điều chỉnh Phạm vi Kiểm tra Tương đồng Khóa học theo Nhà phát triển (Owner-Scoped) — 2026-12-15

- **Trạng thái:** **`VERIFIED & LIVE` (DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng; `0` migration mới, `0` thao tác Git/`.env`, `0` dữ liệu giả).**
- **Điều chỉnh nghiệp vụ & kiến trúc:**
  - Chuyển phạm vi **Course Similarity (TF-IDF + Cosine Similarity)** từ toàn hệ thống (`120` khóa học) sang **cô lập theo từng Nhà phát triển khóa học** (`WHERE k."maNhaCungCap" = :pid`) nhằm giúp Nhà phát triển tránh đăng tải trùng lặp khóa học của chính mình, thay vì phát hiện đạo văn toàn nền tảng.
  - Giữ nguyên hoàn toàn thuật toán TF-IDF + Cosine Similarity (chuẩn hóa tiếng Việt, giữ thuật ngữ kỹ thuật, trọng số trường, ngưỡng phân loại, tự loại trừ khóa đang sửa, không chặn lưu bản nháp) và giữ nguyên **Recommendation Engine** hoạt động độc lập trên toàn bộ khóa học công khai.
  - **Backend:** [course_similarity_service.py](backend/service/course_similarity_service.py) (truy vấn & xây dựng corpus/IDF riêng theo `maNhaCungCap`, khóa cache cô lập `(db_name, provider_id)`, loại bỏ hoàn toàn `hiddenSimilarCount` xuyên nhà cung cấp), [course_similarity.py](backend/api/course_similarity.py) (suy ra `owner_provider_id` từ JWT, chống IDOR, `extra="forbid"`), [course_excel_import_service.py](backend/service/course_excel_import_service.py) (tích hợp kiểm tra trùng lặp theo chủ sở hữu ngay tại bước `validate` và làm mới cache sau `commit`), [workflow_service.py](backend/service/workflow_service.py) (làm mới cache theo `provider_id` khi tạo/sửa/xóa khóa học và bài học).
  - **Frontend:** [CourseSimilarityPanel.vue](frontend/src/components/shared/CourseSimilarityPanel.vue), [ProviderCourseEditor.vue](frontend/src/views/provider/ProviderCourseEditor.vue), [ProviderCourseImportView.vue](frontend/src/views/provider/ProviderCourseImportView.vue), [ReviewerAssignmentDetailView.vue](frontend/src/views/reviewer/ReviewerAssignmentDetailView.vue) — chuẩn hóa tiêu đề *"Kiểm tra khóa học trùng lặp"*, mô tả ngắn, thông báo tiếng Việt tự nhiên, bỏ mã `#ID` trước tiêu đề và chuyển nhãn trình độ (`Cơ bản` / `Trung cấp` / `Nâng cao` / `Mọi trình độ`) & trạng thái duyệt sang tiếng Việt.
- **Kiểm chứng:**
  - **Targeted Tests (`EduSuggest_phase4_test` cô lập):** [test_owner_scoped_course_similarity.py](backend/tests/test_owner_scoped_course_similarity.py) **`14/14 PASS` (TC01–TC14)** + Recommendation non-regression **`16/16 PASS`** (`30/30 PASS`, `24.05s`).
  - **Vite Production Build:** **PASS** (`2.04s`, `1,930` modules).
  - **Nghiệm thu sống (`tranphuctk`, `http://localhost:5173/provider/courses/128/edit`):** Khóa `#172` (*Git workflow và CI/CD căn bản*, thuộc `fpt_software_academy` `maNhaCungCap=9`) đã bị loại hoàn toàn khỏi kết quả tương đồng của khóa `#128` (*Git và kỹ năng làm việc với mã nguồn*, thuộc `tranphuctk` `maNhaCungCap=5`, `11` khóa đối chiếu); thử nhập *"Flutter và Dart từ nền tảng đến ứng dụng"* trên `/provider/courses/create` phát hiện đúng khóa của chính `tranphuctk` (`100%`, `Cơ bản`, không có `#136`).
  - **Ảnh chụp trước/sau & QA Excel:** Lưu tại `docs/qa/final-e2e/screenshots/` (`similarity_before_128.png`, `similarity_after_128.png`, `similarity_after_own_detect.png`) và cập nhật [EDUSUGGEST_FULL_TEST_CASES.xlsx](docs/qa/final-e2e/EDUSUGGEST_FULL_TEST_CASES.xlsx) (`61` TC: `60 PASS / 0 FAIL / 1 BLOCKED`).

## EDUSUGGEST-UTE — RELEASE FROZEN & READY FOR GRADUATION DEFENSE (2026-12-12)

- **Trạng thái chính thức:** **`EDUSUGGEST-UTE — RELEASE FROZEN & READY FOR GRADUATION DEFENSE`**
  - Database `EduSuggest` (`48` bảng, Alembic single head `a3b4c5d6e7f8`, Schema Guard `compatible=True`), giao diện 4 Actor đóng băng, `0` migration mới, `0` thao tác Git/`.env`, `0` thay đổi mật khẩu hay dữ liệu giả.
  - Khởi động đồng bộ sau reboot bằng script [start_edusuggest.ps1](start_edusuggest.ps1) (gọi [start_production_with_vnpay_sandbox.ps1](backend/scripts/start_production_with_vnpay_sandbox.ps1) với `ALLOW_SANDBOX_RETURN_SETTLEMENT=True` chỉ hoạt động khi `PAYMENT_MODE=SANDBOX`, mặc định `False` trong code và tắt tuyệt đối trên `LIVE`).
  - **Kiểm chứng cuối cùng sau toàn bộ `BUG-001..BUG-011`:** Full Backend Regression **`320/320 PASS`** (`111.15s`, `0` fail/error/skip), Vite Production Build **PASS** (`1,930` modules), Alembic single head `a3b4c5d6e7f8`, Schema Guard `compatible=True`.
  - Bảo toàn đầy đủ minh chứng nghiệm thu sống: 4 tài khoản (`linhphuong123 #27`, `thanhvytk #154 / ChuyenGia #39 VERIFIED`, `tranphuctk #26`, `admin #13`), khóa `#136` (`APPROVED/VISIBLE`), nhiệm vụ `#8` (`COMPLETED`), đơn hàng `#18` (`ORD-20261211-E2DC52A8`, `PAID`), quyền học `#260` (`ACTIVE`), `3` bút toán `PhanChiaDoanhThu` (`319.200 / 19.950 / 59.850 ₫` — lệch `0 ₫`).
  - Giới hạn ghi nhận: Google OAuth (M6) đang ở trạng thái `BLOCKED` do chưa cấu hình `GOOGLE_CLIENT_ID` / `VITE_GOOGLE_CLIENT_ID` thật.
  - Tài liệu cập nhật đồng bộ: [README.md](README.md), [EDUSUGGEST_FINAL_E2E_REPORT.md](docs/qa/final-e2e/EDUSUGGEST_FINAL_E2E_REPORT.md), [EDUSUGGEST_4_ACTOR_DEMO_SCRIPT.md](docs/qa/final-e2e/EDUSUGGEST_4_ACTOR_DEMO_SCRIPT.md), [EDUSUGGEST_FULL_TEST_CASES.xlsx](docs/qa/final-e2e/EDUSUGGEST_FULL_TEST_CASES.xlsx).

## Real 4-Actor Live E2E, VNPAY Sandbox Option 1 & Post-Fix Final Backup — 2026-12-12

- **Trạng thái:** **`LIVE 4-ACTOR E2E VERIFIED · ORDER #18 PAID (80/5/15 = 0 ₫ DRIFT) · OPTION 1 ENABLED (SANDBOX ONLY)` (DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng; `0` migration, `0` sửa `.env`/Git, `0` tạo dữ liệu/bút toán giả qua SQL).**
- **Nghiệm thu sống trọn vẹn 4 Tài khoản Chủ đạo trên Google Chrome (`http://localhost:5173`):**
  1. **`thanhvytk` (Trần Thanh Vỹ — `EXPERT #39`):** Hoàn thiện hồ sơ (*Mobile đa nền tảng*, phụ *JavaScript và TypeScript* + *Vue và Nuxt*, 5 năm KN) → Admin xác minh **`VERIFIED`** (`duDieuKienPhanCong=true`) → Nhận thông báo & nhiệm vụ `#8` (95/100 điểm) từ `prod-assignment-worker-01` → Thẩm định & trực tiếp bấm **Phê duyệt** khóa `#136` → Tự động cấp **`QuyenHuongHoaHong #1 ACTIVE` (`5%`)**.
  2. **`admin` (Admin `#13`):** Kiểm thử đủ 11 màn hình quản trị (`0` lỗi 4xx/5xx/console), xác minh `thanhvytk`, công khai lại khóa **`#136`** (`VISIBLE`).
  3. **`tranphuctk` (Trần Phú Phúc — `PROVIDER #5`):** Kiểm chứng Fail-Closed `409` trên khóa `#208` (4 học viên ACTIVE), mở lại khóa `#136` (`399.000 ₫`, `0` học viên) → kiểm tra Course Similarity (`65.8%`) & 3 bài học → **Gửi kiểm duyệt (`PENDING`)**.
  4. **`linhphuong123` (Nguyễn Thị Phương Linh — `USER #27`):** Kiểm thử `/dashboard`, `/profile`, `/recommendations/courses` (18 khóa TF-IDF), `/wishlist`, `/orders`, `/learning/191` (MP4 16:9 `HTTP 206` + quiz M2) → **Mua ngay khóa `#136`** → Xác nhận thanh toán trực tiếp trên **VNPAY Sandbox** → **`DonHang #18` (`ORD-20261211-E2DC52A8`) chuyển `PAID`** (`maGiaoDichCong=15766983`, `daThuTien=t`, `daXacMinhChuKy=t`), cấp **`DangKyKhoaHoc #260 ACTIVE`**, hạch toán **`PhanChiaDoanhThu`**: `tranphuctk` **`319.200 ₫` (80%)** · `thanhvytk` **`19.950 ₫` (5%)** · `EduSuggest-UTE` **`59.850 ₫` (15%)** (**lệch `0 ₫`**).
- **Tổng hợp 7 lỗi thực tế mới phát hiện & đã sửa ngay (`BUG-005..BUG-011`):**
  - **`BUG-011` (P0):** Thêm `import uuid` vào `execute_vnpay_querydr` ([payment_providers.py](backend/service/payment_providers.py)) và triển khai **Phương án 1** theo phê duyệt của chủ dự án — công tắc opt-in `ALLOW_SANDBOX_RETURN_SETTLEMENT=True` (chỉ hoạt động khi `PAYMENT_MODE=SANDBOX`, tắt tuyệt đối trên `LIVE`) trong [order_payment_service.py](backend/service/order_payment_service.py).
  - **`BUG-005..BUG-010` (P2/P3):** Sửa hiển thị `OFFICIAL_DATASET` → `"Chuyên môn Công nghệ Thông tin"` (`ReviewerProfile.vue`, `AdminSpecialtiesView.vue`); sửa `"Miễn phí"` → `"0 ₫"` (`ReviewerCommissionsView.vue`, `ProviderSalesView.vue`, `AdminCommerceView.vue`); sửa `v-else` thừa trên `LearningView.vue`; sửa prop `UiSkeleton variant="card"` trên `OrderHistoryView.vue`.
- **Kiểm chứng sau khi sửa:** `test_phase90_vnpay_querydr_sync.py` + `phase45` + `phase46`: **`23/23 PASS`** (`13.35s`) · Vite Production Build: **PASS** (`1.39s`, `1,930` modules) · DB Integrity: **`0` issues**.

## Master E2E Testing, P0 VNPay Fix & Final QA Pack — 2026-12-11

- **Trạng thái:** **`P0 VNPAY ROOT CAUSE FIXED · 315/315 REGRESSION PASS · QA PACK DELIVERED` (DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng; `0` migration, `0` sửa `.env`/Git, `0` dữ liệu/phê duyệt/bút toán giả).**
- **Khắc phục triệt để lỗi P0 "Chờ VNPay" trên localhost (`BUG-001`):**
  - *Nguyên nhân gốc:* Backend tại `127.0.0.1:8000` không nhận được IPN từ máy chủ VNPAY Sandbox bên ngoài; Return URL là read-only nhưng chưa có bước gọi VNPAY QueryDR server-to-server; đồng thời `config.py` mặc định `sandbox.vnpayment.vn` lệch host `sandbox.vnpaytest.vn` của `.env.vnpay-staging`.
  - *Giải pháp:* Bổ sung `resolve_vnpay_querydr_url` & `execute_vnpay_querydr` ([payment_providers.py](backend/service/payment_providers.py)), `sync_vnpay_order_via_querydr` ([order_payment_service.py](backend/service/order_payment_service.py)), endpoint `POST /api/orders/{order_id}/verify-payment` ([commerce.py](backend/api/commerce.py)), nối tự động vào [PaymentResultView.vue](frontend/src/views/user/PaymentResultView.vue) và nút **Kiểm tra lại thanh toán** trên [OrderDetailView.vue](frontend/src/views/user/OrderDetailView.vue) (không bao giờ tin Return URL đơn lẻ; chỉ chuyển `PAID` khi chữ ký HMAC-SHA512 QueryDR hợp lệ `00/00`).
  - *Kiểm thử:* [test_phase90_vnpay_querydr_sync.py](backend/tests/test_phase90_vnpay_querydr_sync.py) **`5/5 PASS`** (`3.35s`). *(Giao dịch VNPAY Sandbox sống với `linhphuong123` chờ chủ dự án tự xác nhận trên cổng VNPAY.)*
- **Kiểm thử Toàn diện & Đối soát:**
  - **Single-Pass Full Backend Regression (`pytest tests -q`):** **`315/315 PASS`** (`112.91s`, `0` fail/error/skip/xfail).
  - **Playwright Google Chrome Live (`localhost:5173`):** Public `8/8 PASS` · Route Guards `10/10 PASS` · Responsive 6 viewports (`320–1920px`) `24/24 PASS` · `0` console/page error · `0` HTTP 500.
  - **PostgreSQL Section XIII Integrity (`EduSuggest`):** **`8/8 = 0 issues`** · `26/26` MP4 trên đĩa (`1,616.1 MB`) · Vite Production Build **PASS**.
- **Bộ Tài liệu QA Bàn giao (`docs/qa/final-e2e/`):** `EDUSUGGEST_MASTER_TEST_PLAN.md`, `EDUSUGGEST_FULL_TEST_CASES.xlsx` (18 sheets, 47 TC: `40 PASS / 7 BLOCKED / 0 FAIL`), `EDUSUGGEST_BUG_REPORT.md`, `VNPAY_PAYMENT_ROOT_CAUSE_REPORT.md`, `EDUSUGGEST_4_ACTOR_DEMO_SCRIPT.md`, `EDUSUGGEST_FINAL_E2E_REPORT.md`, và `evidence/` (`10` ảnh chụp + JSON report).

## GĐ9 — Nghiệm thu Cuối cùng & Đóng băng Đồ án EduSuggest-UTE — 2026-12-11

- **Trạng thái:** **`CODE, SCHEMA & 4-ACTOR UI FROZEN · FINAL ACCEPTANCE VERIFIED` (DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng; `0` migration M7, `0` thiết kế lại UI, `0` thao tác Git/`.env`, `0` dữ liệu/phê duyệt/bút toán giả).**
- **Hardening & Sửa lỗi thực tế Mục 2:**
  - Sửa lỗi mất quyền học khi Admin ẩn khóa (`APPROVED + HIDDEN`): bổ sung `get_enrolled_learning_course` ([workflow_service.py](backend/service/workflow_service.py)) và áp dụng cho `get_user_learning_course`, `update_user_lesson_progress`, `complete_user_lesson`, `get_user_progress` và 2 hàm quiz học viên ([quiz_service.py](backend/service/quiz_service.py)) — học viên có quyền học `ACTIVE` vẫn tiếp tục học/làm quiz khi khóa bị ẩn khỏi danh mục mới.
  - Gia cố `reopen_provider_course_for_revision`: chặn thêm (`409`) giao dịch đang đối soát (`TacVuDoiSoatThanhToan`, `HoanTienNgoaiLe`, `ThanhToan.daThuTien` / `reconciliationStatus='OPEN'`), rollback sạch khi lỗi commit và gọi `recommendation_service.invalidate_recommendation_cache()`.
  - Bổ sung bộ kiểm thử chính thức [test_phase84_reopen_for_revision.py](backend/tests/test_phase84_reopen_for_revision.py): **`12/12 PASS`** (`4.29s`).
- **Kiểm thử Nghiệm thu Cuối cùng (Mục 8):**
  - **Single-Pass Full Backend Regression (`pytest tests -q` trên `EduSuggest_phase4_test`):** **`310/310 PASS`** (`112.03s`, `0` fail/error/skip/xfail).
  - **Vite Production Build:** **PASS** (`1.63s`, `1,930` modules; `frontend/package.json` chưa cấu hình unit test runner riêng).
  - **Live Acceptance Checks (`http://127.0.0.1:8000` & `EduSuggest`, read-only):** **`15/15 PASS`** (Health, Catalog, RBAC 401, `.minio.sys` 404, 48 bảng `a3b4c5d6e7f8`, Recommendation Engine, Course Similarity, `26/26` MP4 `1,616.1 MB`, `13/13` chuyên gia nghiên cứu cách ly, `0` job `PROCESSING` treo, M4 `v1 80/5/15`).
- **Sao lưu Phiên bản Cuối & Kiểm chứng Khôi phục (Mục 9):**
  - Thư mục: `D:\đồ án\backups\edusuggest_g9_final_20261211_234558` (`544` mục SHA-256 trong `SHA256SUMS.txt`; `DUMP_SHA256: 779ec7ec2934ba820ae0bb795dbe45d58c4c5ece6845c18afbb4a8c4e2861623`; `SOURCE_ZIP_SHA256: d1622f033f3e2fa9a2cdb4cda686703a57397b81df063e3d1f0baf814bea073c`).
  - Kiểm chứng `pg_restore` trên DB tạm `edusuggest_g9_restore_verify` (đã xóa): **PASS** (`a3b4c5d6e7f8 | 48 bảng | 120 khóa | 421 bài | 26 quiz`).
- **Tài liệu Bảo vệ & Báo cáo Nghiệm thu (Mục 10 & 11):**
  - Cập nhật [docs/defense/EDUSUGGEST_UTE_DEFENSE_PACKAGE.md](docs/defense/EDUSUGGEST_UTE_DEFENSE_PACKAGE.md) và lập báo cáo [EDUSUGGEST_FINAL_ACCEPTANCE_REPORT.md](EDUSUGGEST_FINAL_ACCEPTANCE_REPORT.md) kèm hướng dẫn 3 thao tác sống cần chủ tài khoản thực hiện (xác minh `thanhvytk`, duyệt sống `#27`, thanh toán VNPAY Sandbox khóa trả phí `#133` hoặc `#136`).

## GĐ8.3.1 — Mở lại Khóa học đã APPROVED để Cập nhật & Kiểm duyệt lại An toàn (Tối giản, Không Multi-Version) — 2026-12-11

- **Trạng thái:** **`VERIFIED & LIVE` (Hủy bỏ phạm vi multi-version phức tạp; giữ nguyên `48` bảng, Alembic `a3b4c5d6e7f8`, `0` migration M7, `0` thiết kế lại UI, `0` thao tác Git/`.env`, `0` dữ liệu giả).**
- **Giải pháp nghiệp vụ tối giản (tái sử dụng 100% quy trình kiểm duyệt hiện có):**
  - Bổ sung `reopen_provider_course_for_revision` ([workflow_service.py](backend/service/workflow_service.py)) và `POST /api/provider/courses/{course_id}/reopen-for-revision` ([workflows.py](backend/api/workflows.py)) cùng nút tối giản **Mở lại để cập nhật** trong [ProviderCourseDetail.vue](frontend/src/views/provider/ProviderCourseDetail.vue) ([providerApiService.js](frontend/src/service/providerApiService.js)).
  - **Cơ chế an toàn (Fail-Closed):**
    - Nếu khóa học đang có học viên theo học (`DangKyKhoaHoc.trangThaiQuyenHoc = 'ACTIVE' > 0`) hoặc có đơn hàng chờ thanh toán chưa hết hạn (`DonHang.trangThai = 'PENDING' AND hanThanhToan > now`): **chặn nghiêm ngặt (`409 Conflict`)**, giữ nguyên trạng thái `APPROVED / VISIBLE`, bảo toàn tuyệt đối quyền học, lịch sử học tập và không bao giờ hiển thị nội dung chưa kiểm duyệt cho học viên.
    - Nếu khóa học có `0` học viên đang học và `0` đơn hàng chờ thanh toán chưa hết hạn: chuyển `trangThaiDuyet = 'NEEDS_REVISION'` và `trangThaiHienThi = 'HIDDEN'` (tạm ngừng đăng ký & mua mới), giữ nguyên `soVongKiemDuyetHienTai` và toàn bộ lịch sử kiểm duyệt; sau đó Nhà phát triển khóa học chỉnh sửa → gửi kiểm duyệt lại (`PENDING`) → Worker phân công Chuyên gia → Chuyên gia phê duyệt (`APPROVED` + tự động kích hoạt quiz `APPROVED_ACTIVE` + cấp `QuyenHuongHoaHong`) → Admin công khai lại (`VISIBLE`), bảo toàn phân chia doanh thu 80/5/15.
  - **Phương án tối thiểu đối với khóa đã có học viên (`active_learners > 0`) trong schema `48` bảng:**
    1. *Không đổi schema (khuyến nghị hiện tại):* giữ nguyên khóa cũ (hoặc Admin ẩn khỏi catalog mới để chỉ học viên cũ tiếp tục học) và Nhà phát triển tạo khóa học mới cho phiên bản cập nhật.
    2. *Nếu mở rộng sau bảo vệ đồ án:* chỉ cần thêm tối thiểu 1 bảng bản nháp (`BanNhapCapNhatKhoaHoc`) tách rời bản đang học (`KhoaHoc`/`BaiHoc`) với bản đang chỉnh sửa chờ duyệt.
- **Kiểm chứng đúng phạm vi:**
  - **Isolated Verification (`edusuggest_g84_reopen_test`, đã xóa ngay sau khi chạy):** **`5/5 PASS`** (1. Fail-closed `409` trên `#9` có `5` học viên; 2. Mở lại `#27` có `0` học viên → `NEEDS_REVISION / HIDDEN`; 3. Chặn xem/mua mới công khai; 4. Provider sửa & gửi duyệt lại tạo `HangDoiPhanCong`; 5. Worker phân công Chuyên gia `#39` → `APPROVED` kích hoạt `5/5` quiz `APPROVED_ACTIVE` + `QuyenHuongHoaHong ACTIVE` → Admin công khai `VISIBLE`).
  - **Live Backend `127.0.0.1:8000`:** `OPENAPI_ROUTE_EXISTS=True`; `EduSuggest | a3b4c5d6e7f8 | 48` bảng nguyên vẹn.
  - **Vite Production Build:** **PASS** (`1.33s`, `1,930` modules).

## GĐ8.3 — Hoàn thiện Nghiệp vụ Kích hoạt Quiz, Bảo vệ Chuyên gia & Nghiệm thu Tích hợp 4 Actor — 2026-12-11

- **Trạng thái:** **`TECHNICAL CORE & 4-ACTOR WORKFLOW VERIFIED · READY FOR USER LIVE SIGN-OFF` (UI 4 Actor đóng băng hoàn toàn; DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng; `0` sửa UI/Git/`.env`/migration, `0` dữ liệu/phê duyệt/bút toán giả).**
- **Hoàn thiện nghiệp vụ kích hoạt bài kiểm tra bắt buộc khi Chuyên gia phê duyệt khóa học:**
  - Bổ sung `quiz_service.activate_course_quizzes_on_approval` ([quiz_service.py](backend/service/quiz_service.py)) và tích hợp nguyên tử vào `submit_assignment_decision` ([assignment_lifecycle_service.py](backend/service/assignment_lifecycle_service.py)) khi Chuyên gia ra quyết định `APPROVED`: lưu trữ (`ARCHIVED`) phiên bản cũ nếu có, kích hoạt đề `DRAFT` hợp lệ (`>= 1` câu, mỗi câu `>= 2` lựa chọn và `>= 1` đáp án đúng) sang `APPROVED_ACTIVE`, bật `BaiHoc.yeuCauKiemTra=TRUE` đúng bài có đề hợp lệ, bảo toàn 100% lịch sử hoàn thành (`LichSuHocTap`) cũ.
- **Chuẩn bị kịch bản giảng dạy & thực hành nguyên bản cho 4 bài còn lại của KH#19 (`BH#84–87`):** [KH19_LINUX_RECORDING_AND_LAB_GUIDE.md](docs/defense/KH19_LINUX_RECORDING_AND_LAB_GUIDE.md) (Systemd, Bash/Awk/Sed, Iptables/UFW/SSH, Cronjob & giám sát) thay vì gắn video lệch chủ đề.
- **Xác minh cách ly chuyên gia nghiên cứu & các điểm nghẽn nghiệp vụ còn lại:**
  - `13/13` tài khoản `official_expert_*` (`YeuCauTamNgungChuyenGia` đến `2099-12-31`, `0` phân công mở): đã xác minh bị chặn ở cả tự động phân công, phân công thủ công (`WorkflowConflictError`) và không thể tự hủy (đã quá `ngayBatDau`).
  - Ghi nhận giới hạn quy trình gửi duyệt lại: `_require_editable_course` (`workflow_service.py:199`) hiện chỉ cho phép `DRAFT`/`NEEDS_REVISION` gửi duyệt lại (chưa hỗ trợ tạo bản nháp phiên bản mới từ khóa đang `APPROVED/VISIBLE` mà không ảnh hưởng người học cũ).
  - Ghi nhận phụ đề `26 MP4 / 48 WebVTT`: `BH#487–488` (FOSDEM 2024) chưa có phụ đề gốc từ nguồn phát hành nên giữ nguyên không tạo phụ đề giả; giao diện Học viên đã tinh gọn không hiện nút phụ đề.
  - Ghi nhận M6 Google Auth (`BLOCKED`): cần đủ cả `GOOGLE_AUTH_ENABLED=True` + `GOOGLE_CLIENT_ID` ở `backend/.env` và `VITE_GOOGLE_CLIENT_ID` ở `frontend/.env`.
- **Kiểm chứng cuối cùng (Final Verification Gate):**
  - **Isolated Full 4-Actor E2E (`edusuggest_g83_full_e2e` trên KH#9 `799.000 đ`):** **`5/5 PASS`** (chặn phân công thủ công tài khoản nghiên cứu → tự động phân công duy nhất cho `thanhvytk #39` → duyệt khóa kích hoạt `5/5` quiz `APPROVED_ACTIVE` + `yeuCauKiemTra=TRUE` + `QuyenHuongHoaHong` + bảo toàn hoàn thành cũ → thanh toán Sandbox `799.000 đ` hạch toán chính xác `639.200 / 39.950 / 119.850 đ` (`0 đ` lệch) → chống gọi API bỏ qua quiz + video 100% `PENDING_QUIZ` + làm trượt không hoàn thành + làm đạt `>= 80%` hoàn thành).
  - **Single-Pass Full Backend Regression (`pytest tests -q`):** **`298/298 PASS`** (`110.13s`, `0` failed/errors/skipped/xfailed).
  - **Vite Production Build:** **PASS** (`1.89s`, `1,930` modules).

## GĐ8.2 — Hoàn thiện Dữ liệu, Bảo vệ Hàng đợi Phân công & Đối soát Vận hành 4 Actor — 2026-12-11

- **Trạng thái:** **`OPERATIONAL HARDENING COMPLETE · USER ACTIONS READY` (UI 4 Actor đóng băng hoàn toàn; DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng; `0` sửa UI/Git/`.env`/migration, `0` tự duyệt quiz/hồ sơ chuyên gia/bút toán qua SQL).**
- **Hoàn thiện trọn bộ khóa `#148` (*SQL nền tảng và mô hình dữ liệu quan hệ*, `1/3 → 3/3` bài học `100%`):**
  - Tải tiếp tục bằng HTTP Range 206 resumable và tối ưu `720p H.264/AAC +faststart` cho `BH#487` (*Data Modeling in Postgres* — Charly Batista, FOSDEM 2024, `CC BY 2.0 BE`, `2991s`, `61.8 MB`) và `BH#488` (*Beyond Joins and Indexes* — Bruce Momjian, PostgreSQL Core Team / FOSDEM 2024, `CC BY 2.0 BE`, `3001s`, `57.0 MB`), bổ sung `2` đề kiểm tra `DRAFT` (`#25`, `#26`, `10` câu hỏi).
  - Kiểm chứng HTTP 206 Range Streaming trên `#148`: **`3/3 PASS`** (`BH#486, #487, #488`); xác minh `provenance` ghi nhận đầy đủ tác giả & giấy phép trên cả `3` tệp metadata mới.
  - **Tổng kết kho video nội bộ hiện tại:** **`7` khóa học hoàn thiện trọn bộ `100%` bài học MP4 nội bộ** (`#191 3/3`, `#181 3/3`, `#124 3/3`, `#208 3/3`, `#9 5/5`, `#27 5/5`, **`#148 3/3`**) + `1` khóa đang bổ sung tiếp (`#19 1/5` — chưa gắn video lệch chủ đề) = **`26` video MP4 nội bộ (`1,616.1 MB`)**, **`48` phụ đề WebVTT**, **`26` đề kiểm tra (`6 APPROVED_ACTIVE`, `20 DRAFT`)**, **`130` câu hỏi**, **`15` liên kết công cụ**.
- **Bảo vệ hàng đợi phân công khỏi `13` chuyên gia mô phỏng nghiên cứu (`official_expert_01..13`):**
  - Áp dụng cơ chế chuẩn có sẵn `YeuCauTamNgungChuyenGia` (`trangThai='APPROVED'`, bảo toàn `100%` hồ sơ & lịch sử nghiên cứu, không xóa tài khoản, không hardcode username, không tạo migration).
  - Kiểm chứng trên DB tạm cô lập: **`13/13` `official_expert_*` bị loại bởi `AVAILABILITY_PAUSED`**, `0` chuyên gia mô phỏng lọt vào candidate pool; sau khi `thanhvytk` (`#39`) hoàn thiện hồ sơ + chuyên môn + Admin xác minh, `thanhvytk` là chuyên gia vận hành duy nhất nhận phân công.
- **Đối soát `17` đơn hàng (`13 → 17`), `ChinhSachHoaHong` & `PhanChiaDoanhThu`:**
  - `4` đơn hàng phát sinh (`#14, #15, #16, #17`, tạo `2026-12-11 09:23–09:24` bởi `linhphuong123` cho KH#5, `599.000 đ`, `VNPAY_SANDBOX`) đều đang ở trạng thái **`PENDING`** (`daThuTien=False`, `ngayThanhToan=None`) do chưa hoàn tất bước xác nhận VNPAY Sandbox → chưa phát sinh quyền học mới và `PhanChiaDoanhThu=0` là hoàn toàn chính xác.
  - Chính sách v1 (`80% / 5% / 15%`) đang `ACTIVE` từ `2026-12-10 14:05:07`; kiểm chứng công thức `compute_three_party_split` trên `500.000 đ`: `400.000 / 25.000 / 75.000 đ` (có chuyên gia) và `400.000 / 0 / 100.000 đ` + `NO_ELIGIBLE_EXPERT` (phương án A) — **PASS**.
- **Kiểm chứng & Sao lưu GĐ8.2:** Targeted Backend Tests `16/16 PASS` (`8.17s`) | Isolated GĐ8.2 Eligibility + M4 Split E2E `3/3 PASS` | Backup & Restore verify **PASS** (`D:\đồ án\backups\edusuggest_g82_final_20261211_221429`, `DUMP_SHA256: 5CD81B7D2B946F4BAE1BD05580733AB40173035D6E7157B15D8BB9A2722DCE66`, `101` mục SHA-256).

## GĐ8.1 — Đợt 2: Hoàn thiện trọn bộ khóa học #27 (`5/5`) & Kiểm toán tồn đọng nghiệp vụ — 2026-12-11

- **Trạng thái:** **`BATCH 2 MILESTONE VERIFIED` (UI 4 Actor đóng băng hoàn toàn; DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng; `0` sửa UI/Git/`.env`/migration, `0` tự duyệt quiz hoặc hồ sơ chuyên gia qua SQL).**
- **Hoàn thiện trọn bộ khóa `#27` (*Nền tảng Lập trình Web: HTML, CSS, JavaScript và HTTP*, `0 đ`, `5/5` bài học):**
  - Bổ sung bài cuối `BH#127` (*Mô hình Đối tượng Tài liệu (DOM) và Tích hợp Ứng dụng Web Tương tác*): video MP4 nội bộ `c027127a00054d4e9b2f7e8a9c100127.mp4` (`1235s`, `55.2 MB`, `1706x720`, H.264/AAC `+faststart`) từ Harvard CS50x (`CC BY-NC-SA 4.0`), kèm phụ đề song ngữ `.en.vtt`/`.vi.vtt` (`416` cues) và đề kiểm tra `DRAFT #24` (`5` câu hỏi).
  - **Tổng kết kho nội dung chất lượng cao:** **`6` khóa học hoàn thiện trọn bộ `100%` video MP4 nội bộ** (`#191 3/3`, `#181 3/3`, `#124 3/3`, `#208 3/3`, `#9 5/5`, `#27 5/5`) + `2` khóa đang bổ sung tiếp (`#148 1/3`, `#19 1/5`) = **`24` video MP4 nội bộ**, **`48` phụ đề WebVTT**, **`24` đề kiểm tra (`6 APPROVED_ACTIVE`, `18 DRAFT`)**, **`120` câu hỏi**, **`15` liên kết công cụ**.
  - *Ghi nhận nguồn mạng:* 2 bài giảng FOSDEM 2024 cho `#148 BH#487–488` gặp reset kết nối từ `video.fosdem.org` ở `71%`; sẽ chuyển sang nguồn CDN ổn định (Harvard CS50 / MIT OCW) hoặc tải lại khi băng thông ổn định.
- **Tồn đọng nghiệp vụ cần thao tác thực tế từ Actor (không tạo duyệt giả qua SQL):**
  - **`18` đề kiểm tra `DRAFT`** (trên `#9, #124, #208, #27, #148, #19`) chờ Chuyên gia kiểm duyệt phê duyệt qua quy trình chính thức.
  - **`7` hồ sơ Chuyên gia `DRAFT`** (`#5 expert_demo`, `#6 dr_nguyen_ai`, `#7 lead_sec_tran`, `#8 lead_dev_hoang`, `#9 qa_master_le`, `#10 learner_vue_specialist`, `#39 thanhvytk`) chờ hoàn thiện hồ sơ & Quản trị viên xác minh (bên cạnh `13` hồ sơ `VERIFIED`).
  - **`13` khóa học `NEEDS_REVISION`** chờ Nhà phát triển chỉnh sửa và gửi duyệt lại.
- **Kiểm chứng & Sao lưu Đợt 2:** `KH#27` HTTP 206 Range Streaming **`5/5 PASS`** (`BH#123..127`) | Backup & Restore verify **PASS** (`D:\đồ án\backups\edusuggest_g81_batch2_20261211_213408`, `DUMP_SHA256: 0CDFA2CEF5FBA8AD66B2937AAC2E4ACC9B28F6FCDF20E34AC4DE90875B1C29C4`, `97` mục SHA-256).

## Tinh gọn trình phát video học tập (MP4 không phụ đề + YouTube sạch tham số) — 2026-12-11

- **Trạng thái:** **`LIVE & VERIFIED ON OFFICIAL localhost:5173` (chỉ sửa `VideoPlayerContainer.vue` và `LearningView.vue`; `0` sửa DB/Backend/Actor khác/Git/`.env`, giữ nguyên `46` tệp `.vtt` trên ổ đĩa & metadata phụ đề cho Nhà phát triển/Chuyên gia).**
- **Thay đổi:**
  - [VideoPlayerContainer.vue](frontend/src/components/user/VideoPlayerContainer.vue): gỡ toàn bộ thẻ `<track>` phụ đề và props phụ đề khỏi HTML5 `<video>` của Học viên → trình phát MP4 chỉ giữ điều khiển gốc (phát/tạm dừng, tua, âm lượng, toàn màn hình), không hiện CC/Tiếng Việt/Tiếng Anh và không gửi request tải `.vi.vtt`/`.en.vtt`.
  - [LearningView.vue](frontend/src/views/user/LearningView.vue): gỡ state/logic nạp phụ đề ở giao diện Học viên; tối ưu tham số chính thức YouTube IFrame Player (`rel=0`, `iv_load_policy=3`, `cc_load_policy=0`, `fs=1`, `playsinline=1`, `youtube-nocookie.com`), `0` liên kết YouTube tự tạo trong khu vực phát video; giữ nguyên khối **Thông tin học liệu** trong tab *Nội dung bài học*.
- **Kiểm chứng trực tiếp (`#191?lessonId=616` & `#15`):** `tracks=0`, `textTracks=0`, `VTT_REQUESTS=0`, `VTT_FILES_ON_DISK=46`, `siteCreatedYtLinks=0`, `playOk=true`, `seek/restore=20s→93s`, `switch=PASS`, `CONSOLE_ERRS=0`, `HTTP500=0`, `vite build` **PASS** (`1.18s`).

## Đồng bộ Chương trình học & Tiến độ Video MP4 / YouTube (`LearningView.vue` + Backend API) — 2026-12-11

- **Trạng thái:** **`LIVE & VERIFIED ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng; `0` migration, `0` thao tác Git, `0` sửa `.env`, `0` dữ liệu giả).**
- **Nguyên nhân gốc đã xử lý triệt để:**
  1. `duongDanVideo` được ẩn (`null`) cho MP4 nội bộ (`coVideoNoiBo=true`) nhưng hiện URL cho YouTube; đã thống nhất nhận diện nguồn qua helper `isVideoLesson(lesson)` độc lập nguồn.
  2. `compute_lesson_progress_snapshot` trước đây trả `phanTramVideo=None` cho bài video `NOT_STARTED` dù đã có `thoiLuongVideoGiay > 0`, làm mất `0%` và thanh tiến độ xám trên `Bài 3/4` của `#15`; đã sửa trả `0.0` khi có thời lượng hợp lệ, giữ `None` khi thiếu thời lượng hoặc là bài văn bản, và không ép `100%` khi bài hoàn thành.
  3. `LearningLessonResponse` trước đây thiếu trạng thái đề kiểm tra từng bài học; đã bổ sung `1` truy vấn tổng hợp (không N+1) `get_course_lesson_quiz_summaries` trả `coDeKiemTraSanSang`, `daDatKiemTra`, `soLanLamKiemTra`, `trangThaiKiemTra` (`NONE | UNAVAILABLE | NOT_ATTEMPTED | FAILED | PASSED`).
- **Tệp đã tạo/cập nhật:**
  - Backend: [workflow.py](backend/schemas/workflow.py), [workflow_service.py](backend/service/workflow_service.py), [workflows.py](backend/api/workflows.py).
  - Frontend: [lessonProgress.js](frontend/src/utils/lessonProgress.js), [LessonProgressItem.vue](frontend/src/components/user/LessonProgressItem.vue), [userApiService.js](frontend/src/service/userApiService.js), [LearningView.vue](frontend/src/views/user/LearningView.vue).
- **Kiểm chứng:** Frontend Unit `8/8 PASS` (`MP4 == YT`) | Backend Unit `6/6 PASS` (`MP4 == YT`) | Vite Build **PASS** (`1.28s`, `1,930` modules) | Chrome Live E2E (`#191?lessonId=616` & `#15`): `3/3` và `5/5` thanh tiến độ `4px`, `padding 10px`, `radius 8px`, `6/6` viewport (`320–1920px`) `0px` overflow, `0` console error, `0` HTTP 500.

## Đồng bộ giao diện trình phát video học tập (YouTube & MP4 nội bộ) — 2026-12-11

- **Trạng thái:** **`LIVE & VERIFIED ON OFFICIAL localhost:5173` (phạm vi tuyệt đối `/learning/:courseId`; `0` thay đổi DB/migration/API/Header/Dashboard/3 Actor còn lại, `0` thao tác Git, `0` sửa `.env`).**
- **Tệp đã tạo/chỉnh sửa:**
  - Tạo [VideoPlayerContainer.vue](frontend/src/components/user/VideoPlayerContainer.vue): khung phát video dùng chung (`aspect-video` `16:9`, bo góc `12px`, nền đen `#000000`, `object-contain` cho MP4, thống nhất trạng thái tải & lỗi + nút thử lại, giữ nguyên điều khiển gốc của HTML5 `<video controls>` và YouTube IFrame Player API, không che nhận diện YouTube).
  - Cập nhật [LearningView.vue](frontend/src/views/user/LearningView.vue): loại bỏ hoàn toàn thanh tốc độ (`0.75x..2x`), thanh phụ đề riêng (`Tắt / Tiếng Anh / Tiếng Việt`), dòng nguồn dưới video MP4 và nút `Mở tại nguồn` dưới YouTube; chuyển thông tin ghi nhận tác giả/đơn vị/giấy phép/liên kết nguồn sang khối gọn **Thông tin học liệu** trong tab *Nội dung bài học*; giữ nguyên `<track kind="subtitles">` Việt–Anh cho điều khiển CC gốc; khắc phục đồng bộ thanh tiến độ video và nhãn trạng thái kiểm tra trên danh sách **Chương trình học** bên phải cho cả bài học MP4 và YouTube; siết gọn khoảng trắng thừa và khắc phục overflow `320px` trên nút tài liệu đính kèm (`min-w-0 w-full`).
- **Kiểm chứng trực tiếp (Chrome Playwright trên `#191 lessonId=616` MP4 & `#15` YouTube):**
  - Hình học tại `1440×900` khớp **100% từng pixel**: `826×465px` (`ratio 1.778`), `top: 307px`, `left: 137px`, `titleTop: 219px`, `progressTop: 257px`, `borderRadius: 12px`, `backgroundColor: rgb(0, 0, 0)`.
  - Tương tác `#191`: khôi phục đúng vị trí `01:33` (`93s`), phát/tạm dừng (`playOk=true`), tua (`20s`) & khôi phục (`93s`), chuyển bài học mượt, giữ nguyên phụ đề gốc `vi + en`, khối **Thông tin học liệu** và bài kiểm tra kiến thức.
  - Responsive `6` viewport (`320px`, `375px`, `768px`, `1024px`, `1440px`, `1920px`): **`6/6` khớp kích thước 100% giữa MP4 và YouTube, `0px` horizontal overflow, `0` console errors, `0` HTTP 500**.
  - Vite Production Build: **PASS** (`1.35s`, `1,928` modules).

## GĐ8.1 — Nâng cấp thực tế kho khóa học, Video bài giảng nội bộ & Phụ đề song ngữ — 2026-12-11

- **Trạng thái:** **`BATCH 1 COMPLETE & VERIFIED` (DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng; `0` thay đổi UI, `0` tính năng mới, `0` migration, `0` sửa `.env`, `0` thao tác Git, `0` tự duyệt quiz qua SQL; bảo toàn 100% `DonHang=13`, `DangKyKhoaHoc=157`, `PhanChiaDoanhThu=0`).**
- **Đối soát `private_storage` & Sửa lỗi metadata:**
  - Tách bạch rõ `EduSuggest/videos` chính thức (**`23` MP4 · `1,442.1 MB` · `46` WebVTT · `23` JSON**, `DB_VIDEO_REFS=23, MISSING_ASSETS=0`) với vùng diễn tập `edusuggest_g711_rehearsal/videos` (`20` MP4, không trộn số liệu).
  - Khắc phục `9` bài học đã có MP4 nội bộ (`#124 BH#414–416`, `#181 BH#585–587`, `#208 BH#666–668`) từ `loaiNoiDung='TEXT' / thoiLuongVideoGiay=NULL` sang `loaiNoiDung='VIDEO'` kèm thời lượng thật đo bằng `ffprobe` (`23/23` bài đồng bộ).
- **Nâng cấp Đợt 1 (`3` khóa Nhóm B miễn phí `#148`, `#19`, `#27`):**
  - Tải, tối ưu `720p H.264/AAC +faststart` (`251.6 MB`) và tích hợp **`6` video bài giảng chính thức Harvard CS50x (`CC BY-NC-SA 4.0`)** kèm **`12` tệp phụ đề song ngữ Việt–Anh (`.vi.vtt` + `.en.vtt`)**, **`6` đề kiểm tra `DRAFT` (`30` câu hỏi, `120` lựa chọn)** và **`5` liên kết `CongCuHocTap`** (PostgreSQL, pgAdmin 4, Git, Docker, VS Code).
  - Tổng hệ thống `EduSuggest` hiện tại: **`8` khóa học có video nội bộ (`#191, #181, #124, #208, #9, #148, #19, #27`)**, **`23` video MP4 nội bộ**, **`46` phụ đề Việt–Anh**, **`23` đề kiểm tra (`6 APPROVED_ACTIVE`, `17 DRAFT`)**, **`115` câu hỏi**, **`15` liên kết công cụ**.
- **Kiểm chứng & Sao lưu GĐ8.1:** Live HTTP 206 Range Streaming + phụ đề song ngữ (`127.0.0.1:8000`) **`10/10 PASS`** | Backup & Restore đa loại (`DB + MP4 + VTT + JSON`) **PASS** (`D:\đồ án\backups\edusuggest_g81_batch1_20261211_161541`, `SHA-256: 44BE0E47F1105DAC2FBB8B63E95C8BAAB4D627C69379A90D16E8329D0FAA4257`, `93` mục).
- **Báo cáo đầy đủ:** [EDUSUGGEST_G81_CONTENT_AND_VIDEO_UPGRADE_REPORT.md](EDUSUGGEST_G81_CONTENT_AND_VIDEO_UPGRADE_REPORT.md).

## GĐ8 — Chất lượng nội dung, Minh chứng thuật toán & Sẵn sàng bảo vệ đồ án — 2026-12-11

- **Trạng thái:** **`FROZEN FOR GRADUATION DEFENSE — TECHNICAL & OPERATIONAL CORE PASS` (DB `EduSuggest`, Alembic `a3b4c5d6e7f8`, `48` bảng, đóng băng UI & tính năng mới; `0` migration, `0` thao tác Git, `0` sửa `.env`, `0` dữ liệu giả).**
- **Kiểm toán 120 khóa học (`421` bài học):** Nhóm A (đạt chuẩn video + quiz duyệt) `2` (`#181, #191`); Nhóm B (nội dung tốt, gồm `#9, #124, #208` có video nội bộ + 11 đề `DRAFT` và 96 khóa công khai) `99`; Nhóm C (sơ sài) `0`; Nhóm D (chưa duyệt/chưa công khai: `13 NEEDS_REVISION`, `6 REJECTED`) `19`.
- **Kiểm chứng Streaming & Bản quyền:** `37` MP4 (`2,451.6 MB`), `68` phụ đề WebVTT; live HTTP 206 Range Streaming (`BH#615`, `Range: bytes=0-1023`, `2` track phụ đề) **PASS**; 4 khóa miễn phí (`#191, #181, #124, #208`) tuân thủ CC BY-NC-SA, khóa trả phí `#9` (`799.000 đ`) dùng nguồn FOSDEM (CC BY).
- **Benchmark thuật toán (snapshot `834a99ec3a1f90b4`):** `P@5=0.9767`, `R@5=0.5220`, `F1@5=0.6690`, `NDCG@5=0.9850`, `MRR=1.0000`, `Coverage@5=77.2%` (`Coverage@10=84.2%`), `Cold=884.9ms`, `Warm=42.2ms`, `P95=48.9ms`, `HiddenLeaks=0`; Course Similarity 5 kịch bản (Exact `DUPLICATE_REVIEW`, Self-Exclude `NONE`, Paraphrase `HIGH`, Same-Title-Diff-Curriculum `RELATED`, Unrelated `NONE`) **PASS**.
- **Tài liệu bảo vệ & Báo cáo GĐ8:** [EDUSUGGEST_UTE_DEFENSE_PACKAGE.md](docs/defense/EDUSUGGEST_UTE_DEFENSE_PACKAGE.md) (kiến trúc, ERD 48 bảng, Use Case 4 Actor, 3 Sequence Diagrams, mô hình TF-IDF/Cosine) và [EDUSUGGEST_G8_CONTENT_QUALITY_AND_DEFENSE_READINESS.md](EDUSUGGEST_G8_CONTENT_QUALITY_AND_DEFENSE_READINESS.md).

## GĐ7.9 — Final Acceptance & Graduation Project Readiness — 2026-12-11

- **Trạng thái tổng hợp (phân loại 4 cấp độ trung thực):**
  - **OPERATIONAL PASS:** Hệ thống lõi 4 Actor (`USER/PROVIDER/EXPERT/ADMIN`), Assignment Worker bền vững (`prod-assignment-worker-01`), bộ script vận hành chuẩn hóa (`scripts/start|status|stop_edusuggest_official.ps1`, đã kiểm chứng khởi động lại PASS), Recommendation & Course Similarity Engine (benchmark snapshot `834a99ec3a1f90b4`: `83.0ms` avg, coverage `84.2%`, `0` rò rỉ khóa ẩn), Marketplace VNPAY Sandbox (`marketplaceEnabled=True`, `paymentMode=SANDBOX`).
  - **TECHNICAL PASS · USER ACTION REQUIRED:** M4 Revenue Sharing (chờ giao dịch Sandbox mới sau M4 trên khóa có chuyên gia thẩm định hợp lệ), 11 đề quiz `DRAFT` (`#9, #124, #208`), 9 khóa `NEEDS_REVISION` (`#28, #31, #128, #135, #147, #171, #183, #194, #205`), 7 hồ sơ Chuyên gia `DRAFT`.
  - **TECHNICAL PASS · BLOCKED:** M6 Google Authentication chờ chủ dự án cung cấp `GOOGLE_CLIENT_ID` thật vào `.env`.
- **Xử lý P0 bằng chứng nguồn gốc 7 nhiệm vụ phân công:** Đã xác minh 7 khóa `#128..#205` là dữ liệu nạp sẵn (`ngayTao == ngayCapNhat`) và 13 `official_expert_*` là chuyên gia mô phỏng (`official_dataset_v2_research_provenance_snapshot.json`); đã siết fail-closed `admin_recover_course_queue_job`, hủy bảo toàn lịch sử `7` phân công (`CANCELLED`) và chuyển `7` khóa sang `NEEDS_REVISION` kèm thông báo nhà phát triển.
- **Kiểm chứng cuối cùng:** Single-Pass Full Backend Regression **`298/298 PASS`** (`115.49s`, `0` failed/errors/skipped/xfailed) | `vite build` **PASS** (`2.15s`) | Backup & Restore verify **PASS** (`D:\đồ án\backups\edusuggest_g79_final_20261211_152852`, `SHA-256: 8C7410EBCB6075DA8B959D274566297D1A3DA7DCA058E3F910DFCBA032C6A7B6`, `266` mục).
- **Báo cáo bàn giao cuối cùng:** [EDUSUGGEST_G79_FINAL_ACCEPTANCE_REPORT.md](EDUSUGGEST_G79_FINAL_ACCEPTANCE_REPORT.md).

## GĐ7.8 — Hoàn thiện toàn diện PROVIDER, EXPERT & ADMIN — 2026-12-11

- **Trạng thái:** **`LIVE & VERIFIED ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic single head `a3b4c5d6e7f8`, `48` bảng, `0` migration mới, `0` sửa `.env`, `0` thao tác Git, `0` dữ liệu giả; `prod-assignment-worker-01` đang chạy trực tiếp; báo cáo đầy đủ tại [EDUSUGGEST_G78_FINAL_SYSTEM_COMPLETION.md](EDUSUGGEST_G78_FINAL_SYSTEM_COMPLETION.md)).**
- **P0 đã xử lý dứt điểm:**
  - Khắc phục HTTP 404 trên `/provider/dashboard` ([ProviderDashboard.vue](frontend/src/views/provider/ProviderDashboard.vue): `/provider/sales/overview` → `/provider/sales/summary` + đúng trường `doanhThuThuanLive`/`doanhThuThuanSandbox`/`tongLuotBan`).
  - Khắc phục HTTP 404 trên `/admin/dashboard` ([AdminDashboard.vue](frontend/src/views/admin/AdminDashboard.vue): `/admin/assignment-queue` → `/admin/assignments/queue/health`).
  - Hàng đợi phân công & Worker: `7/7` khóa Nhóm A đã tự động phân công cho `7` chuyên gia `VERIFIED`, `2/2` khóa Nhóm B (`#28, #31`) chuyển `NEEDS_REVISION` kèm thông báo nhà phát triển, `missingQueueTotal: 9 → 0`.
- **P1 & P2 đã hoàn thiện trên 3 Actor:**
  - Bổ sung phân trang chuẩn (`10/20/50/100` dòng/trang) cho [ProviderMaterialsView.vue](frontend/src/views/provider/ProviderMaterialsView.vue), [ReviewHistory.vue](frontend/src/views/reviewer/ReviewHistory.vue), [AdminManagementView.vue](frontend/src/views/admin/AdminManagementView.vue) (tất cả 6 tài nguyên), [AdminVisibility.vue](frontend/src/views/admin/AdminVisibility.vue), [AdminSpecialtiesView.vue](frontend/src/views/admin/AdminSpecialtiesView.vue), [AdminToolsView.vue](frontend/src/views/admin/AdminToolsView.vue).
  - Loại bỏ toàn bộ enum kỹ thuật thô (`INTERMEDIATE`, `BEGINNER`, `ADVANCED`, `ALL_LEVELS`, `VISIBLE`, `HIDDEN`, `CONFIRMED`, `PENDING`, `APPROVED`, `REJECTED`, `NEEDS_REVISION`) trên giao diện PROVIDER, EXPERT và ADMIN.
- **Kiểm chứng:** Full Backend Regression **`298/298 PASS`** (sau đồng bộ 5 file test fixture với `a3b4c5d6e7f8`/48 bảng & FK teardown M4) | Targeted Assignment Tests **`7/7 PASS`** | `vite build` **PASS** (`2.15s`) | Live Multi-Viewport Browser E2E (`320px`, `768px`, `1440px`, `1920px`) **PASS** (`0` HTTP 4xx/5xx, `0` console error, `0px` overflow).

## Xử lý triệt để Hàng đợi Phân công & Khôi phục Hệ thống Kiểm duyệt Tự động — 2026-12-11

- **Trạng thái:** **`LIVE & VERIFIED ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic single head `a3b4c5d6e7f8`, `48` bảng, `0` migration mới, `0` sửa `.env`, `0` thao tác Git, `0` dữ liệu giả; `prod-assignment-worker-01` đang chạy trực tiếp và đã phân công `7/7` khóa học hợp lệ; giữ nguyên `100%` dữ liệu tài chính/VNPAY Sandbox/quyền học/hoa hồng).**
- **Sao lưu tiền phục hồi & Diễn tập cô lập:**
  - Backup: `D:\đồ án\backups\assignment_recovery_20261211_140728\EduSuggest_pre_recovery_20261211_140728.dump` (`374,043 bytes`, `SHA-256: 4C8448B1E08E60B98138134071F1846AEB879A9C3C6DD7CC16102B942CBBE6D5`).
  - Restore verify trên `edusuggest_assign_rehearsal`: `('edusuggest_assign_rehearsal', 'a3b4c5d6e7f8', 48, 120, 421, 13)` — PASS.
- **Sửa nguyên nhân gốc & Khôi phục dữ liệu tồn đọng:**
  - **Root cause:** (1) 7 khóa học Nhóm A (`#128, #135, #147, #171, #183, #194, #205`) có `trangThaiDuyet=PENDING`, `soVongKiemDuyetHienTai=1` nhưng thiếu job `HangDoiPhanCong`; (2) 2 khóa Nhóm B (`#28, #31`) ở trạng thái `PENDING` với `soVongKiemDuyetHienTai=0` từ trước khi bật hàng đợi; (3) Backend `8000` chưa bật cờ runtime `AUTO_ASSIGNMENT_WORKFLOW_ENABLED=True` và `prod-assignment-worker-01` chưa chạy.
  - **Sửa nguyên tử tại [workflow_service.py](backend/service/workflow_service.py):** `submit_provider_course` và `submit_provider_material` bọc `try/except: db.rollback(); raise` đảm bảo nếu `enqueue_assignment_job` lỗi sẽ rollback toàn bộ giao dịch, không bao giờ commit `PENDING` treo thiếu hàng đợi.
  - **API điều phối & khôi phục mới ([assignment_lifecycle_service.py](backend/service/assignment_lifecycle_service.py), [assignments.py](backend/api/assignments.py)):** `GET /api/admin/assignments/queue/health` (đọc PID & JSONL heartbeat thật của worker), `POST /api/admin/assignments/queue/recover-course/{course_id}` (fail-closed chặn `vong=0`), `POST /api/admin/assignments/queue/request-resubmit/{course_id}` (chuyển `NEEDS_REVISION` + gửi `ThongBao` cho Nhà phát triển khóa học), `GET /api/admin/assignments/candidates` (xem trước chuyên gia đủ điều kiện & lý do loại).
  - **Kết quả trên `EduSuggest`:** Khôi phục `7/7` khóa Nhóm A (`#128, #135, #147, #171, #183, #194, #205`) → `prod-assignment-worker-01` tự động phân công `7/7` cho `7` chuyên gia `VERIFIED` (`diemPhuHop` `93.00–100.00`); chuyển `2/2` khóa Nhóm B (`#28, #31`) sang `NEEDS_REVISION` kèm thông báo nhà phát triển; `missingQueueTotal: 9 → 0`; `DonHang(13)`, `ThanhToan(13)`, `DangKyKhoaHoc(157)`, `PhanChiaDoanhThu(0)`, `DanhGiaChuyenGia(20)` bất biến 100%.
- **Giao diện Quản trị viên ([AdminReviewMonitor.vue](frontend/src/views/admin/AdminReviewMonitor.vue), [adminPhase3ApiService.js](frontend/src/service/adminPhase3ApiService.js)):** Bổ sung thanh trạng thái Assignment Worker thật + 7 chỉ số hàng đợi, hành động khôi phục/yêu cầu gửi lại theo nguyên nhân, modal xem chuyên gia phù hợp, nút thao tác `whitespace-nowrap` trên 1 hàng.
- **Kiểm chứng:** Targeted Tests trên `edusuggest_assign_rehearsal` **`7/7 PASS`** | `vite build` **PASS** (`4.74s`) | Live `/admin/reviews` Browser E2E **PASS** (`7` dòng `Đã phân công`, Worker `Đang hoạt động`, modal chuyên gia PASS).

## Khôi phục đầy đủ chức năng Học viên (USER) & Tối ưu Dashboard Học viên Information-first — 2026-12-11

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest` giữ nguyên Alembic single head `a3b4c5d6e7f8`, `48` bảng, `0` migration mới, `0` sửa `.env`, `0` thao tác Git, `0` dữ liệu giả; giữ nguyên 100% PROVIDER/EXPERT/ADMIN/Login/Register/Recommendation/VNPAY/M4).**
- **Nguyên nhân & Khôi phục đầy đủ chức năng Học viên (Wishlist & Giỏ hàng):**
  - Xác định nguyên nhân biểu tượng Yêu thích & Giỏ hàng bị ẩn: tiến trình Backend `8000` trước đó khởi động thiếu bộ cờ runtime Marketplace Sandbox (`COMMERCE_ENROLLMENT_GATE_ENABLED=True`, `PAYMENT_MODE=SANDBOX`, `VNPAY_SANDBOX_ENABLED=True`, `ALLOW_PRODUCTION_VNPAY_SANDBOX=True`), khiến `GET /api/commerce/capabilities` trả `marketplaceEnabled: false`.
  - Đã khôi phục cấu hình runtime chính thức trên Backend `8000` (`marketplaceEnabled: true`, `enrollmentGateEnabled: true`, `vnpaySandboxEnabled: true`, `mockPaymentEnabled: false`, `paymentMode: SANDBOX`, `PAYMENT_RECONCILIATION_WORKER_ENABLED=False`).
  - Cập nhật [UserHeader.vue](frontend/src/components/user/UserHeader.vue): hiển thị rõ icon **Yêu thích** (tim + badge số lượng, từ `360px` trở lên) và **Giỏ hàng** (badge số lượng) trên Header desktop/tablet, bổ sung liên kết **Danh sách yêu thích** & **Giỏ hàng** kèm số lượng trong menu tài khoản và ngăn kéo điều hướng mobile (`Menu di động`) để không mất trên màn hình `320px`/`375px`.
- **Nâng cấp Dashboard Học viên theo hướng Information-first:**
  - **Backend read-only ([user_dashboard_service.py](backend/service/user_dashboard_service.py)):** bổ sung danh sách `viecCanHoanThanh` (ưu tiên `QUIZ_FAILED` → `QUIZ_READY` → `VIDEO_IN_PROGRESS` → `COURSE_IN_PROGRESS` → `QUIZ_UNAVAILABLE`), đồng bộ chính xác ngưỡng mở khóa bài kiểm tra `>= 90%` từ `quiz_service.py` (không gắn nhãn chờ quiz khi video mới xem dở hoặc chưa có đề `APPROVED_ACTIVE`), bổ sung `viTriBaiHoc`, `coVideo`, `deKiemTraChuaSanSang` và `soLanLam`.
  - **Frontend ([UserDashboard.vue](frontend/src/views/user/UserDashboard.vue)):** triển khai bám sát `>= 95%` mẫu thiết kế tham chiếu chính thức (`download.svg`) trên đúng bảng màu (`#112233` Navy, `#0D9488` Teal, `#F5F7F7` Background, `#FFFFFF` Surface, `#64748B` Secondary Text, `#E2E8F0` Border, `#CCFBF1` Mint, `#D97706` Warning): Hàng 1 (`Tổng quan học tập` + lời chào + nút `Khám phá khóa học`), Hàng 2 (5 thẻ thống kê bằng nhau: `Đã đăng ký`, `Đang học` nhấn Teal, `Hoàn thành`, `Chưa bắt đầu`, `Bài kiểm tra đã đạt`), Hàng 3 tỷ lệ `65/35` `items-start` (`Tiếp tục học tập` chiều cao tự nhiên không khoảng trắng thừa + `Việc cần hoàn thành` 3 tác vụ ưu tiên mở rộng được), Hàng 4 tỷ lệ `65/35` (`Tiến độ khóa học` 4 khóa ưu tiên + `Xem tất cả →` và `Kết quả kiểm tra`), Hàng 5 (`Gợi ý dành cho bạn` 4 `CourseCard` thật + `Xem tất cả →`).
- **Kiểm chứng thực tế:**
  - **Targeted Backend Tests (`edusuggest_g711_rehearsal`):** **`8/8 PASS`** (Capabilities `marketplaceEnabled=True`, nhất quán tổng 5 chỉ số & `viecCanHoanThanh`, RBAC `403` cho PROVIDER/EXPERT/ADMIN, Wishlist thêm/idempotent/xóa/đếm, Cart thêm/xóa/đếm, ngưỡng mở khóa quiz `>= 90%` trên bài video #615, Recommendation Engine không đổi, không lộ `laDapAnDung`).
  - **Live Read-Only 6-Viewport Browser E2E (`320px`, `375px`, `768px`, `1024px`, `1440px`, `1920px` trên `http://localhost:5173/dashboard`):** **`6/6 PASS`** — `0px` horizontal overflow, `0` console errors, `0` page errors, `0` HTTP 500; xác nhận icon Giỏ hàng & Yêu thích hoạt động đầy đủ trên Desktop và Mobile Drawer.
  - **Frontend Vite Production Build:** **PASS** (`1,927 modules`).

## Tích hợp Đăng nhập & Đăng ký bằng Google (Google Identity Services — Migration M6) — 2026-12-10

- **Trạng thái:** **`READY FOR GOOGLE CLIENT ID — CODE & M6 MIGRATION LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic single head `a3b4c5d6e7f8` — nâng từ `f2a3b4c5d6e7`, `48` bảng, `0` tài khoản Google giả, `0` thao tác Git, `0` ghi đè `.env`).**
  - **Lưu ý trung thực:** chưa có `GOOGLE_CLIENT_ID` thật trong `.env` chính thức (`GOOGLE_AUTH_ENABLED=False`), do đó **chưa đánh dấu live Google E2E PASS** — chờ người dùng cấu hình Google Cloud Console và thêm Client ID thật để nghiệm thu 1 lượt đăng nhập Google thực tế trên trình duyệt.
- **Sao lưu tiền M6:** [EduSuggest_pre_m6.dump](backups/phase77-pre-m6-20261210/EduSuggest_pre_m6.dump) (`SHA-256`: `B664007546B3E8D2B2818C061F6288C5D667231C5FA08DA24D8273E816561A4D`).
- **Migration M6 ([a3b4c5d6e7f8_g77_google_linked_accounts.py](backend/migrations/versions/a3b4c5d6e7f8_g77_google_linked_accounts.py), diễn tập `47 → 48 → 47 → 48` PASS trên `edusuggest_g711_rehearsal`):**
  - Bổ sung 1 bảng `TaiKhoanLienKet` (`maLienKet`, `maNguoiDung` FK `ON DELETE CASCADE`, `nhaCungCapXacThuc CHECK IN ('GOOGLE')`, `dinhDanhBenNgoai` = Google `sub`, `emailLienKet`, `ngayLienKet`; `UNIQUE(nhaCungCapXacThuc, dinhDanhBenNgoai)`, `UNIQUE(maNguoiDung, nhaCungCapXacThuc)`, 2 indexes; không lưu Access/Refresh/ID Token).
  - Cập nhật ORM [entities.py](backend/models/entities.py), [schema_guard.py](backend/config/schema_guard.py) (`REQUIRED_ALEMBIC_REVISION = "a3b4c5d6e7f8"` + `"TaiKhoanLienKet"`), [security.py](backend/utils/security.py) & [dependencies.py](backend/api/dependencies.py) hỗ trợ an toàn tài khoản Google không mật khẩu mà không mở đường bypass đăng nhập mật khẩu.
- **Backend OIDC & Bảo mật ([google_auth_service.py](backend/service/google_auth_service.py), [google_auth.py](backend/api/google_auth.py)):**
  - Xác minh Google ID Token bằng thư viện chính thức `google-auth==2.63.4` (`iss`, `aud`, `exp`, chữ ký JWKS, `sub`, `email_verified`, `nonce` dùng 1 lần, chống replay token, rate limit `20 req / 5 phút / IP`, không log token).
  - Endpoints: `GET /api/auth/google/config`, `POST /api/auth/google/challenge`, `POST /api/auth/google`, `POST /api/auth/google/register`, `POST /api/auth/google/link/confirm`, `GET /api/auth/linked-accounts`, `POST /api/auth/google/link`, `DELETE /api/auth/google/unlink`, `POST /api/auth/password/setup`.
  - Chống chiếm tài khoản: email trùng tuyệt đối **không tự gộp / không tự đăng nhập** (`NEEDS_LINK_CONFIRMATION` yêu cầu xác thực mật khẩu tài khoản hiện tại); chặn hủy liên kết Google (`400`) nếu là phương thức đăng nhập duy nhất; chặn tài khoản `LOCKED` (`403`); đăng ký lần đầu bắt buộc vai trò `USER` và xác nhận điều khoản.
- **Frontend ([googleAuthService.js](frontend/src/service/googleAuthService.js), [AuthView.vue](frontend/src/views/user/AuthView.vue), [LinkedAuthMethodsPanel.vue](frontend/src/components/shared/LinkedAuthMethodsPanel.vue), [UserProfile.vue](frontend/src/views/user/UserProfile.vue)):**
  - Tích hợp Google Identity Services chính thức (`accounts.google.com/gsi/client`, popup mode) vào giao diện Premium Minimalism 42.5/57.5 hiện tại (tự ẩn gọn khi `GOOGLE_AUTH_ENABLED=False`), kèm 2 bước xác nhận đăng ký/liên kết an toàn và khu vực **Phương thức đăng nhập** trong Hồ sơ cá nhân.
- **Kiểm chứng:** Targeted Tests trên `edusuggest_g711_rehearsal` **`14/14 PASS`** | Vite Production Build **PASS** (`1,927 modules`, `1.46s`) | Live `/login`, `/register`, `/profile` **PASS** (`0` console errors, `0px` tràn ngang).

## GĐ7.7 — Nâng cấp Dashboard Học viên & Thiết kế lại Đăng nhập/Đăng ký — 2026-12-10

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest` giữ nguyên Alembic single head `f2a3b4c5d6e7`, `47` bảng, `0` migration mới, `0` dữ liệu giả, `0` thao tác Git, `0` sửa `.env`; bảo toàn `120` khóa học, `421` bài học, `13` đơn hàng).**
- **Backend Dashboard API ([user_dashboard_service.py](backend/service/user_dashboard_service.py), [user_dashboard.py](backend/api/user_dashboard.py), đăng ký trong [main.py](backend/main.py)):**
  - Endpoint tổng hợp duy nhất: `GET /api/user/dashboard` (yêu cầu vai trò `USER`, xác định người dùng tuyệt đối từ JWT, chống IDOR, không nhận `user_id` từ client, truy vấn batch tránh N+1).
  - Nguồn dữ liệu thực tế cho từng khối:
    - **Tổng quan học tập (`tongQuanHocTap`):** `DangKyKhoaHoc` (`ACTIVE`), `BaiHoc`, `LichSuHocTap`, `LanLamBaiKiemTra` (tổng khóa đang sở hữu, đang học, hoàn thành, chưa bắt đầu, bài kiểm tra đã đạt; không suy diễn giờ học hay chuỗi ngày học giả).
    - **Tiếp tục học tập (`tiepTucHocTap`):** chọn đúng khóa/bài học gần nhất chưa hoàn thành, trả `viTriXemCuoiGiay` (không nhầm với `viTriXaNhatGiay`), gắn cờ `dangChoKiemTra` khi bài M2 chưa vượt qua quiz bắt buộc.
    - **Tiến độ & Kiểm tra kiến thức (`tienDoKhoaHoc`, `ketQuaKiemTra`):** tôn trọng cơ chế M1/M2 (xem hết video không tự hoàn thành khi quiz bắt buộc chưa đạt), phân biệt phiên bản đề `phienBan`, tuyệt đối không lộ `laDapAnDung`.
    - **Hoạt động gần đây (`hoatDongGanDay`):** chỉ tổng hợp sự kiện có mốc thời gian thật (`thoiDiemHoanThanh`, `thoiDiemNop`, `ngayDangKy`, `ngayTao` đánh giá, `ngayThanhToan` đơn PAID).
    - **Gợi ý cá nhân hóa (`goiYKhoaHoc`):** tái sử dụng nguyên vẹn `recommendation_service.recommend_courses` (TF-IDF + Cosine Similarity) kèm điểm đánh giá batch từ M5.
    - **Tiện ích & Chi tiêu học tập (`tienIchVaChiTieu`):** số lượng `YeuThich`, `DonHang PAID`, `PhuongThucThanhToan ACTIVE`, tách bạch tuyệt đối `chiTieuLive` vs `chiTieuSandbox` sau hoàn tiền hợp lệ, không tính `LEGACY` và không lộ hoa hồng nội bộ.
- **Frontend — Editorial EdTech Modernism (`#112233` Navy, `#0D9488` Teal, `#D97706` Amber, `#F8FAF9` Canvas, `#FFFFFF` White):**
  - **[UserDashboard.vue](frontend/src/views/user/UserDashboard.vue) + [userApiService.js](frontend/src/service/userApiService.js) + [LearningView.vue](frontend/src/views/user/LearningView.vue):**
    - Không gian học tập cá nhân với dải 5 chỉ số thật, khối ưu tiên **Tiếp tục học tập** điều hướng sâu `?lessonId=` mở đúng bài học và khôi phục `viTriXemCuoiGiay`, tiến độ 3 tab (`Đang học` / `Chưa bắt đầu` / `Hoàn thành`), kết quả kiểm tra kiến thức + cảnh báo bài chờ quiz, dòng thời gian hoạt động gần đây, tiện ích & chi tiêu Sandbox/Live, và lưới 4 khóa học gợi ý cá nhân hóa.
  - **[AuthView.vue](frontend/src/views/user/AuthView.vue):**
    - Thiết kế lại hoàn toàn theo chuẩn thương mại: bố cục 2 cột trên Desktop (cột nhận diện học thuật Navy bên trái + form card tập trung bên phải), bố cục 1 cột ưu tiên hiển thị ngay form trên Mobile; giữ nguyên đăng nhập bằng `tenTaiKhoan` (không chuyển sang email), nút hiện/ẩn mật khẩu, hỗ trợ Enter, chống gửi lặp, đăng ký mặc định `USER` khớp Backend, loại bỏ hoàn toàn các nút giả OAuth/Quên mật khẩu/Ghi nhớ đăng nhập; bảo toàn Argon2id, JWT, blacklist logout, `/api/auth/me`, RBAC và role routing 4 Actor.
- **Kiểm chứng thực tế GĐ7.7:**
  - **Targeted Backend Tests (`edusuggest_g711_rehearsal`):** **`10/10 PASS`** (đăng ký USER, trùng 409, sai mật khẩu 401, đăng nhập username & `/auth/me`, Dashboard trạng thái trống & non-regression Recommendation, RBAC 4 vai trò & chống IDOR, chỉ số tổng quan, tiếp tục đúng bài & `viTriXemCuoiGiay`, M2 pending quiz & chống lộ đáp án, hoạt động mốc thời gian thật, tách Sandbox/Live & không lộ hoa hồng, logout blacklist & JWT hết hạn 401).
  - **Frontend Vite Production Build:** **PASS** (`1,924 modules`, `1.63s`, `0` lỗi).
  - **Live 6-Viewport Browser E2E & Nghiệm thu trực quan (`320px`, `375px`, `768px`, `1024px`, `1440px`, `1920px`):** **`4/4` kịch bản × `6` viewport = `24/24` PASS** (`LOGIN`, `REGISTER`, `DASHBOARD_ACTIVE`, `DASHBOARD_EMPTY`) — `0` console errors, `0` page errors, `0` HTTP 500, `0px` horizontal overflow, xác minh route guard chặn `USER` truy cập `/admin/dashboard` không tạo redirect loop, đã chụp và kiểm tra trực quan 8 ảnh màn hình thực tế.
- **Tồn đọng thực tế giữ nguyên cho GĐ7.8 (không tạo dữ liệu giả):** `5` khóa học nâng cấp video GĐ7.2 (`17` video MP4 nội bộ, `34` phụ đề Việt–Anh, `85` câu hỏi), `7` hồ sơ chuyên gia `DRAFT`, `11` đề kiểm tra M2 `DRAFT`, các quyết định kiểm duyệt phiên bản video mới chưa hoàn tất.

## GĐ7.6 — Đánh giá & Chia sẻ Khóa học — Migration M5 (`f2a3b4c5d6e7`, 47 bảng) — 2026-12-10

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic single head `f2a3b4c5d6e7` — nâng từ `e1f2a3b4c5d6`, `47` bảng; `120` khóa học, `421` bài học, `13` đơn hàng / `897,000 ₫` PAID Sandbox bảo toàn 100%, `0` đánh giá giả trên `EduSuggest`, `0` thao tác Git, `0` sửa `.env`).**
- **Sao lưu tiền M5 & Kiểm chứng khôi phục:** [EduSuggest_pre_m5.dump](backups/phase76-pre-m5-20261210/EduSuggest_pre_m5.dump) (SHA-256 `42C83C13BF6F652454246771F2D6AA7F46840D03380B0491E5C2DCEFBF3D63D7`, restore verify PASS trên `edusuggest_g76_backup_verify`: `46` bảng, `120` khóa học, `13` đơn hàng, sau đó đã dọn DB tạm).
- **Migration M5 ([f2a3b4c5d6e7_g76_course_reviews.py](backend/migrations/versions/f2a3b4c5d6e7_g76_course_reviews.py), diễn tập `46 → 47 → 46 → 47` PASS trên `edusuggest_g711_rehearsal`):**
  - Bổ sung duy nhất 1 bảng `DanhGiaKhoaHoc` (tách biệt hoàn toàn với `DanhGiaChuyenGia`): `UNIQUE(maNguoiDung, maKhoaHoc)`, `CHECK(soSao BETWEEN 1 AND 5)`, `CHECK(trangThai IN ('VISIBLE', 'REMOVED', 'HIDDEN'))`, 3 indexes phục vụ truy vấn và tổng hợp `GROUP BY`, không tạo bảng thống kê trùng lặp hoặc bảng chia sẻ.
  - Cập nhật ORM [entities.py](backend/models/entities.py) & [schema_guard.py](backend/config/schema_guard.py) (`REQUIRED_ALEMBIC_REVISION = "f2a3b4c5d6e7"` + `"DanhGiaKhoaHoc"`).
- **Backend API & Quy tắc Nghiệp vụ ([course_review_service.py](backend/service/course_review_service.py), [course_reviews.py](backend/api/course_reviews.py), [workflows.py](backend/api/workflows.py)):**
  - Public: `GET /api/courses/{course_id}/reviews` (phân bố 1–5 sao, lọc theo sao, phân trang, phản hồi NPH; tuyệt đối không lộ email/SĐT) + tổng hợp theo batch `GROUP BY` (0 N+1) gắn vào `GET /api/courses` & `GET /api/courses/{course_id}` (`diemDanhGiaTrungBinh`, `soLuotDanhGia`).
  - Học viên (`USER`): `GET/PUT/DELETE /api/courses/{course_id}/reviews/me` — Backend tự xác minh `DangKyKhoaHoc = ACTIVE` + hoàn thành tối thiểu `30%` số bài học hợp lệ (bài học M2 có bài kiểm tra bắt buộc chỉ tính khi đã vượt qua quiz, không tin tiến độ Frontend); hỗ trợ chọn 1–5 sao, nhận xét tùy chọn `<= 2000` ký tự, chặn XSS/mass assignment, xử lý upsert đồng thời, cho phép gỡ khi quyền học bị thu hồi nhưng chặn tạo/sửa mới, không cho học viên sửa để vượt qua trạng thái `HIDDEN` của Quản trị viên.
  - Nhà phát triển khóa học (`PROVIDER`): `GET /api/provider/course-reviews`, `PUT/DELETE /api/provider/course-reviews/{review_id}/reply` — chỉ khóa học sở hữu (`403` cross-provider IDOR), chỉ phản hồi/sửa/xóa phản hồi, không sửa sao/nhận xét/ẩn đánh giá.
  - Quản trị viên (`ADMIN`): `GET /api/admin/course-reviews`, `PATCH /api/admin/course-reviews/{review_id}/hide` (bắt buộc lý do), `PATCH /api/admin/course-reviews/{review_id}/restore`.
  - Không thay đổi thuật toán Recommendation Engine và không ảnh hưởng phân chia doanh thu/hoa hồng M4.
- **Giao diện 4 Actor & Chia sẻ Khóa học:**
  - Học viên & Công khai: [CourseCard.vue](frontend/src/components/user/CourseCard.vue) (hiển thị điểm sao thật + số lượt hoặc `Chưa có đánh giá`, không tạo điểm giả `5.0`/`0.0`), [CourseReviewsPanel.vue](frontend/src/components/shared/CourseReviewsPanel.vue) tích hợp vào [CourseDetail.vue](frontend/src/views/user/CourseDetail.vue) & [LearningView.vue](frontend/src/views/user/LearningView.vue); nút `Chia sẻ` trên `CourseDetail.vue` dùng Web Share API + fallback sao chép clipboard chia sẻ đúng đường dẫn công khai `/courses/{id}` (không chứa JWT/ticket/private link).
  - Nhà phát triển khóa học: [ProviderCourseReviewsView.vue](frontend/src/views/provider/ProviderCourseReviewsView.vue) (`/provider/course-reviews`, gắn vào `ProviderSidebar.vue`).
  - Quản trị viên: [AdminCourseReviewsView.vue](frontend/src/views/admin/AdminCourseReviewsView.vue) (`/admin/course-reviews`, gắn vào `AdminSidebar.vue`).
  - Chuyên gia kiểm duyệt: khối tham khảo read-only trong [ReviewerAssignmentDetailView.vue](frontend/src/views/reviewer/ReviewerAssignmentDetailView.vue), tách biệt hoàn toàn với phiếu `DanhGiaChuyenGia`.
- **Kiểm chứng thực tế GĐ7.6:**
  - **Targeted Test Suite (`edusuggest_g711_rehearsal`):** **`13/13 PASS`** (chưa đăng ký, `<30%`, M2 video 100% chưa pass quiz, `>=30%`, biên sao, `>2000` ký tự, XSS, mass assignment, chỉ chọn sao, sửa & upsert đồng thời, trung bình 4.5 & phân bố & batch catalog & 0 lộ PII, gỡ & gửi lại tái sử dụng bản ghi, thu hồi quyền học chỉ cho gỡ, NPH phản hồi/xóa + `403` cross-provider + `422` sửa sao, Admin ẩn/khôi phục + `409` học viên không vượt `HIDDEN`, link chia sẻ an toàn, non-regression Recommendation & M4).
  - **Frontend Vite Production Build:** **PASS** (`1,927 modules`, `1.92s`, `0` lỗi).
  - **Live 4-Actor × 4-Viewport Browser E2E (`320px`, `375px`, `768px`, `1440px` trên `localhost:5173` & `127.0.0.1:8000`):** **`5/5` tuyến đường PASS** (`/courses`, `/courses/191` + kiểm chứng nút `Chia sẻ` sao chép đúng `/courses/191`, `/provider/course-reviews`, `/admin/course-reviews`, `/reviewer/dashboard`) — `0` console errors, `0` page errors, `0` HTTP 500, `0px` horizontal overflow (đã khắc phục tràn ngang `7px` ở `320px` trên danh sách tài liệu bài học trong `CourseDetail.vue`).
- **Tồn đọng thực tế giữ nguyên (không tự ý tạo dữ liệu giả):** `7` hồ sơ chuyên gia vẫn ở trạng thái `DRAFT`; `5` khóa học nâng cấp video GĐ7.2 & `11` bài kiểm tra M2 ở trạng thái `DRAFT` đang chờ chuyên gia kiểm duyệt thật.

## Đồng bộ Mã nguồn Chính thức sau Merge PR #8 (`main` `7c935a9`) — 2026-12-10

- **Trạng thái:** **`SYNCED & VERIFIED ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (PR #8 đã `MERGED` tại commit `7c935a9f896d90e307a5784f47622e9d111f80b6`, bao gồm merge commit `9b9e505` và commit dọn regression fixtures `20f5a7f`; thư mục chính `D:\đồ án\EduSuggest` đồng bộ fast-forward `a8d2cea..7c935a9`, không tạo merge commit thừa).**
- **Kiểm chứng nghiệm thu trên nhánh hợp nhất PR #8:** Full Backend Regression **`298/298 PASS`** (`0` failed, `0` errors, `0` skipped, `118.84s`), Financial Integrity & RBAC **`14/14 PASS`**, Alembic single head **`e1f2a3b4c5d6`** (đã chứng minh downgrade về `c3d4e5f6a7b8` & `e5f6a7b8c9d0` và upgrade liên tục qua `f6a7b8c9d0e1` + `a7b8c9d0e1f2` + M1–M4 → `46` bảng, `8/8` constraint, `1` trigger bất biến), Vite Production Build **PASS** (`1,923 modules`).
- **Kiểm chứng read-only trực tiếp trên website chính thức sau đồng bộ (`localhost:5173` / `127.0.0.1:8000`, database `EduSuggest`):**
  - **API Smoke (`12/12 PASS`):** `/api/health`, `/api/catalog/summary`, Recommendation Engine, Saved Payment Methods, M3 Learning Tools, M3 Excel Template, GĐ7.4 TF-IDF Similarity, Provider M4 Sales, Expert M4 Commissions, Admin Commerce Overview, Admin M4 Policies & Reconciliation đều `200 OK`.
  - **4-Actor Browser E2E (`10/10 PASS` ở `1440×900` & `375×812`):** `USER` (`/` & `/courses`), `PROVIDER` (`/provider/sales`), `EXPERT` (`/reviewer/commissions`), `ADMIN` (`/admin/commerce` tab *Phân chia & Chính sách*) — `0` console/page/HTTP 500 errors, `0px` overflow.
  - **Bảo toàn dữ liệu `EduSuggest`:** `e1f2a3b4c5d6` (`46` bảng) | `120` khóa học | `421` bài học | `242` tài liệu | `17` bài kiểm tra | `85` câu hỏi | `12` công cụ | `1` chính sách `v1` (`80/5/15`) | `13` đơn hàng (`897,000 ₫` PAID Sandbox) | `0` backfill | `private_storage` & `media` & `.env` bảo toàn 100%.

## GĐ7.5B — Triển khai Migration M4, Phân chia Doanh thu 3 bên & Hoa hồng Chuyên gia Kiểm duyệt — 2026-12-10

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic revision `e1f2a3b4c5d6` — nâng từ `d0e1f2a3b4c5`, `46` bảng; `13` đơn hàng / `3 PAID` = `897,000 ₫` Sandbox giữ nguyên, `0` backfill hồi tố, `0` giao dịch LIVE, `0` thao tác Git, `0` sửa `.env`).**
- **Sao lưu tiền M4 & Kiểm chứng khôi phục:** [EduSuggest_pre_m4.dump](backups/phase75b-pre-m4-20261210/EduSuggest_pre_m4.dump) (SHA-256 `53F812A16F6FB3AE645480A2D90D0781B8D73622498B3D587E94C2B3FFB5B650`, restore verify PASS trên `edusuggest_g75b_backup_verify`: `43` bảng, `13` đơn, `897,000 ₫`) + sao lưu `order_payment_service.py`, `commerce_admin_service.py`, `schema_guard.py`.
- **Migration M4 (`e1f2a3b4c5d6_g75b_revenue_sharing.py`, diễn tập `43 → 46 → 43 → 46` PASS trên `edusuggest_g711_rehearsal`):**
  - 3 bảng mới: `ChinhSachHoaHong` (`CHECK` tổng = `100.00%`, partial `UNIQUE(ngayHieuLuc) WHERE trangThai='ACTIVE'`), `QuyenHuongHoaHong` (`UNIQUE(maDanhGia)`, partial `UNIQUE(maKhoaHoc) WHERE trangThai='ACTIVE'`), `PhanChiaDoanhThu` (sổ cái bất biến chống trùng `UNIQUE(khoaChongTrung)`, trigger PostgreSQL `trg_phanchiadoanhthu_immutable` chặn mọi `UPDATE`/`DELETE`).
  - Đã cập nhật `backend/config/schema_guard.py` (`REQUIRED_ALEMBIC_REVISION = "e1f2a3b4c5d6"` + 3 bảng mới) và seed **Chính sách phiên bản 1 (`80%` Nhà phát triển / `5%` Chuyên gia / `15%` EduSuggest-UTE, `ACTIVE`, hiệu lực từ `2026-12-10 14:05:07 UTC`, không hồi tố)**.
- **Dịch vụ & Tích hợp nguyên tử (`backend/service/revenue_sharing_service.py`, `backend/api/revenue_sharing.py`):**
  - Tính toán hoàn toàn bằng `Decimal` VND (`ROUND_HALF_UP`, phần dư `±1 ₫` về `PLATFORM`, sai số `0 ₫`, không dùng `float`). Phương án A khi thiếu chuyên gia đủ điều kiện: `80% / 0% / 20%` kèm `lyDoKhongCoChuyenGia = 'NO_ELIGIBLE_EXPERT'`.
  - Tích hợp nguyên tử trong transaction tại `order_payment_service._apply_verified_callback()`, `commerce_admin_service.admin_resolve_reconciliation_activate()`, `commerce_admin_service._finalize_confirmed_refund()` (không đảo ngược khi hoàn `DUPLICATE_CHARGE` / `EXCESS_PAYMENT` / `PARTIAL_OVERCHARGE`, có giới hạn lũy kế `<=` số gốc), và `assignment_lifecycle_service.submit_assignment_decision()` + `workflow_service.decide_course()` (cấp `QuyenHuongHoaHong` khi `APPROVED`, chặn xung đột lợi ích COI).
  - Neo tra cứu chính sách & quyền hưởng theo `order.ngayTao` nên callback đến muộn không làm thay đổi tỷ lệ hoặc chuyên gia đã xác lập.
- **Giao diện 3 Actor (tách tuyệt đối `SANDBOX` vs `LIVE`, không ví điện tử/rút tiền, không hiển thị cho Học viên):**
  - Chuyên gia: [ReviewerCommissionsView.vue](frontend/src/views/reviewer/ReviewerCommissionsView.vue) (`/reviewer/commissions`, gắn vào `ReviewerSidebar.vue`).
  - Nhà phát triển khóa học: mở rộng [ProviderSalesView.vue](frontend/src/views/provider/ProviderSalesView.vue) (phân tách trước M4 / sau M4, cột thu nhập NPH / hoa hồng CG / nền tảng).
  - Quản trị viên: mở rộng [AdminCommerceView.vue](frontend/src/views/admin/AdminCommerceView.vue) (tab *Phân chia & Chính sách*: quản lý phiên bản chính sách, đối soát chênh lệch `0 ₫`, hoa hồng theo chuyên gia, danh sách khóa chưa có chuyên gia đủ điều kiện).
- **Kiểm chứng thực tế GĐ7.5B:**
  - **Financial Integrity & RBAC Test Suite (`edusuggest_g711_rehearsal`):** **`14/14 PASS`** (Policy v1 & `CHECK sum=100`, làm tròn `199,999`/`333,333`/`1 ₫`, COI & non-APPROVED, đơn đa khóa + Phương án A + snapshot giá, replay IPN 3 lần, rollback nguyên tử, IPN đồng thời 2 luồng, đơn hết hạn, đổi chính sách & kiểm duyệt lại khi đơn `PENDING`, hoàn tiền `DUPLICATE_CHARGE`/`UNKNOWN`/một phần lũy kế, trigger bất biến chặn `UPDATE`/`DELETE`, tách `SANDBOX`/`LIVE`, đối soát Admin chênh lệch `0 ₫`, FastAPI RBAC & IDOR 4 vai trò).
  - **Frontend Vite Production Build:** **PASS** (`1,920 modules`, `2.06s`, `0` lỗi).
  - **Live Chrome E2E (`127.0.0.1:5173` & `127.0.0.1:8000`, `1440px` & `375px`):** **PASS** (0 console/page/HTTP 500 errors, `0px` overflow).
  - **Lưu ý thực tế chưa tự động thay đổi:** Khóa trả phí `#9` (`799,000 ₫`) chưa có quyết định kiểm duyệt lại cho bản video FOSDEM mới; `7` tài khoản chuyên gia không mô phỏng trên `EduSuggest` vẫn ở trạng thái `DRAFT` (giữ nguyên, không tự xác minh).

## GĐ7.5A — Thiết kế Phân chia Doanh thu & Hoa hồng Chuyên gia Kiểm duyệt (Dừng tại Cổng Phê duyệt M4) — 2026-12-10

- **Trạng thái:** **`DESIGN COMPLETE — DỪNG TẠI CỔNG PHÊ DUYỆT MIGRATION M4` (DB `EduSuggest` giữ nguyên Alembic `d0e1f2a3b4c5`, `43` bảng; `0` migration mới, `0` thay đổi dữ liệu tài chính/VNPAY, `0` thao tác Git, `0` sửa `.env`).**
- **Báo cáo thiết kế duy nhất (14 mục đầy đủ):** [EDUSUGGEST_G75A_REVENUE_SHARING_AND_EXPERT_COMMISSION_DESIGN.md](docs/reports/EDUSUGGEST_G75A_REVENUE_SHARING_AND_EXPERT_COMMISSION_DESIGN.md).
  - **Số liệu thực tế `EduSuggest`:** `101` khóa `APPROVED` (`20` khóa có `DanhGiaChuyenGia.trangThai = 'APPROVED'`, `81` khóa chưa có); `13` đơn hàng (`3 PAID` = `897,000 ₫`, `4 EXPIRED`, `6 PENDING` — 100% `SANDBOX`, `0 LIVE`); `0` `HoanTienNgoaiLe`; khóa `#9` (`799,000 ₫`) có `DanhGiaChuyenGia #11` cũ (`2026-11-21`, `maChuyenGia = 8`), chưa có quyết định duyệt lại cho 5 video FOSDEM & 25 câu M2 mới.
  - **Thiết kế M4 tối giản (`43 → 46` bảng, chưa triển khai):** 3 bảng `ChinhSachHoaHong`, `QuyenHuongHoaHong`, `PhanChiaDoanhThu` (sổ cái bất biến chống trùng `UNIQUE(khoaChongTrung)`, làm tròn `Decimal` VND phần dư `±1 ₫` về Nền tảng, không backfill hồi tố, tách biệt tuyệt đối `SANDBOX`/`LIVE`, không ví điện tử/rút tiền tự động).
  - **Điểm tích hợp xác minh thực tế:** `order_payment_service._apply_verified_callback()` + `commerce_admin_service.admin_resolve_reconciliation_activate()` (nguyên tử trong transaction `FOR UPDATE`, không dùng Return URL) và `commerce_admin_service._finalize_confirmed_refund()` (không trừ nhầm khi hoàn `DUPLICATE_CAPTURE`).
- **Kiểm tra & gia cố bổ sung GĐ7.4 (`5/5 PASS` trên `edusuggest_g711_rehearsal`):** Siết quyền `GET /api/expert/courses/{course_id}/similarity` theo nhiệm vụ kiểm duyệt/đánh giá thực tế (`403` cho chuyên gia không được phân công, `200` cho chuyên gia được phân công & Admin), chống dò `hiddenSimilarCount` trên truy vấn ngắn (`< 10` token trả `0`), bổ sung log kiểm tra tương đồng tại `POST /api/provider/courses/{course_id}/submit`, xác nhận Recommendation Engine không hồi quy (`200 OK`).

## GĐ7.4 — Cảnh báo Khóa học có Nội dung Tương tự bằng TF-IDF & Cosine Similarity — 2026-12-03

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, giữ nguyên Alembic `d0e1f2a3b4c5`, `43` bảng, `0` migration mới, `0` thay đổi Recommendation Engine, `0` thao tác Git, `0` sửa `.env`, `0` dữ liệu giả).**
- **Kiến trúc & Công thức tính điểm (`backend/service/course_similarity_service.py`, `ALGORITHM_VERSION = tfidf-cosine-field-weighted-v1.0`):**
  - Tách hoàn toàn khỏi `recommendation_service.py`. Chỉ sử dụng 5 nhóm trường nội dung học thuật (không dùng học phí, danh tính Nhà phát triển, doanh thu hay số học viên): **Tiêu đề (`30%`)**, **Chương trình bài học (`25%`)**, **Mô tả (`20%`)**, **Mục tiêu & Tiên quyết (`15%`)**, **Kết quả đạt được (`10%`)**; tự động chuẩn hóa lại trọng số trên các trường đang có dữ liệu khi khóa nháp chưa đủ trường.
  - Chuẩn hóa tiếng Việt + giữ nguyên thuật ngữ kỹ thuật (`C++ → cpp`, `C# → csharp`, `Node.js`, `Vue.js`, `PostgreSQL`, `REST API`, `Docker`, ...) + lọc bỏ cụm văn bản hướng dẫn lặp lại (boilerplate); tính **Sublinear TF × Smooth IDF trên cùng không gian từ vựng dùng chung (shared vocabulary)** + chuẩn hóa L2 + Cosine Similarity (`[0.0, 1.0]`, xử lý an toàn vector rỗng `0.0`, không `NaN`/`Infinity`).
  - **Ngưỡng cảnh báo đã kiểm chứng thực nghiệm:** `< 60%` (`NONE`), `60%–<75%` (`RELATED`), `75%–<90%` (`HIGH`), `≥ 90%` (`DUPLICATE_REVIEW`). Không kết luận đạo văn, không chặn lưu bản nháp.
  - **Cache corpus an toàn:** Cô lập theo database (`_MAX_CACHED_DATABASES = 8`, `RLock`), dấu vân tay nội dung `md5(string_agg(...))` trên cả `KhoaHoc` & `BaiHoc` (tự động làm mới khi tạo/sửa khóa học, import Excel, sửa bài học, đổi trạng thái).
- **API & Bảo mật (`backend/api/course_similarity.py`):**
  - `POST /api/provider/courses/check-similarity` (`PROVIDER` JWT, chống IDOR khi gửi `maKhoaHoc` của đơn vị khác `403`, tự loại trừ khóa đang sửa; ẩn hoàn toàn chi tiết khóa riêng tư của đơn vị khác và chỉ trả `hiddenSimilarCount`).
  - `GET /api/expert/courses/{course_id}/similarity` (`EXPERT`/`ADMIN` JWT, hiển thị đầy đủ phân tích thành phần tương đồng hỗ trợ quyết định kiểm duyệt).
- **Thực nghiệm trên 120 khóa học thực tế ([g74-similarity-experiment.json](docs/reports/g74-similarity-experiment.json)):**
  - **Hiệu năng đo thực tế:** Cold `205.54 ms`, **Warm p50 `16.85 ms`**, **Warm p95 `19.47 ms`** (nhanh hơn 15× mục tiêu `300 ms`), Warm max `19.93 ms`.
  - **So sánh Có trọng số (`30/20/15/25/10`) vs Không trọng số trên 10 tình huống:** Cấu hình có trọng số đạt **`0` false positive, `0` false negative** (phát hiện đúng diễn đạt lại `#9` `68.3% RELATED` và văn bản Việt–Anh FastAPI `#6` `62.8% RELATED`, trong khi không trọng số bỏ sót ở `54.5%` và `40.1%`; không báo nhầm tiêu đề giống nhưng giáo trình khác `41.4%`, cùng công nghệ khác trình độ `37.3%`, khác mục tiêu `0.0%`, boilerplate `27.4%`, vector rỗng `0.0%`, tự loại trừ `#9` → `#149` `44.3%`).
- **Giao diện & Kiểm chứng:**
  - Tích hợp `CourseSimilarityPanel.vue` vào `ProviderCourseEditor.vue` (debounce `650ms` + `AbortController` hủy request cũ, không chặn lưu nháp), `ProviderCourseImportView.vue` (kiểm tra tương đồng ngay trên bản xem trước Excel), và `ReviewerAssignmentDetailView.vue`.
  - **Targeted Tests + Live Chrome E2E:** **`14/14 PASS`** (`8/8` backend API/RBAC/IDOR/privacy/cache/Recommendation non-regression + `6/6` Chrome E2E live trên `/provider/courses/create` phát hiện `#9`, `0px` overflow trên cả 4 viewport `320px`, `375px`, `768px`, `1440px`, `0` console/page/HTTP 500 errors).
  - **Frontend Vite Production Build:** **PASS** (`1,918 modules`, `0` lỗi).

## GĐ7.3 — Migration M3 (Công cụ Hỗ trợ Học tập), Import Khóa học bằng Excel `.xlsx` (Loại bỏ hoàn toàn ZIP) & Sửa Số liệu Trang chủ — 2026-12-03

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic revision `d0e1f2a3b4c5` — nâng từ `c9d0e1f2a3b4`, `43` bảng, `120` khóa học, `421` bài học; `0` thao tác Git, `0` sửa `.env`, `0` dữ liệu giả, `0` ZIP import).**
- **Sao lưu & Diễn tập M3 trước khi ghi:** [EduSuggest_pre_m3.dump](backups/phase73-pre-m3-20261203/EduSuggest_pre_m3.dump) (`326,173 bytes`, SHA-256 `DE00A3EB77D9AA8D61223D29C19B0745AE678F357A5DA0FABFB2BC66F9C6ED8C`, restore verify PASS trên `edusuggest_g73_backup_verify`). Migration **M3** (`d0e1f2a3b4c5_g73_learning_tools.py` — 2 bảng `CongCuHocTap`, `LienKetCongCuHocTap` đầy đủ FK/CHECK/partial UNIQUE/index) đã diễn tập `upgrade → downgrade → re-upgrade` **100% PASS** trên `edusuggest_g711_rehearsal`, cập nhật `schema_guard.py` (`d0e1f2a3b4c5`) và kiểm tra tương thích worker production `--once` (`WorkerExit=0`, `claimed=0`).
- **Nghiệp vụ 1 — Công cụ hỗ trợ học tập (`CongCuHocTap` & `LienKetCongCuHocTap`):**
  - Đã nạp **`12` công cụ chính thức** (`Visual Studio Code`, `Python`, `GCC`, `PostgreSQL`, `pgAdmin 4`, `Docker`, `Git`, `Wireshark`, `Node.js`, `Postman`, `Java`, `IntelliJ IDEA`) và **`10` liên kết thực tế** cho 5 khóa đạt chuẩn (`#191`, `#181`, `#208`, `#124`, khóa trả phí `#9`).
  - API 4 Actor (`api/learning_tools.py`, `service/learning_tool_service.py`): Public/Learner (`GET /api/courses/{id}/tools`), Provider (`GET /api/provider/learning-tools`, `GET/POST/DELETE /api/provider/courses/{id}/tools`), Expert (`GET /api/expert/courses/{id}/tools`), Admin (`GET/POST/PUT/PATCH/DELETE /api/admin/learning-tools`, chặn `409` khi xóa công cụ đang có liên kết).
  - Giao diện 4 Actor: `CourseToolsPanel.vue` (nhãn Bắt buộc/Khuyến nghị, phiên bản, trang tải chính thức, hướng dẫn, nút **Sao chép** lệnh cài đặt) gắn vào `CourseDetail.vue`, `LearningView.vue`, `ReviewerAssignmentDetailView.vue`; `ProviderCourseToolsManager.vue` trong `ProviderLessonManager.vue`; `AdminToolsView.vue` (`/admin/learning-tools`) trong `AdminSidebar.vue`.
- **Nghiệp vụ 2 — Import khóa học bằng Excel `.xlsx` (Loại bỏ hoàn toàn ZIP):**
  - API (`api/course_import.py`, `service/course_excel_import_service.py`, `openpyxl 3.1.5` trong `backend/venv`): `GET /api/provider/courses/import/template` (tạo mẫu `.xlsx` 6 sheet `KhoaHoc`, `BaiHoc`, `CauHoi`, `LuaChon`, `CongCu`, `HuongDan`), `POST /api/provider/courses/import/validate` (kiểm tra định dạng thực `.xlsx`, chặn `.zip` & macro `vbaProject.bin`, giới hạn 5 MB nén / 25 MB giải nén / 500 dòng/sheet, chặn HTML/script & công thức Excel, trả lỗi chi tiết `{sheet, row, column, message}` + `preview` + `idempotencyKey`), `POST /api/provider/courses/import/commit` (giao dịch nguyên tử rollback toàn bộ khi lỗi, chống trùng bằng `idempotencyKey`, chỉ tạo `DRAFT/HIDDEN` & đề M2 `DRAFT`, không tự công khai).
  - Giao diện `ProviderCourseImportView.vue` (`/provider/courses/import-excel`, nút **Nhập từ Excel (.xlsx)** trên `ProviderCourseList.vue`) điều hướng sang `ProviderLessonManager.vue` để upload riêng MP4/VTT/PDF/ảnh bìa.
- **Sửa số liệu trang chủ & nhãn tiếng Việt (Mục 13):** Bổ sung `GET /api/catalog/summary` trả tổng thực tế không bị giới hạn `limit=100` (`24` danh mục, **`101` khóa học `APPROVED/VISIBLE`** trên `120` tổng, **`226` tài liệu `APPROVED/VISIBLE`** trên `242` tổng) cho `UserHome.vue`; chuyển nhãn `TEXT` → `Văn bản` trong `MaterialCard.vue`.
- **Kiểm chứng thực tế GĐ7.3:**
  - **GĐ7.3 Targeted Tests + Live Chrome E2E (`edusuggest_g711_rehearsal` & `127.0.0.1:5173`):** **`22/22 PASS`** (M3 schema `43` bảng, catalog summary `101`/`226`, RBAC 4 Actor, chặn xóa công cụ đang liên kết `409`, tải `.xlsx` mẫu, chặn `.zip` `409`, lỗi chi tiết theo dòng/cột, rollback khi lỗi, import hợp lệ tạo `DRAFT/HIDDEN`, chống trùng `idempotentReplay=True`, Trang chủ hiển thị `101`, `#9` hiển thị Công cụ + nút Sao chép, `0px` overflow cả `1440px` & `375px`, `0` console/page/HTTP 500 errors).
  - **Frontend Vite Production Build:** **PASS** (`1,917 modules`, `1.63s`, `0` lỗi).
- **Blocker thực tế còn lại:** Chưa có tài khoản chuyên gia không mô phỏng hoàn thiện hồ sơ & xác minh trên UI để chạy phiên duyệt thực tế cho 5 khóa đạt chuẩn kỹ thuật (và chuyển trạng thái kiểm duyệt hợp lệ cho 6 đề `APPROVED_ACTIVE` cũ của `#191`, `#181`).

## GĐ7.2.2 — Mở rộng Đợt 3 (5 Khóa Chuẩn Kỹ thuật gồm Khóa Trả phí `#9`), Phụ đề Song ngữ Việt–Anh & Khôi phục Worker Phân công Production — 2026-12-03

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic `c9d0e1f2a3b4`, `41` bảng, `120` khóa học, `421` bài học; `0` thao tác Git, `0` sửa `.env`, `0` dữ liệu giả, `0` tự động enqueue 9 khóa `PENDING`).**
- **Sao lưu & kiểm chứng khôi phục trước Đợt 3:** [EduSuggest_pre_batch3.dump](backups/phase722-pre-batch3-20261203/EduSuggest_pre_batch3.dump) (`311,813 bytes`, SHA-256 `57FA8AD13894C02FAAF2776CBA563D7CB563A54FE2159C7FCF2AFD9933CCA81C`), restore verify PASS trên `edusuggest_g722_backup_verify` (`41` bảng, `120` khóa, `421` bài), kèm `private-videos-manifest.json`. Đã dọn an toàn `4.46 GB` tệp raw tạm sau nghiệm thu (`D:` còn `245.25 GB` trống).
- **Tổng hợp kết quả khóa học & học liệu sau Đợt 3:**
  - **Tổng số khóa đạt chuẩn kỹ thuật GĐ7.2:** **`5` khóa hoàn chỉnh** (`4` miễn phí + **`1` khóa trả phí thương mại `799,000 ₫`**) — **`17` video MP4 nội bộ duy nhất (`1,190.4 MB` sau tối ưu từ `~3.49 GB` nguồn gốc, H.264/AAC `+faststart`)**, **`17` phụ đề Tiếng Việt (`.vi.vtt`)**, **`17` phụ đề Tiếng Anh (`.en.vtt`)**, **`17` đề kiểm tra M2 / `85` câu hỏi (`80%`)**:
    1. **`#191`** — *Giải thuật sắp xếp và tìm kiếm* (`0 ₫`, `3` bài, Harvard CS50x `CC BY-NC-SA 4.0`, `70.9 MB`, `3` `.vi.vtt` + `3` `.en.vtt`, `15` câu `APPROVED_ACTIVE` từ GĐ7.2).
    2. **`#181`** — *Nền tảng Mạng Internet: DNS, DHCP, Giao thức IP và TCP* (`0 ₫`, `0` học viên đăng ký nên đã chuẩn hóa lại tên/mô tả/mục tiêu khớp 100% với 3 video `Internet Primer`, `IP`, `TCP`, `168.9 MB`, `3` `.vi.vtt` + `3` `.en.vtt`, `15` câu `APPROVED_ACTIVE` từ GĐ7.2.1).
    3. **`#208`** — *Lập trình C tầng thấp và Quản lý Bộ nhớ cho Embedded C* (`0 ₫`, `3` bài `#666–#668`: `pointers`, `dma`, `structures`, Harvard CS50x `CC BY-NC-SA 4.0`, `826.6 MB → 268.4 MB`, `3` `.vi.vtt` + `3` `.en.vtt`, `15` câu **`DRAFT`**).
    4. **`#124`** — *Python nhập môn và tư duy giải quyết bài toán* (`0 ₫`, `3` bài `#414–#416`: `conditionals`, `loops`, `python`, Harvard CS50x `CC BY-NC-SA 4.0`, `921.3 MB → 191.6 MB`, `3` `.vi.vtt` + `3` `.en.vtt`, `15` câu **`DRAFT`**).
    5. **`#9` (TRẢ PHÍ `799,000 ₫`)** — *Quản trị và Tối ưu hóa Cơ sở dữ liệu PostgreSQL Chuyên sâu* (`ADVANCED`, `5` bài `#33–#37`, **FOSDEM 2025 PostgreSQL Devroom `CC BY 2.0 BE` — cho phép sử dụng thương mại kèm ghi nhận tác giả**, `1080p`: `4615` Tomas Vondra, `5242` Karen Jex, `4603` Gulcin Yildirim Jelinek, `5787` Boriss Mejías, `4496` Cédric Villemain; `789.7 MB` AV1 → `544.9 MB` H.264/AAC `+faststart`, `5` `.vi.vtt` + `5` `.en.vtt`, `25` câu **`DRAFT`**).
  - **Tổng số khóa đã được chuyên gia vận hành thật kiểm duyệt lại phiên bản video/quiz mới:** **`0` khóa** (tuân thủ nghiêm Mục 9: không tạo quyết định kiểm duyệt giả, không sửa `maNguoiDuyet`, không tự bật `APPROVED_ACTIVE` cho 11 đề M2 Đợt 3).
- **Khôi phục Worker phân công tự động (`run_assignment_worker.py` + 3 script PowerShell):**
  - Khôi phục từ bản sao lưu GĐ6.4D (`worker-launcher-and-ops-phase64d.zip`) và đồng bộ `REQUIRED_PRODUCTION_ALEMBIC_REVISION = REQUIRED_ALEMBIC_REVISION` (`c9d0e1f2a3b4`).
  - Kiểm chứng an toàn **3/3 PASS**: fail-closed (`exit 3`) khi thiếu `--allow-production-database`, fail-closed (`exit 3`) khi sai `APP_ENV`, preflight `--once` trên `EduSuggest` kiểm tra đủ DB + `c9d0e1f2a3b4` + `schema_guard` + feature flags và thoát sạch (`claimed=0`, không tự enqueue 9 khóa `PENDING`). Chưa bật daemon nền cho tới khi có chuyên gia thật hoàn thiện hồ sơ và có yêu cầu gửi duyệt.
- **Kiểm chứng thực tế GĐ7.2.2:**
  - **DB & Storage Integrity:** `17/17` MP4 + `17/17` `.vi.vtt` + `17/17` `.en.vtt` + `17/17` JSON metadata hợp lệ (`1,190.4 MB`).
  - **Frontend Vite Production Build:** **PASS** (`1,912 modules`, `2.72s`, `0` lỗi).
  - **Live Chrome E2E (`1440×900` & `375×812`, READ-ONLY trên `127.0.0.1:5173`):** **PASS** (`/courses/181` hiển thị tiêu đề đã chuẩn hóa; `/courses/9` hiển thị `799.000`; `/learning/191` & `/learning/9` phát `<video>` `readyState=4`, `1716×724` & `1920×1080`, `ytIframes=0`, `langs=['en','vi']`, chuyển đổi `Tiếng Việt / Tiếng Anh / Tắt` mượt, hiển thị đúng giấy phép `CC BY 2.0 BE`, `overflow=0px` trên desktop & mobile `375px`, `console=0`, `pageErrors=0`, `http500=0`).
- **Blocker thực tế cần người dùng thao tác trên UI (Mục 11):** `7` tài khoản chuyên gia không phải mô phỏng (`#33 expert_demo`, `#34 nguyenan.ai`, `#35 quoc.tran`, `#36 duc.hoang`, `#37 phuong.le`, `#39 vue_specialist`, `#154 tranthanhvyvyvy@gmail.com`) đều đang ở trạng thái `ChuyenGia.trangThaiHoSo = DRAFT` — cần chủ tài khoản hoàn thiện hồ sơ + gửi xác minh và Quản trị viên duyệt trên UI trước khi chạy phiên kiểm duyệt thực tế end-to-end.

## GĐ7.2.1 — Mở rộng Video Bài giảng Chuẩn GĐ7.2 (Đợt 2), WebVTT Phụ đề, Gia cố Stream Ticket & Đồng bộ UI Provider/Expert — 2026-12-03

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic revision `c9d0e1f2a3b4`, `41` bảng, `120` khóa học, `421` bài học; `0` thao tác Git, `0` sửa `.env`, `0` dữ liệu giả, `0` tự động enqueue 9 khóa `PENDING`).**
- **Sao lưu trước Đợt 2:** [EduSuggest_pre_batch2.dump](backups/phase721-pre-batch2-20261203/EduSuggest_pre_batch2.dump) (`306,594 bytes`, SHA-256 `CBB418BF9E39FF387E1E55963D74FE8CF4780BE0FAE955CA40F8CF2798337992`, kèm `SHA256SUMS.txt`). Manifest video Đợt 2: `EduSuggest_Cleanup_Archive_20261203/g721-batch2-manifest.json`.
- **Phân tách trung thực trạng thái chuẩn kỹ thuật vs kiểm duyệt chuyên gia:**
  - **Đạt chuẩn kỹ thuật GĐ7.2 (video nội bộ FFmpeg + phụ đề WebVTT + M2 quiz `80%`):** **`2` khóa học hoàn chỉnh (`6` bài giảng, `6` tệp `.en.vtt`, `6` đề M2 / `30` câu hỏi)**:
    1. **Khóa `#191`** (*Giải thuật sắp xếp và tìm kiếm*, `0 ₫`, `CC BY-NC-SA 4.0` — Harvard CS50x): `3/3` MP4 (`#615` `170s`/`12.9 MB`, `#616` `355s`/`23.6 MB`, `#617` `627s`/`34.4 MB`) + bổ sung **`3/3` phụ đề tiếng Anh `.en.vtt`** chính thức từ `cdn.cs50.net` + `15` câu hỏi M2.
    2. **Khóa `#181`** (*DNS, DHCP và dịch vụ mạng cốt lõi*, `0 ₫`, `CC BY-NC-SA 4.0` — Harvard CS50x Networking): `3/3` MP4 tối ưu H.264/AAC CRF 23 + `faststart` (`#585` *Internet Primer* `1187s`, `316.5 MB → 91.0 MB`; `#586` *IP* `934s`, `212.4 MB → 47.1 MB`; `#587` *TCP* `571s`, `129.7 MB → 30.8 MB`) + **`3/3` phụ đề `.en.vtt`** + đồng bộ nội dung tiếng Việt + `3` đề M2 (`15` câu hỏi, ngưỡng `80%`).
  - **Đã được chuyên gia vận hành thật kiểm duyệt lại phiên bản video/quiz mới:** **`0` khóa** (cả `#191` và `#181` đều có `maNguoiDuyet = NULL`, `review_cnt = 0`, thừa hưởng trạng thái `APPROVED/VISIBLE` từ Official Dataset V2; không tạo lịch sử kiểm duyệt giả).
  - **Quyết định trung thực cho khóa trả phí `#149`** (*PostgreSQL từ thiết kế đến vận hành*, `199,000 ₫`, `INTERMEDIATE`): Không ép 3 bài nói chuyện hội nghị chuyên sâu FOSDEM 2025 PostgreSQL (~`3.1 GB` gốc) vào `#149` vì lệch trình độ/mạch bài giảng nhập môn–trung cấp; ghi nhận chỉ phù hợp cho khóa `ADVANCED` (như `#9`) hoặc bài giảng thương mại có lộ trình tăng dần.
- **Gia cố kỹ thuật, WebVTT & Đồng bộ 4 Actor:**
  1. **Live DB Authz trên mỗi request video & phụ đề (`workflows.py`, `private_video_storage.py`):** Kiểm tra trực tiếp DB trên mọi request `GET /api/videos/stream/{lesson_id}` và `GET /api/videos/subtitles/{lesson_id}/{lang}.vtt` (chặn tức thì `403` khi khóa tài khoản `LOCKED`, thu hồi quyền học `REVOKED`, thay video mới làm vô hiệu vé cũ, sai `lesson_id`, vé giả/hết hạn; Range sai trả `416`; không ghi ticket vào log).
  2. **Phụ đề WebVTT (`.srt → .vtt`) & Player Resilience (`LearningView.vue`):** Hỗ trợ `<track kind="subtitles">`, nút bật/tắt ngôn ngữ phụ đề thực tế (chỉ hiển thị *Tiếng Anh* khi chỉ có `.en.vtt`, không gắn nhãn giả tiếng Việt), tự làm mới vé trước khi hết hạn 60s và tự khôi phục `@error` giữ nguyên `currentTime`.
  3. **Đồng bộ UI Nhà phát triển khóa học & Chuyên gia (`ProviderLessonManager.vue`, `ReviewerAssignmentDetailView.vue`, `api/quizzes.py`, `quiz_service.py`):** Provider upload MP4 có `%` tiến độ, xem trước video/phụ đề, tải `.vtt/.srt`, soạn/sửa bài kiểm tra M2 (bất biến tăng `phienBan + 1` ở trạng thái `DRAFT` nếu đã có lượt làm bài hoặc đang `APPROVED_ACTIVE`, khóa sửa khi khóa đang `APPROVED`); Chuyên gia xem trực tiếp video/phụ đề/giấy phép và kiểm tra toàn bộ câu hỏi/đáp án đúng/giải thích M2 ngay trong màn hình kiểm duyệt.
  4. **Vá 2 lỗi thực tế phát hiện trong kiểm thử:** Sửa `workflow_repository.py` (`get_public_course` dùng `with_for_update(of=KhoaHoc)` tránh lỗi PostgreSQL `500` trên outer join khi đăng ký khóa học) và `quiz_service.py` (chặn `409` khi client gửi `maCauHoi`/`maLuaChon` không hợp lệ).
- **Kiểm chứng thực tế GĐ7.2.1:**
  - **Hardening & M2 Quiz Suite (`edusuggest_g711_rehearsal`):** **`22/22 PASS`** (schema guard `c9d0e1f2a3b4`, unenrolled `403`, Range `206`, WebVTT `200 text/vtt`, invalid Range `416`, tampered/expired/wrong-lesson `403`, replaced video `403`, locked user `403`, revoked enrollment `403`, anti-leak `0` đáp án, invalid option `409`, pass `100%`, cross-user isolation, governance lock `409` trên khóa `APPROVED`, immutable `v1 → v2 DRAFT` sau khi có lượt làm bài).
  - **Frontend Vite Production Build:** **PASS** (`1,912 modules`, `1.67s`, `0` lỗi).
  - **Live Chrome E2E (`1440×900` & `375×812`, READ-ONLY trên `localhost:5173`):** **PASS** (`/courses/181` hiển thị đúng thương hiệu `EduSuggest-UTE` & 3 bài mới, `overflow=0px`; `/learning/191` `<video>` `readyState=4`, `1716×724`, `627s`, `trackCount=1` `.en.vtt`, nút bật/tắt `Tiếng Anh` hoạt động, `ytIframes=0`, hiển thị nguồn Harvard & `CC BY-NC-SA 4.0`, `overflowDesktop=0px`, `overflowMobile=0px`, `consoleErrors=0`, `pageErrors=0`, `http500=0`).
- **Ghi chú vận hành:** `backend/scripts/run_assignment_worker.py` vẫn giữ nguyên cấu hình test-only (`EduSuggest_phase3_test`/`EduSuggest_phase4_test`). Đợt 3 tiếp theo ưu tiên `#148`, `#124`, `#10`, `#19`, `#163` (miễn phí `CC BY-NC-SA 4.0`) và nguồn thương mại hợp chuẩn cho `#149`.

## GĐ7.2 — Nâng cấp Video Bài giảng Nội bộ (Private Storage + HTTP Range), Migration M2 (Kiểm tra Bắt buộc) & Khóa học Thí điểm Chuẩn mới — 2026-12-03

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic revision `c9d0e1f2a3b4` — nâng từ `b8c9d0e1f2a3`, `41` bảng; `0` thao tác Git, `0` sửa `.env`, `0` dữ liệu học viên/kiểm duyệt/doanh thu giả).**
- **Sao lưu & Rehearsal trước khi ghi:** [EduSuggest_pre_m2.dump](backups/phase72-pre-m2-20261203/EduSuggest_pre_m2.dump) (`283,949 bytes`, SHA-256 `54059D4A7561FB415F2C8672BD430FC16B97B068FBC10BDAD6CBDD5D0881B5EC`, kèm `SHA256SUMS.txt`). Migration **M2** (`c9d0e1f2a3b4_g72_quiz_assessment_system.py` — 5 bảng `BaiKiemTra`, `CauHoiKiemTra`, `LuaChonCauHoi`, `LanLamBaiKiemTra`, `ChiTietTraLoiKiemTra`) đã rehearsal `upgrade → downgrade → re-upgrade` **100% PASS** trên `edusuggest_g711_rehearsal` trước khi áp dụng lên `EduSuggest`.
- **Kiến trúc Video Nội bộ & M2 đã hoàn thiện:**
  1. **Private Video Storage + FFmpeg/FFprobe (`private_video_storage.py`, `api/workflows.py`):** Cài đặt chính thức `Gyan.FFmpeg 9.1` (`ffmpeg`, `ffprobe`); lưu video nội bộ dạng `private://videos/<object_id>` tại `backend/private_storage/<db_name>/videos/` kèm metadata SHA-256, FFprobe và thông tin bản quyền đầy đủ; phát video trực tiếp qua **HTTP `206 Partial Content` Range Request** (`GET /api/videos/stream/{lesson_id}?ticket=...`) dùng **vé ký HMAC-SHA256 ngắn hạn 10 phút** (không đưa JWT dài hạn vào URL, không lộ đường dẫn đĩa, chặn path traversal và người dùng chưa đăng ký `403`); bổ sung `POST /api/provider/courses/{id}/lessons/{id}/video-upload` và ticket xem trước cho `PROVIDER`/`EXPERT`/`ADMIN`.
  2. **Trình phát HTML5 trực tiếp + M2 Quiz trong `LearningView.vue`:** Tự động phát video nội bộ bằng `<video>` gốc của EduSuggest-UTE (**`0` YouTube IFrame**), chọn tốc độ phát (`0.75x–2x`), hiển thị đầy đủ nguồn & giấy phép; tích hợp khu vực **Kiểm tra kiến thức bắt buộc** (`GET /quiz` chống lộ `laDapAnDung`, `POST /quiz/submit` chấm điểm hoàn toàn tại Backend, ngưỡng mặc định `80%`, cho phép làm lại, chặn bypass `/complete` trả `403`, chỉ đánh dấu `daHoanThanh = TRUE` khi đạt cả điều kiện video và bài kiểm tra). Sửa lỗi PostgreSQL `FOR UPDATE` trên outer join trong `workflow_service.py` & `quiz_service.py`.
  3. **Khóa học thí điểm đầu tiên đạt chuẩn mới (`#191` — *Giải thuật sắp xếp và tìm kiếm*, miễn phí `0 ₫`, `APPROVED/VISIBLE`):**
     - **3/3 video tải thật từ Harvard CS50x (`CC BY-NC-SA 4.0`, phi thương mại), tối ưu H.264/AAC 724p + MP4 `faststart`:**
       - Bài `#615` (*Tìm kiếm tuyến tính*): `170s`, `1716×724`, **`43.0 MB → 12.9 MB`** (`private://videos/2d342582ce574ce787dff3539c9ec808`).
       - Bài `#616` (*Sắp xếp nổi bọt*): `355s`, `1716×724`, **`89.9 MB → 23.6 MB`** (`private://videos/a491d6ecc9204547be07f67444d5f63c`).
       - Bài `#617` (*Sắp xếp trộn*): `627s`, `1716×724`, **`159.4 MB → 34.4 MB`** (`private://videos/e8372615c6914273acc448fde70941d4`).
     - Đồng bộ nội dung lý thuyết/ví dụ/thực hành/ghi nguồn tiếng Việt và **`3` đề kiểm tra M2 `APPROVED_ACTIVE` (`15` câu hỏi bám sát bài giảng, ngưỡng đạt `80%`)**.
- **Kiểm chứng thực tế:**
  - **GĐ7.2 Native Video Range + M2 Quiz E2E (`edusuggest_g711_rehearsal`):** **`9/9 PASS`** (chặn `403` chưa đăng ký & vé giả; HTTP `206` Range hợp lệ `bytes 0-65535/13520750`; Chrome `<video>` giải mã thật `1716×724`, `readyState=4`, `0` YouTube iframe; tua tiến `90s` → tua lùi `30s` → reload khôi phục `00:30` & `53%`; video `100%` dừng ở `PENDING_QUIZ` & chặn `/complete` `403`; `GET /quiz` `0` lộ đáp án; nộp `40%` chưa đạt → làm lại `100%` đạt → `daHoanThanh=TRUE`, `2` lượt làm bài, tiến độ khóa `33.33%` trong PostgreSQL).
  - **Frontend Vite Production Build:** **PASS** (`1,912 modules`, `2.47s`, `0` lỗi).
- **Lộ trình mở rộng & tồn đọng trung thực:** Hiện có **`1` khóa miễn phí (`#191`)** đạt trọn chuẩn mới (video nội bộ + M2 quiz + nghiệm thu E2E). Đã xác minh sẵn nguồn MP4 chính thức cho đợt tải tiếp theo: khóa trả phí `#149` (*PostgreSQL từ thiết kế đến vận hành*, `199,000 ₫`) với `3` video **FOSDEM 2025 PostgreSQL Devroom (`CC BY 2.0 BE`, được phép thương mại)** (`HTTP 200`, `934–1,092 MB`/tệp gốc) và các khóa miễn phí `#148`, `#181`, `#124`, `#10`, `#19` từ Harvard CS50x / MIT OCW (`CC BY-NC-SA 4.0`). Chưa thực hiện luồng gửi/duyệt chuyên gia trên DB chính thức do chưa có chuyên gia vận hành thật được xác minh.
- **Hồ sơ bàn giao:** [EDUSUGGEST_G7_DATA_QUALITY_AND_DATABASE_STANDARDIZATION.md](docs/reports/EDUSUGGEST_G7_DATA_QUALITY_AND_DATABASE_STANDARDIZATION.md).
## GĐ7.1.1 — Hoàn thiện Chất lượng 65 Video, Nghiệm thu 16 Bước Tiến độ & Chốt Nền tảng Dữ liệu — 2026-12-03

- **Trạng thái:** **`LIVE ON OFFICIAL localhost:5173 / 127.0.0.1:8000` (DB `EduSuggest`, Alembic revision `b8c9d0e1f2a3`, `36` bảng; `0` migration mới, `0` thao tác Git, `0` sửa `.env`, `0` dữ liệu giả).**
- **Sao lưu & Rehearsal trước khi ghi:** [EduSuggest_pre_g711.dump](backups/phase711-pre-video-20261203/EduSuggest_pre_g711.dump) (`283,070 bytes`, SHA-256 `9B6140D8E35BDF821D3A8EAD2F1ED03479C2DE9D7ACA136DC75E59C81209A034`, kèm `SHA256SUMS.txt`), khôi phục thử thành công sang DB cô lập `edusuggest_g711_rehearsal` (`36` bảng, `b8c9d0e1f2a3`).
- **Kết quả triển khai & nghiệm thu thực tế:**
  1. **Chuẩn hóa toàn bộ `65/65` bài học video (`13` khóa `#5..#16, #18`):** Thay thế hoàn toàn `11` URL full-course dùng lặp bằng **`65` URL YouTube độc lập, đúng chủ đề từng bài học** (từ nguồn giáo dục uy tín như Vercel, Redis, ByteByteGo, Corey Schafer, ArjanCodes, Fireship, TechWorld with Nana, Net Ninja, PlanetScale, Maven Analytics...), xác minh trực tiếp qua `ytInitialPlayerResponse` (`playabilityStatus=OK`, `playableInEmbed=True`, `isLiveContent=False`) và lưu **`65/65` `thoiLuongVideoGiay` xác minh thực tế** (`202s–2,892s`, `0` suy diễn từ `thoiLuong`, `0` bài phải hạ xuống văn bản, `0` video blocker). Bảo toàn `100%` quyền học và lịch sử hoàn thành.
  2. **Sửa lỗi thật trên `LearningView.vue` & Nghiệm thu 16 bước YouTube Player → PostgreSQL (trên `edusuggest_g711_rehearsal`):**
     - Phát hiện và sửa lỗi race condition trong `LearningView.vue` (watcher gọi `initYoutubePlayer()` khi `loading = true` làm `ytHostRef` bằng `null` khiến YouTube IFrame không mount khi mở trang lần đầu); bổ sung nhãn rõ ràng *"Vị trí xa nhất"* (kèm giải thích không phải tổng thời gian xem thực tế) và trạng thái khi chưa có tiến độ video.
     - Kiểm chứng trực tiếp Chrome + YouTube IFrame (`https://www.youtube-nocookie.com/embed/7AMjmCTumuo...`, thời lượng xác minh `23:53` = `1,433s`) → Backend → PostgreSQL: tua tiến `700s` (`48.85%`) → tua lùi `180s` + tạm dừng (`viTriXemCuoiGiay=180`, `viTriXaNhatGiay=700` không giảm) → tải lại trang khôi phục `Tiếp tục từ 03:00` & `49%` → chuyển bài `#19` lưu `300s` độc lập → kết thúc bài `#18` (`1,433s`) tự hoàn thành (`daHoanThanh=TRUE`, `thoiDiemHoanThanh` có giá trị, `DangKyKhoaHoc.tienDo = 20.0%`). Production `EduSuggest` được giữ sạch để người dùng tự nghiệm thu tại `http://localhost:5173`.
  3. **Toàn vẹn dữ liệu tiến độ, bảo mật media & schema guard:**
     - `workflow_service.py`: chặn học viên sửa `BaiHoc.thoiLuongVideoGiay` dùng chung (chỉ đọc thời lượng xác minh từ DB), xử lý lệch đồng hồ thiết bị an toàn cho `clientTimestampMs`, tự reset `viTriXemCuoiGiay`/`viTriXaNhatGiay` khi đổi nguồn video bài học (giữ nguyên `daHoanThanh`); cập nhật `api/workflows.py` đếm hoàn thành theo `daHoanThanh` thay vì chỉ `tienDo == 'COMPLETED'`.
     - `main.py`: gia cố middleware giải mã URL 3 vòng + chuẩn hóa `\` Windows + chặn `..`/dotfile/`/media/data`/`.minio` (`7/7` biến thể mã hóa trả **`HTTP 404`**, ảnh bìa thật trả **`HTTP 200`**). Archive nằm ngoài public mount; giữ nguyên `4` tệp ACL trong `private_storage/EduSuggest_phase3_test/`.
     - `config/schema_guard.py` & `scripts/run_assignment_worker.py`: nâng lên `REQUIRED_ALEMBIC_REVISION = "b8c9d0e1f2a3"` kèm kiểm tra cột M1 (`BaiHoc`, `LichSuHocTap`), đã xác minh `verify_production_database_runtime` **PASS** trên `EduSuggest`; không enqueue `9` khóa `PENDING` và không khởi động worker.
  4. **Kiểm tra `276` thời điểm hoàn thành & đối chiếu `ChuyenMon`:**
     - `LichSuHocTap` (`276` dòng `daHoanThanh=TRUE`): giữ nguyên `thoiDiemHoanThanh = ngayTao` cho **`16` dòng** có bằng chứng thực tế (`linhphuong123`); chuyển `thoiDiemHoanThanh = NULL` cho **`260` dòng** nguồn seed/import hàng loạt (`129` `learner_*` + `103` `official_learner_*` + `28` `official_persona_*`), giữ nguyên `daHoanThanh = TRUE` và giữ nguyên `34` dòng `tienDo = '50.0'`.
     - `ChuyenMon`: xác nhận tổng `30` bản ghi (`#1..#15` và `#34..#48` — khoảng trống `#16..33` do sequence cũ, không phát sinh bản ghi mới ở GĐ7.1; `20 ACTIVE`, `10 INACTIVE`, `0` liên kết trùng, `0` danh mục mất phủ).
  5. **Sửa tràn ngang `12px` trên `UserHeader.vue` & Thiết kế M2:**
     - Responsive Chrome E2E trên `http://localhost:5173` (đã đăng nhập, `320px`, `375px`, `768px`, `1440px`): **`0px` tràn ngang**, `0` JS errors, `0` HTTP 500s, `0` `NaN`/`undefined`.
     - Frontend Vite Production Build: **PASS** (`1,915 modules`, `1.87s`, `0` lỗi).
     - Hoàn thiện thiết kế **M2** (`5` bảng bài kiểm tra, ngưỡng đạt mặc định `80%`, chấm điểm Backend, versioning bất biến, chưa triển khai migration) trong [EDUSUGGEST_G7_DATA_QUALITY_AND_DATABASE_STANDARDIZATION.md](docs/reports/EDUSUGGEST_G7_DATA_QUALITY_AND_DATABASE_STANDARDIZATION.md).

## GĐ7.1 — Chuẩn hóa Dữ liệu, Thương hiệu EduSuggest-UTE, Khắc phục Bảo mật P0 & Tiến độ Từng Bài học — 2026-12-03

- **Trạng thái:** **`LIVE ON OFFICIAL 5173/8000` (DB `EduSuggest`, Alembic revision `b8c9d0e1f2a3` — nâng từ `a7b8c9d0e1f2`, `36` bảng; `0` thao tác Git, `0` sửa `.env`, `0` tạo dữ liệu giả / video giả / hoa hồng / đánh giá giả).**
- **Sao lưu & Rehearsal trước khi ghi:**
  - Bản dump trước migration: `backups/phase71-pre-migration-20261203/EduSuggest_pre_m1.dump` (`271,014 bytes`, SHA-256 `8F5AB977B5BA2B2CC49A802D6055175A3D9AB3F90D34C26644737BB659596486`, kèm `SHA256SUMS.txt`).
  - Khôi phục thử và rehearsal migration `upgrade → downgrade → re-upgrade` thành công **100%** trên DB cô lập `edusuggest_g71_rehearsal` trước khi áp dụng lên `EduSuggest`.
  - Sao lưu mã nguồn và lưu trữ ngoài cây dự án tại `D:\đồ án\EduSuggest_Cleanup_Archive_20261203\` (`g71-source-backup/`, `g71-storage-archive/` kèm `manifest.json` & `SHA256SUMS.txt`, `g71-data-diff-log.json`).
- **Các hạng mục đã hoàn tất & xác minh thực tế:**
  1. **Bảo mật P0 (`media/data/.minio.sys/`):** Xác nhận `0` tiến trình/container MinIO hoạt động và `0` lượt truy cập lịch sử `minio|media/data` trong `backend/logs/*.log`; di dời toàn bộ `media/data/` (gồm `45` tệp `.minio.sys/`) sang archive bảo vệ ngoài dự án; gia cố middleware trong `backend/main.py` trả `HTTP 404` cho mọi đường dẫn `/.`, `/media/data`, `.minio`. Kiểm chứng live trên `http://127.0.0.1:8000`: `/media/data/.minio.sys/config/config.json` → **`404`**, `/media/courses/.env` → **`404`**, ảnh khóa học hợp lệ `/media/courses/v5-realistic/course-003.webp` → **`200`** (`171,164 bytes`).
  2. **Dọn lưu trữ dư thừa:** Đã archive ngoài dự án `123` tệp không tham chiếu trong `media/` (`120` ảnh legacy + `1` ảnh dư trong `v5-realistic` + `2` tệp lẻ) và `602/606` tệp staging/test trong `backend/private_storage/` (`4` tệp trong `private_storage/EduSuggest_phase3_test/materials/` bị Windows NTFS ACL `Access is denied`, đã bỏ qua an toàn và ghi nhận trung thực trong `manifest.json`). Xác nhận còn nguyên `120/120` ảnh bìa khóa học và `242/242` tệp `private_storage/EduSuggest/` (`121` nội dung + `121` metadata).
  3. **Chuẩn hóa trình độ, tiêu đề, bản ghi rác & chuyên môn:**
     - `KhoaHoc.trinhDo`: chuẩn hóa `27` khóa tiếng Việt về 4 mã nghiệp vụ thống nhất (`BEGINNER`, `INTERMEDIATE`, `ADVANCED`, `ALL_LEVELS`) trên toàn bộ `120/120` khóa; đồng bộ hiển thị & bộ lọc 4 mức tiếng Việt (`Cơ bản`, `Trung cấp`, `Nâng cao`, `Mọi trình độ`) tại `courseDisplay.js`, `CourseCatalog.vue`, `Recommendations.vue`, `userApiService.js`, `providerApiService.js` — không còn bỏ sót khóa học nào.
     - `KhoaHoc #28` & `#29`: gỡ hậu tố kiểm thử khỏi tiêu đề, giữ nguyên `trangThaiDuyet` (`PENDING` / `REJECTED`).
     - `TaiLieu #132` (`duongDanTep='gsdfsd'`, `0` tham chiếu): đã xóa (`242` tài liệu sạch còn lại).
     - `ChuyenGia #4` (`NguoiDung #27` `linhphuong123` vai trò `USER`, `0` tham chiếu): đã xóa hồ sơ chuyên gia mồ côi, bảo toàn nguyên vẹn `NguoiDung #27` (`20` hồ sơ `ChuyenGia` khớp `20` tài khoản `EXPERT`).
     - `ChuyenMon`: gộp `12` liên kết danh mục từ nhóm trùng nghĩa (`#1,#2,#3,#4,#5,#6,#7,#9,#10,#14`) sang nhóm chuẩn (`#34..#48`) không trùng lặp và chuyển `10` chuyên môn trùng sang `INACTIVE` (không xóa cứng); còn **`20` chuyên môn `ACTIVE`** phủ `100%` danh mục.
  4. **Migration M1 (`b8c9d0e1f2a3_g71_lesson_progress_and_course_metadata.py`):**
     - `BaiHoc`: thêm `loaiNoiDung` (`65` `VIDEO`, `356` `TEXT`), `thoiLuongVideoGiay` (giữ `NULL` — không suy diễn từ `thoiLuong`), `yeuCauKiemTra` (`FALSE`).
     - `LichSuHocTap`: thêm `viTriXemCuoiGiay`, `viTriXaNhatGiay`, `daHoanThanh`, `thoiDiemHoanThanh`, `ngayCapNhat`, khóa duy nhất `uq_LichSuHocTap_user_course_lesson`, check constraints không âm; giữ nguyên cột lịch sử `tienDo` & `thoiGianXem`; không lưu cột vật lý `phanTramVideo`/`phanTramTienDo` (tính động tại Backend).
     - `KhoaHoc`: thêm 4 cột học thuật (`mucTieu`, `doiTuong`, `kienThucTienQuyet`, `ketQuaDatDuoc`) và điền đủ nội dung thực tế bám sát đề cương riêng cho cả `120/120` khóa học.
  5. **Chuẩn hóa `310` `LichSuHocTap` & hoàn thiện Tiến độ từng bài học/video thật:**
     - `276` bản ghi (`147 COMPLETED` + `129 100.0`) → `daHoanThanh = TRUE`; `34` bản ghi (`50.0`) → `daHoanThanh = FALSE`; bảo toàn `tienDo`/`thoiGianXem` cũ; đối soát toàn bộ `154` `DangKyKhoaHoc` còn **`0` lệch**.
     - Backend (`PUT /api/learning/courses/{course_id}/lessons/{lesson_id}/progress` & `GET /api/learning/courses/{course_id}`): kiểm tra quyền học `ACTIVE`, bài thuộc khóa, vị trí hợp lệ, không giảm `viTriXaNhatGiay`, chặn request cũ đến trễ (`clientTimestampMs`), trả `phanTramVideo = None` khi chưa rõ thời lượng video, tách riêng video 100% với `daHoanThanh` khi `yeuCauKiemTra = True`.
     - Frontend (`LearningView.vue`): tích hợp YouTube IFrame Player API + HTML5 `<video>`, tua và tốc độ phát tự do, lưu định kỳ 12 giây + sự kiện pause/seek/end/đổi bài/`visibilitychange`/`pagehide` keepalive, tự khôi phục vị trí xem khi tải lại, hiển thị trạng thái từng bài (`Chưa học`/`Đang học`/`Chờ kiểm tra`/`Đã hoàn thành`) bằng 100% tiếng Việt (loại bỏ `"Theater Mode"`).
  6. **Chuẩn hóa thương hiệu `EduSuggest-UTE` & tên Actor `Nhà phát triển khóa học` (tích hợp trong GĐ7.1):** Đồng bộ toàn diện trên `46` tệp Frontend (`index.html`, logo/header/sidebar/footer 4 vai trò, tiêu đề trình duyệt `router/index.js`, trang đăng nhập/đăng ký `AuthView.vue`, dashboard, biểu mẫu, danh mục, chi tiết khóa học/tài liệu), `5` tệp thông báo/API phía Backend (`main.py`, `commerce_admin_service.py`, `order_payment_service.py`, `workflow_service.py`, `seed_roles.py`) và tài liệu dự án (`AGENTS.md`, `README.md`, `DEVELOPMENT_STATUS.md`, báo cáo GĐ7). Giữ nguyên 100% định danh kỹ thuật: DB `EduSuggest`, thư mục `D:\đồ án\EduSuggest`, mã vai trò `PROVIDER`, API endpoints/routes, bảng/cột DB, khóa lưu trữ và khóa mã hóa; không tạo migration.
- **Kiểm chứng thực tế:**
  - Targeted Backend & Security Suite trên DB cô lập `edusuggest_g71_rehearsal`: **`8/8 PASS`** (P0 `404`, `403` chưa đăng ký, `phanTramVideo=None`, tua đi/lùi giữ mốc xa nhất, chặn stale request, tải lại khôi phục đúng vị trí, tách `PENDING_QUIZ` khi cần kiểm tra, tự hoàn thành video thường).
  - Frontend Vite Production Build: **PASS** (`1,915 modules`, `2.27s`, `0` lỗi).
  - Live HTTP Security & API Check trên `http://127.0.0.1:8000`: **PASS** (`404` cho `.minio.sys`/`.env`/`/media/data`, `200` cho `course-003.webp`, `100` khóa API chuẩn 4 mã trình độ, `4/4` trường học thuật có dữ liệu thật).
  - Playwright E2E read-only trên `http://127.0.0.1:5173` (`1440px` & `375px`): **PASS** `/courses`, `/recommendations/courses`, `/learning/9` (`0` JS errors, `0` HTTP 500s, `0px` overflow desktop; ghi nhận sẵn `12px` tràn ngang trên `375px` thuộc `UserHeader` khi đăng nhập ở trạng thái cũ, không phát sinh từ GĐ7.1).
- **Tồn đọng trung thực chuyển tiếp:** `65` bài học video vẫn đang dùng `11` URL YouTube full-course hợp lệ (`oEmbed HTTP 200`, `thoiLuongVideoGiay = NULL` cho đến khi phát thực tế hoặc biên tập lại video riêng từng bài); `9` khóa `PENDING` vẫn chờ chính sách chuyên gia vận hành thật (không tự enqueue); `4` tệp khóa ACL trong `private_storage/EduSuggest_phase3_test/` cần quyền Administrator Windows nếu muốn xóa nốt.
- **Hồ sơ cập nhật:** [EDUSUGGEST_G7_DATA_QUALITY_AND_DATABASE_STANDARDIZATION.md](docs/reports/EDUSUGGEST_G7_DATA_QUALITY_AND_DATABASE_STANDARDIZATION.md).

## GĐ7.0 — Kiểm toán Toàn diện Dữ liệu, Lưu trữ, Tiến độ & Thiết kế Nền tảng GĐ7 — 2026-12-03

- **Trạng thái:** **`READ-ONLY AUDIT & DESIGN COMPLETED — CHỜ PHÊ DUYỆT TRIỂN KHAI GĐ7.1` (DB `EduSuggest`, revision `a7b8c9d0e1f2`, `36` bảng; `0` thao tác ghi/xóa/migration trên DB chính thức, `0` thay đổi `.env`, `0` thao tác Git).**
- **Phát hiện kiểm toán thực tế trọng yếu (truy vấn live PostgreSQL + kiểm chứng YouTube oEmbed + SHA-256 lưu trữ):**
  1. **Bảo mật lưu trữ (`H`):** Phát hiện thư mục `media/data/.minio.sys/` (`45` tệp cấu hình/STS MinIO) nằm trong thư mục công khai `media/` — khuyến nghị di dời/xóa ngay sau khi sao lưu. Ngoài ra có `120` ảnh bìa cũ không tham chiếu trong `media/courses/` và `606` tệp staging/test cũ trong `backend/private_storage/` (`243` nhóm trùng SHA-256). `120/120` ảnh bìa khóa học và `121/121` tệp `TaiLieu` private đều tồn tại nguyên vẹn (`1` bản nháp rác `TaiLieu #132` có `duongDanTep='gsdfsd'`).
  2. **Không nhất quán tiến độ học tập (`D`):** `LichSuHocTap.tienDo` (`310` dòng) đang chứa 3 định dạng lẫn lộn (`'COMPLETED'`: `147`, `'100.0'`: `129`, `'50.0'`: `34`) trong khi Backend chỉ đếm `'COMPLETED'`, gây lệch tiến độ trên **`44` `DangKyKhoaHoc`**.
  3. **Trình độ khóa học pha trộn ngôn ngữ (`B`):** `KhoaHoc.trinhDo` có `7` giá trị (`Cơ bản/Trung cấp/Nâng cao`: `27` khóa; `BEGINNER/INTERMEDIATE/ADVANCED/ALL_LEVELS`: `93` khóa) khiến bộ lọc trình độ Frontend bỏ sót `77.5%` khóa học.
  4. **Chất lượng video bài học (`C`):** `11/11` URL YouTube trong `65` bài học video đều sống & nhúng được (`oEmbed HTTP 200`), nhưng mỗi URL là 1 video full-course dài nhiều giờ được gắn lặp lại cho cả `5` bài học của khóa (`10` bài ở 2 khóa Python API & Flutter); `356` bài còn lại là bài văn bản hợp lệ (`avg 1,414.7` ký tự, `0` trùng nội dung, `0` lỗi thứ tự).
  5. **Tính nhất quán tài khoản, chuyên môn & đánh giá:** `ChuyenGia #4` (`linhphuong123`) đang mang vai trò `USER` (`21` hồ sơ vs `20` tài khoản `EXPERT`); `15` chuyên môn legacy (`ChuyenMon #1..15`) có `0` chuyên gia và trùng ý nghĩa với `15` chuyên môn V2; bảng `DanhGia` (đánh giá sao học viên) chưa tồn tại (chỉ có `DanhGiaChuyenGia`: `20` bản ghi); `76/101` khóa `APPROVED` có `maNguoiDuyet IS NULL` (không backfill hoa hồng hồi tố); thương mại/tài chính (`13` đơn hàng Sandbox) khớp `100%` (`0` lệch số tiền).
- **Thiết kế nền tảng GĐ7 đã hoàn tất:** Truy vấn PostgreSQL read-only kiểm tra tiến độ bài học theo schema thật; thiết kế mở rộng tiến độ từng bài học & video (tái sử dụng `LichSuHocTap`), hệ thống bài kiểm tra & câu hỏi có versioning (`5` bảng), công cụ học tập dùng chung (`2` bảng), hoa hồng kiểm duyệt (`2` bảng — chờ chốt chính sách), import có cấu trúc Excel/CSV 2 bước (preview/confirm), cảnh báo khóa học tương tự, ERD tổng thể, 4 migration dự kiến (M1–M4) và 7 mục quyết định chờ phê duyệt.
- **Hồ sơ bàn giao duy nhất:** [EDUSUGGEST_G7_DATA_QUALITY_AND_DATABASE_STANDARDIZATION.md](docs/reports/EDUSUGGEST_G7_DATA_QUALITY_AND_DATABASE_STANDARDIZATION.md).

## GĐ6.6.1 — Khôi phục hàng đợi kiểm duyệt & an toàn phân công tự động — 2026-11-27

- **Trạng thái:** **`BLOCKED — KHÔNG GHI QUEUE PRODUCTION, KHÔNG KHỞI ĐỘNG WORKER`**. Đã xác minh read-only trực tiếp `current_database() = EduSuggest`, Alembic `a7b8c9d0e1f2`; Frontend `5173`, Backend `8000` và assignment worker đều **không chạy** tại thời điểm kiểm tra cuối.
- **Bằng chứng dữ liệu:** 9 khóa học `#28, #31, #128, #135, #147, #171, #183, #194, #205` vẫn `PENDING/HIDDEN`, đủ danh mục/nhà cung cấp và có `3–10` bài học hợp lệ, nhưng toàn hệ thống có `0` `HangDoiPhanCong`, `0` `PhanCongKiemDuyet`; riêng 9 khóa cũng có `0` lịch sử đánh giá. `#28/#31` ở vòng `0`, chưa có bằng chứng gửi duyệt hợp lệ. Bảy khóa vòng `1` có cùng `ngayTao/ngayCapNhat = 2026-11-26 11:06:05.430309`, phù hợp dấu hiệu nạp dataset trực tiếp chứ không phải sự kiện PROVIDER submit bền vững.
- **Blocker an toàn chuyên gia:** Schema hiện hành không có cờ phân biệt tài khoản nghiên cứu. 13 tài khoản `official_expert_01..13` là toàn bộ chuyên gia `VERIFIED` có chuyên môn; 8 chuyên gia còn lại đều `DRAFT` và chưa có chuyên môn. Candidate pool hiện không có tiêu chí loại trừ tài khoản nghiên cứu. Vì vậy enqueue rồi chạy worker có thể giao nhiệm vụ vận hành thật cho dữ liệu nghiên cứu; không hardcode username và không bịa hồ sơ để lách blocker. Cần phê duyệt thay đổi schema/chính sách nhận diện tài khoản nghiên cứu và có chuyên gia vận hành thật trước khi khôi phục queue.
- **Thay đổi an toàn, không ghi dữ liệu:** `GET /api/admin/courses` bổ sung vòng duyệt, trạng thái/thời điểm queue và lý do trung thực; `AdminReviewMonitor.vue` hiển thị riêng các khóa “chờ duyệt nhưng thiếu lệnh phân công” với ảnh, nhà cung cấp, danh mục, thời điểm gửi `Chưa ghi nhận`, lý do, lần xử lý tiếp theo `Chưa lên lịch`, chuyên gia `Chưa phân công` và liên kết chi tiết. Không tạo queue giả, không hiện ID kỹ thuật và không cung cấp nút thử lại khi chưa có job.
- **Ngăn tái diễn:** Luồng `submit_provider_course()` hiện đã tăng vòng và gọi `enqueue_assignment_job()` trong cùng transaction khi workflow bật; khóa chống trùng theo `SUBMIT:COURSE:{id}:R{round}`. Targeted PostgreSQL regression cho gửi lần đầu, gửi lại, durable queue, wake-up và fencing: **`3/3 PASS`** trên `EduSuggest_phase3_test`. Python compile/import: **PASS**. Frontend Vite Production Build: **PASS** (`1,915 modules`, `1.45s`). Kiểm tra projection read-only của cả 9 khóa qua schema API mới: **PASS**. Browser E2E: **NOT RUN** vì official `5173/8000` đang dừng; không tuyên bố đã xác nhận giao diện trực tiếp.
- **Bảo toàn:** Không sửa `.env`, schema/migration/API ghi, thuật toán Recommendation hay dữ liệu Production; không enqueue, không phân công, không tạo lịch sử gửi duyệt và không thao tác Git. Backup khôi phục đã xác minh gần nhất vẫn là `backups/phase65l1-final-20261127/`.

## GĐ6.6 — Hoàn thiện Nghiệp vụ Quản trị, Hồ sơ Chuyên gia, Hàng đợi & Hiển thị Khóa học — 2026-11-27

- **Trạng thái:** **`LIVE ON OFFICIAL 5173/8000` (DB `EduSuggest`, revision `a7b8c9d0e1f2`, `36` bảng; 0 migration mới, không sửa `.env`, không tạo chuyên gia giả/không ép phân công thủ công trong DB chính thức).**
- **Các hạng mục đã hoàn thiện & xác minh thực tế:**
  1. **Loại bỏ hoàn toàn chức năng nâng cấp học viên → chuyên gia (`AdminManagementView.vue`, `workflows.py`, `workflow_service.py`):** Xóa nút `"Cấp chuyên gia"` và hộp thoại xác nhận khỏi mục Quản lý tài khoản học viên; vô hiệu hóa endpoint `POST /api/admin/users/{user_id}/expert-role` (trả `410 Gone`) và `grant_expert_role` ở tầng service để không thể lách qua API.
  2. **Tinh gọn tạo tài khoản chuyên gia còn 3 trường & hoàn thiện luồng tự cập nhật hồ sơ (`schemas/auth.py`, `schemas/workflow.py`, `workflows.py`, `workflow_service.py`, `AdminManagementView.vue`, `ReviewerProfile.vue`):** Kiểm tra trực tiếp PostgreSQL xác nhận `NguoiDung.email` và `NguoiDung.soDienThoai` đã cho phép `NULL` (chỉ có unique index trên `tenTaiKhoan`) → không cần migration và không tạo email/SĐT giả. Form Tạo chuyên gia của Admin chỉ yêu cầu **Họ và tên**, **Tên đăng nhập**, **Mật khẩu tạm thời** (tùy chọn tự sinh, băm Argon2id, `batBuocDoiMatKhau=True`, `trangThaiHoSo=DRAFT`). Chuyên gia đăng nhập lần đầu buộc đổi mật khẩu, sau đó tự cập nhật **Họ và tên, Email, Số điện thoại, Chuyên môn chính/phụ từ DB, Số năm kinh nghiệm, Mô tả** qua `PUT /api/expert/profile` và gửi Admin xác minh; đổi chuyên môn khi đang `VERIFIED` tự động chuyển về cần xác minh lại.
  3. **Kiểm toán trung thực 9 khóa học `PENDING` chưa phân công (`#28, #31, #128, #135, #147, #171, #183, #194, #205`):** Xác nhận `ChuyenMonDanhMuc` đã ánh xạ đầy đủ và cả 9 khóa đều có `2–7` chuyên gia `VERIFIED` đủ điều kiện (nhóm `official_expert_01..13`), trong khi `8` chuyên gia ngoài nhóm nghiên cứu đều đang ở trạng thái `DRAFT` (`0` chuyên môn). **Nguyên nhân gốc rễ:** `HangDoiPhanCong` hiện có **`0` bản ghi** và `PhanCongKiemDuyet` có **`0` bản ghi** vì cả 9 khóa được nạp trực tiếp ở trạng thái `PENDING` (`#28, #31` có `soVongKiemDuyetHienTai=0`; 7 khóa còn lại có `soVongKiemDuyetHienTai=1`) mà chưa từng phát lệnh vào `HangDoiPhanCong`, nên `prod-assignment-worker-01` poll mỗi `5s` luôn thấy `claimed: 0`. Đã hiển thị nguyên nhân thực tế từ Backend ngay trên danh sách khóa học và trang chi tiết mà không tự ý ép phân công.
  4. **Việt hóa 100% Hàng đợi phân công & làm giàu tóm tắt/chi tiết khóa học (`AdminReviewMonitor.vue`, `AdminReviewerAssignment.vue`, `AdminManagementView.vue`, `AdminContentDetail.vue`, `AdminVisibility.vue`, `workflows.py`, `workflow_service.py`, `assignment_lifecycle_service.py`):** Loại bỏ toàn bộ mã tiếng Anh/kỹ thuật (`WAITING_ELIGIBLE`, `PROCESSING`, `HangDoiPhanCong`, `offset`, `AUTO/MANUAL`, `COURSE/MATERIAL`, `REASSIGN_CANCELLED`); bổ sung `GET /api/admin/courses/{course_id}` và làm giàu `GET /api/admin/courses` + `GET /api/admin/assignments/queue` (ảnh bìa, danh mục, nhà cung cấp, giá, trình độ, số bài học, thời lượng, chuyên gia phụ trách, lý do chưa phân công, lịch sử đánh giá & phân công).
  5. **Hoàn thiện bật/tắt hiển thị khóa học & làm mới bộ nhớ đệm gợi ý (`AdminManagementView.vue`, `AdminVisibility.vue`, `AdminContentDetail.vue`, `workflow_service.py`):** Chỉ cho phép công khai khóa học `APPROVED` (chặn `403` khóa chưa duyệt), bổ sung bộ lọc `Đang công khai` / `Đã ẩn` + hộp thoại xác nhận rõ ràng, bảo toàn 100% bài học/đơn hàng/quyền học, xác nhận Nhà cung cấp không có API tự mở lại khóa bị Admin ẩn, và gọi `recommendation_service.invalidate_recommendation_cache()` ngay khi đổi trạng thái hiển thị.
- **Kiểm chứng thực tế:**
  - Frontend Vite Production Build: **PASS** (`1,915 modules`, `1.84s`, `0` lỗi).
  - Targeted Backend API Test (trên DB cô lập `EduSuggest_phase4_test`, tự dọn sạch sau khi chạy): **PASS** (`410 Gone` cho `expert-role`, tạo chuyên gia 3 trường `email=None` → đăng nhập → đổi mật khẩu → cập nhật hồ sơ cá nhân + chuyên môn → `GET /admin/courses` & `/admin/courses/{id}` → chặn `403` công khai khóa chưa duyệt → `GET /admin/assignments/queue`).
  - Playwright E2E trên hệ thống chính thức `http://127.0.0.1:5173/` (`1440px` & `375px`): **`11/11 PASS`** (`0px` overflow, `0` JS errors, `0` HTTP 500s). Backup trước chỉnh sửa lưu tại `D:\đồ án\EduSuggest_Cleanup_Archive_20261127\g66-admin-expert-backup\`.
- Hồ sơ cập nhật: [EDUSUGGEST_DATA_INTEGRITY_AND_PRODUCT_STANDARD_REPORT.md](docs/reports/EDUSUGGEST_DATA_INTEGRITY_AND_PRODUCT_STANDARD_REPORT.md).

## GĐ6.5L — Hoàn thiện Chất lượng Dữ liệu, Đồng bộ Hệ thống & Chuẩn hóa Sản phẩm Thương mại — 2026-11-27

- **Trạng thái:** **`LIVE ON OFFICIAL 5173/8000` (DB `EduSuggest`, revision `a7b8c9d0e1f2`, `36` bảng; không sửa `.env`, không tạo migration, không xóa dữ liệu học thuật/tài chính/snapshot).**
- **Kiểm toán 36 bảng & làm sạch dữ liệu thực tế:**
  - Bộ dữ liệu giáo dục Official Dataset V2 toàn vẹn: `120` khóa học (`100` công khai, `0` thiếu mô tả/ảnh/trình độ/thời lượng/giá/danh mục/nhà cung cấp, `0` khóa học không có bài học), `421` bài học (`0` thiếu tiêu đề/nội dung/thời lượng), `243` tài liệu (`0` tệp thiếu trên ổ đĩa; `1` bản nháp ẩn `#132` giữ nguyên trạng thái ẩn), `24/24` danh mục đủ mô tả, `150 LEGACY ACTIVE` + `2 SANDBOX_PURCHASE ACTIVE` + `1 FREE ACTIVE` nguyên vẹn.
  - Đã sao lưu và loại bỏ chữ `"Demo"` khỏi tên hiển thị của 2 tài khoản hệ thống (`#28` `provider_demo` sở hữu 17 khóa học → `"Nhóm Giảng Viên Kỹ Thuật EduSuggest"`; `#33` `expert_demo` → `"Chuyên Gia Kiểm Duyệt Nội Dung"`) trong 1 transaction an toàn, không đổi username/FK và không bịa danh tính cá nhân.
  - Ghi nhận trung thực & bảo toàn `official_learner_01..26` và `official_expert_01..13` (nhóm 13 chuyên gia `VERIFIED` phủ `24/24` danh mục cho Automatic Assignment và snapshot đánh giá Recommendation).
- **Việt hóa triệt để & loại bỏ toàn bộ thuật ngữ kỹ thuật/demo trên 16 màn hình (USER, ADMIN, PROVIDER, EXPERT):**
  - Làm sạch `CartView.vue`, `CourseDetail.vue`, `OrderDetailView.vue`, `ProviderApplication.vue`, `ProviderCourseDetail.vue`, `ProviderCourseList.vue`, `ProviderProfile.vue`, `ProviderReviewDetail.vue`, `ProviderReviewList.vue`, `ProviderAssetManager.vue`, `AdminProviderApplications.vue`, `AdminReviewerAssignment.vue`, `AdminAccountabilityView.vue`, `ReviewerAssignmentsView.vue`, `ReviewerAccountabilityView.vue` — loại bỏ `Reviewer`, `Provider`, `từ Backend`, `API`, `chốt snapshot`, `Mock Sandbox`, `PC#`, `CG#`, `VP#`, và mã trạng thái thô (`ACTIVE`/`LOCKED`/`VERIFIED`/`VNPAY_SANDBOX`).
- **Quy chuẩn dài hạn & kiểm chứng thực tế (Chốt GĐ6.5L.1 — sẵn sàng chuyển GĐ6.6):**
  - Cập nhật quy chuẩn chống dữ liệu giả, đồng bộ DB–API–UI và tiếng Việt thương mại trong [AGENTS.md](AGENTS.md); xuất snapshot nguồn gốc dữ liệu nghiên cứu tại [official_dataset_v2_research_provenance_snapshot.json](docs/evaluation/official_dataset_v2_research_provenance_snapshot.json) và định lượng rõ tác động (`26` `official_learner_*`, `150 LEGACY` đã tách khỏi doanh thu, `13` `official_expert_*` là `13/13` chuyên gia `VERIFIED` hiện có phủ `24/24` danh mục — đề xuất chờ duyệt cờ `laTaiKhoanNghienCuu` & tuyển chuyên gia thực tế trước khi thay thế).
  - Sao lưu mới nhất qua Docker `pg` (`backups/phase65l1-final-20261127/`: `EduSuggest_post_g65l1.dump` `270,549 bytes` + `media_and_private_storage.zip` `463,585 bytes` + `SHA256SUMS.txt`) và **khôi phục thử thành công trong DB cô lập `edusuggest_restore_verify_tmp`** (`a7b8c9d0e1f2`, `36` bảng, `120` khóa học, `421` bài học, `243` tài liệu, `154` đăng ký, `13` đơn hàng, `13` thanh toán).
  - Đã đối soát tổng **25 file Vue** chỉnh sửa across USER/ADMIN/PROVIDER/EXPERT; xác minh Recommendation Engine `v2` live trên `8000` (`136.3 ms`); Vite Build **PASS** (`1,915 modules`, `1.73s`); Full Vue Router Playwright Audit **`70/70 PASS`** trên **32 tuyến hoạt động** (`0px` overflow cả `320px`–`1440px`, `0` JS errors, `0` HTTP 500s).
- Hồ sơ bàn giao: [EDUSUGGEST_DATA_INTEGRITY_AND_PRODUCT_STANDARD_REPORT.md](docs/reports/EDUSUGGEST_DATA_INTEGRITY_AND_PRODUCT_STANDARD_REPORT.md).

## GĐ6.5K — Khắc phục toàn diện Thanh toán, Điều hướng & Quản lý Phương thức Thanh toán — 2026-11-27

- **Trạng thái:** **`LIVE ON OFFICIAL 5173/8000` (Không thay đổi DB schema `a7b8c9d0e1f2`, `36` bảng; bảo toàn `150 LEGACY`, Recommendation `v2` và `prod-assignment-worker-01`).**
- **Nguyên nhân gốc rễ đã điều tra & khắc phục đồng bộ Frontend + Backend:**
  1. **Mất phiên đăng nhập khi quay về từ VNPAY (`authState.js`, `authService.js`, `order_payment_service.py`, `payment_method_service.py`):** `authState.js` trước đây chỉ lưu JWT trong `sessionStorage` và Backend hardcode `127.0.0.1:5173` nên khi trình duyệt đi qua cổng ngoài hoặc dùng `localhost:5173`, `sessionStorage` trống khiến Router Guard đẩy về `/login`. Đã đồng bộ lưu/khôi phục phiên an toàn qua cả `sessionStorage` + `localStorage` (xóa sạch đồng thời khi Đăng xuất hoặc `401`), khử race condition `loadCurrentUser()`, và khớp origin an toàn (`127.0.0.1:5173` ↔ `localhost:5173`, allowlist cố định, không open redirect) cho toàn bộ `return_url` và `cancel_url`.
  2. **API xác minh Return URL từ chối `token_pay` / `pay_and_create` (`order_payment_service.py`):** `verify_vnpay_return_readonly` trước đây chỉ kiểm tra chữ ký `PascalCase` (`vnp_TxnRef`), bỏ qua định dạng `snake_case` (`vnp_txn_ref`) của VNPAY Tokenization. Đã bổ sung nhánh xác minh read-only bằng `verify_vnpay_token_callback` (giữ nguyên HMAC-SHA512 + `vnp_tmn_code` + kiểm tra chủ sở hữu đơn hàng).
  3. **Hủy thanh toán trên VNPAY Tokenization trỏ sai về `/checkout`:** Đã chuẩn hóa `vnp_cancel_url` về `/payment/vnpay/return?orderId=<id>&cancelled=1`, hiển thị màn hình trạng thái rõ ràng và nút quay lại đúng trang nguồn (`/cart`, `/courses/:id`, hoặc `/orders/:id`).
  4. **Thêm thẻ mới (`token_create`) & Gỡ liên kết thẻ (`token_remove`) hoàn thiện ngay trên EduSuggest (`payment_methods.py`, `payment_method_service.py`, `SavedPaymentMethodsView.vue`, `paymentMethodApiService.js`):** Chuyển `token_remove` sang thực thi trực tiếp từ Backend qua TLS (`_execute_vnpay_token_remove_server_side`), xử lý có thẩm quyền cả phản hồi `00` lẫn mã `84` (`Thẻ đã bị hủy trên hệ thống`), tự động nâng thẻ `ACTIVE` kế tiếp làm mặc định nếu cần, loại bỏ hoàn toàn trang trắng `vnp_response_code=84` bên ngoài VNPAY. Bổ sung `GET /api/payment-methods/vnpay/return` (`HMAC-SHA512` + `tmn_code` + `app_user_id`), hộp thoại **"Gỡ liên kết thẻ?"** (`Quay lại` / `Gỡ liên kết`), và thông báo **"Đã gỡ liên kết thẻ."** ngay trên `/account/payment-methods`. Đã kiểm chứng trực tiếp trên Chrome + live `sandbox.vnpaytest.vn` cho cả thẻ `ACTIVE` (`#2` → `REVOKED`) và thẻ mã `84` (`#1` → `REVOKED`), bảo toàn 100% đơn `#6`/`#7` (`PAID`) và quyền học.
- **Kiểm chứng thực tế:**
  - Targeted Pytest (`tests/test_phase65h1_vnpay_tokenization.py` trên `EduSuggest_phase4_test`): **`2/2 PASS` (`5.52s`)**.
  - Frontend Vite Production Build: **`PASS`** (`1,915 modules`, `3.08s`, `0` lỗi).
  - Live API + Playwright E2E trên `http://127.0.0.1:5173/` & `8000` (dữ liệu thật đơn `#7` & `#5`, không tạo giao dịch giả):
    - Xác minh phiên chỉ có `localStorage` → `/payment/vnpay/return` (`token_pay` đơn `#7`) → **"Thanh toán thành công!"** → Reload giữ nguyên → bấm **"Bắt đầu học ngay"** vào thẳng `/learning/190`: **PASS**.
    - Phiên hết hạn/thiếu token → chuyển `/login?redirect=...` sạch sẽ: **PASS**.
    - Đơn hết hạn/hủy (`orderId=5&cancelled=1`) → bấm **"Quay lại giỏ hàng"** → `/cart` giữ nguyên phiên: **PASS**.
    - `/account/payment-methods?linkCancelled=1` → banner hủy + hộp thoại gỡ liên kết + nút **"Thêm phương thức thanh toán"** gọi `POST /api/payment-methods/link` (`201`) và điều hướng thật sang `https://sandbox.vnpaytest.vn/token_ui/create-token.html` (VNPAY trả `302 → /token_ui/vi/vnpay/verify.html`): **PASS**.
- Hồ sơ bàn giao: [EDUSUGGEST_PAYMENT_SYSTEM_REMEDIATION_REPORT.md](docs/reports/EDUSUGGEST_PAYMENT_SYSTEM_REMEDIATION_REPORT.md).

## GĐ6.5J — Hoàn thiện toàn diện Giao diện, Trải nghiệm Thanh toán & Chuẩn hóa Tiếng Việt — 2026-11-27

- **Trạng thái:** **`LIVE ON OFFICIAL 5173/8000` (Không thay đổi DB schema `a7b8c9d0e1f2`, không thay đổi API/bảo mật, bảo toàn giao diện USER cốt lõi).**
- **Các hạng mục đã hoàn thiện & xác minh thực tế:**
  - **Luồng quay lại khi hủy thanh toán VNPAY (`commerceState.js`, `CheckoutView.vue`, `CartView.vue`, `OrderDetailView.vue`):** Lưu ngữ cảnh nguồn an toàn theo người dùng & đơn hàng trong `sessionStorage` với allowlist cố định (`cart`, `course-detail`, `order-detail`, không open redirect). Hủy từ giỏ hàng quay lại đúng `/cart` và giữ nguyên sản phẩm chưa mua + lựa chọn hợp lệ; hủy từ Mua ngay quay lại đúng `/courses/:id` (không tự thêm vào giỏ); hủy từ Thanh toán lại quay lại `/orders/:id`. Không bao giờ đổi trạng thái đơn `PAID` thành `CANCELLED` từ nút Back/Hủy phía client.
  - **Thiết kế lại `PaymentResultView.vue`:** Hoàn thiện đủ 6 trạng thái (`PAID`, `FINALIZING_ACCESS`, `PENDING`, `CANCELLED`, `FAILED`, `EXPIRED`) bằng tiếng Việt tự nhiên, hoạt ảnh tích xanh nhẹ hỗ trợ `prefers-reduced-motion`, tóm tắt biên lai đầy đủ, danh sách khóa học kèm ảnh 16:9 và nhãn `"Đã mở quyền học"`. Đơn 1 khóa hiển thị CTA chính `"Bắt đầu học ngay"` / `"Tiếp tục học"` vào thẳng `LearningView`; đơn nhiều khóa hiển thị nút học từng khóa + `"Đến khóa học của tôi"`, đồng thời đồng bộ tức thì `syncLearnerCommerceState({ force: true })`.
  - **Chuẩn hóa 100% tiếng Việt & loại bỏ thuật ngữ demo/kỹ thuật:** Rà soát và làm sạch tiêu đề route (`router/index.js`), `SavedPaymentMethodsView.vue`, `UserFooter.vue`, `ProviderLayout.vue`, `ProviderHeader.vue`, `ProviderSidebar.vue`, `ProviderDashboard.vue`, `ProviderSalesView.vue`, `AdminCommerceView.vue`, `ReviewerDashboard.vue`, `ReviewerAssignmentDetailView.vue` — loại bỏ `Dashboard`, `Studio`, `Provider`, `Reviewer`, `SLA`, `PC#`, `AOV`, `AES-256-GCM`, `token`, `demoOnly`, và mã trạng thái thô (`ASSIGNED`, `IN_PROGRESS`, `PAID`, `SANDBOX` ở giao diện học viên). Giữ thông báo ngắn gọn, trung thực về môi trường thử nghiệm VNPAY không thu tiền thật.
  - **Cập nhật chuẩn dự án dài hạn:** Bổ sung quy tắc giao diện chuẩn sản phẩm thương mại, tiếng Việt nhất quán và luồng quay lại thanh toán vào [AGENTS.md](AGENTS.md).
- **Kiểm chứng:**
  - Frontend Vite Production Build: **PASS** (`1,915 modules`, `2.15s`, `0` lỗi).
  - Playwright Multi-Route Audit đã xác thực trên `http://127.0.0.1:5173/` (4 vai trò `USER`, `ADMIN`, `PROVIDER`, `EXPERT`, `40` lượt kiểm tra ở cả `1440px` và `375px`): **`0px` horizontal overflow**, **`0` page errors**, **`0` HTTP 500s**, **`0` redirect ngoài ý muốn**, đã kiểm tra trực quan ảnh chụp render thực tế.
- Hồ sơ bàn giao: [EDUSUGGEST_COMPREHENSIVE_PRODUCT_REFINEMENT_REPORT.md](docs/reports/EDUSUGGEST_COMPREHENSIVE_PRODUCT_REFINEMENT_REPORT.md).

## Creative Redesign — ADMIN, PROVIDER & EXPERT Workspaces (Editorial Modernism) — 2026-11-27

- **Trạng thái:** **`LIVE ON OFFICIAL 5173` (USER / Homepage / Marketplace / Checkout giữ nguyên 100%).** Áp dụng chuẩn thiết kế từ `emil-design-eng`, `impeccable` và `design-taste-frontend` trên bảng màu nhận diện Deep Navy, Smart Teal & Amber.
- **Các nâng cấp đã triển khai & xác minh trực quan:**
  - **Shared Operations Shell (`AdminLayout.vue`, `ProviderLayout.vue`, `ReviewerLayout.vue`, `global.css`):** mở rộng canvas lên `max-w-[1380px]`, tinh chỉnh browser surface (`caret-color`, custom scrollbar, press tactile `scale(0.97)`).
  - **ADMIN — Intelligent Operations Center (`AdminDashboard.vue`):** nối trực tiếp dữ liệu thật từ `/admin/analytics/summary`, `/admin/users`, `/admin/courses`, `/admin/categories`, `/admin/commerce/overview`, `/admin/provider-applications`, `/admin/assignment-queue`; bổ sung thanh Triage ưu tiên, bảng chỉ số Editorial 4 cột, biểu đồ phân bổ danh mục, Donut cơ cấu vai trò, tình trạng hàng đợi phân công tự động và danh mục phân hệ điều hành.
  - **PROVIDER — Creative Course Studio (`ProviderDashboard.vue`, `ProviderCourseEditor.vue`):** nâng cấp Studio Hub với thanh vòng đời xuất bản, danh sách khóa học kèm ảnh bìa 16:9 & mức độ hoàn thiện, khối Doanh số thật từ `/provider/sales/overview`; nâng cấp Course Editor thành Studio 2 vùng với Live Course Card Preview và Readiness Checklist cập nhật tức thì.
  - **EXPERT — Professional Review Studio (`ReviewerDashboard.vue`, `ReviewerAssignmentDetailView.vue`):** thay lưới 8 KPI đơn điệu bằng Academic Ledger 4 cột + Hộp thư nhiệm vụ ưu tiên kèm SLA & thanh tải công việc; nâng cấp Phòng duyệt chi tiết thành Studio 2 vùng với điều hướng bài học tương tác + khung đọc 68ch và Dock quyết định trực quan 3 lựa chọn (`APPROVED` / `NEEDS_REVISION` / `REJECTED`) có điểm trung bình dự kiến.
- **Kiểm chứng:** Frontend Vite build **PASS** (`1,914 modules`, `2.29s`); kiểm tra trực quan 5 ảnh chụp render thật trên `http://127.0.0.1:5173/` (`1440px` & mobile `375px`): **`0px` horizontal overflow**, **`0` page errors**. Backup trước chỉnh sửa lưu tại `D:\đồ án\EduSuggest_Cleanup_Archive_20261127\ui-redesign-backup\`.

## GĐ6.3E — Recommendation Quality Optimization (`TF-IDF + Cosine v2`) — 2026-11-27

- **Trạng thái:** **`RECOMMENDATION v2 LIVE ON OFFICIAL 5173/8000` (`RECOMMENDATION_ENGINE_VERSION=v2`, instant rollback to `v1`).** Giữ nguyên nền tảng TF-IDF + Cosine Similarity & kiến trúc corpus cache; nâng cấp tiền xử lý tiếng Việt/CNTT (`tech_*` cho `C++`, `C#`, `.NET`, `Node.js`, `Next.js`, `React`, `SQL`, `UI/UX`, `CI/CD`...), lọc boilerplate giáo dục + `max_df=0.65`, bổ sung Bigram (`0.65`), smooth sublinear TF, trọng số trường (`title=0.45, cat=0.25, desc=0.20, lessons=0.08`) và điểm tổng hợp ưu tiên nội dung (`text=0.72, cat=0.22`), giảm trọng số giao dịch `SANDBOX_PURCHASE` chưa học.
- **Kết quả khoa học (50/50 Split chống data leakage + Track7 + Live `8000`):**
  - Held-Out `TEST50` (Pure TF-IDF Retrieval): **P@5 `0.4320 → 0.6240` (`+44.4%`)**, **R@5 `0.6717 → 0.9767` (`+45.4%`)**, **F1@5 `0.5258 → 0.7615` (`+44.8%`)**, **NDCG@5 `0.6358 → 0.9259` (`+45.6%`)**, **MRR@5 `0.7687 → 0.9133` (`+18.8%`)**.
  - Domain-Coherent `TRACK7`: Course **P@5 `0.7714`** (`3.37×` Popularity, `4.36×` Random), **P@10 `0.5143 → 0.5857` (`+13.9%`)**, **Coverage@10 `42.0% → 46.0%`**, Material **P@5 `1.0000`**.
  - Live `8000` Warm Latency: Courses **`p50 = 81.84 ms` / `p95 = 114.90 ms`** (nhanh hơn baseline `101.71 ms`, `< 300 ms`), Materials **`p50 = 82.08 ms` / `p95 = 119.19 ms`**, `hidden_leaks = 0`; `14/14` Recommendation tests **PASS**.
- Hồ sơ bàn giao: [EDUSUGGEST_RECOMMENDATION_OPTIMIZATION_REPORT.md](docs/evaluation/EDUSUGGEST_RECOMMENDATION_OPTIMIZATION_REPORT.md), [recommendation-optimization-ablation.json](docs/evaluation/recommendation-optimization-ablation.json), [recommendation-optimization-ablation.csv](docs/evaluation/recommendation-optimization-ablation.csv).

## GĐ6.5I / GĐ6.5I.1 — Project Cleanup, Log Rotation (`10 MB × 5`) & Independent Tokenization Flag — 2026-11-27

- **Trạng thái:** **`CLEANUP & LOG ROTATION COMPLETED ON OFFICIAL 5173/8000`.** Giải phóng lũy kế **`~479 MB`** (project từ `631.78 MB` → **`~157.8 MB`**, không tính `venv/`/`node_modules/`/`.git/`): đã nén archive `system.log` (`381.75 MB` → `24.96 MB` `.log.gz` ngoài source tree), đưa `backend/logs/system.log` về `1.9 KB`, triển khai `WindowsSafeRotatingFileHandler` (`10 MB × 5`), tắt SQL `INFO` echo mặc định, lọc nhiễu `/api/health` & `/media/*`, tự động redact secrets/token, tách log giữa Backend `8000` / Worker / IPN Proxy / `SuKienThanhToan`, và bổ sung feature flag `VNPAY_TOKENIZATION_ENABLED` để tắt riêng Tokenization mà không xóa `PAYMENT_TOKEN_ENCRYPTION_KEY`.
- **Bảo toàn & Kiểm tra sau dọn dẹp:** giữ nguyên `100%` `EduSuggest` (`36` bảng, `a7b8c9d0e1f2`), Official Dataset V2, `private_storage`, backups, secrets, và `38` file test (`298` cases). Backend `8000`, Frontend `5173`, Public IPN Tunnel và `prod-assignment-worker-01` đều `PASS`.
- Hồ sơ bàn giao: [EDUSUGGEST_PROJECT_CLEANUP_REPORT.md](docs/reports/EDUSUGGEST_PROJECT_CLEANUP_REPORT.md), [README.md](README.md).

## GĐ6.5H.1 / Direct Official Deployment — VNPay Tokenization, Saved Payment Methods & Quick Checkout Live on Official `5173`/`8000` (`EduSuggest`) — 2026-11-27

- **Trạng thái:** **`OFFICIAL QUICK CHECKOUT & TOKENIZATION LIVE (PAYMENT_MODE=SANDBOX) ON 5173/8000/EduSuggest`.** Đã hoàn tất backup Production + kiểm chứng restore, nâng cấp schema `f6a7b8c9d0e1 → a7b8c9d0e1f2` (`35 → 36` bảng, thêm `PhuongThucThanhToan` và `ThanhToan.maPhuongThuc`), chuyển Public IPN về lại Backend Production `8000`, khởi động lại Backend `8000` và `prod-assignment-worker-01` trên `a7b8c9d0e1f2`. Sẵn sàng để người dùng nghiệm thu trực tiếp trên `http://127.0.0.1:5173/`.
- **Kiểm chứng trọng yếu đã hoàn tất:**
  - Migration Rehearsal (`upgrade → downgrade → reupgrade` `a7b8c9d0e1f2`, `36` bảng): **PASS**.
  - Security / Tokenization / Sandbox-Live Isolation / Worker Guard (`test_phase65h1_vnpay_tokenization.py`, `test_phase65f_sandbox_live_isolation.py`, `test_phase64d_production_worker_safety_guard.py`, `test_h06`): **PASS** (AES-256-GCM tách khóa khỏi DB & `SECRET_KEY`, key rotation, ownership/IDOR, consent lưu thẻ & consent thanh toán riêng từng đơn, chống replay & concurrent revoke/pay).
  - Frontend Vite Production Build (`1,914 modules`, `1.73s`) & Playwright Live Redirect (`verify-pay-create.html`, `0px` overflow, `0` page errors): **PASS**.
  - Backup Production `backups/phase65h1-pre-migration-20261127/EduSuggest_pre_a7b8c9d0e1f2.dump` (`258,444 bytes`, SHA-256 `DDF707BE8229F0EDBE1C7D00C296371F5D23D7BB996DA0E672BC73C8BD5716AA`, `pg_restore --list`: `400` entries): **PASS**.
  - Production `EduSuggest`: `a7b8c9d0e1f2`, `36` bảng, `120` khóa học, `421` bài học, `243` tài liệu, `150` LEGACY ACTIVE; `PAYMENT_MODE=SANDBOX`, VNPay Sandbox ON, Tokenization ON, Mock Payment OFF, VNPay Live OFF, Automatic Assignment & Accountability ON (`prod-assignment-worker-01` polling sạch mỗi `5s`), Financial Reconciliation Worker OFF.
  - Public IPN `https://sacrifice-portsmouth-executive-nicole.trycloudflare.com/api/payments/vnpay/ipn` → `8000` (`200 OK`), `/docs` và route nội bộ bị chặn `403`.
- **Kiểm tra chưa hoàn thành / ghi nhận trung thực:**
  - Chưa chạy lại nghiệm thu 3 luồng thẻ thật trên Staging `5176` theo phê duyệt chuyển thẳng sang nghiệm thu trực tiếp trên Production `5173`.
  - Lần chạy Full Backend Regression (`298` tests) đạt `295/298 PASS`; 3 test không thuộc Tokenization (`test_phase383_abrupt_worker_recovery`, `test_f02`, `test_f04` trong `test_phase47a2`) chưa xử lý lại để ưu tiên triển khai nhanh theo chỉ đạo.

## GĐ6.5H — VNPay Tokenization Readiness, Saved Payment Methods & Quick Checkout Architecture — 2026-11-27

- **Trạng thái:** **HOÀN TẤT KIỂM TOÁN READINESS TRỰC TIẾP VỚI MERCHANT `1JAMBSNH` (`READY — VNPAY CHẤP NHẬN LIVE token_create & pay_and_create TRÊN sandbox.vnpaytest.vn`) VÀ HOÀN THIỆN TOÀN BỘ THIẾT KẾ SCHEMA (`PhuongThucThanhToan`), BẢO MẬT MÃ HÓA TOKEN, CONSENT & KẾ HOẠCH TRIỂN KHAI. DỪNG LẠI CHỜ PHÊ DUYỆT MIGRATION `a7b8c9d0e1f2` — CHƯA THAY ĐỔI PRODUCTION `EduSuggest` (`35` BẢNG, `f6a7b8c9d0e1` NGUYÊN VẸN).**
- **Kiểm chứng trực tiếp Merchant `1JAMBSNH` (Live Probe, 0 giả lập):**
  - `https://sandbox.vnpaytest.vn/token_ui/create-token.html` (`token_create`) → **`HTTP 302 → /token_ui/vi/vnpay/verify.html?token=...`** (Merchant được cấp quyền).
  - `https://sandbox.vnpaytest.vn/token_ui/pay-create-token.html` (`pay_and_create`) → **`HTTP 302 → /token_ui/vi/vnpay/verify-pay-create.html?token=...`** (Merchant được cấp quyền).
  - `payment-token.html` (`token_pay`) & `remove-token.html` (`token_remove`) trả `HEAD 200 OK`; xác nhận VNPay Token API v2.1.0 dùng tham số `snake_case` + `HMAC-SHA512` và luôn giữ OTP ngân hàng.
- **Thiết kế đề xuất chờ phê duyệt:** Migration `f6a7b8c9d0e1 → a7b8c9d0e1f2` (bảng `PhuongThucThanhToan` với mã hóa AES-256-GCM tách khóa khỏi DB, partial unique index tối đa 1 mặc định/(user, env), cô lập tuyệt đối `SANDBOX`/`LIVE`, tách biệt Storage Consent và Per-Order Consent).
- Hồ sơ bàn giao: [EDUSUGGEST_VNPAY_TOKENIZATION_READINESS_REPORT.md](docs/reports/EDUSUGGEST_VNPAY_TOKENIZATION_READINESS_REPORT.md), [EDUSUGGEST_SAVED_PAYMENT_METHODS_DESIGN_REPORT.md](docs/reports/EDUSUGGEST_SAVED_PAYMENT_METHODS_DESIGN_REPORT.md), [EDUSUGGEST_PAYMENT_CONSENT_AND_SECURITY_REPORT.md](docs/reports/EDUSUGGEST_PAYMENT_CONSENT_AND_SECURITY_REPORT.md), [EDUSUGGEST_TOKENIZATION_SCHEMA_MIGRATION_PLAN.md](docs/reports/EDUSUGGEST_TOKENIZATION_SCHEMA_MIGRATION_PLAN.md), [EDUSUGGEST_QUICK_CHECKOUT_IMPLEMENTATION_PLAN.md](docs/reports/EDUSUGGEST_QUICK_CHECKOUT_IMPLEMENTATION_PLAN.md).

## GĐ6.5G — Official VNPay Transaction Verification, Financial Reconciliation Readiness & Production Payment Worker Safety Plan — 2026-11-27

- **Trạng thái:** **HOÀN TẤT KIỂM CHỨNG TRUNG THỰC PRODUCTION `5173`/`8000`/`EduSuggest`, PHÂN TÍCH KỸ THUẬT QUERYDR `RspCode 99`, ĐÁNH GIÁ ĐỐI SOÁT THỦ CÔNG ADMIN VÀ LẬP PHƯƠNG ÁN SAFETY GUARD CHO PRODUCTION PAYMENT RECONCILIATION WORKER. DỪNG LẠI CHỜ PHÊ DUYỆT PHƯƠNG ÁN WORKER TÀI CHÍNH VÀ/HOẶC GIAO DỊCH CHÍNH THỨC TRÊN `5173`.**
- **Kiểm chứng trung thực giao dịch chính thức (`EduSuggest` READ ONLY):** Xác minh trực tiếp PostgreSQL `EduSuggest` và log Production Backend `8000` (`task-5047.log`) ghi nhận hiện vẫn là **`0` `DonHang` / `0` `ThanhToan` / `0` `SANDBOX_PURCHASE`** (chưa có request `POST /api/orders` hay IPN thật nào gửi tới cổng `8000` kể từ lúc cutover; tuyệt đối không tạo giao dịch giả). Toàn bộ baseline Production nguyên vẹn: `f6a7b8c9d0e1`, `35` bảng, `120` khóa học, `421` bài học, `243` tài liệu, **`150/150 LEGACY ACTIVE`** (`moiTruongThanhToan IS NULL`), `304` lịch sử học tập, `prod-assignment-worker-01` polling sạch mỗi `5s`, `296/296` Backend Regression PASS, Frontend Vite Build PASS.
- **QueryDR `RspCode 99` & Manual ADMIN Reconciliation Readiness:** Phân tích đủ 7 yếu tố kỹ thuật (endpoint, merchant `1JAMBSNH`, chữ ký pipe-delimited HMAC-SHA512, `vnp_TxnRef`, `vnp_TransactionDate` vs `vnp_CreateDate`, `vnp_IpAddr`/IP allowlist, quyền API Merchant Sandbox — phân loại trung thực `UNVERIFIED_EXTERNAL_API`); đánh giá chi tiết 6 tình huống đối soát thủ công của ADMIN (đủ an toàn cho `PAYMENT_MODE=SANDBOX`, chưa đủ điều kiện mở `PAYMENT_MODE=LIVE`).
- **Production Payment Reconciliation Worker Safety Plan:** Trình phương án 9 lớp bảo vệ fail-closed cho `run_payment_reconciliation_worker.py` (`--allow-production-database`, `f6a7b8c9d0e1`, `PAYMENT_MODE` validation, cô lập môi trường Sandbox/Live, lease/fencing, chống double-refund khi `UNKNOWN`, graceful shutdown, emergency stop) — **chưa kích hoạt**, chờ phê duyệt riêng.
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE6_OFFICIAL_VNPAY_TRANSACTION_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_OFFICIAL_VNPAY_TRANSACTION_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE6_PAYMENT_RECONCILIATION_READINESS_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_PAYMENT_RECONCILIATION_READINESS_REPORT.md), [EDUSUGGEST_PHASE6_PRODUCTION_PAYMENT_WORKER_SAFETY_PLAN.md](docs/reports/EDUSUGGEST_PHASE6_PRODUCTION_PAYMENT_WORKER_SAFETY_PLAN.md).

## GĐ6.5F — Sandbox/Live Schema Migration (`f6a7b8c9d0e1`) & Official Marketplace Activation (`5173`/`8000`) — 2026-11-27

- **Trạng thái:** **`OFFICIAL MARKETPLACE LIVE (PAYMENT_MODE=SANDBOX) ON 5173/8000/EduSuggest`. HOÀN TẤT NGHIỆM THU VNPAY SANDBOX THẬT TRÊN STAGING (`ORD-20261126-C138F27B` `PAID`, `maGiaoDichCong=15750717`), BACKUP PRODUCTION + RESTORE VERIFY, MIGRATION REHEARSAL, FULL REGRESSION (`296/296 PASS`), MIGRATE PRODUCTION `EduSuggest` → `f6a7b8c9d0e1` (`35` BẢNG), KHỞI ĐỘNG LẠI `prod-assignment-worker-01`, CHUYỂN PUBLIC IPN SANG `8000` VÀ KÍCH HOẠT `PAYMENT_MODE=SANDBOX` TRÊN `5173`/`8000`. CHỜ NGƯỜI DÙNG THỰC HIỆN GIAO DỊCH VNPAY SANDBOX CHÍNH THỨC TRÊN `5173` ĐỂ NGHIỆM THU TRƯỚC/SAU.**
- **Nghiệm thu Staging Live VNPay Sandbox (`5176`/`8003`):** Đơn thật `ORD-20261126-C138F27B` (`549,000 VND`, khóa #21), giao dịch VNPay thật `15750717`, IPN thật qua Cloudflare Tunnel (`ALLOW_IPN 200 OK`), `Enrollment #1924 ACTIVE`, Notification `ORDER_PAID`, Admin Revenue & Provider `fpt_software_academy` Sales cập nhật thực tế; xử lý sạch toàn bộ đơn Staging hết hạn TTL (`0` đơn `PENDING` tồn đọng) và dừng Staging `8003` trước cutover.
- **Migration `e5f6a7b8c9d0 → f6a7b8c9d0e1` & `PAYMENT_MODE`:** Thêm `moiTruongThanhToan` (`MOCK` | `SANDBOX` | `LIVE`) vào `DonHang`, `ThanhToan`, `HoanTienNgoaiLe`, `DangKyKhoaHoc` (nullable cho `LEGACY`/`FREE`), mở rộng `ck_ThanhToan_congThanhToan` thêm `VNPAY_LIVE` + `ck_ThanhToan_gateway_env_consistent`, mở rộng `ck_DangKyKhoaHoc_nguonCapQuyen` thêm `SANDBOX_PURCHASE` (không chặn mua tiền thật khi chuyển `LIVE`), tách bạch doanh thu Sandbox/Live trên ADMIN & PROVIDER, banner Sandbox trên Checkout.
- **Backup, Rehearsal & Regression:** Backup `backups/phase65f-pre-migration-20261127/` (`EduSuggest.pre-phase65f.dump` + media + private storage + source + `SHA256SUMS.txt`); Migration Rehearsal (`upgrade → downgrade → reupgrade`) **PASS**; **Full Backend Regression: `296/296 PASS`** (`0 FAIL`, `0 SKIPPED`); **Frontend Vite Build: PASS** (`1,912 modules`, `3.06s`).
- **Official Production (`5173`/`8000`/`EduSuggest`):** `f6a7b8c9d0e1`, `35` bảng, `120` khóa, `421` bài, `243` tài liệu, `150/150 LEGACY ACTIVE` (`moiTruongThanhToan IS NULL`), `304` lịch sử, `0` đơn giả; `paymentMode=SANDBOX`, `vnpaySandboxEnabled=true`, `mockPaymentEnabled=false`, `enrollmentGateEnabled=true`; `prod-assignment-worker-01` polling sạch mỗi `5s`; Public IPN `https://sacrifice-portsmouth-executive-nicole.trycloudflare.com/api/payments/vnpay/ipn` chỉ mở `GET /api/payments/vnpay/ipn` → `8000` (`403` mọi route nội bộ); `PAYMENT_RECONCILIATION_WORKER_ENABLED=False` (chưa bật worker tài chính Production).
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE6_SANDBOX_LIVE_SCHEMA_MIGRATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_SANDBOX_LIVE_SCHEMA_MIGRATION_REPORT.md), [EDUSUGGEST_PHASE6_PAYMENT_MODE_IMPLEMENTATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_PAYMENT_MODE_IMPLEMENTATION_REPORT.md), [EDUSUGGEST_PHASE6_SANDBOX_LIVE_ENROLLMENT_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_SANDBOX_LIVE_ENROLLMENT_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE6_OFFICIAL_MARKETPLACE_ACTIVATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_OFFICIAL_MARKETPLACE_ACTIVATION_REPORT.md), [EDUSUGGEST_PHASE6_VNPAY_LIVE_TRANSITION_GUIDE.md](docs/reports/EDUSUGGEST_PHASE6_VNPAY_LIVE_TRANSITION_GUIDE.md).

## GĐ6.5 — VNPay Sandbox Acceptance, Payment Reconciliation & Financial Safety — 2026-11-27

- **Trạng thái:** **HOÀN TẤT 100% NGHIỆM THU PROTOCOL VNPAY v2.1.0, FINANCIAL SAFETY, DURABLE PAYMENT RECONCILIATION WORKER & MARKETPLACE PLAYWRIGHT E2E TRÊN STAGING (`5176`/`8003`/`EduSuggest_phase4_test`). PRODUCTION `EduSuggest` (`5173`/`8000`) GIỮ NGUYÊN 100% READ ONLY & WORKER `prod-assignment-worker-01` (`PID 32604`) ĐANG CHẠY ỔN ĐỊNH. LIVE VNPAY SANDBOX ĐƯỢC PHÂN LOẠI TRUNG THỰC LÀ `BLOCKED` DO CHƯA CẤU HÌNH `VNPAY_TMN_CODE`, `VNPAY_HASH_SECRET` VÀ PUBLIC HTTPS `VNPAY_IPN_URL`. DỪNG LẠI CHỜ PHÊ DUYỆT.**
- **Phân loại kết quả kiểm chứng:**
  - **VNPay API v2.1.0 Protocol Validation (`payment_providers.py`):** **PASS** (100% khớp đặc tả VNPay v2.1.0: `HMAC-SHA512`, `quote_plus`, `VND × 100`, `Asia/Ho_Chi_Minh`, `HARDEN-01` yêu cầu đồng thời `vnp_ResponseCode=00` & `vnp_TransactionStatus=00`, pipe-delimited QueryDR/Refund, khóa cứng không cho bật trên `APP_ENV=production`).
  - **Mock Payment, Financial Integrity & Durable Payment Reconciliation Worker (`EduSuggest_phase4_test`):** **`47/47` Phase 4 pytest PASS (`48.74s`, `0 FAIL`, `0 SKIPPED`)** (COM-01/02/03, 100× replay idempotency, 20× duplicate callbacks, `EXCESS_PAYMENT` / `PARTIAL_OVERCHARGE` / `FULL_ORDER` refund, append-only `SuKienThanhToan` trigger, durable `FOR UPDATE SKIP LOCKED` + lease/fencing/stale-lease worker; `run_payment_reconciliation_worker.py` giữ nguyên fail-closed chặn Production `EduSuggest`).
  - **Marketplace UI/UX & Playwright E2E (`5176`/`8003`):** **PASS** (`7/7` màn hình USER/ADMIN/PROVIDER gồm mobile `375px`, `0px` horizontal overflow, `0` page errors). Phát hiện & khắc phục ngay 2 lỗi UI: `ISSUE-010` (`20px` mobile header overflow tại `375px` trên `UserHeader.vue`) và `ISSUE-011` (`"Miễn phí"` → `"0 ₫"` cho KPI doanh thu/hoàn tiền bằng `0` trên `AdminCommerceView.vue` & `ProviderSalesView.vue`). Frontend Vite production build: **PASS** (`1,912 modules`, `1.75s`).
  - **Live VNPay Sandbox (Payment / IPN / QueryDR / Refund):** **`BLOCKED`** — thiếu `VNPAY_TMN_CODE`, `VNPAY_HASH_SECRET` và Public HTTPS `VNPAY_IPN_URL` (không bịa credentials, không tự mở tunnel).
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE6_VNPAY_CONFIGURATION_READINESS_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_VNPAY_CONFIGURATION_READINESS_REPORT.md), [EDUSUGGEST_PHASE6_VNPAY_SANDBOX_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_VNPAY_SANDBOX_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE6_PAYMENT_RECONCILIATION_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_PAYMENT_RECONCILIATION_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE6_FINANCIAL_SAFETY_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_FINANCIAL_SAFETY_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE6_MARKETPLACE_E2E_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_MARKETPLACE_E2E_REPORT.md), [EDUSUGGEST_PHASE6_PAYMENT_DEPLOYMENT_READINESS_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_PAYMENT_DEPLOYMENT_READINESS_REPORT.md), [EDUSUGGEST_VNPAY_SANDBOX_SETUP_GUIDE.md](docs/reports/EDUSUGGEST_VNPAY_SANDBOX_SETUP_GUIDE.md), [phase65-feature-flags-manifest.json](docs/reports/phase65-feature-flags-manifest.json).

## GĐ6.4D — Production Assignment Worker Safety Hardening & Controlled Activation — 2026-11-27

- **Trạng thái:** **`PRODUCTION WORKER RUNNING – READY FOR VALID SUBMISSIONS`. HOÀN TẤT NÂNG CẤP SAFETY GUARD `--allow-production-database`, ĐẠT `288/288` BACKEND REGRESSION PASS, SAO LƯU & KÍCH HOẠT CÓ KIỂM SOÁT AUTOMATIC ASSIGNMENT + ACCOUNTABILITY + 1 PRODUCTION WORKER (`prod-assignment-worker-01`, `PID 32604`) TRÊN PRODUCTION (`5173`/`8000`/`EduSuggest`). DỪNG LẠI CHỜ PHÊ DUYỆT GĐ6.5 — VNPAY SANDBOX ACCEPTANCE.**
- **Safety Guard Hardening (`backend/scripts/run_assignment_worker.py`):** Giữ mặc định fail-closed; bổ sung `--allow-production-database` yêu cầu đồng thời `APP_ENV=production` + `--expected-database EduSuggest` + `current_database() == 'EduSuggest'` + `alembic_version == 'e5f6a7b8c9d0'` + `verify_database_schema_compatibility(require_marketplace_tables=True)` + `AUTO_ASSIGNMENT_WORKFLOW_ENABLED=True` + `AUTO_ASSIGNMENT_WORKER_ENABLED=True`; tách độc lập `ACCOUNTABILITY_ENABLED`; chặn tuyệt đối wildcard/substring và dùng sai cờ trên DB test. Bổ sung 3 ops script dùng `$PSScriptRoot` (`prod_assignment_worker_start/status/stop.ps1`, không lưu secrets).
- **Regression Gate & Fix:** Sửa `with_for_update(of=KhoaHoc)` trong `workflow_repository.py` (khắc phục lỗi PostgreSQL outer join `FOR UPDATE`). Bổ sung `tests/test_phase64d_production_worker_safety_guard.py` (14 test). **Full Backend Regression: `288/288 PASS` (`107.09s`, 0 FAIL, 0 SKIPPED)**; **Frontend Vite Build: PASS (`2.02s`)**.
- **Production Activation & Post-Activation Verification (`5173`/`8000`/`EduSuggest`):**
  - Backup `backups/phase64d-pre-activation-20261127/` (`EduSuggest.pre-phase64d.dump` restore verify PASS, `SHA256SUMS.txt`).
  - Kích hoạt `AUTO_ASSIGNMENT_WORKFLOW_ENABLED=True`, `AUTO_ASSIGNMENT_WORKER_ENABLED=True`, `ACCOUNTABILITY_ENABLED=True` (giữ nguyên Marketplace/Enrollment Gate ON; Mock Payment/VNPay/Financial Workers OFF).
  - Worker `prod-assignment-worker-01` (`PID 32604`) hoàn tất `20` chu kỳ poll liên tiếp sạch (`0` lỗi, `0` phân công bất thường, `0` vi phạm hồi tố); bảo toàn `35` bảng, `e5f6a7b8c9d0`, `120` khóa, `421` bài, `243` tài liệu, `150 LEGACY ACTIVE`, `300` lịch sử; `#27`/`#31`/`#132` giữ nguyên; Playwright `5173` 4 màn hình (`0px` overflow, `0` page errors).
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE6_PRODUCTION_WORKER_SAFETY_HARDENING_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_PRODUCTION_WORKER_SAFETY_HARDENING_REPORT.md), [EDUSUGGEST_PHASE6_ASSIGNMENT_WORKER_OPERATIONS_GUIDE.md](docs/reports/EDUSUGGEST_PHASE6_ASSIGNMENT_WORKER_OPERATIONS_GUIDE.md), [EDUSUGGEST_PHASE6_PRODUCTION_ASSIGNMENT_ACTIVATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_PRODUCTION_ASSIGNMENT_ACTIVATION_REPORT.md), [EDUSUGGEST_PHASE6_ASSIGNMENT_POST_ACTIVATION_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_ASSIGNMENT_POST_ACTIVATION_ACCEPTANCE_REPORT.md), [phase64-feature-flags-and-rollback-manifest.json](docs/reports/phase64-feature-flags-and-rollback-manifest.json).

## GĐ6.4 — Automatic Expert Assignment Acceptance & Controlled Activation Readiness — 2026-11-27

- **Trạng thái:** **HOÀN TẤT 100% GĐ6.4A–C (EXPERT READINESS, STAGING ACCEPTANCE 8005/5178, DURABLE WORKER, ACCOUNTABILITY, PLAYWRIGHT E2E, REGRESSION PASS). DỪNG TRƯỚC GĐ6.4D PRODUCTION WORKER ACTIVATION DO RÀO CẢN SAFETY GUARD `ALLOWED_TEST_DATABASES` TRONG `run_assignment_worker.py` (THEO ĐÚNG MỤC 18) — PRODUCTION `5173`/`8000`/`EduSuggest` GIỮ NGUYÊN TRẠNG AN TOÀN, CHỜ PHÊ DUYỆT.**
- **GĐ6.4A (Expert Readiness & Backlog Dry-Run trên `EduSuggest` READ ONLY):**
  - `20` tài khoản `EXPERT` (`13 VERIFIED` & `ACTIVE` đủ điều kiện ngay, `7 DRAFT`, `0` đang nghỉ, `0` bị khóa) + `1` hồ sơ legacy `USER` (`linhphuong123`, bị loại tuyệt đối).
  - Độ phủ chuyên môn: **`24/24` danh mục (`100%`)** được phủ bởi 13 chuyên gia `VERIFIED` (tổng công suất **`65`** nhiệm vụ đồng thời).
  - Trọng số `assignment_scoring.py` (`3.2.0`) & `CauHinhPhanCong` khớp 100% baseline GĐ3 (`50/35/30/10/10`, max `5` tải, `24h/72h/168h`, warn `2`, lock `4`, nghỉ tối đa `30` ngày).
  - Backlog Dry-Run: **`0`** jobs trong `HangDoiPhanCong`, **`0`** nhiệm vụ trong `PhanCongKiemDuyet`, **`0`** quá hạn, **`0`** vi phạm hồi tố; `#27`/`#31`/`#132` không bị tự động enqueue.
- **GĐ6.4B–C (Staging Cô lập `edusuggest_phase64_staging`, `8005`/`5178`):**
  - Kiểm chứng xuyên suốt Provider tạo khóa học + bài học + gửi duyệt idempotent → 2 worker chạy đồng thời (`SKIP LOCKED`) → chặn Expert IDOR (`403`) → Decline + ghi nhận vi phạm `CONFIRMED` + tự động phân công lại → `NEEDS_REVISION` → Provider sửa & gửi lại → Vòng 2 `APPROVED` (giữ nguyên 3 lịch sử phân công) → ADMIN giám sát & Playwright E2E 4 giao diện (`0px` overflow, `0` page errors).
  - Kiểm chứng Durable Worker, Concurrency, Accountability & Private File Authorization (`14/14` targeted pytest PASS, `274/274` full Backend regression PASS, Vite build PASS).
- **GĐ6.4D Blocker (`run_assignment_worker.py:36`):** `ALLOWED_TEST_DATABASES = frozenset({"EduSuggest_phase3_test", "EduSuggest_phase4_test"})` cố ý chặn `"EduSuggest"` (`exit 3`) và được test `test_worker_launcher_aborts_on_wrong_expected_db` bảo vệ. Chờ phê duyệt riêng cho phương án `--allow-production-database` hoặc chuyển sang **GĐ6.5 — VNPay Sandbox Acceptance**.
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE6_EXPERT_ASSIGNMENT_READINESS_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_EXPERT_ASSIGNMENT_READINESS_REPORT.md), [EDUSUGGEST_PHASE6_AUTOMATIC_ASSIGNMENT_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_AUTOMATIC_ASSIGNMENT_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE6_DURABLE_ASSIGNMENT_WORKER_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_DURABLE_ASSIGNMENT_WORKER_REPORT.md), [EDUSUGGEST_PHASE6_ACCOUNTABILITY_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_ACCOUNTABILITY_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE6_EXPERT_WORKFLOW_E2E_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_EXPERT_WORKFLOW_E2E_REPORT.md), [EDUSUGGEST_PHASE6_ASSIGNMENT_ACTIVATION_DRY_RUN_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_ASSIGNMENT_ACTIVATION_DRY_RUN_REPORT.md), [EDUSUGGEST_PHASE6_CONTROLLED_ASSIGNMENT_ACTIVATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_CONTROLLED_ASSIGNMENT_ACTIVATION_REPORT.md), [phase64-feature-flags-and-rollback-manifest.json](docs/reports/phase64-feature-flags-and-rollback-manifest.json).

## GĐ6.3 — Controlled Production Deployment & Scientific Recommendation Evaluation — 2026-11-27

- **Trạng thái:** **HOÀN TẤT 100% GĐ6.3A–D: GIẢI QUYẾT REGRESSION BLOCKER (`274/274 PASS`), NÂNG CẤP CONTENT-HASH CACHE, TRIỂN KHAI CÓ KIỂM SOÁT LÊN PRODUCTION (`5173`/`8000`/`EduSuggest`) VÀ HOÀN THÀNH ĐÁNH GIÁ KHOA HỌC THUẬT TOÁN GỢI Ý. DỪNG LẠI CHỜ PHÊ DUYỆT GĐ6.4 — AUTOMATIC EXPERT ASSIGNMENT ACCEPTANCE.**
- **GĐ6.3A (Regression Blocker Resolution):** Xác định nguyên nhân gốc lỗi `test_phase383_abrupt_worker_recovery.py` là tiến trình worker mồ côi `stage-0056473c` (PID `23680`/`10460`) từ GĐ3 tranh chấp job trên `EduSuggest_phase3_test`; đã dừng tiến trình mồ côi và chạy `EDUSUGGEST_TEST_DB_NAME=EduSuggest_phase4_test` (giữ `EduSuggest_phase3_test` ở `c3d4e5f6a7b8` cho `test_h06`). Kết quả: `test_phase383` **3/3 PASS liên tiếp** + Full Backend Regression **`274/274 PASS` (`161.26s`, 0 FAIL, 0 SKIPPED)**.
- **GĐ6.3B (Cache Audit & Mathematical Equivalence):** Nâng cấp `_course_corpus_fingerprint` và `_material_corpus_fingerprint` sang PostgreSQL content-hash `md5(string_agg(...))` bao phủ 100% cột văn bản/trạng thái + `RLock` + giới hạn bộ nhớ (`5.70 MB` sau 15 rebuild) + kiểm thử `test_phase63_cache_and_metrics.py` (`3/3 PASS`). Tương đương toán học 8 Official Personas: **`max_score_abs_diff = 0.0`** (`tolerance = 1e-12`).
- **GĐ6.3C (Controlled Production Deployment `5173`/`8000`):** Backup đầy đủ `backups/phase63-pre-deploy-20261127/` (`EduSuggest.pre-phase63.dump` restore verify PASS trên DB tạm, `private-storage-pre-phase63.zip`, `deployed-source-phase63.zip`, `SHA256SUMS.txt`, rollback manifest). Ẩn khóa nháp `#27` trên `EduSuggest` (`0` enrollments/history/orders), restart Production Backend `8000` giữ nguyên toàn bộ Feature Flags. Kiểm chứng Production READ-ONLY: **Recommendation HTTP Warm p50 = `101.71 ms`, p95 = `144.50 ms`, Cold = `346.13 ms`** (**149.8× nhanh hơn** GĐ6.1); `/courses/6` đúng FPT & `5 bài giảng` (`0` rò rỉ); `120/120` WebP `image/webp`; `150/150 LEGACY ACTIVE` & `300` history nguyên vẹn; Playwright `5173` `0px` overflow & `0` page errors.
- **GĐ6.3D (Scientific Recommendation Evaluation):** Pipeline tái lập `backend/scripts/phase63_scientific_rec_eval.py` (READ-ONLY trên Official Dataset V2, nhãn liên quan độc lập 24 danh mục). Courses (7 Personalized Personas): TF-IDF + Cosine đạt `P@5=0.1429`, `HR@5=0.5714`, `NDCG@5=0.1671`, `MRR@5=0.3857`, **`Coverage@10=57.43%`** (vượt trội `Latest` `0.0000` / `10.89%` coverage; báo cáo trung thực `Popularity` cao hơn ở `P@5=0.3714` nhưng không cá nhân hóa `Coverage@10=10.89%`). Xuất đầy đủ JSON, CSV, 4 biểu đồ `matplotlib` và 8 Persona Case Studies.
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE6_REGRESSION_BLOCKER_RESOLUTION_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_REGRESSION_BLOCKER_RESOLUTION_REPORT.md), [EDUSUGGEST_PHASE6_RECOMMENDATION_CACHE_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_RECOMMENDATION_CACHE_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE6_CONTROLLED_PRODUCTION_DEPLOYMENT_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_CONTROLLED_PRODUCTION_DEPLOYMENT_REPORT.md), [EDUSUGGEST_PHASE6_SCIENTIFIC_RECOMMENDATION_EVALUATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_SCIENTIFIC_RECOMMENDATION_EVALUATION_REPORT.md), [EDUSUGGEST_PHASE6_RECOMMENDATION_BASELINE_COMPARISON_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_RECOMMENDATION_BASELINE_COMPARISON_REPORT.md), [EDUSUGGEST_PHASE6_RECOMMENDATION_CASE_STUDIES.md](docs/reports/EDUSUGGEST_PHASE6_RECOMMENDATION_CASE_STUDIES.md), [EDUSUGGEST_PHASE6_FINAL_PERFORMANCE_BENCHMARK_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_FINAL_PERFORMANCE_BENCHMARK_REPORT.md), [production-phase63-rollback-manifest.json](docs/reports/production-phase63-rollback-manifest.json).

## GĐ6.2 — Core Performance Optimization, Functional Fixes & Comprehensive UI/UX Polish (Staging) — 2026-11-27

- **Trạng thái:** **HOÀN TẤT TOÀN BỘ TỐI ƯU HIỆU NĂNG, KHẮC PHỤC 2 LỖI P1, HOÀN THIỆN UI/UX & PLAYWRIGHT E2E TRÊN MÔI TRƯỜNG STAGING ĐỘC LẬP (`http://127.0.0.1:5177/` ↔ `http://127.0.0.1:8004/api`, DB `edusuggest_phase62_staging`). PRODUCTION `EduSuggest` GIỮ NGUYÊN 100% READ ONLY — DỪNG CHỜ PHÊ DUYỆT TRIỂN KHAI GĐ6.3.**
- **`ISSUE-009` (P1 – Recommendation Engine Performance):** Khử nút thắt cổ chai `O(N²)` re-tokenization trong `content_recommendation.py` + bổ sung thread-safe, DB-isolated, fingerprint-validated corpus cache trong `recommendation_service.py` (**bảo toàn 100% công thức TF-IDF & Cosine Similarity**).
  - `recommend_courses` Warm p50: **`15,232 ms → 113.31 ms`** (**134.4× nhanh hơn**, p95 `166.68 ms`, cold `584.02 ms`, 8-thread stampede `0` lỗi, RAM `6.83 MB`).
  - **Exact Equivalence 8 Official Personas (READ-ONLY trên Production `EduSuggest`):** **`16/16` (100%)** khớp tuyệt đối Top-5 Khóa học & Tài liệu.
- **`ISSUE-002` (P1 – Public Course Detail):** Bổ sung `tenNhaCungCap`, `soLuongBaiHoc`, `deCuongCongKhai` vào `CourseDetailResponse` & `CourseDetail.vue` (giữ `baiHocs = []`, 0 rò rỉ nội dung trả phí/video). `/courses/6` hiển thị `"Học viện Phần mềm FPT"`, `"5 bài giảng"` và 5 bài đề cương khóa.
- **UI/UX Polish (`emil-design-eng`, `impeccable`, `design-taste-frontend`) & Data Fixes:**
  - `ISSUE-001` (P2): Sửa tràn ngang mobile bằng `min-w-0`, `minmax(0,1fr)`, responsive typography → **`0px` overflow** trên toàn bộ 7 viewport (`320px–1920px`).
  - `ISSUE-003` (P2): Ảnh bìa `CourseCard.vue` chuẩn `aspect-video` 16:9 sạch, đưa badge Danh mục & Trình độ vào thân thẻ trắng.
  - `ISSUE-006` (P2): Khôi phục Header 2 tầng gọn nhẹ (`UserHeader.vue`) cho trang con, tự ẩn trên Homepage/Checkout/Auth.
  - `ISSUE-004` (P2): Ẩn khóa nháp `#27` trên `edusuggest_phase62_staging` ONLY; `ISSUE-005` đóng (`0.097 ms`, 84% selectivity); `ISSUE-007` giữ `#31`/`#132` ở `HIDDEN`/`PENDING`.
- **Kiểm chứng:** Playwright Interactive E2E (`ISSUE-008`) PASS đủ 4 vai trò (`USER`, `ADMIN`, `PROVIDER`, `EXPERT`) + YouTube embed `804×451` + `0` page errors + 11 ảnh chụp After; Backend `test_phase62_perf_and_public_course.py` **2/2 PASS** (tổng `270/271` PASS); Frontend Vite production build **PASS** (`1,912 modules`, `1.83s`).
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE6_RECOMMENDATION_PERFORMANCE_OPTIMIZATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_RECOMMENDATION_PERFORMANCE_OPTIMIZATION_REPORT.md), [EDUSUGGEST_PHASE6_FUNCTIONAL_FIXES_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_FUNCTIONAL_FIXES_REPORT.md), [EDUSUGGEST_PHASE6_UI_UX_POLISH_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_UI_UX_POLISH_REPORT.md), [EDUSUGGEST_PHASE6_PLAYWRIGHT_E2E_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_PLAYWRIGHT_E2E_REPORT.md), [EDUSUGGEST_PHASE6_VISUAL_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_VISUAL_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE6_CONTROLLED_DEPLOYMENT_PLAN.md](docs/reports/EDUSUGGEST_PHASE6_CONTROLLED_DEPLOYMENT_PLAN.md), [phase62-visual-comparison-gallery.html](docs/reports/phase62-visual-comparison-gallery.html), [EDUSUGGEST_PHASE6_ISSUE_REGISTRY.json](docs/reports/EDUSUGGEST_PHASE6_ISSUE_REGISTRY.json).

## GĐ6.1 — Comprehensive System Audit & Functional Acceptance — 2026-11-27

- **Trạng thái:** **HOÀN TẤT KIỂM TOÁN TOÀN DIỆN HỆ THỐNG (PRODUCTION 100% READ ONLY, KHÔI PHỤC CHỤP ẢNH CHROME HEADLESS CÔ LẬP, ĐO HIỆU NĂNG/BẢO MẬT THỰC TẾ, 269/269 BACKEND PASS, VITE BUILD PASS). DỪNG CHỜ PHÊ DUYỆT GĐ6.2.**
- **Khôi phục Browser Automation:** Khôi phục chụp ảnh trình duyệt thật bằng Chrome `--headless=new` với profile cô lập (`media/phase6-audit/isolated-browser-profile`) → xuất và kiểm tra trực quan `7/7` ảnh PNG (`1440px`, `768px`, `375px`). *(Interactive click-flow & video playback cần Playwright ở GĐ6.2.)*
- **Phát hiện thực tế (`9` issues: `0 P0`, `2 P1`, `6 P2`, `1 P3`):**
  - **P1 (`ISSUE-009`):** Đo thực tế `recommend_courses` mất `p50 = 15,232 ms` (max `18,277 ms`) do tính lại TF-IDF không cache + N+1 trên 421 bài học V2; đề xuất cache RAM + eager-load ở GĐ6.6 (giữ nguyên công thức TF-IDF).
  - **P1 (`ISSUE-002`):** `CourseDetail.vue` hiển thị `0 bài giảng` và thiếu tên nhà cung cấp cho khách chưa đăng nhập do public API chưa trả `soLuongBaiHoc` và tên từ `NhaCungCapKhoaHoc → NguoiDung`.
  - **P2:** Tràn ngang mobile `375px` trên `UserHome.vue` (`ISSUE-001`), badge đè góc ảnh bìa WebP trên `CourseCard.vue` (`ISSUE-003`), tiêu đề `#27` còn `(Khóa học đang biên soạn)` (`ISSUE-004`), `Seq Scan` trên `KhoaHoc` (`ISSUE-005`), xác nhận Header 1/2 tầng (`ISSUE-006`), `#31`/`#132` giữ `HIDDEN`/`PENDING` (`ISSUE-007`).
- **Kiểm chứng:** Static security scan (`0` `v-html`, `0` raw f-string SQL, `0` hardcoded URL) + `10/10` live security probes PASS; **`269/269` Backend Regression PASS** (`106.04s`, `0 FAIL`, `0 SKIPPED`); Frontend Vite build **PASS** (`1,912 modules`, `2.06s`).
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE6_COMPREHENSIVE_SYSTEM_AUDIT_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_COMPREHENSIVE_SYSTEM_AUDIT_REPORT.md), [EDUSUGGEST_PHASE6_FUNCTIONAL_COVERAGE_MATRIX.md](docs/reports/EDUSUGGEST_PHASE6_FUNCTIONAL_COVERAGE_MATRIX.md), [EDUSUGGEST_PHASE6_UI_UX_AUDIT_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_UI_UX_AUDIT_REPORT.md), [EDUSUGGEST_PHASE6_SECURITY_AUDIT_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_SECURITY_AUDIT_REPORT.md), [EDUSUGGEST_PHASE6_PERFORMANCE_AUDIT_REPORT.md](docs/reports/EDUSUGGEST_PHASE6_PERFORMANCE_AUDIT_REPORT.md), [EDUSUGGEST_PHASE6_RECOMMENDATION_EVALUATION_PLAN.md](docs/reports/EDUSUGGEST_PHASE6_RECOMMENDATION_EVALUATION_PLAN.md), [EDUSUGGEST_PHASE6_ISSUE_REGISTRY.json](docs/reports/EDUSUGGEST_PHASE6_ISSUE_REGISTRY.json), [EDUSUGGEST_PHASE6_IMPLEMENTATION_ROADMAP.md](docs/reports/EDUSUGGEST_PHASE6_IMPLEMENTATION_ROADMAP.md).

## GĐ5.5 — Final Dataset Acceptance, Official Content Deployment & Official Dataset V2 Release — 2026-11-27

- **Trạng thái:** **HOÀN TẤT NGHIỆM THU CUỐI CÙNG, TRIỂN KHAI CHÍNH THỨC 346 BÀI HỌC GĐ5.4 LÊN PRODUCTION `EduSuggest` (`http://127.0.0.1:5173/` ↔ `http://127.0.0.1:8000/api`) VÀ PHÁT HÀNH CHÍNH THỨC `edusuggest-official-v2`. DỪNG LẠI CHỜ PHÊ DUYỆT GĐ6.1.**
- **Backup & Official Production Deployment:** Sao lưu `EduSuggest.pre-phase55.dump` (`240,825 bytes`, restore verify PASS trên `edusuggest_phase55_backup_verify`), `media_courses_pre_phase55.zip` (`8.38 MB`), `private_storage_pre_phase55.zip` (`277 KB`). Áp dụng nguyên tử `346` bài học đã kiểm chứng (`0` xung đột, kèm `prod-phase54-rollback.json`): `421/421` bài học nội dung duy nhất (TB `1,414.7` ký tự), `65` bài video hợp lệ đúng chủ đề (`0` video chết, `0` video lệch chủ đề), bảo toàn `35` bảng (`e5f6a7b8c9d0`), `120/120` WebP `HTTP 200` & `image/webp`, `150/150 LEGACY ACTIVE`, `300` lịch sử học tập, giữ `#31` & `#132` ở `HIDDEN`/`PENDING`.
- **Official Dataset V2 (`20261127-official-v2-snapshot/`, giữ nguyên V1):** `EduSuggest-official-v2.custom.dump` (`254,958 bytes`, restore verify PASS trên `edusuggest_official_v2_verify`), `media-v2.zip` (`8.98 MB`), `private-storage-v2.zip` (`277 KB`), `SHA256SUMS.txt` và toàn bộ manifest provenance/attribution.
- **Kiểm chứng toàn hệ thống:** Recommendation 8 Official Personas trên Production (`Top-5`/`Top-10`) đạt **`0` rò rỉ `HIDDEN`/`PENDING`**; **`269/269` Backend Regression PASS** (`120.08s`, `0 FAIL`, `0 SKIPPED`, gồm 3 test mới GĐ5.5); Frontend Vite build **PASS** (`1,912 modules`, `3.36s`); Browser Automation **`NOT TESTED (BLOCKED)`** (`DevToolsActivePort ENOENT`).
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE5_FINAL_DATASET_ACCEPTANCE_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_FINAL_DATASET_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE5_OFFICIAL_CONTENT_DEPLOYMENT_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_OFFICIAL_CONTENT_DEPLOYMENT_REPORT.md), [EDUSUGGEST_OFFICIAL_DATASET_V2_REPORT.md](docs/reports/EDUSUGGEST_OFFICIAL_DATASET_V2_REPORT.md), [EDUSUGGEST_OFFICIAL_DATASET_V2_RESTORE_GUIDE.md](docs/reports/EDUSUGGEST_OFFICIAL_DATASET_V2_RESTORE_GUIDE.md), [EDUSUGGEST_FINAL_RECOMMENDATION_EVALUATION_REPORT.md](docs/reports/EDUSUGGEST_FINAL_RECOMMENDATION_EVALUATION_REPORT.md).

## GĐ5.4 — Official GĐ5.3 Deployment & Staging Learning Content Enhancement — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRIỂN KHAI CHÍNH THỨC GĐ5.3 LÊN PRODUCTION `EduSuggest` (`421` BÀI HỌC, `120/120` WEBP `HTTP 200` & `image/webp`) VÀ HOÀN TẤT NÂNG CẤP 346 BÀI HỌC GĐ5.4 TRÊN STAGING ĐỘC LẬP `edusuggest_phase54_staging`. DỪNG CHỜ PHÊ DUYỆT GĐ5.5 — KHÔNG GHI NỘI DUNG GĐ5.4 LÊN PRODUCTION.**
- **Official GĐ5.3 Production Deployment:** Backup đầy đủ (`EduSuggest.pre-phase54.dump`, `media_v5_pre_phase54.zip`, `private_materials_pre_phase54.zip`, restore verify PASS trên `edusuggest_phase54_backup_verify`), áp dụng nguyên tử 16 thay đổi: khôi phục khóa `#31` (*"Kiểm thử API thực chiến với Postman"*, `+10` bài học, ảnh bìa WebP mới, giữ nguyên `HIDDEN`/`PENDING`), sửa `#29` (`180 → 300 phút`), sửa `#110`/`#98`, chuẩn hóa Provider `#5`. Bảo toàn 100% `150/150 LEGACY ACTIVE`, `300` lịch sử học tập, `0` dữ liệu GĐ5.4 chạm Production.
- **GĐ5.4 Staging Learning Content Enhancement (`edusuggest_phase54_staging`):**
  - Kiểm toán trực tiếp `135` bài video qua YouTube oEmbed: giữ **`65`** bài video hợp lệ đúng chủ đề (`oEmbed 200 OK`), gỡ **`20`** video chết `404` và **`50`** video SQL gán lệch chủ đề, chuyển sang bài đọc/thực hành hoàn chỉnh.
  - Cải thiện **`346 / 421`** bài học với nội dung chuẩn hóa theo đúng công nghệ khóa học & nguồn tham khảo chính thức; xác minh **`121 / 121`** tệp `private://` tồn tại & không rỗng (ghi nhận `TaiLieu #132` rác `"hi"/"gsdfsd"` cho GĐ5.5).
  - Gia cố `LearningView.vue` (allowlist iframe `youtube-nocookie.com` & chống XSS).
- **Kiểm chứng:** Recommendation 8 Official Personas trên Staging giữ nguyên 100% chiến lược (`7` `content_based`, `1` `latest`); Frontend Vite build **PASS** (`1,912 modules`, `3.93s`); Full Backend Regression (`EduSuggest_phase4_test`) **`266/266 PASS`** (`129.84s`); Production `5173`/`8000` và Staging `5176`/`8003` đều `200 OK`.
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE5_OFFICIAL_STANDARDIZATION_DEPLOYMENT_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_OFFICIAL_STANDARDIZATION_DEPLOYMENT_REPORT.md), [EDUSUGGEST_PHASE5_LEARNING_CONTENT_ENHANCEMENT_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_LEARNING_CONTENT_ENHANCEMENT_REPORT.md), [EDUSUGGEST_PHASE5_VIDEO_SOURCE_VERIFICATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_VIDEO_SOURCE_VERIFICATION_REPORT.md), [EDUSUGGEST_PHASE5_MATERIAL_QUALITY_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_MATERIAL_QUALITY_REPORT.md), [learning-content-comparison-gallery.html](docs/reports/learning-content-comparison-gallery.html), [learning-content-provenance.json](docs/reports/learning-content-provenance.json), [learning-content-diff.json](docs/reports/learning-content-diff.json), [learning-content-rollback-manifest.json](docs/reports/learning-content-rollback-manifest.json).

## GĐ5.3 — Realistic Dataset Standardization & Content Quality (Staging) — 2026-11-26

- **Trạng thái:** **HOÀN TẤT CHUẨN HÓA DATASET TRÊN STAGING ĐỘC LẬP `edusuggest_phase53_staging` (`16` THAY ĐỔI CÓ DIFF & ROLLBACK MANIFEST, 8/8 PERSONA RECOMMENDATION ỔN ĐỊNH 100%, VITE BUILD PASS, 266/266 BACKEND PASS). PRODUCTION `EduSuggest` GIỮ NGUYÊN 100% READ ONLY — DỪNG CHỜ PHÊ DUYỆT TRIỂN KHAI.**
- **Chuẩn hóa trên `edusuggest_phase53_staging` (`backend/scripts/phase53_standardize_staging.py`):**
  - Khôi phục khóa `#31` (xác nhận `0` tham chiếu trên 10 bảng) → *"Kiểm thử API thực chiến với Postman"* (`399,000 ₫`, `320 phút`, `+10` bài học thực chiến Postman/Newman, ảnh bìa WebP QA mới), giữ nguyên **`HIDDEN` + `PENDING`** chờ kiểm duyệt hợp lệ.
  - Sửa khóa `#29` (`thoiLuong`: `180 → 300 phút` khớp tổng 5 bài học); sửa 2 URL tài liệu chết (`#110` Atlassian Jira `200 OK`, `#98` OWASP WSTG `200 OK` kèm cập nhật metadata); cập nhật hồ sơ mô phỏng nhà cung cấp `#5` (`"h"` → mô tả chuẩn khớp 12 khóa).
  - Giải trình đối chiếu Chuyên gia `20 vs 21`: `20` tài khoản role `EXPERT` (`13 VERIFIED`, `7 DRAFT`) + `1` bản ghi `ChuyenGia #4` (`linhphuong123`, role `USER`, trạng thái `DRAFT`).
- **Frontend hiển thị dữ liệu (`courseDisplay.js`, `CourseCard.vue`, `CourseDetail.vue`):** Chuẩn hóa nhãn cấp độ tiếng Việt thống nhất (`Cơ bản`, `Trung cấp`, `Nâng cao`, `Mọi cấp độ`) không làm ảnh hưởng TF-IDF; hiển thị tách bạch **"Thời lượng học ước tính"** và **"Tổng bài giảng"**.
- **Kiểm chứng:** 8/8 Official Personas Recommendation (khóa học & tài liệu) trước/sau ổn định 100%; Frontend Vite build **PASS** (`1,912 modules`, `2.17s`); Full Backend Regression (`EduSuggest_phase4_test`) **`266/266 PASS`** (`91.20s`); Production `EduSuggest` giữ nguyên 100% READ ONLY.
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE5_DATASET_STANDARDIZATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_DATASET_STANDARDIZATION_REPORT.md), [EDUSUGGEST_PHASE5_COURSE_CONTENT_AUDIT_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_COURSE_CONTENT_AUDIT_REPORT.md), [EDUSUGGEST_PHASE5_LEARNING_CONTENT_ENHANCEMENT_PLAN.md](docs/reports/EDUSUGGEST_PHASE5_LEARNING_CONTENT_ENHANCEMENT_PLAN.md), [dataset-refinement-diff.json](docs/reports/dataset-refinement-diff.json), [dataset-refinement-rollback-manifest.json](docs/reports/dataset-refinement-rollback-manifest.json).

## GĐ5.2 — Official Course Cover Deployment & Dataset Refinement Plan — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRIỂN KHAI CHÍNH THỨC 120/120 ẢNH BÌA WEBP `1280×720` LÊN PRODUCTION `EduSuggest` (`http://127.0.0.1:5173/` ↔ `http://127.0.0.1:8000/api`). DỪNG LẠI CHỜ PHÊ DUYỆT GĐ5.3 CHO KẾ HOẠCH CẢI THIỆN DỮ LIỆU NỘI DUNG.**
- **Hoàn thiện 6 ảnh bìa cuối & Final Visual Audit (`120/120 PASS`):** Thay thế sạch `#29, #136, #142, #176, #177, #179` bằng ảnh chụp thực tế đúng chủ đề; xác minh `24/24` trang nguồn gốc `Public Domain Mark 1.0`, `CC BY 2.0`, `CC BY-SA 2.0` trả `HTTP 200 OK`; tổng `7.92 MB` (TB `69.2 KB`/ảnh, `stocksnap`: 69, `rawpixel`: 26, `flickr`: 25).
- **Backup & Versioned Deployment:** Sao lưu `EduSuggest.pre-phase52.dump` (`239,865 bytes`, SHA-256 `B049EE81...`, restore kiểm chứng trên `edusuggest_phase52_backup_verify` **PASS** 35 bảng / 120 khóa / 150 LEGACY ACTIVE / 300 lịch sử) + `media_courses_pre_phase52.zip` (`595,071 bytes`). Triển khai nguyên tử vào thư mục versioned `media/courses/v5-realistic/` (giữ nguyên 100% `119` `.svg` + `1` `.jpg` cũ), bổ sung `mimetypes.add_type("image/webp", ".webp")` trong `backend/main.py`.
- **Kiểm chứng thực tế:** Production `8000` trả **`120/120 HTTP 200`** và **`120/120 MIME image/webp`**, `0` orphan files, bảo toàn `150/150 LEGACY ACTIVE` & `300` lịch sử học tập; Frontend Vite build **PASS** (`1,911 modules`, `6.76s`); Full Backend Regression (`EduSuggest_phase4_test`) **`266/266 PASS`** (`109.61s`); Staging `5176`/`8003` hoạt động `200 OK`.
- **Kế hoạch cải thiện dữ liệu GĐ5.3 (READ ONLY, chờ phê duyệt):** Đã hoàn tất kiểm toán chi tiết khóa rác `#31` (`0` tham chiếu trên 10 bảng), 86 khóa lệch thời lượng, phân loại 411 bài học, xác minh 2 URL tài liệu thay thế (`200 OK`) & 5 URL MySQL chống bot (`403`), nhà cung cấp `#5` (`h`/`h`), và phương án chuẩn hóa hiển thị `trinhDo` không ảnh hưởng TF-IDF.
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE5_OFFICIAL_COVER_DEPLOYMENT_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_OFFICIAL_COVER_DEPLOYMENT_REPORT.md), [EDUSUGGEST_PHASE5_DATASET_REFINEMENT_PLAN.md](docs/reports/EDUSUGGEST_PHASE5_DATASET_REFINEMENT_PLAN.md), [COURSE_COVER_SOURCE_ATTRIBUTION.md](docs/reports/COURSE_COVER_SOURCE_ATTRIBUTION.md), [course-cover-manifest.json](docs/reports/course-cover-manifest.json), [course-cover-comparison-gallery.html](docs/reports/course-cover-comparison-gallery.html).

## GĐ5.1 — Realistic Course Cover Dataset & Data Quality Audit — 2026-11-26

- **Trạng thái:** **HOÀN TẤT PIPELINE TỰ ĐỘNG 120 ẢNH BÌA, STAGING DB ĐỘC LẬP, GALLERY SO SÁNH & KIỂM TOÁN CHẤT LƯỢNG DỮ LIỆU. DỪNG CHỜ PHÊ DUYỆT BỘ ẢNH MỚI TRƯỚC KHI CẬP NHẬT PRODUCTION `EduSuggest`.**
- **Pipeline tự động (`backend/scripts/phase5_cover_pipeline.py`):** Truy xuất 120 ảnh thực tế duy nhất từ **Openverse API** (`license_type=modification`, ưu tiên `stocksnap`/`rawpixel`/`wordpress`, dự phòng Wikimedia Commons), xác minh giấy phép mở (`CC0 1.0`: 94, `CC BY 2.0`: 19, `PDM 1.0`: 4, `CC BY-SA 2.0`: 3), chống trùng lặp 3 lớp (`120/120` URL & SHA-256 duy nhất, `min dHash HD = 13`), tạo `1280×720` (16:9) WebP (tổng `8.00 MB`, TB `68.2 KB`/ảnh) trên 6 bố cục Editorial EdTech Modernism.
- **Visual Audit (2 vòng trên 4 Contact Sheets):** Vòng 1 thay thế sạch 59 ảnh lệch chủ đề; vòng 2 đạt **`114/120` ảnh đạt chuẩn ngay lập tức**, ghi nhận trung thực **`6/120`** ảnh nền còn lệch nhẹ (`#29, #136, #142, #176, #177, #179`) có thể thay nhanh bằng 1 lệnh trước khi áp dụng Production.
- **Staging & An toàn Production:** Tạo Staging DB độc lập `EduSuggest_phase5_cover_staging` (`120/120` → `.webp`), `apply_phase5_covers.py --dry-run` **PASS** (kèm `rollback-manifest.json`). Production `EduSuggest` giữ nguyên **100% READ ONLY** (`119` `.svg` + `1` `.jpg`, `150/150 LEGACY ACTIVE`, `300` lịch sử).
- **Data Quality Audit (READ ONLY):** `114/121` URL tài liệu ngoài `200 OK` (2 URL chết, 5 URL MySQL trả 403 bot-filter), `0` lỗi thứ tự bài học / lịch sử học tập / đánh giá; ghi nhận khóa rác `#31`, nhà cung cấp placeholder `#5`, lệch `trinhDo` Anh/Việt, lệch thời lượng trên `86/120` khóa để đề xuất xử lý riêng.
- Hồ sơ bàn giao: [EDUSUGGEST_PHASE5_REALISTIC_COVER_DATASET_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_REALISTIC_COVER_DATASET_REPORT.md), [EDUSUGGEST_PHASE5_DATA_QUALITY_AUDIT_REPORT.md](docs/reports/EDUSUGGEST_PHASE5_DATA_QUALITY_AUDIT_REPORT.md), [COURSE_COVER_SOURCE_ATTRIBUTION.md](docs/reports/COURSE_COVER_SOURCE_ATTRIBUTION.md), [course-cover-manifest.json](docs/reports/course-cover-manifest.json), [course-cover-comparison-gallery.html](docs/reports/course-cover-comparison-gallery.html).

## GĐ4.7C — Official Marketplace Activation on Production (Gateways OFF) — 2026-11-26

- **Trạng thái:** **HOÀN TẤT KÍCH HOẠT MARKETPLACE CHÍNH THỨC TRÊN `http://127.0.0.1:5173/` ↔ `http://127.0.0.1:8000/api` (`COMMERCE_ENROLLMENT_GATE_ENABLED=True`, ĐÓNG COM-01, TOÀN BỘ CỔNG THANH TOÁN & WORKER TÀI CHÍNH VẪN TẮT).**
- **Tách bạch & Gia cố UI:** Xác nhận `GET /api/commerce/capabilities` tách độc lập `marketplaceEnabled`/`enrollmentGateEnabled` khỏi `mockPaymentEnabled`/`vnpaySandboxEnabled`; gia cố `CheckoutView.vue` chặn tạo đơn mồ côi khi chưa có cổng thanh toán và hiển thị thông báo rõ ràng trạng thái chưa mở cổng thanh toán trực tuyến.
- **Tính năng đã kích hoạt trên Production `5173`/`8000`:** Icon Yêu thích (Header + `CourseCard`), Icon Giỏ hàng + badge, `/wishlist`, `/cart`, Mua ngay, `/checkout`, `/orders`, `/orders/:id` + Báo cáo sự cố thanh toán, `/admin/commerce` (ADMIN), `/provider/sales` (PROVIDER) và **Commerce Enrollment Gate** chặn đăng ký trực tiếp khóa trả phí (**COM-01**).
- **Kiểm chứng thực tế:**
  - `GET http://127.0.0.1:8000/api/commerce/capabilities` → `marketplaceEnabled: true`, `enrollmentGateEnabled: true`, `mockPaymentEnabled: false`, `vnpaySandboxEnabled: false`, `orderTtlMinutes: 15`.
  - Production `EduSuggest` (`e5f6a7b8c9d0`, `35` bảng): bảo toàn 100% `24` danh mục, `120` khóa học (`97` có phí, `23` miễn phí), `411` bài học, `243` tài liệu, `78` tài khoản, **`150/150 LEGACY ACTIVE`**, `300` lịch sử học tập, **`120/120` ảnh bìa `HTTP 200`**, `0` đơn/giao dịch giả.
  - Frontend Vite build **PASS** (`1,911 modules`, `3.58s`); Full Backend Regression (`EduSuggest_phase4_test`) **266/266 PASS** (`92.04s`); Staging Marketplace `5176`/`8003` (`mockPaymentEnabled: true`) và Dataset Staging `5175`/`8002` hoạt động ổn định (`200 OK`).
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_OFFICIAL_ACTIVATION_REPORT.md](docs/reports/EDUSUGGEST_PHASE4_OFFICIAL_ACTIVATION_REPORT.md).

## GĐ4.7B — Controlled Production Deployment (35 Tables, Gateways OFF) — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRIỂN KHAI CÓ KIỂM SOÁT LÊN PRODUCTION `EduSuggest` (`http://127.0.0.1:5173/` ↔ `http://127.0.0.1:8000/api`) VỚI TOÀN BỘ CỔNG THANH TOÁN & WORKER TÀI CHÍNH TẮT. DỪNG SAU GĐ4.7B.**
- **Backup & Restore Verification:** `EduSuggest.pre-phase47b.dump` (`174,109 bytes`, SHA-256 `C6C0B731...`, restore kiểm chứng trên `EduSuggest_phase47b_backup_verify` PASS), `media_courses.zip` (`595,071 bytes`, SHA-256 `4742BA22...`), `private_materials.zip` (`116,317 bytes`, SHA-256 `67531C96...`).
- **Production Migration:** Dừng đúng PID `22268`/`24856` (Production `8000`/`5173`), chạy nối chuỗi `c3d4e5f6a7b8 → d4e5f6a7b8c9 → e5f6a7b8c9d0` trên `EduSuggest` → **35 bảng**, `Startup Schema Guard = True`, trigger `trg_sukienthanhtoan_append_only` hoạt động.
- **Bảo toàn dữ liệu 100% (`edusuggest-official-v1`):** `24` danh mục, `120` khóa học, `411` bài học, `243` tài liệu, `78` tài khoản, `150` đăng ký (`150/150 LEGACY ACTIVE`), `300` lịch sử học tập, `0` đơn hàng/giao dịch giả.
- **Runtime & Validation:** Production `8000`/`5173` chạy với `APP_ENV=production`, toàn bộ cờ thanh toán/tài chính/auto-assignment đều `False`; `/api/health` & `/api/commerce/capabilities` (`marketplaceEnabled=false`, `mockPaymentEnabled=false`, `vnpaySandboxEnabled=false`) & `100/100` ảnh bìa trả `200 OK`; Vite build **PASS** (`1,911 modules`, `1.43s`); Backend regression **266/266 PASS** trên `EduSuggest_phase4_test`. Staging Marketplace `5176`/`8003` và Dataset Staging `5175`/`8002` tiếp tục hoạt động bình thường (`200 OK`).
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_CONTROLLED_PRODUCTION_DEPLOYMENT_REPORT.md](docs/reports/EDUSUGGEST_PHASE4_CONTROLLED_PRODUCTION_DEPLOYMENT_REPORT.md).

## GĐ4.7A.3 — Final Financial Acceptance & Deployment Readiness — 2026-11-26

- **Trạng thái:** **HOÀN TẤT NGHIỆM THU TÀI CHÍNH CUỐI CÙNG (`266/266 BACKEND PASS`, `0 FAIL`, REAL OS WORKER PASS, `EduSuggest_phase47a3_rehearsal` 35 BẢNG PASS). DỪNG CHỜ PHÊ DUYỆT GĐ4.7B — CHƯA TRIỂN KHAI PRODUCTION.**
- **Lỗi nghiêm trọng đã phát hiện & sửa:** Sửa lỗi tràn số nguyên 32-bit `int4` trong `commerce_service._lock_user_course` (`(user_id * 1_000_000) + course_id` tràn ở `user_id >= 2148`) bằng khóa gốc `(int4, int4)` `pg_advisory_xact_lock(CAST(:u AS integer), CAST(:c AS integer))`; cô lập `test_phase33` và `test_phase38` qua `EDUSUGGEST_TEST_DB_NAME` (không sửa assertion/timeout, không chạm `EduSuggest_phase3_test`).
- **Kiểm chứng toàn diện:**
  - **Full Backend Regression (`EDUSUGGEST_TEST_DB_NAME=EduSuggest_phase4_test`):** **`266 collected / 266 PASSED / 0 FAILED / 0 SKIPPED / 0 XFAILED`** (`94.73s`) — 49/49 Marketplace & Financial Integrity PASS, 217/217 GĐ3/Core PASS.
  - **Real OS Worker Acceptance (`test_phase47a3_real_worker_process_acceptance.py`):** 2 tiến trình OS thực tế của `run_payment_reconciliation_worker.py` chạy song song (`SKIP LOCKED`), abrupt `kill()` + stale lease recovery (`leaseGeneration >= 2`), graceful `terminate()`, và xác minh 0 sử dụng `session_replication_role` trong mã runtime — **PASS**.
  - **Final Migration Rehearsal (`EduSuggest_phase47a3_rehearsal`):** Backup mới từ Production `EduSuggest` (`174,043 bytes`, SHA-256 `A8C47895...`), upgrade nối chuỗi `c3d4e5f6a7b8 → d4e5f6a7b8c9 → e5f6a7b8c9d0` (`35` bảng, `schema_guard=True`, bảo toàn `24` danh mục, `120` khóa học, `411` bài học, `243` tài liệu, `78` tài khoản, `150` LEGACY ACTIVE, `300` lịch sử, `0` đơn giả) + diễn tập rollback trên bản sao sạch — **PASS**.
- **Quyết định GO/NO-GO:** (A) Staging Mock Marketplace: **CONDITIONAL GO** (chờ Browser thủ công do Chrome DevTools MCP `BLOCKED`); (B) Production 35 bảng với các gateway thanh toán TẮT: **CONDITIONAL GO** (chờ phê duyệt GĐ4.7B); (C) VNPay Sandbox trực tuyến: **BLOCKED/NO-GO**; (D) Giao dịch tiền thật: **NO-GO**.
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_FINAL_FINANCIAL_ACCEPTANCE_REPORT.md](EDUSUGGEST_PHASE4_FINAL_FINANCIAL_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE4_CONTROLLED_DEPLOYMENT_PLAN.md](EDUSUGGEST_PHASE4_CONTROLLED_DEPLOYMENT_PLAN.md), [EDUSUGGEST_PHASE4_PRODUCTION_READINESS_REPORT.md](EDUSUGGEST_PHASE4_PRODUCTION_READINESS_REPORT.md).

## GĐ4.7A.2 — Financial Integrity Schema & Durable Payment Recovery Implementation — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRIỂN KHAI TRÊN `EduSuggest_phase4_test` (`e5f6a7b8c9d0`, 35 BẢNG). DỪNG CHỜ PHÊ DUYỆT NGHIỆM THU CUỐI CÙNG — CHƯA TRIỂN KHAI PRODUCTION HOẶC GĐ4.7B.**
- **Migration mới (`e5f6a7b8c9d0`, single head nối tiếp `d4e5f6a7b8c9`, 30 → 35 bảng):**
  - Mở rộng `ThanhToan` (`daThuTien`, `soTienDaThuThucTe`, `CAPTURED_UNAPPLIED`, `PARTIALLY_REFUNDED` — không dùng `FAILED` cho giao dịch đã thu tiền).
  - Tạo 5 bảng tài chính chuẩn hóa: `HoanTienNgoaiLe`, `LanThuHoanTien`, `BaoCaoSuCoThanhToan`, `SuKienThanhToan` (có PostgreSQL trigger `trg_SuKienThanhToan_append_only` chặn `UPDATE`/`DELETE` ở tầng DB), `TacVuDoiSoatThanhToan`.
  - Backfill idempotent từ `ThanhToan.duLieuPhanHoiAnToan` (bảo toàn 100% JSONB gốc). Backup trước migration: `205,076 bytes` (SHA-256 `7E539870...`); diễn tập `upgrade → downgrade → re-upgrade` trên `EduSuggest_phase47a2_rehearsal` **PASS**.
- **Durable Payment Reconciliation Worker & VNPay Response Verification:**
  - Triển khai `service/payment_reconciliation_worker.py` + CLI độc lập `scripts/run_payment_reconciliation_worker.py` (3 pha `SKIP LOCKED` + lease + fencing token `claimToken`/`leaseGeneration` + exponential backoff + sweeper, zero DB lock khi gọi mạng, zero blind refund retry, 4 cờ mới mặc định `False`).
  - Bổ sung `verify_vnpay_querydr_response`, `verify_vnpay_refund_response`, `PARTIAL_OVERCHARGE`, `GET /api/orders/{id}/incidents` (owner-scoped), và cập nhật `schema_guard.py` fail-closed cho revision `e5f6a7b8c9d0`.
- **Kiểm chứng:** `test_phase47a2_financial_integrity_durable_recovery.py` **5/5 PASS** (`10.75s`); Full Backend Regression **`263/264 PASS`** (`89.54s` — **100% Marketplace & Financial Integrity 47/47 PASS**, `test_phase383` PASS; 1 FAIL ở `test_phase33` trên `EduSuggest_phase3_test` do tranh chấp với tiến trình staging worker GĐ3.8.3 nền); Frontend Vite build **PASS** (`1,911 modules`, `2.45s`).
- **Môi trường:** Staging `http://127.0.0.1:5176/` ↔ `http://127.0.0.1:8003/api` hoạt động trên 35 bảng (`e5f6a7b8c9d0`); Production `EduSuggest` (`c3d4e5f6a7b8`, `24` bảng) và `EduSuggest_phase3_test` (`c3d4e5f6a7b8`, `24` bảng) giữ nguyên 100%. VNPay Live Sandbox & Browser Automation vẫn `BLOCKED`.
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_FINANCIAL_INTEGRITY_IMPLEMENTATION_REPORT.md](EDUSUGGEST_PHASE4_FINANCIAL_INTEGRITY_IMPLEMENTATION_REPORT.md) và [EDUSUGGEST_PHASE4_DURABLE_PAYMENT_RECOVERY_IMPLEMENTATION_REPORT.md](EDUSUGGEST_PHASE4_DURABLE_PAYMENT_RECOVERY_IMPLEMENTATION_REPORT.md).

## GĐ4.7A.1 — Financial Integrity, Durable Payment Recovery & Regression Blocker Resolution — 2026-11-26

- **Trạng thái:** **HOÀN TẤT XỬ LÝ 8/8 LỖI HỒI QUY (259/259 BACKEND PASS) & HOÀN THÀNH HỒ SƠ THIẾT KẾ TÀI CHÍNH + DURABLE RECOVERY. DỪNG CHỜ PHÊ DUYỆT KIẾN TRÚC TÀI CHÍNH (CHƯA TẠO MIGRATION MỚI, CHƯA TRIỂN KHAI PRODUCTION).**
- **Xử lý 8/8 lỗi hồi quy Backend (không xóa test, không sửa assertion, không tăng timeout, không migrate `EduSuggest_phase3_test`):**
  - **7 tests** (`test_recommendation_integration.py` x6 + `test_private_file_security.py` x1): chạy sạch trên DB cô lập đã migrate `EduSuggest_phase4_test` (`d4e5f6a7b8c9`, 30 bảng) qua `EDUSUGGEST_TEST_DB_NAME` → **7/7 PASS** (0 hồi quy GĐ3).
  - **1 test** (`test_phase383_abrupt_worker_recovery.py`): xác định nguyên nhân gốc do tranh chấp với staging worker GĐ3.8.3 trên `EduSuggest_phase3_test` (worker nền hoàn tất job trong 299ms); mở allowlist kiểm thử cô lập `EduSuggest_phase4_test` trong `run_assignment_worker.py` (vẫn chặn cứng Production `EduSuggest`) → **PASS (`14.02s`)**.
  - **Full Backend Regression:** **`259 collected / 259 PASSED / 0 FAILED / 0 SKIPPED / 0 XFAILED` (`76.60s`)**.
- **Fail-Closed Startup Schema Guard (`backend/config/schema_guard.py` + `main.py`):** Chặn cứng Backend GĐ4 không thể âm thầm khởi động trên DB 24 bảng thiếu cột `DangKyKhoaHoc.maDonHang`/`trangThaiQuyenHoc` (`test_h06` PASS).
- **Cổng phê duyệt kiến trúc tài chính & phục hồi bền vững (chưa tạo migration):**
  - Thiết kế chuẩn hóa 4 bảng tài chính (`HoanTienNgoaiLe`, `LanThuHoanTien`, `BaoCaoSuCoThanhToan`, `SuKienThanhToan`), trạng thái `CAPTURED_UNAPPLIED` & `PARTIALLY_REFUNDED` (hỗ trợ hoàn một phần `PARTIAL_OVERCHARGE`), backfill JSONB không mất bằng chứng: [EDUSUGGEST_PHASE4_FINANCIAL_INTEGRITY_DESIGN_REPORT.md](EDUSUGGEST_PHASE4_FINANCIAL_INTEGRITY_DESIGN_REPORT.md).
  - Thiết kế Durable Payment Reconciliation Worker (`TacVuDoiSoatThanhToan`, lease + fencing token, backoff, QueryDR tự động, cấm retry hoàn tiền mù khi `UNKNOWN`, cờ mặc định `False`): [EDUSUGGEST_PHASE4_DURABLE_PAYMENT_RECOVERY_DESIGN_REPORT.md](EDUSUGGEST_PHASE4_DURABLE_PAYMENT_RECOVERY_DESIGN_REPORT.md).
  - Báo cáo xử lý 8 lỗi hồi quy: [EDUSUGGEST_PHASE4_REGRESSION_BLOCKER_RESOLUTION_REPORT.md](EDUSUGGEST_PHASE4_REGRESSION_BLOCKER_RESOLUTION_REPORT.md).
- **Trạng thái Production & Staging:** Production `EduSuggest` giữ nguyên **100% READ ONLY** (`c3d4e5f6a7b8`, `24` bảng, `120` khóa học, `150` đăng ký, `300` lịch sử); `EduSuggest_phase3_test` giữ nguyên `c3d4e5f6a7b8` (`24` bảng); Staging `5176`/`8003` đang hoạt động (`200 OK`). **NO-GO cho giao dịch tiền thật** đến khi triển khai xong kiến trúc tài chính + Durable Recovery Worker + nghiệm thu VNPay Sandbox & Browser E2E.

## GĐ4.7A — Final Marketplace Acceptance & Payment Safety Hardening — 2026-11-26

- **Trạng thái:** **HOÀN TẤT KIỂM TOÁN, GIA CỐ & DIỄN TẬP TRIỂN KHAI TRÊN MÔI TRƯỜNG KIỂM THỬ. DỪNG CHỜ PHÊ DUYỆT GĐ4.7B.**
- **Gia cố an toàn thanh toán (5 Hardening Fixes, 0 migration mới):**
  - `HARDEN-01`: Bắt buộc cả `vnp_ResponseCode == "00"` và `vnp_TransactionStatus == "00"` trong `VNPaySandboxPaymentProvider.verify_callback`.
  - `HARDEN-02`: Xác minh request fingerprint (`nguonTao` + `courseIds` cho `create_order`; `congThanhToan` cho `initiate_payment`) trên `Idempotency-Key` → trả `409 Conflict` nếu tái sử dụng key cho yêu cầu khác.
  - `HARDEN-03`: Chặn callback `FAILED`/non-PAID đến muộn ghi đè `fundsCaptured`/`auditTrail` trong `ThanhToan.duLieuPhanHoiAnToan`.
  - `HARDEN-04`: Fail-closed `HTTP 503` cho API Marketplace khi bảng chưa tồn tại trên DB 24 bảng (giữ `/api/commerce/capabilities` trả `200 OK`).
  - `HARDEN-05`: Sửa nhãn `isSimulated` trong thông báo `ORDER_PAID`.
- **Full Backend Regression (không bỏ sót test):** Tổng `258` tests (`250 PASS / 8 FAIL / 0 SKIPPED`):
  - **100% Marketplace GĐ4.1–GĐ4.7A PASS (`41/41`)**, gồm `5/5` GĐ4.7A stress/hardening (100x concurrent VNPay IPN callback replay, multi-order race, DB rollback, repurchase sau `FULL_ORDER` refund, fail-closed `503`).
  - **7 FAIL** (`test_recommendation_integration.py` x6 + `test_private_file_security.py` x1) trên `EduSuggest_phase3_test` (`c3d4e5f6a7b8`, 24 bảng) chứng minh thực nghiệm: **bắt buộc chạy migration `d4e5f6a7b8c9` trước khi deploy Backend GĐ4** (do ORM `DangKyKhoaHoc` truy vấn `maDonHang`/`trangThaiQuyenHoc`). **1 FAIL** (`test_phase383_abrupt_worker_recovery.py`) timeout worker 15s trên `EduSuggest_phase3_test`.
- **Backup & Migration Rehearsal (`EduSuggest_phase47a_rehearsal`):** Dump `EduSuggest.custom.dump` (`174,043 bytes`, SHA-256 `1232C6C0...`), single head `d4e5f6a7b8c9`, upgrade `c3d4e5f6a7b8 → d4e5f6a7b8c9` **PASS**, bảo toàn 100% (`24` danh mục, `120` khóa học, `411` bài học, `243` tài liệu, `78` tài khoản, `150` LEGACY ACTIVE, `300` lịch sử, `0` đơn giả). Production `EduSuggest` giữ nguyên **100% READ ONLY**.
- **Browser E2E & VNPay Live Sandbox:** Browser Automation `BLOCKED` (Chrome DevTools MCP `DevToolsActivePort ENOENT` — đã cung cấp manual checklist và giữ staging `5176`/`8003` chạy); VNPay Live Sandbox `BLOCKED` (thiếu credentials & public HTTPS IPN).
- **Quyết định GO/NO-GO:** (A) Staging Marketplace: **CONDITIONAL GO**; (B) Schema + UI lên Production (thanh toán TẮT, chạy migration trước Backend): **CONDITIONAL GO**; (C) VNPay Sandbox Live: **BLOCKED/NO-GO**; (D) Giao dịch tiền thật: **NO-GO** (còn Financial Schema Gaps & thiếu Durable Reconciliation Worker).
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_FINAL_ACCEPTANCE_REPORT.md](EDUSUGGEST_PHASE4_FINAL_ACCEPTANCE_REPORT.md), [EDUSUGGEST_PHASE4_PRODUCTION_READINESS_REPORT.md](EDUSUGGEST_PHASE4_PRODUCTION_READINESS_REPORT.md), [docs/EDUSUGGEST_PHASE4_MANUAL_BROWSER_ACCEPTANCE.md](docs/EDUSUGGEST_PHASE4_MANUAL_BROWSER_ACCEPTANCE.md).

## GĐ4.6 — Commerce Management, Payment Safety & Exception Refund — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRÊN STAGING `EduSuggest_phase4_test` (137/137 Backend PASS, 30/30 kịch bản Payment Stress PASS, Vite Build PASS `1,911 modules`, Staging `5176`/`8003` đang hoạt động). DỪNG CHỜ PHÊ DUYỆT GĐ4.7.**
- **Chính sách & An toàn thanh toán:** Áp dụng mua một lần – sở hữu lâu dài (không có hoàn tiền đổi ý), nhưng hỗ trợ đầy đủ **Hoàn tiền ngoại lệ đã xác minh** (`PENDING_REVIEW → VERIFIED → REFUND_PENDING → REFUNDED | REFUND_FAILED | UNKNOWN`) chỉ do ADMIN khởi tạo. Gia cố `_record_reconciliation` lưu `fundsCaptured`, `capturedAmountVnd`, `reconciliationStatus`, `auditTrail` trong `ThanhToan.duLieuPhanHoiAnToan` để không bao giờ mất bằng chứng giao dịch thu trùng/IPN trễ; tách bạch `EXCESS_PAYMENT` (giữ nguyên đơn `PAID` + quyền học `ACTIVE` + không trừ nhầm doanh thu hợp lệ) với `FULL_ORDER` (thu hồi đúng `maDonHang` sang `REVOKED`, bảo toàn `DangKyKhoaHoc`, `LichSuHocTap` và `LEGACY`). Bổ sung bộ tạo payload chuẩn **VNPay API v2.1.0 QueryDR & Refund** (HMAC-SHA512 nối `|`) cùng lớp chặn không giả lập thành công (`409`). Không tạo migration mới; đã ghi nhận đề xuất schema cho thu tiền thật.
- **Backend & Frontend mới:** 14 endpoints mới (`api/commerce_admin.py`, `service/commerce_admin_service.py`, `schemas/commerce_admin.py`) cho USER Incident Report, ADMIN Commerce Workspace (Overview, Revenue, Orders, Transactions, Reconciliation Priority #1 Activate, Exception Refunds, Incidents) và PROVIDER Sales (owner-scoped, loại trừ `LEGACY`). Frontend bổ sung `AdminCommerceView.vue` (`/admin/commerce`), `ProviderSalesView.vue` (`/provider/sales`), cập nhật `PaymentResultView.vue`, `OrderDetailView.vue`, `AdminSidebar.vue`, `ProviderSidebar.vue`.
- **Kiểm chứng:** Backend **137/137 PASS** (`28.66s`, gồm `10/10` GĐ4.6 stress/fault-injection 30 kịch bản); Vite build **PASS** (`1,911 modules`, `2.03s`). Production `EduSuggest` giữ nguyên **100% READ ONLY** (`c3d4e5f6a7b8`, `24` bảng, `120` khóa học, `150` đăng ký, `300` lịch sử học tập).
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_PAYMENT_SAFETY_AUDIT_REPORT.md](EDUSUGGEST_PHASE4_PAYMENT_SAFETY_AUDIT_REPORT.md) và [EDUSUGGEST_PHASE4_ADMIN_PROVIDER_COMMERCE_REPORT.md](EDUSUGGEST_PHASE4_ADMIN_PROVIDER_COMMERCE_REPORT.md).

## GĐ4.5 — VNPay Sandbox Payment Integration (API v2.1.0) — 2026-11-26

- **Trạng thái:** **HOÀN TẤT MÃ NGUỒN & KIỂM THỬ NỘI BỘ TRÊN `EduSuggest_phase4_test` (127/127 PASS, Vite Build PASS); GIAO DỊCH SANDBOX THỰC TẾ QUA INTERNET: BLOCKED (chưa có `VNPAY_TMN_CODE`/`VNPAY_HASH_SECRET` và HTTPS IPN URL cho localhost). DỪNG CHỜ PHÊ DUYỆT GĐ4.6.**
- **Backend:** Bổ sung cấu hình VNPay Sandbox mặc định OFF (`config/config.py`, `VNPAY_HASH_SECRET` dùng `SecretStr`), triển khai `VNPaySandboxPaymentProvider` trong `service/payment_providers.py` (API v2.1.0, HMAC-SHA512, `quote_plus`, VND×100, UTC+7 `Asia/Ho_Chi_Minh`), dùng chung 10 bước cấp quyền học nguyên tử `_apply_verified_callback` với Mock Sandbox, bổ sung `GET /api/payments/vnpay/ipn` (trả `RspCode` `00`/`01`/`02`/`04`/`97`/`99`) và `GET /api/payments/vnpay/return` (chỉ đọc, chống Return URL tampering).
- **Frontend:** Cập nhật `CheckoutView.vue` (chọn động Mock Sandbox / VNPay Sandbox từ `/api/commerce/capabilities`), `PaymentResultView.vue` (xác minh chữ ký Return URL rồi luôn lấy trạng thái thật từ Backend), `commerceState.js`, `commerceApiService.js`.
- **Kiểm chứng:** Backend **127/127 PASS** (`23.22s`, gồm `4/4` GĐ4.5 VNPay test vectors/security/concurrency + `7/7` GĐ4.3 + `8/8` GĐ4.2 + `7/7` GĐ4.1 + `9/9` Recommendation + `69/69` Public API + `23/23` Critical/High Fixes); Vite build (`--outDir dist-phase45-check`) **PASS** (`1,909 modules`, `2.37s`). Production `EduSuggest` giữ nguyên READ ONLY (`c3d4e5f6a7b8`, `24` bảng).
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_VNPAY_SANDBOX_INTEGRATION_REPORT.md](EDUSUGGEST_PHASE4_VNPAY_SANDBOX_INTEGRATION_REPORT.md).

## GĐ4.4 — Premium Learner Marketplace UI & Staging — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRÊN STAGING `EduSuggest_phase4_test` (`http://127.0.0.1:5176/` ↔ `http://127.0.0.1:8003/api`), CHỜ KIỂM TRA TRÊN CHROME & PHÊ DUYỆT GĐ4.5.**
- **Frontend UI (áp dụng Emil Design Engineering, Impeccable, Design Taste Frontend):** Nâng cấp `UserHeader.vue` (icon Heart + Cart có badge đồng bộ API + `Lịch sử mua hàng`), `CourseCard.vue` (nút Heart góc ảnh bìa + trạng thái `Đã sở hữu`), `CourseDetail.vue` (CTA phân nhánh Miễn phí / Mua ngay + Giỏ hàng / Đã sở hữu / Chưa khả dụng), cùng 7 màn hình mới (`WishlistView`, `CartView`, `CheckoutView`, `MockPaymentView`, `PaymentResultView`, `OrderHistoryView`, `OrderDetailView`) và service/state tập trung (`commerceApiService.js`, `commerceState.js`).
- **Backend hỗ trợ & tương thích Production:** Bổ sung `GET /api/commerce/capabilities` (zero-DB-query giúp Production `EduSuggest` 24 bảng không gọi Marketplace API), endpoint `GET/POST /api/payments/mock/{txn_ref}(/simulate)` ký HMAC hoàn toàn trên server và chỉ cho phép trên `EduSuggest_phase4_test`, bổ sung `Idempotency-Key` vào CORS và sửa stale identity-map (`populate_existing=True` trên `FOR UPDATE`).
- **Kiểm chứng:** Backend regression **123/123 PASS**; Vite production build (`--outDir dist-phase44-check`) **PASS** (`1909 modules`, `3.30s`); HTTP smoke staging `8003`/`5176` **200 OK**. Browser E2E tự động: **chưa chạy** (giữ staging mở cho người dùng kiểm tra trên Chrome). Production `EduSuggest` giữ nguyên READ ONLY (`c3d4e5f6a7b8`, `24` bảng).
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_LEARNER_MARKETPLACE_UI_REPORT.md](EDUSUGGEST_PHASE4_LEARNER_MARKETPLACE_UI_REPORT.md).

## GĐ4.3 — Order, Checkout & Mock Payment Sandbox APIs — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRÊN `EduSuggest_phase4_test` (123/123 PASS), DỪNG CHỜ PHÊ DUYỆT GĐ4.4.**
- **Phạm vi triển khai:** Bổ sung `service/payment_providers.py` (Protocol `PaymentProvider` + `MockSandboxPaymentProvider` ký HMAC-SHA256 sẵn sàng mở rộng sang VNPay GĐ4.5), `service/order_payment_service.py` (Preview, Create Order idempotent + price snapshot + price-change guard, Order History/Detail/Status/Cancel/Auto-Expire TTL 15p, Payment Initiation, 10-step Atomic Callback & Enrollment Activation, Late/Conflict Reconciliation evidence), mở rộng `schemas/commerce.py`, `repository/commerce_repository.py`, `api/commerce.py` (+8 endpoints) và thêm cờ `MOCK_PAYMENT_ENABLED=False` (chặn cứng trên `APP_ENV=production` và database `EduSuggest`).
- **Kiểm thử PostgreSQL & multi-connection concurrency (`EduSuggest_phase4_test`):** **123/123 PASS** (`19.08s`) gồm `7/7` GĐ4.3 (18 kịch bản security, rollback atomicity, late callback reconciliation, REVOKED repurchase, COM-01 HTTP 402, concurrency 6 luồng) + `8/8` GĐ4.2 + `7/7` GĐ4.1 + `9/9` Recommendation + `69/69` Public Readonly API + `23/23` Critical/High Fixes.
- **An toàn dữ liệu:** Production `EduSuggest` giữ nguyên READ ONLY (`c3d4e5f6a7b8`, `24` bảng, `150` đăng ký, `300` lịch sử học tập). Không tạo migration mới, không sửa `.env`, không ảnh hưởng Recommendation Engine hay staging GĐ3.
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_ORDER_CHECKOUT_PAYMENT_REPORT.md](EDUSUGGEST_PHASE4_ORDER_CHECKOUT_PAYMENT_REPORT.md).

## GĐ4.2 — Wishlist, Shopping Cart & Buy Now APIs — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRÊN `EduSuggest_phase4_test` (116/116 PASS), DỪNG CHỜ PHÊ DUYỆT GĐ4.3.**
- **Phạm vi triển khai:** 4 module mới (`schemas/commerce.py`, `repository/commerce_repository.py`, `service/commerce_service.py`, `api/commerce.py` đăng ký vào `main.py`) cung cấp 12 API endpoints cho Wishlist (phân trang, đếm, trạng thái, thêm/xóa idempotent, chuyển sang giỏ nguyên tử), Shopping Cart (giỏ riêng mỗi USER, tính giá live bằng `Decimal` VND, phát hiện thay đổi giá & loại trừ mục không hợp lệ khỏi tổng tiền, xóa mục/xóa toàn bộ) và Buy Now validation (`prepare_buy_now` tái sử dụng cho GĐ4.3).
- **Kiểm thử PostgreSQL & hồi quy (`EduSuggest_phase4_test`):** **116/116 PASS** (`8/8` GĐ4.2 API/Security/RBAC/IDOR/Mass Assignment/Concurrency/Recommendation isolation + `7/7` GĐ4.1 + `9/9` Recommendation + `69/69` Public Readonly API + `23/23` Critical/High Fixes).
- **An toàn dữ liệu:** Production `EduSuggest` giữ nguyên READ ONLY (`c3d4e5f6a7b8`, `24` bảng, `150` đăng ký, `300` lịch sử học tập). Không tạo migration mới, không sửa `.env`, không ảnh hưởng Recommendation Engine hay staging GĐ3.
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_WISHLIST_CART_API_REPORT.md](EDUSUGGEST_PHASE4_WISHLIST_CART_API_REPORT.md).

## GĐ4.1 — Marketplace Database, ORM & Commerce Security Rehearsal — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRÊN `EduSuggest_phase4_test`, CHỜ PHÊ DUYỆT (CHƯA CHẠY MIGRATION LÊN DATABASE CHÍNH `EduSuggest`).**
- **Backup & Rehearsal DB:** Backup `EduSuggest` (`pg_dump -Fc`, `174,107 bytes`, SHA-256 `3c84ce35...`) tại `backend/database/backups/phase4-rehearsal/20261126-pre-phase4-rehearsal/EduSuggest.custom.dump`, restore sạch vào `EduSuggest_phase4_test`.
- **Migration mới (`d4e5f6a7b8c9`, single head nối tiếp `c3d4e5f6a7b8`):** Tạo 6 bảng (`YeuThich`, `GioHang`, `ChiTietGioHang`, `DonHang`, `ChiTietDonHang`, `ThanhToan`), bổ sung `ck_KhoaHoc_gia_non_negative` (COM-03), `uq_DangKyKhoaHoc_user_course` (COM-02) và 5 cột vòng đời quyền học (`maDonHang`, `nguonCapQuyen='LEGACY'`, `trangThaiQuyenHoc='ACTIVE'`, `ngayThuHoi`, `lyDoThuHoi`).
- **Diễn tập Upgrade → Downgrade → Re-upgrade trên `EduSuggest_phase4_test`:** **PASS** (24 → 30 → 24 → 30 bảng; bảo toàn 100% 150 `DangKyKhoaHoc` dạng `ACTIVE/LEGACY` và 300 `LichSuHocTap`). Production `EduSuggest` giữ nguyên READ ONLY (`c3d4e5f6a7b8`, 24 bảng).
- **Commerce Security & Regression Tests:** Bổ sung cờ rollout an toàn `COMMERCE_ENROLLMENT_GATE_ENABLED=False` (COM-01) và kiểm tra quyền học `ACTIVE` trên `workflow_repository`/`workflow_service`/`private_material_service`. Kết quả pytest: **108/108 PASS** (`7/7` GĐ4.1 security/concurrency/grandfathering/revocation + `9/9` Recommendation + `69/69` Public Readonly API + `23/23` Critical/High Fixes).
- Báo cáo chi tiết: [EDUSUGGEST_PHASE4_DATABASE_ORM_REPORT.md](EDUSUGGEST_PHASE4_DATABASE_ORM_REPORT.md).

## Official Dataset Controlled Import into `EduSuggest` (`edusuggest-official-v1`) — 2026-11-26

- **Trạng thái:** **HOÀN TẤT IMPORT CÓ KIỂM SOÁT VÀO DATABASE CHÍNH `EduSuggest` (Revision `c3d4e5f6a7b8`, 24 bảng).**
- **Backup & Snapshot (SHA-256 verified):**
  - Pre-import backup: `backend/database/backups/official-dataset/20261126-pre-prod-import-v1/` (`EduSuggest.custom.dump` SHA-256 `93db8f54...`).
  - Post-import official snapshot: `backend/database/backups/official-dataset/20261126-official-v1-snapshot/` (`EduSuggest.custom.dump` SHA-256 `be49843a...`).
- **Kết quả import & idempotency:** `24` danh mục, `120` khóa học (`120/120` ảnh bìa trong `media/courses`, `0` đường dẫn `dataset-staging`), `411` bài học, `243` tài liệu (`0` file private thiếu trong `private_storage/EduSuggest/materials`), `30` chuyên môn, `20` chuyên gia (`#4..#10` giữ nguyên `DRAFT`), `8` nhà cung cấp, `78` người dùng, `150` đăng ký, `300` lịch sử học tập, `20` đánh giá cũ bảo toàn, `0` vi phạm, `12` thông báo. Chạy lại `--dry-run` tạo mới `+0` bản ghi.
- **Kiểm chứng:** `0` duplicates, `0` orphans, **8/8 Recommendation personas PASS**, Private File Auth (`401`/`200`/`403`) PASS, `vite build` PASS (`1,897 modules`), `FLAGS: False False False`.
- Báo cáo chi tiết: [EDUSUGGEST_OFFICIAL_DATASET_IMPORT_REPORT.md](EDUSUGGEST_OFFICIAL_DATASET_IMPORT_REPORT.md).

## Official Dataset Staging (`edusuggest-official-v1`) — 2026-11-26

- **Trạng thái:** **HOÀN TẤT TRÊN STAGING (`EduSuggest_dataset_staging`), CHỜ PHÊ DUYỆT IMPORT VÀO PRODUCTION.**
- Restore rehearsal từ backup `20261126-official-v1` (SHA-256 verified) vào `EduSuggest_dataset_staging` (`c3d4e5f6a7b8`, 24 bảng): **PASS** (đã sửa tương thích dòng `SET transaction_timeout = 0;` giữa dump PG17 và server PG16).
- Dry-run & Import chính thức trên `EduSuggest_dataset_staging`: **24 danh mục, 120 khóa học (120/120 ảnh bìa nội bộ hợp lệ), 411 bài học, 243 tài liệu, 30 chuyên môn, 20 chuyên gia, 8 nhà cung cấp, 78 người dùng, 150 đăng ký, 300 lịch sử học tập, 12 thông báo**.
- Kiểm chứng toàn vẹn: `0` trùng lặp, `0` bản ghi mồ côi FK, `120/120` ảnh bìa HTTP 200, private file ẩn danh trả `401`, **8/8 persona Recommendation PASS** (7 `content_based` + 1 `latest` cold-start; `test_content_recommendation.py` 9/9 PASS; `vite build` PASS 1,897 modules). Duy nhất bản ghi legacy `#132` (`PENDING`/`HIDDEN`, `maDanhMuc=NULL`) được giữ nguyên.
- Website staging đang chạy sẵn tại **`http://127.0.0.1:5175/`** (API `http://127.0.0.1:8002/api`, credentials tại `backend/logs/official-dataset/demo-credentials.json`).
- Production `EduSuggest` giữ nguyên **100% READ ONLY** (`28` khóa học, `8` danh mục, `135` bài học, `122` tài liệu); staging GĐ3.8.3 (8001/5174) không bị gián đoạn.
- Báo cáo chi tiết: [EDUSUGGEST_OFFICIAL_DATASET_REPORT.md](EDUSUGGEST_OFFICIAL_DATASET_REPORT.md) và [docs/EDUSUGGEST_DATASET_DOCUMENTATION.md](docs/EDUSUGGEST_DATASET_DOCUMENTATION.md).

## GĐ3.8 Final Acceptance (2026-11-26)

- Kết luận: **NO-GO cho Production activation**. Backend unit/integration/concurrency tests đạt nhưng browser E2E chưa chạy được, worker chưa có launcher độc lập được xác minh và private-file revocation chưa được chứng minh.
- `EduSuggest_phase3_test` và Production `EduSuggest` đều ở Alembic revision `c3d4e5f6a7b8`; production được kiểm tra bằng READ ONLY transaction. Không chạy migration hoặc thay `.env`.
- Backend full suite: **209 passed**, 1 cảnh báo Starlette/httpx; feature-flag group Phase 3.3–3.8: **28 passed**, 1 cảnh báo.
- `npm.cmd run build`: **PASS**, 1,896 modules. Staging HTTP smoke trên 8001/5174 PASS; không xem đây là browser E2E.
- Chrome headless thoát do GPU fatal; responsive 375/768/1024/1440, screenshot và console UI: **NOT TESTED**.
- Worker implementation không được FastAPI lifespan khởi động; `AUTO_ASSIGNMENT_WORKER_ENABLED` hiện chưa gắn với launcher runtime. Chưa nghiệm thu worker service.
- Production READ ONLY snapshot: course #28 `PENDING/HIDDEN`, round 0; material #132 category NULL, `PENDING/HIDDEN`, round 0; expert #4 linked account role USER, profile DRAFT; 1 pending course round 0; 7 unverified expert profiles; 20 review rows. Không chỉnh legacy data.
- Test ADMIN fixture `maNguoiDung=2600` chỉ được tạo trên test DB và đã xóa; không còn fixture theo marker đó.
- Chỉnh Frontend recommendation filter (category filter chỉ cho course recommendations) và test harness fixture/concurrency cleanup. Không sửa Backend behavior, database schema/migration, API contract hoặc Recommendation Engine.
- Chi tiết nghiệm thu, rollout/rollback: [EDUSUGGEST_PHASE3_FINAL_ACCEPTANCE_REPORT.md](EDUSUGGEST_PHASE3_FINAL_ACCEPTANCE_REPORT.md). Tài liệu kỹ thuật: [EDUSUGGEST_EXPERT_MANAGEMENT_TECHNICAL_DOCUMENTATION.md](EDUSUGGEST_EXPERT_MANAGEMENT_TECHNICAL_DOCUMENTATION.md).

**Ngày kiểm tra:** 2026-11-24

**Phạm vi:** Frontend, ánh xạ API và kiểm tra khả năng chạy cục bộ. Không sửa Backend, database, migration hoặc `.env`.

## Tóm tắt

- Frontend Vite khởi động được; HTTP `GET /login` trả `200`.
- Ở lần kiểm tra ban đầu Backend không phản hồi. Lần xác minh sau khởi động được khi override DEBUG tạm thời (các GET root/health/docs/OpenAPI trả 200); kiểm tra hiện tại cho thấy lệnh Uvicorn thông thường lại dừng trước khi mở cổng do biến `DEBUG=release` trong môi trường tiến trình.
- Lần khởi động trước đã xác nhận PostgreSQL hoạt động qua `SELECT 1` và `/api/health` trả 200; lần chạy Uvicorn thông thường mới nhất dừng ở bước đọc cấu hình nên không kiểm tra DB lại.
- Có 29 nhóm tình huống nghiệp vụ trong checklist: **0 đã pass runtime, 0 fail runtime, 29 chưa thể kiểm thử runtime** do Backend không chạy.
- Responsive: **0/4 viewport** được xác nhận trực quan. Chrome headless không tạo DOM/screenshot; công cụ browser điều khiển trang không có trong phiên.
- `npm.cmd run build`: **PASS**, Vite build hoàn tất (1876 modules transformed).
- Frontend không khai báo script `test` và không tìm thấy bộ test frontend theo tên file/thư mục thông dụng; không có kết quả unit/integration test.

## Mức độ xác minh

| Phần | Source code | API thực tế | Trình duyệt |
|---|---|---|---|
| Request path/method/body/params | Đã đối chiếu với route/schema Backend trong mã | Chưa kiểm tra | Chưa kiểm tra |
| Response mapping | Đã đối chiếu tên trường ở các response/schema hiện có | Chưa kiểm tra | Chưa kiểm tra |
| Token và role | Đã rà `Authorization: Bearer`, xử lý 401 và route guard dùng `/auth/me` | Chưa kiểm tra token/role thật | Chưa kiểm tra |
| Loading/error/empty state | Có rà mã màn hình chính | Chưa kích hoạt bằng API runtime | Chưa kiểm tra |
| HTTP Frontend | Không áp dụng | `GET /login` trả 200 từ Vite | Đây là HTTP smoke check, không phải browser render |

## Kiểm thử theo role

Các nhóm trong bảng dưới đây đều **chưa thể xác nhận runtime**. “Có ánh xạ” nghĩa là mã Frontend gọi route tương ứng đã tìm thấy trong Backend; không chứng minh request/response hoặc nghiệp vụ chạy thành công.

| Role | Nhóm tình huống | Source/API mapping | Runtime |
|---|---|---|---|
| ADMIN | Tài khoản; danh mục; danh sách khóa học; trạng thái hiển thị; CRUD danh mục; route role | Có mapping cho GET users/categories/courses, category CRUD và visibility. Admin users hiện là danh sách; chưa có UI gán chuyên gia. | Chưa kiểm thử |
| EXPERT | Dashboard; hàng đợi; chi tiết; phê duyệt; từ chối; lịch sử; modal/thông báo | Có mapping cho profile, pending courses, detail, decision và review history. Backend hiện chưa có luồng duyệt tài liệu. | Chưa kiểm thử |
| PROVIDER | Hồ sơ; khóa học; tạo/sửa; bài học; metadata tài liệu; gửi duyệt; review history; phân quyền sở hữu; upload | Các endpoint tương ứng được gọi trong `providerApiService`. Backend không có upload file multipart; hiện chỉ lưu metadata/URL. | Chưa kiểm thử |
| USER | Đăng ký; đăng nhập; categories/catalog/detail; tìm kiếm; role guard; học tập/gợi ý | Có mapping cho auth và GET `/categories`, `/courses`, `/courses/{id}`; user routes yêu cầu USER. | Chưa kiểm thử |

Không chạy POST/PATCH/PUT/DELETE trên dữ liệu thật trong lần kiểm tra này. Những thao tác tạo/sửa/xóa danh mục, quyết định kiểm duyệt, cập nhật hiển thị, Provider CRUD và cập nhật hồ sơ cần tài khoản/môi trường test riêng; không tạo hoặc xóa dữ liệu nghiệp vụ để thử.

## Responsive và giao diện

Các viewport yêu cầu đều chưa được kiểm tra render thực tế:

| Viewport | Trạng thái |
|---|---|
| Desktop 1440px | Chưa kiểm tra trực quan |
| Laptop 1366px | Chưa kiểm tra trực quan |
| Tablet 768px | Chưa kiểm tra trực quan |
| Mobile 375px | Chưa kiểm tra trực quan |

Vite phản hồi HTML, nhưng Chrome headless không xuất DOM hoặc screenshot trong môi trường này. Vì vậy không kết luận về tràn ngang, bảng, menu, modal, cuộn trang, Console hoặc Network của browser.

## Fixture, service demo và component không được route

Rà tham chiếu toàn repository (loại `node_modules`, `dist`, `.git`):

- **Fixture không được màn nghiệp vụ đang route import trực tiếp:** `adminData.js`, `providerData.js`, `reviewerCourses.js`, `reviewerDashboardData.js`, `reviewerHistory.js`, `reviewerLectures.js`, `reviewerMaterials.js`, `userData.js`.
- **Service cũ không còn được component/layout route import:** `adminService.js`, `reviewerService.js`, `providerService.js`. `adminService` còn liên kết nội bộ tới `reviewerService`; các service này vẫn giữ fixture trong dependency graph nếu bị import lại.
- `userData.js` hiện không có tham chiếu. `ExperiencePreview.vue` cũng không được Router tham chiếu.
- Chưa xóa file nào; chúng đủ điều kiện để cân nhắc dọn sau khi xác nhận không có quy trình demo/test bên ngoài source hiện tại.
- Không phát hiện fixture đang được các màn nghiệp vụ chính sử dụng sau các thay đổi hiện có. Nội dung hardcode còn lại chủ yếu là nhãn/trạng thái và empty state, không phải số liệu nghiệp vụ.

## API chưa có hoặc chưa đủ hỗ trợ

- ADMIN: thống kê tổng hợp, số liệu gợi ý, phân công chuyên gia và màn theo dõi kiểm duyệt. API danh sách user có, nhưng UI chỉ đọc; chưa có API CRUD tài khoản/role tổng quát.
- EXPERT: duyệt tài liệu.
- PROVIDER: upload tệp thực; endpoint hiện lưu URL/metadata tài liệu.
- USER: đăng ký khóa học, tiến độ/bài học, lịch sử học, danh mục tài liệu, gợi ý cá nhân hóa và đánh giá chuyên gia.

## Lỗi và sửa đổi

Lần kiểm tra Frontend ban đầu không ghi nhận response API do Backend chưa chạy. Các kết quả Backend sau đó được ghi tại mục xác minh bên dưới. Không chỉnh sửa source code.

## Kiểm tra lệnh

- `npm.cmd run build`: **PASS**.
- `git diff --check`: **PASS** (exit code 0); Git in cảnh báo chuyển line ending LF → CRLF ở một số file đã sửa.
- Unit/integration test: không có script `test` trong `frontend/package.json`.
- Git: giữ nguyên các thay đổi đang có; không reset, clean, commit hoặc push.

## Xác minh Backend (2026-11-24)

- Lần khởi động trước dùng override trong tiến trình PowerShell (`DEBUG=false`), kết nối PostgreSQL thành công bằng `SELECT 1`; các GET `/` **200**, `/api/health` **200**, `/docs` **200**, `/openapi.json` **200**, `/api/auth/me` không token **401**. Đây không phải lần chạy cấu hình thông thường.
- Rà soát hiện tại: `backend/.env` có `DEBUG=True`, trùng kiểu Boolean của `Settings.debug` và trùng `backend/.env.example`. Không tìm thấy chỗ nào khác đọc `settings.debug`; các `DEBUG` còn lại là `LOG_LEVEL=DEBUG` trong mẫu cấu hình.
- Nguyên nhân lần khởi động thông thường thất bại hiện tại là môi trường tiến trình chứa `DEBUG=release`, ghi đè giá trị từ `.env` theo ưu tiên của Pydantic Settings. User/Machine environment scope không đặt `DEBUG`; giá trị được kế thừa từ tiến trình cha/terminal. `release` không phải giá trị Boolean hợp lệ và repo dùng `APP_ENV` (`development`) riêng để chỉ môi trường chạy.
- Đã chạy lệnh thông thường `.\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000`; Uvicorn dừng ở lỗi `bool_parsing` trước lifespan. HTTP kiểm tra sau đó: `/`, `/api/health`, `/docs`, `/openapi.json` đều không kết nối được (curl mã `000`). Lần thất bại này không mở kết nối DB và không chạy cleanup.
- Cleanup lifespan gọi `DELETE` các token blacklist hết hạn ngay khi ứng dụng khởi động, sau đó lặp mỗi 24 giờ. Trong lần khởi động có override trước đó log ghi nhận một bản ghi hết hạn bị xóa tự động. Không hoàn nguyên dữ liệu. Vì ràng buộc không thay đổi dữ liệu, chưa khởi động lại ứng dụng trong lần kiểm tra này.
- **Phương án tối thiểu:** giữ `Settings.debug: bool` và `.env` như hiện tại; loại bỏ/sửa biến môi trường `DEBUG=release` tại nơi khởi chạy (terminal/tiến trình cha), không dùng `release` làm `DEBUG`. Sau khi tiến trình khởi chạy không còn kế thừa giá trị sai, chạy lệnh Uvicorn bình thường từ `backend`. Chưa thay đổi cấu hình vì biến sai không nằm trong `.env` hay User/Machine scope và không xác định được nguồn bên ngoài repo.
- API auth trong OpenAPI: `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout`. Chỉ GET được gọi; chưa thử request tạo/đổi dữ liệu hoặc token. Các route nghiệp vụ theo role được liệt kê trong source section trước; runtime cần xác minh lại sau khi sửa môi trường tiến trình.
- Không sửa source, `.env`, schema, API contract hoặc thông tin PostgreSQL. Báo cáo này là file duy nhất cập nhật trong đợt chẩn đoán hiện tại; các thay đổi Git có trước được giữ nguyên.

## Giai đoạn 0 — kiểm kê hiện trạng (2026-11-24)

Đây là kiểm kê source và PostgreSQL chỉ đọc; không chạy migration, seed, API ghi dữ liệu hay test nghiệp vụ. Kết quả trong mục này là bằng chứng mới nhất.

- Kiến trúc đọc được trong repository: Vue 3/Vite theo role; FastAPI routes → services → repositories → SQLAlchemy models/schemas; PostgreSQL và Alembic. Có design-system tokens và component dùng chung. Tài liệu README Frontend còn là nội dung scaffold Vite.
- PostgreSQL `EduSuggest.public` được kiểm tra bằng transaction `READ ONLY`: 13/13 bảng model hiện diện; không lệch tên bảng/cột, nullability, primary key hoặc foreign key so với SQLAlchemy models. Alembic version trong DB là `d8a41f6c2b90`, khớp revision cuối của chuỗi 4 migration tuyến tính.
- Dữ liệu tổng hợp: 4 role `ADMIN`, `USER`, `PROVIDER`, `EXPERT`; 5 tài khoản; 0 danh mục, khóa học, nhà cung cấp, hồ sơ chuyên gia, bài học, tài liệu, đăng ký, lịch sử học và đánh giá chuyên gia; 6 token blacklist. Không đọc thông tin định danh cá nhân.
- Do môi trường hiện tại, Uvicorn thông thường kế thừa `DEBUG=release` từ tiến trình cha; `.env` và `.env.example` đều là `DEBUG=True`. Lệnh Uvicorn thường dừng ở `bool_parsing` trước lifespan. `DEBUG=release` không phải Boolean; `.env` không cần sửa. Các HTTP 200 đã nêu ở mục Backend trước là lần chạy có override tạm, không phải xác minh cấu hình thường.
- API/runtime nghiệp vụ với token role thật: **chưa kiểm thử**. Các màn hình responsive cũng chưa được xác nhận trực quan. Trong phạm vi này chỉ kiểm tra DB bằng SELECT transaction read-only; không chạy suite vì repository không có test suite được tìm thấy.
- Rà fixture: `userData.js` không có tham chiếu; `adminData.js`, `providerData.js`, reviewer fixtures chỉ được import trong legacy services (`adminService.js`, `providerService.js`, `reviewerService.js`) hiện không được route/component đang dùng. `userService.js` được dùng nhưng trả empty/unavailable, không trả fixture. `demoOnly` xuất hiện trong route metadata nhưng router guard không đọc metadata này. Chưa xóa fixture/service.
- API bổ sung cần kiểm tra việc nối UI: `PUT /api/users/change-password` và `POST /api/admin/users/{user_id}/expert-role` tồn tại ở Backend nhưng chưa thấy UI/service gọi. Nhiều màn admin analytics/assignment/review-monitor và learner learning/recommendation có UI nhưng chưa có API hỗ trợ.
- Không thay đổi source, cấu hình, schema hay dữ liệu. Bộ hồ sơ giai đoạn 0: `PROJECT_ROADMAP.md`.

## Giai đoạn 2 — Authentication & Authorization (2026-11-24)

- **Test DB:** chưa xác nhận được DB kiểm thử độc lập. `.env` hiện trỏ tới `EduSuggest`; danh sách DB không có DB EduSuggest test riêng. Vì vậy không đăng ký tài khoản, đổi mật khẩu, logout bằng token thật hoặc gửi request ghi nghiệp vụ.
- Backend đang phản hồi trong phiên này: `GET /`, `/api/health`, `/docs`, `/openapi.json` đều **200**. `GET /api/auth/me` không token và token sai đều **401**.
- Không token: GET `/api/admin/users`, `/api/admin/categories`, `/api/expert/courses/pending`, `/api/provider/courses`, `/api/categories` đều **401**. Đây xác nhận chặn anonymous; chưa xác minh **403** với token role không đủ quyền.
- Input âm: login với username không tồn tại trả **401**; register payload cố chèn `maVaiTro` trả **422**. Không tạo tài khoản. Không thử trùng username/email vì chưa có môi trường/tài khoản test được duyệt.
- DB đọc bằng transaction `READ ONLY`: 3 tài khoản hiện tại (ADMIN 1, USER 2); aggregate cho thấy cả 3 mật khẩu lưu dạng Argon2. Snapshot Giai đoạn 0 từng ghi 5 tài khoản; chênh lệch này không do request ghi ở lượt này và cần xác minh thay đổi dữ liệu giữa hai lần kiểm tra. Không đọc username/email/password hash.
- **Source review:** đăng ký gán role USER ở Backend và schema `extra='forbid'`; response schemas không trả password/hash; login dùng username, Argon2 và JWT có hạn; `/auth/me` lấy role từ user DB; revoke/blacklist được kiểm tra trong dependency; role guards và provider ownership có ở Backend. Frontend gọi `/auth/me`, dùng role Backend để điều hướng, lưu token trong `sessionStorage`, kiểm tra guard khi reload; interceptor 401 xóa session và `main.js` điều hướng về login. Không phát hiện lỗi source cần sửa trong phạm vi đã kiểm tra.
- **Chưa test:** valid login/register/duplicate/logout/token revoked hoặc expiry; role 403 với tài khoản thật; thay đổi role/profile; provider truy cập chéo owner; response `/auth/me` với token thật; browser route/navigation. Không có browser automation tool khả dụng.
- `python -m pytest`: **NOT TESTED — 0 tests collected**, pytest exit 1. Frontend `npm.cmd run build`: **PASS** (Vite 1876 modules). `git diff --check`: không có lỗi whitespace; vẫn có cảnh báo LF→CRLF ở file Git đã sửa trước đó.
- Không phát hiện lỗi cần sửa chắc chắn; không thay source/API/database. Authentication & Authorization còn **PARTIAL / UNVERIFIED** đến khi có DB test riêng và bộ test/credentials cho 4 role.


## Provider phase review (2026-11-24)

- Source review confirms routes for Provider profile, courses, lessons, material metadata, submission, and per-course review history. Backend checks ownership against the Provider profile; EXPERT controls review status.
- Frontend fixes: removed two UI statuses unsupported by Backend (`PendingAssignment`, `DangKiemDuyet`); preserved zero values for duration; wired course price to the existing `gia` API field; constrained expertise to 255 characters per schema.
- Frontend build: PASS (`npm.cmd run build`). `git diff --check`: PASS; Git reports existing LF/CRLF conversion warnings.
- Unauthenticated GETs to `/api/provider/profile`, `/api/provider/courses`, and `/api/provider/categories` returned HTTP 401. This confirms authentication guards only; no valid Provider credential was available for real payload checks.
- Backend tests could not run because the current Python environment has no `pytest` module.
- CRUD, submission, and ownership behavior remain untested against data: configured database is the primary DB and no isolated test DB was confirmed. No write requests were sent. File upload API, chapter entity, and aggregate Provider review-history API are absent.
- Provider phase remains PARTIAL / UNVERIFIED; no direct browser or responsive check was performed.


## Expert moderation phase review (2026-11-24)

- Backend source confirms EXPERT-only routes for profile GET/PUT, pending-course list, pending-course detail, decision, and expert review history. Decision schema accepts APPROVED, REJECTED, NEEDS_REVISION; non-approval requires a note. Service rechecks PENDING under a row lock, records a review, sets visibility HIDDEN, and commits. Provider history is owner-scoped.
- Frontend fixes: removed unsupported `IN_REVIEW` state from mapping/reviewable statuses; Dashboard queue and history now report independent API errors; failed decisions keep the modal and entered note available for retry; successful decision updates preserve detail fields because the decision response is summary-only.
- Runtime unauthenticated GETs to `/api/expert/profile`, `/api/expert/courses/pending`, `/api/expert/reviews/history`, and `/api/provider/courses/1/reviews` returned HTTP 401. This confirms the anonymous access guard only. No valid Expert/Provider credentials or isolated test DB were available, so role matrix and business writes are NOT TESTED.
- `npm.cmd run build`: PASS (Vite transformed 1876 modules). Backend `venv` pytest: 0 tests collected (exit 1). `git diff --check`: PASS; existing LF/CRLF conversion warnings remain.
- API response limitation: review-history response contains foreign-key IDs but no reviewer display name or course title; course/detail response lacks category/provider display names and learning objectives/audience fields. UI uses IDs or explicit unavailable states rather than invented values. Document this before considering API contract changes. Material moderation API is absent.
- Browser interaction, responsive layouts, decision outcomes, provider resubmission and cross-role 403 behavior remain NOT TESTED. Expert phase remains PARTIAL / UNVERIFIED.


## Admin phase review (2026-11-24)

- Source checked: Admin dashboard, users/roles, categories, provider applications, course visibility, routes, Backend schemas/services/repositories and role dependencies.
- Existing API integrations: GET users/categories/courses/provider applications; POST/PATCH/DELETE categories; approve/reject provider applications; PATCH visibility; POST assign EXPERT. Admin role guards exist in Backend. Visibility service independently rejects non-APPROVED courses. User response schema exposes account name/email/phone/role only, not password/hash.
- Frontend change: the users table now offers the supported one-way USER-to-EXPERT operation with confirmation and waits for the Backend response before updating the displayed role. Category create/edit/delete success messages now survive the subsequent list reload. No other roles can be assigned through this control.
- Runtime unauthenticated GETs to `/api/admin/users`, `/api/admin/categories`, `/api/admin/courses`, and `/api/admin/provider-applications` returned HTTP 401. No valid ADMIN credentials/test DB; no write requests were sent. Therefore successful CRUD, role assignment, provider-application decisions, visibility transitions, and cross-role 403 checks are NOT TESTED.
- `npm.cmd run build`: PASS (Vite transformed 1876 modules). Backend `venv` pytest collected 0 tests (exit 1). `git diff --check`: PASS with existing LF/CRLF conversion warnings. No browser/responsive check performed.
- API gaps: no aggregate dashboard/statistics API, generic user detail/update/lock API, provider-profile management list/detail API, admin review-history monitor API, or reviewer assignment API. Existing provider applications are manageable; `/admin/users` only provides account fields. Generic arbitrary role changes are not supported.
- Admin phase: PARTIAL / UNVERIFIED.


## User phase review (2026-11-24)

- Source checked: USER routes/views/services, auth/profile schemas, course/category APIs and visibility filtering in repository/service. Backend catalog and detail queries restrict results to APPROVED + VISIBLE. `PUT /users/me` supports `hoTen` and `soDienThoai`; `/auth/me` supplies the authenticated account.
- Frontend fixes: category-list failures no longer suppress successful course results/details; course detail ignores stale route responses; search label now matches Backend title-only search; courses with unknown prices sort after known prices; phone input is limited to the schema's 20 characters.
- Runtime unauthenticated GETs: `/api/categories`, `/api/courses`, `/api/courses/1`, `/api/auth/me` returned 401. GET `/api/users/me` returned 405 because this route only defines PUT. No authenticated requests or writes were sent.
- `npm.cmd run build`: PASS (Vite transformed 1876 modules). Backend `venv` pytest: 0 tests collected (exit 1). `git diff --check`: PASS with LF/CRLF conversion warnings. No browser/responsive test was performed.
- User account profile display comes from `/auth/me`; profile edits use the existing `PUT /users/me` contract. This mutation was not runtime-tested. Backend also has `PUT /users/change-password`, currently no USER UI integration.
- API gaps: no enrollment create/list, duplicate enrollment policy endpoint, learner progress/history/activity, learner material catalog/detail/access, recommendation, or expert-rating API. Dashboard, learning progress/history/content, material screens and recommendations therefore remain unavailable/empty and must not be described as complete.
- Catalog API only supports title query, category ID and `limit` (maximum 100); no offset/page contract exists. Existing pagination is client-side over the received result set. Course/category responses omit display image, category/provider names and some richer course metadata.
- User phase remains PARTIAL / UNVERIFIED: no valid USER credentials or isolated test DB; enrollment/profile mutation and visible-course data were not exercised with authenticated requests.

## Phase 7 - enrollment and learning progress (2026-11-24)

**Status: PARTIAL / UNVERIFIED.** Implemented USER-only endpoints using the existing `DangKyKhoaHoc` and `LichSuHocTap` tables; no schema or migration changes were made. New routes: `POST /api/courses/{course_id}/enrollments`, `GET /api/enrollments`, `GET /api/learning/courses/{course_id}`, `GET /api/learning/courses/{course_id}/progress`, `POST /api/learning/courses/{course_id}/lessons/{lesson_id}/complete`, and `GET /api/learning/history`. The API derives user ownership from JWT, filters learning/enrollment/history reads to APPROVED + VISIBLE courses, checks enrollment before serving lessons or recording completion, and uses a PostgreSQL transaction advisory lock to serialize duplicate enrollment attempts because the existing schema has no unique user/course constraint.

Frontend now connects course registration, enrolled-course dashboard/progress, enrolled lesson content, lesson completion, and learning history through the centralized USER API service. Registration and completion UI updates only after successful API responses and exposes loading/error/success states. Unenrolled course detail returns no lesson payload; lesson details/materials are available through the enrollment-protected learning route.

**Validation:** `npm.cmd run build` PASS (Vite transformed 1876 modules); Python `compileall` PASS; Backend app import + OpenAPI generation PASS and all six routes are present; `git diff --check` PASS (pre-existing LF-to-CRLF warnings). These are source/build checks only. No write request, migration, database mutation, browser test, or backend integration test was run because the configured database is the primary EduSuggest database and no isolated test database is confirmed. Enrollment/duplicate, access-control, progress, and history workflows remain NOT TESTED against a database.

**Known limits:** The existing tables have no database unique constraint for enrollment or user/course/lesson history. Advisory locking serializes calls through this PostgreSQL service but does not enforce uniqueness for external writers. Existing columns do not represent a start event or time spent reliably; this phase records explicit lesson completion and does not invent those values. Cancellation/un-enrollment has no defined lifecycle rule and is not implemented. Existing learning history is returned as completion records only.
## Phase 7.1 - learning-flow verification (2026-11-24)

**Conclusion: PARTIAL.** Source audit covered the six Phase 7 routes, JWT role dependency, services/repositories/models/schemas, and the five USER views. `user.maNguoiDung` is passed from the authenticated USER dependency; request payloads and route params contain no user ID. Enrollment and history queries are scoped by that ID. Enrollment, lesson, progress, and history paths check APPROVED + VISIBLE course status; lesson content/completion also requires an enrollment; completion verifies the lesson belongs to the requested course. Empty reads return empty collections/zero progress. Registration uses one transaction and PostgreSQL transaction advisory locking; lesson completion serializes on the enrollment row and commits history plus aggregate progress together.

Source defects found and fixed in this verification: re-marking an already completed lesson no longer rewrites its history timestamp; lesson-completion responses from a previous course route no longer overwrite the newly opened course state; enrollment responses are similarly guarded after route changes; course status is row-locked while enrollment/completion writes proceed, and enrollment completed counts are bounded to lessons belonging to that course. No API shape, schema, migration, or business workflow was changed.

**Database safety:** Backend configuration resolves to PostgreSQL `localhost:5432/EduSuggest`; a read-only `SELECT` confirmed the live server address `172.17.0.2:5432` and current database `EduSuggest`. The connected role has `CREATEDB`; there are zero matching EduSuggest test databases. No credentials were printed. No database write, test DB creation, migration, or application startup was performed. A separate database can be provisioned on this PostgreSQL server, then its exact `current_database()` verified before applying schema/test setup; that setup was not performed in this audit.

**Automated checks:** Frontend production build PASS (1876 modules); Python compileall PASS; Backend import/OpenAPI generation PASS with all six routes present; pytest collection reports `no tests collected`; `git diff --check` PASS with existing LF/CRLF warnings. No automated integration cases exist to execute. Browser automation is unavailable in this session.

**NOT TESTED:** All write and authenticated integration cases: anonymous 401, valid/duplicate/hidden/unapproved enrollment, enrolled/unenrolled/cross-course lesson access, cross-user reads, concurrent enrollment/completion, persisted progress/history, empty responses against PostgreSQL, UI interaction and responsive layout. The configured connection points at the primary `EduSuggest` DB; no test requests were sent.

**Concurrency/data risk:** Advisory locking protects duplicate enrollment requests only when all writers use this service and the same lock key. There is no database unique constraint on `(maNguoiDung, maKhoaHoc)`, so another writer that omits the lock can create duplicates; repair requires a uniqueness constraint after auditing/deduplicating existing rows, therefore no schema change was made. Same-service lesson-completion calls serialize on the enrollment row and update the latest matching history record without adding another row. A writer bypassing that row lock can still create duplicate `(user, course, lesson)` history rows because the schema has no such unique constraint. Aggregate enrollment percentage and completion date are denormalized from history; this service updates them transactionally, but external writes/legacy duplicates can make them diverge. No direct SQL writers for these records were found in the repository source reviewed.
## Giai đoạn 8.1 - Recommendation System design (2026-11-24)

**Kết luận: MISSING / UNVERIFIED; chỉ hoàn thành phân tích/thiết kế.** Đã đối chiếu Backend FastAPI routes/services/repositories/schemas, Frontend USER screens/services, SQLAlchemy models, migration/ERD và PostgreSQL bằng truy vấn READ ONLY. Tạo `docs/RECOMMENDATION_DESIGN.md`; không thay đổi source, API, model, schema, migration, `.env` hoặc dữ liệu.

PostgreSQL được xác nhận là `EduSuggest`; snapshot aggregate hiện tại: 0 category, course, lesson, material, enrollment, learning-history row và expert review; có 3 user accounts. Không có corpus để xếp hạng hoặc đánh giá. Model đã có metadata course/category/lesson/material và enrollment/history implicit signals; nhưng không có explicit user preferences hoặc learner course rating với semantics đã được xác minh, impression/click/skip events, keyword/tags cho content hoặc recommender service/API. `DanhGiaChuyenGia` là đánh giá EXPERT, không phải rating của learner. Frontend Recommendation pages vẫn dùng empty helpers/empty states; `demoRecommendations` không được tham chiếu trong source tìm kiếm. Admin có legacy demo metric fixture nhưng màn hiện tại không tiêu thụ.

Thiết kế đề xuất Content-Based baseline trước; CF/Hybrid giữ gated đến khi interactions thật đủ để tạo holdout và vượt baseline. Material candidates phải bám quan hệ Tài liệu→Bài học→Khóa học, trạng thái APPROVED + VISIBLE và enrollment/access policy; không coi `duongDanTep` là chứng minh file public/an toàn. Không đề xuất bảng `GoiY` hoặc `DuLieuTuongTac`.

**Evidence:** PostgreSQL counts came from aggregate SELECTs in a READ ONLY transaction; no personal identifiers read. No recommendation request, write, migration, frontend build, or browser test was part of this analysis-only task. Earlier roadmap wording that recommendation has no interaction tables/API is superseded: Giai đoạn 7 added enrollment/history models and routes, but current tables contain zero records. Recommendation route/service and quality evidence remain absent.
## Phase 8.2 implementation update (2026-11-24)

**Status: PARTIAL / UNVERIFIED.** Added a dependency-free Content-Based ranking module and three USER-only recommendation endpoints: personalized/discovery courses, similar public courses, and materials restricted to an enrolled public course. User identity is derived from JWT; public course filters and enrollment scope are applied in repository/service code. No database schema, migrations, dependencies, `.env`, Frontend, CF, or Hybrid changes were made.

**Checks:** 9 algorithm unit tests PASS; Python compilation, Backend import, OpenAPI generation (all three routes present), and `pip check` PASS. PostgreSQL integration and browser tests are NOT TESTED: the configured database is the primary project database, no isolated test database is configured, and its verified catalog/interaction tables are empty. No database reads/writes or migration were performed in this implementation turn. `git diff --check` reports trailing whitespace in pre-existing changed Frontend files, including `ProviderSidebar.vue`, `AdminLayout.vue`, `AdminDashboard.vue`, and `AuthView.vue`, plus LF-to-CRLF notices. These unrelated working-tree changes were left untouched. Frontend integration and data-backed ranking quality remain outstanding.

## Giai đoạn 8.3 - Frontend Recommendation integration (2026-11-24)

**Status: PARTIAL / UNVERIFIED.** Tích hợp ba API Recommendation Backend vào Frontend USER. Không tạo Backend API mới, không thay đổi database/migration/.env, không triển khai CF/Hybrid.

**API đã tích hợp (dùng `userApiService.js`, axios hiện có, JWT interceptor):**
- `GET /api/recommendations/courses?limit=10` → `fetchRecommendedCourses({ limit })` — gợi ý cá nhân hóa/khám phá, trả về `{ items, strategy, personalized }`.
- `GET /api/courses/{course_id}/similar?limit=10` → `fetchSimilarCourses(courseId, { limit })` — khóa học tương tự.
- `GET /api/recommendations/materials?course_id=...&lesson_id=...&limit=10` → `fetchRecommendedMaterials(courseId, { lessonId, limit })` — tài liệu đề xuất (yêu cầu đăng ký).

**Màn hình đã tích hợp:**
- `UserDashboard.vue`: "Khóa học dành cho bạn" đã dùng `fetchRecommendedCourses({ limit: 6 })` với loading/error/empty/CourseCard. Không tạo dữ liệu giả.
- `UserHome.vue`: "Khóa học dành cho bạn" đã dùng `fetchRecommendedCourses({ limit: 3 })` thay placeholder trống. Loading/error/empty/CourseCard.
- `CourseDetail.vue`: Thêm section "Khóa học tương tự" dưới chi tiết khóa học, dùng `fetchSimilarCourses(course.id, { limit: 6 })`. Sequence guard tránh response cũ ghi đè dữ liệu mới khi chuyển nhanh. Không hiển thị lại khóa học nguồn (Backend đã loại). Loading/error/empty.
- `Recommendations.vue`: Đã nối `fetchRecommendedCourses` và `fetchRecommendedMaterials` thay legacy `userService` (trả `[]`). Query `course_id`/`lesson_id` từ route. Loading/error/retry/empty/CourseCard/MaterialCard.
- `MaterialCatalog.vue`: Đơn giản hóa — không còn gọi legacy `getPublicMaterials`/`getPublicCourses` (trả `[]`). Hiển thị EmptyState giải rõ Backend chưa có endpoint thư viện tài liệu công khai; tài liệu được gợi ý qua trang Gợi ý tài liệu (yêu cầu đăng ký).

**Bảo toàn nguyên tắc:**
- Không gửi `maNguoiDung` từ Frontend; user identity từ JWT qua Backend dependency.
- Không tự tính TF-IDF/Cosine tại Frontend; không tạo API Backend mới.
- Không tạo dữ liệu demo khi API thất bại; chỉ hiển thị lỗi thật từ API.
- Chỉ USER role được truy cập (Backend `require_roles("USER")`).
- Lỗi Recommendation không làm hỏng Dashboard hoặc CourseDetail (mỗi vùng xử lý độc lập).

**File thay đổi:**
- `frontend/src/views/user/Recommendations.vue`
- `frontend/src/views/user/CourseDetail.vue`
- `frontend/src/views/user/UserHome.vue`
- `frontend/src/views/user/MaterialCatalog.vue`
- `frontend/src/views/user/UserDashboard.vue` (không thay đổi code — đã tích hợp trước đó)

**Build result:** BUILD PASS. Đã xử lý phân quyền NTFS bằng cách đổi tên `frontend/dist` thành `dist_old`, sau đó thực thi `npm.cmd run build` thành công hai lần liên tiếp (exit code 0, 1876 modules transformed).

**Test result:** Backend 9/9 unit tests Recommendation PASS. Smoke test GĐ8.3.2: FastAPI (127.0.0.1:8000) và Vite (127.0.0.1:5173) hoạt động đồng thời, CORS preflight 200, Protected API 401 khi không token. PostgreSQL integration test dữ liệu nghiệp vụ: NOT TESTED (database hiện tại là database chính EduSuggest, chưa có database test riêng biệt).

## Giai đoạn 8.4 - Thiết kế và Chuẩn bị bộ dữ liệu kiểm thử (2026-11-24)

**Trạng thái: COMPLETED (Đặc tả dữ liệu & Script bảo vệ hoàn thành).**

- **Kiểm tra Database:** Xác nhận kết nối PostgreSQL tới `EduSuggest`. Đếm bảng read-only: `DanhMuc`: 0, `KhoaHoc`: 0, `BaiHoc`: 0, `TaiLieu`: 0, `DangKyKhoaHoc`: 0, `LichSuHocTap`: 0. Chưa có database kiểm thử riêng biệt (như `EduSuggest_test`). Tuân thủ quy tắc an toàn: Dừng mọi thao tác ghi dữ liệu, không tự tạo database, không seed vào database `EduSuggest`.
- **Đặc tả Bộ dữ liệu mẫu (Dataset Specification):**
  * 6 Danh mục đầy đủ miền kiến thức: Web Frontend, Web Backend, Cơ sở dữ liệu & SQL, Mobile Dev, Data Science & AI, DevOps & Cloud.
  * 13 Khóa học mẫu đa dạng trạng thái kiểm duyệt và hiển thị: 10 khóa APPROVED+VISIBLE (ứng viên hợp lệ), 1 khóa APPROVED+HIDDEN (kiểm tra ẩn), 1 khóa PENDING+VISIBLE (kiểm tra chờ duyệt), 1 khóa REJECTED+HIDDEN (kiểm tra từ chối). Đa dạng trình độ (Beginner/Intermediate/Advanced), thời lượng và học phí.
  * Cấu trúc bài học và tài liệu học tập chi tiết cho các khóa học tiêu biểu (tiêu đề, nội dung, phân loại tài liệu: PDF, SLIDE, CHEATSHEET, CODE, DATASET).
  * 5 Tài khoản mẫu đại diện cho các User Personas: Cold-start user, Vue specialist user (đã học 100% Vue, đánh giá tương tự Pinia/SPA), Full-stack hybrid user (kết hợp Frontend và Backend), Provider demo và Expert demo.
- **Kịch bản kiểm thử (Test Scenarios):**
  * Scenario 1: Lọc trạng thái khóa học (loại bỏ HIDDEN, PENDING, REJECTED).
  * Scenario 2: Gợi ý khóa học tương tự theo Cosine Similarity văn bản.
  * Scenario 3: Loại trừ khóa học người dùng đã đăng ký (Enrolled Exclusion).
  * Scenario 4: Gợi ý tài liệu học tập theo ngữ cảnh bài học / khóa học.
  * Scenario 5: Fallback người dùng mới (Cold-Start fallback sang 'latest' discovery).
  * Scenario 6: Người dùng đa sở thích (Multi-interest personalized ranking).
  * Scenario 7: Kiểm tra Enrollment Gate bảo vệ truy cập tài liệu học tập (403 Forbidden).
- **Chuẩn bị Script Seed an toàn (`backend/scripts/seed_recommendation_demo.py`):**
  * Guardrail 1: Từ chối chạy nếu database là `EduSuggest`, `production`, `postgres`, `defaultdb`.
  * Guardrail 2: Yêu cầu xác nhận cờ dòng lệnh `--confirm-seed-test-data` hoặc `--dry-run`.
  * Guardrail 3: Idempotent - kiểm tra tồn tại theo unique key trước khi chèn bản ghi.
  * Guardrail 4: Atomic transaction - rollback toàn bộ nếu có bất kỳ lỗi nào.
  * Kiểm tra cú pháp: `python -m py_compile` PASS. Kiểm tra guardrail: Từ chối thực thi khi không có flag hoặc khi trỏ vào `EduSuggest`. Script KHÔNG được chạy ghi vào DB trong giai đoạn này.

## Giai đoạn 8.5 - Triển khai Database kiểm thử và Nghiệm thu Recommendation (2026-11-24)

**Trạng thái: COMPLETED.**

- **Database kiểm thử (`EduSuggest_test`):**
  * Khởi tạo thành công database độc lập `EduSuggest_test` trên PostgreSQL 16.
  * Database chính `EduSuggest` được xác minh READ ONLY và bảo toàn tuyệt đối 100% (0 bản ghi thay đổi).
  * Chạy thành công chuỗi 4 Alembic migrations trên `EduSuggest_test`: đạt revision `d8a41f6c2b90`, đồng bộ 14 bảng (13 bảng nghiệp vụ + `alembic_version`) với đầy đủ PK, FK, Unique và Check constraints.
- **Thực thi Seed dữ liệu an toàn:**
  * Dry-run `--dry-run` hoàn tất thành công với rollback 100%, không để lại dữ liệu rác.
  * Seed thật với cờ `--confirm-seed-test-data --target-db EduSuggest_test`:
    - `VaiTro`: 4 bản ghi.
    - `DanhMuc`: 6 danh mục.
    - `NguoiDung`: 5 tài khoản demo theo persona.
    - `NhaCungCapKhoaHoc`: 1 bản ghi.
    - `ChuyenGia`: 1 bản ghi.
    - `KhoaHoc`: 13 khóa học (10 APPROVED+VISIBLE, 1 APPROVED+HIDDEN, 1 PENDING+VISIBLE, 1 REJECTED+HIDDEN).
    - `BaiHoc`: 16 bài học.
    - `TaiLieu`: 21 tài liệu (PDF, SLIDE, CODE, CHEATSHEET, DATASET).
    - `DangKyKhoaHoc`: 3 lượt đăng ký.
    - `LichSuHocTap`: 5 lượt bài học hoàn thành.
- **Kết quả Nghiệm thu 7 Kịch bản Recommendation (`tests/integration/test_recommendation_integration.py`):**
  * **Kịch bản 1 (Lọc trạng thái):** PASS. Chỉ các khóa APPROVED+VISIBLE được trả về; các khóa C11 (HIDDEN), C12 (PENDING), C13 (REJECTED) bị loại trừ 100%.
  * **Kịch bản 2 (Similar Courses):** PASS. Gợi ý khóa tương tự C1 (Vue 3 cơ bản) loại trừ chính C1. Cả C2 (Vue 3 Pinia, score=0.4134) và C3 (React UI/UX, score=0.5563) đều nằm trong Top 2, điểm vượt trội so với Mobile C7 (0.2427) và Data Science C8 (0.1893).
  * **Kịch bản 3 (Loại trừ khóa đã đăng ký):** PASS. User `learner_vue_specialist` đã học C1 thì C1 hoàn toàn không xuất hiện trong gợi ý; trả về `personalized=True`, `strategy="content_based"`.
  * **Kịch bản 4 (Gợi ý tài liệu ngữ cảnh):** PASS. User đăng ký C1 gọi tài liệu theo lesson 1.1 nhận về danh sách tài liệu hợp lệ, tài liệu bài 1.1 xếp đầu tiên.
  * **Kịch bản 5 (Cold-start):** PASS. User `learner_frontend_newbie` (0 enrollment) kích hoạt fallback `strategy="latest"`, `personalized=False`, reasonCodes `RECENT_COURSE`.
  * **Kịch bản 6 (User đa sở thích):** PASS. User `learner_fullstack_hybrid` (đã học C1 và C4) được gợi ý kết hợp đa dạng các chủ đề Frontend và Backend/Database.
  * **Kịch bản 7 (Enrollment Gate):** PASS. User chưa đăng ký C4 gọi gợi ý tài liệu C4 bị chặn ngay với HTTP 403 Forbidden; user đã đăng ký C1 gọi tài liệu C1 trả về HTTP 200 OK.
- **Tổng hợp Kiểm thử và Build:**
  * 9/9 Unit tests Recommendation: PASS.
  * 7/7 Integration tests Recommendation: PASS (Tổng cộng 16/16 tests PASS).
  * Python `compileall` và `pip check`: PASS (No broken requirements).
  * Ruff linter & formatter: PASS (0 errors, formatted cleanly).
  * Frontend Vite build (`npm.cmd run build`): PASS (1876 modules transformed, built in 1.43s).

## Giai đoạn 8.6 - Kiểm thử E2E Frontend và Trực quan hóa Khuyến nghị (2026-11-24)

**Trạng thái: COMPLETED.**

- **Môi trường thực thi E2E:**
  * Backend FastAPI (Uvicorn) chạy cổng `127.0.0.1:8000`, kết nối trực tiếp database kiểm thử `EduSuggest_test`.
  * Frontend Vue 3 + Vite dev server chạy cổng `127.0.0.1:5173`.
  * Chrome Headless chạy qua Chrome DevTools Protocol (CDP) cổng remote debugging `9222`.
  * Cơ chế Auth & Session: Lấy JWT access token thật từ Backend (`POST /api/auth/login`), inject an toàn vào `sessionStorage("edusuggest.accessToken")` và điều hướng Vue Router.
- **Khắc phục lỗi Frontend:**
  * `frontend/src/views/user/Recommendations.vue`: Khắc phục lỗi `isMaterialView.value` và `strategy.value` được unwrap thủ công trong template khiến biểu thức điều kiện trả về `undefined` khi hiển thị banner Cold-start.
  * `frontend/src/views/user/CourseDetail.vue`: Khắc phục thiếu import `CourseCard` (`import CourseCard from '@/components/user/CourseCard.vue'`), giúp phần "Khóa học tương tự" render đầy đủ danh sách card thay vì cảnh báo unhandled custom element.
- **Nghiệm thu 4 Luồng & 7 Kịch bản E2E Frontend:**
  * **Flow 1 (Cold-start User - learner_frontend_newbie):**
    - Dashboard: Hiển thị banner trạng thái *"Chưa có đủ lịch sử học tập để cá nhân hóa. Các khóa học dưới đây là gợi ý khám phá mới cập nhật."*, rỗng phần khóa học đang học, render 6 khóa học mới nhất.
    - Trang Gợi ý khóa học (`/recommendations/courses`): Hiển thị đầy đủ banner cold-start và 10 khóa học khám phá mới nhất.
    - An toàn hiển thị: 0 khóa học HIDDEN/PENDING/REJECTED xuất hiện trong DOM.
    - Ảnh chụp màn hình: `flow1_newbie_dashboard.png`, `flow1_newbie_recommendations.png`.
  * **Flow 2 (Vue Specialist - learner_vue_specialist):**
    - Dashboard: Khóa học đã học C1 (Vue 3 cơ bản) hiển thị tại mục "Khóa học đang học". Trong mục gợi ý, C1 được loại trừ hoàn toàn; các khóa học liên quan mật thiết gồm C2 (Vue 3 Pinia) và C3 (React UI/UX) được xếp hạng đầu.
    - Trang Gợi ý khóa học (`/recommendations/courses`): Render 9 khóa học gợi ý cá nhân hóa không chứa C1.
    - Chi tiết khóa học (`/courses/14`): Render chi tiết C1 cùng danh sách "Khóa học tương tự" (C3 React, C2 Vue 3 Pinia, C7 Flutter...).
    - Gợi ý tài liệu đã đăng ký (`/recommendations/materials?course_id=14&lesson_id=17`): Render thành công 5 tài liệu học tập theo ngữ cảnh bài 1.1.
    - Gợi ý tài liệu chưa đăng ký (`/recommendations/materials?course_id=17`): Hiển thị cảnh báo lỗi HTTP 403 Forbidden (*"Enroll in this course before requesting its materials."*), không làm crash trang.
    - Ảnh chụp màn hình: `flow2_vue_dashboard.png`, `flow2_vue_recommendations.png`, `flow2_vue_course_detail.png`, `flow2_materials_enrolled.png`, `flow2_materials_forbidden_403.png`.
  * **Flow 3 (Multi-Interest User - learner_fullstack_hybrid):**
    - Dashboard: Hiển thị 2 khóa học đã đăng ký gồm C1 (Vue 3) và C4 (FastAPI).
    - Danh sách gợi ý cá nhân hóa: Loại trừ hoàn toàn cả C1 và C4; xếp hạng ưu tiên các khóa học nâng cao tương ứng gồm C5 (FastAPI Microservices), C3 (React UI/UX), C2 (Vue 3 Pinia), C7 (Flutter), C8 (Pandas), C10 (Docker).
    - Ảnh chụp màn hình: `flow3_hybrid_dashboard.png`, `flow3_hybrid_recommendations.png`.
  * **Flow 4 (Responsive & Visual Layout - Mobile 375x667):**
    - Màn hình Home và Dashboard trên viewport 375x667: `scrollWidth === clientWidth` (375px), không có hiện tượng vỡ layout hay thanh cuộn ngang ngoài ý muốn (`hasHorizontalScroll = false`).
    - Tất cả 8 card khóa học trên Dashboard co giãn linh hoạt theo grid responsive.
    - Ảnh chụp màn hình: `flow4_mobile_home.png`, `flow4_mobile_dashboard.png`.
- **Giám sát Console & Network Browser:**
  * Console Warnings / Errors: 0 lỗi, 0 cảnh báo sau khi sửa import `CourseCard`.
  * Network Requests: 100% API nghiệp vụ phản hồi HTTP 200 OK; ngoại lệ duy nhất là HTTP 403 Forbidden có chủ đích tại kịch bản kiểm tra Enrollment Gate và được UI xử lý hiển thị banner an toàn.
  * Lọc hiển thị bảo mật: Toàn bộ 3 khóa học không hợp lệ (C11 - HIDDEN, C12 - PENDING, C13 - REJECTED) không xuất hiện ở bất kỳ màn hình nào.
- **Hồi quy kiểm thử & Build:**
  * Frontend Vite build (`npm.cmd run build`): PASS (1876 modules transformed, hoàn tất trong 1.18s).
  * Backend Pytest: 16/16 tests PASS (9 unit tests + 7 integration tests với `EduSuggest_test`).
  * Database chính `EduSuggest`: Bảo toàn nguyên trạng 100% (0 bản ghi thay đổi).

---

## Giai đoạn 9.2: Hoàn thiện chức năng phụ và tinh chỉnh giao diện (2026-11-24)

- **Mục tiêu:** Khắc phục các tồn đọng kỹ thuật và bổ sung các chức năng phụ trợ đã xác định trong báo cáo audit GĐ9.1.
- **Các hạng mục đã hoàn thành:**
  1. **Đổi mật khẩu người dùng (`UserProfile.vue`):**
     * Tích hợp form đổi mật khẩu với đầy đủ kiểm tra phía client: mật khẩu hiện tại, mật khẩu mới (8-128 ký tự, khác mật khẩu cũ), xác nhận mật khẩu khớp.
     * Thêm tính năng ẩn/hiện mật khẩu (Lucide `Eye`/`EyeOff`), trạng thái loading (`Submitting...`), thông báo lỗi inline và Toast thông báo thành công.
     * Bổ sung hàm `changePassword(currentPassword, newPassword)` trong `frontend/src/service/authService.js` gọi `PUT /api/users/change-password`.
     * Giữ nguyên form cập nhật thông tin cá nhân hiện có.
  2. **Thống kê Admin Analytics (`AdminAnalytics.vue` & API):**
     * Backend: Thêm Pydantic schema `AdminAnalyticsSummaryResponse` tại `backend/schemas/workflow.py`.
     * Backend: Triển khai hàm truy vấn tổng hợp `get_admin_analytics_summary(db)` tại `workflow_repository.py` và `workflow_service.py` (tính `total_users`, `total_courses`, `total_lessons`, `total_enrollments`, `completed_enrollments`, `completion_rate`).
     * Backend: Khai báo endpoint `GET /api/admin/analytics/summary` tại `backend/api/workflows.py` được bảo vệ bằng quyền `require_roles("ADMIN")`.
     * Frontend: Tái thiết kế màn hình `AdminAnalytics.vue` kết nối API thật, hiển thị 4 stat cards chính, bảng chi tiết tiến độ đào tạo, thanh progress bar, trạng thái loading skeleton, banner lỗi có nút "Thử lại", và empty state.
  3. **Thông báo hoạt động học tập (`UserHeader.vue`):**
     * Kết nối danh sách thông báo chuông với API lịch sử học tập thực tế qua `fetchLearningHistory()` từ `userApiService.js`.
     * Hiển thị tối đa 5 hoạt động gần nhất kèm tên khóa học, tên bài học và mốc thời gian định dạng tiếng Việt.
     * Điều hướng trực tiếp đến khóa học tương ứng hoặc link "Xem tất cả" tới `/learning-history`.
     * Trạng thái chưa đăng nhập hiển thị lời nhắc kèm link đăng nhập; trạng thái không có hoạt động hiển thị thông báo rõ ràng; xử lý lỗi nhẹ nhàng không làm crash header.
  4. **Khắc phục cảnh báo Ruff Linter:**
     * Sắp xếp lại thứ tự imports bảng chữ cái trong `backend/api/workflows.py`, khắc phục dứt điểm cảnh báo Ruff `I001`.
     * Toàn bộ backend đạt trạng thái kiểm tra clean: 0 lỗi lint trên toàn bộ codebase (`ruff check .` -> All checks passed!).
  5. **Bổ sung Unit & Integration Test:**
     * Thêm file `backend/tests/test_admin_analytics.py` kiểm thử tính toán tỷ lệ hoàn thành, trường hợp 0 lượt đăng ký, xác thực phân quyền ADMIN (200 OK) và từ chối truy cập không có token (401 Unauthorized).
- **Kết quả kiểm thử & xác minh:**
  * **Backend Pytest:** 20/20 tests PASS (9 content recommendation + 7 recommendation integration + 4 admin analytics).
  * **Frontend Build:** `npm.cmd run build` PASS (1876 modules transformed, 1.22s, 0 errors).
  * **Bảo vệ Database:** Cả 2 database `EduSuggest` và `EduSuggest_test` được bảo toàn nguyên vẹn cấu trúc và dữ liệu. Không chạy bất kỳ migration hay seed mới nào.


## GĐ3.8.1 – Final Blocker Resolution (2026-11-26)

- **Kết luận nghiệm thu: NO-GO / chờ phê duyệt.** Không bật Production.
- **BLOCKER-01 Worker Launcher: PASS trên test/staging scope.** Đã thêm standalone launcher + PowerShell start/stop/watch; xác minh DB đích `EduSuggest_phase3_test`, flags, logging và graceful shutdown. Real worker process kiểm tra submit → durable queue → assignment → notification, chạy đồng thời hai worker, stop/restart; fixture đã cleanup.
- **BLOCKER-02 Tài liệu riêng tư: BLOCKED.** Hiện chưa có private binary storage trong EduSuggest; `TaiLieu.duongDanTep` là URL và URL ngoài không thể thu hồi bởi backend. Cần duyệt kiến trúc lưu trữ riêng tư và authorization từng request trước khi triển khai.
- **BLOCKER-03 Browser E2E: BLOCKED / NOT RUN.** Chrome/Edge automation không tạo được browser session; không có screenshot, console E2E hoặc xác minh responsive. Hướng dẫn manual: `docs/EDUSUGGEST_GD381_MANUAL_BROWSER_TEST_GUIDE.md`.
- **Kiểm thử:** backend full suite `213 passed`; workflow suite khi ba flags bật `32 passed`; `py_compile` PASS; `npm.cmd run build` PASS (1,896 modules). Staging API smoke trả `/`, `/api/health`, `/docs`, `/openapi.json` 200; protected `/api/auth/me` và recommendation API không token trả 401. Cổng 8001/5174 đã dừng.
- **Dữ liệu:** mọi ghi thử nghiệm có guard `current_database() == EduSuggest_phase3_test`; xác nhận fixture users/courses/categories/specialties còn lại đều 0. Không migration, không sửa `.env`, không ghi Production; giữ revision baseline `c3d4e5f6a7b8`.
- **Audit:** ACC-11, JWT revocation, SEC-02 và recommendation regression PASS theo test suite. ACC-15 PASS theo source/workflow coverage nhưng không có test riêng mang mã ACC-15. Manual assignment khi queue đang PROCESSING còn PARTIAL do thiếu race test trực tiếp. Chi tiết tại `EDUSUGGEST_PHASE3_FINAL_BLOCKER_RESOLUTION_REPORT.md`.
- **Rủi ro:** launcher chính đã sửa unwrap `SecretStr`; có hai entrypoint worker cần hợp nhất trước vận hành lâu dài. Abrupt process kill chưa được thực hiện trực tiếp; stale lease/fencing recovery được test trong workflow suite.

## GĐ3.8.2 – Private File Security & Final Acceptance (2026-11-26)

- **Kết luận: NO-GO / chờ phê duyệt.** Không bật Production; Browser E2E vẫn BLOCKED.
- **Private Local Storage: IMPLEMENTED / PASS trong integration scope.** File managed nằm ngoài static tại `backend/private_storage/<current_database>/materials`; reference server-generated `private://materials/<uuid>` được lưu trong `TaiLieu.duongDanTep` nhưng API chỉ trả endpoint bảo vệ. Chưa cần migration; URL HTTP(S) legacy được giữ nguyên và không được tuyên bố có thể thu hồi.
- **API bảo vệ:** thêm `POST /api/provider/materials/{material_id}/file` và `GET /api/materials/{material_id}/file`. Mỗi request kiểm JWT/account state, provider ownership, expert assignment + vòng + trạng thái + hạn + current eligibility, hoặc USER visibility/enrollment. Response dùng private/no-store, nosniff và không lộ filesystem path.
- **Validation/lifecycle:** allowlist file, 25 MB, filename/path traversal, MIME, magic/OOXML, executable/spoof/empty; atomic local write. Object mới được cleanup khi validation/DB transaction lỗi; object managed cũ xóa sau commit. Abrupt kill giữa file-write/commit vẫn là rủi ro reconciliation.
- **Frontend:** PROVIDER upload/view/download; EXPERT review document; USER material/learning/course document đều dùng Axios/JWT blob flow, không token query string và object URL được revoke. Có loading/error/access-denied; không redesign.
- **Concurrency/ACC-15:** race PostgreSQL nhiều connection giữa manual assignment và queue `PROCESSING` PASS, không duplicate/lost job/deadlock; fencing giữ nguyên. Advisory lock/recheck được bổ sung cho eligibility write paths và expert protected writes.
- **Worker:** chuẩn hóa `backend/scripts/run_assignment_worker.py` làm entrypoint chính; wrapper `backend/run_assignment_worker.py` giữ tương thích. Staging start/stop scripts có DB/port/PID/start-time guard và fixture cleanup.
- **Kiểm thử:** full Backend cuối cùng **216 passed**; workflow + file-security flags bật cuối cùng **34 passed**; recommendation **9 passed**; target private/concurrency/worker **9 passed**; course/material assignment file-security **2 passed**; compileall PASS; target Ruff private modules PASS; Frontend build PASS (**1,897 modules**). PostgreSQL mất listener tạm thời rồi tự phục hồi; không có thao tác khởi động/chỉnh dịch vụ.
- **Staging smoke:** Backend `/`, `/api/health`, `/docs` 200; Frontend 200; worker graceful stop; fixture/process manifests bị xóa, ports 8001/5174 free, `g382_browser_%` còn 0. Production chỉ query trong transaction READ ONLY; cả Production/test revision `c3d4e5f6a7b8`; ba runtime flags trở về False.
- **Browser:** không lặp Chrome/Edge vì không có điều kiện mới. Hướng dẫn và scripts tại `docs/EDUSUGGEST_GD382_MANUAL_BROWSER_ACCEPTANCE.md`; chưa có screenshot/Console/responsive evidence nên **BLOCKED / NOT RUN**.
- Báo cáo chi tiết: `EDUSUGGEST_PHASE3_PRIVATE_FILE_SECURITY_ACCEPTANCE_REPORT.md`.

## GĐ3.8.3 – Final Browser Acceptance Preparation (2026-11-26)

- **Trạng thái: IN PROGRESS / Production NO-GO.** Staging được giữ hoạt động tại Frontend `127.0.0.1:5174`, Backend `127.0.0.1:8001`, DB `EduSuggest_phase3_test` và independent worker. Browser manual acceptance chưa có kết quả.
- **Môi trường:** trước start không có listener 8000/8001/5173/5174, Node/Python/worker task process hoặc manifest cũ. Vite cache tồn tại nhưng không bị lock; start không có EPERM. Runtime module xác nhận API base `http://127.0.0.1:8001/api`; DB/revision xác nhận `EduSuggest_phase3_test` / `c3d4e5f6a7b8`.
- **Fixtures:** 5 accounts (ADMIN, PROVIDER, verified EXPERT, unverified EXPERT, USER), 2 expert profiles, category/specialty, 3 courses, 4 materials, 2 assignments, notifications và 2 managed private PDFs. USER đã enroll learner course; verified EXPERT có 2 task riêng cho accept/decision và decline.
- **Fixture fix:** email `@test.local` làm login serialize trả 500 do `EmailStr`; đổi riêng fixture sang `@test.example.com`. Sau restart/cleanup an toàn, login + `/auth/me` PASS thực tế cho 5/5 account.
- **Abrupt kill:** bổ sung OS-process test. Worker đầu bị kill sau khi claim; recovery worker reclaim stale lease, hoàn tất đúng 1 assignment/notification; lease generation tăng và stale context bị `FENCED_OUT`. Test PASS.
- **Regression cuối:** full Backend **217 passed**; workflow + file security + crash recovery **35 passed**; recommendation **9 passed**; Frontend build PASS (**1,897 modules**).
- **Private HTTP smoke:** no-token 401; ADMIN/owner PROVIDER 200; EXPERT trước accept 403; enrolled USER đọc public managed file 200 và pending review file 403. Revoke/account-lock matrix tiếp tục PASS trong automated suite.
- **Browser:** automation BLOCKED vì không có Playwright/browser runtime/Firefox và không có điều kiện mới cho Chrome/Edge. Manual acceptance chia 5 batch; ADMIN/EXPERT/PROVIDER/USER/responsive hiện **NOT RUN**. Báo cáo: `EDUSUGGEST_PHASE3_BROWSER_ACCEPTANCE_REPORT.md`.
- **Giữ staging:** không chạy stop/cleanup cho tới khi người dùng xác nhận hoàn tất. Không sửa `.env`, migration/schema, Recommendation algorithm, Production data hoặc Git; không bật Production flags.
