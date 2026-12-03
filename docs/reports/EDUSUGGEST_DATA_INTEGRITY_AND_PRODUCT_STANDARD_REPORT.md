# EDUSUGGEST — BÁO CÁO CHẤT LƯỢNG DỮ LIỆU, ĐỒNG BỘ HỆ THỐNG & CHUẨN SẢN PHẨM THƯƠNG MẠI (GĐ6.5L)

- **Ngày hoàn tất:** 2026-11-27
- **Hệ thống chính thức:** Frontend `http://127.0.0.1:5173/` · Backend `http://127.0.0.1:8000/api` · Database `EduSuggest` (`a7b8c9d0e1f2`, `36` bảng) · `PAYMENT_MODE=SANDBOX` · `RECOMMENDATION_ENGINE_VERSION=v2`
- **Sao lưu & khôi phục (Đã kiểm chứng khôi phục thực tế trên DB cô lập):**
  - Bản sao lưu mới nhất sau GĐ6.5L.1 (`D:\đồ án\EduSuggest\backups\phase65l1-final-20261127\`):
    - `EduSuggest_post_g65l1.dump` (`270,549 bytes`, SHA-256 `8396614657BDF853522B6EAE5288672C444A10A6C546C8CB9A84695FB2334769`, dump qua Docker `pg` `postgres:16`).
    - `media_and_private_storage.zip` (`463,585 bytes`, SHA-256 `E5E762703A1CE04F8DE94D0D46798950D247A5A029055A005FC33EBC7CE4E359`).
    - **Kiểm chứng khôi phục thực tế (`pg_restore` vào DB cô lập `edusuggest_restore_verify_tmp`, sau đó xóa DB tạm):** **PASS** — khớp tuyệt đối `a7b8c9d0e1f2`, `36` bảng, `120` khóa học, `421` bài học, `243` tài liệu, `154` đăng ký, `13` đơn hàng, `13` thanh toán (không tác động DB chính thức `EduSuggest`).
  - Backup JSON trước cập nhật tên hiển thị GĐ6.5L: `backups/phase65l-pre-audit-20261127/nguoidung_display_name_backup.json`.
  - Backup source thanh toán trước chỉnh sửa GĐ6.5K/GĐ6.5M: `D:\đồ án\EduSuggest_Cleanup_Archive_20261127\g65k-payment-backup\` & `g65m-pm-backup\`.

---

## 1. Kết quả kiểm toán toàn bộ 36 bảng trong `EduSuggest`

| Nhóm bảng | Bản ghi | Tình trạng chất lượng & tính toàn vẹn |
| :--- | :---: | :--- |
| `KhoaHoc` | `120` (`100` công khai) | `0` thiếu mô tả (`<40` ký tự), `0` thiếu ảnh bìa, `0` thiếu trình độ, `0` thiếu thời lượng, `0` thiếu giá, `0` thiếu danh mục/nhà cung cấp, `0` khóa học không có bài học |
| `BaiHoc` | `421` | `0` thiếu tiêu đề, `0` nội dung sơ sài (`<40` ký tự), `0` thiếu thời lượng (`65` bài có video, `356` bài đọc/thực hành có nội dung văn bản đầy đủ) |
| `TaiLieu` | `243` | `0` thiếu tệp/đường dẫn, `0` thiếu loại tài liệu, `0` tệp mất trên ổ đĩa; `1` bản nháp ẩn (`#132`) giữ nguyên trạng thái ẩn, không công khai |
| `DanhMuc` / `ChuyenMon` / `ChuyenMonDanhMuc` | `24` / `30` / `81` | `24/24` danh mục có mô tả hợp lệ, phủ `100%` chuyên môn cho phân công tự động |
| `NguoiDung` / `NhaCungCapKhoaHoc` / `ChuyenGia` | `79` / `8` / `21` | Đã chuẩn hóa 2 tên hiển thị chứa chữ `"Demo"` (`#28` sở hữu 17 khóa học → `"Nhóm Giảng Viên Kỹ Thuật EduSuggest"`; `#33` → `"Chuyên Gia Kiểm Duyệt Nội Dung"`), giữ nguyên username/FK và không bịa đặt danh tính cá nhân |
| `DangKyKhoaHoc` / `LichSuHocTap` | `153` / `304` | `150 LEGACY ACTIVE`, `2 SANDBOX_PURCHASE ACTIVE`, `1 FREE ACTIVE`; bảo toàn 100% tiến độ và quyền học |
| `DonHang` / `ThanhToan` / `PhuongThucThanhToan` / `SuKienThanhToan` | `10` / `10` / `1` / `17` | Bảo toàn 100% bằng chứng tài chính & giao dịch VNPAY Sandbox thật |

### Phân loại dữ liệu nghiên cứu, tác động thống kê & đề xuất chờ phê duyệt (Snapshot `docs/evaluation/official_dataset_v2_research_provenance_snapshot.json`)
- **Định lượng tác động chính xác trong `EduSuggest`:**
  - Học viên: `50` tài khoản vai trò `USER` = **`26` tài khoản nghiên cứu (`official_learner_01..26`)** + **`24` tài khoản khác**.
  - Đăng ký khóa học (`154` tổng): **`150 LEGACY`** (`78` thuộc `official_learner_*`, `72` thuộc tài khoản khác) + **`4` giao dịch/đăng ký mới** (`3 SANDBOX_PURCHASE`, `1 FREE`). **Đã tách 100% `LEGACY` khỏi doanh thu thương mại** trên `AdminCommerceView` và `ProviderSalesView` (`0` đơn hàng từ `official_learner_*`).
  - Lịch sử học tập (`308` tổng): `103` thuộc `official_learner_*`, `205` thuộc tài khoản khác. Đánh giá chuyên gia (`20` tổng): **`0`** từ `official_expert_*`.
  - Chuyên gia đủ điều kiện phân công (`VERIFIED`): hiện có **`13`** chuyên gia `VERIFIED` đều thuộc `official_expert_01..13` (phủ `24/24` danh mục); số chuyên gia `VERIFIED` ngoài nhóm nghiên cứu hiện là **`0`**. Vì vậy **không thể tắt/loại ngay `official_expert_01..13` khỏi Automatic Assignment khi chưa xác minh ít nhất 1 nhóm chuyên gia thực tế thay thế** (nếu tắt ngay sẽ làm rỗng 100% năng lực phân công).
- **Quyết định nghiệp vụ/schema đề xuất chờ phê duyệt (chưa tạo migration):**
  1. Bổ sung cột cờ `laTaiKhoanNghienCuu` (boolean, default `false`) trên `NguoiDung` trong một migration được phê duyệt riêng để loại trừ tự động nhóm `official_learner_01..26` khỏi KPI vận hành (Tổng học viên, Lượt đăng ký, Khóa học phổ biến) trong khi vẫn bảo toàn 100% snapshot đánh giá Recommendation.
  2. Tuyển/xác minh tài khoản chuyên gia thực tế phủ đủ danh mục trước khi ngừng phân công vào `official_expert_01..13`.
- **Phân tích chênh lệch thời lượng 92 khóa học:**
  - `120` khóa học: `28` khớp tuyệt đối (`KhoaHoc.thoiLuong == SUM(BaiHoc.thoiLuong)`), `92` có `KhoaHoc.thoiLuong > SUM(BaiHoc.thoiLuong)` (trung bình `562.2` phút tổng thời lượng dự kiến khóa học vs `223.3` phút tổng thời lượng bài giảng lõi; **`0`** khóa có thời lượng nhỏ hơn tổng bài học).
  - Kết luận: `KhoaHoc.thoiLuong` phản ánh tổng thời lượng học dự kiến (gồm bài giảng + tự học/thực hành), trong khi `BaiHoc.thoiLuong` là thời lượng từng bài giảng lõi — giữ nguyên dữ liệu gốc Official Dataset V2, không ghi đè hàng loạt tùy tiện.

---

## 2. Kết quả đồng bộ giao diện, Việt hóa & loại bỏ văn bản kỹ thuật/AI

Đã rà soát toàn bộ template Vue trên cả 4 vai trò và làm sạch triệt để **25 file Vue** (đã đối soát lại chính xác):
- **USER (10 file):** `CartView.vue`, `CourseDetail.vue`, `OrderDetailView.vue`, `ProviderApplication.vue`, `CheckoutView.vue`, `PaymentResultView.vue`, `SavedPaymentMethodsView.vue`, `UserFooter.vue`, `UserHeader.vue`, `UserDashboard.vue`.
- **PROVIDER (6 file):** `ProviderCourseDetail.vue`, `ProviderCourseList.vue`, `ProviderProfile.vue`, `ProviderReviewDetail.vue`, `ProviderReviewList.vue`, `ProviderAssetManager.vue`.
- **ADMIN (5 file):** `AdminDashboard.vue`, `AdminProviderApplications.vue`, `AdminReviewerAssignment.vue`, `AdminAccountabilityView.vue`, `AdminCommerceView.vue`.
- **EXPERT (4 file):** `ReviewerAssignmentsView.vue`, `ReviewerAccountabilityView.vue`, `ReviewerDashboard.vue`, `ReviewerAssignmentDetailView.vue`.
- **Quy chuẩn dài hạn ([AGENTS.md](../../AGENTS.md)):** Đã xác minh lưu đầy đủ 6 nguyên tắc bắt buộc (tiếng Việt thống nhất, không dữ liệu giả trong vận hành, không văn bản AI dư thừa, đồng bộ DB–API–UI, phát triển như sản phẩm thương mại thực tế, áp dụng Design Skills).
- **Recommendation Engine `v2` (GĐ6.3E):** Xác minh đang chạy live trên `http://127.0.0.1:8000` (`GET /api/recommendations/courses?limit=5` → `200 OK`, `136.3 ms`, không thay đổi thuật toán).

---

## 3. Kiểm chứng thực tế sau triển khai (Cập nhật GĐ6.5L.1)

| Hạng mục | Kết quả | Chi tiết |
| :--- | :---: | :--- |
| **Frontend Vite Production Build** | **PASS** | `1,915 modules`, `1.73s`, `0` lỗi |
| **Targeted Backend Security Tests (Tokenization)** | **PASS** | `tests/test_phase65h1_vnpay_tokenization.py`: `2/2 PASS` (`4.73s`) |
| **Full Vue Router Playwright Audit (4 vai trò + Khách)** | **70/70 PASS** | Đã quét **32 tuyến hoạt động** (`5` Khách, `10` USER, `8` ADMIN, `5` PROVIDER, `4` EXPERT) ở `1440px` & `320px` + kiểm chứng đủ 5 viewport (`320/375/768/1024/1440px`) cho `UserHeader.vue` (`/cart`, `/account/payment-methods`): **`0px` overflow trên toàn bộ 70 lượt**, **`0` JS errors**, **`0` HTTP 500s**, **`0` chuỗi tiếng Anh/kỹ thuật bị cấm** sau render |
| **Khắc phục tràn viền `320px` & tinh gọn thanh toán** | **PASS** | Đã sửa dứt điểm `22px` overflow trên `UserHeader.vue` (`hidden min-[360px]:flex` cho nút Yêu thích vốn đã nằm trong menu di động, giữ nguyên 100% từ `360px` đến desktop), sửa `303px` overflow tại `UserDashboard.vue` (`min-w-0`), xóa toàn bộ banner cam/nhãn `"Thử nghiệm"`/`"VNPay Sandbox"`/`"OTP"` dư thừa trên `SavedPaymentMethodsView.vue`, `CheckoutView.vue` & `AdminDashboard.vue` |
| **Các luồng thanh toán đã nghiệm thu live** | **PASS** | Gỡ liên kết thẻ `ACTIVE` (`#2`) & thẻ mã `84` (`#1`) trực tiếp server-side qua TLS tới `sandbox.vnpaytest.vn` (không còn trang trắng `remove-token.html`), màn hình thanh toán thành công đơn `#7` → **"Bắt đầu học ngay"** (`/learning/190`), hủy thanh toán → `/cart` giữ nguyên phiên |
| **Chưa nghiệm thu tự động (cần thao tác người dùng)** | **Ghi nhận rõ** | Thao tác nhập thẻ test NCB & OTP trực tiếp trên cổng VNPAY cho các luồng `token_create` (thêm thẻ mới), `token_pay` (thanh toán nhanh) và bấm Hủy trực tiếp trên cổng VNPAY |

---

## 4. Cập nhật GĐ6.6 — Hoàn thiện Nghiệp vụ Quản trị, Hồ sơ Chuyên gia, Hàng đợi & Hiển thị Khóa học (2026-11-27)

- **Phạm vi thực hiện trên hệ thống chính thức (`5173`/`8000`/`EduSuggest`):** Không tạo migration mới (`NguoiDung.email` và `soDienThoai` đã cho phép `NULL` trong schema hiện hành), không sửa `.env`, không tạo chuyên gia giả, không ép phân công thủ công. Sao lưu mã nguồn trước chỉnh sửa tại `D:\đồ án\EduSuggest_Cleanup_Archive_20261127\g66-admin-expert-backup\`.
- **Thay đổi đã triển khai:**
  1. **Xóa luồng nâng cấp Học viên → Chuyên gia:** Gỡ bỏ nút/modal `"Cấp chuyên gia"` trong `AdminManagementView.vue`, vô hiệu hóa `POST /api/admin/users/{user_id}/expert-role` (`410 Gone`) và `workflow_service.grant_expert_role`.
  2. **Tạo tài khoản chuyên gia 3 trường & luồng tự hoàn thiện hồ sơ:** Form Tạo chuyên gia chỉ còn **Họ và tên**, **Tên đăng nhập**, **Mật khẩu tạm thời** (tùy chọn tự sinh, băm Argon2id, `batBuocDoiMatKhau=True`, `trangThaiHoSo=DRAFT`, `email=None`, `soDienThoai=None`). `UserResponse.email` hỗ trợ `None` an toàn khi đăng nhập lần đầu. Chuyên gia sau khi đổi mật khẩu tự cập nhật họ tên, email, SĐT, chuyên môn chính/phụ từ DB, số năm kinh nghiệm, tiểu sử tại `ReviewerProfile.vue` (`PUT /api/expert/profile`) và gửi Admin xác minh; thay đổi chuyên môn khi đang `VERIFIED` tự động yêu cầu xác minh lại.
  3. **Việt hóa 100% Hàng đợi phân công & làm giàu tóm tắt/chi tiết khóa học:** Chuẩn hóa tiếng Việt đầy đủ trên `AdminReviewMonitor.vue` và `AdminReviewerAssignment.vue`; bổ sung `GET /api/admin/courses/{course_id}` và làm giàu `GET /api/admin/courses` + `GET /api/admin/assignments/queue`; nâng cấp `AdminManagementView.vue` (mục Khóa học), `AdminVisibility.vue` và `AdminContentDetail.vue` với tóm tắt đầy đủ, bộ lọc `Đang công khai` / `Đã ẩn`, hộp thoại xác nhận ẩn/hiện và làm mới cache gợi ý (`invalidate_recommendation_cache()`) khi đổi trạng thái hiển thị. Xác nhận Nhà cung cấp không có API tự mở lại khóa bị Admin ẩn.

### Kiểm toán trung thực 9 khóa học `PENDING` chưa được phân công tự động trong `EduSuggest`

| Mã | Tên khóa học | Danh mục | Vòng duyệt | Hàng đợi (`HangDoiPhanCong`) | Phân công (`PhanCongKiemDuyet`) | Chuyên gia `VERIFIED` khớp | Nguyên nhân gốc rễ |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `#28` | Lập trình Hệ thống với Rust và WebAssembly (Bản nháp chờ kiểm duyệt) | Web Backend (`#5`) | `0` | `0` | `0` | `7` (`official_expert_*`) | Nạp trực tiếp trạng thái `PENDING` (vòng `0`) trước khi bật hàng đợi tự động, chưa từng enqueue |
| `#31` | Kiểm thử API thực chiến với Postman | Kiểm thử phần mềm & QA (`#11`) | `0` | `0` | `0` | `3` (`official_expert_*`) | Nạp trực tiếp trạng thái `PENDING` (vòng `0`) trước khi bật hàng đợi tự động, chưa từng enqueue |
| `#128` | Git và kỹ năng làm việc với mã nguồn | Lập trình căn bản (`#28`) | `1` | `0` | `0` | `5` (`official_expert_*`) | Nạp trực tiếp từ dataset ở trạng thái `PENDING`, chưa phát lệnh vào `HangDoiPhanCong` |
| `#135` | Xây dựng SaaS Fullstack từ thiết kế đến vận hành | Fullstack Development (`#29`) | `1` | `0` | `0` | `7` (`official_expert_*`) | Nạp trực tiếp từ dataset ở trạng thái `PENDING`, chưa phát lệnh vào `HangDoiPhanCong` |
| `#147` | Tauri và Rust cho Desktop nhẹ, an toàn | Lập trình Desktop (`#31`) | `1` | `0` | `0` | `3` (`official_expert_*`) | Nạp trực tiếp từ dataset ở trạng thái `PENDING`, chưa phát lệnh vào `HangDoiPhanCong` |
| `#171` | Vận hành ứng dụng Generative AI an toàn | Generative AI & NLP (`#35`) | `1` | `0` | `0` | `4` (`official_expert_*`) | Nạp trực tiếp từ dataset ở trạng thái `PENDING`, chưa phát lệnh vào `HangDoiPhanCong` |
| `#183` | Giám sát và xử lý sự cố mạng | Mạng máy tính (`#37`) | `1` | `0` | `0` | `3` (`official_expert_*`) | Nạp trực tiếp từ dataset ở trạng thái `PENDING`, chưa phát lệnh vào `HangDoiPhanCong` |
| `#194` | Luyện tư duy giải thuật và phân tích Big-O | Cấu trúc dữ liệu & Giải thuật (`#39`) | `1` | `0` | `0` | `4` (`official_expert_*`) | Nạp trực tiếp từ dataset ở trạng thái `PENDING`, chưa phát lệnh vào `HangDoiPhanCong` |
| `#205` | Thiết kế giao diện Web dễ tiếp cận | Thiết kế UI/UX (`#41`) | `1` | `0` | `0` | `2` (`official_expert_*`) | Nạp trực tiếp từ dataset ở trạng thái `PENDING`, chưa phát lệnh vào `HangDoiPhanCong` |

- **Kết quả kiểm chứng GĐ6.6:** Vite Production Build **PASS** (`1,915 modules`, `1.84s`), Targeted Backend API Test trên `EduSuggest_phase4_test` **PASS**, Playwright E2E trên `http://127.0.0.1:5173/` **`11/11 PASS`** (`0px` overflow tại `1440px` & `375px`, `0` JS errors, `0` HTTP 500s).

### Bổ sung GĐ6.6.1 — Kết quả điều tra khôi phục hàng đợi (2026-11-27)

- **Kết luận:** **`BLOCKED`** đối với việc khôi phục queue Production và chạy worker. Phiên kiểm tra read-only xác nhận đúng DB `EduSuggest`, revision `a7b8c9d0e1f2`, `HangDoiPhanCong = 0`, `PhanCongKiemDuyet = 0`; không có request ghi nào được gửi.
- **Tính hợp lệ của 9 khóa:** Tất cả đều `PENDING/HIDDEN`, có nhà cung cấp, danh mục và bài học hợp lệ. `#28/#31` ở vòng `0` và không có bằng chứng gửi duyệt. Bảy khóa vòng `1` có cùng timestamp tạo/cập nhật `2026-11-26 11:06:05.430309`, không có queue/assignment/review, nên số vòng không đủ để suy diễn một lần submit hợp lệ. Không dùng `bootstrap_legacy_pending_course()` để tạo lịch sử giả trên Production.
- **Candidate pool:** Không có cột/cờ nghiên cứu trong schema. `official_expert_01..13` là 13 tài khoản nghiên cứu và cũng là toàn bộ hồ sơ `VERIFIED` có chuyên môn; mọi hồ sơ chuyên gia khác đều `DRAFT`, `0` chuyên môn. Repository chọn ứng viên chưa có ràng buộc loại trừ tài khoản nghiên cứu. Hardcode prefix username không phải cơ chế vận hành an toàn. Cần phê duyệt thiết kế nhận diện tài khoản nghiên cứu (có thể cần migration) và tuyển/xác minh chuyên gia thật trước khi cho worker xử lý Production.
- **Sửa hiển thị, không sửa nghiệp vụ:** `CourseResponse` và `list_admin_courses_enriched()` bổ sung `soVongKiemDuyetHienTai`, `trangThaiHangDoi`, `ngayTaoHangDoi`, `thoiDiemChayTiepTheoHangDoi`; lý do vòng `0` và vòng `>=1` được phân biệt trung thực. `AdminReviewMonitor.vue` gọi song song queue + danh sách khóa học, tách khu vực “Nội dung chờ duyệt nhưng chưa có lệnh phân công”, hiển thị ảnh/nhà cung cấp/danh mục/thời điểm gửi/trạng thái/lý do/lần xử lý tiếp theo/chuyên gia/chi tiết và không cho retry khi job chưa tồn tại.
- **Ngăn tái diễn ở luồng chuẩn:** `submit_provider_course()` đã enqueue atomically trong cùng transaction và `enqueue_assignment_job()` dùng khóa chống trùng theo target + review round. Chạy lại `test_phase33_durable_queue_lifecycle_security.py` trên DB bảo vệ `EduSuggest_phase3_test`: **`3/3 PASS`**; Python compile/import **PASS**; Vite Build **PASS** (`1,915 modules`, `1.45s`); API projection read-only cho 9 khóa **PASS**. Browser E2E **NOT RUN** vì `5173/8000` đang dừng. Assignment worker **NOT RUNNING** và được giữ dừng theo blocker.
- **File cập nhật:** `backend/schemas/workflow.py`, `backend/service/workflow_service.py`, `frontend/src/service/adminPhase3ApiService.js`, `frontend/src/views/admin/AdminReviewMonitor.vue`, `DEVELOPMENT_STATUS.md`, tài liệu hiện tại này. Không tạo report mới, không migration, không sửa `.env`, không thao tác Git và không thay đổi dữ liệu Production.
