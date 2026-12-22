"""GĐ7.3 Excel (.xlsx) Course Import Service — strictly .xlsx (NO ZIP course packages)."""
from __future__ import annotations

import hashlib
import io
import re
import threading
import zipfile
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

import openpyxl
from openpyxl.styles import Font, PatternFill
from sqlalchemy import text
from sqlalchemy.orm import Session

from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
)

MAX_XLSX_BYTES = 5 * 1024 * 1024  # 5 MB compressed
MAX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024  # 25 MB decompressed XML limit (zip-bomb guard)
MAX_ROWS_PER_SHEET = 500
MAX_SHEETS = 12

VALID_LEVELS = frozenset({"BEGINNER", "INTERMEDIATE", "ADVANCED", "ALL_LEVELS"})
VALID_LESSON_TYPES = frozenset({"VIDEO", "ARTICLE", "MIXED"})
VALID_Q_TYPES = frozenset({"SINGLE_CHOICE", "MULTIPLE_CHOICE"})
VALID_TOOL_LEVELS = frozenset({"REQUIRED", "RECOMMENDED"})

UNSAFE_HTML_RE = re.compile(r"<\s*(script|iframe|object|embed|svg)\b|javascript:|on\w+\s*=", re.IGNORECASE)

_IDEMPOTENCY_LOCK = threading.Lock()
_RECENT_IMPORTS: dict[tuple[int, str], dict[str, Any]] = {}


def _now() -> datetime:
    return datetime.utcnow()


def _cell_str(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    return str(val).strip()


def _check_cell_safety(val: str, sheet: str, row_idx: int, col_name: str, errors: list[dict[str, Any]]) -> None:
    if not val:
        return
    if UNSAFE_HTML_RE.search(val):
        errors.append({
            "sheet": sheet,
            "row": row_idx,
            "column": col_name,
            "message": "Nội dung chứa thẻ HTML/script không an toàn.",
        })
    if val[0] in ("=", "@") or (val[0] in ("+", "-") and not re.match(r"^[+-]?\d+(\.\d+)?$", val)):
        errors.append({
            "sheet": sheet,
            "row": row_idx,
            "column": col_name,
            "message": "Không cho phép công thức Excel (ô bắt đầu bằng =, +, -, @).",
        })


def _parse_bool(val: str) -> bool | None:
    low = val.strip().lower()
    if low in ("true", "1", "yes", "co", "có", "dung", "đúng", "x"):
        return True
    if low in ("false", "0", "no", "khong", "không", "sai", ""):
        return False
    return None


def generate_excel_template_bytes() -> bytes:
    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color="0F2B46", end_color="0F2B46", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    # 1. KhoaHoc
    ws_kh = wb.active
    ws_kh.title = "KhoaHoc"
    kh_headers = [
        "tieuDe", "maDanhMuc", "moTa", "gia", "trinhDo",
        "thoiLuong", "mucTieu", "doiTuong", "kienThucTienQuyet", "ketQuaDatDuoc",
    ]
    ws_kh.append(kh_headers)
    ws_kh.append([
        "Nhập môn Lập trình Python Ứng dụng (Mẫu)",
        1,
        "Khóa học mẫu hướng dẫn nhập cấu trúc khóa học bằng Excel .xlsx trên EduSuggest-UTE.",
        0,
        "BEGINNER",
        120,
        "Nắm vững cú pháp cơ bản, rẽ nhánh, vòng lặp và hàm trong Python.",
        "Sinh viên CNTT năm nhất và người mới bắt đầu.",
        "Không yêu cầu kinh nghiệm lập trình trước đó.",
        "Viết được chương trình Python hoàn chỉnh và vượt qua bài kiểm tra 80%.",
    ])

    # 2. BaiHoc
    ws_bh = wb.create_sheet("BaiHoc")
    bh_headers = ["maThamChieuBaiHoc", "thuTu", "tieuDe", "noiDung", "loaiNoiDung"]
    ws_bh.append(bh_headers)
    ws_bh.append([
        "BH01", 1, "Biến, kiểu dữ liệu và nhập xuất cơ bản",
        "## Lý thuyết\nGiới thiệu biến, kiểu int/float/str/bool.\n\n## Thực hành\nViết chương trình tính điểm trung bình.",
        "MIXED",
    ])
    ws_bh.append([
        "BH02", 2, "Cấu trúc điều kiện và vòng lặp",
        "## Lý thuyết\nSử dụng if/elif/else, for và while.\n\n## Thực hành\nLọc danh sách số chẵn.",
        "MIXED",
    ])

    # 3. CauHoi
    ws_ch = wb.create_sheet("CauHoi")
    ch_headers = ["maThamChieuCauHoi", "maThamChieuBaiHoc", "thuTu", "noiDungCauHoi", "loaiCauHoi", "giaiThich"]
    ws_ch.append(ch_headers)
    ws_ch.append([
        "CH01", "BH01", 1,
        "Hàm nào dùng để in kết quả ra màn hình trong Python?",
        "SINGLE_CHOICE",
        "Hàm print() là hàm chuẩn xuất dữ liệu ra stdout trong Python.",
    ])

    # 4. LuaChon
    ws_lc = wb.create_sheet("LuaChon")
    lc_headers = ["maThamChieuCauHoi", "thuTu", "noiDung", "laDapAnDung"]
    ws_lc.append(lc_headers)
    ws_lc.append(["CH01", 1, "print()", "TRUE"])
    ws_lc.append(["CH01", 2, "echo()", "FALSE"])
    ws_lc.append(["CH01", 3, "printf()", "FALSE"])
    ws_lc.append(["CH01", 4, "console.log()", "FALSE"])

    # 5. CongCu
    ws_cc = wb.create_sheet("CongCu")
    cc_headers = ["tenCongCu", "maThamChieuBaiHoc", "phienBanYeuCau", "mucDichSuDung", "mucDoYeuCau", "huongDanRieng", "lenhCaiDat"]
    ws_cc.append(cc_headers)
    ws_cc.append([
        "Python", "", "Python 3.11 trở lên",
        "Chạy mã nguồn Python bài tập thực hành",
        "REQUIRED",
        "Chọn Add Python to PATH khi cài đặt trên Windows.",
        "winget install Python.Python.3.11",
    ])
    ws_cc.append([
        "Visual Studio Code", "BH01", "Bản ổn định mới nhất",
        "Soạn thảo mã nguồn bài học 1",
        "RECOMMENDED",
        "Cài thêm extension Python của Microsoft.",
        "winget install Microsoft.VisualStudioCode",
    ])

    # 6. HuongDan
    ws_hd = wb.create_sheet("HuongDan")
    ws_hd.append(["Mục", "Quy tắc nhập dữ liệu EduSuggest-UTE (.xlsx)"])
    ws_hd.append(["Định dạng tệp", "Chỉ chấp nhận tệp Excel .xlsx (tối đa 5 MB). Không chấp nhận file ZIP, macro .xlsm hoặc nhúng video/PDF."])
    ws_hd.append(["Sheet KhoaHoc", "Bắt buộc có đúng 1 dòng dữ liệu (dòng 2). trinhDo: BEGINNER | INTERMEDIATE | ADVANCED | ALL_LEVELS."])
    ws_hd.append(["Sheet BaiHoc", "Tùy chọn khi tạo nháp. maThamChieuBaiHoc (VD: BH01) dùng để ánh xạ sang CauHoi và CongCu. loaiNoiDung: VIDEO | ARTICLE | MIXED."])
    ws_hd.append(["Sheet CauHoi & LuaChon", "Tùy chọn. Mỗi câu hỏi cần tối thiểu 2 lựa chọn và ít nhất 1 lựa chọn laDapAnDung = TRUE. Đề tạo ra ở trạng thái DRAFT."])
    ws_hd.append(["Sheet CongCu", "Tùy chọn. tenCongCu phải khớp công cụ ACTIVE trong danh mục hệ thống. Để trống maThamChieuBaiHoc để gắn ở cấp khóa học."])
    ws_hd.append(["Sau khi Import", "Khóa học được tạo ở trạng thái DRAFT/HIDDEN. Nhà phát triển khóa học upload riêng video MP4, phụ đề VTT/SRT, ảnh bìa và tài liệu trên màn hình chỉnh sửa."])

    for ws in wb.worksheets:
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
        for col in ws.columns:
            max_len = max((len(str(c.value or "")) for c in col), default=12)
            ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 14), 48)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _inspect_xlsx_security(file_bytes: bytes, filename: str) -> None:
    lower_name = (filename or "").lower().strip()
    if not lower_name.endswith(".xlsx"):
        raise WorkflowConflictError("Chỉ hỗ trợ nhập khóa học bằng tệp Excel .xlsx (không hỗ trợ ZIP, .xlsm hoặc định dạng khác).")
    if not file_bytes or len(file_bytes) < 64:
        raise WorkflowConflictError("Tệp Excel trống hoặc không hợp lệ.")
    if len(file_bytes) > MAX_XLSX_BYTES:
        raise WorkflowConflictError("Dung lượng tệp Excel vượt quá giới hạn tối đa 5 MB.")
    if not file_bytes[:4] == b"PK\x03\x04":
        raise WorkflowConflictError("Định dạng tệp không phải chuẩn Excel .xlsx hợp lệ.")
    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
            names = zf.namelist()
            if "xl/workbook.xml" not in names:
                raise WorkflowConflictError("Tệp không phải workbook Excel .xlsx hợp lệ (thiếu xl/workbook.xml).")
            if any("vbaproject.bin" in n.lower() for n in names):
                raise WorkflowConflictError("Không chấp nhận tệp Excel có chứa macro (vbaProject.bin).")
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                raise WorkflowConflictError("Kích thước giải nén nội bộ của tệp Excel vượt quá giới hạn an toàn (25 MB).")
    except zipfile.BadZipFile as exc:
        raise WorkflowConflictError("Tệp Excel .xlsx bị hỏng cấu trúc.") from exc


def _read_sheet_rows(wb: openpyxl.Workbook, sheet_name: str, errors: list[dict[str, Any]]) -> list[tuple[int, dict[str, str]]]:
    if sheet_name not in wb.sheetnames:
        return []
    ws = wb[sheet_name]
    rows_iter = ws.iter_rows(values_only=True)
    try:
        raw_headers = next(rows_iter)
    except StopIteration:
        return []
    headers = [_cell_str(h) for h in raw_headers]
    result: list[tuple[int, dict[str, str]]] = []
    for row_idx, raw_row in enumerate(rows_iter, start=2):
        if row_idx - 1 > MAX_ROWS_PER_SHEET:
            errors.append({
                "sheet": sheet_name,
                "row": row_idx,
                "column": "*",
                "message": f"Vượt quá giới hạn tối đa {MAX_ROWS_PER_SHEET} dòng trên mỗi sheet.",
            })
            break
        values = [_cell_str(v) for v in raw_row]
        if not any(values):
            continue
        row_dict: dict[str, str] = {}
        for col_i, h in enumerate(headers):
            if not h:
                continue
            val = values[col_i] if col_i < len(values) else ""
            _check_cell_safety(val, sheet_name, row_idx, h, errors)
            row_dict[h] = val
        result.append((row_idx, row_dict))
    return result


def validate_excel_course_workbook(
    db: Session,
    user_id: int,
    file_bytes: bytes,
    filename: str,
    *,
    include_similarity: bool = True,
) -> dict[str, Any]:
    _inspect_xlsx_security(file_bytes, filename)
    errors: list[dict[str, Any]] = []

    try:
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    except Exception as exc:
        raise WorkflowConflictError(f"Không thể đọc tệp Excel .xlsx: {exc}") from exc

    try:
        if len(wb.sheetnames) > MAX_SHEETS:
            errors.append({"sheet": "*", "row": 1, "column": "*", "message": f"Tệp vượt quá giới hạn tối đa {MAX_SHEETS} sheet."})
        if "KhoaHoc" not in wb.sheetnames:
            errors.append({"sheet": "KhoaHoc", "row": 1, "column": "*", "message": "Thiếu sheet bắt buộc 'KhoaHoc'."})

        kh_rows = _read_sheet_rows(wb, "KhoaHoc", errors)
        bh_rows = _read_sheet_rows(wb, "BaiHoc", errors)
        ch_rows = _read_sheet_rows(wb, "CauHoi", errors)
        lc_rows = _read_sheet_rows(wb, "LuaChon", errors)
        cc_rows = _read_sheet_rows(wb, "CongCu", errors)
    finally:
        wb.close()

    # Load DB reference sets
    valid_cat_ids = {
        int(r[0]) for r in db.execute(text('SELECT "maDanhMuc" FROM "DanhMuc"')).fetchall()
    }
    active_tools_map = {
        str(r["tenCongCu"]).strip().lower(): int(r["maCongCu"])
        for r in db.execute(text('SELECT "maCongCu", "tenCongCu" FROM "CongCuHocTap" WHERE "trangThai" = \'ACTIVE\'')).mappings().all()
    }

    # Validate KhoaHoc
    course_preview: dict[str, Any] | None = None
    if len(kh_rows) == 0:
        errors.append({"sheet": "KhoaHoc", "row": 2, "column": "tieuDe", "message": "Sheet KhoaHoc phải có 1 dòng thông tin khóa học."})
    elif len(kh_rows) > 1:
        errors.append({"sheet": "KhoaHoc", "row": kh_rows[1][0], "column": "tieuDe", "message": "Mỗi tệp Excel chỉ được import 1 khóa học (chỉ 1 dòng dữ liệu ở sheet KhoaHoc)."})
    else:
        r_idx, r = kh_rows[0]
        title = r.get("tieuDe", "")
        if len(title) < 3:
            errors.append({"sheet": "KhoaHoc", "row": r_idx, "column": "tieuDe", "message": "Tiêu đề khóa học phải có ít nhất 3 ký tự."})
        cat_raw = r.get("maDanhMuc", "")
        cat_id = None
        try:
            cat_id = int(float(cat_raw)) if cat_raw else None
        except ValueError:
            cat_id = None
        if cat_id is None or cat_id not in valid_cat_ids:
            errors.append({"sheet": "KhoaHoc", "row": r_idx, "column": "maDanhMuc", "message": f"Mã danh mục '{cat_raw}' không tồn tại trong hệ thống."})
        else:
            from service import provider_specialization_service

            prov_row = provider_specialization_service.get_provider_by_user_id(db, user_id)
            if prov_row is None:
                raise WorkflowForbiddenError("Tài khoản chưa có hồ sơ Nhà phát triển khóa học hợp lệ.")
            provider_specialization_service.require_provider_category_authorized(
                db,
                provider_id=int(prov_row.maNhaCungCap),
                category_id=int(cat_id),
            )

        gia_raw = r.get("gia", "0") or "0"
        gia_val = Decimal("0")
        try:
            gia_val = Decimal(gia_raw)
            if gia_val < 0:
                raise InvalidOperation()
        except InvalidOperation:
            errors.append({"sheet": "KhoaHoc", "row": r_idx, "column": "gia", "message": f"Học phí '{gia_raw}' không hợp lệ (phải là số >= 0)."})

        trinh_do = (r.get("trinhDo", "") or "BEGINNER").upper()
        if trinh_do not in VALID_LEVELS:
            errors.append({"sheet": "KhoaHoc", "row": r_idx, "column": "trinhDo", "message": f"Trình độ '{trinh_do}' không hợp lệ (chấp nhận: {', '.join(sorted(VALID_LEVELS))})."})

        tl_raw = r.get("thoiLuong", "60") or "60"
        tl_val = 60
        try:
            tl_val = int(float(tl_raw))
            if tl_val <= 0:
                raise ValueError()
        except ValueError:
            errors.append({"sheet": "KhoaHoc", "row": r_idx, "column": "thoiLuong", "message": f"Thời lượng '{tl_raw}' phải là số nguyên dương (phút)."})

        course_preview = {
            "tieuDe": title,
            "maDanhMuc": cat_id,
            "moTa": r.get("moTa", ""),
            "gia": float(gia_val),
            "trinhDo": trinh_do,
            "thoiLuong": tl_val,
            "mucTieu": r.get("mucTieu", "") or None,
            "doiTuong": r.get("doiTuong", "") or None,
            "kienThucTienQuyet": r.get("kienThucTienQuyet", "") or None,
            "ketQuaDatDuoc": r.get("ketQuaDatDuoc", "") or None,
        }

    # Validate BaiHoc
    lesson_refs: set[str] = set()
    lesson_orders: set[int] = set()
    lessons_preview: list[dict[str, Any]] = []
    for r_idx, r in bh_rows:
        ref = r.get("maThamChieuBaiHoc", "")
        if not ref:
            errors.append({"sheet": "BaiHoc", "row": r_idx, "column": "maThamChieuBaiHoc", "message": "Thiếu mã tham chiếu bài học (VD: BH01)."})
        elif ref in lesson_refs:
            errors.append({"sheet": "BaiHoc", "row": r_idx, "column": "maThamChieuBaiHoc", "message": f"Trùng mã tham chiếu bài học '{ref}'."})
        else:
            lesson_refs.add(ref)

        title = r.get("tieuDe", "")
        if len(title) < 2:
            errors.append({"sheet": "BaiHoc", "row": r_idx, "column": "tieuDe", "message": "Tiêu đề bài học phải có ít nhất 2 ký tự."})

        ord_raw = r.get("thuTu", "")
        ord_val = len(lessons_preview) + 1
        if ord_raw:
            try:
                ord_val = int(float(ord_raw))
                if ord_val <= 0:
                    raise ValueError()
            except ValueError:
                errors.append({"sheet": "BaiHoc", "row": r_idx, "column": "thuTu", "message": f"Thứ tự bài học '{ord_raw}' phải là số nguyên dương."})
        if ord_val in lesson_orders:
            errors.append({"sheet": "BaiHoc", "row": r_idx, "column": "thuTu", "message": f"Trùng thứ tự bài học {ord_val}."})
        lesson_orders.add(ord_val)

        ltype = (r.get("loaiNoiDung", "") or "MIXED").upper()
        if ltype not in VALID_LESSON_TYPES:
            errors.append({"sheet": "BaiHoc", "row": r_idx, "column": "loaiNoiDung", "message": f"Loại nội dung '{ltype}' không hợp lệ (VIDEO | ARTICLE | MIXED)."})

        lessons_preview.append({
            "maThamChieuBaiHoc": ref,
            "thuTu": ord_val,
            "tieuDe": title,
            "noiDung": r.get("noiDung", ""),
            "loaiNoiDung": ltype,
        })

    # Validate CauHoi
    question_refs: set[str] = set()
    questions_preview: list[dict[str, Any]] = []
    for r_idx, r in ch_rows:
        qref = r.get("maThamChieuCauHoi", "")
        lref = r.get("maThamChieuBaiHoc", "")
        if not qref:
            errors.append({"sheet": "CauHoi", "row": r_idx, "column": "maThamChieuCauHoi", "message": "Thiếu mã tham chiếu câu hỏi (VD: CH01)."})
        elif qref in question_refs:
            errors.append({"sheet": "CauHoi", "row": r_idx, "column": "maThamChieuCauHoi", "message": f"Trùng mã tham chiếu câu hỏi '{qref}'."})
        else:
            question_refs.add(qref)

        if not lref or lref not in lesson_refs:
            errors.append({"sheet": "CauHoi", "row": r_idx, "column": "maThamChieuBaiHoc", "message": f"Mã bài học '{lref}' không khớp sheet BaiHoc."})

        qbody = r.get("noiDungCauHoi", "")
        if len(qbody) < 3:
            errors.append({"sheet": "CauHoi", "row": r_idx, "column": "noiDungCauHoi", "message": "Nội dung câu hỏi quá ngắn."})

        qtype = (r.get("loaiCauHoi", "") or "SINGLE_CHOICE").upper()
        if qtype not in VALID_Q_TYPES:
            errors.append({"sheet": "CauHoi", "row": r_idx, "column": "loaiCauHoi", "message": f"Loại câu hỏi '{qtype}' không hợp lệ (SINGLE_CHOICE | MULTIPLE_CHOICE)."})

        ord_raw = r.get("thuTu", "")
        try:
            qord = int(float(ord_raw)) if ord_raw else len(questions_preview) + 1
            if qord <= 0:
                raise ValueError()
        except ValueError:
            qord = 1
            errors.append({"sheet": "CauHoi", "row": r_idx, "column": "thuTu", "message": f"Thứ tự câu hỏi '{ord_raw}' không hợp lệ."})

        questions_preview.append({
            "maThamChieuCauHoi": qref,
            "maThamChieuBaiHoc": lref,
            "thuTu": qord,
            "noiDungCauHoi": qbody,
            "loaiCauHoi": qtype,
            "giaiThich": r.get("giaiThich", "") or None,
            "luaChons": [],
        })

    q_by_ref = {q["maThamChieuCauHoi"]: q for q in questions_preview if q["maThamChieuCauHoi"]}

    # Validate LuaChon
    for r_idx, r in lc_rows:
        qref = r.get("maThamChieuCauHoi", "")
        if not qref or qref not in q_by_ref:
            errors.append({"sheet": "LuaChon", "row": r_idx, "column": "maThamChieuCauHoi", "message": f"Mã câu hỏi '{qref}' không khớp sheet CauHoi."})
            continue
        body = r.get("noiDung", "")
        if not body:
            errors.append({"sheet": "LuaChon", "row": r_idx, "column": "noiDung", "message": "Nội dung lựa chọn không được để trống."})
        is_correct = _parse_bool(r.get("laDapAnDung", "FALSE"))
        if is_correct is None:
            errors.append({"sheet": "LuaChon", "row": r_idx, "column": "laDapAnDung", "message": "Giá trị laDapAnDung phải là TRUE hoặc FALSE."})
            is_correct = False
        ord_raw = r.get("thuTu", "")
        try:
            oord = int(float(ord_raw)) if ord_raw else len(q_by_ref[qref]["luaChons"]) + 1
        except ValueError:
            oord = 1
            errors.append({"sheet": "LuaChon", "row": r_idx, "column": "thuTu", "message": f"Thứ tự lựa chọn '{ord_raw}' không hợp lệ."})

        q_by_ref[qref]["luaChons"].append({
            "thuTu": oord,
            "noiDung": body,
            "laDapAnDung": is_correct,
        })

    for q in questions_preview:
        if len(q["luaChons"]) < 2:
            errors.append({
                "sheet": "LuaChon",
                "row": 2,
                "column": "maThamChieuCauHoi",
                "message": f"Câu hỏi '{q['maThamChieuCauHoi']}' phải có ít nhất 2 lựa chọn.",
            })
        elif not any(o["laDapAnDung"] for o in q["luaChons"]):
            errors.append({
                "sheet": "LuaChon",
                "row": 2,
                "column": "laDapAnDung",
                "message": f"Câu hỏi '{q['maThamChieuCauHoi']}' phải có ít nhất 1 đáp án đúng (TRUE).",
            })

    # Validate CongCu
    tools_preview: list[dict[str, Any]] = []
    seen_tool_targets: set[tuple[str, str]] = set()
    for r_idx, r in cc_rows:
        tname = r.get("tenCongCu", "")
        tid = active_tools_map.get(tname.lower())
        if not tname or tid is None:
            errors.append({"sheet": "CongCu", "row": r_idx, "column": "tenCongCu", "message": f"Công cụ '{tname}' không tồn tại hoặc đã ngừng sử dụng trong danh mục dùng chung."})
            continue
        lref = r.get("maThamChieuBaiHoc", "")
        if lref and lref not in lesson_refs:
            errors.append({"sheet": "CongCu", "row": r_idx, "column": "maThamChieuBaiHoc", "message": f"Mã bài học '{lref}' không khớp sheet BaiHoc."})
        req_lvl = (r.get("mucDoYeuCau", "") or "REQUIRED").upper()
        if req_lvl not in VALID_TOOL_LEVELS:
            errors.append({"sheet": "CongCu", "row": r_idx, "column": "mucDoYeuCau", "message": f"Mức độ yêu cầu '{req_lvl}' phải là REQUIRED hoặc RECOMMENDED."})
        key = (lref or "__COURSE__", tname.lower())
        if key in seen_tool_targets:
            errors.append({"sheet": "CongCu", "row": r_idx, "column": "tenCongCu", "message": f"Công cụ '{tname}' bị gắn trùng trên cùng mục tiêu."})
        seen_tool_targets.add(key)

        tools_preview.append({
            "maCongCu": tid,
            "tenCongCu": tname,
            "maThamChieuBaiHoc": lref or None,
            "phienBanYeuCau": r.get("phienBanYeuCau", "") or None,
            "mucDichSuDung": r.get("mucDichSuDung", "") or None,
            "mucDoYeuCau": req_lvl,
            "huongDanRieng": r.get("huongDanRieng", "") or None,
            "lenhCaiDat": r.get("lenhCaiDat", "") or None,
        })

    idem_key = hashlib.sha256(f"{user_id}:".encode() + file_bytes).hexdigest()[:32]

    similarity_result: dict[str, Any] | None = None
    if include_similarity and len(errors) == 0 and course_preview is not None:
        from service import course_similarity_service

        similarity_result = course_similarity_service.evaluate_course_similarity(
            db,
            viewer_role="PROVIDER",
            viewer_user_id=user_id,
            title=course_preview["tieuDe"],
            description=course_preview["moTa"],
            objectives=course_preview["mucTieu"],
            prerequisites=course_preview["kienThucTienQuyet"],
            outcomes=course_preview["ketQuaDatDuoc"],
            lessons=[
                {"tieuDe": l["tieuDe"], "noiDung": l["noiDung"]}
                for l in lessons_preview
            ],
            top_k=5,
        )

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "idempotencyKey": idem_key,
        "similarity": similarity_result,
        "preview": {
            "khoaHoc": course_preview,
            "soBaiHoc": len(lessons_preview),
            "soCauHoi": len(questions_preview),
            "soCongCu": len(tools_preview),
            "baiHocs": lessons_preview,
            "cauHois": questions_preview,
            "congCus": tools_preview,
        },
    }


def commit_excel_course_import(
    db: Session,
    user_id: int,
    file_bytes: bytes,
    filename: str,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    validated = validate_excel_course_workbook(
        db, user_id, file_bytes, filename, include_similarity=False
    )
    if not validated["valid"]:
        raise WorkflowConflictError(
            f"Tệp Excel còn {len(validated['errors'])} lỗi dữ liệu. Vui lòng kiểm tra và sửa trước khi xác nhận import."
        )

    eff_key = (idempotency_key or validated["idempotencyKey"]).strip()[:64]
    cache_key = (user_id, eff_key)
    with _IDEMPOTENCY_LOCK:
        cached = _RECENT_IMPORTS.get(cache_key)
        if cached and (_now() - cached["createdAt"]) < timedelta(minutes=15):
            # Confirm course still exists in DB
            exists = db.execute(
                text('SELECT "maKhoaHoc" FROM "KhoaHoc" WHERE "maKhoaHoc" = :cid'),
                {"cid": cached["maKhoaHoc"]},
            ).scalar()
            if exists:
                return {**cached["response"], "idempotentReplay": True}

    provider = db.execute(
        text('SELECT "maNhaCungCap" FROM "NhaCungCapKhoaHoc" WHERE "maNguoiDung" = :uid FOR UPDATE'),
        {"uid": user_id},
    ).mappings().first()
    if not provider:
        raise WorkflowForbiddenError("Tài khoản chưa có hồ sơ Nhà phát triển khóa học hợp lệ.")
    provider_id = int(provider["maNhaCungCap"])

    preview = validated["preview"]
    kh = preview["khoaHoc"]
    from service import provider_specialization_service

    provider_specialization_service.require_provider_category_authorized(
        db,
        provider_id=provider_id,
        category_id=int(kh["maDanhMuc"]),
        lock_provider=True,
    )
    now = _now()

    try:
        # 1. Insert DRAFT/HIDDEN course
        course_id = int(
            db.execute(
                text("""
                    INSERT INTO "KhoaHoc" (
                        "maNhaCungCap", "maDanhMuc", "tieuDe", "moTa", "gia", "trinhDo", "thoiLuong",
                        "trangThaiDuyet", "trangThaiHienThi", "ngayTao", "ngayCapNhat",
                        "mucTieu", "doiTuong", "kienThucTienQuyet", "ketQuaDatDuoc"
                    )
                    VALUES (
                        :pid, :cat, :title, :desc, :gia, :lvl, :dur,
                        'DRAFT', 'HIDDEN', :now, :now,
                        :mt, :dt, :kt, :kq
                    )
                    RETURNING "maKhoaHoc"
                """),
                {
                    "pid": provider_id,
                    "cat": kh["maDanhMuc"],
                    "title": kh["tieuDe"],
                    "desc": kh["moTa"],
                    "gia": Decimal(str(kh["gia"])),
                    "lvl": kh["trinhDo"],
                    "dur": kh["thoiLuong"],
                    "now": now,
                    "mt": kh["mucTieu"],
                    "dt": kh["doiTuong"],
                    "kt": kh["kienThucTienQuyet"],
                    "kq": kh["ketQuaDatDuoc"],
                },
            ).scalar_one()
        )

        # 2. Insert Lessons
        lesson_id_by_ref: dict[str, int] = {}
        for l in sorted(preview["baiHocs"], key=lambda x: x["thuTu"]):
            lid = int(
                db.execute(
                    text("""
                        INSERT INTO "BaiHoc" ("maKhoaHoc", "tieuDe", "noiDung", "thuTu", "loaiNoiDung", "yeuCauKiemTra")
                        VALUES (:cid, :title, :body, :ord, :ltype, true)
                        RETURNING "maBaiHoc"
                    """),
                    {
                        "cid": course_id,
                        "title": l["tieuDe"],
                        "body": l["noiDung"],
                        "ord": l["thuTu"],
                        "ltype": l["loaiNoiDung"],
                    },
                ).scalar_one()
            )
            lesson_id_by_ref[l["maThamChieuBaiHoc"]] = lid

        # 3. Group Questions by Lesson -> Insert DRAFT M2 Quiz per lesson that has questions
        qs_by_lesson_ref: dict[str, list[dict[str, Any]]] = {}
        for q in preview["cauHois"]:
            qs_by_lesson_ref.setdefault(q["maThamChieuBaiHoc"], []).append(q)

        quizzes_created = 0
        questions_created = 0
        for lref, qlist in qs_by_lesson_ref.items():
            lid = lesson_id_by_ref[lref]
            quiz_id = int(
                db.execute(
                    text("""
                        INSERT INTO "BaiKiemTra" ("maBaiHoc", "phienBan", "tieuDe", "moTa", "diemDatPhanTram", "trangThai", "ngayTao", "ngayCapNhat")
                        VALUES (:lid, 1, :title, :desc, 80, 'DRAFT', :now, :now)
                        RETURNING "maBaiKiemTra"
                    """),
                    {
                        "lid": lid,
                        "title": f"Bài kiểm tra kiến thức ({lref})",
                        "desc": "Đề kiểm tra được nhập từ tệp Excel (trạng thái bản nháp DRAFT).",
                        "now": now,
                    },
                ).scalar_one()
            )
            quizzes_created += 1
            for q in sorted(qlist, key=lambda x: x["thuTu"]):
                qid = int(
                    db.execute(
                        text("""
                            INSERT INTO "CauHoiKiemTra" ("maBaiKiemTra", "thuTu", "loaiCauHoi", "noiDungCauHoi", "giaiThich")
                            VALUES (:quiz, :ord, :qtype, :body, :exp)
                            RETURNING "maCauHoi"
                        """),
                        {
                            "quiz": quiz_id,
                            "ord": q["thuTu"],
                            "qtype": q["loaiCauHoi"],
                            "body": q["noiDungCauHoi"],
                            "exp": q["giaiThich"],
                        },
                    ).scalar_one()
                )
                questions_created += 1
                for o in sorted(q["luaChons"], key=lambda x: x["thuTu"]):
                    db.execute(
                        text("""
                            INSERT INTO "LuaChonCauHoi" ("maCauHoi", "thuTu", "noiDung", "laDapAnDung")
                            VALUES (:qid, :ord, :body, :correct)
                        """),
                        {"qid": qid, "ord": o["thuTu"], "body": o["noiDung"], "correct": o["laDapAnDung"]},
                    )

        # 4. Insert Learning Tool links
        tools_linked = 0
        for idx, t in enumerate(preview["congCus"], start=1):
            lref = t["maThamChieuBaiHoc"]
            target_cid = None if lref else course_id
            target_lid = lesson_id_by_ref[lref] if lref else None
            db.execute(
                text("""
                    INSERT INTO "LienKetCongCuHocTap"
                        ("maCongCu", "maKhoaHoc", "maBaiHoc", "phienBanYeuCau", "mucDichSuDung", "mucDoYeuCau", "huongDanRieng", "lenhCaiDat", "thuTu", "ngayTao", "ngayCapNhat")
                    VALUES (:tid, :cid, :lid, :ver, :pur, :req, :guide, :cmd, :ord, :now, :now)
                """),
                {
                    "tid": t["maCongCu"],
                    "cid": target_cid,
                    "lid": target_lid,
                    "ver": t["phienBanYeuCau"],
                    "pur": t["mucDichSuDung"],
                    "req": t["mucDoYeuCau"],
                    "guide": t["huongDanRieng"],
                    "cmd": t["lenhCaiDat"],
                    "ord": idx,
                    "now": now,
                },
            )
            tools_linked += 1

        db.commit()
    except Exception:
        db.rollback()
        raise

    try:
        from service import course_similarity_service

        course_similarity_service.invalidate_similarity_cache(provider_id=provider_id)
    except Exception:
        pass

    response_payload = {
        "maKhoaHoc": course_id,
        "tieuDe": kh["tieuDe"],
        "trangThaiDuyet": "DRAFT",
        "trangThaiHienThi": "HIDDEN",
        "soBaiHoc": len(lesson_id_by_ref),
        "soBaiKiemTra": quizzes_created,
        "soCauHoi": questions_created,
        "soCongCu": tools_linked,
        "idempotentReplay": False,
    }
    with _IDEMPOTENCY_LOCK:
        _RECENT_IMPORTS[cache_key] = {"maKhoaHoc": course_id, "createdAt": _now(), "response": response_payload}
    return response_payload
