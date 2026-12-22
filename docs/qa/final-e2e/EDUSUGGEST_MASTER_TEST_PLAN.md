# EDUSUGGEST-UTE — MASTER TEST PLAN (FINAL E2E)

**Dự án:** EduSuggest-UTE (`D:\đồ án\EduSuggest`)  
**Phiên bản schema:** PostgreSQL `EduSuggest` · Alembic single head `a3b4c5d6e7f8` · **48 bảng**  
**Môi trường chính thức:** Frontend `http://localhost:5173` · Backend `http://127.0.0.1:8000` · Assignment Worker `prod-assignment-worker-01` · Thanh toán `VNPAY_SANDBOX`  
**Môi trường kiểm thử cô lập:** `EduSuggest_phase4_test` (PostgreSQL, cùng schema `a3b4c5d6e7f8`)

---

## 1. Phạm vi Kiểm thử
- **Ưu tiên P0:** Khắc phục triệt để lỗi **"Chờ VNPay"** (Return URL / Localhost IPN / Server-to-Server QueryDR / 4 đơn `#14–#17` / Trạng thái UI tiếng Việt).
- **4 Actor chính thức:**
  1. **Học viên (USER):** Nguyễn Thị Phương Linh (`linhphuong123`, `maNguoiDung=27`, `ACTIVE`).
  2. **Chuyên gia kiểm duyệt (EXPERT):** Trần Thanh Vỹ (`thanhvytk`, `maNguoiDung=154`, `maChuyenGia=39`, `trangThaiHoSo=DRAFT`).
  3. **Nhà phát triển khóa học (PROVIDER):** Trần Phú Phúc (`tranphuctk`, `maNguoiDung=26`, `maNhaCungCap=5`, `ACTIVE`).
  4. **Quản trị viên (ADMIN):** Admin (`admin`, `maNguoiDung=13`, `ACTIVE`).
- **Phạm vi kỹ thuật:** Auth & RBAC, Catalog & Search, Recommendation Engine (TF-IDF + Cosine), Course Similarity, Wishlist/Cart/Checkout, VNPAY Sandbox + QueryDR, M4 Revenue Sharing (80/5/15), Assignment Worker, Video MP4 HTTP 206 + YouTube, M2 Quiz bắt buộc, M3 Learning Tools, M5 Reviews, Reopen-for-Revision (GĐ8.4), Bảo toàn quyền học khi ẩn khóa, Responsive 6 viewports (`320, 375, 768, 1024, 1440, 1920px`), Bảo mật (RBAC/IDOR/Concurrency/Append-only Ledger), Toàn vẹn Database.

## 2. Nguyên tắc & Điều kiện Kiểm thử
- Chỉ sử dụng 4 tài khoản chủ đạo trên môi trường chính thức; không tạo tài khoản giả, không đổi mật khẩu, không bypass JWT.
- Các kịch bản phá hủy, lỗi chữ ký, callback giả lập, concurrency và bảo mật chạy trên DB cô lập `EduSuggest_phase4_test`.
- Không tự xác minh hồ sơ `thanhvytk`, không tự phê duyệt khóa học thay Chuyên gia, không chuyển đơn hàng sang `PAID` bằng SQL, không giao dịch VNPAY LIVE.
- Google Authentication (M6) ghi nhận `BLOCKED` do chưa cấu hình `GOOGLE_CLIENT_ID` / `VITE_GOOGLE_CLIENT_ID` thực tế.

## 3. Tiêu chí Nghiệm thu
1. **P0 VNPay:** Giải quyết nguyên nhân gốc "Chờ VNPay" trên localhost bằng VNPAY QueryDR server-to-server (xác minh HMAC-SHA512, không tin Return URL đơn lẻ), kiểm chứng 5/5 test cô lập PASS và sẵn sàng xác nhận giao dịch Sandbox sống bởi chủ dự án.
2. **Backend Regression:** 100% PASS (`315/315`) trên `EduSuggest_phase4_test`, `0` fail/error/skip.
3. **Live Browser & Responsive:** `0` console error, `0` page error, `0` HTTP 500, `0` tràn ngang trên 6 viewports (`320–1920px`), `10/10` route guards chặn truy cập trái phép.
4. **Database Integrity:** `0` quyền học trùng, `0` đơn PAID thiếu quyền học, `0` khóa chưa duyệt công khai, `0` lệch phân chia doanh thu, `26/26` MP4 tồn tại trên đĩa (`1,616.1 MB`).
5. **Backup & Restore:** Tạo bản sao lưu đầy đủ kèm SHA-256 manifest và kiểm chứng `pg_restore` thành công trên DB tạm.
