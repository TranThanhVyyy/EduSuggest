# EDUSUGGEST-UTE — KỊCH BẢN TRÌNH DIỄN ĐỒ ÁN 4 ACTOR (12–15 PHÚT)

**Hệ thống:** `EduSuggest-UTE` (`http://localhost:5173` · Backend `http://127.0.0.1:8000` · PostgreSQL `EduSuggest` 48 bảng)  
**Khuyến nghị trình duyệt:** Mở **4 cửa sổ / Browser Profile độc lập** (hoặc 3 profile Chrome + 1 cửa sổ Ẩn danh) để giữ đăng nhập đồng thời cho cả 4 Actor, tránh xung đột `localStorage`:

| Cửa sổ | Actor | Tài khoản | URL khởi điểm |
|---|---|---|---|
| Cửa sổ 1 | **Học viên (USER)** | `linhphuong123` (Nguyễn Thị Phương Linh) | `http://localhost:5173/dashboard` |
| Cửa sổ 2 | **Nhà phát triển khóa học (PROVIDER)** | `tranphuctk` (Trần Phú Phúc) | `http://localhost:5173/provider` |
| Cửa sổ 3 | **Chuyên gia kiểm duyệt (EXPERT)** | `thanhvytk` (Trần Thanh Vỹ) | `http://localhost:5173/reviewer` |
| Cửa sổ 4 | **Quản trị viên (ADMIN)** | `admin` (Admin) | `http://localhost:5173/admin` |

---

## Phần 1 — Học viên: Khám phá, Gợi ý Cá nhân hóa & Học Video + Quiz bắt buộc (4 phút)
1. **Trang chủ & Dashboard (`http://localhost:5173/dashboard`):**
   - Trình bày Learning Overview (5 chỉ số thật: Đã đăng ký, Đang học, Hoàn thành, Chưa bắt đầu, Bài kiểm tra đã đạt), nút Tiếp tục học, Tiến độ khóa học và Gợi ý dành cho bạn.
2. **Thuật toán Gợi ý TF-IDF & Cosine Similarity (`http://localhost:5173/recommendations/courses`):**
   - Giải thích cách trích xuất từ khóa học thuật tiếng Việt + giữ nguyên thuật ngữ CNTT (`Python`, `PostgreSQL`, `Vue`, `Docker`), lọc tuyệt đối khóa `APPROVED + VISIBLE` (`HiddenLeaks = 0`).
3. **Học Video MP4 nội bộ & Quiz bắt buộc M2 (`http://localhost:5173/learning/191`):**
   - Phát video MP4 nội bộ (HTTP 206 Range Streaming, tua nhanh mượt, bảo mật bằng Stream Ticket ngắn hạn).
   - Chỉ thanh tiến độ bài học bên phải (đồng bộ giữa MP4 nội bộ & YouTube nhúng) và trạng thái **Chờ kiểm tra** khi đạt ngưỡng video.
   - Mở bài kiểm tra bắt buộc M2 (chấm điểm trên Backend, đạt `>= 80%` mới đánh dấu hoàn thành bài học).
   - Xem tab **Công cụ học tập (M3)** và chức năng **Đánh giá & Chia sẻ khóa học (M5)**.

## Phần 2 — Nhà phát triển khóa học: Biên soạn, Excel Import, TF-IDF Similarity & Mở lại cập nhật (3 phút)
1. **Quản lý khóa học (`http://localhost:5173/provider/courses`):**
   - Giới thiệu danh sách khóa học thuộc `tranphuctk` (bao gồm `#136` *Flutter và Dart*, `399.000 đ`; `#208` *Embedded C* 3/3 MP4 nội bộ).
2. **Import Excel `.xlsx` & Cảnh báo nội dung tương tự (TF-IDF + Cosine Similarity):**
   - Trình diễn nút kiểm tra nội dung tương tự (giải thích hệ thống cảnh báo hỗ trợ, không tự kết luận đạo văn; quyết định cuối thuộc Chuyên gia).
3. **Mở lại khóa học để cập nhật (GĐ8.4 Fail-Closed):**
   - Cho thấy khóa chưa có học viên (`#136`) mở lại được sang `NEEDS_REVISION / HIDDEN` (tạm ngừng mua mới), trong khi khóa đã có học viên `ACTIVE` bị chặn an toàn `409 Conflict` để bảo toàn quyền học & tránh lộ nội dung chưa kiểm duyệt.

## Phần 3 — Chuyên gia kiểm duyệt & Assignment Worker (3 phút)
1. **Hàng đợi phân công tự động (`prod-assignment-worker-01`):**
   - Trên cửa sổ **Admin** (`/admin/reviews`), cho thấy Worker chạy độc lập với `SKIP LOCKED + Lease + Fencing Token`, cách ly hoàn toàn `13` tài khoản nghiên cứu mô phỏng.
2. **Thẩm định & Phê duyệt (`http://localhost:5173/reviewer/assignments`):**
   - Trên cửa sổ **`thanhvytk`**, mở Review Workspace xem nội dung, video, quiz và ra quyết định **Phê duyệt**.
   - Giải thích 2 tác động nguyên tử khi Chuyên gia phê duyệt: (a) tự động kích hoạt các đề quiz hợp lệ sang `APPROVED_ACTIVE` (`yeuCauKiemTra=TRUE`) và (b) cấp `QuyenHuongHoaHong` (`5%`) cho chuyên gia.

## Phần 4 — Admin Công khai, Thanh toán VNPAY Sandbox & Phân chia Doanh thu 80/5/15 (4 phút)
1. **Tách biệt thẩm quyền (`http://localhost:5173/admin/visibility`):**
   - Admin công khai (`VISIBLE`) khóa học đã được Chuyên gia phê duyệt (Admin không duyệt học thuật thay Chuyên gia).
   - Nhấn mạnh: khi Admin ẩn khóa (`HIDDEN`), học viên đã sở hữu (`ACTIVE`) **vẫn tiếp tục học bình thường**, chỉ chặn đăng ký/mua mới.
2. **Thanh toán VNPAY Sandbox (`linhphuong123` → Giỏ hàng → VNPAY Sandbox):**
   - Thêm khóa trả phí `#136` (`399.000 đ`) vào giỏ hàng → Tạo đơn hàng → Chuyển sang **VNPAY Sandbox** → Xác nhận thanh toán thử nghiệm *(lưu ý rõ với Hội đồng đây là môi trường Sandbox, không thu tiền thật)*.
   - Quay về `PaymentResultView`: Backend tự động gọi **VNPAY QueryDR Server-to-Server** (`POST /api/orders/{id}/verify-payment`) xác minh chữ ký HMAC-SHA512 → chuyển `PAID` → cấp `DangKyKhoaHoc ACTIVE` → ghi sổ cái bất biến `PhanChiaDoanhThu` (`319.200 đ` Nhà phát triển 80% · `19.950 đ` Chuyên gia 5% · `59.850 đ` Nền tảng 15% · lệch `0 đ`).
3. **Đối soát đồng bộ 3 phía:**
   - Mở `/provider/sales` (`tranphuctk`), `/reviewer/commissions` (`thanhvytk`) và `/admin/commerce` (`admin`) đối chiếu tổng tiền khớp tuyệt đối `0 đ` chênh lệch.

---

## Khởi động lại toàn bộ hệ thống trước giờ Bảo vệ
Chạy duy nhất lệnh sau để khởi động `pg`, Backend `:8000` (tự nạp `PAYMENT_MODE=SANDBOX` + `ALLOW_SANDBOX_RETURN_SETTLEMENT=True`), `prod-assignment-worker-01` và Frontend `:5173`:
```powershell
powershell -ExecutionPolicy Bypass -File "D:\đồ án\EduSuggest\start_edusuggest.ps1"
```

## Phương án Dự phòng (Fallback Plan) khi Bảo vệ
- **Nếu mạng/cổng VNPAY Sandbox bảo trì hoặc chậm:** Trình diễn kết quả kiểm thử tự động `test_phase90_vnpay_querydr_sync.py` (`5/5 PASS`), giải thích kiến trúc QueryDR Server-to-Server & sổ cái bất biến `PhanChiaDoanhThu`, và cho xem lịch sử đối soát tại `/admin/commerce`.
- **Nếu YouTube nhúng gặp sự cố mạng:** Ưu tiên demo trực tiếp trên **7 khóa học đã tích hợp 100% video MP4 nội bộ** (`#191`, `#181`, `#124`, `#208`, `#9`, `#27`, `#148`) — phát trực tiếp từ Private Storage nội bộ (`127.0.0.1:8000`) không phụ thuộc Internet!
