# EDUSUGGEST – GĐ6.5: VNPAY SANDBOX ACCEPTANCE REPORT

**Ngày nghiệm thu:** 2026-11-27  
**Cơ sở dữ liệu kiểm thử:** `EduSuggest_phase4_test` (cô lập hoàn toàn khỏi Production `EduSuggest`).  
**Phân loại trung thực kết quả:**

| Hạng mục | Trạng thái | Căn cứ kiểm chứng |
|---|---|---|
| **Mock Payment Integration** | **PASS** | `test_phase42_orders_mock_payment.py` + Staging `5176`/`8003` |
| **VNPay API v2.1.0 Protocol Validation** | **PASS** | `test_phase43_vnpay_sandbox_integration.py` + đối chiếu tài liệu chính thức VNPay v2.1.0 |
| **VNPay Return / IPN / QueryDR / Refund Vector Tests** | **PASS** | `47/47` test Phase 4 PASS (`48.74s`, `0 FAIL`, `0 SKIPPED`) |
| **Live VNPay Sandbox Payment** | **BLOCKED** | Thiếu `VNPAY_TMN_CODE` và `VNPAY_HASH_SECRET` thật từ VNPay |
| **Live VNPay Sandbox IPN** | **BLOCKED** | Thiếu Public HTTPS IPN URL và Sandbox credentials |
| **Live VNPay Sandbox QueryDR** | **BLOCKED** | Thiếu Sandbox credentials |
| **Live VNPay Sandbox Refund** | **BLOCKED** | Thiếu Sandbox credentials và quyền hoàn tiền Merchant Sandbox |

---

## 1. Kết quả kiểm thử tự động VNPay Protocol & Payment Safety

Chạy toàn bộ 7 bộ kiểm thử thanh toán GĐ4 (`test_phase41` → `test_phase47a2`) trên `EduSuggest_phase4_test`:
- **Tổng số test:** **`47 / 47 PASS`** (`0 FAIL`, `0 SKIPPED`, thời gian `48.74s`).

### Các kịch bản VNPay v2.1.0 đã vượt qua ở mức Protocol & Integration:
1. **Chữ ký số & Payment URL (`create_payment_url`):**
   - Ký `HMAC-SHA512` chuẩn `quote_plus`, sắp xếp key theo thứ tự từ điển, quy đổi `vnp_Amount = VND * 100`, sinh `vnp_CreateDate`/`vnp_ExpireDate` theo `Asia/Ho_Chi_Minh`.
   - Khóa cứng `VNPaySandboxProvider` không cho phép kích hoạt khi `APP_ENV == "production"`.
2. **Xác thực Return URL (`GET /api/payments/vnpay/return`):**
   - Return URL **KHÔNG tự kích hoạt quyền học (`DangKyHoc`)** nếu IPN chưa xác nhận — chỉ xác minh chữ ký/hiển thị trạng thái chờ đối soát (`PENDING_CONFIRMATION`) để ngăn giả mạo phía trình duyệt.
3. **Xác thực IPN (`GET /api/payments/vnpay/ipn`):**
   - Sai chữ ký → trả `RspCode = "97"` (`Invalid Checksum`), không đổi trạng thái đơn hàng.
   - Sai `vnp_TxnRef` → trả `RspCode = "01"` (`Order not Found`).
   - Sai số tiền `vnp_Amount` → trả `RspCode = "04"` (`Invalid Amount`), ghi nhận sự kiện bất thường.
   - Đã xác nhận trước đó (Replay IPN) → trả `RspCode = "02"` (`Order already confirmed`), **không nhân đôi `DangKyHoc`**, **không nhân đôi doanh thu**.
   - Quy tắc `HARDEN-01`: nếu `vnp_ResponseCode == "00"` nhưng `vnp_TransactionStatus != "00"` → **KHÔNG** cấp quyền học.
   - Hợp lệ đầy đủ (`00` + `00`) → chuyển `DonHang` → `PAID`, `ThanhToan` → `PAID`, cấp `DangKyHoc` `ACTIVE` đúng khóa học, trả `RspCode = "00"`.
4. **Hết hạn đơn hàng & Thanh toán muộn (`LATE_PAYMENT_NEEDS_REVIEW`):**
   - Đơn hàng hết hạn `TTL = 15 phút` chuyển `EXPIRED`, nhưng VNPay IPN vẫn báo thu tiền thành công → giao dịch được đánh dấu `PAID_AFTER_EXPIRE` / `LATE_PAYMENT_NEEDS_REVIEW`, tuyệt đối **không tự động mất dấu tiền** và đưa ngay vào hàng đợi đối soát ADMIN.
5. **QueryDR & Refund Request Vectors (`build_querydr_payload`, `build_refund_payload`):**
   - Khớp chính xác thứ tự trường nối bằng dấu `|` và chữ ký `HMAC-SHA512` theo đặc tả VNPay v2.1.0.

---

## 2. Những gì CHƯA thể nghiệm thu trực tiếp (Live Sandbox) và lý do

Do `.env` hiện tại chưa có `VNPAY_TMN_CODE`, `VNPAY_HASH_SECRET`, và chưa có endpoint **Public HTTPS** được phê duyệt để nhận callback từ máy chủ VNPay:
- Chưa thực hiện giao dịch thẻ nội địa test (ví dụ `NCB` `9704198526191432198`) trực tiếp trên cổng `sandbox.vnpayment.vn`.
- Chưa nhận HTTP request thật từ IP máy chủ VNPay gửi vào `GET /api/payments/vnpay/ipn`.
- Chưa gọi HTTP POST thật tới `https://sandbox.vnpayment.vn/merchant_webapi/api/transaction` cho `querydr` và `refund`.

> **Cam kết trung thực:** Hệ thống chỉ chuyển các hạng mục Live Sandbox từ `BLOCKED` sang `PASS` sau khi người dùng đăng ký tài khoản Sandbox VNPay, tự điền thông số vào `.env` Staging/Demo theo [`EDUSUGGEST_VNPAY_SANDBOX_SETUP_GUIDE.md`](file:///D:/đồ án/EduSuggest/docs/reports/EDUSUGGEST_VNPAY_SANDBOX_SETUP_GUIDE.md) và phê duyệt chạy phiên kiểm chứng Live Sandbox.
