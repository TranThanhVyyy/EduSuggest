# EDUSUGGEST-UTE — TÀI LIỆU HỖ TRỢ BẢO VỆ ĐỒ ÁN TỐT NGHIỆP

**Hệ thống:** EduSuggest-UTE — Nền tảng Học tập Trực tuyến, Kiểm duyệt Chuyên gia Tự động & Gợi ý Cá nhân hóa  
**Stack công nghệ:** Vue 3 + Vite + Tailwind CSS · FastAPI + SQLAlchemy 2.0 + Alembic · PostgreSQL 16 (`EduSuggest`, revision `b4c5d6e7f8a9`, **50 bảng**) · JWT + Argon2id · Google OIDC (`google-auth`) · VNPAY Sandbox · TF-IDF & Cosine Similarity · M7 Provider Specialization Control

---

## 1. Kiến trúc tổng thể hệ thống

```mermaid
flowchart TB
    subgraph Client["Trình duyệt Web (Vue 3 + Vite + Tailwind CSS · :5173)"]
        U["Học viên (USER)"]
        P["Nhà phát triển khóa học (PROVIDER)"]
        E["Chuyên gia kiểm duyệt (EXPERT)"]
        A["Quản trị viên (ADMIN)"]
    end

    subgraph Backend["FastAPI Application Server (:8000)"]
        AUTH["Auth & RBAC (JWT + Argon2id + Google OIDC)"]
        WF["Workflow & Course Builder (Excel .xlsx, Video, Quiz M2, Tools M3)"]
        REC["Recommendation Engine & Course Similarity (TF-IDF + Cosine)"]
        COM["Marketplace & VNPAY Sandbox + M4 Revenue Sharing (80/5/15)"]
        MEDIA["Private Video Streaming (HTTP 206 Range + Stream Ticket + WebVTT)"]
    end

    subgraph Worker["Standalone Durable Queue Worker"]
        AW["prod-assignment-worker-01 (SKIP LOCKED + Lease + Fencing Token)"]
    end

    subgraph Storage["Lưu trữ dữ liệu"]
        PG[("PostgreSQL EduSuggest (48 bảng · a3b4c5d6e7f8)")]
        FS["Private Storage (26 MP4 nội bộ · 1,616.1 MB · 48 WebVTT · PDF/DOCX)"]
    end

    Client --> Backend
    Backend --> PG
    Backend --> FS
    AW --> PG
```

---

## 2. ERD phân nhóm nghiệp vụ (48 bảng thực tế trên PostgreSQL `EduSuggest`)

### Nhóm 1 — Tài khoản, Phân quyền & Xác thực (6 bảng)
`VaiTro`, `NguoiDung`, `TaiKhoanLienKet` (M6 Google OIDC), `TokenThuHoi`, `NhaCungCapKhoaHoc`, `DonXinNhaCungCap`.

### Nhóm 2 — Danh mục, Khóa học, Bài học, Tài liệu & Công cụ (9 bảng)
`DanhMuc`, `KhoaHoc`, `BaiHoc`, `TaiLieu`, `LichSuHocTap`, `DanhGiaKhoaHoc` (M5), `CongCuHocTap` (M3), `LienKetCongCuHocTap` (M3), `ThongBao`.

### Nhóm 3 — Kiểm tra kiến thức bắt buộc M2 (4 bảng)
`BaiKiemTra`, `CauHoiKiemTra`, `LuaChonKiemTra`, `LanLamBaiKiemTra`, `ChiTietTraLoiKiemTra`.

### Nhóm 4 — Kiểm duyệt & Phân công chuyên gia tự động (11 bảng)
`ChuyenGia`, `ChuyenMon`, `ChuyenGiaChuyenMon`, `ChuyenMonDanhMuc`, `CauHinhPhanCong`, `HangDoiPhanCong`, `PhanCongKiemDuyet`, `DanhGiaChuyenGia`, `ViPhamChuyenGia`, `NhatKyKyLuatChuyenGia`, `YeuCauTamNgungChuyenGia`.

### Nhóm 5 — Thương mại, Thanh toán VNPAY & Phân chia doanh thu M4 (14 bảng)
`YeuThich`, `GioHang`, `ChiTietGioHang`, `DonHang`, `ChiTietDonHang`, `ThanhToan`, `PhuongThucThanhToan`, `DangKyKhoaHoc`, `HoanTienNgoaiLe`, `LanThuHoanTien`, `BaoCaoSuCoThanhToan`, `SuKienThanhToan`, `TacVuDoiSoatThanhToan`, `ChinhSachHoaHong`, `QuyenHuongHoaHong`, `PhanChiaDoanhThu`.

*(Cùng các bảng hệ thống hỗ trợ tìm kiếm/tương tác và `alembic_version`, tổng cộng 48 bảng công khai trong schema `public`.)*

```mermaid
erDiagram
    NguoiDung ||--o{ DangKyKhoaHoc : "sở hữu quyền học"
    NguoiDung ||--o| NhaCungCapKhoaHoc : "là nhà phát triển"
    NguoiDung ||--o| ChuyenGia : "là chuyên gia"
    NguoiDung ||--o{ TaiKhoanLienKet : "liên kết Google"
    NhaCungCapKhoaHoc ||--o{ KhoaHoc : "biên soạn"
    DanhMuc ||--o{ KhoaHoc : "phân loại"
    KhoaHoc ||--o{ BaiHoc : "gồm bài học"
    BaiHoc ||--o{ BaiKiemTra : "gắn đề M2"
    KhoaHoc ||--o{ HangDoiPhanCong : "tạo lệnh phân công"
    KhoaHoc ||--o{ PhanCongKiemDuyet : "được phân công"
    ChuyenGia ||--o{ PhanCongKiemDuyet : "tiếp nhận"
    PhanCongKiemDuyet ||--o| DanhGiaChuyenGia : "quyết định duyệt"
    KhoaHoc ||--o{ ChiTietDonHang : "được mua"
    DonHang ||--o{ ChiTietDonHang : "chứa"
    DonHang ||--o{ ThanhToan : "thanh toán VNPAY"
    ChiTietDonHang ||--o| PhanChiaDoanhThu : "chia 80/5/15"
    ChinhSachHoaHong ||--o{ PhanChiaDoanhThu : "áp dụng phiên bản"
    QuyenHuongHoaHong ||--o{ PhanChiaDoanhThu : "xác định chuyên gia"
```

---

## 3. Sơ đồ Use Case tổng thể 4 Actor

| Actor | Nhóm Use Case chính |
|---|---|
| **Học viên (USER)** | Đăng ký/Đăng nhập (mật khẩu / Google OIDC), Khám phá & tìm kiếm khóa học/tài liệu, Nhận gợi ý cá nhân hóa TF-IDF, Yêu thích, Giỏ hàng & Thanh toán VNPAY Sandbox, Học video nội bộ (HTTP 206 + phụ đề Việt–Anh + lưu tiến độ M1), Làm bài kiểm tra bắt buộc M2, Đánh giá & chia sẻ khóa học M5, Đăng ký trở thành Nhà phát triển khóa học |
| **Nhà phát triển khóa học (PROVIDER)** | Quản lý hồ sơ, Tạo/chỉnh sửa khóa học (Course Builder), Nhập khóa học từ Excel `.xlsx`, Upload video MP4/phụ đề/tài liệu, Soạn quiz M2 & gắn công cụ M3, Kiểm tra nội dung tương tự TF-IDF, Gửi kiểm duyệt nguyên tử, Theo dõi lịch sử duyệt & gửi lại khi cần chỉnh sửa, Xem doanh thu & phản hồi đánh giá học viên |
| **Chuyên gia kiểm duyệt (EXPERT)** | Hoàn thiện hồ sơ & chuyên môn, Gửi xác minh, Tiếp nhận/từ chối nhiệm vụ được phân công tự động, Thẩm định nội dung/video/quiz/tài liệu trong Workspace, Ra quyết định (Phê duyệt / Yêu cầu chỉnh sửa / Từ chối), Quản lý tạm ngừng & theo dõi kỷ luật/hoa hồng M4 |
| **Quản trị viên (ADMIN)** | Trung tâm điều hành & thống kê, Quản lý tài khoản/phân quyền/đơn đăng ký NPH, Xác minh hồ sơ chuyên gia, Giám sát hàng đợi phân công & trạng thái Assignment Worker, Điều phối/khôi phục/yêu cầu gửi lại, Quản lý danh mục/chuyên môn/công cụ, Công khai/ẩn khóa học đã duyệt (không duyệt thay Chuyên gia), Quản lý đánh giá vi phạm M5, Quản lý thương mại/đối soát/chính sách hoa hồng M4 |

---

## 4. Quy trình nghiệp vụ trọng tâm (Sequence Diagrams)

### 4.1. Quy trình Gửi duyệt → Worker phân công tự động → Kiểm duyệt → Công khai
```mermaid
sequenceDiagram
    participant P as Nhà phát triển (PROVIDER)
    participant API as FastAPI Backend
    participant DB as PostgreSQL (EduSuggest)
    participant W as Assignment Worker
    participant E as Chuyên gia (EXPERT)
    participant A as Quản trị viên (ADMIN)

    P->>API: POST /api/provider/courses/{id}/submit
    API->>DB: Lock KhoaHoc FOR UPDATE + PENDING + round+1 + INSERT HangDoiPhanCong (atomic)
    Note over API,DB: Nếu enqueue lỗi → ROLLBACK toàn bộ
    W->>DB: Claim job (FOR UPDATE SKIP LOCKED + Lease + Fencing Token)
    W->>DB: Chấm điểm chuyên gia VERIFIED theo chuyên môn, tải, kinh nghiệm, công bằng
    W->>DB: INSERT PhanCongKiemDuyet (ASSIGNED) + ThongBao + job DONE
    E->>API: Accept → Start → Decision (APPROVED)
    API->>DB: INSERT DanhGiaChuyenGia + KhoaHoc APPROVED + QuyenHuongHoaHong
    A->>API: PATCH /api/admin/courses/{id}/visibility (VISIBLE)
    API->>DB: Công khai khóa học cho Học viên
```

### 4.1b. Activity Diagram — Mở lại Khóa học đã APPROVED để Cập nhật & Kiểm duyệt lại (Fail-Closed)
```mermaid
flowchart TD
    S([Nhà phát triển chọn Mở lại để cập nhật]) --> C1{Khóa đang APPROVED<br/>và thuộc quyền sở hữu?}
    C1 -- Không --> E1[403 / 409 Từ chối]
    C1 -- Có --> C2{Có học viên ACTIVE<br/>hoặc đơn PENDING chưa hết hạn<br/>hoặc giao dịch đang đối soát?}
    C2 -- Có --> E2[409 Fail-Closed:<br/>Giữ nguyên APPROVED/VISIBLE<br/>Bảo toàn quyền học & lịch sử]
    C2 -- Không --> A1[Chuyển NEEDS_REVISION + HIDDEN<br/>Tạm ngừng đăng ký & mua mới<br/>Invalidate Recommendation Cache]
    A1 --> A2[Nhà phát triển chỉnh sửa & Gửi duyệt lại]
    A2 --> A3[Assignment Worker phân công Chuyên gia VERIFIED]
    A3 --> A4[Chuyên gia thẩm định & Phê duyệt<br/>Kích hoạt quiz APPROVED_ACTIVE + QuyenHuongHoaHong]
    A4 --> A5[Quản trị viên công khai VISIBLE]
    A5 --> Z([Hoàn tất — Bảo toàn 80/5/15])
```

### 4.2. Quy trình Mua khóa học VNPAY Sandbox & Phân chia doanh thu M4
```mermaid
sequenceDiagram
    participant U as Học viên (USER)
    participant API as FastAPI Backend
    participant VN as VNPAY Sandbox
    participant DB as PostgreSQL (EduSuggest)

    U->>API: POST /api/commerce/checkout (tạo DonHang + ChiTietDonHang)
    API->>VN: Tạo URL thanh toán ký HMAC-SHA512
    U->>VN: Xác nhận thanh toán Sandbox
    VN->>API: Return/IPN callback (xác minh chữ ký + số tiền + idempotency)
    API->>DB: ThanhToan PAID + DangKyKhoaHoc ACTIVE
    API->>DB: Tra ChinhSachHoaHong v1 (80/5/15) & QuyenHuongHoaHong
    API->>DB: Ghi sổ bất biến PhanChiaDoanhThu (Decimal ROUND_HALF_UP, không dùng float)
```

### 4.3. Quy trình Học Video nội bộ (M1) & Quiz bắt buộc (M2)
```mermaid
sequenceDiagram
    participant U as Học viên (USER)
    participant API as FastAPI Backend
    participant FS as Private Storage

    U->>API: GET /api/learning/lessons/{id}/video-access
    API-->>U: Stream Ticket ngắn hạn + danh sách phụ đề WebVTT (vi/en)
    U->>API: GET /api/learning/video-stream/{ticket} (Header: Range: bytes=0-...)
    API->>FS: Đọc dải byte thực tế
    API-->>U: HTTP 206 Partial Content
    U->>API: PUT /api/learning/lessons/{id}/progress (lưu viTriXemCuoiGiay, viTriXaNhatGiay)
    Note over U,API: Đạt >= 90% thời lượng video → mở khóa bài kiểm tra M2
    U->>API: POST /api/learning/lessons/{id}/quiz/attempts (chấm điểm server-side)
    API-->>U: Đạt điểm chuẩn → Đánh dấu daHoanThanh = True
```

---

## 5. Mô hình TF-IDF & Cosine Similarity và Kết quả thực nghiệm

- **Biểu diễn vector:** Mỗi khóa học được trích xuất từ tiêu đề, mô tả, mục tiêu đào tạo, chương trình bài học và kết quả đạt được; chuẩn hóa tiếng Việt đồng thời giữ nguyên thuật ngữ kỹ thuật (`Python`, `Vue`, `React`, `PostgreSQL`, `Docker`, `REST API`, `C++`, `C#`), loại từ dừng và vector hóa bằng **TF-IDF**.
- **Độ đo tương đồng Cosine:**
  $$\text{sim}(u, c) = \frac{\mathbf{v}_u \cdot \mathbf{v}_c}{\|\mathbf{v}_u\| \, \|\mathbf{v}_c\|}$$
- **Kết quả benchmark trên snapshot hiện hành (`834a99ec3a1f90b4`, 120 khóa / 101 công khai):**
  - **Recommendation Engine (`K=5`, 43 học viên ACTIVE, đánh giá offline theo danh mục quan tâm):** `Precision@5 = 0.9767`, `Recall@5 = 0.5220`, `F1@5 = 0.6690`, `NDCG@5 = 0.9850`, `MRR = 1.0000`, `Coverage@5 = 77.2%` (`Coverage@10 = 84.2%`), `Cold = 884.9ms`, `Warm = 42.2ms`, `P95 = 48.9ms`, `HiddenLeaks = 0`.
  - **Course Similarity Engine (Phạm vi từng Nhà phát triển — Owner-Scoped):** Hoạt động độc lập với Recommendation Engine, xây dựng corpus TF-IDF và cache cô lập hoàn toàn theo `(database, maNhaCungCap)` ngay từ tầng truy vấn SQL (`WHERE k."maNhaCungCap" = :pid`). Mục đích là giúp Nhà phát triển khóa học tránh vô tình đăng tải trùng lặp khóa học của chính mình (bao gồm cả `DRAFT`, `PENDING`, `APPROVED`, `HIDDEN`, `REJECTED`, `NEEDS_REVISION`; tự loại trừ khóa đang sửa; không so sánh hay để lộ nội dung của Nhà phát triển khác; không chặn lưu bản nháp). Khi Chuyên gia kiểm duyệt xem phân tích tương đồng, hệ thống vẫn giới hạn đúng trong kho khóa học của chủ sở hữu khóa học đó. Bộ kiểm thử cô lập **TC01–TC14 (`14/14 PASS`)** + **Recommendation non-regression (`16/16 PASS`)** xác nhận hai nghiệp vụ tách biệt tuyệt đối.
  - *Lưu ý minh bạch học thuật:* Tập dữ liệu đánh giá offline Recommendation Engine và `13` tài khoản chuyên gia mô phỏng (`official_expert_01..13`, đã cách ly vận hành) thuộc bộ nghiên cứu thực nghiệm, **không trình bày thành dữ liệu người dùng thực tế**. Toàn bộ giao dịch thanh toán hiện tại chạy ở môi trường **VNPAY Sandbox** (không thu tiền thật, **không trình bày thành doanh thu thương mại thực tế**).

---

## 6. Kịch bản Demo trực tiếp khi Bảo vệ Đồ án (4 Actor · 12–15 phút)

1. **Học viên (USER — `http://localhost:5173`):**
   - Đăng nhập bằng tài khoản học viên (`linhphuong123`), xem **Dashboard Học viên** (tổng quan tiến độ, tiếp tục học, gợi ý cá nhân hóa TF-IDF).
   - Mở khóa học chất lượng cao **`#191` (Giải thuật sắp xếp và tìm kiếm)** hoặc **`#181` (Nền tảng Mạng Internet)**: phát video MP4 nội bộ (HTTP 206 Range Streaming, tua nhanh), kiểm tra lưu vị trí xem (`viTriXemCuoiGiay`, `viTriXaNhatGiay`), làm bài kiểm tra bắt buộc M2 (`APPROVED_ACTIVE`, chấm điểm server-side `>= 80%`), đánh giá & chia sẻ khóa học (M5).
   - Cho xem trang **Gợi ý cá nhân hóa** (`/recommendations/courses`) và quy trình **Giỏ hàng → Thanh toán VNPAY Sandbox** (hiển thị rõ nhãn môi trường thử nghiệm Sandbox).
2. **Nhà phát triển khóa học (PROVIDER — `/provider`):**
   - Mở danh sách khóa học, trình diễn **Import khóa học từ Excel `.xlsx`**, **Cảnh báo nội dung tương tự TF-IDF & Cosine Similarity**, quản lý **Công cụ hỗ trợ học tập (M3)**.
   - Trình diễn cơ chế **Mở lại để cập nhật** trên khóa `#27` (0 học viên → `NEEDS_REVISION / HIDDEN` tạm ngừng đăng ký mới → gửi duyệt lại) và cho thấy cơ chế **Fail-Closed `409`** khi thử mở lại khóa `#9` đang có 5 học viên `ACTIVE`.
   - Mở `/provider/sales` xem đối soát doanh thu `80%`.
3. **Chuyên gia kiểm duyệt (EXPERT — `/reviewer`):**
   - Mở nhiệm vụ được **Assignment Worker** phân công tự động, vào Review Workspace kiểm tra nội dung bài học, video nội bộ, đề kiểm tra M2.
   - Ra quyết định **Phê duyệt** → hệ thống tự động kích hoạt quiz `APPROVED_ACTIVE` (`yeuCauKiemTra=TRUE`) và cấp `QuyenHuongHoaHong` (`5%`).
   - Mở `/reviewer/commissions` xem hoa hồng kiểm duyệt M4.
4. **Quản trị viên (ADMIN — `/admin`):**
   - Mở `/admin/reviews` giám sát hàng đợi phân công & trạng thái `prod-assignment-worker-01`.
   - Mở `/admin/visibility` công khai khóa học đã được Chuyên gia phê duyệt (`VISIBLE`), giải thích tách biệt thẩm quyền (Admin không tự duyệt học thuật).
   - Mở `/admin/commerce` đối soát đơn hàng VNPAY Sandbox, chính sách hoa hồng `80% / 5% / 15%` và sổ cái `PhanChiaDoanhThu` (lệch `0 đ`).

---

## 7. Hiện trạng Nội dung, Giới hạn Hệ thống & Hướng Phát triển Tương lai

### 7.1. Hiện trạng nội dung đã chuẩn hóa
- **48 bảng PostgreSQL** (`EduSuggest`, Alembic single head `a3b4c5d6e7f8`), `120` khóa học (`101` công khai), `421` bài học, `242` tài liệu (`226` công khai), `12` công cụ học tập (`15` liên kết).
- **26 video MP4 nội bộ** (`1,616.1 MB`, H.264/AAC `+faststart`, HTTP 206 Range Streaming) phủ trọn bộ **7 khóa học `100%`** (`#191`, `#181`, `#124`, `#208`, `#9`, `#27`, `#148`) và `1/5` bài khóa `#19` (4 bài còn lại đã có kịch bản giảng dạy & thực hành nguyên bản tại [KH19_LINUX_RECORDING_AND_LAB_GUIDE.md](KH19_LINUX_RECORDING_AND_LAB_GUIDE.md)).
- **26 đề kiểm tra (`130` câu hỏi):** `6` đề `APPROVED_ACTIVE` (`#191`, `#181`) và `20` đề `DRAFT` chờ Chuyên gia kiểm duyệt hợp lệ (không tự kích hoạt qua SQL).
- **Kiểm thử tự động:** Full Backend Regression **`310/310 PASS`**, Vite Production Build **PASS**.

### 7.2. Giới hạn hiện tại (minh bạch kỹ thuật)
1. **Cập nhật khóa đã có học viên (`active_learners > 0`):** Schema 48 bảng hiện lưu một bản ghi duy nhất cho mỗi khóa học/bài học, nên khóa đã có học viên đang theo học được khóa sửa trực tiếp (Fail-Closed `409`) để bảo toàn quyền học và tránh lộ nội dung chưa duyệt; Nhà phát triển tạo khóa mới cho phiên bản cập nhật (còn Admin ẩn khóa cũ vẫn bảo toàn 100% quyền học của học viên đã mua).
2. **Giấy phép học liệu mở (`CC BY-NC-SA`):** Một số video từ Harvard CS50x / MIT OCW mang giấy phép phi thương mại (`NC`); khóa miễn phí (`0 đ`) không mặc nhiên đồng nghĩa đáp ứng điều khoản phi thương mại khi thương mại hóa nền tảng → cần thay thế bằng học liệu tự ghi hình hoặc giấy phép `CC BY` / `CC BY-SA` trước khi triển khai kinh doanh thật.
3. **Thanh toán VNPAY & Google OAuth:** Thanh toán đang chạy ở chế độ `VNPAY_SANDBOX`; đăng nhập Google OIDC (M6) đã hoàn thiện mã nguồn nhưng chỉ kích hoạt khi chủ hệ thống cấu hình `GOOGLE_AUTH_ENABLED=True` + `GOOGLE_CLIENT_ID` và `VITE_GOOGLE_CLIENT_ID`.
4. **Cần thao tác nghiệm thu trực tiếp của chủ tài khoản:** Hoàn thiện hồ sơ & xác minh chuyên gia `thanhvytk`, duyệt sống khóa `#27` và xác nhận thanh toán VNPAY Sandbox cho 1 khóa trả phí mới được duyệt.

### 7.3. Hướng phát triển tương lai
- Bổ sung bảng bản nháp tối giản (`BanNhapCapNhatKhoaHoc`) để hỗ trợ cập nhật khóa học đã có học viên mà không cần tạo khóa mới.
- Tự ghi hình/sản xuất bộ bài giảng nguyên bản tiếng Việt (bắt đầu từ 4 bài Linux KH#19) để làm chủ 100% bản quyền thương mại.
- Chuyển đổi cấu hình VNPAY sang môi trường `LIVE` (đã có sẵn cơ chế cô lập `SANDBOX/LIVE`), bật Google OIDC production, và mở rộng hệ thống gợi ý Hybrid (kết hợp TF-IDF Content-Based với Collaborative Filtering khi lượng tương tác người dùng thật tăng trưởng).
