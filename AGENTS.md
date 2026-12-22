# EduSuggest-UTE — project instructions

## Project structure and stack

- Existing product; extend the current codebase rather than recreating it.
- Frontend: Vue 3, JavaScript, Vue Router, Vite, Tailwind CSS, and Element Plus. App code and shared UI live under `frontend/src/`.
- Backend: Python, FastAPI, SQLAlchemy, PostgreSQL, and Alembic. API routes, services, repositories, models, and migrations live under `backend/`.
- Design references: `docs/DESIGN_CONSTITUTION.md`, `docs/DESIGN_SYSTEM.md`, and `docs/UI_UX_GUIDELINES.md`.

## UI/UX requirements

- Before any UI work, read all three design documents above.
- Follow the existing warm paper, navy, sage, and copper design tokens. Reuse CSS variables and components in `frontend/src/components/ui/` before adding new ones.
- Choose layout for the role and task; do not force every screen into a sidebar and card dashboard. Avoid generic gradients, excessive cards/shadows/radii, emoji icons, fabricated data, and placeholder content in completed flows.
- Provide truthful loading, empty, error, and success states. Preserve accessible labels, keyboard/focus behavior, and responsive layouts for mobile, tablet, and desktop.
- **Ổn định bố cục trên toàn dự án:** Khi chỉnh sửa trang hiện có, giữ nguyên vị trí và thứ tự các khu vực, biểu mẫu, cột bảng và nút điều khiển theo từng kích thước màn hình, trừ phần người dùng yêu cầu thay đổi bố cục. Khi phân trang, giữ ổn định độ rộng cột, chiều cao vùng kết quả và vị trí nút phân trang, kể cả khi trang cuối ít dòng hơn. Giữ vị trí cuộn khi thao tác tại chỗ để người dùng tiếp tục từ vị trí đang xem.
- **Commercial product quality, official branding & Vietnamese-first copy:** Every user-facing screen must read like a commercial EdTech product, not a student demo or raw AI template. Always use the official brand name **`EduSuggest-UTE`** and the official Vietnamese actor name **`Nhà phát triển khóa học`** (for role `PROVIDER`) across all UI copy, logos, page titles, notifications, forms, dashboards, and new technical/project documentation. Keep technical identifiers unchanged (`EduSuggest` database, `D:\đồ án\EduSuggest` directory, `PROVIDER` role code, API endpoints/routes, database tables/columns, storage keys). Keep interface copy, page titles, breadcrumbs, empty states, status badges, and error messages in natural Vietnamese. Do not leak raw database/API enums (`ASSIGNED`, `IN_PROGRESS`, `APPROVED`, `NEEDS_REVISION`, `REJECTED`, `SANDBOX`, `PC#`), decorative English (`Dashboard`, `Studio`, `Provider`, `Reviewer`, `SLA`), or internal technical jargon (`IPN`, `Callback`, `Tokenization`, `Backend`) into end-user copy. Keep proper brand/payment names (`EduSuggest-UTE`, `VNPAY`, `OTP`, `CVV`, `PDF`, `Video`) and a concise truthful notice when operating in test payment mode (no real money charged).
- **Checkout & payment return UX:** Preserve source-aware return navigation (`CART` → `/cart` with unpurchased items intact, `BUY_NOW` → `/courses/:id`, `ORDER_RETRY` → `/orders/:id`) via strict allowlisted routes with zero open redirect. Never mutate backend order status from client-side Back/Cancel navigation; always verify final order and enrollment state from the backend. On `PAID` result screens, prioritize direct entry into `LearningView` (`Bắt đầu học ngay` / `Tiếp tục học`) for single-course orders and per-course study actions for multi-course orders.
- **Commercial data integrity & anti-mock discipline:** Never seed fake user behavior, fabricated ratings, fake revenue, fake transactions, or hardcoded dashboard KPIs into the operational `EduSuggest` database or frontend views. Isolate test fixtures and research snapshots from operational flows. When real data is empty, render truthful empty states or `0` / `0 ₫` instead of placeholders. Keep database, schema, API, forms, and UI synchronized so no valid business fields are silently dropped and no sensitive/internal fields are leaked.

## Roles and authorization

- Roles are ADMIN, EXPERT, PROVIDER, and USER. Enforce permissions in the backend; frontend visibility is not authorization.
- EXPERT alone reviews courses and may approve, reject, or request changes.
- ADMIN may manage visibility only for courses already approved by an EXPERT; ADMIN does not make academic review decisions.
- PROVIDER may manage only content they own. USER may access only approved and visible courses.
- Do not weaken or bypass these rules when changing UI, API, or services.

## Protected areas and data

- Do not recreate the project, replace real APIs with mock data, or overwrite unrelated existing work. Check `git status` and inspect relevant files before editing; preserve uncommitted user changes.
- Do not edit `.env`, initialize/recreate the database, change schema, create/run migrations, or change API contracts, authentication, authorization, or business rules without an explicit task. If a requested change requires one of these, explain the impact and obtain approval before making it.
- Preserve username login, JWT validation and revocation/blacklist behavior, and Argon2id password hashing.
- Never run `git reset --hard`, `git clean`, or commit/push unless explicitly requested.

## Working and validation process

- Read only the project instructions and files relevant to the task. Keep changes scoped and reuse established patterns.
- **Đồng bộ tất cả màn hình liên quan trong 1 lần sửa:** Khi thay đổi cách hiển thị, nhãn tiếng Việt, ẩn mã ID nội bộ, đổi quy tắc sắp xếp hoặc thay đổi hành vi UI/nghiệp vụ, bắt buộc tìm và rà soát toàn bộ các view/component cùng luồng hoặc dùng chung dữ liệu (ví dụ: tổng quan, danh sách, trang chi tiết, modal xác nhận, thông báo phản hồi) để sửa/ẩn/thay thế đồng bộ trong cùng một đợt, tránh sửa sót từng màn hình lẻ.
- For UI changes, inspect the related role, API/data source, permissions, and loading/empty/error/success states before implementation.
- Do not claim a build, test, browser check, or runtime check passed unless it was actually run. For frontend changes, run the frontend production build when appropriate and report its result. Do not add or run tests unless requested.
- Report changed files, checks actually performed, and any unresolved limitations concisely.

## Project hygiene, backup & quota governance

- Do not create a new test database per task when existing isolated test databases (`EduSuggest_phase3_test`, `EduSuggest_phase4_test`) can be safely reused.
- Never run write/mutation tests against the official `EduSuggest` database.
- Always drop temporary rehearsal or restore-verification databases immediately after sign-off.
- Do not leave behind one-off scripts, debug files, stale build outputs (`dist_old`, `dist_verify`), or intermediate downloads/transcodes.
- Do not create duplicate Markdown audit reports; prefer updating existing canonical documents (`DEVELOPMENT_STATUS.md`, `EDUSUGGEST_FINAL_ACCEPTANCE_REPORT.md`, `docs/defense/EDUSUGGEST_UTE_DEFENSE_PACKAGE.md`).
- Store backups centrally outside the source tree (`D:\đồ án\backups\`); never store backups inside `D:\đồ án\EduSuggest\`.
- Never delete backups, operational data, or source files automatically without explicit user confirmation.
- Only create full physical backups at key milestones or before high-risk changes.
- Prefer `agy-fast` MCP tools (`batch_search`, `quick_outline`, `read_slices`, `apply_edits`, `run_checks`) and targeted tests; do not re-scan the entire repository after every request, do not run Full Regression for small localized changes, and never invoke Swarm unprompted.
