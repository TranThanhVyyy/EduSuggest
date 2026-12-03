# EDUSUGGEST – GĐ6.5F: SANDBOX/LIVE ENROLLMENT & REVENUE ISOLATION ACCEPTANCE REPORT

**Ngày nghiệm thu:** 2026-11-27  
**Kết quả kiểm thử tự động:** **`296/296` Backend Regression PASS** (`0 FAIL`, `0 SKIPPED`, bao gồm `test_phase65f1_vnpay_provider_selection.py` và `test_phase65f_sandbox_live_isolation.py`).

---

## 1. Bảo đảm Sandbox Enrollment & Future Live Purchase (Mục 6)

| Kịch bản kiểm chứng | Cơ chế cài đặt | Kết quả |
|---|---|---|
| USER mua khóa học ở chế độ `SANDBOX` | Cấp `DangKyKhoaHoc` với `nguonCapQuyen='SANDBOX_PURCHASE'`, `moiTruongThanhToan='SANDBOX'`, `trangThaiQuyenHoc='ACTIVE'` | **PASS** |
| USER mua lại cùng khóa ở chế độ `SANDBOX` | `_evaluate_purchasability(..., target_payment_env='SANDBOX')` chặn trùng (*"Bạn đã sở hữu khóa học này"*) | **PASS** |
| Hệ thống chuyển sang `LIVE` — USER đã có `SANDBOX_PURCHASE` muốn mua tiền thật | `_evaluate_purchasability(..., target_payment_env='LIVE')` **CHO PHÉP MUA** (`purchasable=True`, `is_repurchase=True`) | **PASS** |
| Thanh toán `LIVE` thành công trên bản ghi `SANDBOX_PURCHASE` hiện có | Nâng cấp nguyên tử `nguonCapQuyen='PURCHASE'`, `moiTruongThanhToan='LIVE'`, cập nhật `maDonHang`, **giữ nguyên `tienDo`, `LichSuHocTap` và toàn bộ lịch sử `DonHang` Sandbox**, không vi phạm `uq_DangKyKhoaHoc_user_course` | **PASS** |
| Refund `SANDBOX` không thu hồi quyền học `LIVE` / Refund `LIVE` không thu hồi `LEGACY` | `commerce_admin_service.py` kiểm tra đồng thời `maDonHang == order.maDonHang`, `nguonCapQuyen IN ('PURCHASE', 'SANDBOX_PURCHASE')` và `moiTruongThanhToan == order.moiTruongThanhToan` | **PASS** |
| Bảo toàn `150/150 LEGACY ACTIVE` | `LEGACY` luôn có `moiTruongThanhToan IS NULL`, chặn mua trùng ngay cả ở chế độ `LIVE` | **PASS** |

## 2. Tách bạch doanh thu ADMIN & PROVIDER (Mục 10)

- `AdminCommerceOverviewResponse` & `ProviderSalesSummaryResponse` truy vấn trực tiếp từ PostgreSQL `EduSuggest` (0 KPI hardcode), trả riêng:
  - **Sandbox:** `doanhThuSandbox`, `hoanTienSandbox`, `doanhThuThuanSandbox`
  - **Live:** `doanhThuLive`, `hoanTienLive`, `doanhThuThuanLive`
- Giao diện [`AdminCommerceView.vue`](file:///D:/đồ án/EduSuggest/frontend/src/views/admin/AdminCommerceView.vue) và [`ProviderSalesView.vue`](file:///D:/đồ án/EduSuggest/frontend/src/views/provider/ProviderSalesView.vue) hiển thị rõ badge `SANDBOX` cho doanh thu mô phỏng và tách riêng dòng **Doanh thu thực (Live): `0 ₫`**, không tính `LEGACY` vào doanh thu.
