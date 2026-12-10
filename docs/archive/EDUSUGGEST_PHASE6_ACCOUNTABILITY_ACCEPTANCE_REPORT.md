# EDUSUGGEST – GĐ6.4C: ACCOUNTABILITY ACCEPTANCE REPORT

- **Ngày kiểm toán:** 2026-11-27
- **Nguồn kiểm toán:** `backend/service/accountability_service.py`, bảng `CauHinhPhanCong` trên `EduSuggest`, bộ test `tests/test_phase34_accountability_autolock.py` và kiểm thử staging `edusuggest_phase64_staging`

## 1. Xác minh chính sách Accountability từ Source Code & DB

| Chính sách | Giá trị trên `EduSuggest` (`CauHinhPhanCong`) | Trạng thái |
|---|---|---|
| Giới hạn nhiệm vụ đang hoạt động (`gioiHanTaiToiDa`) | `5` nhiệm vụ | **KHỚP** |
| Thời hạn tiếp nhận (`hanTiepNhanGio`) | `24` giờ | **KHỚP** |
| Thời hạn kiểm duyệt (`hanKiemDuyetGio`) | `72` giờ | **KHỚP** |
| Cửa sổ trượt vi phạm (`khoangThongKeGio`) | `168` giờ (nửa mở `(T - 168h, T]`) | **KHỚP** |
| Ngưỡng cảnh báo (`nguongCanhBao`) | `2` vi phạm `CONFIRMED` | **KHỚP** |
| Ngưỡng tự động khóa (`nguongKhoaTaiKhoan`) | `4` vi phạm `CONFIRMED` (`tuDongKhoa = True`) | **KHỚP** |
| Thời gian tạm ngưng tối đa (`thoiGianTamNgungToiDaNgay`) | `30` ngày | **KHỚP** |
| Mở khóa tài khoản | **Chỉ ADMIN** (tăng `chuKyKyLuatSo` & đặt `mocChuKyKyLuat`, không tự động mở khóa) | **KHỚP** |

## 2. Kết quả kiểm thử Accountability

- **Pytest `tests/test_phase34_accountability_autolock.py` (`EduSuggest_phase4_test`):** **PASS 100%** — kiểm chứng cửa sổ 168h, cảnh báo ở 2, tự động khóa ở 4, idempotency (không phạt 2 lần cùng một sự kiện), thu hồi nhiệm vụ khi bị khóa, và ADMIN mở khóa sang chu kỳ kỷ luật mới.
- **Staging `edusuggest_phase64_staging` (S04):** Chuyên gia `#36` từ chối nhiệm vụ (`WORKLOAD_PERSONAL`) → tạo đúng `1` vi phạm `CONFIRMED` trong `ViPhamChuyenGia`.

## 3. Đánh giá tác động hồi tố trên Production `EduSuggest`

- Kiểm toán READ-ONLY trên `EduSuggest` xác nhận:
  - `PhanCongKiemDuyet` hiện có **`0`** bản ghi (`overdue_accept = 0`, `overdue_review = 0`).
  - `ViPhamChuyenGia` hiện có **`0`** bản ghi.
  - `NguoiDung` role `EXPERT` bị khóa: **`0`**.
- **Kết luận:** Khi được phê duyệt kích hoạt Production ở bước sau, bật `ACCOUNTABILITY_ENABLED=True` sẽ tạo **`0` vi phạm hồi tố**, hoàn toàn an toàn về dữ liệu legacy.
