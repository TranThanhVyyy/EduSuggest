"""M2 Quiz Assessment Service — Backend grading, anti-leak, immutable versioning, and completion gating."""
from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from service import workflow_service
from service.workflow_service import (
    WorkflowConflictError,
    WorkflowForbiddenError,
    WorkflowNotFoundError,
    _recalculate_enrollment_progress,
    get_enrolled_learning_course,
)


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def get_active_lesson_quiz_for_learner(
    db: Session, user_id: int, course_id: int, lesson_id: int
) -> dict[str, Any]:
    """Return active APPROVED_ACTIVE quiz for learner WITHOUT laDapAnDung (strict anti-leak)."""
    course, _ = get_enrolled_learning_course(db, user_id, course_id)
    lesson = next((l for l in course.baiHocs if l.maBaiHoc == lesson_id), None)
    if lesson is None:
        raise WorkflowNotFoundError("Không tìm thấy bài học trong khóa học này.")

    quiz = db.execute(
        text("""
            SELECT "maBaiKiemTra", "phienBan", "tieuDe", "moTa", "diemDatPhanTram", "soLanLamToiDa", "trangThai"
            FROM "BaiKiemTra"
            WHERE "maBaiHoc" = :lid AND "trangThai" = 'APPROVED_ACTIVE'
            ORDER BY "phienBan" DESC
            LIMIT 1
        """),
        {"lid": lesson_id},
    ).mappings().first()

    if quiz is None:
        return {
            "hasQuiz": False,
            "yeuCauKiemTra": bool(getattr(lesson, "yeuCauKiemTra", False)),
            "quiz": None,
            "attempts": [],
            "passed": False,
        }

    q_rows = db.execute(
        text("""
            SELECT "maCauHoi", "thuTu", "noiDungCauHoi", "loaiCauHoi"
            FROM "CauHoiKiemTra"
            WHERE "maBaiKiemTra" = :qid
            ORDER BY "thuTu" ASC, "maCauHoi" ASC
        """),
        {"qid": quiz["maBaiKiemTra"]},
    ).mappings().all()

    opt_rows = db.execute(
        text("""
            SELECT lc."maLuaChon", lc."maCauHoi", lc."thuTu", lc."noiDung"
            FROM "LuaChonCauHoi" lc
            JOIN "CauHoiKiemTra" ch ON ch."maCauHoi" = lc."maCauHoi"
            WHERE ch."maBaiKiemTra" = :qid
            ORDER BY lc."thuTu" ASC, lc."maLuaChon" ASC
        """),
        {"qid": quiz["maBaiKiemTra"]},
    ).mappings().all()

    opts_by_q: dict[int, list[dict[str, Any]]] = {}
    for o in opt_rows:
        opts_by_q.setdefault(int(o["maCauHoi"]), []).append(
            {"maLuaChon": int(o["maLuaChon"]), "thuTu": int(o["thuTu"]), "noiDung": o["noiDung"]}
        )

    attempts = db.execute(
        text("""
            SELECT "maLanLam", "tongCauHoi", "soCauDung", "diemPhanTram", "datYeuCau", "thoiDiemNop"
            FROM "LanLamBaiKiemTra"
            WHERE "maNguoiDung" = :uid AND "maBaiKiemTra" = :qid
            ORDER BY "maLanLam" DESC
            LIMIT 20
        """),
        {"uid": user_id, "qid": quiz["maBaiKiemTra"]},
    ).mappings().all()

    passed = any(bool(a["datYeuCau"]) for a in attempts)
    return {
        "hasQuiz": True,
        "yeuCauKiemTra": bool(getattr(lesson, "yeuCauKiemTra", False)),
        "passed": passed,
        "quiz": {
            "maBaiKiemTra": int(quiz["maBaiKiemTra"]),
            "phienBan": int(quiz["phienBan"]),
            "tieuDe": quiz["tieuDe"],
            "moTa": quiz["moTa"],
            "diemDatPhanTram": float(quiz["diemDatPhanTram"]),
            "soLanLamToiDa": quiz["soLanLamToiDa"],
            "cauHois": [
                {
                    "maCauHoi": int(q["maCauHoi"]),
                    "thuTu": int(q["thuTu"]),
                    "noiDungCauHoi": q["noiDungCauHoi"],
                    "loaiCauHoi": q["loaiCauHoi"],
                    "luaChons": opts_by_q.get(int(q["maCauHoi"]), []),
                }
                for q in q_rows
            ],
        },
        "attempts": [
            {
                "maLanLam": int(a["maLanLam"]),
                "tongCauHoi": int(a["tongCauHoi"]),
                "soCauDung": int(a["soCauDung"]),
                "diemPhanTram": float(a["diemPhanTram"]),
                "datYeuCau": bool(a["datYeuCau"]),
                "thoiDiemNop": a["thoiDiemNop"].isoformat() if a["thoiDiemNop"] else None,
            }
            for a in attempts
        ],
    }


def submit_lesson_quiz(
    db: Session,
    user_id: int,
    course_id: int,
    lesson_id: int,
    answers: list[dict[str, Any]],
) -> dict[str, Any]:
    """Grade learner quiz strictly on Backend, persist attempt, and gate lesson completion."""
    course, enrollment = get_enrolled_learning_course(
        db, user_id, course_id, for_update=True
    )
    lesson = next((l for l in course.baiHocs if l.maBaiHoc == lesson_id), None)
    if lesson is None:
        raise WorkflowNotFoundError("Không tìm thấy bài học trong khóa học này.")

    quiz = db.execute(
        text("""
            SELECT "maBaiKiemTra", "diemDatPhanTram", "soLanLamToiDa"
            FROM "BaiKiemTra"
            WHERE "maBaiHoc" = :lid AND "trangThai" = 'APPROVED_ACTIVE'
            ORDER BY "phienBan" DESC
            LIMIT 1
        """),
        {"lid": lesson_id},
    ).mappings().first()
    if quiz is None:
        raise WorkflowNotFoundError("Bài học chưa có bài kiểm tra đang hoạt động.")

    qid = int(quiz["maBaiKiemTra"])
    pass_threshold = float(quiz["diemDatPhanTram"])
    max_attempts = quiz["soLanLamToiDa"]
    if max_attempts is not None:
        used = int(
            db.execute(
                text('SELECT count(*) FROM "LanLamBaiKiemTra" WHERE "maNguoiDung" = :uid AND "maBaiKiemTra" = :qid'),
                {"uid": user_id, "qid": qid},
            ).scalar_one()
        )
        if used >= int(max_attempts):
            raise WorkflowForbiddenError("Bạn đã vượt quá số lần làm bài tối đa cho bài kiểm tra này.")

    q_rows = db.execute(
        text('SELECT "maCauHoi", "giaiThich" FROM "CauHoiKiemTra" WHERE "maBaiKiemTra" = :qid ORDER BY "thuTu" ASC'),
        {"qid": qid},
    ).mappings().all()
    if not q_rows:
        raise WorkflowConflictError("Bài kiểm tra chưa có câu hỏi hợp lệ.")

    correct_rows = db.execute(
        text("""
            SELECT lc."maCauHoi", lc."maLuaChon", lc."laDapAnDung"
            FROM "LuaChonCauHoi" lc
            JOIN "CauHoiKiemTra" ch ON ch."maCauHoi" = lc."maCauHoi"
            WHERE ch."maBaiKiemTra" = :qid
        """),
        {"qid": qid},
    ).mappings().all()

    valid_opts_by_q: dict[int, set[int]] = {}
    correct_opts_by_q: dict[int, set[int]] = {}
    for r in correct_rows:
        q_id = int(r["maCauHoi"])
        o_id = int(r["maLuaChon"])
        valid_opts_by_q.setdefault(q_id, set()).add(o_id)
        if bool(r["laDapAnDung"]):
            correct_opts_by_q.setdefault(q_id, set()).add(o_id)

    ans_map: dict[int, list[int]] = {}
    for a in answers:
        q_id = int(a["maCauHoi"])
        if q_id not in valid_opts_by_q:
            raise WorkflowConflictError("Câu hỏi không thuộc bài kiểm tra hiện tại.")
        selected = sorted({int(x) for x in (a.get("danhSachMaLuaChon") or [])})
        invalid_opts = set(selected) - valid_opts_by_q[q_id]
        if invalid_opts:
            raise WorkflowConflictError("Lựa chọn đáp án không hợp lệ cho câu hỏi này.")
        ans_map[q_id] = selected

    now = _now()
    total_q = len(q_rows)
    correct_cnt = 0
    graded_details = []

    for q in q_rows:
        q_id = int(q["maCauHoi"])
        sel = [x for x in ans_map.get(q_id, []) if x in valid_opts_by_q.get(q_id, set())]
        is_right = set(sel) == correct_opts_by_q.get(q_id, set()) and len(sel) > 0
        if is_right:
            correct_cnt += 1
        graded_details.append(
            {
                "maCauHoi": q_id,
                "danhSachMaLuaChon": sel,
                "dungHaySai": is_right,
                "giaiThich": q["giaiThich"],
            }
        )

    score_pct = round((correct_cnt / total_q) * 100.0, 2)
    passed = score_pct >= pass_threshold

    attempt_id = int(
        db.execute(
            text("""
                INSERT INTO "LanLamBaiKiemTra"
                    ("maBaiKiemTra", "maNguoiDung", "tongCauHoi", "soCauDung", "diemPhanTram", "datYeuCau", "thoiDiemBatDau", "thoiDiemNop")
                VALUES (:qid, :uid, :tot, :ok, :pct, :passed, :now, :now)
                RETURNING "maLanLam"
            """),
            {
                "qid": qid,
                "uid": user_id,
                "tot": total_q,
                "ok": correct_cnt,
                "pct": Decimal(str(score_pct)),
                "passed": passed,
                "now": now,
            },
        ).scalar_one()
    )

    import json as _json
    for d in graded_details:
        db.execute(
            text("""
                INSERT INTO "ChiTietTraLoiKiemTra"
                    ("maLanLam", "maCauHoi", "danhSachMaLuaChon", "dungHaySai")
                VALUES (:aid, :qid, CAST(:sel AS jsonb), :ok)
            """),
            {
                "aid": attempt_id,
                "qid": d["maCauHoi"],
                "sel": _json.dumps(d["danhSachMaLuaChon"]),
                "ok": d["dungHaySai"],
            },
        )

    # Gate lesson completion: if passed AND (not video OR video reached >= 90% / end), mark completed!
    lesson_completed = False
    from repository import workflow_repository
    from models import LichSuHocTap

    history = workflow_repository.get_lesson_history(db, user_id, course_id, lesson_id, for_update=True)
    is_video = bool(lesson.duongDanVideo and lesson.duongDanVideo.strip())
    video_ok = True
    if is_video and lesson.thoiLuongVideoGiay and int(lesson.thoiLuongVideoGiay) > 0:
        furthest = int(history.viTriXaNhatGiay or 0) if history else 0
        video_ok = (furthest / int(lesson.thoiLuongVideoGiay)) >= 0.90

    if passed and video_ok:
        if history is None:
            history = LichSuHocTap(
                maNguoiDung=user_id,
                maKhoaHoc=course_id,
                maBaiHoc=lesson_id,
                tienDo="COMPLETED",
                daHoanThanh=True,
                thoiDiemHoanThanh=now,
                ngayTao=now,
                ngayCapNhat=now,
            )
            db.add(history)
            db.flush()
        else:
            history.daHoanThanh = True
            history.tienDo = "COMPLETED"
            if history.thoiDiemHoanThanh is None:
                history.thoiDiemHoanThanh = now
            history.ngayCapNhat = now
        lesson_completed = True

    total_lessons, completed_cnt, course_pct = _recalculate_enrollment_progress(
        db, enrollment, course, user_id, now
    )
    db.commit()

    return {
        "maLanLam": attempt_id,
        "maBaiKiemTra": qid,
        "tongCauHoi": total_q,
        "soCauDung": correct_cnt,
        "diemPhanTram": score_pct,
        "diemDatPhanTram": pass_threshold,
        "datYeuCau": passed,
        "videoDatDieuKien": video_ok,
        "baiHocHoanThanh": lesson_completed or (bool(history and history.daHoanThanh)),
        "tongBaiHocKhoaHoc": total_lessons,
        "soBaiHocHoanThanh": completed_cnt,
        "tienDoKhoaHoc": float(course_pct),
        "chiTiet": graded_details,
    }


def _load_full_quiz_with_answers(db: Session, lesson_id: int) -> dict[str, Any] | None:
    """Internal helper for PROVIDER owner & EXPERT/ADMIN reviewer ONLY (includes laDapAnDung)."""
    quiz = db.execute(
        text("""
            SELECT "maBaiKiemTra", "phienBan", "tieuDe", "moTa", "diemDatPhanTram", "soLanLamToiDa", "trangThai"
            FROM "BaiKiemTra"
            WHERE "maBaiHoc" = :lid
            ORDER BY "phienBan" DESC
            LIMIT 1
        """),
        {"lid": lesson_id},
    ).mappings().first()
    if quiz is None:
        return None
    qid = int(quiz["maBaiKiemTra"])
    q_rows = db.execute(
        text("""
            SELECT "maCauHoi", "thuTu", "noiDungCauHoi", "loaiCauHoi", "giaiThich"
            FROM "CauHoiKiemTra"
            WHERE "maBaiKiemTra" = :qid
            ORDER BY "thuTu" ASC, "maCauHoi" ASC
        """),
        {"qid": qid},
    ).mappings().all()
    opt_rows = db.execute(
        text("""
            SELECT lc."maLuaChon", lc."maCauHoi", lc."thuTu", lc."noiDung", lc."laDapAnDung"
            FROM "LuaChonCauHoi" lc
            JOIN "CauHoiKiemTra" ch ON ch."maCauHoi" = lc."maCauHoi"
            WHERE ch."maBaiKiemTra" = :qid
            ORDER BY lc."thuTu" ASC, lc."maLuaChon" ASC
        """),
        {"qid": qid},
    ).mappings().all()
    opts_by_q: dict[int, list[dict[str, Any]]] = {}
    for o in opt_rows:
        opts_by_q.setdefault(int(o["maCauHoi"]), []).append(
            {
                "maLuaChon": int(o["maLuaChon"]),
                "thuTu": int(o["thuTu"]),
                "noiDung": o["noiDung"],
                "laDapAnDung": bool(o["laDapAnDung"]),
            }
        )
    return {
        "maBaiKiemTra": qid,
        "phienBan": int(quiz["phienBan"]),
        "tieuDe": quiz["tieuDe"],
        "moTa": quiz["moTa"],
        "diemDatPhanTram": float(quiz["diemDatPhanTram"]),
        "soLanLamToiDa": quiz["soLanLamToiDa"],
        "trangThai": quiz["trangThai"],
        "cauHois": [
            {
                "maCauHoi": int(q["maCauHoi"]),
                "thuTu": int(q["thuTu"]),
                "noiDungCauHoi": q["noiDungCauHoi"],
                "loaiCauHoi": q["loaiCauHoi"],
                "giaiThich": q["giaiThich"],
                "luaChons": opts_by_q.get(int(q["maCauHoi"]), []),
            }
            for q in q_rows
        ],
    }


def get_provider_lesson_quiz(db: Session, user_id: int, course_id: int, lesson_id: int) -> dict[str, Any]:
    course = workflow_service.get_provider_course(db, user_id, course_id)
    lesson = next((l for l in course.baiHocs if l.maBaiHoc == lesson_id), None)
    if lesson is None:
        raise WorkflowNotFoundError("Không tìm thấy bài học trong khóa học của bạn.")
    return {"maBaiHoc": lesson_id, "quiz": _load_full_quiz_with_answers(db, lesson_id)}


def upsert_provider_lesson_quiz(
    db: Session,
    user_id: int,
    course_id: int,
    lesson_id: int,
    *,
    tieu_de: str,
    mo_ta: str | None,
    diem_dat_phan_tram: float,
    so_lan_lam_toi_da: int | None,
    cau_hois: list[dict[str, Any]],
) -> dict[str, Any]:
    """Save DRAFT quiz; if existing version has attempts or is APPROVED_ACTIVE, create immutable phienBan + 1."""
    course = workflow_service.get_provider_course(db, user_id, course_id)
    if course.trangThaiDuyet not in ("DRAFT", "NEEDS_REVISION", "REJECTED"):
        raise WorkflowConflictError("Chỉ được chỉnh sửa bài kiểm tra khi khóa học ở trạng thái bản nháp hoặc cần chỉnh sửa.")
    lesson = next((l for l in course.baiHocs if l.maBaiHoc == lesson_id), None)
    if lesson is None:
        raise WorkflowNotFoundError("Không tìm thấy bài học trong khóa học của bạn.")
    if not cau_hois:
        raise WorkflowConflictError("Bài kiểm tra phải có ít nhất 1 câu hỏi.")
    for idx, q in enumerate(cau_hois, 1):
        opts = q.get("luaChons") or []
        if len(opts) < 2 or not any(bool(o.get("laDapAnDung")) for o in opts):
            raise WorkflowConflictError(f"Câu hỏi #{idx} phải có tối thiểu 2 lựa chọn và ít nhất 1 đáp án đúng.")

    now = _now()
    latest = db.execute(
        text('SELECT "maBaiKiemTra", "phienBan", "trangThai" FROM "BaiKiemTra" WHERE "maBaiHoc" = :lid ORDER BY "phienBan" DESC LIMIT 1'),
        {"lid": lesson_id},
    ).mappings().first()

    create_new_version = True
    target_qid: int | None = None
    next_version = 1
    if latest is not None:
        latest_qid = int(latest["maBaiKiemTra"])
        att_cnt = int(
            db.execute(
                text('SELECT count(*) FROM "LanLamBaiKiemTra" WHERE "maBaiKiemTra" = :qid'),
                {"qid": latest_qid},
            ).scalar_one()
        )
        if latest["trangThai"] == "DRAFT" and att_cnt == 0:
            create_new_version = False
            target_qid = latest_qid
        else:
            next_version = int(latest["phienBan"]) + 1

    if create_new_version:
        target_qid = int(
            db.execute(
                text("""
                    INSERT INTO "BaiKiemTra"
                        ("maBaiHoc", "phienBan", "tieuDe", "moTa", "diemDatPhanTram", "soLanLamToiDa", "trangThai", "ngayTao", "ngayCapNhat")
                    VALUES (:lid, :ver, :td, :mt, :dd, :sl, 'DRAFT', :now, :now)
                    RETURNING "maBaiKiemTra"
                """),
                {
                    "lid": lesson_id,
                    "ver": next_version,
                    "td": tieu_de.strip(),
                    "mt": mo_ta,
                    "dd": Decimal(str(diem_dat_phan_tram)),
                    "sl": so_lan_lam_toi_da,
                    "now": now,
                },
            ).scalar_one()
        )
    else:
        db.execute(
            text("""
                UPDATE "BaiKiemTra"
                SET "tieuDe" = :td, "moTa" = :mt, "diemDatPhanTram" = :dd, "soLanLamToiDa" = :sl, "ngayCapNhat" = :now
                WHERE "maBaiKiemTra" = :qid
            """),
            {
                "qid": target_qid,
                "td": tieu_de.strip(),
                "mt": mo_ta,
                "dd": Decimal(str(diem_dat_phan_tram)),
                "sl": so_lan_lam_toi_da,
                "now": now,
            },
        )
        db.execute(text('DELETE FROM "CauHoiKiemTra" WHERE "maBaiKiemTra" = :qid'), {"qid": target_qid})

    for q_ord, q in enumerate(cau_hois, 1):
        q_id = int(
            db.execute(
                text("""
                    INSERT INTO "CauHoiKiemTra"
                        ("maBaiKiemTra", "thuTu", "noiDungCauHoi", "loaiCauHoi", "giaiThich")
                    VALUES (:qid, :ord, :nd, :loai, :gt)
                    RETURNING "maCauHoi"
                """),
                {
                    "qid": target_qid,
                    "ord": q_ord,
                    "nd": str(q["noiDungCauHoi"]).strip(),
                    "loai": q.get("loaiCauHoi") or "SINGLE_CHOICE",
                    "gt": q.get("giaiThich"),
                },
            ).scalar_one()
        )
        for o_ord, opt in enumerate(q["luaChons"], 1):
            db.execute(
                text("""
                    INSERT INTO "LuaChonCauHoi"
                        ("maCauHoi", "thuTu", "noiDung", "laDapAnDung")
                    VALUES (:q_id, :ord, :nd, :ok)
                """),
                {"q_id": q_id, "ord": o_ord, "nd": str(opt["noiDung"]).strip(), "ok": bool(opt.get("laDapAnDung"))},
            )

    db.commit()
    return {"maBaiHoc": lesson_id, "quiz": _load_full_quiz_with_answers(db, lesson_id)}


def get_expert_lesson_quiz(db: Session, course_id: int, lesson_id: int) -> dict[str, Any]:
    exists = db.execute(
        text('SELECT 1 FROM "BaiHoc" WHERE "maKhoaHoc" = :cid AND "maBaiHoc" = :lid'),
        {"cid": course_id, "lid": lesson_id},
    ).scalar_one_or_none()
    if exists is None:
        raise WorkflowNotFoundError("Không tìm thấy bài học.")
    return {"maBaiHoc": lesson_id, "quiz": _load_full_quiz_with_answers(db, lesson_id)}


def activate_course_quizzes_on_approval(
    db: Session,
    *,
    course_id: int,
    now: datetime | None = None,
) -> list[int]:
    """Promote valid DRAFT quizzes to APPROVED_ACTIVE and enable yeuCauKiemTra on course approval.

    Safety invariants:
    - Runs inside the Expert's APPROVED review transaction (no separate commit).
    - Archives older APPROVED_ACTIVE versions instead of deleting them, preserving LanLamBaiKiemTra history.
    - NEVER activates an empty/invalid quiz (must have >= 1 question, each with >= 2 choices and >= 1 correct answer).
    - NEVER touches existing completed LichSuHocTap records (learners who completed before upgrade stay completed).
    """
    ts = now or _now()
    lesson_ids = list(
        db.execute(
            text('SELECT "maBaiHoc" FROM "BaiHoc" WHERE "maKhoaHoc" = :cid ORDER BY "maBaiHoc"'),
            {"cid": int(course_id)},
        ).scalars().all()
    )
    activated_lesson_ids: list[int] = []
    for lid in lesson_ids:
        draft_quiz_id = db.execute(
            text("""
                SELECT "maBaiKiemTra"
                FROM "BaiKiemTra"
                WHERE "maBaiHoc" = :lid AND "trangThai" = 'DRAFT'
                ORDER BY "phienBan" DESC
                LIMIT 1
            """),
            {"lid": int(lid)},
        ).scalar_one_or_none()
        if draft_quiz_id is None:
            continue

        q_stats = db.execute(
            text("""
                SELECT ch."maCauHoi",
                       COUNT(lc."maLuaChon")::int AS opt_cnt,
                       COALESCE(SUM(CASE WHEN lc."laDapAnDung" THEN 1 ELSE 0 END), 0)::int AS ok_cnt
                FROM "CauHoiKiemTra" ch
                LEFT JOIN "LuaChonCauHoi" lc ON lc."maCauHoi" = ch."maCauHoi"
                WHERE ch."maBaiKiemTra" = :qid
                GROUP BY ch."maCauHoi"
            """),
            {"qid": int(draft_quiz_id)},
        ).mappings().all()
        if not q_stats or any(int(r["opt_cnt"]) < 2 or int(r["ok_cnt"]) < 1 for r in q_stats):
            continue

        db.execute(
            text("""
                UPDATE "BaiKiemTra"
                SET "trangThai" = 'ARCHIVED', "ngayCapNhat" = :ts
                WHERE "maBaiHoc" = :lid AND "trangThai" = 'APPROVED_ACTIVE' AND "maBaiKiemTra" != :qid
            """),
            {"lid": int(lid), "qid": int(draft_quiz_id), "ts": ts},
        )
        db.execute(
            text("""
                UPDATE "BaiKiemTra"
                SET "trangThai" = 'APPROVED_ACTIVE', "ngayCapNhat" = :ts
                WHERE "maBaiKiemTra" = :qid
            """),
            {"qid": int(draft_quiz_id), "ts": ts},
        )
        db.execute(
            text('UPDATE "BaiHoc" SET "yeuCauKiemTra" = TRUE WHERE "maBaiHoc" = :lid'),
            {"lid": int(lid)},
        )
        activated_lesson_ids.append(int(lid))
    return activated_lesson_ids
