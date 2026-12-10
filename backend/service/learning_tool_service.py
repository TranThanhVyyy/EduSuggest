"""GĐ7.3 Learning Tools service (CongCuHocTap & LienKetCongCuHocTap)."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import text
from sqlalchemy.orm import Session

from service import workflow_service
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
)


def _now() -> datetime:
    return datetime.utcnow()


def _validate_http_url(url: str | None, field_label: str) -> str | None:
    if url is None:
        return None
    cleaned = url.strip()
    if not cleaned:
        return None
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise WorkflowConflictError(f"{field_label} phải là đường dẫn http:// hoặc https:// hợp lệ.")
    if re.search(r"[\r\n<>]", cleaned):
        raise WorkflowConflictError(f"{field_label} chứa ký tự không an toàn.")
    return cleaned


def _serialize_tool(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "maCongCu": int(row["maCongCu"]),
        "tenCongCu": row["tenCongCu"],
        "moTa": row.get("moTa"),
        "trangChuChinhThuc": row.get("trangChuChinhThuc"),
        "duongDanTaiXuong": row.get("duongDanTaiXuong"),
        "huongDanCaiDatChung": row.get("huongDanCaiDatChung"),
        "trangThai": row["trangThai"],
        "soLienKet": int(row.get("soLienKet") or 0),
        "ngayTao": row["ngayTao"].isoformat() if row.get("ngayTao") else None,
        "ngayCapNhat": row["ngayCapNhat"].isoformat() if row.get("ngayCapNhat") else None,
    }


def _serialize_link(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "maLienKet": int(row["maLienKet"]),
        "maCongCu": int(row["maCongCu"]),
        "tenCongCu": row["tenCongCu"],
        "moTaCongCu": row.get("moTaCongCu"),
        "trangChuChinhThuc": row.get("trangChuChinhThuc"),
        "duongDanTaiXuong": row.get("duongDanTaiXuong"),
        "huongDanCaiDatChung": row.get("huongDanCaiDatChung"),
        "trangThaiCongCu": row.get("trangThaiCongCu"),
        "maKhoaHoc": int(row["maKhoaHoc"]) if row.get("maKhoaHoc") is not None else None,
        "maBaiHoc": int(row["maBaiHoc"]) if row.get("maBaiHoc") is not None else None,
        "tieuDeBaiHoc": row.get("tieuDeBaiHoc"),
        "phienBanYeuCau": row.get("phienBanYeuCau"),
        "mucDichSuDung": row.get("mucDichSuDung"),
        "mucDoYeuCau": row["mucDoYeuCau"],
        "huongDanRieng": row.get("huongDanRieng"),
        "lenhCaiDat": row.get("lenhCaiDat"),
        "thuTu": int(row.get("thuTu") or 1),
    }


# ---------------- Admin Shared Catalog ----------------

def list_tools(db: Session, *, active_only: bool = False, q: str | None = None) -> list[dict[str, Any]]:
    where_clauses = []
    params: dict[str, Any] = {}
    if active_only:
        where_clauses.append('c."trangThai" = \'ACTIVE\'')
    if q and q.strip():
        where_clauses.append('(c."tenCongCu" ILIKE :q OR COALESCE(c."moTa", \'\') ILIKE :q)')
        params["q"] = f"%{q.strip()}%"
    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    rows = db.execute(
        text(f"""
            SELECT c.*,
                   (SELECT COUNT(*) FROM "LienKetCongCuHocTap" l WHERE l."maCongCu" = c."maCongCu") AS "soLienKet"
            FROM "CongCuHocTap" c
            {where_sql}
            ORDER BY c."trangThai" ASC, c."tenCongCu" ASC
        """),
        params,
    ).mappings().all()
    return [_serialize_tool(dict(r)) for r in rows]


def create_tool(
    db: Session,
    *,
    ten_cong_cu: str,
    mo_ta: str | None,
    trang_chu: str | None,
    duong_dan_tai: str | None,
    huong_dan_chung: str | None,
) -> dict[str, Any]:
    name = ten_cong_cu.strip()
    if len(name) < 2:
        raise WorkflowConflictError("Tên công cụ phải có ít nhất 2 ký tự.")
    dup = db.execute(
        text('SELECT 1 FROM "CongCuHocTap" WHERE LOWER("tenCongCu") = LOWER(:n)'),
        {"n": name},
    ).scalar()
    if dup:
        raise WorkflowConflictError(f"Công cụ '{name}' đã tồn tại trong danh mục dùng chung.")
    home = _validate_http_url(trang_chu, "Trang chủ chính thức")
    dl = _validate_http_url(duong_dan_tai, "Đường dẫn tải xuống")
    now = _now()
    row = db.execute(
        text("""
            INSERT INTO "CongCuHocTap"
                ("tenCongCu", "moTa", "trangChuChinhThuc", "duongDanTaiXuong", "huongDanCaiDatChung", "trangThai", "ngayTao", "ngayCapNhat")
            VALUES (:n, :mt, :h, :dl, :hd, 'ACTIVE', :now, :now)
            RETURNING *, 0 AS "soLienKet"
        """),
        {"n": name, "mt": (mo_ta or "").strip() or None, "h": home, "dl": dl, "hd": (huong_dan_chung or "").strip() or None, "now": now},
    ).mappings().first()
    db.commit()
    return _serialize_tool(dict(row))


def update_tool(
    db: Session,
    tool_id: int,
    *,
    ten_cong_cu: str,
    mo_ta: str | None,
    trang_chu: str | None,
    duong_dan_tai: str | None,
    huong_dan_chung: str | None,
) -> dict[str, Any]:
    existing = db.execute(
        text('SELECT "maCongCu" FROM "CongCuHocTap" WHERE "maCongCu" = :id'),
        {"id": tool_id},
    ).scalar()
    if not existing:
        raise WorkflowNotFoundError("Không tìm thấy công cụ học tập.")
    name = ten_cong_cu.strip()
    if len(name) < 2:
        raise WorkflowConflictError("Tên công cụ phải có ít nhất 2 ký tự.")
    dup = db.execute(
        text('SELECT 1 FROM "CongCuHocTap" WHERE LOWER("tenCongCu") = LOWER(:n) AND "maCongCu" <> :id'),
        {"n": name, "id": tool_id},
    ).scalar()
    if dup:
        raise WorkflowConflictError(f"Tên công cụ '{name}' đã tồn tại.")
    home = _validate_http_url(trang_chu, "Trang chủ chính thức")
    dl = _validate_http_url(duong_dan_tai, "Đường dẫn tải xuống")
    row = db.execute(
        text("""
            UPDATE "CongCuHocTap"
            SET "tenCongCu" = :n,
                "moTa" = :mt,
                "trangChuChinhThuc" = :h,
                "duongDanTaiXuong" = :dl,
                "huongDanCaiDatChung" = :hd,
                "ngayCapNhat" = :now
            WHERE "maCongCu" = :id
            RETURNING *, (SELECT COUNT(*) FROM "LienKetCongCuHocTap" l WHERE l."maCongCu" = "CongCuHocTap"."maCongCu") AS "soLienKet"
        """),
        {"id": tool_id, "n": name, "mt": (mo_ta or "").strip() or None, "h": home, "dl": dl, "hd": (huong_dan_chung or "").strip() or None, "now": _now()},
    ).mappings().first()
    db.commit()
    return _serialize_tool(dict(row))


def set_tool_status(db: Session, tool_id: int, status_val: str) -> dict[str, Any]:
    if status_val not in ("ACTIVE", "INACTIVE"):
        raise WorkflowConflictError("Trạng thái công cụ chỉ chấp nhận ACTIVE hoặc INACTIVE.")
    row = db.execute(
        text("""
            UPDATE "CongCuHocTap"
            SET "trangThai" = :st, "ngayCapNhat" = :now
            WHERE "maCongCu" = :id
            RETURNING *, (SELECT COUNT(*) FROM "LienKetCongCuHocTap" l WHERE l."maCongCu" = "CongCuHocTap"."maCongCu") AS "soLienKet"
        """),
        {"id": tool_id, "st": status_val, "now": _now()},
    ).mappings().first()
    if not row:
        raise WorkflowNotFoundError("Không tìm thấy công cụ học tập.")
    db.commit()
    return _serialize_tool(dict(row))


def delete_tool(db: Session, tool_id: int) -> None:
    existing = db.execute(
        text('SELECT "maCongCu" FROM "CongCuHocTap" WHERE "maCongCu" = :id'),
        {"id": tool_id},
    ).scalar()
    if not existing:
        raise WorkflowNotFoundError("Không tìm thấy công cụ học tập.")
    dep_cnt = int(
        db.execute(
            text('SELECT COUNT(*) FROM "LienKetCongCuHocTap" WHERE "maCongCu" = :id'),
            {"id": tool_id},
        ).scalar_one()
    )
    if dep_cnt > 0:
        raise WorkflowConflictError(
            f"Không thể xóa công cụ đang được liên kết với {dep_cnt} khóa học/bài học. Hãy chuyển sang trạng thái INACTIVE."
        )
    db.execute(text('DELETE FROM "CongCuHocTap" WHERE "maCongCu" = :id'), {"id": tool_id})
    db.commit()


# ---------------- Course / Lesson Tool Links ----------------

def list_course_tools(db: Session, course_id: int, *, include_inactive: bool = False) -> list[dict[str, Any]]:
    status_filter = "" if include_inactive else "AND c.\"trangThai\" = 'ACTIVE'"
    rows = db.execute(
        text(f"""
            SELECT l.*,
                   c."tenCongCu",
                   c."moTa" AS "moTaCongCu",
                   c."trangChuChinhThuc",
                   c."duongDanTaiXuong",
                   c."huongDanCaiDatChung",
                   c."trangThai" AS "trangThaiCongCu",
                   b."tieuDe" AS "tieuDeBaiHoc"
            FROM "LienKetCongCuHocTap" l
            JOIN "CongCuHocTap" c ON c."maCongCu" = l."maCongCu"
            LEFT JOIN "BaiHoc" b ON b."maBaiHoc" = l."maBaiHoc"
            WHERE (l."maKhoaHoc" = :cid OR b."maKhoaHoc" = :cid)
            {status_filter}
            ORDER BY
                CASE WHEN l."maKhoaHoc" IS NOT NULL THEN 0 ELSE 1 END,
                COALESCE(b."thuTu", 0),
                CASE WHEN l."mucDoYeuCau" = 'REQUIRED' THEN 0 ELSE 1 END,
                l."thuTu" ASC,
                l."maLienKet" ASC
        """),
        {"cid": course_id},
    ).mappings().all()
    return [_serialize_link(dict(r)) for r in rows]


def get_public_course_tools(db: Session, course_id: int) -> list[dict[str, Any]]:
    course = workflow_service.get_user_course(db, course_id)
    if course is None:
        raise WorkflowNotFoundError("Không tìm thấy khóa học công khai.")
    return list_course_tools(db, course_id, include_inactive=False)


def get_provider_course_tools(db: Session, user_id: int, course_id: int) -> list[dict[str, Any]]:
    workflow_service.get_provider_course(db, user_id, course_id)
    return list_course_tools(db, course_id, include_inactive=True)


def attach_provider_course_tool(
    db: Session,
    user_id: int,
    course_id: int,
    *,
    ma_cong_cu: int,
    ma_bai_hoc: int | None,
    phien_ban_yeu_cau: str | None,
    muc_dich_su_dung: str | None,
    muc_do_yeu_cau: str,
    huong_dan_rieng: str | None,
    lenh_cai_dat: str | None,
    thu_tu: int = 1,
) -> dict[str, Any]:
    course = workflow_service.get_provider_course(db, user_id, course_id)
    if muc_do_yeu_cau not in ("REQUIRED", "RECOMMENDED"):
        raise WorkflowConflictError("Mức độ yêu cầu phải là REQUIRED hoặc RECOMMENDED.")
    tool = db.execute(
        text('SELECT "maCongCu", "trangThai" FROM "CongCuHocTap" WHERE "maCongCu" = :tid'),
        {"tid": ma_cong_cu},
    ).mappings().first()
    if not tool or tool["trangThai"] != "ACTIVE":
        raise WorkflowConflictError("Công cụ không tồn tại hoặc đã ngừng sử dụng.")

    target_course_id: int | None = course_id
    target_lesson_id: int | None = None
    if ma_bai_hoc is not None:
        lesson = next((l for l in course.baiHocs if l.maBaiHoc == ma_bai_hoc), None)
        if lesson is None:
            raise WorkflowNotFoundError("Bài học không thuộc khóa học này.")
        target_course_id = None
        target_lesson_id = ma_bai_hoc

    if target_course_id is not None:
        dup = db.execute(
            text('SELECT 1 FROM "LienKetCongCuHocTap" WHERE "maKhoaHoc" = :cid AND "maCongCu" = :tid'),
            {"cid": target_course_id, "tid": ma_cong_cu},
        ).scalar()
    else:
        dup = db.execute(
            text('SELECT 1 FROM "LienKetCongCuHocTap" WHERE "maBaiHoc" = :lid AND "maCongCu" = :tid'),
            {"lid": target_lesson_id, "tid": ma_cong_cu},
        ).scalar()
    if dup:
        raise WorkflowConflictError("Công cụ này đã được gắn vào mục tiêu đã chọn.")

    link_id = db.execute(
        text("""
            INSERT INTO "LienKetCongCuHocTap"
                ("maCongCu", "maKhoaHoc", "maBaiHoc", "phienBanYeuCau", "mucDichSuDung", "mucDoYeuCau", "huongDanRieng", "lenhCaiDat", "thuTu", "ngayTao", "ngayCapNhat")
            VALUES (:tid, :cid, :lid, :ver, :pur, :req, :guide, :cmd, :ord, :now, :now)
            RETURNING "maLienKet"
        """),
        {
            "tid": ma_cong_cu,
            "cid": target_course_id,
            "lid": target_lesson_id,
            "ver": (phien_ban_yeu_cau or "").strip() or None,
            "pur": (muc_dich_su_dung or "").strip() or None,
            "req": muc_do_yeu_cau,
            "guide": (huong_dan_rieng or "").strip() or None,
            "cmd": (lenh_cai_dat or "").strip() or None,
            "ord": max(1, int(thu_tu)),
            "now": _now(),
        },
    ).scalar_one()
    db.commit()
    links = list_course_tools(db, course_id, include_inactive=True)
    return next(item for item in links if item["maLienKet"] == int(link_id))


def delete_provider_course_tool(db: Session, user_id: int, course_id: int, link_id: int) -> None:
    workflow_service.get_provider_course(db, user_id, course_id)
    row = db.execute(
        text("""
            SELECT l."maLienKet"
            FROM "LienKetCongCuHocTap" l
            LEFT JOIN "BaiHoc" b ON b."maBaiHoc" = l."maBaiHoc"
            WHERE l."maLienKet" = :lid AND (l."maKhoaHoc" = :cid OR b."maKhoaHoc" = :cid)
        """),
        {"lid": link_id, "cid": course_id},
    ).scalar()
    if not row:
        raise WorkflowNotFoundError("Không tìm thấy liên kết công cụ trong khóa học của bạn.")
    db.execute(text('DELETE FROM "LienKetCongCuHocTap" WHERE "maLienKet" = :lid'), {"lid": link_id})
    db.commit()
