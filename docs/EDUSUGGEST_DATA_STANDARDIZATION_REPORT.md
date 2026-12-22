# EDUSUGGEST-UTE — BÁO CÁO CHUẨN HÓA DỮ LIỆU & GIA CỐ LUỒNG GHI (TRUNG TÂM)

- **Ngày kiểm chứng:** `2026-12-22`
- **Môi trường chính thức:** `D:\đồ án\EduSuggest` · Frontend `http://localhost:5173` · Backend `http://127.0.0.1:8000`
- **PostgreSQL:** `EduSuggest` · Alembic single head `b4c5d6e7f8a9` · **50 bảng**
- **Manifest máy đọc được:** [data_standardization_manifest.json](data_standardization_manifest.json) (`813` đối tượng kiểm kê)
- **Nhật ký giá trị trước/sau theo ID:** [data_standardization_changelog.jsonl](data_standardization_changelog.jsonl) (`10` đợt, `98` bản ghi cập nhật kỹ thuật)
- **Bản sao lưu trước ghi & kiểm chứng restore:**
  - Dump DB: `D:\đồ án\backups\edusuggest_data_std_20261222\EduSuggest.dump` (`0.39 MB`, SHA-256 `A4B6DAF83DA1A64BF85B78C78AB302437D91D79FA4C961F98AA70296F4886F41`)
  - Restore kiểm chứng trên DB cô lập `EduSuggest_phase4_test`: **PASS** (`KhoaHoc=120, BaiHoc=421, BaiKiemTra=26, TaiLieu=242, DangKyKhoaHoc=158, DonHang=19, PhanChiaDoanhThu=3`).

---

## 1. Tổng kiểm kê Đợt 0 & Đối chiếu sau chuẩn hóa

| Đối tượng | Tổng kiểm kê | Đạt chuẩn kỹ thuật sau đợt | Đang chờ quy trình (Provider/Expert/Admin) | Chưa đủ bằng chứng / Rà soát |
| :--- | ---: | ---: | ---: | ---: |
| Khóa học (`KhoaHoc`) | **120** | **120** (`0` lỗi kỹ thuật Nhóm A) | `19` (`13` `NEEDS_REVISION`, `6` `REJECTED`) + `1` `APPROVED|HIDDEN` | `5` khóa có `ngayCapNhat > ngayDuyet` (Nhóm D); `118` khóa cũ chưa có M7 `ACTIVE` (Phương án A) |
| Bài học (`BaiHoc`) | **421** | **421** (`26/26` MP4 khớp FFprobe & có license) | `0` | `0` |
| Đề kiểm tra (`BaiKiemTra`) | **26** (`130` câu, `520` lựa chọn) | **26** (`0` đề rỗng, `0` câu trùng, `0` sai đáp án) | `20` đề `DRAFT` chờ Chuyên gia duyệt | `0` |
| Tài liệu (`TaiLieu`) | **242** (`213` đính kèm, `29` độc lập) | **242** (`0` mất tệp, `0` tệp 0 byte, `0` FK mồ côi) | `16` đính kèm chưa duyệt (`3` `NEEDS_REVISION`, `8` `PENDING`, `5` `REJECTED`) | `0` |
| Tệp vật lý (`media/` + `private_storage/`) | **466** (`120` media + `346` private) | **462** (`120/120` ảnh bìa + `342/342` tệp `EduSuggest` có tham chiếu) | `0` | `4` tệp test trong `private_storage/EduSuggest_phase3_test/` (chờ rà soát, chưa xóa) |

**Dữ liệu nghiệp vụ bảo toàn 100% (trước = sau):**
`DangKyKhoaHoc=158`, `LichSuHocTap=316`, `DonHang=19`, `ChiTietDonHang=19`, `PhanChiaDoanhThu=3`, `DanhGiaKhoaHoc=1`, `DanhGiaChuyenGia=21`, `PhanCongKiemDuyet=8`, `LanLamBaiKiemTra=0`, `NhaCungCapDanhMuc=3`.

---

## 2. Phân loại vấn đề phát hiện (Đợt 0 → Sau Đợt 10)

| Nhóm | Mã lỗi | Đợt 0 | Sau Đợt 10 | Cách xử lý |
| :--- | :--- | ---: | ---: | :--- |
| **A (Kỹ thuật)** | `VIDEO_DURATION_MISMATCH_FFPROBE` (`BH#33..37`, khóa `#9`) | **5** | **0** | Diễn tập & cập nhật đúng giây đo FFprobe (`2965, 2552, 2982, 3062, 3000s`); bảo toàn `6/6` bài hoàn thành |
| **A (Kỹ thuật)** | `COURSE_DURATION_MISMATCH_LESSONS` (`#9`, `#124..#215`) | **93** | **0** | Đồng bộ `KhoaHoc.thoiLuong = SUM(BaiHoc.thoiLuong)` qua 10 đợt giao dịch an toàn |
| **A (Kỹ thuật)** | Tệp mất / 0 byte / FK mồ côi / sai enum / sai `thuTu` | **0** | **0** | Đạt chuẩn ngay từ Đợt 0 |
| **B (Học thuật)** | Thiếu `mucTieu` | **0** | **0** | Đạt chuẩn (`120/120` khóa có mục tiêu) |
| **C (Chờ quy trình)** | `PROVIDER_LEGACY_CATEGORY_UNAUTH` (M7 Phương án A) | **118** | **118** | Giữ nguyên theo Phương án A (không backfill tự động) |
| **C (Chờ quy trình)** | `QUIZ_PENDING_REVIEW_DRAFT` | **20** | **20** | Chờ Chuyên gia kiểm duyệt đúng quy trình (không duyệt bằng SQL) |
| **D (Toàn vẹn)** | `MODIFIED_AFTER_APPROVAL` (`#7, #8, #26, #27, #136`) | **5** | **5** | Ghi nhận chờ đối soát Admin/Expert (đa số là cập nhật `VISIBLE` sau khi duyệt `+4 phút`) |
| **E (Trùng lặp)** | Khóa trùng cùng Provider / câu hỏi trùng / trùng hash | **0** | **0** | Không phát sinh trùng lặp cần hợp nhất |

---

## 3. Nhật ký các đợt thực hiện (WAVE-01 → WAVE-10)

| Đợt | Danh sách `maKhoaHoc` | Số sửa đổi | Trùng hợp nhất | Bảo toàn | Trạng thái |
| :--- | :--- | ---: | ---: | :---: | :---: |
| **Rehearsal** (`EduSuggest_phase4_test`) | `9, 124, 125` | `8` (chạy lại: `0`) | `0` | PASS | **PASS** |
| **WAVE-01** | `9, 124, 125` | `8` (`5` FFprobe + `3` khóa) | `0` | PASS | **DONE** |
| **WAVE-02** | `126..135` | `10` | `0` | PASS | **DONE** |
| **WAVE-03** | `136..145` | `10` | `0` | PASS | **DONE** |
| **WAVE-04** | `146..155` | `10` | `0` | PASS | **DONE** |
| **WAVE-05** | `156..165` | `10` | `0` | PASS | **DONE** |
| **WAVE-06** | `166..175` | `10` | `0` | PASS | **DONE** |
| **WAVE-07** | `176..185` | `10` | `0` | PASS | **DONE** |
| **WAVE-08** | `186..195` | `10` | `0` | PASS | **DONE** |
| **WAVE-09** | `196..205` | `10` | `0` | PASS | **DONE** |
| **WAVE-10** | `206..215` | `10` | `0` | PASS | **DONE** |

---

## 4. Gia cố luồng tạo / sửa / hiển thị & Kiểm thử

1. **Backend ([workflow_service.py](../backend/service/workflow_service.py)):**
   - Bổ sung `_validate_lesson_write_inputs()`: chặn `thoiLuong <= 0` (không cho dùng `0` thay cho chưa xác định) và chặn giả mạo `private://` qua JSON (bắt buộc dùng API upload).
   - Bổ sung `_sync_course_duration_from_lessons()`: tự động đồng bộ `KhoaHoc.thoiLuong = SUM(BaiHoc.thoiLuong)` trong cùng transaction khi tạo, sửa hoặc xóa bài học.
   - Đã kiểm chứng sẵn có: phân quyền M7 `NhaCungCapDanhMuc`, chặn IDOR theo JWT, khóa `for_update=True`, upload allowlist + FFprobe, và `idempotencyKey` + rollback toàn giao dịch cho Excel import ([course_excel_import_service.py](../backend/service/course_excel_import_service.py)).
   - *Giới hạn hiện tại được ghi nhận:* hệ thống chưa tích hợp engine quét mã độc (antivirus) trên file upload.
2. **Frontend ([courseDisplay.js](../frontend/src/utils/courseDisplay.js)):**
   - Chuẩn hóa `formatDurationMinutes()` sang định dạng dễ hiểu (`"13 giờ 30 phút"`, `"6 giờ"`, `"45 phút"`), loại bỏ hiển thị dư thừa kiểu `"810 phút (13,5 giờ)"`.
3. **Kết quả kiểm thử:**
   - Re-run kiểm kê toàn bộ: **0 lỗi kỹ thuật Nhóm A**, **0 trùng lặp Nhóm E**, bảo toàn 100% dữ liệu.
   - Vite Production Build: **PASS** (`2.31s`, `0` lỗi).
   - Targeted Backend Tests (`test_phase_m7_provider_specialization.py` + unit checks hardening): xác nhận bên dưới.

---

## 5. Lưu ý kết luận trung thực

- **Đạt chuẩn kỹ thuật:** `120/120` khóa học, `421/421` bài học, `26/26` quiz, `242/242` tài liệu, `120/120` ảnh bìa, `342/342` tệp riêng tư `EduSuggest`.
- **Chưa kết luận "toàn bộ đạt chuẩn nội dung & kiểm duyệt":** còn `20` đề quiz `DRAFT` chờ Chuyên gia duyệt, `19` khóa ở `NEEDS_REVISION/REJECTED`, `5` khóa `MODIFIED_AFTER_APPROVAL` chờ đối soát, và `4` tệp cũ trong namespace test `EduSuggest_phase3_test/` chờ rà soát.

---

## 6. Chuẩn hóa nghiệp vụ Tài liệu học tập (Material Access & Business Rules)

### 6.1 Phân loại chính xác dữ liệu `TaiLieu` trên `EduSuggest` (`242` bản ghi, `0` mâu thuẫn phạm vi)

| Phạm vi (theo FK thực tế) | Số lượng | Chi tiết trạng thái & lưu trữ | Chính sách áp dụng |
| :--- | ---: | :--- | :--- |
| **Tài liệu độc lập** (`maKhoaHoc IS NULL AND maBaiHoc IS NULL`) | **29** | `29` `APPROVED \| VISIBLE \| PRIVATE` (`private://materials/<id>`) | **Thư viện mở miễn phí**: Khách & Học viên đọc trực tuyến / tải về trực tiếp; không có nút mua/giỏ hàng. |
| **Tài liệu gắn bài học** (`maKhoaHoc IS NOT NULL AND maBaiHoc IS NOT NULL`) | **213** | `197` `APPROVED \| VISIBLE` (`121` external URL + `76` private); `16` chưa duyệt (`3` `NEEDS_REVISION`, `8` `PENDING`, `5` `REJECTED`) | **Theo quyền học `DangKyKhoaHoc = ACTIVE`** của khóa cha (`APPROVED`, kể cả khi Admin ẩn `HIDDEN`). Không xuất hiện trong thư viện công khai `/api/materials` hay gợi ý độc lập; không trả `duongDanTep` cho người chưa có quyền. |
| **Bản ghi bất thường** (`COURSE_ONLY`, `LESSON_ONLY`, mất tệp, giá/đơn bán riêng) | **0** | Không tồn tại cột/bảng bán tài liệu độc lập trong 50 bảng schema | Không cần migration; bảo toàn 100% ID, quyền học, lịch sử và tài chính. |

### 6.2 Các thay đổi đã triển khai & Kiểm chứng bảo mật

1. **Backend — Tập trung hóa chính sách truy cập:**
   - [private_material_service.py](../backend/service/private_material_service.py): thêm `is_standalone_material()`, `is_public_standalone_material()`, `resolve_material_course_id()`, `can_user_read_material()`, `MaterialAuthRequiredError`. Cho phép Khách đọc/tải tài liệu độc lập `APPROVED + VISIBLE`, đồng thời giữ quyền đọc tài liệu bài học cho học viên `ACTIVE` khi khóa `APPROVED` bị Admin ẩn (`HIDDEN`), và chặn tuyệt đối tài liệu chưa duyệt, quyền học `REVOKED`, Provider khác, Expert chưa được phân công.
   - [workflow_repository.py](../backend/repository/workflow_repository.py) & [course_import.py](../backend/api/course_import.py): `list_public_materials()`, `list_standalone_recommendation_materials()` và `GET /api/catalog/summary` (`visibleMaterials`) chỉ lọc tài liệu độc lập (`maKhoaHoc IS NULL AND maBaiHoc IS NULL` → `29` tài liệu thay vì trộn `197` tài liệu khóa học).
   - [workflows.py](../backend/api/workflows.py) & [workflow_service.py](../backend/service/workflow_service.py): `GET /api/materials/{id}/file` hỗ trợ Khách đối với tài liệu độc lập công khai (và trả `401`/`403` cho tài liệu bị bảo vệ); `GET /api/materials/{id}` dùng `get_public_material_with_access()` không rò rỉ `duongDanTep`; `create_provider_material()` và `update_provider_material_by_id()` luôn giữ `DRAFT`/`HIDDEN` khi tạo mới hoặc gỡ liên kết khỏi bài học (không tự công khai).
   - [recommendation_service.py](../backend/service/recommendation_service.py): đồng bộ `_material_corpus_fingerprint()` chỉ hash tập tài liệu độc lập công khai; `recommend_similar_materials()` chỉ chạy trên tài liệu độc lập; `recommend_materials(course_id=...)` bảo toàn quyền cho học viên `ACTIVE` trên khóa `APPROVED + HIDDEN`.
2. **Frontend — Đồng bộ giao diện (không đổi kiến trúc/tài chính):**
   - [MaterialCatalog.vue](../frontend/src/views/user/MaterialCatalog.vue), [MaterialCard.vue](../frontend/src/components/user/MaterialCard.vue), [MaterialDetail.vue](../frontend/src/views/user/MaterialDetail.vue): hiển thị rõ nhãn `Miễn phí`, tách nút **Đọc trực tuyến** & **Tải tài liệu** (hoặc **Mở nguồn**), không có nút mua/giỏ hàng, hiển thị thông báo đăng ký khóa học khi chưa đủ quyền xem tài liệu bài học.
3. **Kết quả kiểm thử cô lập (`EduSuggest_phase4_test`) & Build:**
   - [test_material_access_policy.py](../backend/tests/test_material_access_policy.py): **5/5 PASS** (Khách đọc/tải tài liệu độc lập, chặn bản nháp/ẩn/chưa duyệt, gating khóa miễn phí & trả phí, giữ quyền `ACTIVE` khi khóa `APPROVED + HIDDEN`, thu hồi `REVOKED`, chặn IDOR Provider/Expert, cô lập Recommendation Engine, chống tự công khai khi tạo/gỡ liên kết).
   - [test_phase_m7_provider_specialization.py](../backend/tests/test_phase_m7_provider_specialization.py): **7/7 PASS**.
   - Vite Production Build: **PASS** (`3.23s`, `0` lỗi).

### 6.3 Checklist các mục cần xử lý thủ công theo quy trình (không tự duyệt bằng SQL)

- `16` tài liệu bài học chưa duyệt (`8` `PENDING`, `3` `NEEDS_REVISION`, `5` `REJECTED`): chờ Provider chỉnh sửa và Expert kiểm duyệt theo quy trình.
- `20` đề quiz `DRAFT` và `19` khóa học `NEEDS_REVISION/REJECTED`: chờ Provider/Expert xử lý.
- `5` khóa học `MODIFIED_AFTER_APPROVAL` (`#7, #8, #26, #27, #136`) và `4` tệp cũ tại `private_storage/EduSuggest_phase3_test/`: chờ Admin đối soát.

---

## 7. Kiểm chứng Live sau khi khởi động lại Docker & Thẩm định Nội dung thực tế (Đợt A–C)

### 7.1 Bảng trạng thái từ Checkpoint

| Yêu cầu | Bằng chứng hiện có | Phần chưa hoàn thành | Đợt tiếp theo |
| :--- | :--- | :--- | :--- |
| Môi trường & Dịch vụ live | PG `EduSuggest` (`50` bảng, `b4c5d6e7f8a9`), Frontend `5173` (`200`), Backend `8000` (`200`), Worker `prod-assignment-worker-01` UP | Không | Hoàn tất |
| Kiểm chứng live chính sách tài liệu | Live API: `/api/catalog/summary` (`visibleMaterials=29`), `/api/materials` (`29` độc lập), Khách tải file độc lập `200`, Khách gọi tài liệu bài học `#254` (`duongDanTep=null`, `/file` `401`), tài liệu chưa duyệt `#258` (`404`/`401`), `/api/courses` (`baiHocs=[]`). Cô lập `EduSuggest_phase4_test`: `test_material_access_policy.py` **5/5 PASS** (gồm khóa miễn phí/trả phí, `APPROVED+HIDDEN`, `REVOKED`, IDOR, Recommendation) | Ca cần tạo/thu hồi quyền & ẩn khóa đã kiểm trên DB cô lập (không dựng dữ liệu giả trên DB chính thức) | Hoàn tất |
| Nội dung `120` khóa & `421` bài học | Đọc toàn bộ văn bản: `120/120` đủ mô tả & mục tiêu, `0` khóa rỗng bài, `0` lỗi mã hóa/mojibake; `421/421` bài có nội dung thực (`360` bài `>=400` ký tự, `61` bài `120–399` ký tự, `0` bài rỗng, `0` bài trùng nguyên văn) | `19` khóa `NEEDS_REVISION/REJECTED`, `1` khóa `APPROVED\|HIDDEN`, `5` khóa `MODIFIED_AFTER_APPROVAL` | Chờ quy trình Provider/Expert/Admin |
| Video (`86` bài: `26` nội bộ + `60` YouTube) | `26/26` MP4 nội bộ khớp FFprobe, SHA-256 & metadata bản quyền; `24/26` có phụ đề `.vtt` hợp lệ | `2` bài nội bộ (`BH#487`, `BH#488`, khóa `#148`) thiếu `.vtt`; `60` link YouTube (`12` khóa) chỉ mới xác minh định dạng URL & thời lượng DB, chưa xem toàn bộ video nguồn ngoài | Bổ sung `.vtt` cho `#148`; rà soát định kỳ link YouTube |
| Quiz (`26` đề, `130` câu, `520` lựa chọn) | Đọc toàn bộ `130` câu & `520` lựa chọn: `0` lỗi cấu trúc (`0` câu rỗng/trùng, `130/130` có đúng `1` đáp án `laDapAnDung=True`, `130/130` có `giaiThich`, `0` lượt làm bị ảnh hưởng) | `20` đề `DRAFT` (`#7..#26`) chờ Chuyên gia duyệt (không tự duyệt SQL) | Chờ Expert duyệt đúng luồng |
| Tài liệu (`242` bản ghi: `29` độc lập + `213` đính kèm) | Đọc nội dung toàn bộ `121` tệp riêng tư (`29` độc lập + `92` đính kèm) & phân loại `121` URL ngoài (toàn bộ domain tài liệu chính thức, `0` lỗi mã hóa/sai loại tệp) | **Phát hiện học thuật quan trọng:** `29/29` tài liệu độc lập (`#346..#374`) và `92/92` tệp đính kèm riêng tư là mẫu phiếu tự học ngắn (`630–850` bytes); trong đó nhóm độc lập (`#347..#374`) bị lệch `maDanhMuc` so với tiêu đề (VD `#347` Java → `Web Frontend`, `#350` React → `Lập trình Mobile`, `#351` FastAPI → `Lập trình Game`); `16` tài liệu đính kèm chưa duyệt | Chờ Provider/Admin sửa phân loại & nâng cấp nội dung qua quy trình duyệt |

### 7.2 Phân loại mức độ hoàn thành trung thực (Section 14)

- **Đã kiểm kê toàn bộ:** `120` khóa, `421` bài, `86` video (`26` nội bộ + `60` YouTube), `26` quiz (`130` câu), `242` tài liệu (`29` độc lập + `213` đính kèm).
- **Đã đọc/kiểm tra toàn bộ nội dung văn bản & cấu trúc:** `120/120` khóa, `421/421` bài học, `26/26` quiz (`130/130` câu hỏi & giải thích), `121/121` tệp tài liệu riêng tư (`UTF8_TEXT`), `24/26` tệp phụ đề `.vtt` nội bộ.
- **Chỉ kiểm tra một phần (không tuyên bố đã thẩm định toàn bộ nội dung):** `60` video YouTube ngoài (chỉ kiểm tra URL/thời lượng DB, chưa xem toàn bộ khung hình) và `121` URL tài liệu ngoài (đã xác minh domain chính thức, không tải/lưu trữ bản sao cục bộ).
- **Đã sửa kỹ thuật an toàn:** `98` lỗi thời lượng Nhóm A (`WAVE-01..10`) + chuẩn hóa chính sách truy cập tài liệu & gia cố luồng ghi Backend/Frontend (`0` lỗi kỹ thuật còn lại).
- **Chưa đạt chuẩn chất lượng học thuật / Chờ quy trình người thật:** liệt kê cụ thể tại Mục 7.3 dưới đây (không tự ghi đè nội dung đã duyệt hay tự duyệt bằng SQL).

### 7.3 Bảng thao tác thủ công cần xử lý theo quy trình

| ID | Khóa / bài / quiz / tài liệu | Vấn đề | Đề xuất đã chuẩn bị | Ai cần xử lý | Tài khoản / chủ sở hữu | Màn hình | Các bước cụ thể | Kết quả mong đợi | Ưu tiên |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `TL#347..#374` | `28` tài liệu độc lập (`APPROVED\|VISIBLE`) | Gán sai `maDanhMuc` so với tiêu đề (VD `#347` Java → `Web Frontend`, `#350` React → `Lập trình Mobile`, `#351` FastAPI → `Lập trình Game`) và nội dung là mẫu phiếu tự học ngắn (`~650–850B`) | Đưa về bản chỉnh sửa, gán lại đúng `maDanhMuc` theo chủ đề và thay tệp học liệu chuyên sâu hơn | Provider + Admin + Expert | `official_provider_web`, `tranphuctk`, `provider_demo`, `techmaster_vn`, `vnu_it_center`, `fpt_software_academy`, `codegym_center`, `official_provider_foundations` | Quản lý tài liệu Provider → Hàng đợi duyệt Expert | 1) Admin tạm ẩn nếu cần; 2) Provider mở chỉnh sửa, chọn đúng danh mục & tải tệp mới; 3) Gửi duyệt để Expert duyệt lại | `29/29` tài liệu độc lập khớp danh mục & có giá trị học tập thực chất | **Cao** |
| `TL#258..` (`16` mục) | `16` tài liệu đính kèm chưa duyệt (`8` `PENDING`, `3` `NEEDS_REVISION`, `5` `REJECTED`) | Chưa hoàn tất vòng kiểm duyệt; chưa hiển thị cho học viên | Bổ sung/sửa nội dung theo góp ý Expert (với `NEEDS_REVISION`/`REJECTED`) và xét duyệt các mục `PENDING` | Provider + Expert | Chủ khóa học tương ứng + Expert được phân công (`thanhvytk`…) | Quản lý khóa học Provider / Hàng đợi kiểm duyệt Expert | 1) Provider sửa các mục `NEEDS_REVISION` và gửi lại; 2) Expert mở nhiệm vụ kiểm duyệt và ra quyết định | Hoàn tất vòng kiểm duyệt đúng quy trình | **Trung bình** |
| `BKT#7..#26` | `20` đề quiz `DRAFT` (`#208` x3, `#124` x3, `#9` x5, `#148` x3, `#19` x1, `#27` x5) | Cấu trúc & giải thích đã đạt `100%`, nhưng vẫn ở trạng thái `DRAFT` chưa được Expert kích hoạt | Giữ nguyên trạng thái `DRAFT`, không tự duyệt SQL; thực hiện duyệt qua luồng Expert | Provider + Expert | `tranphuctk` (`#208`), `fpt_software_academy` (`#124, #148`), `techmaster_vn` (`#9, #19`), `codegym_center` (`#27`); Expert `thanhvytk` | Quản lý bài kiểm tra Provider → Kiểm duyệt Expert | 1) Provider kiểm tra đề & gửi duyệt; 2) Expert thẩm định câu hỏi và phê duyệt `APPROVED_ACTIVE` | Quiz được kích hoạt hợp lệ, bảo toàn lịch sử học | **Cao** |
| `BH#487, BH#488` | `2` bài học có video MP4 nội bộ (Khóa `#148`) | Đã có MP4 & metadata bản quyền nhưng thiếu tệp phụ đề `.vtt` | Bổ sung tệp phụ đề `.vtt` khớp timestamp cho `2` video của khóa `#148` | Provider | `fpt_software_academy` | Chỉnh sửa bài học (Khóa `#148`) | Tải lên phụ đề `.vtt` tương ứng cho `BH#487` và `BH#488`, kiểm tra phát trên trình phát video | `26/26` video nội bộ có đầy đủ phụ đề `.vtt` | **Trung bình** |
| `KH` (`19` khóa) | `13` khóa `NEEDS_REVISION` + `6` khóa `REJECTED` | Đang chờ chỉnh sửa nội dung hoặc bị từ chối kiểm duyệt | Rà soát lý do từ chối/yêu cầu sửa và nộp lại vòng duyệt mới | Provider + Expert | Chủ sở hữu từng khóa học | Quản lý khóa học Provider → Kiểm duyệt Expert | 1) Provider xem ghi chú kiểm duyệt; 2) Chỉnh sửa giáo trình/học liệu; 3) Gửi duyệt lại | Khóa đạt chuẩn học thuật trước khi công khai | **Trung bình** |
| `KH#7, #8, #26, #27, #136` | `5` khóa `MODIFIED_AFTER_APPROVAL` | `ngayCapNhat > ngayDuyet` (`+4 phút` đến nhiều ngày sau duyệt, khả năng là đổi `VISIBLE` hoặc cập nhật nhỏ) | Đối chiếu lịch sử chỉnh sửa với phiên bản đã duyệt | Admin / Expert | `admin` / `thanhvytk` | Quản trị khóa học Admin | Kiểm tra lịch sử duyệt và nội dung hiện hành của 5 khóa; nếu có sửa nội dung học thuật thì yêu cầu duyệt lại | Xác nhận tính toàn vẹn phiên bản đã duyệt | **Thấp** |
| `private_storage/EduSuggest_phase3_test/` | `4` tệp kiểm thử cũ (`2` `.bin` + `2` `.json`) | Tệp mồ côi thuộc namespace test cũ `EduSuggest_phase3_test`, không thuộc `EduSuggest` | Chỉ xóa sau khi Admin xác nhận không còn cần cho đối chiếu test Phase 3 | Admin | `admin` | Hệ thống tệp máy chủ | Xác nhận không còn test Phase 3 phụ thuộc rồi dọn thủ công thư mục namespace cũ | Giảm tệp thừa ngoài namespace chính thức | **Thấp** |

---

## 8. Đợt bổ sung WAVE-11: 9 Khóa học Nhóm B & 12 Tài liệu Độc lập Miễn phí (Demo Gợi ý)

- **Bản sao lưu trước đợt:** `D:\đồ án\backups\edusuggest_wave11_group_b_20261222\EduSuggest.dump` (`0.39 MB`, SHA-256 `6024AE51F9A83BAF3AE30F7211F81E0A9D4DECCF4CA41D21B8F661DA3780B661`).
- **Diễn tập & kiểm chứng thuật toán gợi ý cô lập trên `EduSuggest_phase4_test`:** **PASS** (idempotent `12→0` tài liệu & `9→0` quiz; bảo toàn `100%` đăng ký/lịch sử/đơn hàng/doanh thu).
- **Nhật ký thay đổi:** đã ghi thêm `21` bản ghi (`TL#375..#386` + `BKT#27..#35`) vào [data_standardization_changelog.jsonl](data_standardization_changelog.jsonl).

### A. Nhóm khóa học đã hoàn thiện từ trước (9 khóa — BẢO TOÀN TUYỆT ĐỐI, KHÔNG CHỈNH SỬA)

| ID | Tên khóa học | Chủ sở hữu | Hiện trạng học liệu | Trạng thái duyệt | Ghi chú bảo trì riêng |
|---:|---|---|---|---|---|
| `#9` | Quản trị và Tối ưu hóa Cơ sở dữ liệu PostgreSQL Chuyên sâu | `techmaster_vn` | 5 bài, 5 MP4 nội bộ (VTT đầy đủ), 5 quiz `DRAFT` | `APPROVED\|VISIBLE` | 5 quiz chờ Expert duyệt |
| `#19` | Quản trị Hệ điều hành Linux và Lập trình Shell Script cho DevOps | `techmaster_vn` | 5 bài, 1 MP4 nội bộ + 4 YT, 1 quiz `DRAFT` | `APPROVED\|VISIBLE` | Mới hoàn thiện một phần video nội bộ |
| `#27` | Nền tảng Lập trình Web: HTML, CSS, JavaScript và HTTP | `codegym_center` | 5 bài, 5 MP4 nội bộ (VTT đầy đủ), 5 quiz `DRAFT` | `APPROVED\|VISIBLE` | 5 quiz chờ Expert duyệt |
| `#124` | Python nhập môn và tư duy giải quyết bài toán | `fpt_software_academy` | 3 bài, 3 MP4 nội bộ (VTT đầy đủ), 3 quiz `DRAFT` | `APPROVED\|VISIBLE` | 3 quiz chờ Expert duyệt |
| `#136` | Flutter và Dart từ nền tảng đến ứng dụng | `tranphuctk` | Khóa nghiệm thu E2E & VNPay đơn `#18` | `APPROVED\|VISIBLE` | Giữ nguyên tuyệt đối |
| `#148` | SQL nền tảng và mô hình dữ liệu quan hệ | `fpt_software_academy` | 3 bài, 3 MP4 nội bộ (`BH#487,#488` thiếu VTT), 3 quiz `DRAFT` | `APPROVED\|VISIBLE` | Bổ sung 2 `.vtt` + duyệt 3 quiz |
| `#181` | Nền tảng Mạng Internet: DNS, DHCP, Giao thức IP và TCP | `codegym_center` | 3 bài, 3 MP4 nội bộ (VTT), 3 quiz `APPROVED_ACTIVE` | `APPROVED\|VISIBLE` | Sẵn sàng demo |
| `#191` | Giải thuật sắp xếp và tìm kiếm | `official_provider_web` | 3 bài, 3 MP4 nội bộ (VTT), 3 quiz `APPROVED_ACTIVE` | `APPROVED\|VISIBLE` | Sẵn sàng demo |
| `#208` | Lập trình C tầng thấp và Quản lý Bộ nhớ cho Embedded C | `tranphuctk` | 3 bài, 3 MP4 nội bộ (VTT), 3 quiz `DRAFT` | `APPROVED\|VISIBLE` | 3 quiz chờ Expert duyệt |

### B. Danh sách 9 khóa học bổ sung đợt này (ngoài Nhóm A)

| ID | Tên khóa học | Chủ sở hữu | Danh mục & Học phí | Nội dung đã kiểm tra & bổ sung | Kết quả kiểm chứng | Trạng thái duyệt | Việc còn chờ |
|---:|---|---|---|---|---|---|---|
| `#5` | Thiết kế Giao diện UI/UX Hiện đại với React và Next.js | `vnu_it_center` | Web Frontend · `599.000đ` | 5 bài thực chất, 5 video YT, 5 tài liệu chính thức; **bổ sung `BKT#27` (5 câu, `BH#13`, `DRAFT`)** | Cấu trúc quiz PASS, không đổi `yeuCauKiemTra` | Khóa `APPROVED\|VISIBLE`; Quiz `DRAFT` | Expert duyệt `BKT#27` |
| `#6` | Lập trình Web Backend Hiện đại với Python FastAPI và SQLAlchemy | `fpt_software_academy` | Web Backend · `699.000đ` | 5 bài, 5 video YT, 5 tài liệu chính thức; **bổ sung `BKT#28` (5 câu, `BH#18`, `DRAFT`)** | Cấu trúc quiz PASS | Khóa `APPROVED\|VISIBLE`; Quiz `DRAFT` | Expert duyệt `BKT#28` |
| `#8` | Lập trình Backend Toàn diện với Node.js, Express và TypeScript | `provider_demo` | Web Backend · `549.000đ` | 5 bài, 5 video YT, 5 tài liệu chính thức; **bổ sung `BKT#29` (5 câu, `BH#28`, `DRAFT`)** | Cấu trúc quiz PASS | Khóa `APPROVED\|VISIBLE`; Quiz `DRAFT` | Expert duyệt `BKT#29` |
| `#10` | Thiết kế Cơ sở Dữ liệu Quan hệ và Thực hành Truy vấn SQL Chuẩn | `vnu_it_center` | Cơ sở dữ liệu & SQL · **Miễn phí** | 5 bài, 5 video YT, 5 tài liệu chính thức; **bổ sung `BKT#30` (5 câu, `BH#38`, `DRAFT`)** | Cấu trúc quiz PASS | Khóa `APPROVED\|VISIBLE`; Quiz `DRAFT` | Expert duyệt `BKT#30` |
| `#12` | Lập trình Ứng dụng Di động Đa nền tảng với Flutter và Dart | `codegym_center` | Lập trình Mobile · **Miễn phí** | 5 bài, 5 video YT, 5 tài liệu chính thức; **bổ sung `BKT#31` (5 câu, `BH#48`, `DRAFT`)** | Cấu trúc quiz PASS | Khóa `APPROVED\|VISIBLE`; Quiz `DRAFT` | Expert duyệt `BKT#31` |
| `#15` | Nhập môn Khoa học Dữ liệu và Phân tích Dữ liệu với Python Pandas | `vnu_it_center` | Khoa học dữ liệu · **Miễn phí** | 5 bài, 5 video YT, 5 tài liệu chính thức; **bổ sung `BKT#32` (5 câu, `BH#63`, `DRAFT`)** | Cấu trúc quiz PASS; `linhphuong123` đang học | Khóa `APPROVED\|VISIBLE`; Quiz `DRAFT` | Expert duyệt `BKT#32` |
| `#16` | Machine Learning Cơ bản và Ứng dụng Thuật toán Học máy với Scikit-Learn | `fpt_software_academy` | Khoa học dữ liệu · `899.000đ` | 5 bài, 5 video YT, 5 tài liệu chính thức; **bổ sung `BKT#33` (5 câu, `BH#68`, `DRAFT`)** | Cấu trúc quiz PASS | Khóa `APPROVED\|VISIBLE`; Quiz `DRAFT` | Expert duyệt `BKT#33` |
| `#18` | Triển khai CI/CD và Tự động hóa Hạ tầng với Docker và Kubernetes | `provider_demo` | DevOps & CI/CD · `699.000đ` | 5 bài, 5 video YT, 5 tài liệu chính thức; **bổ sung `BKT#34` (5 câu, `BH#78`, `DRAFT`)** | Cấu trúc quiz PASS | Khóa `APPROVED\|VISIBLE`; Quiz `DRAFT` | Expert duyệt `BKT#34` |
| `#192` | Cây, đồ thị và thuật toán duyệt | **`tranphuctk`** (M7 `ACTIVE`) | Cấu trúc dữ liệu & Giải thuật · `399.000đ` | 3 bài thực chất (`0` học viên); **bổ sung `BKT#35` (5 câu, `BH#618`, `DRAFT`)** | Cấu trúc quiz PASS | Khóa `APPROVED\|VISIBLE`; Quiz `DRAFT` | Expert duyệt `BKT#35` |

### C. Danh sách 12 Tài liệu Độc lập Miễn phí Mới (`TL#375..#386` — biên soạn nguyên bản, `maKhoaHoc=NULL, maBaiHoc=NULL`)

Toàn bộ `12` tài liệu được lưu trong `private_storage/EduSuggest/materials/` dưới định dạng UTF-8 Markdown (`text/plain`, `1.6–2.8 KB` nội dung kỹ thuật thực chất kèm ví dụ/bài tập/lời giải — nguồn gốc: *Biên soạn nguyên bản bởi nhóm phát triển EduSuggest-UTE*, chủ sở hữu `tranphuctk`, trạng thái hiện tại **`DRAFT | HIDDEN`** chờ gửi duyệt & Expert phê duyệt):

| ID | Tiêu đề tài liệu độc lập | Loại | Danh mục | Khóa liên quan (báo cáo) | Lý do phù hợp | Trạng thái |
|---:|---|---|---|---|---|---|
| `#375` | Hướng dẫn thực hành Python nền tảng và cấu trúc dữ liệu (List, Dict, Set) | `DOCUMENT` | Lập trình căn bản (`28`) | `#15`, `#6`, `#16` | Kiến thức nền tảng Python trước khi học Pandas, FastAPI, ML | `DRAFT\|HIDDEN` |
| `#376` | Bài tập thực hành làm sạch và phân tích dữ liệu với Python Pandas | `EXERCISE` | Khoa học dữ liệu (`8`) | `#15`, `#16` | Bài tập thực hành CSV + NaN + `groupby` kèm lời giải chuẩn | `DRAFT\|HIDDEN` |
| `#377` | Cẩm nang Scikit-Learn: Pipeline, Cross-Validation và đánh giá mô hình phân loại | `REFERENCE` | Khoa học dữ liệu (`8`) | `#16`, `#15` | Tra cứu chống Data Leakage, Stratified K-Fold, Precision/Recall/F1 | `DRAFT\|HIDDEN` |
| `#378` | Hướng dẫn thiết kế ERD và chuẩn hóa cơ sở dữ liệu quan hệ (1NF đến 3NF) | `DOCUMENT` | Cơ sở dữ liệu & SQL (`6`) | `#10` | Giải thích 1NF–3NF + lược đồ SQL mẫu E-learning | `DRAFT\|HIDDEN` |
| `#379` | Bộ bài tập thực hành truy vấn SQL chuẩn (JOIN, GROUP BY, CTE, Window Function) kèm đáp án | `EXERCISE` | Cơ sở dữ liệu & SQL (`6`) | `#10` | Bài tập thực hành PostgreSQL có giải thích lỗi thường gặp | `DRAFT\|HIDDEN` |
| `#380` | Cẩm nang kiến trúc REST API với Python FastAPI, Pydantic V2 và SQLAlchemy 2.0 | `REFERENCE` | Web Backend (`5`) | `#6` | Tra cứu Layered Architecture, Pydantic V2, Dependency Injection | `DRAFT\|HIDDEN` |
| `#381` | Hướng dẫn xây dựng REST API với Node.js, Express và TypeScript kèm mã nguồn mẫu | `CODE` | Web Backend (`5`) | `#8` | Mã mẫu `tsconfig` Strict Mode & Zod validation middleware | `DRAFT\|HIDDEN` |
| `#382` | Hướng dẫn thực hành React Hooks, Next.js App Router và Server Components | `DOCUMENT` | Web Frontend (`4`) | `#5` | Phân biệt Server/Client Component, cấu trúc `app/` & custom hook | `DRAFT\|HIDDEN` |
| `#383` | Bộ bài tập thực hành Flutter Widgets, Layout và điều hướng màn hình kèm lời giải | `EXERCISE` | Lập trình Mobile (`7`) | `#12` | So sánh Stateless/Stateful, `ListView.builder` & Navigator | `DRAFT\|HIDDEN` |
| `#384` | Cẩm nang viết Dockerfile Multi-Stage và Docker Compose chuẩn sản phẩm | `REFERENCE` | DevOps & CI/CD (`9`) | `#18`, `#6`, `#8` | Tối ưu Layer Cache, Multi-stage Build & bảo mật non-root | `DRAFT\|HIDDEN` |
| `#385` | Hướng dẫn thiết kế CI/CD Pipeline và triển khai Kubernetes cơ bản kèm tệp YAML mẫu | `CODE` | DevOps & CI/CD (`9`) | `#18` | Mẫu Deployment + ReadinessProbe & quy trình CI/CD | `DRAFT\|HIDDEN` |
| `#386` | Tài liệu chuyên sâu Cây, Đồ thị (BFS, DFS, Dijkstra) và bài tập phân tích độ phức tạp | `EXERCISE` | Cấu trúc dữ liệu & Giải thuật (`39`) | `#192` | Bảng so sánh BFS/DFS/Dijkstra + code Python + bài tập đáp án | `DRAFT\|HIDDEN` |

### D. Kết quả kiểm chứng Demo Gợi ý (TF-IDF & Cosine Similarity trên DB cô lập `EduSuggest_phase4_test`)

*(Kiểm chứng kỹ thuật sau khi giả lập duyệt `TL#375..#386` CHỈ trên `EduSuggest_phase4_test` — không hardcode, không sửa thuật toán, không bơm từ khóa):*

1. **Kịch bản 1 — Học viên học Python Pandas (`#15`):**
   - Khóa gợi ý top: `#155` *Quy trình Khoa học dữ liệu với Python* (`0.6772`), `#151` *Python Pandas cho phân tích dữ liệu* (`0.4225`), `#16` *Machine Learning với Scikit-Learn* (`0.4043`).
   - Tài liệu độc lập gợi ý top: **#1 (`0.7140`)** *Bài tập thực hành làm sạch và phân tích dữ liệu với Python Pandas* (`#376`); **#2 (`0.3788`)** *Cẩm nang Scikit-Learn* (`#377`); **#4 (`0.1445`)** *Python nền tảng* (`#375`).
2. **Kịch bản 2 — Học viên học SQL Chuẩn (`#10`):**
   - Khóa gợi ý top: `#148` *SQL nền tảng* (`0.6856`), `#9` *PostgreSQL Chuyên sâu* (`0.5992`), `#11` *MySQL & Indexing* (`0.5884`).
   - Tài liệu độc lập gợi ý top: **#1 (`0.6655`)** *Bộ bài tập SQL chuẩn (JOIN, GROUP BY, CTE, Window Function)* (`#379`); **#2 (`0.6073`)** *Thiết kế ERD & chuẩn hóa 1NF–3NF* (`#378`).
3. **Kịch bản 3 — Học viên chuyển sang DevOps / Docker & Kubernetes (`#18`):**
   - Khóa gợi ý top: `#173` *Docker từ image đến Compose* (`0.6437`), `#172` *Git workflow & CI/CD* (`0.5902`), `#20` *Terraform & AWS* (`0.5901`).
   - Tài liệu độc lập gợi ý top: **#1 (`0.5806`)** *Hướng dẫn thiết kế CI/CD & Kubernetes YAML* (`#385`); **#2 (`0.5398`)** *Cẩm nang Dockerfile Multi-Stage & Compose* (`#384`).
4. **Kịch bản 4 — Tài khoản thật `linhphuong123` (dữ liệu đăng ký thật hiện có):**
   - Tài liệu độc lập gợi ý top: **#1 (`0.1865`)** *Cây, Đồ thị BFS/DFS/Dijkstra* (`#386`), **#2 (`0.1640`)** *Bài tập Pandas* (`#376`), **#5 (`0.1351`)** *Python nền tảng* (`#375`).

### E. Thao tác người thật cần thực hiện để đưa WAVE-11 lên Live

1. **Provider `tranphuctk` (`http://localhost:5173/provider/materials`):** Mở danh sách tài liệu của tôi → chọn `TL#375..#386` (`DRAFT`) → xem trước nội dung → bấm **Gửi kiểm duyệt**.
2. **Expert `thanhvytk` (`http://localhost:5173/reviewer/queue`):** Nhận nhiệm vụ kiểm duyệt cho `TL#375..#386` (và các quiz `BKT#27..#35` khi được gửi) → đọc nội dung thực tế → bấm **Phê duyệt (`APPROVED`)**.
3. **Nghiệm thu Live (`linhphuong123` & Khách):** Sau khi Expert phê duyệt, kiểm tra `/materials` tăng từ `29` lên `41` tài liệu độc lập miễn phí, Khách đọc/tải được ngay, và `/dashboard` / `/recommendations` của `linhphuong123` hiển thị cả khóa học và tài liệu độc lập mới theo tín hiệu thật.
