# EDUSUGGEST – GĐ6.5H: PAYMENT CONSENT & SECURITY ARCHITECTURE REPORT

**Ngày thiết kế:** 2026-11-27  
**Nguyên tắc cốt lõi:** Không thu thập/lưu trữ dữ liệu thẻ nhạy cảm (PCI-DSS SAQ-A aligned), không tự động trừ tiền, tách biệt tuyệt đối giữa đồng ý lưu thẻ và đồng ý thanh toán từng đơn hàng.

---

## 1. Mã hóa & Bảo vệ Token thanh toán

| Yêu cầu bảo mật | Thiết kế áp dụng trong EduSuggest |
|---|---|
| **Mã hóa lưu trữ (Encryption at Rest)** | Mã hóa `vnp_token` bằng **AES-256-GCM** (hoặc Fernet/HKDF-SHA256) với khóa độc lập `PAYMENT_TOKEN_ENCRYPTION_KEY` nạp qua runtime env riêng (**tách khỏi DB và tách khỏi `SECRET_KEY` JWT**), hỗ trợ `key_version` để xoay vòng khóa (key rotation). |
| **Chống rò rỉ dữ liệu thẻ** | **TUYỆT ĐỐI KHÔNG** lưu PAN đầy đủ, CVV/CVC, PIN, OTP, mật khẩu Internet Banking. Chỉ lưu `soTheChe` (vd `970419******2198` / `•••• 2198`), `maNganHang`, `loaiThe`. |
| **Không trả token thô về Frontend** | Mọi API trả về `maPhuongThuc` (ID nội bộ) + thông tin hiển thị đã che; `tokenMaHoa` không bao giờ xuất hiện trong Pydantic response schema, JSON log hay `SuKienThanhToan`. |
| **Chống truy cập chéo vai trò & IDOR** | Mọi thao tác xem/chọn/đặt mặc định/hủy liên kết kiểm tra cứng `PhuongThucThanhToan.maNguoiDung == current_user.maNguoiDung`. **ADMIN và PROVIDER không có endpoint hay quyền truy cập `tokenMaHoa`.** |
| **Chống Token Substitution & Cross-Environment** | Backend kiểm tra đồng thời `maNguoiDung`, `trangThai == 'ACTIVE'`, `moiTruongThanhToan == current_env` và `maMerchant == configured_tmn_code`. Token `SANDBOX` bị chặn cứng ở chế độ `LIVE` (và ngược lại). |
| **Chống Replay / Double-Click / Price Tampering** | Bắt buộc `Idempotency-Key` + `tongTienXacNhan` + row lock `FOR UPDATE`; không tự động retry giao dịch `UNKNOWN`. |

---

## 2. Tách bạch 2 loại Đồng ý (Consent) độc lập

1. **Đồng ý lưu phương thức thanh toán (Storage Consent):**
   - Lưu trực tiếp trên `PhuongThucThanhToan`: `thoiDiemDongYLuu`, `phienBanChinhSachLuu` (vd `"v1.0-sandbox"`).
   - **Không có giá trị ủy quyền trừ tiền tự động.**
2. **Đồng ý thanh toán từng đơn hàng (Per-Order Payment Consent):**
   - Ghi nhận vào sự kiện bất biến `SuKienThanhToan` (`loaiSuKien = "PAYMENT_CONSENT_CONFIRMED"`) gắn chính xác với: `maNguoiDung`, `maDonHang`, `soTien`, `maPhuongThuc` (nếu dùng token), `moiTruongThanhToan`, `thoiDiemXacNhan` (UTC).
   - Khi đơn hàng đổi giá (`HTTP 409`), sự đồng ý cũ vô hiệu và người dùng phải xác nhận lại trên tổng tiền mới.

---

## 3. Tích hợp Financial Integrity hiện có

- **Token KHÔNG phải bằng chứng thanh toán thành công:** Quyền học (`DangKyKhoaHoc`) chỉ được kích hoạt sau khi nhận VNPay IPN hợp lệ (`vnp_ResponseCode == "00"` VÀ `vnp_TransactionStatus == "00"` + chữ ký `HMAC-SHA512` hợp lệ + đúng số tiền).
- **`token_create` chỉ tạo phương thức thanh toán**, tuyệt đối không tạo `DonHang` hay cấp `DangKyKhoaHoc`.
- **Hoàn tiền (`HoanTienNgoaiLe`)** luôn tham chiếu giao dịch gốc (`maThanhToan`, `maGiaoDichNoiBo`, `maGiaoDichCong`), không hoàn tiền qua `vnp_token`.
