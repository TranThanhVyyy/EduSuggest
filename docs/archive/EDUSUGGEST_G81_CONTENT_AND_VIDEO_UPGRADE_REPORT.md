# EDUSUGGEST-UTE — BÁO CÁO NGHIỆM THU GĐ8.1: NÂNG CẤP THỰC TẾ KHO KHÓA HỌC VÀ VIDEO BÀI GIẢNG

- **Ngày hoàn thành:** 2026-12-11
- **Thư mục chính thức:** `D:\đồ án\EduSuggest`
- **Môi trường:** Frontend `http://localhost:5173` · Backend `http://127.0.0.1:8000` · PostgreSQL `EduSuggest` · Alembic single head `a3b4c5d6e7f8` · `48` bảng.
- **Ràng buộc tuân thủ tuyệt đối:** `0` thay đổi giao diện, `0` tính năng mới, `0` migration mới, `0` sửa `.env`, `0` thao tác Git, `0` phê duyệt tự động `BaiKiemTra` qua SQL, `0` dữ liệu giả, bảo toàn 100% `DonHang (13)`, `DangKyKhoaHoc (157)`, `PhanChiaDoanhThu (0)`.

---

## 1. Đối soát toàn bộ tệp MP4 và WebVTT (`private_storage`)

Trước khi nâng cấp, kiểm toán phát hiện tổng `37` tệp MP4 và `68` tệp WebVTT trên ổ đĩa thực chất nằm ở **hai vùng lưu trữ tách biệt**:

| Vùng lưu trữ | Trước GĐ8.1 | Sau GĐ8.1 | Ghi chú phân loại |
|---|---|---|---|
| `backend/private_storage/EduSuggest/videos` (Chính thức) | `17` MP4 (`1,190.4 MB`), `34` VTT (`17 vi + 17 en`), `17` JSON | **`23` MP4 (`1,442.1 MB`), `46` VTT (`23 vi + 23 en`), `23` JSON** | `100%` được tham chiếu bởi `BaiHoc.duongDanVideo` (`DB_VIDEO_REFS=23, MISSING_ASSETS=0`). |
| `backend/private_storage/edusuggest_g711_rehearsal/videos` (Kiểm thử/diễn tập cô lập) | `20` MP4 (`1,261.2 MB`), `34` VTT | Giữ nguyên (không trộn vào `EduSuggest`) | Chỉ phục vụ DB diễn tập cũ, không gộp vào số liệu chính thức. |

---

## 2. Khắc phục lỗi metadata trên 5 khóa học ưu tiên đã nâng cấp (`#191, #181, #124, #208, #9`)

Kiểm tra trực tiếp bảng `BaiHoc` phát hiện **9 bài học** thuộc 3 khóa `#124` (`BH#414–416`), `#181` (`BH#585–587`), `#208` (`BH#666–668`) đã có đường dẫn `private://videos/...` hợp lệ nhưng bị lưu sai `loaiNoiDung='TEXT'` và `thoiLuongVideoGiay=NULL`.

- **Đã khắc phục nguyên tử bằng thời lượng thực đo bằng `ffprobe`:**
  - `#124` (`BH#414=553s`, `BH#415=563s`, `BH#416=2340s`) → `loaiNoiDung='VIDEO'`.
  - `#181` (`BH#585=1187s`, `BH#586=934s`, `BH#587=571s`) → `loaiNoiDung='VIDEO'`.
  - `#208` (`BH#666=1758s`, `BH#667=862s`, `BH#668=482s`) → `loaiNoiDung='VIDEO'`.
- **Kết quả:** `23/23` bài học video nội bộ trên `EduSuggest` đều có `loaiNoiDung='VIDEO'` và `thoiLuongVideoGiay > 0` chính xác theo `ffprobe`.

---

## 3. Nâng cấp Đợt 1 — 3 khóa học Nhóm B miễn phí (`#148`, `#19`, `#27`)

Toàn bộ `6` video bài giảng mới đều được tải chính thức từ **Harvard University — CS50x Shorts** (giảng viên Doug Lloyd, giấy phép **`CC BY-NC-SA 4.0`** — hoàn toàn hợp lệ cho khóa học miễn phí `gia = 0 đ`, ghi nguồn đầy đủ), tối ưu bằng `ffmpeg` (`H.264/AAC`, `720p`, `-movflags +faststart`), kèm phụ đề gốc tiếng Anh (`.en.vtt`) và phụ đề tiếng Việt đồng bộ mốc thời gian (`.vi.vtt`), `6` đề kiểm tra ở trạng thái **`DRAFT`** (`30` câu hỏi, `120` lựa chọn, giải thích tiếng Việt) và `5` liên kết `CongCuHocTap`.

| Khóa học | Học phí | Bài học nâng cấp | Video MP4 nội bộ (720p H.264 `+faststart`) | Thời lượng | Phụ đề | Quiz (`DRAFT`) | Công cụ liên kết |
|---|---|---|---|---:|---|---|---|
| **#148** — SQL nền tảng và mô hình dữ liệu quan hệ | `0 đ` | `BH#486` | `c148486a00014d4e9b2f7e8a9c100486.mp4` (`51.2 MB`) | `1399s` | `vi + en` | `#18` (`5` câu) | PostgreSQL (`REQUIRED`), pgAdmin 4 (`RECOMMENDED`) |
| **#19** — Quản trị Hệ điều hành Linux và Lập trình Shell Script cho DevOps | `0 đ` | `BH#83` | `c019083a00014d4e9b2f7e8a9c100083.mp4` (`31.5 MB`) | `1072s` | `vi + en` | `#19` (`5` câu) | Git (`REQUIRED`), Docker (`RECOMMENDED`) |
| **#27** — Nền tảng Lập trình Web: HTML, CSS, JavaScript và HTTP *(cập nhật tiêu đề sạch từ bản nháp; `0` lượt đăng ký, `0` đơn hàng)* | `0 đ` | `BH#123` (HTML)<br>`BH#124` (CSS)<br>`BH#125` (JS)<br>`BH#126` (HTTP) | `c027123a...mp4` (`49.8 MB`)<br>`c027124a...mp4` (`30.7 MB`)<br>`c027125a...mp4` (`47.3 MB`)<br>`c027126a...mp4` (`41.1 MB`) | `1295s`<br>`819s`<br>`1086s`<br>`902s` | `vi + en`<br>`vi + en`<br>`vi + en`<br>`vi + en` | `#20` (`5` câu)<br>`#21` (`5` câu)<br>`#22` (`5` câu)<br>`#23` (`5` câu) | Visual Studio Code (`REQUIRED`) |

---

## 4. Phân loại 4 cấp độ trung thực (8 khóa học có video nội bộ)

Không gộp chung đạt chuẩn kỹ thuật với đã được Chuyên gia kiểm duyệt hợp lệ:

| Khóa học | Video nội bộ | Phụ đề `vi+en` | Quiz | `CONTENT_READY` | `TECHNICAL_PASS` | `APPROVED` (Quyết định chuyên gia cho phiên bản mới) | `LEARNING_READY` (Video + Quiz `APPROVED_ACTIVE`) |
|---|---:|---:|---|---|---|---|---|
| **#191** — Giải thuật sắp xếp và tìm kiếm | `3/3` | `3/3` | `3 APPROVED_ACTIVE` (`15` câu) | Đạt | Đạt (`HTTP 206`) | Đã duyệt | **Sẵn sàng học & kiểm tra** |
| **#181** — Nền tảng Mạng Internet | `3/3` | `3/3` | `3 APPROVED_ACTIVE` (`15` câu) | Đạt | Đạt (`HTTP 206`) | Đã duyệt | **Sẵn sàng học & kiểm tra** |
| **#124** — Python nhập môn | `3/3` | `3/3` | `3 DRAFT` (`15` câu) | Đạt | Đạt (`HTTP 206`) | Chờ Chuyên gia duyệt quiz | Video sẵn sàng; quiz chờ duyệt |
| **#208** — Embedded C | `3/3` | `3/3` | `3 DRAFT` (`15` câu) | Đạt | Đạt (`HTTP 206`) | Chờ Chuyên gia duyệt quiz | Video sẵn sàng; quiz chờ duyệt |
| **#9** — PostgreSQL chuyên sâu (`799.000 đ`, FOSDEM CC BY) | `5/5` | `5/5` | `5 DRAFT` (`25` câu) | Đạt | Đạt (`HTTP 206`) | Chờ Chuyên gia duyệt quiz | Video sẵn sàng; quiz chờ duyệt |
| **#148** — SQL nền tảng *(Đợt 1 GĐ8.1)* | `1/3` | `1/1` | `1 DRAFT` (`5` câu) | Đạt (bài 1) | Đạt (`HTTP 206`) | Chờ Chuyên gia duyệt quiz | Video bài 1 sẵn sàng; quiz chờ duyệt |
| **#19** — Quản trị Linux & Shell Script *(Đợt 1 GĐ8.1)* | `1/5` | `1/1` | `1 DRAFT` (`5` câu) | Đạt (bài 1) | Đạt (`HTTP 206`) | Chờ Chuyên gia duyệt quiz | Video bài 1 sẵn sàng; quiz chờ duyệt |
| **#27** — Nền tảng Lập trình Web *(Đợt 1 GĐ8.1)* | `4/5` | `4/4` | `4 DRAFT` (`20` câu) | Đạt (4 bài cốt lõi) | Đạt (`HTTP 206`) | Chờ Chuyên gia duyệt quiz | 4 video sẵn sàng; quiz chờ duyệt |

---

## 5. Kết quả kiểm chứng trực tiếp & Sao lưu khôi phục

- **Kiểm chứng Streaming & Phụ đề trực tiếp trên `http://127.0.0.1:8000`:** **`10/10 PASS`** (`#191 BH#615`, `#124 BH#414`, `#181 BH#585`, `#208 BH#666`, `#148 BH#486`, `#19 BH#83`, `#27 BH#123..126`) — tất cả trả `HTTP 206 Partial Content` (`video/mp4`), đúng `thoiLuongVideoGiay`, và cả hai track `en.vtt` + `vi.vtt` trả `HTTP 200 WEBVTT`.
- **RBAC Video Stream Ticket:** xác nhận từ chối `ADMIN` (`HTTP 403 Insufficient permissions`), chỉ cấp vé cho Học viên đã ghi danh (`USER`) hoặc Nhà phát triển sở hữu khóa học (`PROVIDER`).
- **Sao lưu đầy đủ GĐ8.1 & Kiểm chứng khôi phục đa loại:**
  - Thư mục sao lưu: `D:\đồ án\backups\edusuggest_g81_batch1_20261211_161541`
  - `DUMP_SHA256`: `44BE0E47F1105DAC2FBB8B63E95C8BAAB4D627C69379A90D16E8329D0FAA4257`
  - Manifest SHA-256: `93` mục (`1` DB dump + `23` MP4 + `46` WebVTT + `23` JSON metadata), sao lưu rời `69` tệp phụ đề & metadata.
  - Khôi phục thật vào DB tạm cô lập `edusuggest_g81_restore_check`: **`a3b4c5d6e7f8 | 48 bảng | 120 khóa | 23 bài MP4 VIDEO | 23 quiz | 115 câu hỏi | 15 liên kết công cụ | 13 đơn hàng | 157 đăng ký` — PASS** (đã xóa DB tạm ngay sau kiểm chứng).
  - Đối chiếu SHA-256 đa loại (`MP4`, `VTT`, `JSON`): **`mp4=True, vtt=True, meta=True` — PASS**.
