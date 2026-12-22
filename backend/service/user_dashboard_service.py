"""GĐ7.7 Personal Learner Dashboard Aggregation Service.

Strictly JWT-derived user scope (anti-IDOR), zero N+1 queries, M1/M2 accurate progress,
anti-leak quiz summaries, real-timestamp recent activities, untouched Recommendation Engine,
and Sandbox/Live separated learner spending summary.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, aliased

from models.entities import (
    BaiHoc,
    DangKyKhoaHoc,
    DanhGiaKhoaHoc,
    DanhMuc,
    DonHang,
    HoanTienNgoaiLe,
    KhoaHoc,
    LichSuHocTap,
    NguoiDung,
    NhaCungCapKhoaHoc,
    PhuongThucThanhToan,
    YeuThich,
)
from service import course_review_service, recommendation_service


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt is not None else None


def _as_int_vnd(value: Any) -> int:
    if value is None:
        return 0
    return int(Decimal(str(value)).quantize(Decimal("1")))


def _parse_progress_int(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, (int, float, Decimal)):
        return max(0, min(100, int(value)))
    raw = str(value).strip().rstrip("%").strip()
    if not raw:
        return 0
    try:
        return max(0, min(100, int(float(raw))))
    except (ValueError, TypeError):
        return 0


def _is_video_lesson(lesson: BaiHoc | None) -> bool:
    return bool(lesson is not None and lesson.duongDanVideo and str(lesson.duongDanVideo).strip())


def _is_quiz_unlocked_for_lesson(lesson: BaiHoc, hist: LichSuHocTap | None) -> bool:
    """Mirror exact quiz_service.py >= 90% video threshold for quiz eligibility."""
    if _is_video_lesson(lesson) and lesson.thoiLuongVideoGiay and int(lesson.thoiLuongVideoGiay) > 0:
        furthest = int(hist.viTriXaNhatGiay or 0) if hist is not None else 0
        return (furthest / int(lesson.thoiLuongVideoGiay)) >= 0.90
    return hist is not None


def get_learner_dashboard(db: Session, user: NguoiDung) -> dict[str, Any]:
    """Aggregate complete personal dashboard strictly for the authenticated USER."""
    user_id = int(user.maNguoiDung)

    # 1. Load ACTIVE enrollments with course, category & provider info (single query)
    provider_user = aliased(NguoiDung)
    enrollment_rows = db.execute(
        select(
            DangKyKhoaHoc,
            KhoaHoc,
            DanhMuc.tenDanhMuc,
            provider_user.hoTen,
        )
        .join(KhoaHoc, KhoaHoc.maKhoaHoc == DangKyKhoaHoc.maKhoaHoc)
        .outerjoin(DanhMuc, DanhMuc.maDanhMuc == KhoaHoc.maDanhMuc)
        .outerjoin(NhaCungCapKhoaHoc, NhaCungCapKhoaHoc.maNhaCungCap == KhoaHoc.maNhaCungCap)
        .outerjoin(provider_user, provider_user.maNguoiDung == NhaCungCapKhoaHoc.maNguoiDung)
        .where(
            DangKyKhoaHoc.maNguoiDung == user_id,
            DangKyKhoaHoc.trangThaiQuyenHoc == "ACTIVE",
        )
        .order_by(DangKyKhoaHoc.ngayDangKy.desc(), DangKyKhoaHoc.maDangKy.desc())
    ).all()

    enrolled_course_ids = [int(row[1].maKhoaHoc) for row in enrollment_rows]
    course_title_map: dict[int, str] = {int(row[1].maKhoaHoc): row[1].tieuDe or f"Khóa học #{row[1].maKhoaHoc}" for row in enrollment_rows}

    # 2. Batch load lessons & learning history for enrolled courses (zero N+1)
    lessons_by_course: dict[int, list[BaiHoc]] = defaultdict(list)
    lesson_map: dict[int, BaiHoc] = {}
    if enrolled_course_ids:
        lesson_rows = db.scalars(
            select(BaiHoc)
            .where(BaiHoc.maKhoaHoc.in_(enrolled_course_ids))
            .order_by(BaiHoc.maKhoaHoc.asc(), BaiHoc.thuTu.asc(), BaiHoc.maBaiHoc.asc())
        ).all()
        for l in lesson_rows:
            cid = int(l.maKhoaHoc)
            lessons_by_course[cid].append(l)
            lesson_map[int(l.maBaiHoc)] = l

    history_by_lesson: dict[int, LichSuHocTap] = {}
    history_by_course: dict[int, list[LichSuHocTap]] = defaultdict(list)
    if enrolled_course_ids:
        history_rows = db.scalars(
            select(LichSuHocTap).where(
                LichSuHocTap.maNguoiDung == user_id,
                LichSuHocTap.maKhoaHoc.in_(enrolled_course_ids),
            )
        ).all()
        for h in history_rows:
            if h.maBaiHoc is not None:
                history_by_lesson[int(h.maBaiHoc)] = h
            if h.maKhoaHoc is not None:
                history_by_course[int(h.maKhoaHoc)].append(h)

    # 3. Batch load M2 active quizzes for enrolled lessons & all attempts by this learner
    active_quiz_by_lesson: dict[int, dict[str, Any]] = {}
    all_enrolled_lesson_ids = list(lesson_map.keys())
    if all_enrolled_lesson_ids:
        quiz_rows = db.execute(
            text("""
                SELECT DISTINCT ON ("maBaiHoc")
                    "maBaiKiemTra", "maBaiHoc", "phienBan", "tieuDe", "diemDatPhanTram"
                FROM "BaiKiemTra"
                WHERE "maBaiHoc" = ANY(:lids) AND "trangThai" = 'APPROVED_ACTIVE'
                ORDER BY "maBaiHoc", "phienBan" DESC
            """),
            {"lids": all_enrolled_lesson_ids},
        ).mappings().all()
        for q in quiz_rows:
            active_quiz_by_lesson[int(q["maBaiHoc"])] = dict(q)

    # Load all quiz attempts for this learner (with course/lesson/quiz metadata, NO answers)
    attempt_rows = db.execute(
        text("""
            SELECT
                a."maLanLam",
                a."maBaiKiemTra",
                a."tongCauHoi",
                a."soCauDung",
                a."diemPhanTram",
                a."datYeuCau",
                a."thoiDiemNop",
                q."phienBan",
                q."tieuDe" AS "tieuDeBaiKiemTra",
                q."diemDatPhanTram",
                q."maBaiHoc",
                b."tieuDe" AS "tieuDeBaiHoc",
                b."maKhoaHoc",
                k."tieuDe" AS "tieuDeKhoaHoc"
            FROM "LanLamBaiKiemTra" a
            JOIN "BaiKiemTra" q ON q."maBaiKiemTra" = a."maBaiKiemTra"
            JOIN "BaiHoc" b ON b."maBaiHoc" = q."maBaiHoc"
            JOIN "KhoaHoc" k ON k."maKhoaHoc" = b."maKhoaHoc"
            WHERE a."maNguoiDung" = :uid
            ORDER BY a."thoiDiemNop" DESC NULLS LAST, a."maLanLam" DESC
        """),
        {"uid": user_id},
    ).mappings().all()

    passed_quiz_ids: set[int] = set()
    attempted_quiz_ids: set[int] = set()
    attempts_count_by_quiz: dict[int, int] = defaultdict(int)
    latest_attempt_by_quiz: dict[int, dict[str, Any]] = {}
    latest_attempt_by_course: dict[int, datetime] = {}
    for a in attempt_rows:
        qid = int(a["maBaiKiemTra"])
        attempted_quiz_ids.add(qid)
        attempts_count_by_quiz[qid] += 1
        if qid not in latest_attempt_by_quiz:
            latest_attempt_by_quiz[qid] = dict(a)
        if a["datYeuCau"]:
            passed_quiz_ids.add(qid)
        cid = int(a["maKhoaHoc"])
        ts = a["thoiDiemNop"]
        if ts is not None and (cid not in latest_attempt_by_course or ts > latest_attempt_by_course[cid]):
            latest_attempt_by_course[cid] = ts

    failed_only_quiz_ids = attempted_quiz_ids - passed_quiz_ids

    # 4. Build per-course M1/M2 progress, actionable tasks & Continue Learning candidate
    in_progress_courses: list[dict[str, Any]] = []
    completed_courses: list[dict[str, Any]] = []
    not_started_courses: list[dict[str, Any]] = []
    pending_quiz_lessons: list[dict[str, Any]] = []
    actionable_tasks: list[tuple[int, datetime, dict[str, Any]]] = []
    seen_task_lessons: set[int] = set()
    continue_candidates: list[tuple[datetime, int, dict[str, Any]]] = []

    for enrollment, course, category_name, provider_name in enrollment_rows:
        cid = int(course.maKhoaHoc)
        lessons = lessons_by_course.get(cid, [])
        total_lessons = len(lessons)
        lesson_position_map: dict[int, int] = {int(l.maBaiHoc): idx + 1 for idx, l in enumerate(lessons)}

        completed_lesson_count = 0
        has_any_activity = False
        latest_activity_ts: datetime | None = latest_attempt_by_course.get(cid)
        most_recent_incomplete_lesson: tuple[datetime, BaiHoc, LichSuHocTap | None] | None = None
        first_incomplete_lesson: BaiHoc | None = None

        for lesson in lessons:
            lid = int(lesson.maBaiHoc)
            hist = history_by_lesson.get(lid)
            is_done = bool(hist and hist.daHoanThanh)

            if hist is not None:
                if (
                    hist.daHoanThanh
                    or (hist.viTriXemCuoiGiay or 0) > 0
                    or (hist.viTriXaNhatGiay or 0) > 0
                    or _parse_progress_int(hist.tienDo) > 0
                ):
                    has_any_activity = True
                h_ts = hist.ngayCapNhat or hist.thoiDiemHoanThanh or hist.ngayTao
                if h_ts is not None and (latest_activity_ts is None or h_ts > latest_activity_ts):
                    latest_activity_ts = h_ts

            if is_done:
                completed_lesson_count += 1
            else:
                if first_incomplete_lesson is None:
                    first_incomplete_lesson = lesson
                if hist is not None:
                    h_ts = hist.ngayCapNhat or hist.ngayTao or datetime.min
                    if most_recent_incomplete_lesson is None or h_ts > most_recent_incomplete_lesson[0]:
                        most_recent_incomplete_lesson = (h_ts, lesson, hist)

            # Check M2 quiz eligibility strictly matching Backend quiz_service.py (>= 90% video threshold)
            active_q = active_quiz_by_lesson.get(lid)
            quiz_unlocked = _is_quiz_unlocked_for_lesson(lesson, hist)
            if lesson.yeuCauKiemTra and not is_done:
                if active_q is not None:
                    qid = int(active_q["maBaiKiemTra"])
                    if qid not in passed_quiz_ids:
                        if qid in attempted_quiz_ids:
                            latest_a = latest_attempt_by_quiz.get(qid)
                            a_ts = (latest_a["thoiDiemNop"] if latest_a and latest_a["thoiDiemNop"] else datetime.min)
                            pending_quiz_lessons.append(
                                {
                                    "maKhoaHoc": cid,
                                    "tieuDeKhoaHoc": course.tieuDe,
                                    "maBaiHoc": lid,
                                    "tieuDeBaiHoc": lesson.tieuDe,
                                    "maBaiKiemTra": qid,
                                    "tieuDeBaiKiemTra": active_q["tieuDe"],
                                    "phienBan": int(active_q["phienBan"]),
                                    "diemDatPhanTram": float(active_q["diemDatPhanTram"]),
                                    "daThuLam": True,
                                    "soLanLam": attempts_count_by_quiz.get(qid, 0),
                                }
                            )
                            if lid not in seen_task_lessons:
                                seen_task_lessons.add(lid)
                                actionable_tasks.append(
                                    (
                                        1,
                                        a_ts,
                                        {
                                            "loai": "QUIZ_FAILED",
                                            "maKhoaHoc": cid,
                                            "tieuDeKhoaHoc": course.tieuDe,
                                            "maBaiHoc": lid,
                                            "tieuDeBaiHoc": lesson.tieuDe,
                                            "tieuDeMucTieu": active_q["tieuDe"],
                                            "trangThai": "Chưa đạt kiểm tra",
                                            "hanhDong": "Làm lại bài kiểm tra",
                                            "coTheThucHien": True,
                                            "diemGanNhat": round(float(latest_a["diemPhanTram"] or 0), 1) if latest_a else None,
                                            "diemDatPhanTram": float(active_q["diemDatPhanTram"]),
                                        },
                                    )
                                )
                        elif quiz_unlocked:
                            h_ts = (hist.ngayCapNhat or hist.ngayTao) if hist is not None else datetime.min
                            pending_quiz_lessons.append(
                                {
                                    "maKhoaHoc": cid,
                                    "tieuDeKhoaHoc": course.tieuDe,
                                    "maBaiHoc": lid,
                                    "tieuDeBaiHoc": lesson.tieuDe,
                                    "maBaiKiemTra": qid,
                                    "tieuDeBaiKiemTra": active_q["tieuDe"],
                                    "phienBan": int(active_q["phienBan"]),
                                    "diemDatPhanTram": float(active_q["diemDatPhanTram"]),
                                    "daThuLam": False,
                                    "soLanLam": 0,
                                }
                            )
                            if lid not in seen_task_lessons:
                                seen_task_lessons.add(lid)
                                actionable_tasks.append(
                                    (
                                        2,
                                        h_ts or datetime.min,
                                        {
                                            "loai": "QUIZ_READY",
                                            "maKhoaHoc": cid,
                                            "tieuDeKhoaHoc": course.tieuDe,
                                            "maBaiHoc": lid,
                                            "tieuDeBaiHoc": lesson.tieuDe,
                                            "tieuDeMucTieu": active_q["tieuDe"],
                                            "trangThai": "Chờ làm bài kiểm tra",
                                            "hanhDong": "Làm bài kiểm tra",
                                            "coTheThucHien": True,
                                            "diemGanNhat": None,
                                            "diemDatPhanTram": float(active_q["diemDatPhanTram"]),
                                        },
                                    )
                                )
                elif quiz_unlocked and lid not in seen_task_lessons:
                    # Honest status when lesson requires quiz & video is finished, but no APPROVED_ACTIVE quiz exists yet
                    h_ts = (hist.ngayCapNhat or hist.ngayTao) if hist is not None else datetime.min
                    seen_task_lessons.add(lid)
                    actionable_tasks.append(
                        (
                            5,
                            h_ts or datetime.min,
                            {
                                "loai": "QUIZ_UNAVAILABLE",
                                "maKhoaHoc": cid,
                                "tieuDeKhoaHoc": course.tieuDe,
                                "maBaiHoc": lid,
                                "tieuDeBaiHoc": lesson.tieuDe,
                                "tieuDeMucTieu": lesson.tieuDe,
                                "trangThai": "Đề kiểm tra chưa sẵn sàng",
                                "hanhDong": None,
                                "coTheThucHien": False,
                                "diemGanNhat": None,
                                "diemDatPhanTram": None,
                            },
                        )
                    )

            # In-progress video lesson (watched > 0s but not yet completed and not already in quiz tasks)
            if (
                not is_done
                and lid not in seen_task_lessons
                and hist is not None
                and _is_video_lesson(lesson)
                and int(hist.viTriXemCuoiGiay or 0) > 0
            ):
                h_ts = hist.ngayCapNhat or hist.ngayTao or datetime.min
                seen_task_lessons.add(lid)
                actionable_tasks.append(
                    (
                        3,
                        h_ts,
                        {
                            "loai": "VIDEO_IN_PROGRESS",
                            "maKhoaHoc": cid,
                            "tieuDeKhoaHoc": course.tieuDe,
                            "maBaiHoc": lid,
                            "tieuDeBaiHoc": lesson.tieuDe,
                            "tieuDeMucTieu": lesson.tieuDe,
                            "trangThai": "Đang xem video dở",
                            "hanhDong": "Tiếp tục xem video",
                            "coTheThucHien": True,
                            "viTriXemCuoiGiay": int(hist.viTriXemCuoiGiay or 0),
                            "thoiLuongVideoGiay": int(lesson.thoiLuongVideoGiay or 0) or None,
                        },
                    )
                )

        # Accurate completion status (respecting legacy ngayHoanThanh & real M1/M2 daHoanThanh)
        if total_lessons > 0:
            progress_pct = round((completed_lesson_count / total_lessons) * 100)
        else:
            progress_pct = 100 if enrollment.ngayHoanThanh is not None else 0

        is_completed = (
            (total_lessons > 0 and completed_lesson_count >= total_lessons)
            or (total_lessons == 0 and enrollment.ngayHoanThanh is not None)
        )

        # Target lesson for resume
        resume_lesson = (
            most_recent_incomplete_lesson[1]
            if most_recent_incomplete_lesson is not None
            else (first_incomplete_lesson or (lessons[0] if lessons else None))
        )
        resume_hist = (
            history_by_lesson.get(int(resume_lesson.maBaiHoc))
            if resume_lesson is not None
            else None
        )
        resume_last_pos = int(resume_hist.viTriXemCuoiGiay or 0) if resume_hist else 0
        resume_video_dur = int(resume_lesson.thoiLuongVideoGiay or 0) if resume_lesson else 0
        resume_lid = int(resume_lesson.maBaiHoc) if resume_lesson is not None else None
        resume_active_q = active_quiz_by_lesson.get(resume_lid) if resume_lid is not None else None
        resume_quiz_unlocked = (
            _is_quiz_unlocked_for_lesson(resume_lesson, resume_hist)
            if resume_lesson is not None
            else False
        )
        resume_pending_quiz = bool(
            resume_lesson is not None
            and resume_lesson.yeuCauKiemTra
            and resume_active_q is not None
            and not (resume_hist and resume_hist.daHoanThanh)
            and int(resume_active_q["maBaiKiemTra"]) not in passed_quiz_ids
            and (resume_quiz_unlocked or int(resume_active_q["maBaiKiemTra"]) in attempted_quiz_ids)
        )
        resume_quiz_unavailable = bool(
            resume_lesson is not None
            and resume_lesson.yeuCauKiemTra
            and resume_active_q is None
            and not (resume_hist and resume_hist.daHoanThanh)
            and resume_quiz_unlocked
        )

        if (
            not is_completed
            and (has_any_activity or completed_lesson_count > 0)
            and resume_lesson is not None
            and resume_lid not in seen_task_lessons
        ):
            seen_task_lessons.add(resume_lid)
            actionable_tasks.append(
                (
                    4,
                    latest_activity_ts or enrollment.ngayDangKy or datetime.min,
                    {
                        "loai": "COURSE_IN_PROGRESS",
                        "maKhoaHoc": cid,
                        "tieuDeKhoaHoc": course.tieuDe,
                        "maBaiHoc": resume_lid,
                        "tieuDeBaiHoc": resume_lesson.tieuDe,
                        "tieuDeMucTieu": resume_lesson.tieuDe,
                        "trangThai": f"Đang học dở ({progress_pct}%)",
                        "hanhDong": "Tiếp tục học",
                        "coTheThucHien": True,
                    },
                )
            )

        course_entry = {
            "maKhoaHoc": cid,
            "tieuDe": course.tieuDe,
            "hinhAnh": course.hinhAnh,
            "tenDanhMuc": category_name or "",
            "tenNhaPhatTrien": provider_name or "",
            "trinhDo": course.trinhDo or "",
            "tongSoBaiHoc": total_lessons,
            "soBaiDaHoanThanh": completed_lesson_count,
            "phanTramTienDo": progress_pct,
            "daHoanThanh": is_completed,
            "ngayDangKy": _iso(enrollment.ngayDangKy),
            "ngayHoanThanh": _iso(enrollment.ngayHoanThanh),
            "lanHocGanNhat": _iso(latest_activity_ts),
            "baiHocTiepTheo": (
                {
                    "maBaiHoc": resume_lid,
                    "tieuDe": resume_lesson.tieuDe,
                    "thuTu": int(resume_lesson.thuTu or 0),
                    "viTriBaiHoc": lesson_position_map.get(resume_lid, 1),
                    "viTriXemCuoiGiay": resume_last_pos,
                    "thoiLuongVideoGiay": resume_video_dur or None,
                    "dangChoKiemTra": resume_pending_quiz,
                    "deKiemTraChuaSanSang": resume_quiz_unavailable,
                }
                if resume_lesson is not None
                else None
            ),
        }

        if is_completed:
            completed_courses.append(course_entry)
        elif has_any_activity or completed_lesson_count > 0:
            in_progress_courses.append(course_entry)
        else:
            not_started_courses.append(course_entry)

        if not is_completed and resume_lesson is not None:
            # Prefer courses with actual study activity over untouched enrollments
            has_real_study = 1 if (has_any_activity or completed_lesson_count > 0) else 0
            sort_ts = latest_activity_ts or enrollment.ngayDangKy or datetime.min
            continue_candidates.append(
                (
                    sort_ts,
                    has_real_study,
                    {
                        "maKhoaHoc": cid,
                        "tieuDeKhoaHoc": course.tieuDe,
                        "hinhAnh": course.hinhAnh,
                        "tenDanhMuc": category_name or "",
                        "maBaiHoc": resume_lid,
                        "tieuDeBaiHoc": resume_lesson.tieuDe,
                        "thuTuBaiHoc": int(resume_lesson.thuTu or 0),
                        "viTriBaiHoc": lesson_position_map.get(resume_lid, 1),
                        "tongSoBaiHoc": total_lessons,
                        "soBaiDaHoanThanh": completed_lesson_count,
                        "phanTramTienDo": progress_pct,
                        "coVideo": _is_video_lesson(resume_lesson),
                        "viTriXemCuoiGiay": resume_last_pos,
                        "thoiLuongVideoGiay": resume_video_dur or None,
                        "yeuCauKiemTra": bool(resume_lesson.yeuCauKiemTra),
                        "coDeKiemTraHopLe": resume_active_q is not None,
                        "dangChoKiemTra": resume_pending_quiz,
                        "deKiemTraChuaSanSang": resume_quiz_unavailable,
                        "lanHocGanNhat": _iso(latest_activity_ts),
                        "daBatDauHoc": bool(has_real_study),
                    },
                )
            )

    # Sort actionable tasks by priority ASC, then recency DESC
    actionable_tasks.sort(key=lambda item: (item[0], -(item[1].timestamp() if item[1] != datetime.min else 0.0)))
    viec_can_hoan_thanh = [item[2] for item in actionable_tasks[:6]]

    # Sort in-progress by most recent activity descending
    in_progress_courses.sort(key=lambda x: x["lanHocGanNhat"] or x["ngayDangKy"] or "", reverse=True)
    completed_courses.sort(key=lambda x: x["ngayHoanThanh"] or x["lanHocGanNhat"] or "", reverse=True)

    continue_learning: dict[str, Any] | None = None
    if continue_candidates:
        continue_candidates.sort(key=lambda item: (item[1], item[0]), reverse=True)
        continue_learning = continue_candidates[0][2]

    # 5. Build Recent Activities strictly from real events with real timestamps
    activities: list[tuple[datetime, dict[str, Any]]] = []

    # 5a. Completed lessons (real thoiDiemHoanThanh)
    for lid, hist in history_by_lesson.items():
        if hist.daHoanThanh and hist.thoiDiemHoanThanh is not None:
            lesson_obj = lesson_map.get(lid)
            cid = int(hist.maKhoaHoc or (lesson_obj.maKhoaHoc if lesson_obj else 0))
            activities.append(
                (
                    hist.thoiDiemHoanThanh,
                    {
                        "loai": "LESSON_COMPLETED",
                        "tieuDe": f"Hoàn thành bài học: {lesson_obj.tieuDe if lesson_obj else f'Bài #{lid}'}",
                        "moTa": course_title_map.get(cid, ""),
                        "maKhoaHoc": cid,
                        "maBaiHoc": lid,
                        "thoiGian": _iso(hist.thoiDiemHoanThanh),
                    },
                )
            )

    # 5b. Quiz submissions (real thoiDiemNop)
    for a in attempt_rows[:10]:
        if a["thoiDiemNop"] is not None:
            passed_txt = "Đạt" if a["datYeuCau"] else "Chưa đạt"
            score_val = round(float(a["diemPhanTram"] or 0), 1)
            activities.append(
                (
                    a["thoiDiemNop"],
                    {
                        "loai": "QUIZ_PASSED" if a["datYeuCau"] else "QUIZ_FAILED",
                        "tieuDe": f"Kiểm tra ({passed_txt} — {score_val}%): {a['tieuDeBaiKiemTra']}",
                        "moTa": f"{a['tieuDeKhoaHoc']} • Phiên bản v{a['phienBan']}",
                        "maKhoaHoc": int(a["maKhoaHoc"]),
                        "maBaiHoc": int(a["maBaiHoc"]),
                        "thoiGian": _iso(a["thoiDiemNop"]),
                    },
                )
            )

    # 5c. Enrollments (real ngayDangKy)
    for enrollment, course, _, _ in enrollment_rows[:10]:
        if enrollment.ngayDangKy is not None:
            activities.append(
                (
                    enrollment.ngayDangKy,
                    {
                        "loai": "COURSE_ENROLLED",
                        "tieuDe": f"Đăng ký khóa học: {course.tieuDe}",
                        "moTa": "Quyền học đang hoạt động",
                        "maKhoaHoc": int(course.maKhoaHoc),
                        "maBaiHoc": None,
                        "thoiGian": _iso(enrollment.ngayDangKy),
                    },
                )
            )

    # 5d. Learner reviews (real ngayTao)
    review_rows = db.execute(
        select(DanhGiaKhoaHoc, KhoaHoc.tieuDe)
        .join(KhoaHoc, KhoaHoc.maKhoaHoc == DanhGiaKhoaHoc.maKhoaHoc)
        .where(
            DanhGiaKhoaHoc.maNguoiDung == user_id,
            DanhGiaKhoaHoc.trangThai != "REMOVED",
            DanhGiaKhoaHoc.ngayTao.is_not(None),
        )
        .order_by(DanhGiaKhoaHoc.ngayTao.desc())
        .limit(5)
    ).all()
    for rev, c_title in review_rows:
        activities.append(
            (
                rev.ngayTao,
                {
                    "loai": "COURSE_REVIEWED",
                    "tieuDe": f"Đánh giá {rev.soSao} sao cho khóa học",
                    "moTa": c_title,
                    "maKhoaHoc": int(rev.maKhoaHoc),
                    "maBaiHoc": None,
                    "thoiGian": _iso(rev.ngayTao),
                },
            )
        )

    # 5e. Paid orders (real ngayThanhToan)
    paid_orders = db.scalars(
        select(DonHang)
        .where(
            DonHang.maNguoiDung == user_id,
            DonHang.trangThai == "PAID",
        )
        .order_by(DonHang.ngayThanhToan.desc().nullslast(), DonHang.maDonHang.desc())
    ).all()
    for order in paid_orders[:5]:
        if order.ngayThanhToan is not None:
            env_label = "Sandbox" if str(order.moiTruongThanhToan).upper() == "SANDBOX" else "Trực tuyến"
            activities.append(
                (
                    order.ngayThanhToan,
                    {
                        "loai": "ORDER_PAID",
                        "tieuDe": f"Thanh toán thành công đơn {order.maSoDonHang}",
                        "moTa": f"{_as_int_vnd(order.tongTien):,} ₫ ({env_label})".replace(",", "."),
                        "maKhoaHoc": None,
                        "maBaiHoc": None,
                        "maDonHang": int(order.maDonHang),
                        "thoiGian": _iso(order.ngayThanhToan),
                    },
                )
            )

    activities.sort(key=lambda item: item[0], reverse=True)
    recent_activities = [item[1] for item in activities[:8]]

    # 6. Personalized Course Recommendations (reuse untouched Recommendation Engine)
    rec_result = recommendation_service.recommend_courses(db, user_id, limit=4)
    rec_course_ids = [int(item.maKhoaHoc) for item in rec_result.items]
    rec_ratings = course_review_service.get_course_rating_summaries_batch(db, rec_course_ids)
    cat_ids = list({int(item.maDanhMuc) for item in rec_result.items if item.maDanhMuc is not None})
    cat_name_map: dict[int, str] = {}
    if cat_ids:
        for cid_val, cname in db.execute(
            select(DanhMuc.maDanhMuc, DanhMuc.tenDanhMuc).where(DanhMuc.maDanhMuc.in_(cat_ids))
        ).all():
            cat_name_map[int(cid_val)] = cname or ""

    recommended_courses = []
    for item in rec_result.items:
        cid = int(item.maKhoaHoc)
        rating_info = rec_ratings.get(cid, {"diemDanhGiaTrungBinh": None, "soLuotDanhGia": 0})
        recommended_courses.append(
            {
                "maKhoaHoc": cid,
                "tieuDe": item.tieuDe,
                "moTa": item.moTa,
                "hinhAnh": item.hinhAnh,
                "maDanhMuc": item.maDanhMuc,
                "tenDanhMuc": cat_name_map.get(int(item.maDanhMuc), "") if item.maDanhMuc else "",
                "trinhDo": item.trinhDo,
                "thoiLuong": item.thoiLuong,
                "gia": float(item.gia) if item.gia is not None else None,
                "score": item.score,
                "reasonCodes": item.reasonCodes,
                "diemDanhGiaTrungBinh": rating_info["diemDanhGiaTrungBinh"],
                "soLuotDanhGia": rating_info["soLuotDanhGia"],
            }
        )

    # 7. Quick Access & Real Learner Spending (strictly Sandbox vs Live, excluding LEGACY & refunds)
    wishlist_count = int(
        db.scalar(select(func.count(YeuThich.maYeuThich)).where(YeuThich.maNguoiDung == user_id)) or 0
    )
    saved_payment_methods_count = int(
        db.scalar(
            select(func.count(PhuongThucThanhToan.maPhuongThucThanhToan)).where(
                PhuongThucThanhToan.maNguoiDung == user_id,
                PhuongThucThanhToan.trangThai == "ACTIVE",
            )
        )
        or 0
    )

    # Gross paid by environment (strictly PAID orders belonging to user_id)
    gross_by_env = {"SANDBOX": 0, "LIVE": 0}
    paid_count_by_env = {"SANDBOX": 0, "LIVE": 0}
    paid_order_ids = []
    for order in paid_orders:
        env = "LIVE" if str(order.moiTruongThanhToan or "").upper() == "LIVE" else "SANDBOX"
        gross_by_env[env] += _as_int_vnd(order.tongTien)
        paid_count_by_env[env] += 1
        paid_order_ids.append(int(order.maDonHang))

    # Subtract confirmed refunds on PAID orders (excluding duplicate/overcharge excess refunds)
    refunded_by_env = {"SANDBOX": 0, "LIVE": 0}
    if paid_order_ids:
        refund_rows = db.scalars(
            select(HoanTienNgoaiLe).where(
                HoanTienNgoaiLe.maDonHang.in_(paid_order_ids),
                HoanTienNgoaiLe.trangThai == "REFUNDED",
            )
        ).all()
        for ref in refund_rows:
            if str(ref.loaiSuCo or "").upper() in {"DUPLICATE_CHARGE", "EXCESS_PAYMENT", "PARTIAL_OVERCHARGE"}:
                continue
            env = "LIVE" if str(ref.moiTruongThanhToan or "").upper() == "LIVE" else "SANDBOX"
            refunded_by_env[env] += _as_int_vnd(ref.soTienHoan)

    net_sandbox = max(0, gross_by_env["SANDBOX"] - refunded_by_env["SANDBOX"])
    net_live = max(0, gross_by_env["LIVE"] - refunded_by_env["LIVE"])

    return {
        "hocVien": {
            "maNguoiDung": user_id,
            "hoTen": user.hoTen or user.tenTaiKhoan,
            "tenTaiKhoan": user.tenTaiKhoan,
        },
        "tongQuanHocTap": {
            "tongKhoaHocHoatDong": len(enrollment_rows),
            "soKhoaDangHoc": len(in_progress_courses),
            "soKhoaDaHoanThanh": len(completed_courses),
            "soKhoaChuaBatDau": len(not_started_courses),
            "soBaiKiemTraDaDat": len(passed_quiz_ids),
        },
        "tiepTucHocTap": continue_learning,
        "viecCanHoanThanh": viec_can_hoan_thanh,
        "tienDoKhoaHoc": {
            "dangHoc": in_progress_courses,
            "daHoanThanh": completed_courses,
            "chuaBatDau": not_started_courses,
        },
        "ketQuaKiemTra": {
            "tongDaDat": len(passed_quiz_ids),
            "tongChuaDat": len(failed_only_quiz_ids),
            "choHoanThanhQuiz": pending_quiz_lessons[:6],
            "baiKiemTraGanDay": [
                {
                    "maLanLam": int(a["maLanLam"]),
                    "maKhoaHoc": int(a["maKhoaHoc"]),
                    "tieuDeKhoaHoc": a["tieuDeKhoaHoc"],
                    "maBaiHoc": int(a["maBaiHoc"]),
                    "tieuDeBaiHoc": a["tieuDeBaiHoc"],
                    "maBaiKiemTra": int(a["maBaiKiemTra"]),
                    "tieuDeBaiKiemTra": a["tieuDeBaiKiemTra"],
                    "phienBan": int(a["phienBan"]),
                    "soCauDung": int(a["soCauDung"] or 0),
                    "tongCauHoi": int(a["tongCauHoi"] or 0),
                    "diemPhanTram": round(float(a["diemPhanTram"] or 0), 1),
                    "diemDatPhanTram": round(float(a["diemDatPhanTram"] or 0), 1),
                    "datYeuCau": bool(a["datYeuCau"]),
                    "soLanLam": attempts_count_by_quiz.get(int(a["maBaiKiemTra"]), 1),
                    "thoiDiemNop": _iso(a["thoiDiemNop"]),
                }
                for a in attempt_rows[:6]
            ],
        },
        "hoatDongGanDay": recent_activities,
        "goiYKhoaHoc": {
            "strategy": rec_result.strategy,
            "personalized": rec_result.personalized,
            "items": recommended_courses,
        },
        "tienIchVaChiTieu": {
            "soKhoaHocYeuThich": wishlist_count,
            "soPhuongThucThanhToan": saved_payment_methods_count,
            "soDonHangDaThanhToan": len(paid_orders),
            "chiTieuLive": net_live,
            "soDonLive": paid_count_by_env["LIVE"],
            "chiTieuSandbox": net_sandbox,
            "soDonSandbox": paid_count_by_env["SANDBOX"],
        },
    }
