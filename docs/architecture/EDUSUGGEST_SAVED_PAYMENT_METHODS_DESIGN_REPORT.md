# EDUSUGGEST – GĐ6.5H: SAVED PAYMENT METHODS & UI/UX DESIGN REPORT

**Ngày thiết kế:** 2026-11-27  
**Chuẩn thiết kế áp dụng:** `emil-design-eng`, `impeccable`, `design-taste-frontend` — **Editorial EdTech Modernism + Bento Grid** (Deep Navy `#112233`, Smart Teal `#0D9488`, Amber `#D97706`, Canvas `#F8FAF9`, Surface `#FFFFFF`, `tabular-nums`, `:active` `scale(0.97)`, không redesign ngoài phạm vi).

---

## 1. Luồng Thanh toán lần đầu (`CheckoutView.vue`)

1. Hiển thị rõ banner Sandbox: **"Chế độ thử nghiệm VNPay Sandbox — Không thu tiền thật"**.
2. Dưới phương thức **VNPay Sandbox**, hiển thị checkbox **mặc định KHÔNG chọn (`false`)**:
   - Nhãn: **"Lưu phương thức thanh toán cho lần mua sau"**
   - Chú thích rõ: *"Thông tin thẻ được nhập trực tiếp tại cổng VNPay. EduSuggest chỉ lưu mã token đã mã hóa và 4 số cuối thẻ; mọi giao dịch sau vẫn yêu cầu bạn xác nhận và nhập OTP ngân hàng."*
3. **Hành vi:**
   - Checkbox **tắt** → gọi `vpcpay.html` (`vnp_Command=pay`) như hiện tại, không tạo token.
   - Checkbox **bật** → gọi `pay-create-token.html` (`vnp_command=pay_and_create`), ghi nhận đồng ý lưu thẻ độc lập (`consent_save_method = True`).
   - Nếu thanh toán thành công (`PAID`) nhưng lưu token thất bại → **vẫn cấp quyền học hợp lệ** và hiển thị thông báo nhẹ nhàng rằng phương thức chưa được lưu.

---

## 2. Luồng Thanh toán từ lần thứ hai (Consent-Based Quick Checkout)

1. Tại `CheckoutView.vue`, tải danh sách phương thức đã lưu của **chính USER đang đăng nhập** thuộc đúng `PAYMENT_MODE` hiện tại (`GET /api/payment-methods`, chỉ trả thông tin đã che — tuyệt đối không trả raw token):
   - Ví dụ thẻ radio card: **`NCB •••• 2198`** + badge **`Mặc định`** + nhãn **`Thẻ nội địa (Sandbox)`**
   - Lựa chọn cuối cùng: **"Sử dụng phương thức thanh toán khác (VNPay Sandbox)"**
2. **Xác nhận tường minh từng đơn hàng:**
   - Người dùng kiểm tra: danh sách khóa học, số lượng, học phí, tổng thanh toán, phương thức đã chọn.
   - Không tạo giao dịch khi chỉ mở Checkout, thêm giỏ hàng hay chọn radio thẻ.
   - Khi nhấn **"Xác nhận & Thanh toán"**, gửi kèm `paymentMethodId`, `tongTienXacNhan`, `orderConsentConfirmed: true` và `Idempotency-Key`. Nếu giá thay đổi (`HTTP 409`), bắt buộc tải lại preview và xác nhận lại.
   - Backend gọi `payment-token.html` (`vnp_command=token_pay`) → trình duyệt chuyển sang trang VNPay Token UI để người dùng xác thực **OTP ngân hàng**.

---

## 3. Trang Quản lý Phương thức thanh toán (`/account/payment-methods`)

Bổ sung tab/route trong hồ sơ USER (`UserPaymentMethodsView.vue`):
- **Danh sách phương thức đã lưu:** hiển thị ngân hàng, `•••• 2198`, loại thẻ, badge `Mặc định`, badge `SANDBOX` / `LIVE`, trạng thái (`ACTIVE`, `REVOKING`, `EXPIRED`, `UNAVAILABLE`).
- **Liên kết phương thức mới:** nút **"Liên kết thẻ qua VNPay"** → gọi `POST /api/payment-methods/link` (`token_create`), không thu tiền.
- **Đặt làm mặc định:** nút **"Đặt mặc định"** → `PATCH /api/payment-methods/:id/default` (nguyên tử, bảo đảm tối đa 1 mặc định trên mỗi `(user, environment)`).
- **Hủy liên kết:** modal xác nhận rõ ràng (*"Lịch sử đơn hàng và quyền học đã mua không bị ảnh hưởng"*) → gọi `DELETE /api/payment-methods/:id` (chuyển ngay sang `REVOKING` để chặn mọi giao dịch mới, gọi `token_remove` sang VNPay; nếu VNPay chưa xác nhận ngay thì giữ `REVOKING` với nút **"Thử hủy lại"** an toàn).
- **Empty / Loading / Error states:** sử dụng `UiSkeleton`, `UiEmptyState`, `UiAlert` nhất quán toàn hệ thống.
