# EDUSUGGEST-UTE — BÁO CÁO NGHIỆM THU CUỐI CÙNG GĐ7.9 (FINAL ACCEPTANCE & GRADUATION PROJECT READINESS)

**Ngày chốt báo cáo:** 2026-12-11  
**Thư mục chính thức:** `D:\đồ án\EduSuggest`  
**Môi trường vận hành:** Frontend `http://localhost:5173` · Backend `http://127.0.0.1:8000` · PostgreSQL `EduSuggest`  
**Schema thực tế:** Alembic single head `a3b4c5d6e7f8` · **48 bảng** (`0` migration mới, `0` thao tác Git, `0` chỉnh sửa `.env`, `0` dữ liệu giả)

---

## 1. Bảng phân loại trạng thái bàn giao (4 cấp độ trung thực)

| Hạng mục | Trạng thái | Căn cứ xác minh thực tế |
|---|---|---|
| Hệ thống lõi 4 Actor (USER, PROVIDER, EXPERT, ADMIN), RBAC, JWT, Argon2id | **OPERATIONAL PASS** | 38 màn hình hoạt động, `298/298` Full Regression PASS, Live E2E 4 viewports PASS |
| Phân công chuyên gia tự động & Assignment Worker (`prod-assignment-worker-01`) | **OPERATIONAL PASS** | Worker đang chạy ổn định (`tick 894+`), `recover-course` đã siết fail-closed |
| Script vận hành bền vững (`start/status/stop_edusuggest_official.ps1`) | **OPERATIONAL PASS** | Đã kiểm chứng khởi động lại có kiểm soát: DB + Backend (`marketplaceEnabled=True`, `SANDBOX`) + Frontend (`200`) + Worker đơn tiến trình |
| Recommendation Engine & Course Similarity Engine (TF-IDF + Cosine) | **OPERATIONAL PASS** | Benchmark trên snapshot `834a99ec3a1f90b4`: `83.0ms` avg, coverage `84.2%`, `0` rò rỉ khóa ẩn; Similarity `185.7ms`, tự loại trừ chính xác |
| VNPAY Sandbox, Wishlist, Giỏ hàng, Đơn hàng, Saved Payment Methods | **OPERATIONAL PASS** | `GET /api/commerce/capabilities` trả `marketplaceEnabled=True`, `paymentMode=SANDBOX` |
| Phân chia doanh thu & Hoa hồng M4 (`80/5/15`, `80/0/20`) | **TECHNICAL PASS** · **USER ACTION REQUIRED** | Schema, service, UI và test M4 đạt 100%; trên `EduSuggest` hiện có `0` quyền hưởng & `0` bút toán M4 do chưa có giao dịch Sandbox mới sau M4 trên khóa có chuyên gia thẩm định hợp lệ (không tạo giao dịch giả) |
| Kiểm duyệt 11 đề kiểm tra `DRAFT` (`#9`, `#124`, `#208`) | **TECHNICAL PASS** · **USER ACTION REQUIRED** | 6 đề `#181`, `#191` đang `APPROVED_ACTIVE`; 11 đề `#9` (5), `#124` (3), `#208` (3) ở `DRAFT` cần Nhà phát triển gửi duyệt và Chuyên gia thẩm định thật (không tự SQL sang `APPROVED_ACTIVE`) |
| 9 khóa học `NEEDS_REVISION` (`#28, #31, #128, #135, #147, #171, #183, #194, #205`) | **USER ACTION REQUIRED** | Không có sự kiện gửi duyệt hợp lệ từ trước (dữ liệu nạp sẵn/legacy); đã chuyển `NEEDS_REVISION` kèm thông báo để Nhà phát triển rà soát và gửi duyệt lại theo quy trình chính thức |
| 7 hồ sơ Chuyên gia `DRAFT` (`expert_demo`, `dr_nguyen_ai`, `lead_sec_tran`, `lead_dev_hoang`, `qa_master_le`, `learner_vue_specialist`, `thanhvytk`) | **USER ACTION REQUIRED** | Thiếu số năm kinh nghiệm và chuyên môn; chờ chủ tài khoản hoàn thiện tại `/reviewer/profile` và Quản trị viên xác minh tại `/admin/reviewers` |
| Google Authentication (M6 — `TaiKhoanLienKet`) | **TECHNICAL PASS** · **BLOCKED (thiếu `GOOGLE_CLIENT_ID` thật)** | Code, migration M6, 14/14 targeted tests đạt PASS; chưa nghiệm thu live OAuth vì `.env` chính thức chưa có `GOOGLE_CLIENT_ID` |
| Mở rộng kho khóa học video nội bộ lên 20–30 khóa | **USER ACTION REQUIRED** | Hiện có 5 khóa đạt chuẩn kỹ thuật video nội bộ (`#9, #124, #181, #191, #208`), 12 khóa video ngoài, 103 khóa văn bản; tách riêng mở rộng hàng loạt khi xác minh đủ nguồn video hợp pháp |

---

## 2. Giải quyết mâu thuẫn P0 của 7 nhiệm vụ phân công (`#128, #135, #147, #171, #183, #194, #205`)

- **Bằng chứng điều tra thực tế trên PostgreSQL `EduSuggest` và `official_dataset_v2_research_provenance_snapshot.json`:**
  - Cả 7 khóa đều có `ngayTao == ngayCapNhat == 2026-11-26 11:06:05.430309` (trùng đến micro-giây — bằng chứng nạp hàng loạt từ dataset), `0` `DanhGiaChuyenGia` lịch sử, `0` `ThongBao` gửi duyệt trước ngày `2026-12-11`.
  - 13 tài khoản `official_expert_01..13` được ghi nhận trong `official_dataset_v2_research_provenance_snapshot.json` là `"research_experts": 13` (chuyên gia mô phỏng nghiên cứu), không phải chuyên gia vận hành thật.
- **Biện pháp xử lý an toàn đã thực thi:**
  1. **Siết fail-closed `admin_recover_course_queue_job`** ([assignment_lifecycle_service.py](backend/service/assignment_lifecycle_service.py)): bổ sung `_has_verified_submission_evidence(...)` — chỉ cho khôi phục khi có bằng chứng lịch sử nghiệp vụ thực tế (`HangDoiPhanCong` / `PhanCongKiemDuyet` / `DanhGiaChuyenGia`), tuyệt đối không dựa riêng vào `soVongKiemDuyetHienTai >= 1`.
  2. **Hủy 7 phân công `#1..#7` bằng `admin_cancel_assignment(..., requeue=False)`:** bảo toàn 100% lịch sử trong `PhanCongKiemDuyet` (`7` bản ghi trạng thái `CANCELLED`, không xóa bản ghi nào) kèm `lyDoHuy` rõ ràng.
  3. **Chuyển 7 khóa sang `NEEDS_REVISION` + gửi `ThongBao`** cho đúng chủ sở hữu (`uid=26, 29, 30, 32, 106`) để Nhà phát triển khóa học gửi duyệt lại đúng quy trình.
  4. **Đối soát tài chính bất biến:** `DonHang=13`, `ThanhToan=13`, `DangKyKhoaHoc=157`, `PhanChiaDoanhThu=0`, `DanhGiaChuyenGia=20` không thay đổi.

---

## 3. Vận hành bền vững & Kiểm chứng khởi động lại

Đã chuẩn hóa 3 script vận hành tại `D:\đồ án\EduSuggest\scripts\` (không hardcode secret, không sửa `.env`, không bật worker tài chính, chống chạy trùng worker):
- [start_edusuggest_official.ps1](scripts/start_edusuggest_official.ps1) — khởi động PostgreSQL `pg`, Backend `8000` đầy đủ cờ Marketplace Sandbox + Auto-Assignment, Frontend `5173`, và `prod-assignment-worker-01` đơn tiến trình.
- [status_edusuggest_official.ps1](scripts/status_edusuggest_official.ps1) — kiểm tra DB/Alembic, Backend health & capabilities, Frontend HTTP 200, Worker PID & heartbeat JSONL.
- [stop_edusuggest_official.ps1](scripts/stop_edusuggest_official.ps1) — dừng an toàn tiến trình ứng dụng mà không ảnh hưởng dữ liệu PostgreSQL.

**Kết quả kiểm chứng khởi động lại có kiểm soát:** `EduSuggest | a3b4c5d6e7f8 | 48`, `Health: ok | marketplaceEnabled=True | paymentMode=SANDBOX | vnpaySandbox=True`, `Frontend HTTP: 200`, `prod-assignment-worker-01` `worker_tick_completed` bình thường.

---

## 4. Kiểm toán 120 khóa học, 5 khóa video nội bộ & 17 bài kiểm tra

- **Phân loại 120 khóa học (`101 APPROVED/VISIBLE`, `13 NEEDS_REVISION/HIDDEN`, `6 REJECTED/HIDDEN`):**
  - `5` khóa đã nâng cấp kỹ thuật video nội bộ (`#9, #124, #181, #191, #208`).
  - `12` khóa có đường dẫn video ngoài.
  - `103` khóa văn bản (`TEXT`).
- **Tệp lưu trữ riêng tư (`backend/private_storage`):** `37` tệp MP4 (`2,451.6 MB`), `68` tệp phụ đề VTT.
- **Chi tiết 5 khóa nâng cấp:**
  - `#191` (Giải thuật sắp xếp và tìm kiếm, miễn phí): 3 bài `VIDEO` (`170s`, `355s`, `627s`), `yeuCauKiemTra=True`, 3 đề `APPROVED_ACTIVE` (15 câu) — **sẵn sàng trình diễn hoàn chỉnh**.
  - `#181` (Nền tảng Mạng Internet, miễn phí): 3 bài học + 3 đề `APPROVED_ACTIVE` (15 câu) — **sẵn sàng trình diễn**.
  - `#9` (PostgreSQL Chuyên sâu, `799.000 đ`): 5 bài `VIDEO` (`1173s, 785s, 328s, 954s, 491s`), `yeuCauKiemTra=False`, 5 đề `DRAFT` (25 câu) — học viên vẫn hoàn thành được bài video; 5 đề `DRAFT` cần duyệt để bật quiz bắt buộc.
  - `#124` (Python nhập môn, miễn phí) & `#208` (Embedded C, miễn phí): mỗi khóa 3 bài + 3 đề `DRAFT` (15 câu/khóa).

---

## 5. Benchmark thuật toán trọng tâm trên snapshot hiện tại

- **Dataset fingerprint:** `834a99ec3a1f90b4` (`120` khóa học, `101` công khai).
- **Recommendation Engine (`recommendation_service.recommend_courses`, `top_k=10`, 20 học viên `ACTIVE`):**
  - Thời gian phản hồi trung bình: **`83.0 ms`** (p95: `861.3 ms`).
  - Độ phủ kho khóa học công khai (Coverage): **`84.2%`** (`85 / 101` khóa học).
  - Rò rỉ khóa học ẩn/riêng tư: **`0`** (`PASS`).
  - *Lưu ý học thuật:* Các chỉ số độ phủ/độ trễ trên đo từ trạng thái DB hiện hành; các chỉ số Precision@K / Recall@K / NDCG@K từ bộ nhãn nghiên cứu lịch sử là đánh giá thực nghiệm offline, không phải khảo sát người dùng thật.
- **Course Similarity Engine (`course_similarity_service.evaluate_course_similarity`):**
  - Nội dung giống hệt (`#191`): mức cảnh báo `DUPLICATE_REVIEW` (`185.7 ms`).
  - Tự loại trừ khi chỉnh sửa (`exclude_course_id=191`): `self_excluded=True` (`PASS`).
  - Nội dung không liên quan (Cisco VLAN OSPF): mức cảnh báo `NONE` (`PASS`).

---

## 6. Kiểm thử cuối cùng (Single-Pass Full Regression, Build & E2E)

- **Full Backend Regression (1 lượt chạy duy nhất không ghép nối — `pytest tests -q --tb=short`):**
  - **Collected:** `298`
  - **Passed:** **`298`**
  - **Failed:** `0` · **Errors:** `0` · **Skipped:** `0` · **Xfailed:** `0`
  - **Duration:** `115.49s` (`0:01:55`) trên `EduSuggest_phase3_test` & `EduSuggest_phase4_test` (schema `a3b4c5d6e7f8`, `48` bảng).
- **Vite Production Build:** **PASS** (`1,927` modules, `2.15s`).
- **Live Browser E2E (`320px`, `768px`, `1440px`, `1920px`):** **PASS** (`0` HTTP 4xx/5xx, `0` console errors, `0px` tràn ngang).

---

## 7. Sao lưu cuối cùng & Kiểm chứng khôi phục

- **Thư mục sao lưu:** `D:\đồ án\backups\edusuggest_g79_final_20261211_152852`
- **Database dump:** `EduSuggest_final_20261211_152852.dump` (`377,933 bytes`, `SHA-256: 8C7410EBCB6075DA8B959D274566297D1A3DA7DCA058E3F910DFCBA032C6A7B6`).
- **Media & Private Storage:** Đã sao lưu `media/` và toàn bộ tài liệu/phụ đề/metadata trong `private_storage_metadata_and_docs/` kèm `SHA256_MANIFEST.txt` (`266` mục gồm dump DB + 37 MP4 + 68 VTT + metadata JSON).
- **Restore verify thực tế:** `pg_restore` sang `edusuggest_assign_rehearsal` → `RESTORE_EXIT=0`, `VERIFY_DB=edusuggest_assign_rehearsal|a3b4c5d6e7f8|48`.

---

## 8. Hướng dẫn cấu hình Google Cloud Console (khi sẵn sàng nghiệm thu M6)

1. Mở [Google Cloud Console](https://console.cloud.google.com/) → **APIs & Services → Credentials → Create Credentials → OAuth client ID** (chọn **Web application**).
2. Thêm **Authorized JavaScript origins:** `http://localhost:5173` và `http://127.0.0.1:5173`.
3. Sao chép `Client ID` vào `.env` chính thức (`GOOGLE_AUTH_ENABLED=True`, `GOOGLE_CLIENT_ID=<client_id>`) và khởi động lại bằng `scripts\start_edusuggest_official.ps1`.
4. Nghiệm thu 1 lượt thật: Đăng ký USER mới bằng Google → Email trùng yêu cầu xác nhận mật khẩu → Liên kết/hủy liên kết tại `/profile` → Đăng xuất.

---

## 9. Kịch bản trình diễn bảo vệ đồ án (17 bước — không chứa mật khẩu)

1. **Khởi động & kiểm tra sức khỏe:** Chạy `scripts\status_edusuggest_official.ps1` chứng minh DB `EduSuggest` (`48` bảng), Backend, Frontend và Assignment Worker đều hoạt động.
2. **Giới thiệu & Khám phá (Guest/USER):** Mở `http://localhost:5173/`, tìm kiếm khóa học, xem 24 danh mục và trang chi tiết khóa `#191`.
3. **Đăng nhập & Phân quyền 4 Actor:** Trình diễn đăng nhập phân luồng đúng workspace (`USER`, `PROVIDER`, `EXPERT`, `ADMIN`) và chặn truy cập chéo vai trò.
4. **Gợi ý cá nhân hóa (TF-IDF + Cosine Similarity):** Mở `/recommendations/courses` bằng tài khoản Học viên `ACTIVE` (giải thích hồ sơ tương tác + điểm tương đồng).
5. **Quản lý & Tạo khóa học (PROVIDER):** Đăng nhập `tranphuctk` → `/provider/dashboard` → `/provider/courses` → trình diễn Course Builder.
6. **Import Excel (.xlsx):** Mở `/provider/courses/import-excel` tải mẫu và trình diễn quy trình kiểm tra lỗi theo sheet/dòng/cột.
7. **Upload Video, Phụ đề & Quiz:** Mở `/provider/courses/:id/lessons` giới thiệu lưu trữ riêng tư, HTTP Range Streaming và bài kiểm tra M2.
8. **Cảnh báo nội dung tương tự:** Trình diễn phân tích TF-IDF & Cosine Similarity ngay trong trình biên soạn khóa học.
9. **Gửi kiểm duyệt nguyên tử:** Gửi duyệt một khóa `NEEDS_REVISION` (ví dụ `#31`) để tạo job `HangDoiPhanCong`.
10. **Worker phân công tự động:** Mở `/admin/reviews` chứng minh `prod-assignment-worker-01` tự động chấm điểm và phân công chuyên gia trong ~5 giây.
11. **Chuyên gia kiểm duyệt (EXPERT):** Đăng nhập chuyên gia được phân công → `/reviewer/assignments` → tiếp nhận & thẩm định nội dung.
12. **Quản trị viên công khai (ADMIN):** Mở `/admin/visibility` công khai khóa học đã được chuyên gia phê duyệt (nhấn mạnh Admin không duyệt thay Chuyên gia).
13. **Học viên mua/đăng ký khóa học:** Trình diễn Giỏ hàng → Thanh toán VNPAY Sandbox → Cấp quyền học `ACTIVE`.
14. **Phân chia doanh thu & Hoa hồng (M4):** Mở `/admin/commerce`, `/provider/sales`, `/reviewer/commissions` giải thích chính sách `80% / 5% / 15%` và tách bạch `SANDBOX` / `LIVE`.
15. **Học video nội bộ & Tiến độ (M1):** Mở `/learning/191` xem video MP4 trực tiếp, bật phụ đề Việt–Anh, tua và kiểm chứng lưu `viTriXemCuoiGiay`.
16. **Hoàn thành Quiz bắt buộc (M2) & Đánh giá khóa học (M5):** Làm bài kiểm tra đạt chuẩn mở khóa hoàn thành bài học → gửi đánh giá sao và phản hồi từ Nhà phát triển.
17. **Admin thống kê & đối soát:** Mở `/admin/dashboard`, `/admin/commerce` tổng kết toàn bộ chỉ số vận hành thực tế.
