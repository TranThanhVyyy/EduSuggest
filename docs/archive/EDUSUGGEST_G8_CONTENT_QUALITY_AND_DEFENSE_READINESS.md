# EDUSUGGEST-UTE — BÁO CÁO GĐ8: CHẤT LƯỢNG NỘI DUNG & SẴN SÀNG BẢO VỆ ĐỒ ÁN

**Ngày hoàn thành:** 2026-12-11  
**Môi trường chính thức:** `D:\đồ án\EduSuggest` · Frontend `http://localhost:5173` · Backend `http://127.0.0.1:8000` · PostgreSQL `EduSuggest`  
**Schema thực tế:** Alembic single head `a3b4c5d6e7f8` · **48 bảng** · Đóng băng UI & tính năng mới (`0` migration, `0` thao tác Git, `0` sửa `.env`, `0` dữ liệu giả)

---

## 1. Kiểm toán chất lượng toàn bộ 120 khóa học (`421` bài học)

| Nhóm phân loại | Số lượng | Chi tiết thực tế từ PostgreSQL `EduSuggest` |
|---|---:|---|
| **Nhóm A — Đạt chuẩn học tập mới hoàn chỉnh** | **2** | `#181` (Nền tảng Mạng Internet), `#191` (Giải thuật sắp xếp & tìm kiếm) — có đề kiểm tra `APPROVED_ACTIVE` (6 đề / 30 câu), học hoàn chỉnh từ bài đầu đến bài cuối |
| **Nhóm B — Nội dung tốt, cần duyệt quiz `DRAFT` hoặc nâng cấp video nội bộ** | **99** | Gồm **3 khóa đã có video MP4 nội bộ + phụ đề + 11 đề `DRAFT`** (`#9` PostgreSQL `799.000 đ` — 5 bài video + 5 đề `DRAFT`; `#124` Python — 3 đề `DRAFT`; `#208` Embedded C — 3 đề `DRAFT`) và **96 khóa `APPROVED/VISIBLE`** có đầy đủ ≥ 3 bài học chi tiết (`12` khóa video ngoài, `84` khóa văn bản) |
| **Nhóm C — Nội dung sơ sài chưa đạt** | **0** | Tất cả 101 khóa công khai đều có mô tả đầy đủ và ≥ 3 bài học văn bản/video |
| **Nhóm D — Chưa duyệt / Chưa công khai** | **19** | `13` khóa `NEEDS_REVISION/HIDDEN` (gồm 9 khóa `#28, #31, #128, #135, #147, #171, #183, #194, #205` chờ Nhà phát triển gửi duyệt lại) và `6` khóa `REJECTED/HIDDEN` |
| **Tổng cộng** | **120** | **`101` công khai (`APPROVED/VISIBLE`), `19` ẩn (`HIDDEN`)** |

---

## 2. Kiểm chứng 5 khóa học trọng tâm, Video nội bộ, Phụ đề, Quiz & Bản quyền

- **Tệp lưu trữ riêng tư (`backend/private_storage`):** `37` tệp MP4 (`2,451.6 MB`), `68` tệp phụ đề WebVTT (Việt–Anh), `160` tệp metadata JSON.
- **Kiểm chứng phát trực tiếp HTTP Range (`#191` — `BH#615`):** `GET /api/learning/lessons/615/video-access` trả stream ticket hợp lệ + `2` track phụ đề (`vi`/`en`); `GET /api/learning/video-stream/{ticket}` với `Range: bytes=0-1023` trả **`HTTP 206 Partial Content`** (`1,024` bytes).
- **Trạng thái 17 bài kiểm tra (`85` câu hỏi):**
  - `6` đề `APPROVED_ACTIVE` (`#181`, `#191`).
  - `11` đề `DRAFT` (`#9`: 5 đề; `#124`: 3 đề; `#208`: 3 đề) — **giữ nguyên trung thực**, không tự kích hoạt bằng SQL; đối với khóa trả phí `#9` (`799.000 đ`), `yeuCauKiemTra=False` nên học viên đã mua vẫn hoàn thành được 5/5 bài học video mà không bị kẹt tiến độ.
- **Lưu ý bản quyền thương mại:**
  - Các video từ Harvard CS50 / MIT OCW mang giấy phép **CC BY-NC-SA** (phi thương mại) chỉ được sử dụng cho các khóa **miễn phí** (`#191`, `#181`, `#124`, `#208` đều có `gia = 0 đ`).
  - Khóa trả phí `#9` (`799.000 đ`) sử dụng bài trình bày FOSDEM (CC BY) — không vi phạm điều khoản phi thương mại NC.
- **Mở rộng lên 20–30 khóa video nội bộ:** Tách thành các đợt 3–5 khóa khi chủ dự án phê duyệt nguồn video có giấy phép rõ ràng và có chuyên gia thật thẩm định; không tạo video sơ sài hay nhúng YouTube để chạy số lượng.

---

## 3. Minh chứng Benchmark thuật toán trên snapshot hiện hành (`834a99ec3a1f90b4`)

### A. Recommendation Engine (TF-IDF + Cosine Similarity)
- **Giao thức đánh giá:** Offline category-relevance trên `43/43` học viên `ACTIVE` (tách biệt rõ với khảo sát người dùng thật; không chỉnh tập nhãn).
- **Chỉ số đo được tại `K=5`:**
  - `Precision@5`: **`0.9767`**
  - `Recall@5`: **`0.5220`**
  - `F1@5`: **`0.6690`**
  - `NDCG@5`: **`0.9850`**
  - `MRR`: **`1.0000`**
  - `Coverage@5`: **`77.2%`** (`78/101`) · `Coverage@10`: **`84.2%`** (`85/101`)
  - `Cold Latency`: **`884.9 ms`** · `Warm Latency`: **`42.2 ms`** · `P95 Latency`: **`48.9 ms`**
  - `Hidden / Private Course Leaks`: **`0`** (`PASS`)

### B. Course Similarity Engine (Cảnh báo trùng nội dung khi biên soạn)
| Kịch bản kiểm thử | Mức cảnh báo | Khóa khớp đầu | Thời gian |
|---|---|---|---:|
| 1. Nội dung giống hệt (`#191`) | `DUPLICATE_REVIEW` | `#191` | `173.3 ms` (cold) |
| 2. Tự loại trừ khi chỉnh sửa (`exclude_course_id=191`) | `NONE` | `None` | `9.1 ms` (warm) |
| 3. Diễn đạt lại (Paraphrase) | `HIGH` | `#191` | `7.9 ms` (warm) |
| 4. Cùng tiêu đề, khác chương trình | `RELATED` | `#191` | `7.9 ms` (warm) |
| 5. Nội dung hoàn toàn không liên quan (Cisco VLAN/OSPF) | `NONE` | `#182` | `8.9 ms` (warm) |

---

## 4. Bộ tài liệu bảo vệ đồ án & Khả năng vận hành / Sao lưu

- **Tài liệu bảo vệ đồ án chuẩn hóa theo 48 bảng thực tế:** [EDUSUGGEST_UTE_DEFENSE_PACKAGE.md](docs/defense/EDUSUGGEST_UTE_DEFENSE_PACKAGE.md) (Kiến trúc tổng thể, ERD 48 bảng theo 5 nhóm nghiệp vụ, Use Case 4 Actor, 3 Sequence Diagram chuẩn Mermaid, mô hình TF-IDF/Cosine & kết quả thực nghiệm).
- **Kịch bản trình diễn 17 bước:** [EDUSUGGEST_G79_FINAL_ACCEPTANCE_REPORT.md](EDUSUGGEST_G79_FINAL_ACCEPTANCE_REPORT.md).
- **Script vận hành chính thức:** `scripts/start_edusuggest_official.ps1`, `scripts/status_edusuggest_official.ps1`, `scripts/stop_edusuggest_official.ps1` (worker tài chính luôn tắt).
- **Sao lưu & Kiểm chứng khôi phục vật lý:** `D:\đồ án\backups\edusuggest_g79_final_20261211_152852` (`DUMP_SHA256: 8C7410EBCB6075DA8B959D274566297D1A3DA7DCA058E3F910DFCBA032C6A7B6`, `266` mục SHA-256). Đã kiểm chứng restore thật DB sang `edusuggest_assign_rehearsal` (`48` bảng, `a3b4c5d6e7f8`) và so khớp SHA-256 vật lý tệp phụ đề VTT (`2bc2c989d0b69a7c`, `match=True`).
- **Baseline kiểm thử (không đổi mã nguồn nghiệp vụ trong GĐ8):** Single-Pass Full Backend Regression **`298/298 PASS`** (`115.49s`), Vite Production Build **`PASS`** (`2.15s`), Live HTTP 206 Range Streaming **`PASS`**.

---

## 5. Công việc cần chủ tài khoản thực hiện & Tồn đọng trung thực

1. **Hoàn thiện & xác minh Chuyên gia thật:** Chủ 7 tài khoản `DRAFT` (đặc biệt `thanhvytk`) cập nhật kinh nghiệm & chuyên môn tại `/reviewer/profile` → Quản trị viên xác minh tại `/admin/reviewers`.
2. **Gửi duyệt lại & Thẩm định thật:** Nhà phát triển gửi duyệt lại 9 khóa `NEEDS_REVISION` (`#28, #31, #128..#205`) và duyệt 11 đề quiz `DRAFT` (`#9, #124, #208`) bằng Chuyên gia đã xác minh.
3. **Nghiệm thu 1 giao dịch Sandbox sau M4:** Sau khi có khóa trả phí được Chuyên gia thật thẩm định và có `QuyenHuongHoaHong`, thực hiện 1 giao dịch VNPAY Sandbox để ghi nhận thực tế bút toán `80% / 5% / 15%`.
4. **Google Authentication (M6):** Bổ sung `GOOGLE_CLIENT_ID` thật vào `.env` khi sẵn sàng nghiệm thu đăng nhập Gmail trực tiếp.
5. **Mở rộng kho video nội bộ lên 20–30 khóa:** Triển khai theo từng đợt 3–5 khóa khi có nguồn học liệu có giấy phép hợp lệ cho từng khóa học.
