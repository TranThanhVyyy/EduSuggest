import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import re
from typing import ClassVar

from config.config import BACKEND_DIR, get_settings
from config.context import request_id

SUCCESS = logging.INFO + 5
logging.addLevelName(SUCCESS, "SUCCESS")

_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._\-]+"), r"\1[REDACTED]"),
    (
        re.compile(
            r"(?i)([?&](?:vnp_token|vnp_SecureHash|vnp_secure_hash|access_token|refresh_token|token)=)[^&\s'\"]+"
        ),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r'(?i)(["\']?(?:vnp_token|vnp_SecureHash|vnp_secure_hash|tokenMaHoa|PAYMENT_TOKEN_ENCRYPTION_KEY|VNPAY_HASH_SECRET|SECRET_KEY|matKhau|password)["\']?\s*[:=]\s*["\']?)[^"\',\s}&]+'
        ),
        r"\1[REDACTED]",
    ),
)


def redact_sensitive_text(text: str) -> str:
    redacted = text
    for pattern, repl in _SECRET_PATTERNS:
        redacted = pattern.sub(repl, redacted)
    return redacted


class ContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = str(request_id.get() or "SYSTEM")
        return True


class OnlineExceptionFormatter(logging.Formatter):
    default_time_format: ClassVar[str] = "%Y-%m-%d %H:%M:%S"

    def format(self, record: logging.LogRecord) -> str:
        formatted = super().format(record)
        single_line = (
            formatted.replace("\r\n", " | ")
            .replace("\n", " | ")
            .replace("\r", " | ")
        )
        return redact_sensitive_text(single_line)


class WindowsSafeRotatingFileHandler(RotatingFileHandler):
    """RotatingFileHandler safe under Windows multi-process access.

    - Limits each log file to `maxBytes` (default 10 MB) with at most `backupCount` (default 5) backups.
    - Uses `delay=True` so processes that emit no log lines do not lock the file unnecessarily.
    - If another Windows process briefly holds the file handle during rollover, skips rollover cleanly
      instead of raising PermissionError and crashing the request or worker.
    """

    def doRollover(self) -> None:
        try:
            super().doRollover()
        except PermissionError:
            # Another process holds the handle on Windows; re-open cleanly and retry next cycle.
            if self.stream is None or self.stream.closed:
                self.stream = self._open()


def _level_from_name(level_name: str) -> int:
    level = logging.getLevelNamesMapping().get(level_name.upper())
    if level is None:
        raise ValueError(f"Invalid LOG_LEVEL: {level_name}")
    return level


def configure_logging() -> None:
    settings = get_settings()
    level = _level_from_name(settings.log_level)
    formatter = OnlineExceptionFormatter(
        "%(asctime)-15s - %(request_id)s - %(name)-5s - %(levelname)s - "
        "[%(filename)s:%(lineno)s - %(funcName)s()] - %(message)s"
    )
    context_filter = ContextFilter()
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    handlers = {
        getattr(handler, "_edusuggest_handler", None): handler
        for handler in root_logger.handlers
        if getattr(handler, "_edusuggest_handler", None)
    }

    console_handler = handlers.get("console")
    if console_handler is None:
        console_handler = logging.StreamHandler()
        console_handler._edusuggest_handler = "console"
        root_logger.addHandler(console_handler)

    # Allow process-specific override via SYSTEM_LOG_FILE while keeping 10 MB x 5 rotation.
    raw_log_file = os.environ.get("SYSTEM_LOG_FILE") or settings.system_log_file
    log_path = Path(raw_log_file)
    if not log_path.is_absolute():
        log_path = BACKEND_DIR / log_path
    log_path.parent.mkdir(parents=True, exist_ok=True)

    file_handler = handlers.get("file")
    if file_handler is None:
        file_handler = WindowsSafeRotatingFileHandler(
            log_path,
            maxBytes=settings.system_log_max_bytes,
            backupCount=settings.system_log_backup_count,
            encoding="utf-8",
            delay=True,
        )
        file_handler._edusuggest_handler = "file"
        root_logger.addHandler(file_handler)

    for handler in (console_handler, file_handler):
        handler.setLevel(level)
        handler.setFormatter(formatter)
        handler.addFilter(context_filter)

    # Keep SQLAlchemy Engine quiet (WARNING+) by default to prevent multi-hundred-MB SQL log bloat.
    # Warnings & errors are always preserved; opt-in SQL debug logging via LOG_SQL_QUERIES=True.
    sql_level = logging.INFO if settings.log_sql_queries else logging.WARNING
    logging.getLogger("sqlalchemy.engine.Engine").setLevel(sql_level)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)


configure_logging()
logger = logging.getLogger("app.fastapi")


def log_success(message: str, *args: object) -> None:
    logger.log(SUCCESS, message, *args)
