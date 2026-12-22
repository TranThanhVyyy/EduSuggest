# EDUSUGGEST-UTE — BÁO CÁO NGHIỆM THU TỔNG HỢP GĐ7.8 (PROVIDER, EXPERT & ADMIN)

**Ngày hoàn thành:** 2026-12-11  
**Môi trường chính thức:** `D:\đồ án\EduSuggest` · Frontend `http://localhost:5173` · Backend `http://127.0.0.1:8000` · PostgreSQL `EduSuggest`  
**Schema thực tế:** Alembic single head `a3b4c5d6e7f8` · **48 bảng** (`0` migration mới, `0` thao tác Git, `0` chỉnh sửa `.env`, `0` dữ liệu giả)

---

## 1. Hiện trạng trước triển khai & Phạm vi kiểm toán

- **Tổng số màn hình kiểm toán trực tiếp trên trình duyệt:** **38 màn hình hoạt động** của 3 Actor (`12` PROVIDER, `9` EXPERT, `17` ADMIN) cùng toàn bộ 48 bảng PostgreSQL.
- **Phạm vi USER đã chốt:** Bảo toàn 100% giao diện & chức năng Học viên (Trang chủ, Header, Dashboard, Khóa học, Tài liệu, Yêu thích, Giỏ hàng, Gợi ý, Học tập video/quiz, Đánh giá/Chia sẻ, Login/Register).
- **Sao lưu tiền xử lý:** `D:\đồ án\backups\assignment_recovery_20261211_140728\EduSuggest_pre_recovery_20261211_140728.dump` (`374,043 bytes`, `SHA-256: 4C8448B1E08E60B98138134071F1846AEB879A9C3C6DD7CC16102B942CBBE6D5`), đã kiểm chứng restore thành công sang `edusuggest_assign_rehearsal`.

---

## 2. Tổng hợp lỗi P0, P1, P2 đã phát hiện và khắc phục

### Lỗi P0 (Đã xử lý triệt để 100%)
1. **Hàng đợi phân công kiểm duyệt & Assignment Worker dừng (`EduSuggest`):**
   - `9` khóa học `PENDING` không có lệnh trong `HangDoiPhanCong` (`7` Nhóm A vòng 1 `#128, #135, #147, #171, #183, #194, #205` và `2` Nhóm B vòng 0 legacy `#28, #31`); Backend chưa bật cờ runtime `AUTO_ASSIGNMENT_WORKFLOW_ENABLED=True`; `prod-assignment-worker-01` chưa chạy.
   - **Đã xử lý:** Bọc rollback nguyên tử trong `submit_provider_course` & `submit_provider_material` (`workflow_service.py`), khôi phục `7/7` khóa Nhóm A vào `HangDoiPhanCong`, khởi động `prod-assignment-worker-01` (đã tự động phân công `7/7` cho `7` chuyên gia `VERIFIED`, điểm phù hợp `93.0–100.0`), chuyển `2/2` khóa Nhóm B sang `NEEDS_REVISION` kèm `ThongBao` cho Nhà phát triển khóa học.
2. **HTTP 404 trên Dashboard Nhà phát triển khóa học (`/provider/dashboard`):**
   - `ProviderDashboard.vue` gọi sai endpoint `/api/provider/sales/overview` → đã sửa sang `/api/provider/sales/summary` và ánh xạ đúng trường `doanhThuThuanLive`, `doanhThuThuanSandbox`, `tongLuotBan`.
3. **HTTP 404 trên Dashboard Quản trị viên (`/admin/dashboard`):**
   - `AdminDashboard.vue` gọi sai endpoint `/api/admin/assignment-queue` → đã sửa sang `/api/admin/assignments/queue/health` lấy số liệu thực tế toàn hàng đợi.

### Lỗi P1 (Đã xử lý 100%)
4. **Thiếu API điều phối & xem chuyên gia phù hợp cho Quản trị viên:**
   - Bổ sung 4 endpoint `ADMIN`-only tại `backend/api/assignments.py`: `GET /api/admin/assignments/queue/health`, `POST /api/admin/assignments/queue/recover-course/{course_id}` (fail-closed chặn `vong=0`), `POST /api/admin/assignments/queue/request-resubmit/{course_id}`, `GET /api/admin/assignments/candidates`.
5. **Thiếu phân trang trên các bảng quản lý lớn (mặc định 10 dòng/trang + chọn 10/20/50/100):**
   - Đã bổ sung phân trang đồng bộ bằng `PaginationControls` trên:
     - PROVIDER: `ProviderMaterialsView.vue` (`/provider/materials`) — kết hợp với `ProviderCourseList.vue`, `ProviderReviewList.vue`, `ProviderSalesView.vue` đã có sẵn.
     - EXPERT: `ReviewHistory.vue` (`/reviewer/history`) — kết hợp với `ReviewerAssignmentsView.vue` đã có sẵn.
     - ADMIN: `AdminManagementView.vue` (`/admin/users`, `/admin/reviewers`, `/admin/providers`, `/admin/categories`, `/admin/courses`, `/admin/materials`), `AdminVisibility.vue` (`/admin/visibility`), `AdminSpecialtiesView.vue` (`/admin/specialties`), `AdminToolsView.vue` (`/admin/learning-tools`) — kết hợp với `AdminReviewMonitor.vue` đã có sẵn.

### Lỗi P2 (Đã xử lý 100%)
6. **Chuẩn hóa tiếng Việt, loại bỏ enum kỹ thuật thô khỏi giao diện:**
   - `ProviderCourseEditor.vue`: chuẩn hóa `form.level` bằng `formatCourseLevel(...)` (không còn `INTERMEDIATE`).
   - `ReviewerAccountabilityView.vue`: thay `CONFIRMED`, `ADMIN`, `REJECTED`, `NEEDS_REVISION` bằng tiếng Việt tự nhiên.
   - `AdminDashboard.vue`, `AdminAvailabilityView.vue`, `AdminCourseReviewsView.vue`, `AdminVisibility.vue`, `AdminManagementView.vue`: loại bỏ hoàn toàn `VISIBLE`, `HIDDEN`, `PENDING`, `APPROVED`, `REJECTED`, `BEGINNER`, `INTERMEDIATE`, `ADVANCED`, `ALL_LEVELS`.
   - `AdminReviewMonitor.vue`: bổ sung thanh trạng thái Assignment Worker thật (`PID`, nhịp heartbeat gần nhất, 7 chỉ số hàng đợi), hành động khôi phục/yêu cầu gửi lại theo nguyên nhân, nút thao tác 1 hàng (`whitespace-nowrap`), modal `Chuyên gia phù hợp`.

---

## 3. Ma trận chức năng 3 Actor

### A. Nhà phát triển khóa học (PROVIDER)
| Màn hình | Route | Trạng thái | Ghi chú kiểm chứng |
|---|---|---|---|
| Tổng quan | `/provider/dashboard` | **PASS** | Đã sửa 404 sales summary; hiển thị khóa cần chỉnh sửa (`#31`) |
| Danh sách khóa học | `/provider/courses` | **PASS** | Tìm kiếm, lọc, phân trang hoạt động |
| Tạo / Sửa khóa học & Gửi duyệt | `/provider/courses/create`, `/:id/edit` | **PASS** | Atomic submit + rollback; đã chuẩn hóa trình độ tiếng Việt |
| Nhập Excel (.xlsx) | `/provider/courses/import-excel` | **PASS** | Chỉ hỗ trợ `.xlsx`, không ZIP |
| Quản lý bài học / Video / Quiz / Công cụ | `/provider/courses/:id/lessons` | **PASS** | Private MP4, phụ đề, quiz M2, công cụ M3 |
| Tài liệu học tập | `/provider/materials` | **PASS** | Đã bổ sung phân trang 10/20/50 |
| Theo dõi & Lịch sử kiểm duyệt | `/provider/reviews` | **PASS** | Hiển thị trạng thái & phản hồi chuyên gia |
| Doanh thu & Bán hàng | `/provider/sales` | **PASS** | Tách Sandbox/Live, trước/sau M4 |
| Đánh giá học viên | `/provider/course-reviews` | **PASS** | Phản hồi M5, không sửa số sao |
| Hồ sơ nhà phát triển | `/provider/profile` | **PASS** | Chỉnh sửa thông tin hợp lệ |

### B. Chuyên gia kiểm duyệt (EXPERT)
| Màn hình | Route | Trạng thái | Ghi chú kiểm chứng |
|---|---|---|---|
| Tổng quan kiểm duyệt | `/reviewer/dashboard` | **PASS** | Hiển thị nhiệm vụ thật (`#7`), tải `1/5`, hạn tiếp nhận |
| Danh sách nhiệm vụ | `/reviewer/assignments` | **PASS** | Phân trang, lọc trạng thái/loại nội dung |
| Workspace kiểm duyệt | `/reviewer/assignments/:id` | **PASS** | Xem nội dung, tiếp nhận, duyệt/sửa/từ chối đúng quyền |
| Lịch sử kiểm duyệt | `/reviewer/history` | **PASS** | Đã bổ sung phân trang 10 dòng/trang |
| Kỷ luật & Vi phạm | `/reviewer/accountability` | **PASS** | Đã Việt hóa hoàn toàn, không còn enum thô |
| Tạm ngừng nhận việc | `/reviewer/availability` | **PASS** | Đăng ký & theo dõi trạng thái |
| Hoa hồng kiểm duyệt | `/reviewer/commissions` | **PASS** | Phân biệt rõ đã duyệt / quyền hưởng / thực nhận Sandbox |
| Thông báo & Hồ sơ chuyên môn | `/reviewer/notifications`, `/reviewer/profile` | **PASS** | Hỗ trợ hoàn thiện hồ sơ & gửi xác minh |

### C. Quản trị viên (ADMIN)
| Màn hình | Route | Trạng thái | Ghi chú kiểm chứng |
|---|---|---|---|
| Trung tâm điều hành | `/admin/dashboard` | **PASS** | Đã sửa 404 queue health; số liệu thật `79` tài khoản, `101/120` khóa công khai |
| Thương mại & Doanh thu | `/admin/commerce` | **PASS** | Tách Sandbox/Live, chính sách M4 `80% / 5% / 15%` |
| Tài khoản / Chuyên gia / NPH | `/admin/users`, `/admin/reviewers`, `/admin/providers` | **PASS** | Đã bổ sung phân trang 10/20/50/100 |
| Hồ sơ đăng ký NPH | `/admin/provider-applications` | **PASS** | Phê duyệt/từ chối đơn đăng ký |
| Hàng đợi phân công | `/admin/reviews` | **PASS** | Worker `Đang hoạt động` (`PID 2316`), `7/7` đã phân công, `0` thiếu lệnh, modal chuyên gia |
| Phân công & Tổng quan chuyên gia | `/admin/reviewers/assignment`, `/admin/experts-overview` | **PASS** | Theo dõi tải, vi phạm, xác minh |
| Vi phạm & Tạm ngừng | `/admin/accountability`, `/admin/availability` | **PASS** | Đã Việt hóa trạng thái |
| Danh mục / Chuyên môn / Công cụ | `/admin/categories`, `/admin/specialties`, `/admin/learning-tools` | **PASS** | Đã bổ sung phân trang 10/20/50 |
| Khóa học / Hiển thị / Tài liệu / Đánh giá | `/admin/courses`, `/admin/visibility`, `/admin/materials`, `/admin/course-reviews` | **PASS** | Đã bổ sung phân trang & chuẩn hóa tiếng Việt 100% |

---

## 4. Chất lượng dữ liệu, Chuyên gia & 5 khóa học nâng cấp

- **Bảo toàn dữ liệu `EduSuggest`:** `120` khóa học (`101` công khai), `421` bài học, `242` tài liệu, `12` công cụ học tập (`10` liên kết), `17` bài kiểm tra (`85` câu hỏi: `6` `APPROVED_ACTIVE`, `11` `DRAFT`), `13` đơn hàng, `13` thanh toán, `157` đăng ký quyền học, `0` `PhanChiaDoanhThu`, `1` `ChinhSachHoaHong` (v1 `80/5/15`), `1` `DanhGiaKhoaHoc`.
- **5 khóa học đã nâng cấp kỹ thuật (`#9, #124, #181, #191, #208`):** Đều `APPROVED/VISIBLE`; trong đó `#181` & `#191` có `6` đề `APPROVED_ACTIVE`, còn `#9` (`5` đề), `#124` (`3` đề), `#208` (`3` đề) đang có `11` đề ở trạng thái `DRAFT` (giữ nguyên trung thực, không tự phê duyệt thay Chuyên gia).
- **7 hồ sơ Chuyên gia `DRAFT` (`expert_demo`, `dr_nguyen_ai`, `lead_sec_tran`, `lead_dev_hoang`, `qa_master_le`, `learner_vue_specialist`, `thanhvytk`):** Chưa có thông tin kinh nghiệm và chuyên môn; không tự bịa dữ liệu. Chủ tài khoản đăng nhập `/reviewer/profile` cập nhật và gửi xác minh → Quản trị viên xác minh tại `/admin/reviewers`.

---

## 5. Kết quả kiểm thử tổng hợp

- **Targeted Assignment & Cross-Actor Lifecycle Tests (`edusuggest_assign_rehearsal`):** **7/7 PASS** (atomic submit, chống trùng, rollback khi lỗi enqueue, chặn sai chủ sở hữu, loại chuyên gia chưa xác minh, 2 worker không xử lý trùng + thu hồi lease + fencing token, luồng đầy đủ PROVIDER → Worker → EXPERT duyệt → ADMIN công khai).
- **Full Backend Regression (`pytest` trên `EduSuggest_phase3_test` & `EduSuggest_phase4_test`):**
  - Tổng số test collected: **298**.
  - Kết quả sau đồng bộ 5 file test fixture với revision `a3b4c5d6e7f8` (48 bảng) & FK teardown `QuyenHuongHoaHong`: **298/298 PASS**, `0` FAILED, `0` ERRORS, `0` SKIPPED, `0` XFAILED (lượt chính `277.18s` + lượt xác minh 5 file đồng bộ `29.84s`).
- **Vite Production Build:** **PASS** (`1,927 modules`, `2.15s`).
- **Live Browser E2E (15 màn hình trọng yếu của 3 Actor tại `1440px` + responsive `320px`, `768px`, `1920px`):** **PASS** (`0` HTTP 4xx/5xx, `0` console error, `0px` tràn ngang, `0` enum kỹ thuật thô).
- **Ảnh chụp kiểm chứng thực tế:**
  - `g78_provider_dashboard_1440.png`
  - `g78_expert_dashboard_1440.png`
  - `g78_admin_dashboard_1440.png`
  - `admin_reviews_recovered_1440.png`

---

## 6. Những bước vận hành thực tế khi bảo vệ đồ án (không giả lập)

1. **7 khóa học đã phân công (`#128, #135, #147, #171, #183, #194, #205`):** Chuyên gia tương ứng (`official_expert_01/03/04/06/07/09/13`) đăng nhập `/reviewer/assignments` để tiếp nhận và thẩm định thật → Quản trị viên công khai tại `/admin/visibility`.
2. **2 khóa học Nhóm B (`#28`, `#31`):** `provider_demo` và `tranphuctk` đăng nhập `/provider/courses` để rà soát và gửi duyệt lại; Assignment Worker sẽ tự động phân công trong vòng 5 giây.
3. **7 chuyên gia `DRAFT`:** Hoàn thiện hồ sơ tại `/reviewer/profile` nếu muốn đưa thêm vào nhóm chuyên gia hoạt động.
4. **Google OAuth thật:** Bổ sung `GOOGLE_CLIENT_ID` thật vào `.env` khi triển khai nghiệm thu đăng nhập Gmail thực tế.
