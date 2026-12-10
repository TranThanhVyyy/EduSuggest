# EDUSUGGEST – GĐ6.5G: PAYMENT RECONCILIATION READINESS & QUERYDR DIAGNOSTIC REPORT

**Ngày kiểm toán:** 2026-11-27  
**Phạm vi:** Phân tích nguyên nhân `QueryDR` trả `vnp_ResponseCode = "99"`, đánh giá năng lực đối soát thủ công hiện tại của ADMIN và xác định các ranh giới an toàn khi `Payment Reconciliation Worker` đang OFF trên Production.

---

## 1. Phân tích kỹ thuật QueryDR trả `vnp_ResponseCode = "99"` (`Unexpected error`)

Không kết luận vội `RspCode 99` là thiếu quyền Merchant khi chưa có xác nhận chính thức từ VNPay. Phân tích đủ 7 yếu tố kỹ thuật:

| Yếu tố phân tích | Hiện trạng quan sát thực tế | Đánh giá |
|---|---|---|
| **1. Endpoint** | `https://sandbox.vnpaytest.vn/merchant_webapi/api/transaction` trả `HTTP 200`, JSON `{"vnp_ResponseCode":"99","vnp_Message":"Unexpected error"}` | Kết nối TLS & định tuyến HTTP tới API thành công |
| **2. Merchant Config** | `vnp_TmnCode = 1JAMBSNH` + `vnp_HashSecret` (32 ký tự) đã được VNPay chấp nhận 100% cho luồng `pay` và gửi IPN thật (`15750717`) | Credentials hợp lệ cho `pay` & `ipn` |
| **3. Request Signature** | Nối 9 trường bằng dấu `\|` và ký `HMAC-SHA512` (`build_vnpay_querydr_request`) khớp đặc tả VNPay v2.1.0 (`test_f03` PASS) | Thuật toán ký đúng chuẩn |
| **4. `vnp_TxnRef`** | `TXN-20261126201006-1601-82378E` khớp giao dịch thật trên VNPay | Hợp lệ |
| **5. `vnp_TransactionDate` & `vnp_CreateDate`** | **Điểm nghi vấn kỹ thuật lớn nhất:** Đồng hồ máy chủ cục bộ đang ở `2026-11-27` và `vnp_TransactionDate` trong lần thử lấy từ `vnp_PayDate` thay vì `vnp_CreateDate` gốc của yêu cầu `pay` (VNPay yêu cầu `vnp_TransactionDate` phải khớp chính xác `vnp_CreateDate` lúc tạo giao dịch!) | Cần kiểm chứng lại bằng đúng `vnp_CreateDate` gốc và đối chiếu IP gọi API (`vnp_IpAddr` public IPv4 thay vì `127.0.0.1`) |
| **6. `vnp_IpAddr` & IP Allowlist** | Request gửi `vnp_IpAddr = "127.0.0.1"` từ IP mạng gia đình (không có IP tĩnh đăng ký allowlist với VNPay) | Một số môi trường VNPay `merchant_webapi` yêu cầu IPv4 hợp lệ hoặc đăng ký IP gọi API |
| **7. Merchant API Permissions** | Chưa có xác nhận chính thức từ VNPay về việc tài khoản Sandbox `1JAMBSNH` đã mở quyền `querydr`/`refund` trên `sandbox.vnpaytest.vn` | Trạng thái: **`UNVERIFIED_EXTERNAL_API`** (không giả mạo PASS) |

---

## 2. Đánh giá năng lực đối soát thủ công của ADMIN hiện tại (Không dựa vào UI đơn thuần)

| Tình huống sự cố | Năng lực xử lý thực tế trong Backend (`commerce_admin_service.py`) | Hạn chế khi Worker tài chính đang OFF |
|---|---|---|
| **1. IPN bị mất (khách đã bị trừ tiền nhưng đơn vẫn `PENDING`)** | User gửi Báo cáo sự cố (`POST /api/orders/:id/incidents`), ADMIN xem tại `/admin/commerce` → gọi `adminActivateReconciliation` (kèm bằng chứng xác minh từ cổng VNPay Merchant Portal `sandbox.vnpayment.vn/merchantv2/`) để cấp quyền học và ghi `SuKienThanhToan` append-only | **Không tự động phát hiện & đối soát**; phụ thuộc user báo cáo hoặc ADMIN kiểm tra chéo Merchant Portal |
| **2. Thanh toán trùng (`EXCESS_PAYMENT`)** | Backend tự động giữ nguyên quyền học từ giao dịch đầu, đánh dấu giao dịch thứ 2 là `CAPTURED_UNAPPLIED` + đưa vào hàng đợi đối soát ADMIN; hỗ trợ hoàn tiền 3 bước `PENDING_REVIEW → VERIFIED → REFUNDED` không thu hồi quyền học | Cần ADMIN thao tác hoàn tiền thủ công trên cổng VNPay nếu API Refund Sandbox trả `99` |
| **3. Callback đến muộn sau khi đơn `EXPIRED`/`CANCELLED`** | Backend ghi nhận `CAPTURED_UNAPPLIED` / `daThuTien=True`, tuyệt đối không làm mất dấu tiền, đẩy vào hàng đợi đối soát ADMIN | Đạt an toàn bảo toàn bằng chứng; cần ADMIN chọn phục hồi quyền học hoặc hoàn tiền ngoại lệ |
| **4. Giao dịch `UNKNOWN` (lỗi mạng giữa chừng)** | Lưu trong `ThanhToan` + `SuKienThanhToan` | Không có worker tự động quét QueryDR định kỳ cho đến khi bật Production Payment Worker |
| **5. Captured funds chưa cấp quyền học** | `adminActivateReconciliation` cho phép khôi phục quyền học an toàn, idempotent, bảo toàn lịch sử học tập | Phụ thuộc kiểm tra thủ công |
| **6. Refund `UNKNOWN`** | `adminReconcileUnknownRefund` khóa cứng chống gửi lệnh hoàn lần 2 (unique active refund per payment), chỉ đóng `REFUNDED` khi có mã giao dịch hoàn cổng hợp lệ | An toàn chống double-refund; cần đối soát thủ công với cổng VNPay |

### Kết luận an toàn vận hành hiện tại
- **Đối với chế độ `PAYMENT_MODE=SANDBOX` (không thu tiền thật):** Đủ an toàn để vận hành thử nghiệm và demo vì không phát sinh rủi ro mất tiền thật của khách hàng, đồng thời mọi sự cố đều có `SuKienThanhToan` append-only và quy trình đối soát thủ công của ADMIN.
- **Đối với chế độ `PAYMENT_MODE=LIVE` (kinh doanh tiền thật tương lai):** **CHƯA ĐỦ ĐIỀU KIỆN MỞ LIVE** cho đến khi hoàn tất: (1) xác nhận `QueryDR` & `Refund` API hoạt động thật `RspCode=00`, và (2) phê duyệt & kích hoạt **Production Payment Reconciliation Worker** theo [`EDUSUGGEST_PHASE6_PRODUCTION_PAYMENT_WORKER_SAFETY_PLAN.md`](file:///D:/đồ án/EduSuggest/docs/reports/EDUSUGGEST_PHASE6_PRODUCTION_PAYMENT_WORKER_SAFETY_PLAN.md).
