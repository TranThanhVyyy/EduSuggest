# EDUSUGGEST-UTE — BÁO CÁO DỌN DẸP DỰ ÁN & CƠ SỞ DỮ LIỆU

**Ngày thực hiện:** 2026-12-15  
**Dự án:** `EduSuggest-UTE` (`D:\đồ án\EduSuggest`)  
**Môi trường chính thức:** Frontend `http://localhost:5173` · Backend `http://127.0.0.1:8000` · PostgreSQL `EduSuggest` (`48` bảng · Alembic `a3b4c5d6e7f8` · VNPAY `SANDBOX`)  
**Phạm vi:** Dọn dẹp tài nguyên dư thừa & database thử nghiệm (không refactor, không sửa mã nguồn nghiệp vụ, không sửa `.env`, không thao tác Git, không tạo migration).

---

## 1. Thống kê Trước & Sau Dọn dẹp

| Chỉ số | Trước dọn dẹp | Sau dọn dẹp | Chênh lệch |
|---|---:|---:|---:|
| **Dung lượng thư mục `D:\đồ án\EduSuggest`** | `3.752,43 MB` | `2.317,60 MB` | **-1.434,83 MB (-38,2%)** |
| **Số file trong `D:\đồ án\EduSuggest`** | `40.504` | `33.540` | **-6.964 file** |
| **Số thư mục trong `D:\đồ án\EduSuggest`** | `3.416` | `3.227` | **-189 thư mục** |
| **Số database PostgreSQL (non-template)** | `10` | `5` | **-5 database (-54,87 MB)** |
| **Tổng dung lượng file/DB đã xóa (Gross Freed)** | — | — | **~1.637,0 MB (~1,64 GB)** |
| **Bổ sung bản backup vật lý đầy đủ mới (`edusuggest_owner_sim_cleanup_20261215`)** | — | `+1.641,27 MB` | **+1.641,27 MB** *(gồm `1.626 MB` bản sao vật lý MP4/VTT/tài liệu/ảnh)* |
| **Thay đổi dung lượng ròng trên ổ đĩa D: (Net Disk Change)** | — | — | **~+4,3 MB** *(dự án `EduSuggest` giảm ròng **-1.434,83 MB**; toàn ổ D: gần như không đổi do đã tạo bản sao vật lý độc lập `1,64 GB` thay cho các bản backup không chứa MP4 trước đó)* |

---

## 2. Cơ sở dữ liệu PostgreSQL

- **Đã xóa (5 database thử nghiệm/mồ côi — `0` kết nối, `0` tham chiếu test, dùng exact quoted identifier):**
  1. `"edusuggest_assign_rehearsal"` (`13,62 MB`)
  2. `"edusuggest_g711_rehearsal"` (`14,32 MB`)
  3. `"edusuggest_g71_rehearsal"` (`12,11 MB`, revision cũ `b8c9d0e1f2a3`)
  4. `"edusuggest_phase3_test"` (`7,41 MB`, 0 bảng — bản trùng chữ thường)
  5. `"edusuggest_phase4_test"` (`7,41 MB`, 0 bảng — bản trùng chữ thường)
- **Còn lại (5 database được bảo vệ):**
  - `EduSuggest` (`15 MB`, `48` bảng, `a3b4c5d6e7f8` — chính thức)
  - `EduSuggest_phase3_test` (`14 MB` — dùng cho 14 file pytest)
  - `EduSuggest_phase4_test` (`14 MB` — dùng cho 18 file pytest)
  - `postgres` (`7,5 MB` — hệ thống)
  - `ticketdesk_db` (`10 MB` — dự án khác)

---

## 3. File, Thư mục & Backup đã Dọn / Lưu trữ

- **Nhóm A — Cache, bytecode & log tạm (`5.391` file, `89,12 MB`):**
  - `__pycache__`, `.pytest_cache`, `.ruff_cache` (ngoại trừ `venv`/`node_modules`), `frontend/dist_old`, `frontend/dist`, `frontend/debug.log`, `D:\đồ án\build-check*.log`, `backend/logs/system.log.1`, `backend/logs/gd382-staging`, `backend/logs/vnpay-tunnel`.
- **Tài liệu chuyển lưu trữ không mất dữ liệu (`docs/archive/`):**
  - `EDUSUGGEST_G78_FINAL_SYSTEM_COMPLETION.md`, `EDUSUGGEST_G79_FINAL_ACCEPTANCE_REPORT.md`, `EDUSUGGEST_G8_CONTENT_QUALITY_AND_DEFENSE_READINESS.md`, `EDUSUGGEST_G81_CONTENT_AND_VIDEO_UPGRADE_REPORT.md`.
- **Nhóm B — Đã xóa theo phê duyệt (sau khi hoàn tất backup vật lý mới):**
  - **B2:** `backend/private_storage/edusuggest_g711_rehearsal` (`74` file, `1.262,64 MB`).
  - **B3 (6 backup trung gian cũ tại `D:\đồ án\backups`):** `assignment_recovery_20261211_140728`, `edusuggest_g79_final_20261211_152852`, `edusuggest_g81_batch1_20261211_161541`, `edusuggest_g81_batch2_20261211_213408`, `edusuggest_g82_final_20261211_221429`, `edusuggest_g9_final_20261211_234558` (`579` file, `117,01 MB`).
  - **B4 (backup cũ trong source tree & workspace archive):** `EduSuggest/backups` (`44,92 MB` đã xóa; còn 3 file `0,01 MB` bị khóa quyền Windows tại `pr8-sync-20261210/.taste-skill-moved`), `EduSuggest_Cleanup_Archive_20261127` (`25,77 MB`), `EduSuggest_Cleanup_Archive_20261203` (`1,64 MB`), `EduSuggest_backups` (`0,10 MB`).
  - **B5:** `D:\đồ án\EduSuggest\.agents` (`1.794` file, `41,01 MB` — bản sao trùng hoàn toàn với `D:\đồ án\.agents`).

---

## 4. Hai Bản Backup Chính thức Được Giữ Lại (`D:\đồ án\backups`)

1. **`edusuggest_owner_sim_cleanup_20261215` (`1.641,27 MB`) — Bản đầy đủ mới nhất (có bản sao vật lý toàn bộ học liệu):**
   - `EduSuggest.dump` (`0,37 MB`, `pg_restore` verified: `a3b4c5d6e7f8 | 48 bảng | 120 khóa | 421 bài | DonHang #18 PAID | DangKyKhoaHoc #260 ACTIVE | 3 PhanChiaDoanhThu`).
   - `source_and_docs.zip` (`14,86 MB`, `1.206` file mã nguồn + QA + tài liệu, `0` secret/dotenv).
   - `learning_assets/` (bản sao vật lý `342` file `private_storage/EduSuggest` gồm `26` MP4 + `48` VTT + metadata + tài liệu riêng tư và `120` ảnh bìa `media/courses`).
   - `SHA256SUMS.txt` (`464` mã băm SHA-256).
2. **`edusuggest_g9_e2e_final_20261212_011402` (`109,49 MB`) — Bản dự phòng E2E ổn định trước đó.**

---

## 5. Kết quả Kiểm tra Toàn vẹn Sau Dọn dẹp

- **Backend `http://127.0.0.1:8000/api/health`:** `HTTP 200 OK` (`database: connected`).
- **Frontend `http://localhost:5173/`:** `HTTP 200 OK` · Vite Production Build: **PASS**.
- **PostgreSQL `EduSuggest`:** `a3b4c5d6e7f8` · `48` bảng · 4 tài khoản chủ đạo `ACTIVE` (`admin`, `linhphuong123`, `thanhvytk`, `tranphuctk`) · `DonHang #18 = PAID` · `DangKyKhoaHoc #260 = ACTIVE` · `3` bút toán `PhanChiaDoanhThu`.
- **Học liệu vật lý còn nguyên vẹn:** `26` MP4 + `48` VTT trong `backend/private_storage/EduSuggest` (`1.618,05 MB`) và `120` ảnh bìa trong `media/courses`.
- **Thuật toán & Công cụ:** Course Similarity `#128` (`scope=OWNER_ONLY`, `corpus=11`, `matches=0`), Recommendation Engine (`5` khóa gợi ý cho `linhphuong123`), Assignment Worker đang chạy (`prod-assignment-worker-01`), `agy-fast` MCP hoạt động bình thường (`batch_search` PASS).

---

## 6. Các Mục Chưa Xóa & Lý do

- `D:\đồ án\EduSuggest-pr8-merge` (`20,54 MB`): Worktree Git cũ — tạm giữ vì không thao tác Git.
- 5 file frontend nhỏ (`ResourcePreview.vue`, `ReviewQueueView.vue`, `UiField.vue`, `userService.js`, `courseLevel.js`): Tạm giữ theo yêu cầu để tránh rủi ro ngoài phạm vi.
- `backend/logs/assignment-worker/stage-*.jsonl` (`8,16 MB`) và 3 file JSON `0,01 MB` trong `EduSuggest/backups/pr8-sync-20261210/.taste-skill-moved`: Giữ nguyên an toàn. Kiểm tra read-only `icacls` xác nhận nguyên nhân 3 file `.taste-skill-moved` bị khóa là do NTFS ACL được tạo từ sandbox cũ (`BUILTIN\Users:(I)(RX,W)` — chỉ có quyền đọc/ghi, **thiếu quyền Delete `(D)`**, quyền `Modify/Full` thuộc `CodexSandboxUsers`/`Administrators`/`SYSTEM`), không có tiến trình nào đang giữ file.

---

## 7. Kiểm tra Chốt cuối cùng & Trạng thái `READY_FOR_DEVELOPMENT`

- **Xác minh SHA-256 trên bản sao vật lý (`edusuggest_owner_sim_cleanup_20261215`):** **`464/464 PASS`** (`0` mismatch, `0` missing — gồm `EduSuggest.dump`, `source_and_docs.zip`, `342` file vật lý `learning_assets/private_storage_EduSuggest` và `120` ảnh bìa `learning_assets/media_courses`).
- **Khôi phục độc lập từ bản backup mới:**
  - Giải nén `source_and_docs.zip` vào thư mục tạm: **PASS** (`1.206` file, đủ file cốt lõi, `0` rò rỉ `.env`).
  - Khôi phục `EduSuggest.dump` vào DB tạm `edusuggest_recovery_verify_tmp` (đã xóa sau khi kiểm tra): **PASS** (`a3b4c5d6e7f8 | 48 bảng | DonHang #18 PAID | DangKyKhoaHoc #260 ACTIVE | 3 PhanChiaDoanhThu | 120/120 ảnh bìa khớp vật lý | 26 MP4 + 48 VTT + 121 .bin + 147 .json`).
- **Kiểm tra read-only 5 file frontend nghi dư thừa (`batch_search` toàn `frontend/`):** `ResourcePreview.vue`, `ReviewQueueView.vue`, `UiField.vue`, `userService.js`, `courseLevel.js` đều có **`0` tham chiếu trong `frontend/src/`** (chỉ còn vết build cũ trong `dist_old` đã xóa); hiện **chưa xóa** theo yêu cầu an toàn.
- **Cập nhật quy tắc quản trị dự án:** Đã bổ sung mục *Project hygiene, backup & quota governance* vào `AGENTS.md`.
- **Trạng thái chính thức:** **KẾT THÚC PROJECT CLEANUP → `READY_FOR_DEVELOPMENT`**.
