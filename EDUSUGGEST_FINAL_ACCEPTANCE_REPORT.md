# EDUSUGGEST-UTE — BÁO CÁO NGHIỆM THU CUỐI CÙNG VÀ ĐÓNG BĂNG ĐỒ ÁN (GĐ9)

**Ngày lập:** 2026-12-11  
**Dự án:** `EduSuggest-UTE` (`D:\đồ án\EduSuggest`)  
**Môi trường chính thức:** Frontend `http://localhost:5173` · Backend `http://127.0.0.1:8000` · PostgreSQL `EduSuggest` · Alembic single head `a3b4c5d6e7f8` · **48 bảng**  
**Trạng thái đóng băng:** **MÃ NGUỒN, SCHEMA VÀ GIAO DIỆN 4 ACTOR ĐÃ ĐÓNG BĂNG · SẴN SÀNG NGHIỆM THU SỐNG CỦA CHỦ TÀI KHOẢN & BẢO VỆ ĐỒ ÁN**

---

## 1. Tóm tắt Kết quả Nghiệm thu GĐ9

| Hạng mục | Phạm vi kiểm chứng | Kết quả thực tế |
|---|---|---|
| **Mục 2 — Hardening mở lại khóa học & Quyền học khi ẩn khóa** | `EduSuggest_phase4_test` (cô lập) | **12/12 PASS** (`test_phase84_reopen_for_revision.py`, `4.29s`) |
| **Full Backend Regression** | `EduSuggest_phase4_test` (cô lập) | **310/310 PASS** (`112.03s`, `0` fail/error/skip/xfail) |
| **Frontend Unit Tests** | `frontend/package.json` | Không cấu hình test runner (`dev`, `build`, `preview`) |
| **Frontend Vite Production Build** | `frontend/` | **PASS** (`1.63s`, `1,930` modules) |
| **Live API Smoke, RBAC, Recommendation, Similarity, Worker, Storage** | `http://127.0.0.1:8000` & `EduSuggest` (read-only) | **15/15 PASS** |
| **Sao lưu phiên bản cuối & SHA-256 Manifest** | `D:\đồ án\backups\edusuggest_g9_final_20261211_234558` | **PASS** (`544` mục SHA-256, `0` secret trong source archive) |
| **Kiểm chứng khôi phục `pg_restore`** | DB tạm `edusuggest_g9_restore_verify` (đã xóa) | **PASS** (`a3b4c5d6e7f8`, `48` bảng, `120` khóa, `421` bài, `26` quiz) |
| **Mục 3 — Hoàn thiện & xác minh `thanhvytk`** | Thao tác sống của chủ tài khoản & Admin | **CHỜ CHỦ TÀI KHOẢN THỰC HIỆN** (hướng dẫn tại Mục 5) |
| **Mục 4 — Nghiệm thu sống khóa `#27`** | Thao tác sống PROVIDER → EXPERT → ADMIN → USER | **CHỜ CHỦ TÀI KHOẢN THỰC HIỆN** (đã xác minh đủ điều kiện) |
| **Mục 5 — Nghiệm thu sống VNPAY Sandbox & M4 (80/5/15)** | Thao tác sống + xác nhận thanh toán Sandbox | **CHỜ CHỦ TÀI KHOẢN XÁC NHẬN** (đã chọn sẵn ứng viên trả phí) |

---

## 2. Lỗi thực tế phát hiện & đã khắc phục trong Mục 2 (không tạo migration, không mở rộng phạm vi)

1. **Khắc phục lỗi mất quyền học của học viên đã sở hữu khóa khi Admin ẩn khóa (`APPROVED + HIDDEN`):**
   - *Nguyên nhân:* `get_user_learning_course`, `update_user_lesson_progress`, `complete_user_lesson`, `get_user_progress` (`backend/service/workflow_service.py`) và `get_active_lesson_quiz_for_learner`, `submit_lesson_quiz` (`backend/service/quiz_service.py`) trước đây gọi `get_user_course` (bắt buộc `trangThaiHienThi == 'VISIBLE'`), khiến học viên đã mua khóa bị chặn khi Admin ẩn khóa khỏi danh mục mới.
   - *Sửa đúng nguyên nhân:* Bổ sung `get_enrolled_learning_course(db, user_id, course_id, for_update=...)` yêu cầu `course.trangThaiDuyet == 'APPROVED'` và `_require_active_enrollment(...)`, cho phép học viên có quyền học `ACTIVE` tiếp tục học, lưu tiến độ, xem video và làm bài kiểm tra kể cả khi khóa đang `HIDDEN`, trong khi người chưa mua vẫn bị chặn `403`/`404`.
2. **Gia cố `reopen_provider_course_for_revision` chống rò rỉ đối soát & đồng bộ cache:**
   - Bổ sung kiểm tra chặn (`409 Conflict`) khi khóa có tác vụ đối soát `TacVuDoiSoatThanhToan` đang mở (`PENDING`/`PROCESSING`/`RETRYING`), ngoại lệ hoàn tiền `HoanTienNgoaiLe` chưa đóng, hoặc giao dịch `ThanhToan` đã thu tiền (`daThuTien=True`) / cần đối soát (`reconciliationStatus='OPEN'`).
   - Bọc `db.commit()` trong `try / except` với `db.rollback()` sạch.
   - Gọi `recommendation_service.invalidate_recommendation_cache()` ngay sau khi chuyển khóa sang `NEEDS_REVISION / HIDDEN`.
3. **Bộ kiểm thử mục tiêu mới (`backend/tests/test_phase84_reopen_for_revision.py` — 12/12 PASS):**
   - Phủ đủ 12 tình huống: PROVIDER không sở hữu (`403`), USER/EXPERT/ADMIN trái quyền (`403`), đơn `PENDING` chưa hết hạn (`409`), đơn `PENDING` đã hết hạn (cho phép), giao dịch đang đối soát/đã thu tiền (`409`), callback thanh toán đến muộn sau mở lại (đi vào đối soát, không cấp quyền học), quyền học `ACTIVE` kể cả học viên đã hoàn thành 100% (`409`), 2 yêu cầu mở lại đồng thời (đúng 1 OK / 1 `409`), đăng ký miễn phí & đặt mua đồng thời với mở lại (loại trừ lẫn nhau qua `FOR UPDATE`), rollback khi lỗi commit, xóa cache gợi ý & ẩn khỏi catalog, và học viên đã mua tiếp tục học bình thường khi Admin ẩn khóa.

---

## 3. Phân biệt Kiểm thử Cô lập với Kiểm chứng Trực tiếp trên `EduSuggest`

### 3.1. Kiểm thử cô lập (trên `EduSuggest_phase4_test` và DB tạm đã xóa)
- **Full Backend Regression:** `310/310 PASS` (`112.03s`), bao gồm toàn bộ các giai đoạn trước + 12 test mới của GĐ8.4/GĐ9.
- **Kiểm chứng luồng mở lại & duyệt lại đầy đủ (DB clone tạm `edusuggest_g84_reopen_test`):** `5/5 PASS` (Fail-Closed `409` trên `#9`; mở lại `#27` → sửa → gửi duyệt → Worker phân công `#39` → `APPROVED` tự kích hoạt `5/5` quiz `APPROVED_ACTIVE` + `QuyenHuongHoaHong ACTIVE` → Admin `VISIBLE`).
- **Kiểm chứng restore sao lưu cuối (`edusuggest_g9_restore_verify`):** `PASS` (`a3b4c5d6e7f8 | 48 bảng | 120 khóa | 421 bài | 26 quiz`).

### 3.2. Kiểm chứng trực tiếp trên môi trường chính thức (100% read-only)
- `GET /api/health`, `/api/courses`, `/api/materials`: **HTTP 200 PASS**.
- `RBAC` chưa đăng nhập (`/api/admin/courses`, `/api/provider/courses/9/reopen-for-revision`, `/api/learning/courses/191`, `/api/expert/assignments`): **HTTP 401 PASS**.
- Đường dẫn nhạy cảm `/media/data/.minio.sys/config/config.json`: **HTTP 404 PASS**.
- Database `EduSuggest`: `a3b4c5d6e7f8`, `48` bảng — nguyên vẹn.
- **Recommendation Engine (TF-IDF + Cosine):** `PASS` (`5` khóa gợi ý cho `linhphuong123`).
- **Course Similarity Engine:** `PASS` (`evaluate_existing_course_similarity` trên `#191`).
- **Private Video Storage Integrity:** `26/26` tệp MP4 tồn tại và hợp lệ trên đĩa (`1,616.1 MB`).
- **Cách ly chuyên gia nghiên cứu:** `13/13` `official_expert_01..13` đang tạm ngừng (`APPROVED` đến `2099-12-31`).
- **Assignment Worker Queue (`prod-assignment-worker-01`):** `0` job `PROCESSING` bị treo.
- **Chính sách hoa hồng M4:** `ChinhSachHoaHong` phiên bản `v1` đang `ACTIVE` (`80.00% / 5.00% / 15.00%`).

---

## 4. Hiện trạng Dữ liệu Nội dung & Sao lưu Cuối cùng

### 4.1. Nội dung học tập & Kiểm tra kiến thức
- **26 video MP4 nội bộ (`1,616.1 MB`):** 7 khóa hoàn thiện `100%` (`#191 3/3`, `#181 3/3`, `#124 3/3`, `#208 3/3`, `#9 5/5`, `#27 5/5`, `#148 3/3`) + `#19` (`1/5`, 4 bài còn lại có kịch bản ghi hình nguyên bản tại `docs/defense/KH19_LINUX_RECORDING_AND_LAB_GUIDE.md`).
- **26 bài kiểm tra (`130` câu hỏi):**
  - `6` đề **`APPROVED_ACTIVE`** (thuộc `#191`, `#181`).
  - `20` đề **`DRAFT`** (thuộc `#9`, `#124`, `#208`, `#27`, `#148`, `#19`) — đạt chuẩn kỹ thuật, **chưa** được Chuyên gia phê duyệt chính thức (không kích hoạt bằng SQL).
- **Minh bạch giấy phép:** Các video thuộc Harvard CS50x / MIT OCW sử dụng giấy phép `CC BY-NC-SA 4.0` (phi thương mại). Việc đặt học phí `0 đ` không mặc nhiên đồng nghĩa đáp ứng điều khoản phi thương mại khi thương mại hóa nền tảng; cần lưu ý khi trình bày bảo vệ.

---

## 6. Phụ lục Cập nhật Nghiệp vụ Course Similarity theo Chủ sở hữu (2026-12-15)

- **Thay đổi phạm vi so sánh:**
  - *Trước:* Xây dựng corpus TF-IDF trên toàn bộ `120` khóa học của hệ thống, dẫn đến việc khóa `#128` (*Git và kỹ năng làm việc với mã nguồn*, thuộc `tranphuctk`, `maNhaCungCap=5`) hiển thị khớp `46,8%` với khóa `#172` (*Git workflow và CI/CD căn bản*, thuộc `fpt_software_academy`, `maNhaCungCap=9`).
  - *Sau:* Truy vấn và xây dựng corpus TF-IDF + cache cô lập hoàn toàn theo `(database, maNhaCungCap)` tại tầng DB (`WHERE k."maNhaCungCap" = :pid`). Khóa `#128` chỉ đối chiếu trong `11` khóa học khác của `tranphuctk` (`evaluatedCorpusSize=11`, `matches=[]`, `hiddenSimilarCount=0`, loại bỏ hoàn toàn `#172`).
- **Kết quả kiểm thử & nghiệm thu:**
  - `backend/tests/test_owner_scoped_course_similarity.py` (TC01–TC14 trên `EduSuggest_phase4_test`): **`14/14 PASS`**.
  - Recommendation Engine non-regression (`test_content_recommendation.py` + `test_recommendation_integration.py`): **`16/16 PASS`** (vẫn gợi ý công khai đa Nhà phát triển).
  - Vite Production Build: **PASS** (`2.04s`, `1,930` modules).
  - Nghiệm thu trực tiếp trên trình duyệt (`tranphuctk`): `/provider/courses/128/edit`, `/provider/courses/create`, `/provider/courses/import-excel` đều **PASS** với ảnh chụp trước/sau tại `docs/qa/final-e2e/screenshots/`.

---

## 7. Phụ lục M7 — Kiểm soát Chuyên môn Nhà phát triển khóa học (2026-12-15)

- **Schema & Migration:** Alembic single head **`b4c5d6e7f8a9`** (`50` bảng, Schema Guard `compatible=True`), áp dụng **Phương án A** (không tự động backfill quyền chuyên môn cho 8 Nhà phát triển hiện hữu; `NhaCungCapDanhMuc = 0` dòng khởi tạo; bảo toàn `120` khóa học, `DonHang #18 PAID`, `DangKyKhoaHoc #260 ACTIVE`, `3` bút toán `PhanChiaDoanhThu`, `26` MP4, `48` VTT, `120` ảnh bìa).
- **Kiểm thử:** `test_phase_m7_provider_specialization.py` (TC01–TC22 + 6 test bảo mật/đồng thời): **PASS 100%** · Full Backend Regression: **341/341 PASS** · Vite Production Build: **PASS** (`1.55s`).
- **Điểm chờ nghiệm thu sống của chủ dự án:** `tranphuctk` tự chọn lĩnh vực thực tế và nhập kinh nghiệm trên `/provider/profile`, sau đó `admin` phê duyệt trực tiếp trên `/admin/provider-applications`.

### 4.2. Bản sao lưu phiên bản cuối (Mục 9)
- **Thư mục:** `D:\đồ án\backups\edusuggest_g9_final_20261211_234558`
- **Thành phần:**
  - `EduSuggest.dump` (`SHA-256: 779ec7ec2934ba820ae0bb795dbe45d58c4c5ece6845c18afbb4a8c4e2861623`) — đã kiểm chứng `pg_restore` thành công.
  - `source_and_docs.zip` (`SHA-256: d1622f033f3e2fa9a2cdb4cda686703a57397b81df063e3d1f0baf814bea073c`) — đã loại trừ toàn bộ `.env*`, `venv`, `node_modules`, `dist`, `.git`, logs.
  - `SHA256SUMS.txt`: `544` bản ghi SHA-256 (gồm `EduSuggest.dump`, `source_and_docs.zip` và `542` tệp video MP4, phụ đề WebVTT, metadata, tài liệu học tập, ảnh bìa và tài liệu bảo vệ).
- Không có mật khẩu, JWT, stream ticket hay khóa bí mật nào trong báo cáo hoặc file nén mã nguồn.

---

## 5. Các bước Nghiệm thu Sống cần Chủ tài khoản / Người kiểm duyệt thực hiện trực tiếp (Mục 3, 4, 5)

Hệ thống giữ nguyên kỷ luật không tự xác minh hồ sơ, không tự phê duyệt khóa học thay Chuyên gia và không tự đánh dấu `PAID` bằng SQL. Chủ dự án thực hiện theo đúng 3 bước sau trên `http://localhost:5173`:

### Bước A — Hoàn thiện & xác minh Chuyên gia `thanhvytk` (Mục 3)
1. Đăng nhập tài khoản **`thanhvytk`** → vào `http://localhost:5173/reviewer/profile`, điền thông tin chuyên môn thật (chọn chuyên môn khớp danh mục **Web Frontend** và **Fullstack Development** / **Lập trình Mobile**), gửi xác minh.
2. Đăng nhập tài khoản **Admin** → vào `http://localhost:5173/admin/reviewers`, duyệt xác minh hồ sơ `thanhvytk` (`VERIFIED`) và gán chuyên môn hoạt động. *(13 chuyên gia nghiên cứu `official_expert_*` vẫn giữ cách ly.)*

### Bước B — Nghiệm thu sống khóa học `#27` (Mục 4)
- Đã xác minh trên `EduSuggest`: khóa **`#27`** (*Nền tảng Lập trình Web: HTML, CSS, JavaScript và HTTP*, `0 đ`, chủ sở hữu `codegym_center`) hiện có **`0` học viên `ACTIVE`**, **`0` đơn chờ thanh toán**, `5/5` video MP4 nội bộ và `5` đề kiểm tra `DRAFT`.
1. Đăng nhập `codegym_center` → mở chi tiết khóa `#27` → nhấn **Mở lại để cập nhật** → kiểm tra `5` video MP4 & `5` đề quiz `DRAFT` → nhấn **Gửi kiểm duyệt**.
2. `prod-assignment-worker-01` tự động phân công cho `thanhvytk`.
3. Đăng nhập `thanhvytk` → tiếp nhận & thẩm định → **Phê duyệt** (hệ thống tự kích hoạt `5/5` quiz sang `APPROVED_ACTIVE` và bật `yeuCauKiemTra=TRUE`).
4. Đăng nhập **Admin** → công khai lại (`VISIBLE`) tại `/admin/visibility`.
5. Đăng nhập Học viên chưa sở hữu → đăng ký học `#27`, kiểm tra phát video MP4, làm quiz bắt buộc và tiến độ hoàn thành.

### Bước C — Nghiệm thu sống Thanh toán VNPAY Sandbox & Phân chia Doanh thu M4 (Mục 5)
- Không mở lại khóa `#9` (đang có `5` học viên `ACTIVE`, hệ thống Fail-Closed `409`).
- **Ứng viên khóa trả phí hiện có đủ điều kiện mở lại (đã xác minh `0` học viên `ACTIVE`, `0` đơn chờ thanh toán, nội dung gốc không vướng `CC BY-NC`):**
  - **`#133`** — *Next.js và PostgreSQL cho sản phẩm web* (`699.000 đ`, chủ sở hữu `codegym_center`, danh mục `Fullstack Development`, `3` bài học).
  - **`#136`** — *Flutter và Dart từ nền tảng đến ứng dụng* (`399.000 đ`, chủ sở hữu `tranphuctk`, danh mục `Lập trình Mobile`, `3` bài học).
1. Mở lại `#133` (hoặc `#136`) bằng tài khoản chủ sở hữu → gửi kiểm duyệt → `thanhvytk` duyệt (tạo `QuyenHuongHoaHong ACTIVE` `5%`) → Admin công khai `VISIBLE`.
2. Đăng nhập một học viên chưa sở hữu khóa → tạo đơn hàng **VNPAY Sandbox** → **chủ dự án tự xác nhận thanh toán Sandbox** trên cổng VNPAY Sandbox (không giao dịch LIVE, không chạy SQL).
3. Xác minh tự động cấp quyền học `ACTIVE`, ghi sổ `PhanChiaDoanhThu` đúng tỷ lệ **80% / 5% / 15%** (lệch `0 đ`) và kiểm tra đồng bộ tại `/provider/sales`, `/reviewer/commissions`, `/admin/commerce`.

---

## 6. Tài liệu Bảo vệ Đồ án đã cập nhật (Mục 10)
- [docs/defense/EDUSUGGEST_UTE_DEFENSE_PACKAGE.md](docs/defense/EDUSUGGEST_UTE_DEFENSE_PACKAGE.md) — Kiến trúc tổng thể, ERD 48 bảng, Use Case 4 Actor, Sequence & Activity Diagrams, TF-IDF & Cosine Similarity (kèm lưu ý minh bạch dữ liệu nghiên cứu & VNPAY Sandbox), Kịch bản demo trực tiếp 4 Actor, Giới hạn & Hướng phát triển tương lai.
- [docs/defense/KH19_LINUX_RECORDING_AND_LAB_GUIDE.md](docs/defense/KH19_LINUX_RECORDING_AND_LAB_GUIDE.md) — Kịch bản ghi hình & thực hành nguyên bản cho 4 bài Linux còn thiếu của KH#19.
