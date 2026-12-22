"""GĐ7.4 Course Content Similarity Detection Service (TF-IDF + Cosine Similarity).

Independent from personalized recommendation_service.py.
Uses ONLY academic content fields (never price, provider identity, revenue, or enrollments).
"""
from __future__ import annotations

import html
import math
import re
import threading
import time
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

ALGORITHM_VERSION = "tfidf-cosine-field-weighted-v1.0"

FIELD_WEIGHTS: dict[str, float] = {
    "title": 0.30,
    "description": 0.20,
    "objectives": 0.15,
    "curriculum": 0.25,
    "outcomes": 0.10,
}

FIELD_LABELS_VI: dict[str, str] = {
    "title": "Tiêu đề khóa học",
    "description": "Mô tả khóa học",
    "objectives": "Mục tiêu & kiến thức tiên quyết",
    "curriculum": "Chương trình bài học",
    "outcomes": "Kết quả đạt được",
}

THRESHOLDS = {
    "related": 0.60,
    "high": 0.75,
    "duplicateReview": 0.90,
}

_TAG_RE = re.compile(r"<[^>]+>")
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_TOKEN_RE = re.compile(r"[a-z0-9_àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]+", re.UNICODE)

# Preserve critical technical terms before punctuation stripping
_TECH_REPLACEMENTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bc\+\+", re.IGNORECASE), " cpp "),
    (re.compile(r"\bc#", re.IGNORECASE), " csharp "),
    (re.compile(r"\.net\b", re.IGNORECASE), " dotnet "),
    (re.compile(r"\bnode\.?js\b", re.IGNORECASE), " nodejs "),
    (re.compile(r"\bvue\.?js\b", re.IGNORECASE), " vuejs "),
    (re.compile(r"\bnext\.?js\b", re.IGNORECASE), " nextjs "),
    (re.compile(r"\breact\s+native\b", re.IGNORECASE), " react_native "),
    (re.compile(r"\brest\s+api\b", re.IGNORECASE), " rest_api "),
    (re.compile(r"\bspring\s+boot\b", re.IGNORECASE), " spring_boot "),
    (re.compile(r"\bui\s*/\s*ux\b", re.IGNORECASE), " uiux "),
    (re.compile(r"\bci\s*/\s*cd\b", re.IGNORECASE), " cicd "),
    (re.compile(r"\bpower\s+bi\b", re.IGNORECASE), " power_bi "),
    (re.compile(r"\bmachine\s+learning\b", re.IGNORECASE), " machine_learning "),
    (re.compile(r"\bdeep\s+learning\b", re.IGNORECASE), " deep_learning "),
    (re.compile(r"\bcomputer\s+vision\b", re.IGNORECASE), " computer_vision "),
)

# Generic boilerplate instructional phrases that must NOT inflate similarity scores
_BOILERPLATE_RE = re.compile(
    r"(?:"
    r"nền tảng và thiết lập|"
    r"thực hành có hướng dẫn|"
    r"bài toán tích hợp và đánh giá|"
    r"mục tiêu bài học|"
    r"kiến thức trọng tâm|"
    r"thực hành gợi ý|"
    r"nguồn học liệu mở|"
    r"sau khi hoàn thành|"
    r"khóa học cung cấp|"
    r"giúp học viên hiểu rõ bản chất và thực hành|"
    r"học viên đã có kiến thức nền tảng|"
    r"đã nắm vững kiến thức nhập môn"
    r")",
    re.IGNORECASE,
)

_STOP_WORDS = frozenset({
    # English
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "into",
    "is", "it", "of", "on", "or", "that", "the", "this", "to", "was", "with", "using",
    # Vietnamese
    "va", "và", "la", "là", "cua", "của", "cho", "trong", "các", "cac", "nhung", "những",
    "voi", "với", "duoc", "được", "co", "có", "mot", "một", "nhieu", "nhiều", "tren", "trên",
    "duoi", "dưới", "ve", "về", "tai", "tại", "khi", "den", "đến", "theo", "nhu", "như",
    "da", "đã", "dang", "đang", "se", "sẽ", "can", "cần", "hoc", "học", "khoa", "khóa",
    "bai", "bài", "mon", "môn", "noi", "nội", "dung", "nguoi", "người", "dung", "dùng",
    "vien", "viên", "tu", "từ", "ban", "bản", "trinh", "trình", "giup", "giúp", "cach", "cách",
    "thuc", "thực", "hanh", "hành", "ung", "ứng", "qua", "cac", "khac", "khác", "nhau",
    "sau", "truoc", "trước", "giua", "giữa", "cung", "cùng", "bo", "bộ", "phan", "phần",
})


def tokenize_academic_text(value: str | None) -> list[str]:
    """Normalize Vietnamese + English technical text while preserving key tech terms and stripping boilerplate."""
    if not value:
        return []
    cleaned = html.unescape(value)
    cleaned = _TAG_RE.sub(" ", cleaned)
    cleaned = _URL_RE.sub(" ", cleaned)
    cleaned = unicodedata.normalize("NFC", cleaned).casefold()
    cleaned = _BOILERPLATE_RE.sub(" ", cleaned)
    for pattern, repl in _TECH_REPLACEMENTS:
        cleaned = pattern.sub(repl, cleaned)
    tokens = [
        tok for tok in _TOKEN_RE.findall(cleaned)
        if len(tok) >= 2 and tok not in _STOP_WORDS and not tok.isdigit()
    ]
    return tokens


def _l2_normalize(vec: dict[str, float]) -> dict[str, float]:
    norm_sq = sum(v * v for v in vec.values())
    if norm_sq <= 0.0 or not math.isfinite(norm_sq):
        return {}
    inv = 1.0 / math.sqrt(norm_sq)
    return {k: v * inv for k, v in vec.items()}


def _dot(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    if len(a) > len(b):
        a, b = b, a
    total = sum(v * b[k] for k, v in a.items() if k in b)
    if not math.isfinite(total):
        return 0.0
    return max(0.0, min(1.0, total))


def _tfidf_vector(tokens: list[str], idf: dict[str, float], default_idf: float) -> dict[str, float]:
    if not tokens:
        return {}
    counts = Counter(tokens)
    raw = {t: (1.0 + math.log(cnt)) * idf.get(t, default_idf) for t, cnt in counts.items()}
    return _l2_normalize(raw)


def _combine_field_vectors(
    field_vecs: dict[str, dict[str, float]],
    weights: dict[str, float],
) -> dict[str, float]:
    active_weight_sum = sum(w for f, w in weights.items() if field_vecs.get(f))
    if active_weight_sum <= 0.0:
        return {}
    combined: dict[str, float] = {}
    for f, w in weights.items():
        vec = field_vecs.get(f)
        if not vec or w <= 0.0:
            continue
        norm_w = w / active_weight_sum
        for term, val in vec.items():
            combined[term] = combined.get(term, 0.0) + norm_w * val
    return _l2_normalize(combined)


@dataclass(frozen=True)
class _CorpusCourseDoc:
    course_id: int
    provider_id: int
    provider_user_id: int | None
    title: str
    category_name: str | None
    level: str | None
    review_status: str
    visibility: str
    lesson_count: int
    field_vecs: dict[str, dict[str, float]]
    unweighted_vec: dict[str, float]

    @property
    def is_public(self) -> bool:
        return self.review_status == "APPROVED" and self.visibility == "VISIBLE"


@dataclass(frozen=True)
class _SimilarityCorpusCacheEntry:
    owner_provider_id: int
    fingerprint: str
    idf: dict[str, float]
    default_idf: float
    docs: tuple[_CorpusCourseDoc, ...]
    doc_by_id: dict[int, _CorpusCourseDoc]


_CACHE_LOCK = threading.RLock()
_MAX_CACHED_ENTRIES = 64
_SIMILARITY_CACHE: dict[str, _SimilarityCorpusCacheEntry] = {}
_CACHE_STATS: dict[str, int] = {"hits": 0, "misses": 0}


def get_similarity_cache_stats() -> dict[str, int]:
    with _CACHE_LOCK:
        return {**_CACHE_STATS, "entries": len(_SIMILARITY_CACHE)}


def _cache_key(db_key: str, owner_provider_id: int) -> str:
    return f"{db_key}:provider:{owner_provider_id}"


def invalidate_similarity_cache(
    db_name: str | None = None,
    provider_id: int | None = None,
) -> None:
    with _CACHE_LOCK:
        if db_name is None and provider_id is None:
            _SIMILARITY_CACHE.clear()
            return
        for k in list(_SIMILARITY_CACHE.keys()):
            db_match = db_name is None or k.startswith(f"{db_name}:") or k == db_name
            prov_match = provider_id is None or k.endswith(f":provider:{provider_id}")
            if db_match and prov_match:
                _SIMILARITY_CACHE.pop(k, None)


def _current_db_key(db: Session) -> str:
    try:
        db_name = str(db.execute(text("SELECT current_database()")).scalar_one() or "default")
    except Exception:
        db_name = "default"
    return db_name


def resolve_provider_id_for_user(db: Session, user_id: int) -> int | None:
    row = db.execute(
        text('SELECT "maNhaCungCap" FROM "NhaCungCapKhoaHoc" WHERE "maNguoiDung" = :uid'),
        {"uid": user_id},
    ).scalar()
    return int(row) if row is not None else None


def _compute_corpus_fingerprint(db: Session, owner_provider_id: int) -> str:
    row = db.execute(
        text("""
            SELECT
                COALESCE(md5(string_agg(
                    k."maKhoaHoc"::text || '|' ||
                    COALESCE(k."tieuDe", '') || '|' ||
                    COALESCE(k."moTa", '') || '|' ||
                    COALESCE(k."mucTieu", '') || '|' ||
                    COALESCE(k."kienThucTienQuyet", '') || '|' ||
                    COALESCE(k."ketQuaDatDuoc", '') || '|' ||
                    COALESCE(k."trangThaiDuyet", '') || '|' ||
                    COALESCE(k."trangThaiHienThi", '')
                , E'\n' ORDER BY k."maKhoaHoc")), 'empty') AS course_hash,
                COALESCE((
                    SELECT md5(string_agg(
                        b."maBaiHoc"::text || '|' || b."maKhoaHoc"::text || '|' ||
                        COALESCE(b."tieuDe", '') || '|' || LEFT(COALESCE(b."noiDung", ''), 300)
                    , E'\n' ORDER BY b."maBaiHoc"))
                    FROM "BaiHoc" b
                    JOIN "KhoaHoc" k2 ON k2."maKhoaHoc" = b."maKhoaHoc"
                    WHERE k2."maNhaCungCap" = :pid
                ), 'empty') AS lesson_hash
            FROM "KhoaHoc" k
            WHERE k."maNhaCungCap" = :pid
        """),
        {"pid": owner_provider_id},
    ).mappings().first()
    return f"{row['course_hash']}:{row['lesson_hash']}"


def _load_or_build_corpus(db: Session, owner_provider_id: int) -> _SimilarityCorpusCacheEntry:
    db_key = _current_db_key(db)
    ckey = _cache_key(db_key, owner_provider_id)
    fingerprint = _compute_corpus_fingerprint(db, owner_provider_id)
    with _CACHE_LOCK:
        entry = _SIMILARITY_CACHE.get(ckey)
        if entry is not None and entry.fingerprint == fingerprint:
            _CACHE_STATS["hits"] += 1
            return entry

    course_rows = db.execute(
        text("""
            SELECT k."maKhoaHoc", k."maNhaCungCap", ncc."maNguoiDung" AS "providerUserId",
                   k."tieuDe", k."moTa", k."mucTieu", k."kienThucTienQuyet", k."ketQuaDatDuoc",
                   k."trinhDo", k."trangThaiDuyet", k."trangThaiHienThi",
                   dm."tenDanhMuc"
            FROM "KhoaHoc" k
            LEFT JOIN "NhaCungCapKhoaHoc" ncc ON ncc."maNhaCungCap" = k."maNhaCungCap"
            LEFT JOIN "DanhMuc" dm ON dm."maDanhMuc" = k."maDanhMuc"
            WHERE k."maNhaCungCap" = :pid
            ORDER BY k."maKhoaHoc" ASC
        """),
        {"pid": owner_provider_id},
    ).mappings().all()

    lesson_rows = db.execute(
        text("""
            SELECT b."maKhoaHoc", b."tieuDe", LEFT(COALESCE(b."noiDung", ''), 400) AS "noiDungSnippet"
            FROM "BaiHoc" b
            JOIN "KhoaHoc" k ON k."maKhoaHoc" = b."maKhoaHoc"
            WHERE k."maNhaCungCap" = :pid
            ORDER BY b."maKhoaHoc" ASC, b."thuTu" ASC
        """),
        {"pid": owner_provider_id},
    ).mappings().all()

    lessons_by_course: dict[int, list[str]] = {}
    lesson_count_by_course: dict[int, int] = {}
    for lr in lesson_rows:
        cid = int(lr["maKhoaHoc"])
        lesson_count_by_course[cid] = lesson_count_by_course.get(cid, 0) + 1
        lessons_by_course.setdefault(cid, []).append(f"{lr['tieuDe'] or ''} {lr['noiDungSnippet'] or ''}")

    # 1. Tokenize ONLY this provider's courses and compute owner-scoped document frequency (DF)
    raw_fields_by_cid: dict[int, dict[str, list[str]]] = {}
    df: Counter[str] = Counter()
    for cr in course_rows:
        cid = int(cr["maKhoaHoc"])
        fields_tokens = {
            "title": tokenize_academic_text(cr["tieuDe"]),
            "description": tokenize_academic_text(cr["moTa"]),
            "objectives": tokenize_academic_text(f"{cr['mucTieu'] or ''} {cr['kienThucTienQuyet'] or ''}"),
            "curriculum": tokenize_academic_text(" ".join(lessons_by_course.get(cid, []))),
            "outcomes": tokenize_academic_text(cr["ketQuaDatDuoc"]),
        }
        raw_fields_by_cid[cid] = fields_tokens
        doc_unique_terms = set()
        for toks in fields_tokens.values():
            doc_unique_terms.update(toks)
        for term in doc_unique_terms:
            df[term] += 1

    n_docs = max(len(course_rows), 1)
    idf = {term: math.log((n_docs + 1.0) / (freq + 1.0)) + 1.0 for term, freq in df.items()}
    default_idf = math.log((n_docs + 1.0) / 1.0) + 1.0

    # 2. Vectorize every course belonging to this provider
    docs: list[_CorpusCourseDoc] = []
    doc_by_id: dict[int, _CorpusCourseDoc] = {}
    for cr in course_rows:
        cid = int(cr["maKhoaHoc"])
        ftoks = raw_fields_by_cid[cid]
        fvecs = {f: _tfidf_vector(ftoks[f], idf, default_idf) for f in FIELD_WEIGHTS}
        all_tokens: list[str] = []
        for f in FIELD_WEIGHTS:
            all_tokens.extend(ftoks[f])
        unweighted = _tfidf_vector(all_tokens, idf, default_idf)
        doc = _CorpusCourseDoc(
            course_id=cid,
            provider_id=int(cr["maNhaCungCap"]),
            provider_user_id=int(cr["providerUserId"]) if cr["providerUserId"] is not None else None,
            title=str(cr["tieuDe"] or ""),
            category_name=cr["tenDanhMuc"],
            level=cr["trinhDo"],
            review_status=str(cr["trangThaiDuyet"] or ""),
            visibility=str(cr["trangThaiHienThi"] or ""),
            lesson_count=lesson_count_by_course.get(cid, 0),
            field_vecs=fvecs,
            unweighted_vec=unweighted,
        )
        docs.append(doc)
        doc_by_id[cid] = doc

    built = _SimilarityCorpusCacheEntry(
        owner_provider_id=owner_provider_id,
        fingerprint=fingerprint,
        idf=idf,
        default_idf=default_idf,
        docs=tuple(docs),
        doc_by_id=doc_by_id,
    )
    with _CACHE_LOCK:
        _CACHE_STATS["misses"] += 1
        if len(_SIMILARITY_CACHE) >= _MAX_CACHED_ENTRIES and ckey not in _SIMILARITY_CACHE:
            _SIMILARITY_CACHE.pop(next(iter(_SIMILARITY_CACHE)))
        _SIMILARITY_CACHE[ckey] = built
    return built


def _classify_warning(max_score: float, viewer_role: str = "PROVIDER") -> tuple[str, str]:
    is_reviewer = viewer_role in ("EXPERT", "ADMIN")
    if max_score >= THRESHOLDS["duplicateReview"]:
        msg = (
            "Khóa học này có nội dung rất giống một khóa học khác cùng Nhà phát triển. Chuyên gia nên đối chiếu để tránh đăng tải trùng lặp."
            if is_reviewer
            else "Khóa học này có nội dung tương tự một khóa học bạn đã tạo. Vui lòng kiểm tra để tránh đăng tải trùng lặp."
        )
        return ("DUPLICATE_REVIEW", msg)
    if max_score >= THRESHOLDS["high"]:
        msg = (
            "Khóa học này có nội dung tương tự một khóa học khác cùng Nhà phát triển. Chuyên gia nên kiểm tra để tránh đăng tải trùng lặp."
            if is_reviewer
            else "Khóa học này có nội dung tương tự một khóa học bạn đã tạo. Vui lòng kiểm tra để tránh đăng tải trùng lặp."
        )
        return ("HIGH", msg)
    if max_score >= THRESHOLDS["related"]:
        msg = (
            "Có khóa học liên quan trong danh sách khóa học của Nhà phát triển này (60% – 74%)."
            if is_reviewer
            else "Có khóa học liên quan trong danh sách khóa học bạn đã tạo (60% – 74%). Bạn nên rà soát để tránh trùng lặp nội dung."
        )
        return ("RELATED", msg)
    msg = (
        "Không phát hiện khóa học có nội dung tương đồng cao trong danh sách khóa học của Nhà phát triển này."
        if is_reviewer
        else "Không phát hiện khóa học có nội dung tương đồng cao trong danh sách khóa học của bạn."
    )
    return ("NONE", msg)


def evaluate_course_similarity(
    db: Session,
    *,
    viewer_role: str,
    viewer_user_id: int | None,
    owner_provider_id: int | None = None,
    exclude_course_id: int | None = None,
    title: str | None = None,
    description: str | None = None,
    objectives: str | None = None,
    prerequisites: str | None = None,
    outcomes: str | None = None,
    lessons: list[dict[str, Any]] | None = None,
    top_k: int = 5,
    mode: str = "weighted",
    min_display_score: float = 0.25,
) -> dict[str, Any]:
    """Compute TF-IDF + Cosine Similarity strictly within a single provider's own courses."""
    t0 = time.perf_counter()

    resolved_provider_id = owner_provider_id
    if resolved_provider_id is None and viewer_user_id is not None:
        resolved_provider_id = resolve_provider_id_for_user(db, viewer_user_id)

    no_other_msg = (
        "Nhà phát triển chưa có khóa học khác để đối chiếu nội dung."
        if viewer_role in ("EXPERT", "ADMIN")
        else "Bạn chưa có khóa học khác để đối chiếu nội dung."
    )

    if resolved_provider_id is None:
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "algorithmVersion": ALGORITHM_VERSION,
            "scope": "OWNER_ONLY",
            "ownerProviderId": None,
            "mode": mode,
            "warningLevel": "NONE",
            "warningMessage": no_other_msg,
            "maxScore": 0.0,
            "maxScorePercent": 0.0,
            "thresholds": THRESHOLDS,
            "weights": FIELD_WEIGHTS,
            "matches": [],
            "hiddenSimilarCount": 0,
            "hasHiddenSimilar": False,
            "hasComparableCourses": False,
            "comparedCourseCount": 0,
            "evaluatedCorpusSize": 0,
            "latencyMs": elapsed_ms,
        }

    corpus = _load_or_build_corpus(db, resolved_provider_id)
    comparable_docs = [
        doc for doc in corpus.docs
        if exclude_course_id is None or doc.course_id != exclude_course_id
    ]
    compared_count = len(comparable_docs)

    if compared_count == 0:
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "algorithmVersion": ALGORITHM_VERSION,
            "scope": "OWNER_ONLY",
            "ownerProviderId": resolved_provider_id,
            "mode": mode,
            "warningLevel": "NONE",
            "warningMessage": no_other_msg,
            "maxScore": 0.0,
            "maxScorePercent": 0.0,
            "thresholds": THRESHOLDS,
            "weights": FIELD_WEIGHTS,
            "matches": [],
            "hiddenSimilarCount": 0,
            "hasHiddenSimilar": False,
            "hasComparableCourses": False,
            "comparedCourseCount": 0,
            "evaluatedCorpusSize": 0,
            "latencyMs": elapsed_ms,
        }

    lesson_texts = [
        f"{l.get('tieuDe') or ''} {str(l.get('noiDung') or '')[:400]}"
        for l in (lessons or [])
        if isinstance(l, dict)
    ]
    q_tokens = {
        "title": tokenize_academic_text(title),
        "description": tokenize_academic_text(description),
        "objectives": tokenize_academic_text(f"{objectives or ''} {prerequisites or ''}"),
        "curriculum": tokenize_academic_text(" ".join(lesson_texts)),
        "outcomes": tokenize_academic_text(outcomes),
    }

    total_q_tokens = sum(len(v) for v in q_tokens.values())
    if total_q_tokens == 0:
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "algorithmVersion": ALGORITHM_VERSION,
            "scope": "OWNER_ONLY",
            "ownerProviderId": resolved_provider_id,
            "mode": mode,
            "warningLevel": "NONE",
            "warningMessage": "Chưa đủ nội dung học thuật để đối chiếu trùng lặp.",
            "maxScore": 0.0,
            "maxScorePercent": 0.0,
            "thresholds": THRESHOLDS,
            "weights": FIELD_WEIGHTS,
            "matches": [],
            "hiddenSimilarCount": 0,
            "hasHiddenSimilar": False,
            "hasComparableCourses": True,
            "comparedCourseCount": compared_count,
            "evaluatedCorpusSize": compared_count,
            "latencyMs": elapsed_ms,
        }

    q_field_vecs = {f: _tfidf_vector(q_tokens[f], corpus.idf, corpus.default_idf) for f in FIELD_WEIGHTS}
    all_q_tokens: list[str] = []
    for f in FIELD_WEIGHTS:
        all_q_tokens.extend(q_tokens[f])
    q_unweighted = _tfidf_vector(all_q_tokens, corpus.idf, corpus.default_idf)

    # Determine active weights based on populated query fields so partial drafts are scored fairly
    active_fields = [f for f, v in q_field_vecs.items() if v]
    active_weights = {f: FIELD_WEIGHTS[f] for f in active_fields}
    q_composite = _combine_field_vectors(q_field_vecs, active_weights)

    scored_all: list[tuple[float, _CorpusCourseDoc, dict[str, float], list[str]]] = []
    for doc in comparable_docs:
        if mode == "unweighted":
            score = _dot(q_unweighted, doc.unweighted_vec)
        else:
            # Score using shared active fields (avoids penalizing drafts without lessons yet)
            doc_composite = _combine_field_vectors(doc.field_vecs, active_weights)
            score = _dot(q_composite, doc_composite)

        if score < min_display_score:
            continue

        field_scores = {
            f: round(_dot(q_field_vecs[f], doc.field_vecs[f]), 4)
            for f in active_fields
            if doc.field_vecs.get(f)
        }
        # Shared high-IDF terms explaining WHY the two courses matched
        doc_terms = doc.unweighted_vec
        shared = sorted(
            ((k, q_unweighted[k] * doc_terms[k]) for k in q_unweighted if k in doc_terms),
            key=lambda x: x[1],
            reverse=True,
        )
        top_terms = [t for t, _ in shared[:6]]
        scored_all.append((score, doc, field_scores, top_terms))

    scored_all.sort(key=lambda x: x[0], reverse=True)

    visible_matches: list[dict[str, Any]] = []
    max_score = 0.0
    max_items = max(1, min(top_k, 10))

    for score, doc, field_scores, top_terms in scored_all:
        if score > max_score:
            max_score = score
        if len(visible_matches) >= max_items:
            continue

        matched_components = [
            {
                "field": f,
                "label": FIELD_LABELS_VI[f],
                "score": round(fscore, 4),
                "scorePercent": round(fscore * 100, 1),
            }
            for f, fscore in sorted(field_scores.items(), key=lambda x: x[1], reverse=True)
            if fscore >= 0.25
        ]
        is_own = bool(viewer_user_id is not None and doc.provider_user_id == viewer_user_id)
        visible_matches.append({
            "maKhoaHoc": doc.course_id,
            "tieuDe": doc.title,
            "tenDanhMuc": doc.category_name,
            "trinhDo": doc.level,
            "soBaiHoc": doc.lesson_count,
            "isPublic": doc.is_public,
            "isOwnCourse": is_own,
            "trangThaiDuyet": doc.review_status,
            "trangThaiHienThi": doc.visibility,
            "score": round(score, 4),
            "scorePercent": round(score * 100, 1),
            "matchedComponents": matched_components,
            "sharedKeywords": top_terms,
            "publicUrl": f"/courses/{doc.course_id}" if doc.is_public else None,
            "editUrl": f"/provider/courses/{doc.course_id}/edit" if viewer_role == "PROVIDER" else None,
        })

    warning_level, warning_message = _classify_warning(max_score, viewer_role=viewer_role)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    return {
        "algorithmVersion": ALGORITHM_VERSION,
        "scope": "OWNER_ONLY",
        "ownerProviderId": resolved_provider_id,
        "mode": mode,
        "warningLevel": warning_level,
        "warningMessage": warning_message,
        "maxScore": round(max_score, 4),
        "maxScorePercent": round(max_score * 100, 1),
        "thresholds": THRESHOLDS,
        "weights": FIELD_WEIGHTS,
        "matches": visible_matches,
        "hiddenSimilarCount": 0,
        "hasHiddenSimilar": False,
        "hasComparableCourses": True,
        "comparedCourseCount": compared_count,
        "evaluatedCorpusSize": compared_count,
        "latencyMs": elapsed_ms,
    }


def evaluate_existing_course_similarity(
    db: Session,
    course_id: int,
    *,
    viewer_role: str,
    viewer_user_id: int | None,
    top_k: int = 5,
) -> dict[str, Any]:
    row = db.execute(
        text("""
            SELECT "maKhoaHoc", "maNhaCungCap", "tieuDe", "moTa", "mucTieu", "kienThucTienQuyet", "ketQuaDatDuoc"
            FROM "KhoaHoc"
            WHERE "maKhoaHoc" = :cid
        """),
        {"cid": course_id},
    ).mappings().first()
    if not row:
        from service.workflow_service import WorkflowNotFoundError
        raise WorkflowNotFoundError("Không tìm thấy khóa học.")

    lrows = db.execute(
        text("""
            SELECT "tieuDe", "noiDung" FROM "BaiHoc" WHERE "maKhoaHoc" = :cid ORDER BY "thuTu" ASC
        """),
        {"cid": course_id},
    ).mappings().all()

    return evaluate_course_similarity(
        db,
        viewer_role=viewer_role,
        viewer_user_id=viewer_user_id,
        owner_provider_id=int(row["maNhaCungCap"]),
        exclude_course_id=course_id,
        title=row["tieuDe"],
        description=row["moTa"],
        objectives=row["mucTieu"],
        prerequisites=row["kienThucTienQuyet"],
        outcomes=row["ketQuaDatDuoc"],
        lessons=[dict(l) for l in lrows],
        top_k=top_k,
    )
