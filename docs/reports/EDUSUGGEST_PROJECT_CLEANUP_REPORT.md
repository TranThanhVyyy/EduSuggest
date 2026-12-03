# EDUSUGGEST — BÁO CÁO DỌN DẸP DỰ ÁN & TỔ CHỨC CODEBASE (GĐ6.5I)

- **Ngày thực hiện:** 2026-11-27
- **Phạm vi:** `D:\đồ án\EduSuggest` (không thao tác Git, không sửa `.env`, không DROP/TRUNCATE database, không gián đoạn website chính thức `5173`/`8000`)

---

## 1. Tổng quan số liệu trước và sau dọn dẹp

| Chỉ số | Trước dọn dẹp | Sau dọn dẹp | Thay đổi |
| --- | ---: | ---: | ---: |
| Tổng số file (không tính `venv/`, `node_modules/`, `.git/`) | `5,201` | `4,248` | `-953` file |
| Dung lượng project (không tính `venv/`, `node_modules/`, `.git/`) | `631.78 MB` | `539.59 MB` | **`-92.19 MB`** |
| Tổng dung lượng giải phóng (gồm Vite cache không hoạt động) | — | — | **`97.23 MB`** |
| Số file cache / staging tạm đã xóa trực tiếp | — | `941` | Tái tạo được / không còn tham chiếu DB |
| Số file source/script đã archive ra ngoài trước khi xóa | — | `21` | `15` script staging cũ + `6` dead frontend files |
| Số tài liệu đã tổ chức lại vào `docs/` | — | `94` | Phân vào 6 thư mục chuẩn |
| Backend Tests giữ lại / loại bỏ | `38` files (`298` cases) | `38` files (`298` cases) | Giữ nguyên `100%` độ phủ hồi quy |

> **Lưu ý về dung lượng còn lại (`539.59 MB`):** `381.75 MB` trong số này thuộc `backend/logs/system.log` đang bị khóa bởi tiến trình backend đang chạy (chi tiết tại Mục 6). Loại trừ `system.log`, toàn bộ source code + media chính thức + backups + docs chỉ còn `~157.8 MB`.

---

## 2. Phân loại hạng mục đã dọn dẹp & bảo vệ

- **PROTECTED (giữ nguyên 100%):** Database `EduSuggest` (`36` bảng, `a7b8c9d0e1f2`), `backend/.env`, `backend/.env.vnpay-staging` (`PAYMENT_TOKEN_ENCRYPTION_KEY`), `backend/migrations/`, `backend/private_storage/`, `media/courses/`, `media/data/`, `backups/`, `backend/venv/`, `frontend/node_modules/`, `backend/logs/prod-assignment-worker/`, `backend/logs/vnpay-tunnel/`.
- **ARCHIVE → REMOVE (`21` files — đã xác minh `0` tham chiếu trong source/runtime):**
  - `15` script staging/migration dùng một lần đã kết thúc trong `backend/scripts/` (`apply_phase53/54_to_production.py`, `apply_phase5_covers.py`, `phase53/54/5_*`, `prepare/start/stop_dataset_staging.*`, `prepare/cleanup/start/stop_gd382_*`, `verify_vnpay_sandbox_staging.py`).
  - `6` file Frontend dead code (`components/reviewer/CourseReviewPreview.vue`, `MaterialReviewPreview.vue`, `StatCard.vue`, `constant/adminResources.js`, `views/admin/AdminLogin.vue`, `views/ExperiencePreview.vue`).
- **DELETE trực tiếp (`941` files, `~97 MB`):**
  - `10` thư mục staging/audit tạm trong `media/` (`phase5-covers-staging` `50.65 MB`, `phase6-audit/isolated-browser-profile` `33.12 MB`, `phase62/63/64/64d/65-staging`, `dataset-staging`, `phase53/54-staging`) — đã đối chiếu `KhoaHoc.hinhAnh` & `TaiLieu.duongDanTep` trong `EduSuggest` xác nhận `0` tham chiếu.
  - Các cache `__pycache__`, `frontend/node_modules/.vite-dataset-staging`, `.vite-temp`, log staging cũ `backend/logs/official-dataset/`, thư mục rỗng `ai/`.
- **Backend Tests (`38` files / `298` test cases):** giữ nguyên toàn bộ nhóm kiểm thử trọng yếu (Auth/RBAC, Course/Material, Recommendation, Expert Assignment, Accountability, Marketplace, Payment Safety, VNPay, Tokenization, Refund, Financial Reconciliation, Private Storage, DB Integrity, Migration Guard).

---

## 3. Cấu trúc thư mục sau dọn dẹp

```text
EduSuggest/
├── AGENTS.md
├── DEVELOPMENT_STATUS.md
├── PROJECT_ROADMAP.md
├── README.md
├── backend/
│   ├── api/                 # FastAPI routers
│   ├── config/              # Settings, DB engine, fail-closed schema guard
│   ├── logs/                # prod-assignment-worker/, vnpay-tunnel/, system.log
│   ├── migrations/          # Full Alembic history (head: a7b8c9d0e1f2)
│   ├── models/              # SQLAlchemy ORM (36 tables)
│   ├── private_storage/     # Protected course/material files
│   ├── repository/          # Data access layer
│   ├── schemas/             # Pydantic schemas
│   ├── scripts/             # Operational, worker, tunnel, dataset & eval scripts
│   ├── service/             # Business logic, Recommendation, VNPay, Tokenization
│   ├── tests/               # 38 test modules (298 test cases)
│   └── utils/               # JWT, Argon2id, logging utilities
├── backups/                 # Verified PostgreSQL backups + SHA-256
├── docs/
│   ├── DESIGN_CONSTITUTION.md
│   ├── DESIGN_SYSTEM.md
│   ├── UI_UX_GUIDELINES.md
│   ├── architecture/        # ERD, Recommendation Design, Technical & Design specs
│   ├── dataset/             # Official Dataset V1/V2 docs, cover manifest & attribution
│   ├── evaluation/          # Scientific RecSys eval results, CSV/JSON & PNG charts
│   ├── deployment/          # Setup guides, migration plans, worker ops, rollback manifests
│   ├── reports/             # Core acceptance, audit, security & cleanup reports
│   └── archive/             # Historical phase reports & comparison galleries
├── frontend/
│   ├── public/
│   └── src/                 # Vue 3 + Tailwind + Element Plus (dead views/components removed)
└── media/
    ├── courses/             # Official deployed course covers (DB-referenced)
    └── data/                # Official dataset assets
```

---

## 4. Vị trí bản sao khôi phục (Backup Archive)

- **Thư mục lưu trữ bên ngoài source tree:** `D:\đồ án\EduSuggest_Cleanup_Archive_20261127\`
- **Manifest chi tiết:** `D:\đồ án\EduSuggest_Cleanup_Archive_20261127\CLEANUP_MANIFEST.json` (ghi nhận đường dẫn gốc, kích thước và lý do loại bỏ; không chứa bất kỳ file `.env` hay plaintext secret nào).
- **Khôi phục khi cần:** copy lại đường dẫn tương ứng từ `D:\đồ án\EduSuggest_Cleanup_Archive_20261127\<relative_path>` về `D:\đồ án\EduSuggest\<relative_path>`.

---

## 5. Kết quả kiểm tra hệ thống sau dọn dẹp

| Hạng mục kiểm tra | Kết quả | Chi tiết |
| --- | :---: | --- |
| Python imports & Schema Guard (`EduSuggest`) | **PASS** | `BACKEND_IMPORT_OK EduSuggest True` (`a7b8c9d0e1f2`, `36` bảng) |
| Pytest test discovery & fixtures | **PASS** | `298 tests collected in 6.26s` (`0` lỗi collection) |
| Frontend Vite production build | **PASS** | `1,914 modules transformed`, `built in 1.64s` |
| Official Website `5173` & Backend `8000` | **PASS** | `/api/health` `200`, `/api/commerce/capabilities` `200`, `/api/courses` `200`, `5173/` `200` |
| Auth & Authorization Guards | **PASS** | `/api/payment-methods` `401`, `/api/recommendations/courses` `401` |
| Public IPN Tunnel (`trycloudflare.com`) | **PASS** | `/api/payments/vnpay/ipn` `200`, `/docs` chặn `403` |
| Production Assignment Worker | **PASS** | `prod-assignment-worker-01` polling sạch (`tick 93`, `0` lỗi) |

---

## 6. Cập nhật GĐ6.5I.1 — Log Rotation, Secret Redaction & Feature Flag tắt Tokenization (2026-11-27)

- **Khắc phục `backend/logs/system.log` (`381.75 MB` → `1.9 KB`):**
  - Đã nén Gzip bản log lịch sử an toàn ra ngoài source tree tại `D:\đồ án\EduSuggest_Cleanup_Archive_20261127\logs\system_pre_rotation_20261127.log.gz` (`24.96 MB`, tỷ lệ nén `15.3x`) sau khi đóng sạch tiến trình giữ file.
  - Tổng dung lượng giải phóng lũy kế (GĐ6.5I + GĐ6.5I.1): **`~479 MB`**; dung lượng project (không tính `venv/`, `node_modules/`, `.git/`) giảm từ `631.78 MB` xuống còn **`~157.8 MB`**.
- **Triển khai Log Rotation an toàn cho Windows đa tiến trình (`backend/utils/logger.py`, `backend/config/config.py`, `backend/main.py`):**
  - Thay `FileHandler` không giới hạn bằng `WindowsSafeRotatingFileHandler` (`SYSTEM_LOG_MAX_BYTES=10 MB`, `SYSTEM_LOG_BACKUP_COUNT=5`, `delay=True`, xử lý an toàn `PermissionError` khi rollover).
  - Tắt echo SQL `INFO` mặc định (`LOG_SQL_QUERIES=False` → `sqlalchemy.engine.Engine` ở mức `WARNING+`), loại bỏ log lặp `/api/health` và `/media/*` khi status `< 400` (vẫn giữ nguyên 100% `WARNING`/`ERROR`/exception).
  - Bổ sung `redact_sensitive_text()` che tự động `Bearer`, `vnp_token`, `vnp_SecureHash`, `tokenMaHoa`, `PAYMENT_TOKEN_ENCRYPTION_KEY`, `VNPAY_HASH_SECRET`, `SECRET_KEY`, `password`.
  - Tách biệt hoàn toàn: `logs/system.log` (Backend `8000`), `logs/prod-assignment-worker/worker-system.log` & `prod-assignment-worker-01.jsonl` (Worker), `logs/vnpay-tunnel/proxy.log` (IPN Proxy), và financial audit logs bền vững trong bảng append-only `SuKienThanhToan`.
- **Feature Flag tắt riêng Tokenization (`VNPAY_TOKENIZATION_ENABLED`):**
  - Bổ sung `VNPAY_TOKENIZATION_ENABLED` trong `backend/config/config.py`, `payment_method_service.py`, `order_payment_service.py` và `start_production_with_vnpay_sandbox.ps1`. Khi đặt `False`, hệ thống chặn `token_create` / `pay_and_create` / `token_pay` trong khi vẫn giữ nguyên `PAYMENT_TOKEN_ENCRYPTION_KEY` để không ảnh hưởng khả năng giải mã/gỡ liên kết thẻ cũ và giữ thanh toán VNPay chuẩn hoạt động bình thường.
- **Kiểm tra sau khởi động lại:** `redaction=PASS`, `rotation=10MBx5`, `flag_toggle=PASS`, `8000/api/health` `200`, `8000/api/commerce/capabilities` `200`, `5173/` `200`, Public IPN Tunnel `200`, `prod-assignment-worker-01` polling sạch (`0` lỗi).

---

## 7. Các vấn đề chưa xử lý & Đề xuất bổ sung

1. **Một số cache/thư mục cũ còn bị khóa quyền Windows (dung lượng nhỏ):**
   - `frontend/dist_old/`, `frontend/node_modules/.vite`, `.vite_backup`, `.vite_old_20261126_182018`, `.pytest_cache/`, `.ruff_cache/`, `backend/tests/__pycache__/`, `backend/logs/assignment-worker/`, `backend/logs/gd382-staging/` — có thể xóa sạch ở lần khởi động lại máy/dừng dev server.
2. **Danh sách Database Staging / Rehearsal đề xuất dọn dẹp (KHÔNG xóa tự động — chỉ liệt kê):**
   - **Giữ bắt buộc:** `EduSuggest` (Production chính thức, `12 MB`), `EduSuggest_phase3_test` (`11 MB`, dùng cho schema guard test), `edusuggest_regression_test` (`13 MB`, dùng cho regression test).
   - **Có thể xem xét DROP thủ công khi không còn cần đối chiếu:** `EduSuggest_dataset_staging`, `EduSuggest_phase47a_rehearsal`, `EduSuggest_phase47a2_rehearsal`, `EduSuggest_phase47a3_rehearsal`, `EduSuggest_phase47b_backup_verify`, `EduSuggest_phase4_test`, `EduSuggest_phase5_cover_staging`, `edusuggest_migration_rehearsal`, `edusuggest_official_v2_verify`, `edusuggest_phase52_backup_verify`, `edusuggest_phase53_staging`, `edusuggest_phase54_backup_verify`, `edusuggest_phase54_staging`, `edusuggest_phase55_backup_verify`, `edusuggest_phase62_staging`, `edusuggest_phase64_staging`.
