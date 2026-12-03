# EDUSUGGEST – GĐ6.5: KIỂM TOÁN SCHEMA & PHƯƠNG ÁN KÍCH HOẠT VNPAY SANDBOX TRÊN PRODUCTION (`5173`/`8000`)

**Ngày lập phương án:** 2026-11-27  
**Trạng thái Production `EduSuggest` hiện tại:** **100% NGUYÊN VẸN (`e5f6a7b8c9d0`, `35` bảng, `prod-assignment-worker-01` PID `32604` đang chạy ổn định, chưa tạo migration, chưa bật VNPay Sandbox trên `8000`).**

---

## 1. Lý do dừng trước bước ghi vào Production `EduSuggest` (Tuân thủ Mục 5, Mục 12, Mục 13 & Mục 15)

Kết quả kiểm toán trực tiếp PostgreSQL `pg_constraint` và các bảng thương mại trên Production `EduSuggest` cho thấy **schema hiện tại (`e5f6a7b8c9d0`) CHƯA đủ điều kiện an toàn để phân biệt rạch ròi dữ liệu `SANDBOX` và `LIVE` lâu dài**:

| Bảng / Thành phần | Hiện trạng `e5f6a7b8c9d0` | Khoảng trống so với yêu cầu Mục 5 & Mục 12 |
|---|---|---|
| **`DangKyKhoaHoc`** | `ck_DangKyKhoaHoc_nguonCapQuyen` chỉ cho phép `('LEGACY', 'FREE', 'PURCHASE')`. Không có cột `moiTruongThanhToan`. | Quyền học mua bằng VNPay Sandbox bị gán chung `'PURCHASE'` giống hệt quyền học mua bằng tiền thật (`LIVE`). Khi chuyển sang `LIVE`, không phân biệt trực tiếp được quyền học Sandbox để cho phép mua thật mà không bị chặn *"Bạn đã sở hữu khóa học này"*. |
| **`DonHang`** | Không có cột `moiTruongThanhToan` (`MOCK` / `SANDBOX` / `LIVE`). | Phải join gián tiếp qua `ThanhToan`; đơn hàng `PENDING`/`EXPIRED`/`CANCELLED` chưa có giao dịch không xác định được môi trường tạo đơn. |
| **`ThanhToan`** | `ck_ThanhToan_congThanhToan` chỉ cho phép `('MOCK_SANDBOX', 'VNPAY_SANDBOX')`. | Chưa hỗ trợ `'VNPAY_LIVE'` cho giai đoạn kinh doanh thật sau này. |
| **`HoanTienNgoaiLe`** | Không có cột `moiTruongThanhToan`. | Không lọc trực tiếp được tổng hoàn tiền Sandbox vs Live mà không join nhiều bảng. |
| **`payment_providers.py` & `config.py`** | Khóa cứng `if APP_ENV == "production": return False` (dòng 211). | Chưa có thiết kế 3 chế độ tường minh `PAYMENT_MODE = DISABLED | SANDBOX | LIVE` (Mục 12). |
| **ADMIN Commerce & PROVIDER Sales API/UI** | Cộng gộp toàn bộ `DonHang` `PAID` vào 1 chỉ số `doanhThuThuan`. | Chưa tách bạch rõ **Doanh thu mô phỏng (Sandbox)** và **Doanh thu thực tế (Live)** theo yêu cầu Mục 8 & Mục 9. |

> Theo đúng chỉ đạo Mục 5 & Mục 13 (*"Nếu schema hiện tại không thể bảo đảm điều này, lập phương án migration và xin phê duyệt trước khi triển khai"* và *"Không tạo migration khi chưa được phê duyệt"*), tôi **dừng triển khai Production** tại đây và trình phương án migration + kích hoạt dưới đây để bạn phê duyệt.

---

## 2. Phương án Migration Alembic đề xuất (`f6a7b8c9d0e1` — Additive, Zero-Downtime, Bảo toàn 100% dữ liệu)

Migration mới kế thừa `e5f6a7b8c9d0` → `f6a7b8c9d0e1`, **KHÔNG DROP/TRUNCATE/RESET** bất kỳ bảng hay dòng dữ liệu nào (`150/150 LEGACY ACTIVE`, `300` lịch sử học tập, `120` khóa học, `421` bài học, `243` tài liệu giữ nguyên tuyệt đối):

1. **`DonHang`:**
   - Thêm cột `moiTruongThanhToan VARCHAR(20) NOT NULL DEFAULT 'SANDBOX'`
   - Ràng buộc `ck_DonHang_moiTruongThanhToan`: `CHECK ("moiTruongThanhToan" IN ('MOCK', 'SANDBOX', 'LIVE'))`
2. **`ThanhToan`:**
   - Mở rộng `ck_ThanhToan_congThanhToan` thành `CHECK ("congThanhToan" IN ('MOCK_SANDBOX', 'VNPAY_SANDBOX', 'VNPAY_LIVE'))`
   - Thêm cột `moiTruongThanhToan VARCHAR(20) NOT NULL DEFAULT 'SANDBOX'` (`CHECK IN ('MOCK', 'SANDBOX', 'LIVE')`)
3. **`DangKyKhoaHoc`:**
   - Mở rộng `ck_DangKyKhoaHoc_nguonCapQuyen` thành `CHECK ("nguonCapQuyen" IN ('LEGACY', 'FREE', 'PURCHASE', 'SANDBOX_PURCHASE'))`
   - Thêm cột `moiTruongThanhToan VARCHAR(20) NULL` (`CHECK ("moiTruongThanhToan" IS NULL OR "moiTruongThanhToan" IN ('MOCK', 'SANDBOX', 'LIVE'))`)
   - *Toàn bộ `150` dòng `LEGACY` giữ nguyên `nguonCapQuyen='LEGACY'`, `moiTruongThanhToan=NULL`.*
   - *Khi hệ thống chuyển sang `PAYMENT_MODE=LIVE` trong tương lai:* enrollment `SANDBOX_PURCHASE` sẽ **không** chặn người dùng mua khóa học bằng tiền thật và có thể nâng cấp sạch sang `PURCHASE` (`LIVE`) trong khi giữ nguyên lịch sử học tập.
4. **`HoanTienNgoaiLe`:**
   - Thêm cột `moiTruongThanhToan VARCHAR(20) NOT NULL DEFAULT 'SANDBOX'` (`CHECK IN ('MOCK', 'SANDBOX', 'LIVE')`)

---

## 3. Kế hoạch triển khai có kiểm soát sau khi bạn phê duyệt

1. **Thiết kế 3 chế độ `PAYMENT_MODE` (`DISABLED` | `SANDBOX` | `LIVE`):**
   - Bổ sung vào `config.py` & `payment_providers.py` (không sửa `.env` chính thức — nạp thông số VNPay Sandbox từ file cấu hình riêng được bảo vệ `backend/.env.vnpay-production-sandbox` nằm trong `.gitignore`).
   - Cho phép chạy `PAYMENT_MODE=SANDBOX` trên Production `8000` một cách tường minh, có banner cảnh báo *"Chế độ thanh toán thử nghiệm VNPay Sandbox — Không thu tiền thật"* trên Checkout, Payment Result, Orders, ADMIN Commerce và PROVIDER Sales.
2. **Tách bạch doanh thu ADMIN & PROVIDER (Mục 8 & Mục 9):**
   - ADMIN `/admin/commerce`: hiển thị tách bạch **Doanh thu mô phỏng (Sandbox)** vs **Doanh thu thực tế (Live)**, số đơn thành công/thất bại, hoàn tiền Sandbox, đối soát, sự cố và timeline `SuKienThanhToan` truy vấn trực tiếp từ `EduSuggest`.
   - PROVIDER `/provider/sales`: hiển thị rõ **Doanh thu gộp / hoàn / ròng mô phỏng (Sandbox)**, lượt bán hợp lệ (loại trừ `LEGACY`), cô lập theo `maNhaCungCap`.
3. **Chuyển tiếp Public IPN có kiểm soát (Mục 11):**
   - Đóng toàn bộ giao dịch đang chờ trên Staging `8003` trước khi chuyển đổi.
   - Chuyển đích reverse proxy [`vnpay_staging_public_proxy.py`](file:///D:/đồ án/EduSuggest/backend/scripts/vnpay_staging_public_proxy.py) cho `GET /api/payments/vnpay/ipn` từ `127.0.0.1:8003` sang `127.0.0.1:8000` (tuyệt đối không chạy song song 2 đích; vẫn chặn cứng `403` mọi route `/api/*` khác, `/docs`, `/admin`, `/private`, PostgreSQL `5432`).
   - Đặt `VNPAY_RETURN_URL=http://127.0.0.1:5173/payment/vnpay/return`.
4. **Backup, Regression & Rollback (Mục 13):**
   - Backup đầy đủ `EduSuggest` + media + private storage + source + `SHA256SUMS.txt` + restore verification trên DB tạm + rollback manifest trước khi chạy `alembic upgrade head`.
   - Đảm bảo **100% Full Backend Regression PASS**, **Frontend Vite Build PASS**, **Playwright E2E PASS**, và giữ nguyên hoạt động của Production Assignment Worker `prod-assignment-worker-01` (`PID 32604`).
