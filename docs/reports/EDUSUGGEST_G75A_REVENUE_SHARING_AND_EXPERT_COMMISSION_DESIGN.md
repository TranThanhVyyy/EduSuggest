# EDUSUGGEST-UTE — GĐ7.5A: THIẾT KẾ PHÂN CHIA DOANH THU VÀ HOA HỒNG CHUYÊN GIA KIỂM DUYỆT

- **Ngày lập:** 2026-12-10
- **Phạm vi:** Thiết kế kiến trúc tài chính & kiểm duyệt cho **Migration M4** (CHƯA triển khai migration, CHƯA triển khai giao diện, dừng tại cổng phê duyệt M4).
- **Trạng thái môi trường thực tế (`EduSuggest`):** Alembic revision `d0e1f2a3b4c5`, **`43` bảng**, `120` khóa học (`101` `APPROVED`), `421` bài học.
- **Kiểm tra bổ sung GĐ7.4 đã thực hiện (5/5 PASS):** Đã siết quyền `GET /api/expert/courses/{course_id}/similarity` (chặn `403` Chuyên gia không có `PhanCongKiemDuyet`/`DanhGiaChuyenGia` cho khóa học), siết `hiddenSimilarCount` chống dò tìm trên truy vấn ngắn (`< 10` token trả `0`, giới hạn boolean cho `PROVIDER`), bổ sung log kiểm tra tương đồng không chặn tại `POST /api/provider/courses/{course_id}/submit`, và xác nhận Recommendation Engine không hồi quy (`200 OK`).

---

## 1. Schema tài chính và kiểm duyệt hiện tại (truy vấn trực tiếp `EduSuggest`)

| Nhóm | Bảng thực tế | Khóa chính & Trường trọng yếu | Dữ liệu thực tế hiện có |
|---|---|---|---|
| Nội dung | `KhoaHoc` | `maKhoaHoc`, `maNhaCungCap`, `maNguoiDuyet`, `gia`, `trangThaiDuyet`, `trangThaiHienThi`, `soVongKiemDuyetHienTai` | `120` khóa (`101` `APPROVED`) |
| Chủ sở hữu | `NhaCungCapKhoaHoc` | `maNhaCungCap`, `maNguoiDung` | Chủ sở hữu nội dung (`PROVIDER`) |
| Kiểm duyệt | `ChuyenGia` | `maChuyenGia`, `maNguoiDung`, `trangThaiHoSo` | `20` chuyên gia (`13` mô phỏng `VERIFIED`, `7` tài khoản khác `DRAFT`) |
| Kiểm duyệt | `PhanCongKiemDuyet` | `maPhanCong`, `maKhoaHoc`, `maChuyenGia`, `soVongKiemDuyet`, `trangThai` | Lưu phân công theo vòng kiểm duyệt |
| Kiểm duyệt | `DanhGiaChuyenGia` | `maDanhGia`, `maKhoaHoc`, `maChuyenGia`, `trangThai`, `maPhanCong`, `ngayTao` | **`20` / `101`** khóa `APPROVED` có `DanhGiaChuyenGia.trangThai = 'APPROVED'` (`81` khóa chưa có) |
| Đơn hàng | `DonHang` | `maDonHang`, `maSoDonHang`, `maNguoiDung`, `tongTien`, `trangThai`, `moiTruongThanhToan`, `ngayThanhToan` | `13` đơn (`3 PAID` = `897,000 ₫`, `4 EXPIRED`, `6 PENDING` — 100% `SANDBOX`, `0 LIVE`) |
| Chi tiết đơn | `ChiTietDonHang` | `maChiTietDonHang`, `maDonHang`, `maKhoaHoc`, `maNhaCungCap`, `tieuDeSnapshot`, `giaTaiThoiDiemMua` | `13` dòng chi tiết (đã lưu snapshot giá mua & `maNhaCungCap`) |
| Thanh toán | `ThanhToan` | `maThanhToan`, `maDonHang`, `congThanhToan`, `maGiaoDichNoiBo`, `soTien`, `soTienDaThuThucTe`, `trangThai`, `daThuTien`, `daXacMinhChuKy`, `moiTruongThanhToan` | `13` giao dịch (`3 PAID` với `daThuTien=true, daXacMinhChuKy=true` = `897,000 ₫` `SANDBOX`) |
| Quyền học | `DangKyKhoaHoc` | `maDangKy`, `maNguoiDung`, `maKhoaHoc`, `maDonHang`, `nguonCapQuyen`, `trangThaiQuyenHoc`, `moiTruongThanhToan` | Tách rõ `LEGACY`, `FREE`, `ORDER` |
| Hoàn tiền & Audit | `HoanTienNgoaiLe`, `SuKienThanhToan` | `maHoanTien`, `phamViHoan`, `loaiSuCo`, `soTienDaThu`, `soTienHoan`, `trangThai`, `moiTruongThanhToan`; `maSuKien`, `loaiSuKien`, `khoaChongTrung` | `0` `HoanTienNgoaiLe`, `23` `SuKienThanhToan` |

- **Khóa trả phí `#9`** (*Quản trị và Tối ưu hóa Cơ sở dữ liệu PostgreSQL Chuyên sâu*, `799,000 ₫`, `APPROVED/VISIBLE`): hiện có `DanhGiaChuyenGia #11` (`maChuyenGia = 8`, `duc.hoang@techlead.vn`, `ngayTao = 2026-11-21`, `maPhanCong = NULL`) từ dữ liệu cũ trước GĐ7.2.2; **chưa** có quyết định kiểm duyệt lại cho phiên bản 5 video FOSDEM 2025 & 25 câu M2 `DRAFT`.

---

## 2. Các vấn đề còn thiếu để vận hành phân chia doanh thu

1. **Chưa có bảng chính sách tỷ lệ theo phiên bản & ngày hiệu lực:** Không thể thay đổi tỷ lệ phân chia trong tương lai mà vẫn bảo toàn lịch sử giao dịch cũ.
2. **Chưa có bảng ghi nhận quyền hưởng hoa hồng gắn với quyết định kiểm duyệt hợp lệ:** `KhoaHoc.maNguoiDuyet` không phân biệt rõ Admin công khai với Chuyên gia kiểm duyệt học thuật, và không theo dõi phiên bản nội dung được bán.
3. **Chưa có sổ cái phân chia doanh thu bất biến (ledger):** `commerce_admin_service._compute_revenue_metrics()` hiện chỉ tính tổng doanh thu gộp/thuần theo `DonHang.tongTien`, chưa phân rã thành phần của Nhà phát triển khóa học, Chuyên gia kiểm duyệt và EduSuggest-UTE theo từng `ChiTietDonHang`.
4. **Chưa có bút toán đảo ngược khi hoàn tiền:** Khi `HoanTienNgoaiLe` chuyển `REFUNDED`, chưa có cơ chế ghi bút toán điều chỉnh âm (`REFUND_REVERSAL`) mà vẫn tách biệt hoàn tiền thu trùng (`DUPLICATE_CAPTURE`).

---

## 3. Công thức phân chia doanh thu

Cho mỗi dòng `ChiTietDonHang` hợp lệ (từ đơn hàng `PAID`, `giaTaiThoiDiemMua > 0`, `nguonCapQuyen != 'LEGACY'`):

- **Tỷ lệ đề xuất (chưa kích hoạt chính thức, Quản trị viên cấu hình theo phiên bản & `ngayHieuLuc`):**
  - **Nhà phát triển khóa học (`PROVIDER`):** `80%` (`tyLeNhaPhatTrien = 80.00`)
  - **Chuyên gia kiểm duyệt (`EXPERT`):** `5%` (`tyLeChuyenGia = 5.00`)
  - **Nền tảng EduSuggest-UTE (`PLATFORM`):** `15%` (`tyLeNenTang = 15.00`)
- **Ràng buộc bắt buộc ở tầng DB (`CHECK`):**
  $$\text{tyLeNhaPhatTrien} + \text{tyLeChuyenGia} + \text{tyLeNenTang} = 100.00$$
  (với mỗi tỷ lệ $\ge 0$ và $\le 100$).
- **Nguyên tắc không hồi tố:** Giao dịch được áp dụng chính sách `ACTIVE` có `ngayHieuLuc <= ngayThanhToan` mới nhất tại thời điểm thanh toán thành công; cập nhật chính sách mới **không** sửa lại bất kỳ bản ghi `PhanChiaDoanhThu` nào đã phát sinh.

---

## 4. Cơ sở tính và cách làm tròn

- **Cơ sở tính (`soTienCoSo`):** Sử dụng trực tiếp `ChiTietDonHang.giaTaiThoiDiemMua` (snapshot giá bán thực tế tại thời điểm mua — **không** đọc `KhoaHoc.gia` hiện tại).
- **Phí cổng thanh toán & thuế:** Tính trên **doanh thu bán hàng trước phí VNPAY và trước thuế** (Gross Item Revenue) vì trong phạm vi đồ án VNPAY Sandbox không trả mức phí chiết khấu thực tế và không bịa thuế suất. Khi triển khai thương mại thật sau này có thể bổ sung bảng cấu hình phí/thuế mà không đổi cấu trúc sổ cái.
- **Loại trừ tuyệt đối:** Không ghi nhận phân chia cho khóa miễn phí (`giaTaiThoiDiemMua = 0`), đăng ký `LEGACY`, thanh toán `PENDING`/`EXPIRED`/`CANCELLED`/`FAILED`, hoặc khoản thu trùng `CAPTURED_UNAPPLIED`.
- **Kiểu dữ liệu & Quy tắc làm tròn VND (không dùng `float`):**
  - Toàn bộ phép tính dùng `Decimal` (VND nguyên, làm tròn đơn vị `1 ₫` bằng `ROUND_HALF_UP`).
  - Tính cụ thể:
    1. `tienChuyenGia = (soTienCoSo * tyLeChuyenGia / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)` (bằng `0` nếu khóa không có chuyên gia đủ điều kiện và theo chính sách đã chọn).
    2. `tienNhaPhatTrien = (soTienCoSo * tyLeNhaPhatTrien / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)`.
    3. `tienNenTang = soTienCoSo - tienNhaPhatTrien - tienChuyenGia` (**phần dư làm tròn $\pm 1\text{ ₫}$ luôn cộng/trừ vào phần Nền tảng**).
  - **Bất biến kế toán:** Luôn bảo đảm $\text{tienNhaPhatTrien} + \text{tienChuyenGia} + \text{tienNenTang} = \text{soTienCoSo}$ chính xác đến từng `1 ₫`.

---

## 5. Quy tắc xác định chuyên gia hưởng hoa hồng

Một chuyên gia chỉ được cấp bản ghi `QuyenHuongHoaHong` (`trangThai = 'ACTIVE'`) khi thỏa mãn **đồng thời** tất cả điều kiện:
1. Có bản ghi `DanhGiaChuyenGia` với `trangThai = 'APPROVED'` gắn với khóa học tương ứng (ưu tiên gắn kèm `maPhanCong` hợp lệ từ `PhanCongKiemDuyet.trangThai = 'COMPLETED'`).
2. **Không** lấy từ `PhanCongKiemDuyet` đang `ASSIGNED`/`ACCEPTED`/`IN_PROGRESS` (chưa phê duyệt).
3. **Không** suy diễn từ `KhoaHoc.maNguoiDuyet` khi không có `DanhGiaChuyenGia` `APPROVED`.
4. **Kiểm soát xung đột lợi ích (COI):** `ChuyenGia.maNguoiDung != NhaCungCapKhoaHoc.maNguoiDung` (người phát triển khóa học không thể tự duyệt để nhận thêm 5% hoa hồng chuyên gia).
5. **Chuyên gia bị khóa hoặc ngừng hoạt động sau khi đã phê duyệt:** Quyền hưởng hoa hồng đối với các giao dịch hợp lệ đã phát sinh **vẫn được bảo toàn trong sổ cái** (không xóa lịch sử); đối với giao dịch mới phát sinh khi tài khoản chuyên gia bị khóa do kỷ luật nặng, hệ thống vẫn ghi nhận trạng thái `HELD` hoặc xử lý theo quyết định quản trị viên thay vì tự xóa.

---

## 6. Quy tắc khi kiểm duyệt lại & thay đổi nội dung

- **Kiểm duyệt nhiều vòng (`soVongKiemDuyet`):**
  - Chuyên gia ra quyết định `NEEDS_REVISION` hoặc `REJECTED` **không** được tạo `QuyenHuongHoaHong` (`0%`).
  - Khi vòng sau có chuyên gia mới (hoặc cùng chuyên gia) ra quyết định `APPROVED`, bản ghi `QuyenHuongHoaHong` cũ của khóa học được đóng (`trangThai = 'SUPERSEDED'`, `hieuLucDen = now`) và tạo bản ghi `ACTIVE` mới gắn `maDanhGia` mới + `soVongKiemDuyet` mới.
- **Bảo toàn lịch sử:** Các giao dịch mua trước thời điểm đóng vẫn giữ nguyên chuyên gia đã ghi nhận tại thời điểm bán; giao dịch mua sau thời điểm bản mới phát hành ghi nhận cho chuyên gia phê duyệt bản mới.

---

## 7. Quy tắc cho khóa chưa có chuyên gia đủ điều kiện hưởng hoa hồng

- Thực tế `EduSuggest` hiện có **`81/101`** khóa `APPROVED` thiếu `DanhGiaChuyenGia` `APPROVED` (do dữ liệu seed trước quy trình kiểm duyệt) và `3` đơn `SANDBOX` (`897,000 ₫`) phát sinh trước M4.
- **Cam kết bắt buộc:** **Không** backfill hoa hồng hồi tố cho `3` đơn cũ trước M4, **không** gán chuyên gia giả cho `81` khóa cũ.
- **Hai phương án xử lý phần `5%` khi khóa chưa có `QuyenHuongHoaHong` `ACTIVE` (CẦN PHÊ DUYỆT TẠI MỤC 14):**
  - **Phương án A (Khuyến nghị cho đồ án — minh bạch & đơn giản):** Nhà phát triển nhận `80%`, Chuyên gia nhận `0%` (ghi rõ `trangThaiPhanBo = 'NO_ELIGIBLE_EXPERT'`), phần `5%` chưa phân bổ cộng về Nền tảng (`20%` tổng) kèm cờ `daCongPhanKhongCoChuyenGia = true` để Admin đối soát minh bạch.
  - **Phương án B:** Nhà phát triển nhận `80%`, Nền tảng nhận `15%`, phần `5%` ghi vào bản ghi riêng `UNALLOCATED_EXPERT_POOL` (`maNguoiHuong = NULL`) chờ chính sách quyết toán sau.

---

## 8. ERD M4 tối giản (3 bảng mới: `43 → 46` bảng, KHÔNG bảng ví/số dư trùng)

```mermaid
erDiagram
    NguoiDung ||--o{ ChinhSachHoaHong : "tao"
    KhoaHoc ||--o{ QuyenHuongHoaHong : "co_quyen_huong"
    ChuyenGia ||--o{ QuyenHuongHoaHong : "duoc_huong"
    DanhGiaChuyenGia ||--o| QuyenHuongHoaHong : "can_cu_duyet"
    ChiTietDonHang ||--o{ PhanChiaDoanhThu : "phan_chia"
    ThanhToan ||--o{ PhanChiaDoanhThu : "giao_dich_goc"
    SuKienThanhToan ||--o{ PhanChiaDoanhThu : "su_kien_tai_chinh"
    ChinhSachHoaHong ||--o{ PhanChiaDoanhThu : "ap_dung"
    QuyenHuongHoaHong ||--o{ PhanChiaDoanhThu : "can_cu_chuyen_gia"
    HoanTienNgoaiLe ||--o{ PhanChiaDoanhThu : "dieu_chinh_hoan"
    PhanChiaDoanhThu ||--o{ PhanChiaDoanhThu : "ban_ghi_goc"

    ChinhSachHoaHong {
        int maChinhSach PK
        int phienBan UK
        numeric tyLeNhaPhatTrien
        numeric tyLeChuyenGia
        numeric tyLeNenTang
        timestamp ngayHieuLuc
        varchar trangThai
        int maNguoiTao FK
        timestamp ngayTao
    }

    QuyenHuongHoaHong {
        int maQuyenHuong PK
        int maKhoaHoc FK
        int maChuyenGia FK
        int maDanhGia FK
        int phienBanNoiDung
        varchar trangThai
        timestamp hieuLucTu
        timestamp hieuLucDen
        timestamp ngayTao
    }

    PhanChiaDoanhThu {
        int maPhanChia PK
        int maChiTietDonHang FK
        int maDonHang FK
        int maThanhToan FK
        int maSuKienThanhToan FK
        int maHoanTien FK
        int maPhanChiaGoc FK
        int maChinhSach FK
        int maQuyenHuong FK
        varchar vaiTroHuong
        int maNguoiHuong FK
        varchar loaiButToan
        varchar moiTruongThanhToan
        numeric soTienCoSo
        numeric tyLeApDung
        numeric soTienPhanChia
        varchar khoaChongTrung UK
        timestamp ngayTao
    }
```

### Ràng buộc toàn vẹn bắt buộc trong Migration M4
1. **`ChinhSachHoaHong`:**
   - `UNIQUE (phienBan)`, `CHECK ("trangThai" IN ('DRAFT', 'ACTIVE', 'RETIRED'))`.
   - `CHECK ("tyLeNhaPhatTrien" >= 0 AND "tyLeChuyenGia" >= 0 AND "tyLeNenTang" >= 0 AND ("tyLeNhaPhatTrien" + "tyLeChuyenGia" + "tyLeNenTang") = 100.00)`.
2. **`QuyenHuongHoaHong`:**
   - `FK maKhoaHoc → KhoaHoc`, `FK maChuyenGia → ChuyenGia (RESTRICT)`, `FK maDanhGia → DanhGiaChuyenGia (RESTRICT)`.
   - `UNIQUE (maDanhGia)` (mỗi quyết định phê duyệt chỉ sinh 1 quyền hưởng).
   - Partial `UNIQUE (maKhoaHoc) WHERE "trangThai" = 'ACTIVE'` (tại mỗi thời điểm mỗi khóa chỉ có tối đa 1 chuyên gia đang hưởng hoa hồng).
3. **`PhanChiaDoanhThu` (sổ cái bất biến — chỉ `INSERT`, không `UPDATE`/`DELETE` số tiền):**
   - `UNIQUE (khoaChongTrung)` với mẫu khóa:
     - Ghi nhận bán: `SALE:<maChiTietDonHang>:<vaiTroHuong>` → **chống ghi trùng tuyệt đối** dù callback VNPAY đến lặp hoặc đồng thời!
     - Điều chỉnh hoàn tiền: `REFUND:<maHoanTien>:<maPhanChiaGoc>` → chống trừ trùng khi retry hoàn tiền!
   - `CHECK ("vaiTroHuong" IN ('PROVIDER', 'EXPERT', 'PLATFORM', 'UNALLOCATED_EXPERT'))`.
   - `CHECK ("loaiButToan" IN ('SALE_RECOGNITION', 'REFUND_REVERSAL'))`.
   - `CHECK ("moiTruongThanhToan" IN ('SANDBOX', 'LIVE'))`.
   - `CHECK (("loaiButToan" = 'SALE_RECOGNITION' AND "soTienPhanChia" >= 0) OR ("loaiButToan" = 'REFUND_REVERSAL' AND "soTienPhanChia" <= 0 AND "maPhanChiaGoc" IS NOT NULL AND "maHoanTien" IS NOT NULL))`.
   - Indexes trên `(maNguoiHuong, vaiTroHuong, moiTruongThanhToan, ngayTao)`, `(maDonHang)`, `(maKhoaHoc)` (join qua `ChiTietDonHang`).

---

## 9. Danh sách API cần bổ sung (triển khai ở GĐ7.5B sau khi phê duyệt)

| Actor | Method & Endpoint | Chức năng chính |
|---|---|---|
| **Chuyên gia** | `GET /api/expert/commissions/summary?env=SANDBOX\|LIVE&from=&to=` | Tổng hoa hồng gộp, điều chỉnh hoàn tiền, hoa hồng thuần, số khóa phát sinh doanh thu, số lượt bán hợp lệ |
| **Chuyên gia** | `GET /api/expert/commissions/by-course?env=...` | Thu nhập gom nhóm theo từng khóa học đã kiểm duyệt |
| **Chuyên gia** | `GET /api/expert/commissions/ledger?env=...&page=&pageSize=` | Lịch sử bút toán ghi nhận & điều chỉnh (`SALE_RECOGNITION` / `REFUND_REVERSAL`) |
| **Nhà phát triển** | Mở rộng `GET /api/provider/sales/summary` & `GET /api/provider/sales/items` | Bổ sung `thuNhapNhaPhatTrien`, `hoaHongChuyenGia`, `phiNenTang`, `dieuChinhHoanTien`, lọc `env=SANDBOX\|LIVE` |
| **Quản trị viên** | `GET/POST /api/admin/revenue/policies`, `PATCH /api/admin/revenue/policies/{id}/activate` | Quản lý phiên bản chính sách tỷ lệ & ngày hiệu lực, lịch sử thay đổi |
| **Quản trị viên** | `GET /api/admin/revenue/reconciliation?env=SANDBOX\|LIVE` | Đối soát tổng `DonHang PAID` vs tổng `PhanChiaDoanhThu`, liệt kê khóa thiếu căn cứ chuyên gia & bảng hoa hồng theo chuyên gia |

---

## 10. Thiết kế giao diện ba Actor (áp dụng `emil-design-eng`, `impeccable`, `design-taste-frontend`)

- **Phân tách tuyệt đối Sandbox vs Live:** Thanh chuyển tab/badge rõ ràng **`Môi trường thử nghiệm (SANDBOX)`** vs **`Giao dịch thực (LIVE)`** với cảnh báo *"Số liệu Sandbox chỉ phục vụ nghiệm thu đồ án, không phải doanh thu/số dư tiền thật"*.
- **Chuyên gia kiểm duyệt (`ReviewerCommissionsView.vue`):** 4 thẻ KPI (Tổng hoa hồng thuần, Khóa học có doanh thu, Lượt bán hợp lệ, Bút toán điều chỉnh) + bảng thu nhập theo khóa học + sổ lịch sử ghi nhận/hoàn tiền kèm bộ lọc thời gian.
- **Nhà phát triển khóa học (`ProviderSalesView.vue` mở rộng):** Bổ sung cột phân rã minh bạch (`Giá bán` = `Thu nhập 80%` + `Hoa hồng chuyên gia 5%` + `Nền tảng 15%`) và dòng điều chỉnh hoàn tiền.
- **Quản trị viên (`AdminRevenuePoliciesView.vue` & mở rộng `AdminCommerceView.vue`):** Form tạo phiên bản chính sách mới (tự kiểm tra tổng = 100%), bảng lịch sử chính sách, bảng đối soát chênh lệch `0 ₫` giữa doanh thu đơn hàng và tổng sổ cái phân chia, và danh sách hoa hồng từng chuyên gia.
- **Học viên:** Không hiển thị cơ cấu phân chia nội bộ. Không xây dựng ví điện tử, nạp tiền hay rút tiền tự động.

---

## 11. Phương án tích hợp VNPAY và xử lý hoàn tiền

1. **Điểm ghi nhận doanh thu (100% nguyên tử trong DB transaction):**
   - Tích hợp trực tiếp vào `order_payment_service._apply_verified_callback()` (dòng 721, gọi từ `process_vnpay_ipn` và `process_mock_payment_callback`) và `commerce_admin_service.admin_resolve_reconciliation_activate()` (dòng 644).
   - **Tuyệt đối không** ghi nhận tại `verify_vnpay_return_readonly()` (Return URL chỉ đọc).
   - Thứ tự trong cùng transaction đang giữ khóa `FOR UPDATE` trên `DonHang` và `ThanhToan`:
     `Xác minh chữ ký & số tiền → Cập nhật PAID → Ghi SuKienThanhToan → Cấp DangKyKhoaHoc → Ghi PhanChiaDoanhThu (ON CONFLICT DO NOTHING theo khoaChongTrung) → COMMIT`.
   - Nếu bất kỳ bước nào lỗi → toàn bộ transaction rollback, không để lại đơn `PAID` thiếu sổ cái hoặc ngược lại.
2. **Xử lý 7 tình huống hoàn tiền (`commerce_admin_service._finalize_confirmed_refund()`, dòng 998):**
   - **Hoàn tiền toàn bộ đơn (`FULL`):** Ghi bút toán `REFUND_REVERSAL` bằng `-soTienPhanChia` của từng bản ghi gốc trong đơn hàng.
   - **Hoàn tiền một phần (`PARTIAL`):** Phân bổ tỷ lệ `ratio = soTienHoan / soTienDonHang` bằng `Decimal` + dồn dư `±1 ₫` về `PLATFORM`; kiểm tra tổng `|REFUND_REVERSAL| <= soTienPhanChia` gốc cho từng bên.
   - **Hoàn tiền do thu trùng (`loaiSuCo == 'DUPLICATE_CAPTURE'`):** **KHÔNG** tạo bút toán đảo ngược doanh thu vì đơn hàng gốc vẫn `PAID` và chỉ hoàn lại khoản thu thừa!
   - **Hoàn tiền chưa rõ kết quả (`UNKNOWN`/`PROCESSING`) hoặc thất bại (`FAILED`):** **KHÔNG** tạo bút toán đảo ngược cho đến khi xác minh kết quả `REFUNDED`.
   - **Callback lặp lại / Điều chỉnh nhiều lần:** `UNIQUE (khoaChongTrung)` (`REFUND:<maHoanTien>:<maPhanChiaGoc>`) chặn ghi trùng; cộng dồn các lần điều chỉnh trước đó để không bao giờ vượt số tiền phân chia ban đầu.

---

## 12. Kịch bản kiểm thử bắt buộc cho GĐ7.5B

1. **Nguyên tử & Chống trùng IPN:** Gửi lại IPN VNPAY 3 lần liên tiếp và 2 luồng đồng thời → chỉ tạo đúng 1 bộ bút toán `SALE_RECOGNITION` (tổng = `giaTaiThoiDiemMua`).
2. **Return URL không ghi nhận:** Gọi `/api/payments/vnpay/return` trước IPN → `0` bản ghi `PhanChiaDoanhThu`.
3. **Làm tròn chính xác VND:** Kiểm tra giá lẻ (ví dụ `199,999 ₫`, `333,333 ₫`) → `tienNhaPhatTrien + tienChuyenGia + tienNenTang == giaTaiThoiDiemMua` (`0 ₫` sai số).
4. **Hoàn tiền 3 tình huống:** Hoàn toàn bộ (đảo đủ 100%), hoàn một phần (đảo theo tỷ lệ, không vượt gốc), hoàn thu trùng `DUPLICATE_CAPTURE` (không trừ nhầm hoa hồng).
5. **Tách biệt Sandbox vs Live:** Giao dịch Sandbox không cộng vào tổng Live.
6. **Xung đột lợi ích & Quyền hưởng:** Provider tự duyệt bị chặn; chuyên gia `NEEDS_REVISION` nhận `0 ₫`; kiểm duyệt lại đổi chuyên gia bảo toàn giao dịch cũ.
7. **RBAC & IDOR:** Chuyên gia A không xem được hoa hồng của Chuyên gia B; Học viên bị chặn `403` khỏi mọi API hoa hồng/chính sách.
8. **Nghiệm thu End-to-End đầy đủ trên UI (Mục 12):** Nhà phát triển gửi duyệt → phân công → Chuyên gia phê duyệt → Quản trị viên công khai → Học viên mua qua VNPAY Sandbox → ghi nhận phân chia → 3 Actor xem số liệu khớp nhau.

---

## 13. Kế hoạch Backup, Restore, Migration M4 và Rollback

1. **Trước khi chạy M4:** `pg_dump -Fc` `EduSuggest` → tính `SHA-256` → `pg_restore` kiểm chứng trên DB tạm độc lập `edusuggest_g75b_backup_verify`.
2. **Diễn tập M4:** Chạy `alembic upgrade head (e1f2a3b4c5d6)` → `downgrade d0e1f2a3b4c5` → `re-upgrade` trên `edusuggest_g711_rehearsal` (`43 → 46 → 43 → 46` bảng, kiểm tra mọi `CHECK`/`UNIQUE`/`FK`).
3. **Đồng bộ Guard:** Cập nhật `REQUIRED_ALEMBIC_REVISION = "e1f2a3b4c5d6"` và 3 bảng mới trong `backend/config/schema_guard.py` + xác minh `run_assignment_worker.py --once`.
4. **Rollback an toàn:** Trước khi hạ cấp M4 (nếu có sự cố), xuất JSON/CSV toàn bộ `ChinhSachHoaHong`, `QuyenHuongHoaHong`, `PhanChiaDoanhThu` ra thư mục sao lưu ngoài source tree; không ghi đè toàn bộ DB chính thức nếu đã có đơn hàng mới phát sinh.

---

## 14. Các quyết định cần bạn phê duyệt trước khi triển khai GĐ7.5B (M4 Gate)

Vui lòng xác nhận 4 điểm ngắn gọn sau để triển khai **GĐ7.5B (Migration M4 + Backend + UI + Kiểm thử)**:

1. **Chính sách tỷ lệ khởi tạo phiên bản 1 (`ChinhSachHoaHong`):** Xác nhận kích hoạt mặc định **`80%` Nhà phát triển / `5%` Chuyên gia kiểm duyệt / `15%` EduSuggest-UTE** kể từ thời điểm triển khai M4 (chỉ áp dụng cho giao dịch mới, không hồi tố)?
2. **Phần `5%` đối với khóa chưa có chuyên gia đủ điều kiện hưởng hoa hồng (81 khóa cũ hoặc khóa chưa duyệt lại):** Chọn **Phương án A** *(cộng về Nền tảng thành 20% kèm cờ minh bạch `NO_ELIGIBLE_EXPERT` — khuyến nghị)* hay **Phương án B** *(ghi vào quỹ chờ phân bổ `UNALLOCATED_EXPERT_POOL`)*?
3. **Cơ sở tính hoa hồng:** Xác nhận tính trên **`ChiTietDonHang.giaTaiThoiDiemMua` (trước phí VNPAY và trước thuế)** với quy tắc làm tròn `Decimal` VND (`ROUND_HALF_UP`, phần dư `±1 ₫` về Nền tảng)?
4. **Phê duyệt triển khai Migration M4 (`d0e1f2a3b4c5 → e1f2a3b4c5d6`, `43 → 46` bảng)** trên `EduSuggest` sau khi diễn tập thành công trên `edusuggest_g711_rehearsal`?
