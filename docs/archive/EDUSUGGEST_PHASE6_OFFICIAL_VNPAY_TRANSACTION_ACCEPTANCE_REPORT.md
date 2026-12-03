# EDUSUGGEST – GĐ6.5G: OFFICIAL VNPAY TRANSACTION ACCEPTANCE REPORT (`5173`/`8000`/`EduSuggest`)

**Ngày kiểm chứng:** 2026-11-27  
**Môi trường:** Website chính thức `http://127.0.0.1:5173/` ↔ `http://127.0.0.1:8000/api` (`Database: EduSuggest`, revision `f6a7b8c9d0e1`, `35` bảng, `PAYMENT_MODE=SANDBOX`).

---

## 1. Kết quả kiểm chứng trung thực Database `EduSuggest` (100% READ ONLY)

> **TRẠNG THÁI HIỆN TẠI: `PENDING_OFFICIAL_TRANSACTION` (Chưa ghi nhận giao dịch nào tới Backend chính thức `8000` / Database `EduSuggest`).**

Kiểm tra trực tiếp PostgreSQL `EduSuggest` và log Production Backend `8000` (`task-5047.log`) xác nhận:
- **`DonHang`:** `0` bản ghi
- **`ChiTietDonHang`:** `0` bản ghi
- **`ThanhToan`:** `0` bản ghi
- **`DangKyKhoaHoc` (`SANDBOX_PURCHASE` / `maDonHang IS NOT NULL`):** `0` bản ghi
- **`SuKienThanhToan`:** `0` bản ghi
- **`ThongBao` (`ORDER_PAID`):** `0` bản ghi
- **Production Backend `8000` log:** Chưa nhận bất kỳ yêu cầu `POST /api/orders` hay VNPay IPN thật nào kể từ lúc kích hoạt `03:30:53` (chỉ có 1 probe kiểm tra chữ ký `PROD_VERIFY` lúc `03:32:33` trả `RspCode=97`).

**Cam kết trung thực:** Hệ thống tuyệt đối **KHÔNG** tạo giao dịch thành công giả và **KHÔNG** ghi tay trạng thái `PAID` để làm đẹp báo cáo. Toàn bộ bảng dữ liệu trước/sau sẽ được cập nhật ngay khi giao dịch chính thức thực sự đi qua `http://127.0.0.1:5173/` → `http://127.0.0.1:8000/api` → VNPay Sandbox → Public IPN.

---

## 2. Xác minh toàn vẹn Baseline Production `EduSuggest`

| Chỉ tiêu | Trước kích hoạt GĐ6.5F | Hiện tại (GĐ6.5G) | Trạng thái |
|---|---|---|---|
| Database & Revision | `EduSuggest` / `e5f6a7b8c9d0` | `EduSuggest` / **`f6a7b8c9d0e1`** | **PASS** |
| Số bảng | `35` | **`35`** | **PASS** |
| Khóa học / Bài học / Tài liệu (Official Dataset V2) | `120` / `421` / `243` | **`120` / `421` / `243`** | **PASS** |
| Quyền học `LEGACY ACTIVE` (`moiTruongThanhToan IS NULL`) | `150` | **`150`** | **PASS** |
| Lịch sử học tập (`LichSuHocTap`) | `304` | **`304`** | **PASS** |
| `PAYMENT_MODE` / `vnpaySandboxEnabled` / `mockPaymentEnabled` | `DISABLED` / `false` / `false` | **`SANDBOX` / `true` / `false`** | **PASS** |
| Production Assignment Worker (`prod-assignment-worker-01`) | Running (`e5f6a7b8c9d0`) | **Running (`f6a7b8c9d0e1`, 0 lỗi)** | **PASS** |
| Backend Regression (cô lập) & Frontend Vite Build | `288/288` / PASS | **`296/296` PASS** / **PASS (`3.06s`)** | **PASS** |

*(Ghi chú: Giao dịch VNPay Sandbox thật trước đó đã được nghiệm thu thành công trên Staging `5176`/`8003` — `ORD-20261126-C138F27B`, `maGiaoDichCong=15750717`, `Enrollment #1924 ACTIVE`, Admin & Provider Revenue cập nhật thực tế.)*
