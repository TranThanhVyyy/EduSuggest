# EDUSUGGEST-UTE — BÁO CÁO CHUẨN HÓA DỮ LIỆU, TIẾN ĐỘ BÀI HỌC & VIDEO BÀI GIẢNG NỘI BỘ (GĐ7.1 – GĐ7.2)

- **Ngày cập nhật:** 2026-12-03
- **Cơ sở dữ liệu chính thức:** `EduSuggest` (PostgreSQL 16 Docker `pg`, Alembic revision **`c9d0e1f2a3b4`**, **`41` bảng**).
- **Thương hiệu & thuật ngữ chính thức:** `EduSuggest-UTE`, Actor `Nhà phát triển khóa học` (giữ nguyên định danh kỹ thuật `PROVIDER`, DB `EduSuggest`, đường dẫn & API).
- **Cam kết bảo toàn:** `0` thao tác Git, `0` sửa `.env`, `0` reset/DROP/TRUNCATE DB chính thức, `0` tạo dữ liệu học viên/kiểm duyệt/doanh thu giả.

---

## 1. Tóm tắt nền tảng GĐ7.1 & GĐ7.1.1 (Migration M1 — `b8c9d0e1f2a3`)

- **Bảo mật P0 & Lưu trữ:** Di dời toàn bộ `media/data/.minio.sys/` (`45` tệp) và tệp dư thừa sang archive ngoài cây dự án (`D:\đồ án\EduSuggest_Cleanup_Archive_20261203\g71-storage-archive\`); middleware `backend/main.py` chặn `HTTP 404` cho mọi biến thể mã hóa URL, dấu `\` Windows, `..`, dotfile và `/media/data` (`7/7` mẫu tấn công trả `404`).
- **Chuẩn hóa dữ liệu cốt lõi (`EduSuggest`):**
  - `KhoaHoc` (`120` khóa): chuẩn hóa `trinhDo` về 4 mã duy nhất (`BEGINNER`, `INTERMEDIATE`, `ADVANCED`, `ALL_LEVELS`) và điền đủ 4 trường học thuật (`mucTieu`, `doiTuong`, `kienThucTienQuyet`, `ketQuaDatDuoc`).
  - `TaiLieu` (`242` bản ghi sạch sau khi xóa `#132`), `ChuyenGia` (`20` hồ sơ khớp `20` tài khoản `EXPERT`), `ChuyenMon` (`20 ACTIVE`, `10 INACTIVE`, `0` liên kết trùng, `0` danh mục mất phủ).
  - `LichSuHocTap` (`310` dòng lịch sử): chuẩn hóa `daHoanThanh` (`276 TRUE`, `34 FALSE`), đối soát `154` `DangKyKhoaHoc` còn `0` lệch; giữ `thoiDiemHoanThanh = ngayTao` cho `16` dòng thực tế (`linhphuong123`), đặt `thoiDiemHoanThanh = NULL` cho `260` dòng seed/import hàng loạt.

---

## 2. Kết quả triển khai GĐ7.2 — Video Bài giảng Nội bộ (Private Storage + Range Streaming) & Migration M2 (`c9d0e1f2a3b4`)

- **Sao lưu trước M2:** `backups/phase72-pre-m2-20261203/EduSuggest_pre_m2.dump` (`283,949 bytes`, SHA-256 `54059D4A7561FB415F2C8672BD430FC16B97B068FBC10BDAD6CBDD5D0881B5EC`, kèm `SHA256SUMS.txt`).
- **Migration M2 (`c9d0e1f2a3b4_g72_quiz_assessment_system.py`):** Tạo 5 bảng (`BaiKiemTra`, `CauHoiKiemTra`, `LuaChonCauHoi`, `LanLamBaiKiemTra`, `ChiTietTraLoiKiemTra`), ngưỡng đạt mặc định `80%`, chấm điểm Backend, versioning bất biến, đã rehearsal `upgrade → downgrade → re-upgrade` **100% PASS** trên `edusuggest_g711_rehearsal`.
- **Private Video Storage & HTTP Range Streaming (`backend/service/private_video_storage.py`, `backend/api/workflows.py`):**
  - Cài đặt chính thức `Gyan.FFmpeg 9.1` (`ffmpeg`, `ffprobe`), lưu video nội bộ dạng `private://videos/<object_id>` tại `backend/private_storage/<db_name>/videos/` kèm metadata SHA-256, FFprobe và nguồn bản quyền.
  - Phát trực tiếp qua `GET /api/videos/stream/{lesson_id}?ticket=...` hỗ trợ **HTTP `206 Partial Content` Range Request**, dùng **vé ký HMAC-SHA256 ngắn hạn 10 phút** (không đưa JWT dài hạn vào URL, không lộ đường dẫn đĩa, chặn người dùng chưa đăng ký `403`).
  - Hỗ trợ `POST /api/provider/courses/{course_id}/lessons/{lesson_id}/video-upload` và ticket xem trước cho `PROVIDER`/`EXPERT`/`ADMIN`.

### 2.1. Khóa học thí điểm đầu tiên đạt chuẩn mới (`#191` — Miễn phí `0 ₫`)

- **Khóa học:** `#191` — **Giải thuật sắp xếp và tìm kiếm** (`Cấu trúc dữ liệu & Giải thuật` | `INTERMEDIATE` | `gia = 0 ₫` | `APPROVED` / `VISIBLE`).
- **Số video thực sự tải thành công & tối ưu:** **`3/3`** tệp MP4 chính thức từ **Harvard University (CS50x Shorts)**, giấy phép **`CC BY-NC-SA 4.0`** (chỉ áp dụng cho khóa miễn phí phi thương mại), tối ưu H.264/AAC CRF 23 + `-movflags +faststart`, giữ nguyên độ phân giải `1716×724`:

| Bài học | Tiêu đề đồng bộ | Tác giả / Nguồn | Giấy phép | Thời lượng | Độ phân giải | Gốc → Tối ưu | Câu hỏi M2 (`80%`) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `#615` | Tìm kiếm tuyến tính (Linear Search) và phân tích độ phức tạp | Doug Lloyd (Harvard CS50x) · `cdn.cs50.net/.../linear_search-720p.mp4` | `CC BY-NC-SA 4.0` | `170s` | `1716×724` | `43.0 MB → 12.9 MB` | `5` câu (`APPROVED_ACTIVE`) |
| `#616` | Sắp xếp nổi bọt (Bubble Sort) và cơ chế hoán đổi phần tử kề nhau | Doug Lloyd (Harvard CS50x) · `cdn.cs50.net/.../bubble_sort-720p.mp4` | `CC BY-NC-SA 4.0` | `355s` | `1716×724` | `89.9 MB → 23.6 MB` | `5` câu (`APPROVED_ACTIVE`) |
| `#617` | Sắp xếp trộn (Merge Sort) và chiến lược Chia để trị (Divide & Conquer) | Doug Lloyd (Harvard CS50x) · `cdn.cs50.net/.../merge_sort-720p.mp4` | `CC BY-NC-SA 4.0` | `627s` | `1716×724` | `159.4 MB → 34.4 MB` | `5` câu (`APPROVED_ACTIVE`) |

- **Tổng dung lượng tiết kiệm:** `292.3 MB → 70.9 MB` (`-75.7%`), manifest SHA-256 tại `D:\đồ án\EduSuggest_Cleanup_Archive_20261203\g72-pilot-batch1-manifest.json`.

### 2.2. Kết quả nghiệm thu thực tế (`9/9 PASS` trên `edusuggest_g711_rehearsal`)

1. **Bảo mật luồng phát:** Người chưa đăng ký bị chặn `403`; vé giả bị chặn `403`; không đưa JWT dài hạn vào URL.
2. **Phát & tua video trực tiếp:** `GET /api/videos/stream/615` trả **`HTTP 206 Partial Content`** (`Accept-Ranges: bytes`, `Content-Range: bytes 0-65535/13520750`, MP4 `ftyp`). Chrome tải trực tiếp thẻ `<video>` gốc trong `LearningView.vue` đạt **`readyState = 4`**, giải mã thật `1716×724` (`170s`), **`0` YouTube IFrame**, hiển thị nguồn `Harvard University (CS50x)` + `CC BY-NC-SA 4.0` và bộ chọn tốc độ `0.75x–2x`.
3. **Lưu & khôi phục tiến độ:** Tua tiến `90s` → tua lùi `30s` → tải lại trang khôi phục `Tiếp tục từ 00:30` và `Vị trí xa nhất: 53%`.
4. **Hoàn thành bài học bắt buộc qua M2 Quiz:** Video `100%` (`170s`) dừng ở `PENDING_QUIZ` (`daHoanThanh = FALSE`); `POST /complete` bị chặn `403`; `GET /quiz` trả `5` câu hỏi và `0` `laDapAnDung`; nộp lần 1 (`2/5 = 40% < 80%`) → chưa đạt; làm lại lần 2 (`5/5 = 100% >= 80%`) → `datYeuCau = TRUE`, `daHoanThanh = TRUE`, ghi `2` lượt `LanLamBaiKiemTra` và cập nhật `DangKyKhoaHoc.tienDo = 33.33%` trong PostgreSQL.
5. **Frontend Vite Production Build:** **PASS** (`1,912 modules`, `2.47s`, `0` lỗi).

### 2.3. Nguồn đã xác minh cho đợt mở rộng tiếp theo & Tồn đọng trung thực

- **Số khóa thực sự đạt chuẩn GĐ7.2 hiện tại:** **`1` khóa miễn phí (`#191`)** (tệp MP4 nội bộ thật + FFprobe/FFmpeg + 15 câu hỏi M2 + nghiệm thu E2E). Các khóa dùng YouTube cũ không được tính là đạt chuẩn GĐ7.2.
- **Khóa trả phí (`gia > 0`) đã xác minh sẵn nguồn thương mại hợp lệ (`CC BY 2.0 BE`):**
  - Khóa **`#149`** (*PostgreSQL từ thiết kế đến vận hành*, `199,000 ₫`, `0` đơn hàng): `3` video **FOSDEM 2025 PostgreSQL Devroom** (`HTTP 200 video/mp4`, được phép thương mại kèm ghi nguồn): `fosdem-2025-4615` (`1,087 MB`), `fosdem-2025-4603` (`1,092 MB`), `fosdem-2025-5242` (`935 MB`) — sẵn sàng tải & tối ưu 720p ở Batch 2.
- **Nhóm khóa miễn phí (`gia = 0`) sẵn sàng mở rộng Batch 2–3 (`CC BY-NC-SA 4.0`, đã xác minh `HTTP 200 video/mp4`):** `#148` (SQL — CS50x `sql-720p.mp4`), `#181` (Mạng máy tính — CS50x `internet_primer`, `ip`, `tcp`, `http`), `#124` (Python — CS50x `python-720p.mp4` + MIT `6.100L`), `#10` (SQL nâng cao — CS50 SQL), `#163` (AI/CNN — MIT `6.034`).
- **Blocker trung thực:** Chưa thực hiện quy trình gửi & duyệt của chuyên gia trên DB chính thức do chưa có tài khoản chuyên gia vận hành thật đã hoàn thiện hồ sơ và xác minh chuyên môn.

---

## 9. Mở rộng GĐ7.2.1 — Video Đợt 2, Phụ đề WebVTT, Gia cố Stream Ticket & Đồng bộ UI Provider/Expert (2026-12-03)

### 9.1 Hiện trạng dữ liệu chính thức sau GĐ7.2.1 (`EduSuggest`)
- **Database:** `EduSuggest` | **Alembic revision:** `c9d0e1f2a3b4` | **Số bảng:** `41` | **Khóa học:** `120` | **Bài học:** `421` (`0` khóa/bài bị xóa).
- **Backup trước Đợt 2:** `backups/phase721-pre-batch2-20261203/EduSuggest_pre_batch2.dump` (`306,594 bytes`, SHA-256 `CBB418BF9E39FF387E1E55963D74FE8CF4780BE0FAE955CA40F8CF2798337992`).
- **Phân tách trung thực trạng thái:**
  - **Số khóa đạt chuẩn kỹ thuật GĐ7.2 (video MP4 nội bộ + WebVTT + M2 quiz `80%`):** **`2` khóa (`#191`, `#181`)** — `6` bài học video nội bộ (`239.8 MB` tối ưu từ `950.9 MB` gốc), `6` tệp phụ đề tiếng Anh `.en.vtt`, `6` bài kiểm tra M2 (`30` câu hỏi).
  - **Số khóa đã được chuyên gia vận hành thật kiểm duyệt lại phiên bản video/quiz mới:** **`0` khóa** (cả `#191` và `#181` đều có `maNguoiDuyet = NULL`, `review_cnt = 0` thừa hưởng `APPROVED/VISIBLE` từ Official Dataset V2; không tạo quyết định kiểm duyệt giả).
  - **Khóa trả phí `#149`** (*PostgreSQL từ thiết kế đến vận hành*, `199,000 ₫`, `INTERMEDIATE`): Giữ nguyên hiện trạng, **không** gán ép 3 video hội nghị chuyên sâu FOSDEM 2025 PostgreSQL (`4615`, `4603`, `5242`) vì lệch trình độ/giáo trình; để dành cho khóa `ADVANCED` (như `#9`) hoặc học liệu thương mại đúng cấp độ.

### 9.2 Danh sách khóa học & video nội bộ đã nghiệm thu
| Khóa học | Bài học | Nguồn & Giấy phép | Dung lượng gốc → tối ưu | Thời lượng / Phân giải | Phụ đề WebVTT | M2 Quiz |
|---|---|---|---|---|---|---|
| `#191` Giải thuật sắp xếp và tìm kiếm (`0 ₫`) | `#615` Linear Search | Harvard CS50x (`CC BY-NC-SA 4.0`) | `43.0 MB → 12.9 MB` | `170s` / `1716×724` | `en.vtt` (`5.2 KB`) | `5` câu (`80%`) |
| `#191` Giải thuật sắp xếp và tìm kiếm (`0 ₫`) | `#616` Bubble Sort | Harvard CS50x (`CC BY-NC-SA 4.0`) | `89.9 MB → 23.6 MB` | `355s` / `1716×724` | `en.vtt` (`10.7 KB`) | `5` câu (`80%`) |
| `#191` Giải thuật sắp xếp và tìm kiếm (`0 ₫`) | `#617` Merge Sort | Harvard CS50x (`CC BY-NC-SA 4.0`) | `159.4 MB → 34.4 MB` | `627s` / `1716×724` | `en.vtt` (`19.6 KB`) | `5` câu (`80%`) |
| `#181` DNS, DHCP và dịch vụ mạng cốt lõi (`0 ₫`) | `#585` Internet Primer | Harvard CS50x (`CC BY-NC-SA 4.0`) | `316.5 MB → 91.0 MB` | `1187s` / `1716×724` | `en.vtt` (`34.7 KB`) | `5` câu (`80%`) |
| `#181` DNS, DHCP và dịch vụ mạng cốt lõi (`0 ₫`) | `#586` Giao thức IP | Harvard CS50x (`CC BY-NC-SA 4.0`) | `212.4 MB → 47.1 MB` | `934s` / `1280×720` | `en.vtt` (`28.6 KB`) | `5` câu (`80%`) |
| `#181` DNS, DHCP và dịch vụ mạng cốt lõi (`0 ₫`) | `#587` Giao thức TCP | Harvard CS50x (`CC BY-NC-SA 4.0`) | `129.7 MB → 30.8 MB` | `571s` / `1280×720` | `en.vtt` (`15.8 KB`) | `5` câu (`80%`) |

### 9.3 Nâng cấp bảo mật, giao diện và kết quả kiểm chứng
- **Stream Ticket & WebVTT Hardening:** Bổ sung `_enforce_live_stream_authorization()` kiểm tra trực tiếp trạng thái DB (`NguoiDung.trangThai = ACTIVE`, `BaiHoc.duongDanVideo` trùng `object_id`, quyền học `ACTIVE` / sở hữu khóa) trên mọi request `/api/videos/stream/{lesson_id}` và `/api/videos/subtitles/{lesson_id}/{lang}.vtt`; bổ sung auto-refresh ticket & `@error` recovery giữ nguyên `currentTime` trong `LearningView.vue`.
- **Provider & Expert UI:** Hoàn thiện upload MP4 có `%` tiến độ, tải `.vtt/.srt`, xem trước video và soạn bài kiểm tra M2 bất biến phiên bản trong `ProviderLessonManager.vue`; bổ sung xem trực tiếp video/phụ đề/giấy phép và kiểm tra đáp án/giải thích M2 trong `ReviewerAssignmentDetailView.vue`.
- **Lỗi thực tế đã sửa:** `workflow_repository.py` (`get_public_course` dùng `with_for_update(of=KhoaHoc)` khắc phục lỗi PostgreSQL `500` trên outer join khi đăng ký khóa học); `quiz_service.py` (từ chối `409` khi nộp `maCauHoi`/`maLuaChon` không hợp lệ).
- **Kết quả kiểm thử:**
  - Hardening & M2 Quiz Suite (`edusuggest_g711_rehearsal`): **`22/22 PASS`**.
  - Frontend Vite Production Build: **PASS** (`1,912 modules`, `1.67s`, `0` lỗi).
  - Live Chrome E2E (`1440×900` & `375×812`, READ-ONLY trên `localhost:5173`): **PASS** (`readyState=4`, `1716×724`, `trackCount=1`, `ytIframes=0`, `overflow=0px` trên cả desktop & mobile, `0` console/page/500 errors).

---

## 10. Mở rộng GĐ7.2.2 — Đợt 3 (5 Khóa Chuẩn Kỹ thuật gồm Khóa Trả phí `#9`), Phụ đề Song ngữ Việt–Anh & Khôi phục Worker Phân công (2026-12-03)

### 10.1 Hiện trạng tổng hợp sau GĐ7.2.2 (`EduSuggest`)
- **Database:** `EduSuggest` | **Alembic:** `c9d0e1f2a3b4` | **Bảng:** `41` | **Khóa học:** `120` | **Bài học:** `421` (`0` xóa hàng loạt, `0` dữ liệu giả).
- **Backup & Restore Verify trước Đợt 3:** `backups/phase722-pre-batch3-20261203/EduSuggest_pre_batch3.dump` (`311,813 bytes`, SHA-256 `57FA8AD13894C02FAAF2776CBA563D7CB563A54FE2159C7FCF2AFD9933CCA81C`) — restore verify PASS trên `edusuggest_g722_backup_verify`; đã dọn `4.46 GB` tệp raw tạm sau khi kiểm chứng khôi phục (`D:` còn `245.25 GB` trống).
- **Tổng số khóa đạt chuẩn kỹ thuật GĐ7.2:** **`5` khóa** (`4` miễn phí + **`1` khóa trả phí `#9` `799,000 ₫`**) = **`17` video MP4 nội bộ (`1,190.4 MB` sau tối ưu)**, **`17` phụ đề Tiếng Việt (`.vi.vtt`)**, **`17` phụ đề Tiếng Anh (`.en.vtt`)**, **`17` bài kiểm tra M2 / `85` câu hỏi** (`6` `APPROVED_ACTIVE` từ GĐ7.2/GĐ7.2.1 + `11` **`DRAFT`** Đợt 3 tuân thủ Mục 9).
- **Tổng số khóa đã được chuyên gia kiểm duyệt hợp lệ phiên bản mới:** **`0` khóa**.

### 10.2 Bảng chi tiết 5 khóa học đạt chuẩn kỹ thuật
| ID | Tên khóa học | Giá / Trình độ | Nguồn & Giấy phép | Video MP4 (Gốc → Tối ưu) | Phụ đề | M2 Quiz |
|---|---|---|---|---|---|---|
| `#191` | Giải thuật sắp xếp và tìm kiếm | `0 ₫` / `INTERMEDIATE` | Harvard CS50x (`CC BY-NC-SA 4.0`) | `3` video (`292.3 MB → 70.9 MB`, `724p`) | `3` VI + `3` EN | `15` câu (`APPROVED_ACTIVE`) |
| `#181` | Nền tảng Mạng Internet: DNS, DHCP, Giao thức IP và TCP *(đã chuẩn hóa, `0` học viên)* | `0 ₫` / `BEGINNER` | Harvard CS50x (`CC BY-NC-SA 4.0`) | `3` video (`658.6 MB → 168.9 MB`, `720p/724p`) | `3` VI + `3` EN | `15` câu (`APPROVED_ACTIVE`) |
| `#208` | Lập trình C tầng thấp và Quản lý Bộ nhớ cho Embedded C | `0 ₫` / `INTERMEDIATE` | Harvard CS50x (`CC BY-NC-SA 4.0`) | `3` video (`826.6 MB → 268.4 MB`, `724p`) | `3` VI + `3` EN | `15` câu (`DRAFT`) |
| `#124` | Python nhập môn và tư duy giải quyết bài toán | `0 ₫` / `BEGINNER` | Harvard CS50x (`CC BY-NC-SA 4.0`) | `3` video (`921.3 MB → 191.6 MB`, `724p`) | `3` VI + `3` EN | `15` câu (`DRAFT`) |
| `#9` | Quản trị và Tối ưu hóa Cơ sở dữ liệu PostgreSQL Chuyên sâu | **`799,000 ₫`** / `ADVANCED` | **FOSDEM 2025 PG (`CC BY 2.0 BE`, thương mại hợp lệ)** | `5` video (`789.7 MB` AV1 → `544.9 MB`, `1080p`) | `5` VI + `5` EN | `25` câu (`DRAFT`) |

### 10.3 Khôi phục Worker phân công tự động & Chuyên gia kiểm duyệt
- **Worker phân công (`backend/scripts/run_assignment_worker.py` + `prod_assignment_worker_{start,status,stop}.ps1`):** Đã khôi phục đầy đủ cơ chế fail-closed từ GĐ6.4D, cập nhật `REQUIRED_PRODUCTION_ALEMBIC_REVISION = c9d0e1f2a3b4`. Kiểm chứng **3/3 PASS**: chặn thiếu `--allow-production-database` (`exit 3`), chặn sai `APP_ENV` (`exit 3`), preflight `--once` trên `EduSuggest` thoát sạch `claimed=0` (`0` tự enqueue 9 khóa `PENDING`).
- **Blocker kiểm duyệt thực tế:** 7 tài khoản chuyên gia không mô phỏng (`#33`, `#34`, `#35`, `#36`, `#37`, `#39`, `#154 tranthanhvyvyvy@gmail.com`) đang ở trạng thái `DRAFT`; cần chủ tài khoản hoàn thiện hồ sơ và Quản trị viên xác minh trên giao diện trước khi chạy phiên duyệt end-to-end.
- **Kiểm chứng:** Vite build PASS (`1,912 modules`, `2.72s`); Live Chrome E2E (`1440px` & `375px`, READ-ONLY) PASS cho `/courses/181`, `/courses/9`, `/learning/191`, `/learning/9` (`readyState=4`, `1920×1080`, `langs=['en','vi']`, `ytIframes=0`, `overflow=0px`, `0` console/page/500 errors).

---

## 11. GĐ7.3 — Migration M3 (Công cụ Hỗ trợ Học tập), Import Khóa học bằng Excel `.xlsx` & Sửa Số liệu Trang chủ (2026-12-03)

### 11.1 Schema & Sao lưu
- **Database:** `EduSuggest` | **Alembic revision:** `d0e1f2a3b4c5` (parent `c9d0e1f2a3b4`) | **Tổng số bảng:** **`43`** (`+2`: `CongCuHocTap`, `LienKetCongCuHocTap`).
- **Backup & Restore Verify trước M3:** `backups/phase73-pre-m3-20261203/EduSuggest_pre_m3.dump` (`326,173 bytes`, SHA-256 `DE00A3EB77D9AA8D61223D29C19B0745AE678F357A5DA0FABFB2BC66F9C6ED8C`, restore verify PASS trên `edusuggest_g73_backup_verify`).
- **Rehearsal M3:** `upgrade d0e1f2a3b4c5 → downgrade c9d0e1f2a3b4 → re-upgrade d0e1f2a3b4c5` **100% PASS** trên `edusuggest_g711_rehearsal`; đã cập nhật `schema_guard.py` (`d0e1f2a3b4c5`) và xác minh `run_assignment_worker.py --once` (`WorkerExit=0`).

### 11.2 Công cụ hỗ trợ học tập & Import Excel `.xlsx` (Không ZIP)
- **Công cụ học tập:** Nạp **`12` công cụ chính thức** (`VS Code`, `Python`, `GCC`, `PostgreSQL`, `pgAdmin 4`, `Docker`, `Git`, `Wireshark`, `Node.js`, `Postman`, `Java`, `IntelliJ IDEA`) và **`10` liên kết thực tế** cho `#191`, `#181`, `#208`, `#124`, `#9`; triển khai đầy đủ API và giao diện 4 Actor (`CourseToolsPanel.vue`, `ProviderCourseToolsManager.vue`, `AdminToolsView.vue`).
- **Import Excel `.xlsx` (loại bỏ hoàn toàn ZIP):** `GET /api/provider/courses/import/template`, `POST /api/provider/courses/import/validate`, `POST /api/provider/courses/import/commit` + `ProviderCourseImportView.vue`. Bảo mật đầy đủ: chặn `.zip` & macro, giới hạn 5 MB nén / 25 MB giải nén / 500 dòng/sheet, chặn công thức Excel & HTML/script, báo lỗi theo `{sheet, row, column}`, xem trước, chống trùng `idempotencyKey`, giao dịch nguyên tử rollback khi lỗi, chỉ tạo bản nháp `DRAFT/HIDDEN` (upload MP4/VTT/PDF/ảnh bìa riêng).
- **Số liệu trang chủ & nhãn tiếng Việt:** `GET /api/catalog/summary` trả đúng `24` danh mục, `101` khóa học `APPROVED/VISIBLE` (trên `120` tổng) và `226` tài liệu `APPROVED/VISIBLE` (trên `242` tổng) cho `UserHome.vue`; chuẩn hóa nhãn `TEXT → Văn bản` trong `MaterialCard.vue`.
- **Kiểm chứng:** **`22/22` GĐ7.3 Targeted Tests + Live Chrome E2E PASS** (`0px` overflow cả `1440px` & `375px`, `0` console/page/500 errors); Vite build **PASS** (`1,917 modules`, `1.63s`).

---

## 12. GĐ7.4 — Cảnh báo Khóa học có Nội dung Tương tự bằng TF-IDF & Cosine Similarity (2026-12-03)

### 12.1 Service, API & Công thức
- **Schema:** Giữ nguyên `EduSuggest`, Alembic `d0e1f2a3b4c5`, **`43` bảng** (`0` migration mới, `0` thay đổi `recommendation_service.py`).
- **Service & API:** `backend/service/course_similarity_service.py` (`tfidf-cosine-field-weighted-v1.0`) + `backend/api/course_similarity.py` (`POST /api/provider/courses/check-similarity`, `GET /api/expert/courses/{course_id}/similarity`).
- **Trường dữ liệu & Trọng số:** Tiêu đề `30%`, Chương trình bài học `25%`, Mô tả `20%`, Mục tiêu & Tiên quyết `15%`, Kết quả đạt được `10%` (tự chuẩn hóa trên các trường có dữ liệu; không dùng học phí/nhà cung cấp/doanh thu/học viên; lọc boilerplate; bảo toàn thuật ngữ kỹ thuật). Shared-vocabulary Sublinear TF × Smooth IDF + Cosine Similarity (`[0.0, 1.0]`).
- **Ngưỡng cảnh báo:** `< 60%` (`NONE`), `60%–<75%` (`RELATED`), `75%–<90%` (`HIGH`), `≥ 90%` (`DUPLICATE_REVIEW`).

### 12.2 Kết quả thực nghiệm & Hiệu năng (`docs/reports/g74-similarity-experiment.json`)
- **Hiệu năng đo trên 120 khóa / 421 bài học:** Cold `205.54 ms`, Warm p50 **`16.85 ms`**, Warm p95 **`19.47 ms`** (đạt vượt mục tiêu `< 300 ms`), tự làm mới cache qua content-hash `md5(string_agg(...))`.
- **Thực nghiệm 10 tình huống:** Cấu hình có trọng số đạt **`0` false positive, `0` false negative** (bắt đúng diễn đạt lại `#9` `68.3%` và Việt–Anh FastAPI `#6` `62.8%`; loại trừ đúng chính khóa đang sửa `#9 → #149` `44.3%`; an toàn vector rỗng `0.0%`).
- **Bảo mật, UI & Kiểm thử:** Tích hợp `CourseSimilarityPanel.vue` vào `ProviderCourseEditor.vue` (debounce `650ms` + `AbortController`), `ProviderCourseImportView.vue`, `ReviewerAssignmentDetailView.vue`. **`14/14` Targeted Tests & Live Chrome E2E PASS** (RBAC `403`, chống IDOR `403`, ẩn khóa riêng tư đơn vị khác `leaked=False, hidden=1`, Recommendation non-regression `200`, `0px` overflow tại `320px/375px/768px/1440px`, `0` console/page/500 errors); Vite build **PASS**.
