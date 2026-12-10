# EDUSUGGEST – GĐ6.5: FINANCIAL SAFETY & INTEGRITY ACCEPTANCE REPORT

**Ngày nghiệm thu:** 2026-11-27  
**Phạm vi:** 5 bảng Financial Integrity + `ThanhToan`, quy tắc chống COM-01/02/03, Replay/Duplicate Callback, Late Payment, Excess Payment, Exception Refund và Database Immutability Triggers.  
**Kết quả chung:** **PASS (`47/47` test Phase 4 PASS, `0` lỗ hổng tài chính phát hiện)**.

---

## 1. Bảng đối chiếu các rủi ro tài chính cốt lõi (COM-01 → COM-03 & Hardening)

| Mã rủi ro | Mô tả kịch bản tấn công / sự cố | Cơ chế bảo vệ đã kiểm chứng | Kết quả |
|---|---|---|---|
| **COM-01** | Đăng ký thẳng khóa trả phí qua `POST /api/enrollments` bỏ qua thanh toán | `COMMERCE_ENROLLMENT_GATE_ENABLED=True` chặn trả `402/403` cho mọi khóa có `gia > 0`; vẫn cho phép khóa miễn phí `gia == 0` và bảo toàn `150/150 LEGACY ACTIVE` | **PASS** |
| **COM-02** | Chỉnh sửa giá khóa học trên client hoặc mua khóa chưa `APPROVED`/`VISIBLE` | Server tính giá hoàn toàn từ snapshot DB (`DonHang` + `ChiTietDonHang`), từ chối khóa `HIDDEN`/`PENDING` | **PASS** |
| **COM-03** | Spam double-click tạo nhiều đơn / gửi lại webhook/IPN `100×` hoặc `20×` đồng thời | `Idempotency-Key` bắt buộc cho Checkout/Refund + `FOR UPDATE` row lock + unique constraint `(maNguoiDung, maKhoaHoc)` trên `DangKyHoc` → `0` trùng đơn, `0` trùng quyền học, `0` nhân đôi doanh thu | **PASS** |
| **HARDEN-01** | VNPay callback có `vnp_ResponseCode=00` nhưng `vnp_TransactionStatus != 00` | Từ chối xác nhận thành công nếu một trong hai mã khác `"00"` | **PASS** |
| **EXCESS_PAYMENT** | Một đơn hàng nhận 2 giao dịch thu tiền hợp lệ (khách trả nhầm 2 lần) | Giao dịch đầu cấp quyền học (`PAID`), giao dịch thừa ghi nhận `EXCESS_PAYMENT` và cho phép hoàn tiền phần thu dư **mà không thu hồi quyền học** | **PASS** |
| **PARTIAL_OVERCHARGE** | Số tiền thu thực tế cao hơn giá trị đơn hàng | Ghi nhận phần chênh lệch thu dư, hỗ trợ hoàn tiền ngoại lệ đúng phần chênh lệch | **PASS** |
| **FULL_ORDER Refund** | Không thể cung cấp khóa học / sự cố nghiêm trọng cần hoàn toàn bộ đơn | Quy trình 3 bước có kiểm soát: `PENDING_REVIEW` → `VERIFIED` → `REFUNDED`, đồng thời thu hồi quyền học tương ứng và cập nhật doanh thu thuần | **PASS** |
| **Append-Only Audit Trail** | Cố tình `UPDATE` hoặc `DELETE` bản ghi trong `SuKienThanhToan` | PostgreSQL Trigger chặn cứng mọi thao tác sửa/xóa (`RAISE EXCEPTION`), bảo toàn bằng chứng tài chính bất biến | **PASS** |

---

## 2. Xác minh toàn vẹn Production `EduSuggest` (100% READ ONLY)

- Kiểm tra `GET http://127.0.0.1:8000/api/commerce/capabilities`:
  - `marketplaceEnabled: true`
  - `enrollmentGateEnabled: true`
  - `mockPaymentEnabled: false`
  - `vnpaySandboxEnabled: false`
  - `orderTtlMinutes: 15`
- Toàn bộ 35 bảng, revision `e5f6a7b8c9d0`, `150/150 LEGACY ACTIVE`, `300` lịch sử học tập và `0` đơn hàng/giao dịch thử nghiệm trên Production được giữ nguyên tuyệt đối.
- Production Assignment Worker `prod-assignment-worker-01` (`PID 32604`) đang chạy ổn định, không bị ảnh hưởng.
