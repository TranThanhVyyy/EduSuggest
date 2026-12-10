# EDUSUGGEST – GĐ6.4A: EXPERT DATA READINESS & SPECIALTY COVERAGE REPORT

- **Ngày kiểm toán:** 2026-11-27
- **Database kiểm toán:** Production `EduSuggest` (**100% READ ONLY**, 35 bảng, revision `e5f6a7b8c9d0`)
- **Dữ liệu chi tiết (JSON):** [`media/phase64-staging/phase64a_readiness_audit.json`](../../media/phase64-staging/phase64a_readiness_audit.json)

## 1. Tổng quan trạng thái đội ngũ Chuyên gia (`ChuyenGia` & Role `EXPERT`)

| Chỉ số | Giá trị thực tế trên `EduSuggest` | Đối chiếu baseline |
|---|---:|---|
| Tài khoản có vai trò `EXPERT` | **`20`** | Khớp (`20`) |
| Chuyên gia `EXPERT` ở trạng thái **`VERIFIED` & `ACTIVE`** | **`13`** | Khớp (`13`) |
| Chuyên gia `EXPERT` ở trạng thái **`DRAFT`** (loại khỏi phân công) | **`7`** | Khớp (`7`) |
| Bản ghi `ChuyenGia` legacy thuộc role `USER` (`linhphuong123`, `DRAFT`) | **`1`** | Khớp (`1`, bị loại tuyệt đối) |
| Chuyên gia đang nghỉ phép (`YeuCauTamNgungChuyenGia` APPROVED) | **`0`** | Sẵn sàng |
| Chuyên gia bị khóa kỷ luật (`NguoiDung.trangThai = LOCKED`) | **`0`** | Sẵn sàng |
| Tải nhiệm vụ hiện tại (`ASSIGNED / ACCEPTED / IN_REVIEW`) | **`0`** | `0 / 65` capacity |
| **Tổng số chuyên gia đủ điều kiện phân công ngay (`eligible_now`)** | **`13`** | **Tổng công suất: `65` nhiệm vụ đồng thời** (`13 × 5`) |

> [!NOTE]
> Tuân thủ nghiêm nguyên tắc GĐ6.4: **không** tự động chuyển 7 hồ sơ `DRAFT` sang `VERIFIED`, **không** đổi role `USER` sang `EXPERT`, **không** giả mạo kinh nghiệm hoặc chuyên môn.

## 2. Xác minh cấu hình `CauHinhPhanCong` & Thuật toán chấm điểm (`assignment_scoring.py`)

Kiểm toán trực tiếp từ `backend/service/assignment_scoring.py` (`SCORING_VERSION = "3.2.0"`) và bảng `CauHinhPhanCong` trên `EduSuggest`:

| Thành phần | Giá trị xác minh trong code / DB | Khớp baseline GĐ3? |
|---|---|---|
| Chuyên môn chính (`PRIMARY_SPECIALTY_POINTS`) | **`50.00`** điểm (không cộng dồn phụ) | **KHỚP** |
| Chuyên môn phụ (`SECONDARY_SPECIALTY_POINTS`) | **`35.00`** điểm | **KHỚP** |
| Tải công việc (`WORKLOAD_MAX_POINTS`) | **`30.00`** × `max(0, 1 - active / maxAssignments)` | **KHỚP** |
| Kinh nghiệm (`EXPERIENCE_MAX_POINTS`) | **`10.00`** (`min(max(years, 0), 10)`) | **KHỚP** |
| Công bằng thời gian (`FAIRNESS_MAX_POINTS`) | **`10.00`** (`10 × min(hours / 168, 1)`, chưa giao = `10.00`) | **KHỚP** |
| Giới hạn tải tối đa (`gioiHanTaiToiDa`) | **`5`** nhiệm vụ đang hoạt động | **KHỚP** |
| Hạn tiếp nhận (`hanTiepNhanGio`) / Hạn kiểm duyệt (`hanKiemDuyetGio`) | **`24 giờ` / `72 giờ`** | **KHỚP** |
| Cửa sổ trượt (`khoangThongKeGio`) / Cảnh báo / Khóa / Nghỉ tối đa | **`168 giờ` / `2` / `4` / `30 ngày`** | **KHỚP** |

**Thứ tự tie-breaking tất định (`ranking_sort_key`):** `primary_group` → `-totalScore` → `activeAssignments` → `lastAssignedAt (None trước, cũ hơn trước)` → `-specialtyScore` → `maChuyenGia ASC`.

## 3. Ma trận độ phủ chuyên môn trên 24 Danh mục (`24 / 24 = 100%`)

- **Tổng số danh mục:** **`24`**
- **Số danh mục có chuyên gia `VERIFIED` đủ điều kiện phủ sóng:** **`24 / 24` (`100%`)**
- **Danh mục chưa có chuyên gia phù hợp (`uncovered_categories`):** **`0` (`[]`)**
- Chi tiết từng danh mục (`maDanhMuc`, `tenDanhMuc`, `active_specialties`, `eligible_primary_experts`, `eligible_secondary_experts`, `remaining_capacity`) được lưu đầy đủ trong [`media/phase64-staging/phase64a_readiness_audit.json`](../../media/phase64-staging/phase64a_readiness_audit.json).
