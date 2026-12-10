"""Private local video storage with object-storage-shaped interface, FFprobe verification,
license provenance metadata, short-lived HMAC stream tickets, and HTTP Range streaming.

Videos live strictly outside all StaticFiles mounts under:
    backend/private_storage/<db_name>/videos/<object_id>.mp4
    backend/private_storage/<db_name>/videos/<object_id>.json
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator

from fastapi import HTTPException, Request, UploadFile, status
from fastapi.responses import StreamingResponse

from config.config import BACKEND_DIR, get_settings

VIDEO_INTERNAL_SCHEME = "private://videos/"
MAX_PRIVATE_VIDEO_BYTES = 500 * 1024 * 1024  # 500 MB per uploaded lecture video
STREAM_TICKET_TTL_SECONDS = 600  # 10 minutes
STREAM_CHUNK_SIZE = 512 * 1024  # 512 KB streaming chunks

_OBJECT_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_SAFE_NAMESPACE_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")
_SUBTITLE_LANG_RE = re.compile(r"^[a-z]{2}$")
_SUBTITLE_LABELS = {"vi": "Tiếng Việt", "en": "Tiếng Anh"}


class PrivateVideoValidationError(ValueError):
    pass


class PrivateVideoNotFoundError(FileNotFoundError):
    pass


@dataclass(frozen=True)
class StoredPrivateVideo:
    reference: str
    object_id: str
    path: Path
    metadata: dict[str, Any]


def is_internal_video_reference(value: str | None) -> bool:
    return bool(value and value.startswith(VIDEO_INTERNAL_SCHEME))


def extract_video_object_id(reference: str) -> str:
    if not is_internal_video_reference(reference):
        raise PrivateVideoValidationError("Invalid internal video reference.")
    obj_id = reference[len(VIDEO_INTERNAL_SCHEME):].strip()
    if not _OBJECT_ID_RE.match(obj_id):
        raise PrivateVideoValidationError("Invalid private video object identifier.")
    return obj_id


def _video_storage_root(namespace: str) -> Path:
    ns = (namespace or "EduSuggest").strip()
    if not _SAFE_NAMESPACE_RE.match(ns):
        raise PrivateVideoValidationError("Invalid storage namespace.")
    base = (BACKEND_DIR / "private_storage").resolve()
    target = (base / ns / "videos").resolve()
    target.relative_to(base)
    target.mkdir(parents=True, exist_ok=True)
    return target


def find_ffmpeg_binary(name: str = "ffprobe") -> str | None:
    """Locate ffmpeg or ffprobe from PATH or WinGet Gyan.FFmpeg package directory."""
    found = shutil.which(name)
    if found:
        return found
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        pkg_root = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
        if pkg_root.exists():
            for exe in pkg_root.glob(f"Gyan.FFmpeg*/**/bin/{name}.exe"):
                if exe.is_file():
                    return str(exe)
    return None


def probe_video_file(file_path: Path) -> dict[str, Any]:
    """Verify video readability & extract exact metadata using FFprobe."""
    ffprobe = find_ffmpeg_binary("ffprobe")
    if not ffprobe:
        raise PrivateVideoValidationError("FFprobe is not available on this host.")
    cmd = [
        ffprobe,
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(file_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise PrivateVideoValidationError(f"FFprobe failed: {proc.stderr.strip()[:200]}")
    payload = json.loads(proc.stdout or "{}")
    streams = payload.get("streams") or []
    fmt = payload.get("format") or {}
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not v_stream:
        raise PrivateVideoValidationError("File contains no decodable video stream.")
    duration_raw = fmt.get("duration") or v_stream.get("duration")
    duration_sec = int(round(float(duration_raw))) if duration_raw else 0
    if duration_sec <= 0:
        raise PrivateVideoValidationError("Video duration could not be verified (> 0s required).")
    return {
        "duration_seconds": duration_sec,
        "video_codec": str(v_stream.get("codec_name") or ""),
        "audio_codec": str(a_stream.get("codec_name") or "") if a_stream else None,
        "width": int(v_stream.get("width") or 0),
        "height": int(v_stream.get("height") or 0),
        "bitrate_bps": int(fmt.get("bit_rate") or 0),
        "size_bytes": int(fmt.get("size") or file_path.stat().st_size),
        "format_name": str(fmt.get("format_name") or ""),
    }


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def find_existing_video_by_sha256(namespace: str, sha256_hex: str) -> StoredPrivateVideo | None:
    root = _video_storage_root(namespace)
    for meta_path in root.glob("*.json"):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if meta.get("sha256") == sha256_hex:
            obj_id = meta_path.stem
            vid_path = root / f"{obj_id}.mp4"
            if vid_path.is_file():
                return StoredPrivateVideo(
                    reference=f"{VIDEO_INTERNAL_SCHEME}{obj_id}",
                    object_id=obj_id,
                    path=vid_path,
                    metadata=meta,
                )
    return None


def store_local_video_file(
    namespace: str,
    source_path: Path,
    *,
    original_name: str,
    provenance: dict[str, Any] | None = None,
) -> StoredPrivateVideo:
    """Verify an MP4 file via FFprobe + SHA-256 deduplication and move/copy into private storage."""
    if not source_path.is_file():
        raise PrivateVideoValidationError("Source video file does not exist.")
    size = source_path.stat().st_size
    if size <= 0 or size > MAX_PRIVATE_VIDEO_BYTES:
        raise PrivateVideoValidationError(f"Video file size out of allowed bounds ({size} bytes).")
    # Check MP4/ISO-BMFF ftyp header
    with source_path.open("rb") as f:
        header = f.read(16)
    if b"ftyp" not in header:
        raise PrivateVideoValidationError("Uploaded/downloaded file is not a valid MP4 container.")

    probe = probe_video_file(source_path)
    sha256_hex = compute_sha256(source_path)

    existing = find_existing_video_by_sha256(namespace, sha256_hex)
    if existing is not None:
        return existing

    root = _video_storage_root(namespace)
    obj_id = uuid.uuid4().hex
    dest_video = (root / f"{obj_id}.mp4").resolve()
    dest_meta = (root / f"{obj_id}.json").resolve()
    dest_video.relative_to(root)
    dest_meta.relative_to(root)

    shutil.copy2(source_path, dest_video)
    meta = {
        "object_id": obj_id,
        "original_name": original_name,
        "content_type": "video/mp4",
        "sha256": sha256_hex,
        "stored_at": datetime.now(UTC).isoformat(),
        "probe": probe,
        "provenance": provenance or {},
    }
    dest_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return StoredPrivateVideo(
        reference=f"{VIDEO_INTERNAL_SCHEME}{obj_id}",
        object_id=obj_id,
        path=dest_video,
        metadata=meta,
    )


async def save_uploaded_private_video(
    namespace: str,
    upload: UploadFile,
    *,
    provenance: dict[str, Any] | None = None,
) -> StoredPrivateVideo:
    """Safely stream a provider MP4 upload to a temp file, validate via FFprobe, and store privately."""
    filename = Path(upload.filename or "lecture.mp4").name
    if not filename.lower().endswith(".mp4"):
        raise PrivateVideoValidationError("Chỉ chấp nhận tệp video định dạng MP4 (.mp4).")
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp_path = Path(tmp.name)
        total = 0
        try:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_PRIVATE_VIDEO_BYTES:
                    raise PrivateVideoValidationError("Tệp video vượt quá giới hạn dung lượng 500 MB.")
                tmp.write(chunk)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise
    try:
        return store_local_video_file(namespace, tmp_path, original_name=filename, provenance=provenance)
    finally:
        tmp_path.unlink(missing_ok=True)


def resolve_private_video(namespace: str, reference: str) -> StoredPrivateVideo:
    obj_id = extract_video_object_id(reference)
    root = _video_storage_root(namespace)
    vid_path = (root / f"{obj_id}.mp4").resolve()
    meta_path = (root / f"{obj_id}.json").resolve()
    vid_path.relative_to(root)
    if not vid_path.is_file():
        raise PrivateVideoNotFoundError(f"Private video '{obj_id}' not found.")
    meta: dict[str, Any] = {}
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            meta = {}
    return StoredPrivateVideo(reference=reference, object_id=obj_id, path=vid_path, metadata=meta)


def srt_to_webvtt(srt_text: str) -> str:
    """Convert standard SubRip (.srt) text cleanly into WebVTT (.vtt)."""
    cleaned = srt_text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    # Replace comma decimal separator in timestamps: 00:00:01,500 --> 00:00:04,000
    converted = re.sub(r"(\d{2}:\d{2}:\d{2}),(\d{3})", r"\1.\2", cleaned)
    if converted.strip().startswith("WEBVTT"):
        return converted.strip() + "\n"
    return "WEBVTT\n\n" + converted.strip() + "\n"


def store_video_subtitle(namespace: str, object_id: str, lang: str, raw_text: str) -> Path:
    if not _OBJECT_ID_RE.match(object_id):
        raise PrivateVideoValidationError("Invalid video object identifier.")
    norm_lang = (lang or "").strip().lower()
    if not _SUBTITLE_LANG_RE.match(norm_lang):
        raise PrivateVideoValidationError("Mã ngôn ngữ phụ đề không hợp lệ (chỉ chấp nhận mã 2 ký tự như 'vi', 'en').")
    root = _video_storage_root(namespace)
    sub_path = (root / f"{object_id}.{norm_lang}.vtt").resolve()
    sub_path.relative_to(root)
    vtt_text = srt_to_webvtt(raw_text)
    sub_path.write_text(vtt_text, encoding="utf-8")
    return sub_path


def list_video_subtitles(namespace: str, object_id: str) -> list[dict[str, str]]:
    if not _OBJECT_ID_RE.match(object_id):
        return []
    root = _video_storage_root(namespace)
    items = []
    for p in sorted(root.glob(f"{object_id}.*.vtt")):
        parts = p.name.split(".")
        if len(parts) == 3 and _SUBTITLE_LANG_RE.match(parts[1]):
            lang = parts[1]
            items.append({"lang": lang, "label": _SUBTITLE_LABELS.get(lang, lang.upper())})
    return items


def resolve_video_subtitle(namespace: str, object_id: str, lang: str) -> Path:
    if not _OBJECT_ID_RE.match(object_id):
        raise PrivateVideoValidationError("Invalid video object identifier.")
    norm_lang = (lang or "").strip().lower()
    if not _SUBTITLE_LANG_RE.match(norm_lang):
        raise PrivateVideoValidationError("Invalid subtitle language.")
    root = _video_storage_root(namespace)
    sub_path = (root / f"{object_id}.{norm_lang}.vtt").resolve()
    sub_path.relative_to(root)
    if not sub_path.is_file():
        raise PrivateVideoNotFoundError(f"Subtitle '{norm_lang}' not found.")
    return sub_path


def get_safe_video_attribution(namespace: str, reference: str | None) -> dict[str, Any] | None:
    """Return safe public attribution + probe summary + available subtitles without exposing local paths."""
    if not is_internal_video_reference(reference):
        return None
    try:
        stored = resolve_private_video(namespace, reference or "")
    except Exception:
        return None
    prov = stored.metadata.get("provenance") or {}
    probe = stored.metadata.get("probe") or {}
    return {
        "author": prov.get("author"),
        "organization": prov.get("organization"),
        "sourcePage": prov.get("source_page"),
        "license": prov.get("license"),
        "usageTerms": prov.get("usage_terms"),
        "verifiedDate": prov.get("verified_date"),
        "durationSeconds": probe.get("duration_seconds"),
        "resolution": f"{probe.get('width')}x{probe.get('height')}" if probe.get("width") and probe.get("height") else None,
        "videoCodec": probe.get("video_codec"),
        "subtitles": list_video_subtitles(namespace, stored.object_id),
    }


def _ticket_secret() -> bytes:
    secret = get_settings().secret_key.get_secret_value().encode("utf-8")
    return hashlib.sha256(b"EduSuggest-UTE-VideoStreamTicket-v1:" + secret).digest()


def issue_video_stream_ticket(
    *,
    user_id: int,
    role: str = "USER",
    lesson_id: int,
    object_id: str,
    namespace: str,
    ttl_seconds: int = STREAM_TICKET_TTL_SECONDS,
) -> tuple[str, int]:
    """Issue a short-lived HMAC-signed stream ticket (NEVER puts long-lived JWT in URL)."""
    exp = int(time.time()) + ttl_seconds
    payload = json.dumps(
        {"u": int(user_id), "r": str(role).upper(), "l": int(lesson_id), "o": object_id, "n": namespace, "exp": exp},
        separators=(",", ":"),
    ).encode("utf-8")
    b64 = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
    sig = hmac.new(_ticket_secret(), b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}", exp


def verify_video_stream_ticket(ticket: str, *, expected_lesson_id: int) -> dict[str, Any]:
    if not ticket or "." not in ticket:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Vé phát video không hợp lệ.")
    b64, sig = ticket.split(".", 1)
    expected_sig = hmac.new(_ticket_secret(), b64.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Chữ ký vé phát video không hợp lệ.")
    padded = b64 + "=" * (-len(b64) % 4)
    try:
        data = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Vé phát video bị lỗi định dạng.") from exc
    if int(data.get("exp") or 0) < int(time.time()):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Vé phát video đã hết hạn, vui lòng tải lại bài học.")
    if int(data.get("l") or -1) != int(expected_lesson_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Vé phát video không khớp bài học.")
    return data


def _file_range_iterator(path: Path, start: int, length: int) -> Iterator[bytes]:
    remaining = length
    with path.open("rb") as f:
        f.seek(start)
        while remaining > 0:
            chunk = f.read(min(STREAM_CHUNK_SIZE, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def build_range_video_response(request: Request, video_path: Path) -> StreamingResponse:
    """Serve MP4 with full RFC 7233 HTTP Range Request support (206 Partial Content)."""
    file_size = video_path.stat().st_size
    range_header = request.headers.get("range")
    base_headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
    }
    if not range_header:
        return StreamingResponse(
            _file_range_iterator(video_path, 0, file_size),
            status_code=status.HTTP_200_OK,
            media_type="video/mp4",
            headers={**base_headers, "Content-Length": str(file_size)},
        )

    m = _RANGE_RE.match(range_header.strip())
    if not m:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            headers={"Content-Range": f"bytes */{file_size}"},
        )
    start_str, end_str = m.group(1), m.group(2)
    if start_str == "" and end_str == "":
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            headers={"Content-Range": f"bytes */{file_size}"},
        )
    if start_str == "":
        suffix_len = int(end_str)
        start = max(0, file_size - suffix_len)
        end = file_size - 1
    else:
        start = int(start_str)
        end = int(end_str) if end_str != "" else file_size - 1
    if start >= file_size or end < start:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            headers={"Content-Range": f"bytes */{file_size}"},
        )
    end = min(end, file_size - 1)
    content_length = end - start + 1
    return StreamingResponse(
        _file_range_iterator(video_path, start, content_length),
        status_code=status.HTTP_206_PARTIAL_CONTENT,
        media_type="video/mp4",
        headers={
            **base_headers,
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Content-Length": str(content_length),
        },
    )
