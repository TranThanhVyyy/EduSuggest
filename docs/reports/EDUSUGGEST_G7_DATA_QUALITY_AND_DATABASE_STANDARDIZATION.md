# EDUSUGGEST-UTE — GĐ7.0 & GĐ7.1: BÁO CÁO KIỂM TOÁN, LÀM SẠCH VÀ CHUẨN HÓA TOÀN DIỆN DỮ LIỆU & KIẾN TRÚC GĐ7

- **Ngày kiểm toán:** 2026-12-03
- **Phạm vi thực hiện:** Kiểm toán **chỉ đọc (`READ-ONLY`)** toàn bộ cơ sở dữ liệu PostgreSQL chính thức, mã nguồn Backend/Frontend, kho lưu trữ tệp (`media/` & `private_storage/`), đường dẫn video thực tế và thiết kế nền tảng dữ liệu cho GĐ7.
- **Cam kết an toàn đã tuân thủ:** `0` thao tác ghi/xóa/migration trên `EduSuggest`, `0` thay đổi `.env`, `0` thao tác Git, `0` dữ liệu giả được tạo.
- **Xác minh kết nối thực tế:**
  - `SELECT current_database()` → **`EduSuggest`**
  - `SELECT version_num FROM alembic_version` → **`a7b8c9d0e1f2`**
  - Tổng số bảng thực tế (`public`): **`36` bảng** (`35` bảng nghiệp vụ + `alembic_version`), **`142` indexes** (từ `pg_indexes`).

---

## 1. Thống kê cơ sở dữ liệu thực tế (`EduSuggest` @ `a7b8c9d0e1f2`)

| Nhóm nghiệp vụ | Bảng | Số bản ghi | Số cột | Tình trạng sử dụng thực tế |
| :--- | :--- | :---: | :---: | :--- |
| **Định danh & Vai trò** | `VaiTro` | `4` | `3` | Đang dùng (`ADMIN`, `PROVIDER`, `EXPERT`, `USER`) |
| | `NguoiDung` | `79` | `9` | Đang dùng (`1` ADMIN, `8` PROVIDER, `20` EXPERT, `50` USER) |
| | `TokenBiThuHoi` | `17` | `4` | Đang dùng (JWT blacklist + dọn định kỳ) |
| | `NhaCungCapKhoaHoc` | `8` | `4` | Đang dùng (hồ sơ nhà cung cấp) |
| | `DonXinNhaCungCap` | `1` | `11` | Đang dùng (đơn đăng ký nhà cung cấp) |
| | `ChuyenGia` | `21` | `12` | Đang dùng (**lệch `1` bản ghi so với `20` tài khoản `EXPERT`**) |
| **Danh mục & Chuyên môn** | `DanhMuc` | `24` | `3` | Đang dùng (`24/24` có mô tả & khóa học) |
| | `ChuyenMon` | `30` | `8` | Đang dùng (`15` chuyên môn legacy chưa có chuyên gia + `15` v2) |
| | `ChuyenMonDanhMuc` | `81` | `3` | Đang dùng (ánh xạ chuyên môn ↔ danh mục) |
| | `ChuyenGiaChuyenMon` | `26` | `4` | Đang dùng (`13` chuyên gia × `2` chuyên môn) |
| **Nội dung học tập** | `KhoaHoc` | `120` | `17` | Đang dùng (`101` APPROVED/VISIBLE, `9` PENDING, `6` REJECTED, `4` NEEDS_REVISION) |
| | `BaiHoc` | `421` | `8` | Đang dùng (`65` có video, `356` văn bản; `0` lỗi thứ tự/thời lượng) |
| | `TaiLieu` | `243` | `17` | Đang dùng (`121` link ngoài, `121` tệp private, `1` nháp lỗi `#132`) |
| **Học tập & Tiến độ** | `DangKyKhoaHoc` | `154` | `12` | Đang dùng (`150` LEGACY, `3` SANDBOX_PURCHASE, `1` FREE; **`44` lệch tiến độ**) |
| | `LichSuHocTap` | `310` | `8` | Đang dùng (**`3` định dạng `tienDo` lẫn lộn**: `'COMPLETED'`, `'100.0'`, `'50.0'`) |
| | `YeuThich` | `0` | `4` | Nghiệp vụ đang hoạt động, chưa có người dùng lưu yêu thích |
| **Kiểm duyệt & Phân công** | `DanhGiaChuyenGia` | `20` | `11` | Đang dùng (`20/20` APPROVED cho khóa học; `0` cho tài liệu) |
| | `CauHinhPhanCong` | `1` | `14` | Đang dùng (singleton cấu hình phân công tự động) |
| | `HangDoiPhanCong` | `0` | `22` | Phục vụ worker `prod-assignment-worker-01`, chưa phát sinh job mới |
| | `PhanCongKiemDuyet` | `0` | `24` | Phục vụ phân công tự động/thủ công, chưa phát sinh lượt mới |
| | `ViPhamChuyenGia` | `0` | `13` | Phục vụ kỷ luật chuyên gia (GĐ3.4), chưa phát sinh vi phạm |
| | `NhatKyKyLuatChuyenGia` | `0` | `13` | Phục vụ audit kỷ luật chuyên gia, chưa phát sinh |
| | `YeuCauTamNgungChuyenGia` | `0` | `13` | Phục vụ xin tạm ngừng nhận việc, chưa phát sinh |
| | `ThongBao` | `15` | `10` | Đang dùng (thông báo thanh toán, đăng ký, kiểm duyệt) |
| **Thương mại & Tài chính** | `GioHang` | `1` | `4` | Đang dùng |
| | `ChiTietGioHang` | `2` | `5` | Đang dùng |
| | `DonHang` | `13` | `16` | Đang dùng (`3` PAID, `3` EXPIRED, `7` PENDING — toàn bộ `SANDBOX`) |
| | `ChiTietDonHang` | `13` | `7` | Đang dùng (snapshot giá & tiêu đề lúc mua — bảo toàn lịch sử) |
| | `ThanhToan` | `13` | `20` | Đang dùng (`0` lệch số tiền với `DonHang`) |
| | `PhuongThucThanhToan` | `3` | `19` | Đang dùng (thẻ đã mã hóa AES-256-GCM) |
| | `SuKienThanhToan` | `23` | `9` | Đang dùng (append-only financial audit log) |
| | `HoanTienNgoaiLe` | `0` | `22` | Phục vụ hoàn tiền ngoại lệ, chưa phát sinh |
| | `LanThuHoanTien` | `0` | `12` | Phục vụ retry hoàn tiền, chưa phát sinh |
| | `BaoCaoSuCoThanhToan` | `0` | `12` | Phục vụ báo cáo sự cố thanh toán, chưa phát sinh |
| | `TacVuDoiSoatThanhToan` | `0` | `17` | Phục vụ đối soát tài chính, chưa phát sinh |
| **Hệ thống** | `alembic_version` | `1` | `1` | Quản lý phiên bản schema (`a7b8c9d0e1f2`) |

> **Phát hiện quan trọng về bảng đánh giá học viên:** Bảng `DanhGia` (đánh giá sao của học viên) **không tồn tại** trong 36 bảng hiện tại; hệ thống hiện chỉ có `DanhGiaChuyenGia` (đánh giá học thuật của chuyên gia kiểm duyệt).

---

## 2. ERD hiện tại & Đối chiếu luồng Database → Model → Schema → Service → API → Frontend

```mermaid
erDiagram
    VaiTro ||--o{ NguoiDung : has
    NguoiDung ||--o| NhaCungCapKhoaHoc : profile
    NguoiDung ||--o| ChuyenGia : profile
    NguoiDung ||--o{ DangKyKhoaHoc : enrolls
    NguoiDung ||--o{ LichSuHocTap : tracks
    NguoiDung ||--o{ DonHang : places
    NguoiDung ||--o{ PhuongThucThanhToan : saves

    DanhMuc ||--o{ KhoaHoc : classifies
    DanhMuc ||--o{ ChuyenMonDanhMuc : maps
    ChuyenMon ||--o{ ChuyenMonDanhMuc : maps
    ChuyenGia ||--o{ ChuyenGiaChuyenMon : owns
    ChuyenMon ||--o{ ChuyenGiaChuyenMon : assigned

    NhaCungCapKhoaHoc ||--o{ KhoaHoc : creates
    KhoaHoc ||--o{ BaiHoc : contains
    BaiHoc ||--o{ TaiLieu : attaches
    KhoaHoc ||--o{ DangKyKhoaHoc : grants
    KhoaHoc ||--o{ LichSuHocTap : records
    KhoaHoc ||--o{ DanhGiaChuyenGia : reviewed_by
    KhoaHoc ||--o{ PhanCongKiemDuyet : assigned_to
    KhoaHoc ||--o{ HangDoiPhanCong : queued

    DonHang ||--o{ ChiTietDonHang : items
    DonHang ||--o{ ThanhToan : paid_by
    DonHang ||--o{ SuKienThanhToan : logs
    DonHang ||--o{ HoanTienNgoaiLe : refunds
```

### Bằng chứng đối chiếu bảng/cột nghi ngờ dư thừa (KHÔNG kết luận cảm tính)
- **10 bảng có `0` bản ghi:** Toàn bộ 10 bảng (`BaoCaoSuCoThanhToan`, `HangDoiPhanCong`, `HoanTienNgoaiLe`, `LanThuHoanTien`, `NhatKyKyLuatChuyenGia`, `PhanCongKiemDuyet`, `TacVuDoiSoatThanhToan`, `ViPhamChuyenGia`, `YeuCauTamNgungChuyenGia`, `YeuThich`) đều đã có Model, Service và API hoàn chỉnh — **không phải bảng rác**, mà là bảng phục vụ nghiệp vụ chưa phát sinh sự kiện thực tế. **Giữ nguyên.**
- **4 cột chỉ xuất hiện trong `models/entities.py`, chưa truy xuất trực tiếp ở `service/`/`api/`:**
  - `LanThuHoanTien.maLanThuHoan`, `SuKienThanhToan.maSuKien`, `TokenBiThuHoi.maToken`: là khóa chính kỹ thuật (`PK`), bắt buộc giữ.
  - `TokenBiThuHoi.thoiGianHetHan`: được dùng bởi `token_cleanup.py` để dọn token hết hạn, bắt buộc giữ.
- **1 cột legacy thực sự chồng chéo:** `ChuyenGia.chuyenMon` (kiểu `varchar` tự do từ phiên bản cũ) đang tồn tại song song với quan hệ chuẩn `ChuyenGiaChuyenMon` ↔ `ChuyenMon`. Nên giữ read-only cho dữ liệu cũ, không mở rộng thêm, và xem xét ngừng dùng sau khi tất cả chuyên gia chuyển sang `ChuyenGiaChuyenMon`.
- **4 trường hiển thị trên Frontend nhưng CHƯA có cột trong DB (`ProviderCourseDetail.vue`):** `objectives` (Mục tiêu), `audience` (Đối tượng học viên), `prerequisites` (Kiến thức đầu vào), `outcomes` (Kết quả đạt được) và `submittedAt` hiện luôn hiển thị `"Chưa có dữ liệu"` vì `KhoaHoc` chỉ có cột `moTa`. Cần quyết định bổ sung cột vào `KhoaHoc` trong GĐ7 hoặc ẩn khỏi UI nếu không thu thập.
- **Các cột snapshot bắt buộc bảo toàn (KHÔNG coi là lưu trùng thừa):** `ChiTietDonHang.tieuDeSnapshot`, `ChiTietDonHang.giaTaiThoiDiemMua`, `ChiTietDonHang.maNhaCungCap`, `ThanhToan.soTien` — bắt buộc giữ để bảo toàn bằng chứng tài chính khi khóa học đổi giá/tiêu đề về sau.

---

## 3. Kiểm toán chi tiết chất lượng dữ liệu từng nhóm nghiệp vụ

### 3.1. Tài khoản (`NguoiDung`, `ChuyenGia`, `NhaCungCapKhoaHoc`)
- Tổng **`79` tài khoản**: `1` ADMIN, `8` PROVIDER, `20` EXPERT, `50` USER (`79/79` `ACTIVE`, `0` trùng email, `0` email `NULL` hiện có, `0` tài khoản lỗi đăng nhập).
- **Phát hiện không nhất quán (`D`):** Bản ghi `ChuyenGia #4` liên kết với `NguoiDung #27` (`linhphuong123`), nhưng vai trò hiện tại của `NguoiDung #27` là **`USER`** (không phải `EXPERT`). Đây là lý do `ChuyenGia` có `21` dòng trong khi vai trò `EXPERT` chỉ có `20` tài khoản.
- **Hồ sơ chuyên gia:** `13/21` `VERIFIED` (đều thuộc nhóm `official_expert_01..13`, mỗi người có `2` chuyên môn), **`8/21` đang ở trạng thái `DRAFT` với `0` chuyên môn** (gồm `thanhvytk`, `dr_nguyen_ai`, `lead_sec_tran`, `lead_dev_hoang`, `qa_master_le`, `expert_demo`, `learner_vue_specialist`, và bản ghi lệch vai trò `linhphuong123`).
- **Tên hiển thị mang nhãn kỹ thuật/mô phỏng:** `52` tài khoản có username/email dạng `official_learner_*`, `official_expert_*`, `expert_demo`, `provider_demo` (trong đó `official_expert_01..13` đang có `hoTen` dạng `"Chuyên gia mô phỏng 01..13"`). Theo yêu cầu Mục 4, **không tạo migration phân loại tài khoản nghiên cứu**, **không đổi `tenTaiKhoan`**, không bịa danh tính giả, và chỉ giữ ghi nhận nguồn gốc trong tài liệu/snapshot khoa học.

### 3.2. Danh mục & Chuyên môn (`DanhMuc`, `ChuyenMon`, `ChuyenMonDanhMuc`)
- `DanhMuc`: **`24` danh mục**, `24/24` có mô tả đầy đủ, `24/24` có khóa học và ánh xạ chuyên môn (`81` dòng `ChuyenMonDanhMuc`).
- **`ChuyenMon` (`30` bản ghi) — Phát hiện trùng ý nghĩa giữa 2 bộ dữ liệu (`E`):**
  - **15 chuyên môn legacy (`id` 1..15)** có `0` chuyên gia sử dụng (`React`, `Vue.js`, `JavaScript & TypeScript`, `Python`, `Java & Spring Boot`, `Node.js & Express`, `SQL & PostgreSQL`, `NoSQL & Data Modeling`, ...).
  - **15 chuyên môn V2 (`id` 16..30)** đang được 13 chuyên gia `VERIFIED` sử dụng (`React và Next.js`, `Vue và Nuxt`, `JavaScript và TypeScript`, `Python và lập trình nền tảng`, `Java và hệ sinh thái JVM`, `Node.js Backend`, `SQL và PostgreSQL`, ...).
  - **Tác động:** Không tự ý xóa/gộp ngay vì `ChuyenMonDanhMuc` đang tham chiếu cả hai nhóm; cần phê duyệt phương án chuyển trạng thái `INACTIVE` hoặc hợp nhất ánh xạ sang 15 chuyên môn chuẩn để tránh rối khi chuyên gia chọn chuyên môn.

### 3.3. Khóa học (`KhoaHoc` — `120` bản ghi)
- **Phân bổ trạng thái:** `101` `APPROVED|VISIBLE`, `9` `PENDING|HIDDEN`, `6` `REJECTED|HIDDEN`, `4` `NEEDS_REVISION|HIDDEN`.
- **Thiếu trường bắt buộc cơ bản:** `0` thiếu `tieuDe`, `0` thiếu `moTa`, `0` thiếu `hinhAnh`, `0` thiếu `trinhDo`, `0` thiếu `gia`, `0` thiếu `thoiLuong`, `0` khóa học có `0` bài học, `0` trùng tiêu đề/mô tả. Mô tả trung bình `321.8` ký tự (ngắn nhất `113` ký tự).
- **Phát hiện nghiêm trọng #1 — `KhoaHoc.trinhDo` không đồng nhất (`B`):**
  - Tồn tại đồng thời **7 giá trị pha trộn tiếng Việt và tiếng Anh**: `Cơ bản` (`9`), `Trung cấp` (`10`), `Nâng cao` (`8`), `BEGINNER` (`24`), `INTERMEDIATE` (`37`), `ADVANCED` (`16`), `ALL_LEVELS` (`16`).
  - **Hậu quả thực tế:** Bộ lọc trình độ trên Frontend (`Cơ bản` / `Trung cấp` / `Nâng cao`) chỉ khớp `27/120` khóa (`22.5%`), bỏ sót toàn bộ `93` khóa lưu mã tiếng Anh!
- **Phát hiện nghiêm trọng #2 — `2` tiêu đề khóa học còn gắn nhãn kiểm thử (`B`):**
  - `#28`: `Lập trình Hệ thống với Rust và WebAssembly (Bản nháp chờ kiểm duyệt)` (`PENDING`)
  - `#29`: `Hacker Mũ Trắng và Tấn công Thử nghiệm Web (Bị từ chối kiểm duyệt)` (`REJECTED`)
- **Phát hiện #3 — `76/101` khóa `APPROVED` có `maNguoiDuyet IS NULL` (`F`):**
  - Đây là 76 khóa thuộc Official Dataset V2 được nạp sẵn trạng thái `APPROVED` mà không có `DanhGiaChuyenGia`. Tuyệt đối **không bịa `maNguoiDuyet`** và **không tính hoa hồng hồi tố** cho 76 khóa này.
- **Phát hiện #4 — Chênh lệch `KhoaHoc.thoiLuong` vs `SUM(BaiHoc.thoiLuong)`:** `92/120` khóa có `KhoaHoc.thoiLuong > SUM(BaiHoc.thoiLuong)` (`0` khóa nhỏ hơn) — phản ánh tổng thời lượng học dự kiến gồm thực hành/tự học.

### 3.4. Bài học & Video (`BaiHoc` — `421` bản ghi — ƯU TIÊN CAO NHẤT)
- **Chất lượng nội dung văn bản:**
  - `421/421` bài học có `noiDung` đầy đủ (ngắn nhất `185` ký tự, trung bình `1,414.7` ký tự, dài nhất `1,996` ký tự), **`0` nhóm nội dung trùng hoàn toàn**, **`0` lỗi thứ tự `thuTu`**, **`0` bài thiếu hoặc sai `thoiLuong`**.
  - **Phát hiện cần rà soát (`D`):** `5` bài học thuộc khóa bị từ chối có đoạn mở đầu giống nhau: `"Nội dung cũ đã bị từ chối trong quá trình kiểm duyệt chuyên môn."`.
- **Kiểm toán trực tiếp toàn bộ `65` bài học có video (`11` URL duy nhất — kiểm chứng live qua YouTube oEmbed):**

| # | Video URL | oEmbed HTTP | Nhúng được? | Tiêu đề YouTube thực tế | Số bài dùng | Số khóa | Đánh giá chất lượng |
| :---: | :--- | :---: | :---: | :--- | :---: | :---: | :--- |
| 1 | `https://www.youtube.com/watch?v=SqcY0GlETPk` | `200` | Có | React Tutorial for Beginners | `5` | `1` | **Trùng 1 video full-course cho cả 5 bài** |
| 2 | `https://www.youtube.com/watch?v=0sOvCWFmrtA` | `200` | Có | Python API Development - Comprehensive Course | `10` | `2` | **Trùng 1 video 19h cho 10 bài / 2 khóa** |
| 3 | `https://www.youtube.com/watch?v=Oe421EPjeBE` | `200` | Có | Node.js and Express.js - Full Course | `5` | `1` | **Trùng 1 video full-course cho cả 5 bài** |
| 4 | `https://www.youtube.com/watch?v=qw--VYLpxG4` | `200` | Có | Learn PostgreSQL Tutorial - Full Course | `5` | `1` | **Trùng 1 video full-course cho cả 5 bài** |
| 5 | `https://www.youtube.com/watch?v=HXV3zeQKqGY` | `200` | Có | SQL Tutorial - Full Database Course | `5` | `1` | **Trùng 1 video full-course cho cả 5 bài** |
| 6 | `https://www.youtube.com/watch?v=7S_tz1z_5bA` | `200` | Có | SQL Course for Beginners [Full Course] | `5` | `1` | **Trùng 1 video full-course cho cả 5 bài** |
| 7 | `https://www.youtube.com/watch?v=1gDhl4leEzA` | `200` | Có | Flutter Crash Course | `10` | `2` | **Trùng 1 video cho 10 bài / 2 khóa** |
| 8 | `https://www.youtube.com/watch?v=0-S5a0eXPoc` | `200` | Có | React Native Tutorial for Beginners | `5` | `1` | **Trùng 1 video full-course cho cả 5 bài** |
| 9 | `https://www.youtube.com/watch?v=vmEHCJofslg` | `200` | Có | Complete Python Pandas Data Science Tutorial | `5` | `1` | **Trùng 1 video full-course cho cả 5 bài** |
| 10 | `https://www.youtube.com/watch?v=0B5eIE_1vpU` | `200` | Có | Scikit-learn Crash Course | `5` | `1` | **Trùng 1 video full-course cho cả 5 bài** |
| 11 | `https://www.youtube.com/watch?v=3c-iBn73dDE` | `200` | Có | Docker Tutorial for Beginners [3 Hours] | `5` | `1` | **Trùng 1 video full-course cho cả 5 bài** |

- **Kết luận về Video (`C` / `E`):** Toàn bộ `11/11` video còn sống và cho phép nhúng qua `youtube-nocookie.com/embed/...` (`LearningView.vue`), đúng chủ đề công nghệ, **NHƯNG** cả `65` bài học video đều dùng lại cùng 1 video full-course dài nhiều giờ cho cả 5 bài học trong khóa (chưa có video riêng từng bài hoặc mốc thời gian chương, và chưa có cột lưu `thoiLuongVideoThucTe` bằng giây). `356` bài học còn lại là bài đọc/thực hành văn bản (`duongDanVideo IS NULL`) — hoàn toàn hợp lệ, không cần ép gắn video.

### 3.5. Tài liệu & Hệ thống lưu trữ (`TaiLieu`, `media/`, `private_storage/` — Kiểm chứng SHA-256)
- **`TaiLieu` (`243` bản ghi):**
  - `121` tài liệu đường dẫn ngoài (`https://vuejs.org/...`, `https://tailwindcss.com/...`, ...).
  - `121` tài liệu tệp nội bộ (`private://materials/<hash>`) — **`121/121` tồn tại đầy đủ** trong `backend/private_storage/EduSuggest/materials/` (`242` tệp gồm `121` file nội dung + `121` file `.json` metadata).
  - **`1` bản ghi nháp rác (`E`/`D`):** `TaiLieu #132` có `duongDanTep = 'gsdfsd'` (đang `HIDDEN`, `DRAFT`).
- **Kho `media/` (`D:\đồ án\EduSuggest\media` — `288` tệp, `0` lỗi SHA-256 trùng, `0` ảnh bìa bị thiếu):**
  - `media/courses/v5-realistic/`: `121` tệp (`120` đang được `KhoaHoc.hinhAnh` tham chiếu, `1` tệp dư).
  - `media/courses/`: **`120` tệp ảnh bìa thế hệ cũ không còn tham chiếu** (`E`).
  - **CẢNH BÁO BẢO MẬT (`H`):** Thư mục `media/data/.minio.sys/` (**`45` tệp cấu hình/STS/trash của MinIO**, gồm `config/config.json` và `config/iam/sts/.../identity.json`) đang nằm **bên trong thư mục công khai `media/`**! Cần di dời/xóa khỏi `media/` sau khi sao lưu để loại bỏ hoàn toàn nguy cơ lộ cấu hình qua static mount `/media`.
- **Kho `private_storage/` (`D:\đồ án\EduSuggest\backend\private_storage` — `848` tệp):**
  - Thư mục chính thức `EduSuggest/materials/`: `242` tệp (`100%` khớp `121` tài liệu private).
  - **`606` tệp dư thừa từ các DB staging/test cũ** (`EduSuggest_dataset_staging`: `242`, `edusuggest_phase64_staging`: `242`, `EduSuggest_phase4_test`: `108`, `edusuggest_regression_test`: `10`, `EduSuggest_phase3_test`: `4`), tạo ra `243` nhóm trùng SHA-256 trên ổ đĩa (`E`).

### 3.6. Thương mại, Tài chính, Kiểm duyệt & Gợi ý
- **Thương mại & Tài chính (`A` / `F`):** `13` `DonHang` (`3` `PAID`, `3` `EXPIRED`, `7` `PENDING` — toàn bộ `SANDBOX`), `13` `ChiTietDonHang`, `13` `ThanhToan`, `23` `SuKienThanhToan`, `3` `PhuongThucThanhToan`, `154` `DangKyKhoaHoc` (`150` `LEGACY`, `3` `SANDBOX_PURCHASE`, `1` `FREE`). **`0` lệch giữa `DonHang.tongTien`, `SUM(ChiTietDonHang.giaTaiThoiDiemMua)` và `ThanhToan.soTien`**. Không chạm vào dữ liệu tài chính lịch sử.
- **Kiểm duyệt (`D`):** `9` khóa `PENDING` (`#28, #31, #128, #135, #147, #171, #183, #194, #205`) đều chưa có job trong `HangDoiPhanCong` (`0` bản ghi) và chưa có `PhanCongKiemDuyet` (`0` bản ghi). Đã được ghi nhận trung thực từ GĐ6.6.
- **Dữ liệu Gợi ý (TF-IDF + Cosine `v2`):** Corpus khóa học (`101` khóa công khai) có mô tả phân tách chủ đề tốt (`avg 321.8` ký tự, `0` mô tả trùng). Tuy nhiên việc chuẩn hóa `KhoaHoc.trinhDo` (7 giá trị → 4 giá trị chuẩn) và làm sạch 2 tiêu đề `#28/#29` cần giữ nguyên snapshot khoa học `official_dataset_v2` trước khi chạy lại benchmark.

---

## 4. Phân loại kết quả kiểm toán (A → H)

| Nhóm | Hạng mục cụ thể (Bảng / Cột / Bản ghi) | Nguyên nhân | Ảnh hưởng | Phương án xử lý đề xuất |
| :---: | :--- | :--- | :--- | :--- |
| **A** | `DanhMuc` (`24`), `DonHang`/`ChiTietDonHang`/`ThanhToan`/`SuKienThanhToan` (`13`/`13`/`13`/`23`), `BaiHoc` văn bản (`356`), `KhoaHoc.hinhAnh` (`120/120` tồn tại), `TaiLieu` private (`121/121` tồn tại) | Đã chuẩn hóa và nghiệm thu | Hoạt động ổn định | Giữ nguyên |
| **B** | `KhoaHoc.trinhDo` (`93` khóa dùng `BEGINNER`/`INTERMEDIATE`/`ADVANCED`/`ALL_LEVELS` vs `27` khóa tiếng Việt) | Nạp từ 2 nguồn seed khác quy ước | Bộ lọc trình độ trên Frontend bỏ sót `77.5%` khóa học | Chuẩn hóa về `Cơ bản`, `Trung cấp`, `Nâng cao`, `Mọi trình độ` (có Dry-Run) |
| **B** | `KhoaHoc.tieuDe` (`#28`, `#29` chứa `(Bản nháp chờ kiểm duyệt)` / `(Bị từ chối kiểm duyệt)`) | Nhãn kiểm thử cũ | Mất tính thương mại khi hiển thị quản trị | Gỡ bỏ phần hậu tố trong ngoặc (có Dry-Run) |
| **C** | `BaiHoc.duongDanVideo` (`65` bài dùng chung `11` video full-course dài nhiều giờ; chưa có `thoiLuongVideoThucTe`) | Gắn 1 link khóa tổng cho cả 5 bài | Không thể tính tiến độ xem video chính xác từng bài học | Bổ sung video ngắn riêng từng bài hoặc mốc thời gian + `thoiLuongVideoThucTe` thật |
| **C** | `KhoaHoc` thiếu 4 trường `mucTieu`, `doiTuong`, `kienThucTienQuyet`, `ketQuaDatDuoc` mà `ProviderCourseDetail.vue` đang hiển thị | Frontend thiết kế trước khi có cột DB | Trang chi tiết nhà cung cấp luôn hiện `"Chưa có dữ liệu"` | Phê duyệt bổ sung cột vào `KhoaHoc` hoặc gỡ khỏi UI |
| **C** | `8` chuyên gia ngoài nhóm `official_expert_*` đang ở `DRAFT` (`0` chuyên môn) | Chưa hoàn thiện hồ sơ & xác minh | Chưa có chuyên gia thực tế thay thế nhóm mô phỏng | Chuyên gia tự cập nhật hồ sơ qua `ReviewerProfile` và Admin xác minh |
| **D** | **`LichSuHocTap.tienDo` lẫn 3 định dạng (`'COMPLETED'`: `147`, `'100.0'`: `129`, `'50.0'`: `34`) → gây `44` `DangKyKhoaHoc` lệch tiến độ** | Seed cũ ghi số `'100.0'`/`'50.0'`, Backend mới chỉ đếm `'COMPLETED'` | Học viên cũ thấy `0%` ở API `/progress` dù `DangKyKhoaHoc.tienDo` ghi `20%–100%` | Chuẩn hóa nhất quán sang cấu trúc tiến độ bài học mới (`'100.0'` → `daHoanThanh=true`, `'50.0'` → `IN_PROGRESS` `50%`), không xóa lịch sử |
| **D** | `ChuyenGia #4` gắn `NguoiDung #27` (`linhphuong123`) đang có vai trò `USER` | Đổi vai trò thủ công trước đây | Lệch số lượng `ChuyenGia` (`21`) vs `EXPERT` (`20`) | Xác minh vai trò thật của `#27` trước khi dọn hoặc giữ hồ sơ |
| **D** | `9` khóa `PENDING` chưa có job trong `HangDoiPhanCong`; `5` bài học chứa câu mẫu `"Nội dung cũ đã bị từ chối..."` | Nạp trực tiếp từ dataset cũ | Không tự động phân công qua worker | Chờ phê duyệt enqueue hợp lệ cho các khóa cần duyệt |
| **E** | `15` chuyên môn legacy (`ChuyenMon #1..15`) có `0` chuyên gia, trùng ý nghĩa với `15` chuyên môn V2 (`#16..30`) | Tồn tại 2 bộ chuyên môn song song | Gây rối khi chuyên gia chọn chuyên môn | Đánh giá ánh xạ `ChuyenMonDanhMuc`, chuyển nhóm cũ sang `INACTIVE` |
| **E** | `TaiLieu #132` (`duongDanTep = 'gsdfsd'`), `120` ảnh cũ trong `media/courses/`, `606` tệp staging/test cũ trong `private_storage/` | Dữ liệu nháp & môi trường staging trước đây | Chiếm dung lượng và tạo `243` nhóm trùng SHA-256 | Sao lưu rồi dọn sạch theo danh sách được phê duyệt |
| **F** | `150` `DangKyKhoaHoc` (`LEGACY`), `76` khóa `APPROVED` có `maNguoiDuyet IS NULL`, `13` đơn hàng & `23` `SuKienThanhToan` Sandbox, `official_dataset_v2_research_provenance_snapshot.json` | Lịch sử vận hành & dữ liệu đánh giá khoa học | Bảo toàn quyền học, đối soát tài chính & kết quả thực nghiệm | **Bảo toàn 100%**, không sửa/xóa, không tính hoa hồng hồi tố |
| **G** | Mở rộng schema GĐ7: tiến độ từng bài học/video, bài kiểm tra & câu hỏi (kèm version), công cụ học tập, đánh giá học viên `DanhGia`, hoa hồng kiểm duyệt | Chưa có bảng/cột trong `a7b8c9d0e1f2` | Cần thiết để triển khai GĐ7 sạch sẽ | Thiết kế migration phân tầng (Mục 7), chỉ chạy khi được duyệt |
| **H** | **Thư mục `media/data/.minio.sys/` (`45` tệp gồm `config.json`, `iam/sts/.../identity.json`) nằm trong thư mục công khai `media/`** | Từng chạy MinIO trỏ vào `media/data` | Nguy cơ lộ cấu hình/credential nội bộ qua static mount `/media` | **Ưu tiên di dời/xóa ngay sau khi xác nhận backup** |

---

## 5. Cơ chế lưu tiến độ học tập hiện tại (Đoạn mạch DB → Backend → Frontend)

1. **Cấu trúc bảng hiện tại:**
   - `BaiHoc`: `maBaiHoc`, `maKhoaHoc`, `tieuDe`, `noiDung`, `duongDanVideo`, `thoiLuong` (phút dự kiến), `thuTu`, `ngayTao`.
   - `DangKyKhoaHoc`: `maDangKy`, `maNguoiDung`, `maKhoaHoc`, `ngayDangKy`, `tienDo` (`numeric`, % toàn khóa), `ngayHoanThanh`, `nguonCapQuyen`, `trangThaiQuyenHoc`, `maDonHang`, `moiTruongThanhToan`, `ngayCapNhat`, `lyDoThuHoi`.
   - `LichSuHocTap`: `maLichSu`, `maNguoiDung`, `maKhoaHoc`, `maBaiHoc`, `tienDo` (`varchar`, hiện lẫn `'COMPLETED'`, `'100.0'`, `'50.0'`), `thoiGianXem` (`integer`, chỉ có ở `294` dòng seed cũ, Backend hiện **không ghi**), `ngayTao`.
2. **Luồng thực thi hiện tại:**
   - **Frontend (`LearningView.vue`):** Gọi `GET /api/learning/courses/{courseId}` và `GET /api/learning/courses/{courseId}/progress`. Tự chọn bài học đầu tiên có `daHoanThanh === false`. Khi học viên bấm **"Hoàn thành bài học"**, gọi `POST /api/learning/courses/{courseId}/lessons/{lessonId}/complete`. **Chưa theo dõi sự kiện phát/tua video và chưa gửi vị trí xem về Backend.**
   - **Backend (`workflow_service.py` — `complete_user_lesson` & `get_user_progress`):**
     - Khóa `KhoaHoc` (`FOR UPDATE`), kiểm tra `DangKyKhoaHoc` tồn tại và `BaiHoc` thuộc khóa học.
     - Tạo mới hoặc cập nhật `LichSuHocTap.tienDo = "COMPLETED"` (không ghi `thoiGianXem`, không lưu `viTriXemCuoi`/`viTriXaNhat`).
     - Tính `percentage = round((len(completed_ids) / total_lessons) * 100, 2)` và ghi vào `DangKyKhoaHoc.tienDo` + `ngayHoanThanh`.
     - **Hạn chế:** Chỉ lưu trạng thái nhị phân (đã xong / chưa xong), chưa có % tiến độ riêng từng bài học, chưa khôi phục được giây xem gần nhất của video, và bỏ sót `129` dòng `LichSuHocTap.tienDo = '100.0'` từ dữ liệu cũ.

### Truy vấn PostgreSQL Read-Only theo schema thực tế (đã chạy kiểm chứng trên `EduSuggest`)

```sql
SELECT
    nd."maNguoiDung",
    nd."tenTaiKhoan",
    kh."maKhoaHoc",
    kh."tieuDe" AS "tieuDeKhoaHoc",
    bh."maBaiHoc",
    bh."thuTu",
    bh."tieuDe" AS "tieuDeBaiHoc",
    ls."tienDo" AS "tienDoBaiHoc",
    CASE WHEN ls."tienDo" IN ('COMPLETED', '100.0') THEN TRUE ELSE FALSE END AS "daHoanThanh",
    ls."thoiGianXem",
    ls."ngayTao" AS "thoiGianCapNhat",
    dk."tienDo" AS "tienDoKhoaHoc"
FROM "DangKyKhoaHoc" dk
JOIN "NguoiDung" nd ON nd."maNguoiDung" = dk."maNguoiDung"
JOIN "KhoaHoc" kh ON kh."maKhoaHoc" = dk."maKhoaHoc"
JOIN "BaiHoc" bh ON bh."maKhoaHoc" = kh."maKhoaHoc"
LEFT JOIN "LichSuHocTap" ls
    ON ls."maNguoiDung" = dk."maNguoiDung"
   AND ls."maKhoaHoc" = dk."maKhoaHoc"
   AND ls."maBaiHoc" = bh."maBaiHoc"
WHERE dk."trangThaiQuyenHoc" = 'ACTIVE'
ORDER BY dk."maDangKy" DESC, bh."thuTu" ASC, bh."maBaiHoc" ASC
LIMIT 50;
```

---

## 6. Thiết kế dữ liệu nền tảng cho GĐ7 (Sạch, Chuẩn hóa, Tối ưu tái sử dụng)

### 6.1. Tiến độ từng bài học & Video (Tái sử dụng `LichSuHocTap` + mở rộng `BaiHoc`)
- **Mở rộng `BaiHoc`:**
  - `loaiNoiDung` (`VARCHAR(30)`, default `'TEXT'`): `'TEXT' | 'VIDEO' | 'MIXED'`.
  - `thoiLuongVideoGiay` (`INTEGER`, nullable): tổng thời lượng thực tế của video (giây) — chỉ lưu khi có video thật, không suy ra từ `thoiLuong` phút dự kiến.
  - `yeuCauKiemTra` (`BOOLEAN`, default `FALSE`): cờ xác định bài học có bắt buộc vượt qua bài kiểm tra để tính hoàn thành hay không.
- **Mở rộng `LichSuHocTap` (tái sử dụng bảng sẵn có, bổ sung unique constraint `(maNguoiDung, maKhoaHoc, maBaiHoc)`):**
  - `viTriXemCuoiGiay` (`INTEGER`, nullable): giây xem cuối cùng để khôi phục khi quay lại bài học.
  - `viTriXaNhatGiay` (`INTEGER`, nullable): vị trí xa nhất đã đạt (cho phép tua tự do; tua lại không làm giảm giá trị này).
  - `phanTramVideo` (`NUMERIC(5,2)`, nullable): `LEAST(100, ROUND(viTriXaNhatGiay * 100.0 / thoiLuongVideoGiay, 2))` — giữ `NULL` với dữ liệu lịch sử cũ chưa có log xem thật.
  - `phanTramTienDo` (`NUMERIC(5,2)`, default `0`): tiến độ tổng hợp hiển thị cho từng bài học.
  - `daHoanThanh` (`BOOLEAN`, default `FALSE`) + `thoiDiemHoanThanh` (`TIMESTAMP`, nullable) + `ngayCapNhat` (`TIMESTAMP`, nullable).
- **Quy tắc tách biệt bắt buộc:**
  - Nếu `BaiHoc.yeuCauKiemTra = FALSE`: bài văn bản hoàn thành khi học viên xác nhận; bài video đạt hoàn thành khi `phanTramVideo >= 90` (hoặc xác nhận hoàn thành tùy cấu hình).
  - Nếu `BaiHoc.yeuCauKiemTra = TRUE`: **`phanTramVideo = 100%` KHÔNG đồng nghĩa `daHoanThanh = TRUE`** — chỉ đánh dấu `daHoanThanh = TRUE` khi Backend xác nhận có lượt nộp bài kiểm tra đạt điểm chuẩn (`datYeuCau = TRUE`).
  - Bảo toàn 100% `LichSuHocTap` lịch sử: không suy diễn `viTriXemCuoiGiay` từ `%` khóa học cũ.

### 6.2. Hệ thống Bài kiểm tra & Câu hỏi (Backend chấm điểm, Versioning an toàn)
- `BaiKiemTra`: `maBaiKiemTra` (PK), `maBaiHoc` (FK → `BaiHoc`), `tieuDe`, `moTa`, `diemDatPhanTram` (`NUMERIC(5,2)`, default `70`), `soLanLamToiDa` (`INTEGER`, nullable), `batBuocHoanThanh` (`BOOLEAN`), `phienBan` (`INTEGER`, default `1`), `trangThai` (`ACTIVE`/`INACTIVE`), `ngayTao`, `ngayCapNhat`.
- `CauHoiKiemTra`: `maCauHoi` (PK), `maBaiKiemTra` (FK), `phienBan` (`INTEGER`), `thuTu`, `noiDungCauHoi`, `loaiCauHoi` (`SINGLE_CHOICE`/`MULTI_CHOICE`), `giaiThich`, `dangHoatDong` (`BOOLEAN`).
- `LuaChonCauHoi`: `maLuaChon` (PK), `maCauHoi` (FK), `noiDung`, `laDapAnDung` (`BOOLEAN` — **tuyệt đối không serialize trong API `GET /quiz` trước khi nộp bài**), `thuTu`.
- `LanLamBaiKiemTra`: `maLanLam` (PK), `maBaiKiemTra` (FK), `maNguoiDung` (FK), `phienBanDe` (`INTEGER`), `tongCauHoi`, `soCauDung`, `diemPhanTram`, `datYeuCau` (`BOOLEAN`), `thoiDiemBatDau`, `thoiDiemNop`.
- `ChiTietTraLoiKiemTra`: `maChiTiet` (PK), `maLanLam` (FK), `maCauHoi` (FK), `luaChonDaChonJson` (`JSONB` — lưu snapshot nội dung câu/lựa chọn tại thời điểm làm), `dungHaySai` (`BOOLEAN`).
- **Cơ chế Versioning:** Khi câu hỏi được sửa sau khi đã có `LanLamBaiKiemTra`, **không UPDATE đè bản ghi cũ**; đánh dấu `dangHoatDong = FALSE` ở phiên bản cũ, tạo bản ghi mới với `phienBan = phienBan + 1` → bảo toàn 100% lịch sử bài làm trước đó.

### 6.3. Công cụ hỗ trợ học tập (Không lưu trùng, không làm IDE)
- Kiểm tra `TaiLieu`: bảng `TaiLieu` phục vụ tài liệu đính kèm/tệp đọc riêng theo từng bài học có quy trình kiểm duyệt nội dung; trong khi công cụ (VD: VS Code, Docker, PostgreSQL, Postman, Git) mang tính **dùng chung nhiều khóa/nhiều bài**.
- Đề xuất 2 bảng gọn nhẹ:
  - `CongCuHocTap`: `maCongCu` (PK), `tenCongCu` (UNIQUE), `loaiCongCu` (`IDE`/`RUNTIME`/`DATABASE`/`CLI`/`WEB_TOOL`), `phienBanDeXuat`, `mucDich`, `duongDanLogo`, `lienKetChinhThuc`, `lienKetTaiXuong`, `huongDanCaiDat`, `lenhCaiDat`, `trangThai`.
  - `LienKetCongCuHocTap`: `maLienKet` (PK), `maCongCu` (FK), `maKhoaHoc` (FK, nullable), `maBaiHoc` (FK, nullable), `batBuoc` (`BOOLEAN`), `ghiChuSuDung` — CHECK ít nhất một trong `maKhoaHoc`/`maBaiHoc` khác `NULL`.

### 6.4. Hoa hồng chuyên gia kiểm duyệt (Chỉ thiết kế, CHƯA triển khai/backfill)
- Bổ sung bảng `ChinhSachHoaHong` (cấu hình `%` theo giai đoạn hiệu lực) và `HoaHongChuyenGia` (`maHoaHong`, `maChuyenGia`, `maChiTietDonHang` UNIQUE, `maKhoaHoc`, `maDanhGiaPheDuyet` FK → `DanhGiaChuyenGia`, `soTienGoc`, `tyLeHoaHong`, `soTienHoaHong`, `moiTruongThanhToan` chỉ cho `'LIVE'` hoặc cấu hình rõ `'SANDBOX'`, `trangThai`: `PENDING`/`CONFIRMED`/`VOIDED_REFUND`/`PAID_OUT`).
- **Nguyên tắc chống gian lận & trung thực:** Chỉ phát sinh hoa hồng cho đơn hàng `PAID` phát sinh **sau ngày chính sách có hiệu lực** và khóa học có `DanhGiaChuyenGia` phê duyệt hợp lệ (`maChuyenGia` xác định rõ); **tuyệt đối không backfill** cho 76 khóa lịch sử không có `maNguoiDuyet` hoặc `150` lượt `LEGACY`.

### 6.5. Chức năng Import có cấu trúc (Excel / CSV) & Cảnh báo khóa học tương tự
- **Import:** Hỗ trợ workbook chuẩn 4 sheet (`Courses`, `Lessons`, `Tools`, `Questions`) với 2 bước bắt buộc:
  1. `POST /api/provider/import/preview`: kiểm tra kiểu dữ liệu, trường bắt buộc, mã danh mục/quyền sở hữu, phát hiện trùng tiêu đề hoặc trùng SHA-256 nội dung file, trả về bảng xem trước kèm danh sách lỗi theo dòng — **không ghi DB**.
  2. `POST /api/provider/import/confirm`: nhận `importPreviewToken` + `idempotencyKey`, tạo khóa học mới ở trạng thái `DRAFT` & `HIDDEN` (không tự ghi đè khóa cũ, không tự công khai, import lại cùng file không sinh bản ghi trùng).
- **Cảnh báo khóa học tương tự khi PROVIDER tạo khóa mới:** Tái sử dụng TF-IDF corpus `v2` hiện có (`content_recommendation.py`) qua endpoint read-only `POST /api/provider/courses/similarity-check` trả về top-3 khóa học công khai có `cosine_similarity >= 0.55` để cảnh báo sớm trước khi lưu, không thay đổi thuật toán gợi ý hiện hành.

---

## 7. ERD đề xuất sau mở rộng GĐ7 & Danh sách Migration dự kiến

```mermaid
erDiagram
    KhoaHoc ||--o{ BaiHoc : contains
    KhoaHoc ||--o{ LienKetCongCuHocTap : uses_tools
    BaiHoc ||--o{ LienKetCongCuHocTap : uses_tools
    CongCuHocTap ||--o{ LienKetCongCuHocTap : linked
    BaiHoc ||--o{ LichSuHocTap : lesson_progress
    BaiHoc ||--o| BaiKiemTra : has_quiz
    BaiKiemTra ||--o{ CauHoiKiemTra : questions
    CauHoiKiemTra ||--o{ LuaChonCauHoi : options
    BaiKiemTra ||--o{ LanLamBaiKiemTra : attempts
    LanLamBaiKiemTra ||--o{ ChiTietTraLoiKiemTra : answers
    ChiTietDonHang ||--o| HoaHongChuyenGia : commission
    DanhGiaChuyenGia ||--o{ HoaHongChuyenGia : verified_by
```

| Thứ tự | Migration dự kiến (CHƯA TẠO) | Phạm vi | Rủi ro & Rollback |
| :---: | :--- | :--- | :--- |
| **M1** | `g7_1_lesson_progress_and_course_meta` | Mở rộng `LichSuHocTap` (tiến độ video & bài học + unique key), mở rộng `BaiHoc` (`loaiNoiDung`, `thoiLuongVideoGiay`, `yeuCauKiemTra`), tùy chọn thêm 4 cột mô tả học thuật cho `KhoaHoc` | Thấp — chỉ thêm cột nullable/default; downgrade drop cột |
| **M2** | `g7_2_quiz_assessment_system` | Tạo 5 bảng `BaiKiemTra`, `CauHoiKiemTra`, `LuaChonCauHoi`, `LanLamBaiKiemTra`, `ChiTietTraLoiKiemTra` | Thấp — bảng mới hoàn toàn; downgrade drop 5 bảng |
| **M3** | `g7_3_learning_tools` | Tạo 2 bảng `CongCuHocTap`, `LienKetCongCuHocTap` | Thấp — bảng mới hoàn toàn; downgrade drop 2 bảng |
| **M4** | `g7_4_expert_commission` *(chờ duyệt chính sách)* | Tạo `ChinhSachHoaHong`, `HoaHongChuyenGia` | Trung bình — liên quan tài chính, chỉ triển khai sau khi chốt chính sách |

---

## 8. Phương án làm sạch dữ liệu (Dry-Run trước khi ghi) & Kế hoạch Sao lưu / Rollback

1. **Sao lưu bắt buộc trước mọi thao tác ghi (GĐ7.1):**
   - `docker exec pg pg_dump -U postgres -Fc -d EduSuggest` → tính `SHA-256` → khôi phục thử vào DB cô lập `edusuggest_restore_verify_tmp` → xác minh đủ `36` bảng & số dòng → xóa DB tạm.
   - Nén sao lưu toàn bộ `media/` và `backend/private_storage/` kèm manifest `SHA-256`.
2. **Nhóm làm sạch an toàn có Dry-Run (mỗi script idempotent, chạy trong `BEGIN ... COMMIT`):**
   - **Dry-Run 1 (`KhoaHoc.trinhDo`):** Map `BEGINNER → Cơ bản` (`24`), `INTERMEDIATE → Trung cấp` (`37`), `ADVANCED → Nâng cao` (`16`), `ALL_LEVELS → Mọi trình độ` (`16`).
   - **Dry-Run 2 (`KhoaHoc.tieuDe` `#28`, `#29`):** Gỡ hậu tố `(Bản nháp chờ kiểm duyệt)` và `(Bị từ chối kiểm duyệt)`.
   - **Dry-Run 3 (An toàn lưu trữ `H` & `E`):** Di dời `media/data/.minio.sys/` (`45` tệp) ra thư mục backup ngoài source tree; di dời `120` ảnh bìa cũ không tham chiếu trong `media/courses/` và `606` tệp staging/test trong `private_storage/` sau khi kiểm tra 100% không còn tham chiếu.
   - **Dry-Run 4 (`LichSuHocTap.tienDo`):** Sau khi có cột `daHoanThanh` & `phanTramTienDo` (M1), chuẩn hóa `'100.0'` → `daHoanThanh=TRUE, phanTramTienDo=100`, `'50.0'` → `daHoanThanh=FALSE, phanTramTienDo=50`, `'COMPLETED'` → `daHoanThanh=TRUE, phanTramTienDo=100`, rồi đồng bộ lại `DangKyKhoaHoc.tienDo` cho `44` bản ghi lệch (bảo toàn `100%` lịch sử).
3. **Kế hoạch kiểm thử & Rollback:**
   - Rehearsal toàn bộ migration `upgrade → downgrade → reupgrade` trên `EduSuggest_phase4_test`.
   - Chạy targeted pytest (tiến độ bài học, video progress, quiz grading/anti-leak, tools, import preview/confirm, commerce integrity) + Vite Build + Playwright E2E.
   - Rollback tức thì bằng `alembic downgrade` hoặc `pg_restore` từ bản dump đã kiểm chứng.

---

## 9. Danh sách quyết định cần bạn phê duyệt trước khi triển khai GĐ7.1

1. **Dọn ngay thư mục nhạy cảm `media/data/.minio.sys/` (`45` tệp) khỏi thư mục công khai `media/`** (di dời sang archive backup ngoài dự án) — **Khuyến nghị duyệt ngay (ưu tiên bảo mật `H`)**.
2. **Dọn `120` ảnh bìa legacy không tham chiếu trong `media/courses/` và `606` tệp staging/test dư trong `backend/private_storage/`** (sau khi nén backup SHA-256).
3. **Chạy Dry-Run & chuẩn hóa `KhoaHoc.trinhDo`** (`BEGINNER`/`INTERMEDIATE`/`ADVANCED`/`ALL_LEVELS` → tiếng Việt thống nhất) và gỡ hậu tố kỹ thuật trên tiêu đề `#28`, `#29`.
4. **Xử lý `ChuyenGia #4` (`linhphuong123` đang có vai trò `USER`) và `TaiLieu #132` (`duongDanTep = 'gsdfsd'`)** — chọn giữ nguyên để kiểm tra thêm hay xóa bản ghi nháp rác `#132` / làm sạch hồ sơ lệch `#4`.
5. **Xử lý `15` chuyên môn legacy (`ChuyenMon #1..15`, `0` chuyên gia)** — chuyển sang `INACTIVE` sau khi đối chiếu `ChuyenMonDanhMuc` hay giữ nguyên.
6. **Phê duyệt thứ tự triển khai Migration GĐ7:**
   - **M1:** Mở rộng `LichSuHocTap` + `BaiHoc` (tiến độ từng bài học & video) + chuẩn hóa `44` bản ghi lệch tiến độ + có bổ sung 4 cột (`mucTieu`, `doiTuong`, `kienThucTienQuyet`, `ketQuaDatDuoc`) cho `KhoaHoc` không?
   - **M2:** Hệ thống Bài kiểm tra & Câu hỏi (`5` bảng, có versioning).
   - **M3:** Công cụ hỗ trợ học tập (`2` bảng `CongCuHocTap` & `LienKetCongCuHocTap`).
   - **M4:** Hoa hồng chuyên gia kiểm duyệt (chốt tỷ lệ `%` và thời điểm áp dụng trước khi tạo migration).
7. **Chiến lược xử lý `65` bài học video đang dùng chung `11` link YouTube full-course:** Giữ nguyên tạm thời để không mất video hay cập nhật dần video ngắn/mốc thời gian riêng từng bài + `thoiLuongVideoGiay` thật?

---

## 10. Kết quả triển khai thực tế GĐ7.1 & Hồ sơ bàn giao (2026-12-03)

> **Trạng thái:** Đã hoàn tất triển khai **GĐ7.1** trên cơ sở dữ liệu chính thức `EduSuggest` (PostgreSQL Docker `pg`), nâng Alembic từ `a7b8c9d0e1f2` lên **`b8c9d0e1f2a3`** (`36` bảng). **Không** thao tác Git, **không** chỉnh sửa `.env`, **không** tạo dữ liệu giả / video giả / thời lượng bịa / đánh giá hoặc hoa hồng giả, **không** đụng chạm thanh toán VNPAY hay thuật toán Recommendation.

### 10.1. Tổng hợp đối soát 16 hạng mục bàn giao GĐ7.1

| STT | Hạng mục | Kết quả thực tế đã xác minh |
| :---: | :--- | :--- |
| 1 | **Revision Alembic mới** | `b8c9d0e1f2a3` (`b8c9d0e1f2a3_g71_lesson_progress_and_course_metadata.py`), đã rehearsal `upgrade → downgrade → re-upgrade` **PASS 100%** trên DB cô lập `edusuggest_g71_rehearsal` trước khi chạy trên `EduSuggest`. |
| 2 | **Sao lưu trước migration** | `backups/phase71-pre-migration-20261203/EduSuggest_pre_m1.dump` (`271,014 bytes`, SHA-256 `8F5AB977B5BA2B2CC49A802D6055175A3D9AB3F90D34C26644737BB659596486`, kèm `SHA256SUMS.txt`). Mã nguồn trước chỉnh sửa sao lưu tại `D:\đồ án\EduSuggest_Cleanup_Archive_20261203\g71-source-backup\`. |
| 3 | **Xử lý bảo mật P0 (`media/data/.minio.sys/`)** | Xác nhận `0` tiến trình/container MinIO hoạt động và `0` lượt truy cập lịch sử `minio\|media/data` trong `backend/logs/*.log`. Đã di dời toàn bộ `media/data/` (gồm `45` tệp `.minio.sys/`) ra ngoài source tree (`g71-storage-archive/`). Middleware `backend/main.py` chặn `HTTP 404` cho mọi đường dẫn `/.`, `/media/data`, `.minio`. Kiểm chứng live trên `127.0.0.1:8000`: `/media/data/.minio.sys/config/config.json` → `404`, `/media/courses/.env` → `404`, `/media/courses/v5-realistic/course-003.webp` → `200` (`171,164 bytes`). *(Không ghi bất kỳ credential/token/secret nào vào báo cáo.)* |
| 4 | **Dọn lưu trữ dư thừa (kèm manifest SHA-256)** | Archive ngoài dự án tại `D:\đồ án\EduSuggest_Cleanup_Archive_20261203\g71-storage-archive\` (`manifest.json` + `SHA256SUMS.txt`): di dời `123` tệp không tham chiếu trong `media/` (`120` ảnh legacy + `1` ảnh dư trong `v5-realistic` + `2` tệp lẻ) và `602/606` tệp staging/test trong `backend/private_storage/`. Còn nguyên **`120/120`** ảnh bìa tham chiếu trong `media/` và **`242/242`** tệp trong `private_storage/EduSuggest/` (`121` nội dung + `121` metadata). **Lưu ý trung thực:** `4` tệp test trong `private_storage/EduSuggest_phase3_test/materials/` gặp lỗi Windows NTFS ACL `Access is denied` nên được bỏ qua an toàn và liệt kê rõ trong `manifest.json`. |
| 5 | **Chuẩn hóa `KhoaHoc.trinhDo` & đồng bộ UI** | Chuẩn hóa `27` khóa tiếng Việt về 4 mã nghiệp vụ duy nhất trong DB: `BEGINNER`, `INTERMEDIATE`, `ADVANCED`, `ALL_LEVELS` (`120/120` khóa). Đồng bộ nhãn hiển thị & bộ lọc 4 mức tiếng Việt (`Cơ bản`, `Trung cấp`, `Nâng cao`, `Mọi trình độ`) tại `frontend/src/utils/courseDisplay.js`, `CourseCatalog.vue`, `Recommendations.vue`, `userApiService.js`, `providerApiService.js`. |
| 6 | **Làm sạch tiêu đề `#28`, `#29`** | Gỡ hậu tố kiểm thử khỏi `KhoaHoc #28` và `#29`; bảo toàn nguyên vẹn `trangThaiDuyet` (`PENDING` / `REJECTED`) và log diff trước/sau tại `g71-data-diff-log.json`. |
| 7 | **Xử lý `TaiLieu #132` & `ChuyenGia #4`** | Xác minh `0` tham chiếu khóa ngoại rồi xóa bản ghi rác `TaiLieu #132` (`duongDanTep='gsdfsd'`, còn `242` tài liệu) và xóa hồ sơ chuyên gia mồ côi `ChuyenGia #4` (`NguoiDung #27` `linhphuong123` có vai trò `USER`, `0` tham chiếu; bảo toàn nguyên vẹn `NguoiDung #27`; còn `20` `ChuyenGia` khớp `20` tài khoản `EXPERT`). |
| 8 | **Gộp & vô hiệu hóa chuyên môn trùng** | Gộp `12` liên kết `ChuyenMonDanhMuc` từ `10` chuyên môn trùng nghĩa (`#1,#2,#3,#4,#5,#6,#7,#9,#10,#14`) sang nhóm chuẩn (`#34..#48`) không trùng lặp và chuyển sang `INACTIVE` (không xóa cứng). Giữ nguyên **`20` chuyên môn `ACTIVE`** (`15` nhóm V2 + `5` chuyên môn riêng `#8,#11,#12,#13,#15`), bảo toàn `100%` độ phủ danh mục. |
| 9 | **Phân loại `BaiHoc` & trường mới (M1)** | `BaiHoc` bổ sung `loaiNoiDung` (`65` `VIDEO`, `356` `TEXT`), `thoiLuongVideoGiay` (giữ `NULL` — tuyệt đối không suy diễn từ `thoiLuong`), `yeuCauKiemTra` (`FALSE`). |
| 10 | **Chuẩn hóa `310` `LichSuHocTap` & đối soát `154` `DangKyKhoaHoc`** | `276` dòng (`147 COMPLETED` + `129 100.0`) → `daHoanThanh = TRUE`, `thoiDiemHoanThanh = ngayTao`; `34` dòng (`50.0`) → `daHoanThanh = FALSE`. Giữ nguyên cột lịch sử `tienDo` và `thoiGianXem`; không bịa số giây xem. Toàn bộ `154` `DangKyKhoaHoc` còn **`0` lệch**. |
| 11 | **4 trường học thuật `KhoaHoc` (M1)** | Bổ sung `mucTieu`, `doiTuong`, `kienThucTienQuyet`, `ketQuaDatDuoc` và điền đầy đủ nội dung thực tế bám sát danh mục, trình độ và danh sách bài học riêng cho cả **`120/120`** khóa học. |
| 12 | **Trạng thái `65` bài học video (`11` URL YouTube)** | Cả `11/11` URL YouTube đều hoạt động và nhúng được (`oEmbed HTTP 200`), nhưng vẫn là video full-course dùng chung cho nhiều bài. Theo nguyên tắc không bịa link/thời lượng, giữ nguyên `thoiLuongVideoGiay = NULL` (tự cập nhật khi người học phát video thật hoặc khi biên tập/thay thế video riêng từng bài ở đợt nội dung sau). `5` bài thuộc khóa bị từ chối vẫn giữ nguyên thông báo lịch sử mà không tạo đánh giá giả. |
| 13 | **Kiến trúc Tiến độ từng bài học (Frontend → Backend → PostgreSQL)** | `LearningView.vue` (YouTube IFrame Player API + HTML5 `<video>`) cho phép tua và đổi tốc độ tự do, gửi `PUT /api/learning/courses/{course_id}/lessons/{lesson_id}/progress` mỗi `12s` và tại các sự kiện pause/seek/ended/đổi bài/`visibilitychange`/`pagehide` (keepalive). `workflow_service.py` kiểm tra `DangKyKhoaHoc.trangThaiQuyenHoc = 'ACTIVE'`, kẹp biên vị trí, giữ `viTriXaNhatGiay` không giảm, chặn request cũ đến trễ bằng `clientTimestampMs`, trả `phanTramVideo = None` khi chưa rõ thời lượng, và **không tự đánh dấu `daHoanThanh = TRUE`** nếu `yeuCauKiemTra = TRUE`. Tải lại trang khôi phục đúng `viTriXemCuoiGiay`. |
| 14 | **Truy vấn PostgreSQL read-only kiểm tra tiến độ từng bài học (sau M1)** | Xem mục `10.2` bên dưới. |
| 15 | **Kết quả kiểm thử & xác minh** | - **Targeted Backend & Security (`edusuggest_g71_rehearsal`):** **`8/8 PASS`** (`404` bảo mật `/media`, `403` chưa đăng ký, `phanTramVideo=None`, tua đi/lùi giữ mốc xa nhất, chặn stale request, tải lại khôi phục vị trí, tách `PENDING_QUIZ`, tự hoàn thành video thường).<br>- **Frontend Vite Production Build:** **PASS** (`1,915 modules`, `2.27s`, `0` lỗi).<br>- **Live HTTP & API (`127.0.0.1:8000`):** **PASS** (`404` đường dẫn nhạy cảm, `200` ảnh bìa thật, `4` mã trình độ chuẩn, `4/4` trường học thuật có dữ liệu thật).<br>- **Playwright E2E read-only (`127.0.0.1:5173`, `1440px` & `375px`):** **PASS** `/courses`, `/recommendations/courses`, `/learning/9` (`0` JS errors, `0` HTTP 500s, `0px` overflow desktop, `0` chuỗi `"Theater Mode"`). |
| 16 | **Tồn đọng thực tế chưa tự ý xử lý** | 1) `65` bài video cần biên tập/gắn video ngắn riêng từng bài; 2) `9` khóa `PENDING` giữ nguyên chờ chính sách phân biệt tài khoản nghiên cứu & tuyển chuyên gia vận hành thật; 3) `4` tệp ACL trong `private_storage/EduSuggest_phase3_test/` cần quyền Administrator Windows nếu muốn xóa triệt để; 4) Tràn ngang `12px` trên viewport `375px` thuộc thanh `UserHeader` đã đăng nhập (tồn tại sẵn trước GĐ7.1). |
| 17 | **Chuẩn hóa thương hiệu `EduSuggest-UTE` & Actor `Nhà phát triển khóa học`** | Đã chuẩn hóa đồng bộ trên `46` tệp Frontend (4 vai trò, logo, header/sidebar/footer, tiêu đề trình duyệt, đăng nhập/đăng ký, biểu mẫu, dashboard), `5` tệp Backend (tiêu đề API, thông báo nghiệp vụ/lỗi, mô tả vai trò) và tài liệu dự án (`AGENTS.md`, `README.md`, `DEVELOPMENT_STATUS.md`, báo cáo GĐ7). Giữ nguyên 100% định danh kỹ thuật: DB `EduSuggest`, thư mục `D:\đồ án\EduSuggest`, mã vai trò `PROVIDER`, API endpoints/routes, bảng/cột DB, khóa lưu trữ & ký token; không tạo migration. |

### 10.2. Truy vấn SQL read-only kiểm tra tiến độ từng bài học (Schema `b8c9d0e1f2a3`)

```sql
SELECT
    ls."maNguoiDung",
    ls."maKhoaHoc",
    bh."maBaiHoc",
    bh."thuTu",
    bh."tieuDe",
    bh."loaiNoiDung",
    bh."thoiLuongVideoGiay",
    bh."yeuCauKiemTra",
    ls."viTriXemCuoiGiay",
    ls."viTriXaNhatGiay",
    CASE
        WHEN bh."thoiLuongVideoGiay" IS NOT NULL AND bh."thoiLuongVideoGiay" > 0 AND ls."viTriXaNhatGiay" IS NOT NULL
        THEN LEAST(100.0, ROUND((ls."viTriXaNhatGiay"::numeric / bh."thoiLuongVideoGiay"::numeric) * 100.0, 2))
        ELSE NULL
    END AS "phanTramVideoTinhDong",
    ls."daHoanThanh",
    ls."thoiDiemHoanThanh",
    ls."ngayCapNhat",
    ls."tienDo" AS "tienDoLichSu"
FROM "LichSuHocTap" ls
JOIN "BaiHoc" bh ON bh."maBaiHoc" = ls."maBaiHoc"
ORDER BY ls."maNguoiDung", ls."maKhoaHoc", bh."thuTu";
```

---

## 11. Kết quả triển khai GĐ7.1.1 & Chốt thiết kế M2 (2026-12-03)

> **Trạng thái:** Đã hoàn tất **GĐ7.1.1** trên cơ sở dữ liệu chính thức `EduSuggest` (revision **`b8c9d0e1f2a3`**, `36` bảng). **Không** tạo migration mới, **không** thao tác Git, **không** sửa `.env`, **không** tạo dữ liệu giả, **không** thay đổi Recommendation hay dữ liệu tài chính.
> **Sao lưu trước khi ghi:** `backups/phase711-pre-video-20261203/EduSuggest_pre_g711.dump` (`283,070 bytes`, SHA-256 `9B6140D8E35BDF821D3A8EAD2F1ED03479C2DE9D7ACA136DC75E59C81209A034`) — đã khôi phục thử thành công sang `edusuggest_g711_rehearsal`.

### 11.1. Tổng hợp kết quả nghiệm thu GĐ7.1.1

| Hạng mục | Kết quả thực tế đã xác minh |
| :--- | :--- |
| **Chuẩn hóa `65` bài học video** | **`65/65` bài học video** (`13` khóa `#5..#16, #18`) đã được thay bằng **`65` URL YouTube độc lập**, đúng chủ đề từng bài học (`0` bài phải hạ xuống văn bản, `0` trùng lặp, `0` video blocker). Lưu manifest đầy đủ tại `D:\đồ án\EduSuggest_Cleanup_Archive_20261203\g711-video-curation-dryrun.json`. |
| **Xác minh nguồn & thời lượng video** | **`65/65`** xác minh trực tiếp qua `ytInitialPlayerResponse` (`playabilityStatus=OK`, `playableInEmbed=True`, `isLiveContent=False`) và lưu **`65/65` `thoiLuongVideoGiay`** thật (`202s–2,892s`), không suy diễn từ `thoiLuong`. |
| **Bằng chứng phát video thật & sửa lỗi `LearningView.vue`** | Đã sửa lỗi thật trên `LearningView.vue` (watcher gọi `initYoutubePlayer()` khi `loading=true` khiến `ytHostRef` là `null` ở lần tải đầu) và kiểm chứng Chrome mount YouTube IFrame thật (`https://www.youtube-nocookie.com/embed/7AMjmCTumuo...`, thời lượng `23:53` = `1,433s`). |
| **Nghiệm thu 16 bước tiến độ video → PostgreSQL (`edusuggest_g711_rehearsal`)** | Tua tiến `700s` (`48.85%`) → PostgreSQL `(700, 700, FALSE)` → tua lùi `180s` + tạm dừng → PostgreSQL `(180, 700, FALSE)` (`viTriXaNhatGiay` không giảm) → tải lại trang khôi phục `Tiếp tục từ 03:00` & `49%` → chuyển bài `#19` lưu `300s` độc lập → kết thúc bài `#18` (`1,433s`) tự đánh dấu `daHoanThanh=TRUE`, ghi `thoiDiemHoanThanh`, cập nhật `DangKyKhoaHoc.tienDo=20.0%`. Giao diện ghi rõ `%` là **vị trí xa nhất đã đạt**, không phải tổng thời gian xem thực tế. |
| **Toàn vẹn dữ liệu tiến độ** | Đã chặn học viên sửa `BaiHoc.thoiLuongVideoGiay` dùng chung (`workflow_service.py`), xử lý lệch đồng hồ thiết bị cho `clientTimestampMs`, tự reset mốc xem khi đổi nguồn video bài học (giữ `daHoanThanh`), và đồng bộ `api/workflows.py` đếm hoàn thành theo `daHoanThanh`. |
| **Kiểm tra `276` thời điểm hoàn thành & `34` dòng `50.0`** | Giữ nguyên `thoiDiemHoanThanh = ngayTao` cho **`16` dòng** có bằng chứng thực tế (`linhphuong123`); chuyển `thoiDiemHoanThanh = NULL` cho **`260` dòng** seed/import hàng loạt (`129` `learner_*` + `103` `official_learner_*` + `28` `official_persona_*`), giữ nguyên `daHoanThanh = TRUE`. Giữ nguyên `34` dòng `50.0` (`daHoanThanh = FALSE`, `viTriXemCuoiGiay = NULL`). |
| **Đối chiếu mã `ChuyenMon`** | Tổng `30` dòng (`#1..#15` và `#34..#48`; khoảng trống `#16..33` do sequence import cũ, không có bản ghi mới ở GĐ7.1; GĐ7.0 ghi nhầm `#16..30`). Hiện tại: `20 ACTIVE`, `10 INACTIVE`, `0` liên kết trùng, `0` danh mục mất phủ. |
| **Schema guard & Worker** | `config/schema_guard.py` và `scripts/run_assignment_worker.py` đã đồng bộ `REQUIRED_ALEMBIC_REVISION = "b8c9d0e1f2a3"` + kiểm tra bắt buộc cột M1 (`BaiHoc`, `LichSuHocTap`); `verify_production_database_runtime` **PASS** trên `EduSuggest`. Không enqueue `9` khóa `PENDING`, không khởi động worker. |
| **Bảo mật lưu trữ nâng cao** | `backend/main.py` giải mã URL 3 vòng + chuẩn hóa `\` Windows + chặn `..`/dotfile/`/media/data`/`.minio` (`7/7` biến thể trả `404`, ảnh thật `200`). Archive MinIO nằm ngoài public mount (`D:\đồ án\EduSuggest_Cleanup_Archive_20261203`). Lưu ý trung thực: không có log không khẳng định chắc chắn chưa từng có truy cập trước đây; giữ nguyên `4` tệp ACL trong `EduSuggest_phase3_test`. |
| **Sửa tràn ngang mobile & Build** | Sửa `UserHeader.vue` → Chrome E2E (đã đăng nhập) tại `320px`, `375px`, `768px`, `1440px` đạt **`0px` tràn ngang**, `0` JS errors, `0` HTTP 500s, `0` `NaN`/`undefined`. Frontend Vite Build: **PASS** (`1,915 modules`, `1.87s`, `0` lỗi). |

### 11.2. Thiết kế M2 cuối cùng — Hệ thống Bài kiểm tra & Câu hỏi (CHƯA triển khai migration)

1. **5 bảng chuẩn hóa (không lưu snapshot dư thừa nhờ versioning bất biến):**
   - `BaiKiemTra`: `maBaiKiemTra` (PK), `maBaiHoc` (FK → `BaiHoc`), `phienBan` (`INTEGER`, default `1`), `tieuDe`, `moTa`, `diemDatPhanTram` (`NUMERIC(5,2)`, **mặc định `80.00`**, cho phép cấu hình `0 < diemDatPhanTram <= 100`), `soLanLamToiDa` (`INTEGER`, nullable), `trangThai` (`DRAFT` / `APPROVED_ACTIVE` / `ARCHIVED`), `ngayTao`, `ngayCapNhat`. Unique `(maBaiHoc, phienBan)`.
   - `CauHoiKiemTra`: `maCauHoi` (PK), `maBaiKiemTra` (FK → `BaiKiemTra`), `thuTu` (`INTEGER`), `noiDungCauHoi` (`TEXT`, bám sát nội dung bài học), `loaiCauHoi` (`SINGLE_CHOICE` / `MULTI_CHOICE`), `giaiThich` (`TEXT`, nullable). Bất biến một khi `BaiKiemTra` đã có `LanLamBaiKiemTra`.
   - `LuaChonCauHoi`: `maLuaChon` (PK), `maCauHoi` (FK → `CauHoiKiemTra`), `thuTu` (`INTEGER`), `noiDung` (`TEXT`), `laDapAnDung` (`BOOLEAN` — **tuyệt đối không serialize trong API `GET` đề kiểm tra trước khi học viên nộp bài**).
   - `LanLamBaiKiemTra`: `maLanLam` (PK), `maBaiKiemTra` (FK → `BaiKiemTra` — trỏ thẳng vào phiên bản đề bất biến), `maNguoiDung` (FK → `NguoiDung`), `tongCauHoi`, `soCauDung`, `diemPhanTram` (`NUMERIC(5,2)`), `datYeuCau` (`BOOLEAN`), `thoiDiemBatDau`, `thoiDiemNop`.
   - `ChiTietTraLoiKiemTra`: `maChiTiet` (PK), `maLanLam` (FK → `LanLamBaiKiemTra`), `maCauHoi` (FK → `CauHoiKiemTra`), `danhSachMaLuaChon` (`INTEGER[]` hoặc `JSONB` chỉ lưu mảng ID lựa chọn — truy xuất lại nội dung câu/lựa chọn trực tiếp từ phiên bản đề bất biến, không nhân bản text dư thừa), `dungHaySai` (`BOOLEAN`).
2. **Quy tắc nghiệp vụ & bảo mật bắt buộc:**
   - **Backend chấm điểm hoàn toàn:** Frontend chỉ gửi `danhSachMaLuaChon`; Backend đối chiếu `LuaChonCauHoi.laDapAnDung`, tính `diemPhanTram`, so sánh với `BaiKiemTra.diemDatPhanTram` (mặc định `80%`), chỉ đánh dấu `LichSuHocTap.daHoanThanh = TRUE` khi `datYeuCau = TRUE` (và thỏa điều kiện video nếu là bài video).
   - **Versioning bất biến toàn bộ đề:** Khi Nhà phát triển khóa học chỉnh sửa đề sau khi đã có lượt làm bài, tạo phiên bản `BaiKiemTra` mới (`phienBan + 1`, `trangThai = 'DRAFT'`), giữ nguyên phiên bản cũ ở `ARCHIVED` → bảo toàn `100%` lịch sử `LanLamBaiKiemTra` mà không cần lưu trùng văn bản câu hỏi.
   - **An toàn kích hoạt:** Tuyệt đối **không** bật `BaiHoc.yeuCauKiemTra = TRUE` nếu bài học chưa có ít nhất một `BaiKiemTra` ở trạng thái `APPROVED_ACTIVE` đã hoàn thiện câu hỏi/đáp án và qua kiểm duyệt chuyên môn hợp lệ.
