# EDUSUGGEST – GĐ6.5H: TOKENIZATION SCHEMA & MIGRATION PLAN (CHỜ PHÊ DUYỆT)

**Trạng thái:** **CHƯA TẠO MIGRATION — CHƯA THAY ĐỔI DATABASE `EduSuggest` (`35` bảng, `f6a7b8c9d0e1` giữ nguyên 100%).**  
**Revision đề xuất sau khi được phê duyệt:** `f6a7b8c9d0e1` → **`a7b8c9d0e1f2`** (nâng tổng số bảng từ `35` → `36` bằng 1 bảng mới `PhuongThucThanhToan` + 1 cột khóa ngoại nullable trên `ThanhToan`).

---

## 1. Thiết kế bảng mới `PhuongThucThanhToan`

| Cột | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| `maPhuongThuc` | `INTEGER` | `PRIMARY KEY` | Khóa chính nội bộ (ID công khai cho Frontend) |
| `maNguoiDung` | `INTEGER` | `NOT NULL`, `FK -> NguoiDung(maNguoiDung) ON DELETE RESTRICT` | Chủ sở hữu phương thức thanh toán |
| `congThanhToan` | `VARCHAR(30)` | `NOT NULL`, `CHECK IN ('VNPAY_SANDBOX', 'VNPAY_LIVE')` | Cổng thanh toán cấp token |
| `moiTruongThanhToan` | `VARCHAR(20)` | `NOT NULL`, `CHECK IN ('SANDBOX', 'LIVE')` | Môi trường (cô lập tuyệt đối Sandbox/Live) |
| `maMerchant` | `VARCHAR(32)` | `NOT NULL` | `vnp_TmnCode` đã cấp token |
| `appUserId` | `VARCHAR(64)` | `NOT NULL` | Giá trị `vnp_app_user_id` đã gửi sang VNPay |
| `tokenMaHoa` | `TEXT` | `NOT NULL` | `vnp_token` đã mã hóa AES-256-GCM |
| `tokenFingerprint` | `VARCHAR(64)` | `NOT NULL` | HMAC-SHA256 không đảo ngược của token để chống lưu trùng mà không lưu raw token |
| `phienBanKhoaMaHoa` | `VARCHAR(16)` | `NOT NULL DEFAULT 'v1'` | Phiên bản khóa mã hóa (hỗ trợ key rotation) |
| `soTheChe` | `VARCHAR(32)` | `NOT NULL` | Số thẻ đã che từ VNPay (vd `970419******2198`) |
| `maNganHang` | `VARCHAR(32)` | `NULL` | Mã ngân hàng (vd `NCB`, `VIETCOMBANK`) |
| `loaiThe` | `VARCHAR(20)` | `NULL` | Loại thẻ (`01` nội địa / `02` quốc tế) |
| `laMacDinh` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Phương thức mặc định |
| `trangThai` | `VARCHAR(20)` | `NOT NULL DEFAULT 'ACTIVE'`, `CHECK IN ('ACTIVE', 'REVOKING', 'REVOKED', 'EXPIRED', 'UNAVAILABLE')` | Trạng thái vòng đời token |
| `thoiDiemDongYLuu` | `TIMESTAMP` | `NOT NULL` | Thời điểm người dùng tích chọn đồng ý lưu thẻ (UTC) |
| `phienBanChinhSachLuu` | `VARCHAR(32)` | `NOT NULL` | Phiên bản điều khoản lưu phương thức thanh toán |
| `ngayThuHoi` | `TIMESTAMP` | `NULL` | Thời điểm hủy liên kết thành công |
| `ngayTao` | `TIMESTAMP` | `NOT NULL` | Thời điểm tạo bản ghi (UTC) |
| `ngayCapNhat` | `TIMESTAMP` | `NOT NULL` | Thời điểm cập nhật gần nhất (UTC) |

### Unique Constraints, Check Constraints & Indexes
1. **`ck_PhuongThucThanhToan_gateway_env_consistent`:**
   `("congThanhToan" = 'VNPAY_SANDBOX' AND "moiTruongThanhToan" = 'SANDBOX') OR ("congThanhToan" = 'VNPAY_LIVE' AND "moiTruongThanhToan" = 'LIVE')`
2. **`uq_PhuongThucThanhToan_one_default_per_user_env` (Partial Unique Index):**
   `UNIQUE ("maNguoiDung", "moiTruongThanhToan") WHERE "laMacDinh" = TRUE AND "trangThai" = 'ACTIVE'`
   *(Bảo đảm ở mức PostgreSQL: mỗi tài khoản trong mỗi môi trường chỉ có tối đa 1 phương thức mặc định đang hoạt động!)*
3. **`uq_PhuongThucThanhToan_active_fingerprint` (Partial Unique Index):**
   `UNIQUE ("maNguoiDung", "moiTruongThanhToan", "tokenFingerprint") WHERE "trangThai" IN ('ACTIVE', 'REVOKING')`
4. **`ix_PhuongThucThanhToan_user_env_status`:** `("maNguoiDung", "moiTruongThanhToan", "trangThai")`

---

## 2. Liên kết tùy chọn trên bảng `ThanhToan`

- Thêm cột `maPhuongThuc INTEGER NULL REFERENCES "PhuongThucThanhToan"("maPhuongThuc") ON DELETE SET NULL` vào `ThanhToan` để truy vết chính xác giao dịch nào sử dụng phương thức đã lưu (không ảnh hưởng bất kỳ bản ghi cũ hay lịch sử đơn hàng nào khi hủy liên kết).
- Cập nhật `config/schema_guard.py` và `scripts/run_assignment_worker.py` sang revision `a7b8c9d0e1f2` cùng rehearsal (`upgrade → downgrade → reupgrade`) trước khi chạm Production `EduSuggest`.
