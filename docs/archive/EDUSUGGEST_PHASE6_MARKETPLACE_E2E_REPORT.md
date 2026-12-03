# EDUSUGGEST – GĐ6.5: MARKETPLACE UI/UX & PLAYWRIGHT E2E REPORT

**Ngày nghiệm thu:** 2026-11-27  
**Môi trường kiểm thử:** Staging Marketplace (`http://127.0.0.1:5176/` ↔ `http://127.0.0.1:8003/api`, DB `EduSuggest_phase4_test`, `MOCK_PAYMENT_ENABLED=True`, `VNPAY_SANDBOX_ENABLED=False`).  
**Kết quả chung:** **`PASS` (`7/7` màn hình & viewport `0px` horizontal overflow, `0` page errors, Vite production build `PASS` `1.75s`).**

---

## 1. Kết quả kiểm chứng Playwright E2E (3 vai trò: USER, ADMIN, PROVIDER)

Kịch bản tự động [`media/phase65-staging/run_marketplace_e2e.py`](file:///D:/đồ án/EduSuggest/media/phase65-staging/run_marketplace_e2e.py) xuất dữ liệu tại [`phase65_marketplace_e2e_results.json`](file:///D:/đồ án/EduSuggest/media/phase65-staging/phase65_marketplace_e2e_results.json):

| Màn hình kiểm chứng | Vai trò | Viewport | Horizontal Overflow | Page Errors | Ảnh chụp bằng chứng |
|---|---|---|---|---|---|
| `/wishlist` | USER (Học viên) | `1440×900` | `0 px` | `0` | [`p65_user_wishlist_1440.png`](file:///D:/đồ án/EduSuggest/media/phase65-staging/screenshots/p65_user_wishlist_1440.png) |
| `/cart` | USER (Học viên) | `1440×900` | `0 px` | `0` | [`p65_user_cart_1440.png`](file:///D:/đồ án/EduSuggest/media/phase65-staging/screenshots/p65_user_cart_1440.png) |
| `/checkout?source=BUY_NOW&courseId=5` | USER (Học viên) | `1440×900` | `0 px` | `0` | [`p65_user_checkout_1440.png`](file:///D:/đồ án/EduSuggest/media/phase65-staging/screenshots/p65_user_checkout_1440.png) |
| `/checkout?source=BUY_NOW&courseId=5` | USER (Học viên) | `375×812` | **`0 px`** *(đã khắc phục từ `20 px`)* | `0` | [`p65_user_checkout_375.png`](file:///D:/đồ án/EduSuggest/media/phase65-staging/screenshots/p65_user_checkout_375.png) |
| `/orders` | USER (Học viên) | `1440×900` | `0 px` | `0` | [`p65_user_orders_1440.png`](file:///D:/đồ án/EduSuggest/media/phase65-staging/screenshots/p65_user_orders_1440.png) |
| `/admin/commerce` | ADMIN | `1440×900` | `0 px` | `0` | [`p65_admin_commerce_1440.png`](file:///D:/đồ án/EduSuggest/media/phase65-staging/screenshots/p65_admin_commerce_1440.png) |
| `/provider/sales` | PROVIDER | `1440×900` | `0 px` | `0` | [`p65_provider_sales_1440.png`](file:///D:/đồ án/EduSuggest/media/phase65-staging/screenshots/p65_provider_sales_1440.png) |

---

## 2. Hai lỗi UI/UX thực tế phát hiện qua kiểm tra ảnh chụp và đã khắc phục ngay trong GĐ6.5

1. **`ISSUE-010` (P2 — Mobile Header Overflow `20px` tại `375px` khi học viên đăng nhập):**
   - **Nguyên nhân:** Hàng 1 của `UserHeader.vue` khi hiển thị đồng thời nút menu, logo `EduSuggest`, Wishlist, Giỏ hàng, Chuông thông báo và Avatar bị vượt `375px` đúng `20px`.
   - **Khắc phục:** Điều chỉnh mật độ responsive trên `<sm` (`px-3`, `gap-1.5`, icon `size-8 sm:size-9`, chữ thương hiệu `text-base sm:text-lg`) trong [`UserHeader.vue`](file:///D:/đồ án/EduSuggest/frontend/src/components/user/UserHeader.vue).
   - **Kiểm chứng sau sửa:** Chạy lại Playwright xác nhận `USER_CHECKOUT_BUYNOW_375` đạt **`0px` overflow**.
2. **`ISSUE-011` (P3 — KPI Doanh thu/Hoàn tiền `0 VND` hiển thị chữ `"Miễn phí"` thay vì `"0 ₫"`):**
   - **Nguyên nhân:** `AdminCommerceView.vue` và `ProviderSalesView.vue` dùng chung hàm `formatVnd()` vốn thiết kế cho giá khóa học (`0 → "Miễn phí"`).
   - **Khắc phục:** Bổ sung `formatCurrencyVnd()` (`0 → "0 ₫"`) trong [`commerceApiService.js`](file:///D:/đồ án/EduSuggest/frontend/src/service/commerceApiService.js) và áp dụng cho toàn bộ thẻ KPI doanh thu, AOV, tiền thu dư, hoàn tiền sự cố trên [`AdminCommerceView.vue`](file:///D:/đồ án/EduSuggest/frontend/src/views/admin/AdminCommerceView.vue) và [`ProviderSalesView.vue`](file:///D:/đồ án/EduSuggest/frontend/src/views/provider/ProviderSalesView.vue).

---

## 3. Kiểm chứng Build & An toàn Production

- **Frontend Vite Production Build:** `PASS` (`1,912 modules transformed`, `1.75s`, `0` lỗi).
- **Production `5173`/`8000`:** Không bị sửa dữ liệu, `mockPaymentEnabled: false`, `vnpaySandboxEnabled: false`, `enrollmentGateEnabled: true`, Production Assignment Worker `prod-assignment-worker-01` (`PID 32604`) tiếp tục hoạt động bình thường.
