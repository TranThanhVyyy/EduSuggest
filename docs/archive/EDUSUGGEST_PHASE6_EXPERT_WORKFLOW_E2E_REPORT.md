# EDUSUGGEST – GĐ6.4B/C: EXPERT WORKFLOW PLAYWRIGHT E2E REPORT

- **Ngày thực hiện:** 2026-11-27
- **Môi trường E2E cô lập:** Staging UI `http://127.0.0.1:5178` ↔ Staging API `http://127.0.0.1:8005/api` ↔ DB `edusuggest_phase64_staging`
- **Trình duyệt:** Playwright Python + Chrome headless (isolated context, `1440×900`, `vi-VN`)
- **Kết quả JSON & Ảnh chụp:** [`media/phase64-staging/phase64bc_acceptance_results.json`](../../media/phase64-staging/phase64bc_acceptance_results.json)

## 1. Các không gian giao diện đã kiểm chứng trực quan (`emil-design-eng`, `impeccable`, `design-taste-frontend`)

| Vai trò & Màn hình | Đường dẫn | Overflow | Nội dung xác minh trực quan | Ảnh chụp |
|---|---|---:|---|---|
| **PROVIDER – Quản lý khóa học** | `/provider/courses` | `0 px` | Hiển thị khóa học đã tạo và trạng thái duyệt thực tế, không lỗi layout | `media/phase64-staging/screenshots/p64_provider_courses.png` |
| **EXPERT – Nhiệm vụ của tôi** | `/reviewer/assignments` | `0 px` | Hiển thị nhiệm vụ `Khóa học #218 · PC#3 · Vòng 1 · Chờ tiếp nhận · 94.00 điểm`, giải thích điểm số, đếm ngược `23 giờ 59 phút`, nút `Tiếp nhận` / `Từ chối` / `Xem chi tiết` | `media/phase64-staging/screenshots/p64_expert_assignments.png` |
| **ADMIN – Phân công kiểm duyệt** | `/admin/reviewers/assignment` | `0 px` | Hiển thị trọn vẹn lịch sử vòng 1 & vòng 2 của `COURSE #220`: `PC#4` (`Từ chối`, `94.00 điểm`), `PC#5` (`Hoàn thành`, `82.00 điểm`), `PC#6` (`Hoàn thành`, `84.00 điểm`) cùng nút `Phân công thủ công (ngoại lệ)` & `Mở hàng đợi phân công` | `media/phase64-staging/screenshots/p64_admin_assignment.png` |
| **ADMIN – Vi phạm & Kỷ luật** | `/admin/accountability` | `0 px` | Hiển thị chính sách `168h / 2 / 3 / 4`, đầy đủ 20 chuyên gia (`ACTIVE | DRAFT` & `ACTIVE | VERIFIED`), chu kỳ `#1`, số vi phạm thực tế, nút `Khóa tài khoản` | `media/phase64-staging/screenshots/p64_admin_accountability.png` |

- **Runtime Page Errors (`pageerror`):** **`0`** trên toàn bộ các phiên E2E.
- **Nhận diện hệ thống:** Giữ nhất quán Editorial EdTech Modernism + Bento Grid (Deep Navy `#112233`, Smart Teal `#0D9488`, Amber `#D97706`, Canvas `#F8FAF9`, Surface `#FFFFFF`).
