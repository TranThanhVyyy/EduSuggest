# EDUSUGGEST – GĐ6.5F: SANDBOX/LIVE SCHEMA MIGRATION REPORT

**Ngày triển khai:** 2026-11-27  
**Migration Revision:** `e5f6a7b8c9d0` → **`f6a7b8c9d0e1`** ([`f6a7b8c9d0e1_sandbox_live_payment_isolation.py`](file:///D:/đồ án/EduSuggest/backend/migrations/versions/f6a7b8c9d0e1_sandbox_live_payment_isolation.py))  
**Database chính thức:** `EduSuggest` (`35` bảng bảo toàn nguyên vẹn — không tạo thêm bảng dư thừa).

---

## 1. Các thay đổi Schema (Additive, Zero-Downtime)

| Bảng | Thay đổi cột & ràng buộc DB | Bảo đảm toàn vẹn |
|---|---|---|
| **`DonHang`** | Thêm `moiTruongThanhToan VARCHAR(20) NOT NULL DEFAULT 'SANDBOX'`, `ck_DonHang_moiTruongThanhToan` (`MOCK` \| `SANDBOX` \| `LIVE`), index `ix_DonHang_env_status` | Mọi đơn hàng mới xác định tường minh môi trường thanh toán |
| **`ThanhToan`** | Thêm `moiTruongThanhToan VARCHAR(20) NOT NULL DEFAULT 'SANDBOX'`, mở rộng `ck_ThanhToan_congThanhToan` (`MOCK_SANDBOX` \| `VNPAY_SANDBOX` \| `VNPAY_LIVE`), thêm `ck_ThanhToan_gateway_env_consistent` | PostgreSQL chặn cứng mọi sai lệch giữa cổng thanh toán và môi trường (vd `VNPAY_SANDBOX` không thể ghi `LIVE`) |
| **`DangKyKhoaHoc`** | Thêm `moiTruongThanhToan VARCHAR(20) NULL`, mở rộng `ck_DangKyKhoaHoc_nguonCapQuyen` (`LEGACY` \| `FREE` \| `PURCHASE` \| `SANDBOX_PURCHASE`), thêm `ck_DangKyKhoaHoc_source_env_consistent` | `150/150 LEGACY ACTIVE` & `FREE` giữ `moiTruongThanhToan IS NULL`; quyền học Sandbox mang nguồn `SANDBOX_PURCHASE` tách biệt hoàn toàn với `PURCHASE` (`LIVE`) |
| **`HoanTienNgoaiLe`** | Thêm `moiTruongThanhToan VARCHAR(20) NOT NULL DEFAULT 'SANDBOX'`, `ck_HoanTienNgoaiLe_moiTruongThanhToan` | Mọi hoàn tiền ngoại lệ gắn chặt với môi trường của giao dịch gốc |

Các bảng liên quan (`ChiTietDonHang`, `LanThuHoanTien`, `BaoCaoSuCoThanhToan`, `SuKienThanhToan`, `TacVuDoiSoatThanhToan`) truy xuất nhất quán môi trường qua khóa ngoại bất biến tới `DonHang` / `ThanhToan` / `HoanTienNgoaiLe`.

---

## 2. Rehearsal & Backup Verification

- **Backup Production trước migration:** `backups/phase65f-pre-migration-20261127/`:
  - `EduSuggest.pre-phase65f.dump` (`255,027 bytes`, SHA-256 `3DE9BC5B8A9531F32F01917A2032D2CAD2DFAA642D44FCC0080CEFF06C746EEB`)
  - `media-courses-pre-phase65f.zip` (`241` files), `private-storage-pre-phase65f.zip` (`834` files), `source-pre-phase65f.zip` (`495` files), `SHA256SUMS.txt`
- **Migration Rehearsal (`edusuggest_migration_rehearsal`):** `upgrade` (`f6a7b8c9d0e1`, `35` bảng, `150/150 LEGACY ACTIVE`) → `downgrade` (`e5f6a7b8c9d0`) → `reupgrade` (`f6a7b8c9d0e1`) — **100% PASS**.
- **Lưu ý Rollback sau khi có dữ liệu Sandbox/Live:** Không tự động `alembic downgrade` Production khi đã phát sinh giao dịch thật vì sẽ mất thông tin phân tách môi trường; sử dụng bản dump `EduSuggest.pre-phase65f.dump` nếu cần khôi phục trước thời điểm kích hoạt.
