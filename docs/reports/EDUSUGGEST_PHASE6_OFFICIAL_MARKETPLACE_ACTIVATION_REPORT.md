# EDUSUGGEST – GĐ6.5F: OFFICIAL MARKETPLACE ACTIVATION REPORT (`5173`/`8000`)

**Ngày kích hoạt chính thức:** 2026-11-27  
**Website chính thức:** `http://127.0.0.1:5173/` ↔ `http://127.0.0.1:8000/api` (`Database: EduSuggest`, revision **`f6a7b8c9d0e1`**, `35` bảng).

---

## 1. Xác minh Tiền điều kiện trước khi mở Production (100% ĐẠT)

1. **Live VNPay Sandbox trên Staging (`5176`/`8003`):** **PASS** — Đơn thật `ORD-20261126-C138F27B` (`549,000 VND`, khóa #21), giao dịch VNPay thật `maGiaoDichCong=15750717`, IPN thật qua Cloudflare Tunnel (`ALLOW_IPN 200 OK`), `Enrollment #1924 ACTIVE`, Notification `ORDER_PAID`, Admin Revenue & Provider `fpt_software_academy` Sales cập nhật thực tế. *(QueryDR trên `sandbox.vnpaytest.vn` trả `HTTP 200 / RspCode 99` do Merchant Sandbox chưa bật quyền QueryDR phía VNPay; Protocol Vector QueryDR/Refund `PASS`.)*
2. **Production Full Backup:** `backups/phase65f-pre-migration-20261127/` (`EduSuggest.pre-phase65f.dump` + media + private storage + source + `SHA256SUMS.txt`, restore verify **PASS**).
3. **Migration Rehearsal:** `e5f6a7b8c9d0 → f6a7b8c9d0e1 → downgrade → reupgrade` **PASS** (`35` bảng, `150/150 LEGACY ACTIVE`).
4. **Full Backend Regression:** **`296/296` PASS** (`0 FAIL`, `0 SKIPPED`).
5. **Frontend Vite Production Build:** **PASS** (`1,912 modules`, `3.06s`).

## 2. Chuyển tiếp Public IPN & Trạng thái vận hành Production

- **Public IPN Cutover (`8003 → 8000`):** Đã dừng Staging Backend `8003` (0 giao dịch `PENDING` tồn đọng trên Staging) và chuyển Reverse Proxy `127.0.0.1:8088` trỏ duy nhất `GET /api/payments/vnpay/ipn` → `http://127.0.0.1:8000`, giữ nguyên Cloudflare Tunnel `https://sacrifice-portsmouth-executive-nicole.trycloudflare.com/api/payments/vnpay/ipn`.
- **Cô lập bảo mật Public Tunnel:** `/docs`, `/openapi.json`, `/api/admin/*`, `/api/commerce/capabilities`, `POST /api/payments/vnpay/ipn` đều bị chặn cứng `403 Forbidden`.
- **Production Assignment Worker (`prod-assignment-worker-01`):** Đã nâng cấp compatibility guard sang `f6a7b8c9d0e1` và khởi động lại an toàn trên `EduSuggest`.
- **Financial Reconciliation Worker (Mục 18):** Giữ nguyên **OFF** (`PAYMENT_RECONCILIATION_WORKER_ENABLED=False`, `run_payment_reconciliation_worker.py` vẫn chặn Production `EduSuggest` theo cơ chế fail-closed). Mọi giao dịch bất thường/mất IPN được ghi nhận qua `SuKienThanhToan` append-only và xử lý thủ công bởi ADMIN qua tab **"Đối soát & Hoàn tiền"** trên `/admin/commerce`; nếu cần tự động hóa worker tài chính trên Production sẽ lập safety guard và xin phê duyệt riêng.
