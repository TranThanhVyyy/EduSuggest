# EDUSUGGEST – GĐ6.4: PRODUCTION BACKLOG ACTIVATION DRY-RUN REPORT

- **Ngày kiểm toán:** 2026-11-27
- **Database kiểm toán:** Production `EduSuggest` (**100% READ ONLY**)
- **Dữ liệu nguồn:** [`media/phase64-staging/phase64a_readiness_audit.json`](../../media/phase64-staging/phase64a_readiness_audit.json)

## 1. Hiện trạng tồn đọng trên Production `EduSuggest`

| Hạng mục tồn đọng | Số lượng trên `EduSuggest` | Tác động khi bật Worker Production |
|---|---:|---|
| Jobs trong `HangDoiPhanCong` (mọi trạng thái) | **`0`** | **0** job bị xử lý ngoài ý muốn khi bật worker |
| Nhiệm vụ trong `PhanCongKiemDuyet` (mọi trạng thái) | **`0`** | **0** nhiệm vụ đang chạy / **0** nhiệm vụ quá hạn |
| Nhiệm vụ quá hạn tiếp nhận / quá hạn kiểm duyệt | **`0` / `0`** | **0** vi phạm hồi tố khi bật Accountability |
| Vi phạm hiện có (`ViPhamChuyenGia`) / Chuyên gia bị khóa | **`0` / `0`** | Không ảnh hưởng workload 13 chuyên gia `VERIFIED` |
| Khóa học `PENDING` (`HIDDEN`) | **`9`** (gồm `#28`, `#31`, `#128`, `#135`, `#147`, `#171`, `#183`, `#194`, `#205`) | **Không** tự động enqueue vào `HangDoiPhanCong` |
| Tài liệu `PENDING` (`HIDDEN`) | **`8`** (gồm `#132` `"hi"`, `maDanhMuc=NULL`, và 7 sổ tay thực hành) | **Không** tự động enqueue vào `HangDoiPhanCong` |
| Khóa học `HIDDEN` (tổng) / Tài liệu `HIDDEN` (tổng) | **`20` / `17`** (gồm `#27` đã ẩn ở GĐ6.3C) | Giữ nguyên trạng thái ẩn an toàn |

## 2. Xác minh 3 nội dung đặc biệt (`#27`, `#31`, `#132`)

- **Khóa `#27` (`APPROVED / HIDDEN`):** Không nằm trong `HangDoiPhanCong`, không bị tự động xuất bản lại.
- **Khóa `#31` (`PENDING / HIDDEN`, Postman):** Không tự động đưa vào hàng đợi hay tự động duyệt; chỉ đi vào luồng kiểm duyệt khi Provider chủ sở hữu bấm gửi duyệt hợp lệ.
- **Tài liệu `#132` (`PENDING / HIDDEN`, `"hi"`, `maDanhMuc=NULL`):** Không tự động enqueue; kể cả nếu bị gửi cũng không đủ điều kiện danh mục.

## 3. Kết luận Activation Dry-Run

- Về mặt dữ liệu Production (`EduSuggest`), **Activation Dry-Run AN TOÀN 100%**: `0` job tồn đọng, `0` vi phạm hồi tố, `13` chuyên gia `VERIFIED` sẵn sàng phủ `24/24` danh mục (`65` capacity).
- Tuy nhiên, việc kích hoạt tiến trình Worker trên Production hiện **DỪNG CÓ KIỂM SOÁT** do gặp rào cản bảo vệ cơ chế `ALLOWED_TEST_DATABASES` trong `run_assignment_worker.py` (trình bày chi tiết trong [`EDUSUGGEST_PHASE6_CONTROLLED_ASSIGNMENT_ACTIVATION_REPORT.md`](./EDUSUGGEST_PHASE6_CONTROLLED_ASSIGNMENT_ACTIVATION_REPORT.md)).
