"""Centralized logging configuration with healthcare PII/PHI redaction for MedVision backend."""

import logging
import re
import sys

from app.core.config import settings

_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_QUERY_SECRET_RE = re.compile(
    r"([?&](?:q|citizen_id|insurance_number|password|token|access_token)=)([^&\s]+)",
    re.IGNORECASE,
)
_BHYT_TOKEN_RE = re.compile(r"\b[A-Za-z]{2}\d{12,13}\b")
_CCCD_TOKEN_RE = re.compile(r"\b\d{9,12}\b")


def redact_pii(text: str) -> str:
    redacted = _BEARER_RE.sub(r"\1[REDACTED]", text)
    redacted = _QUERY_SECRET_RE.sub(r"\1[REDACTED]", redacted)
    redacted = _BHYT_TOKEN_RE.sub("[REDACTED_BHYT]", redacted)
    redacted = _CCCD_TOKEN_RE.sub("[REDACTED_ID]", redacted)
    return redacted


class PiiRedactingFilter(logging.Filter):
    """Scrubs CCCD/CMND, BHYT, query secrets, and Bearer tokens before log emission."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            record.msg = redact_pii(rendered)
            record.args = ()
        except (TypeError, ValueError):
            record.msg = "[REDACTED_UNFORMATTABLE_LOG]"
            record.args = ()
        return True


def setup_logging() -> None:
    """Configure structured logging with automatic PII/PHI redaction."""
    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        format=log_format,
        datefmt=date_format,
        stream=sys.stdout,
    )

    pii_filter = PiiRedactingFilter()
    root_logger = logging.getLogger()
    root_logger.addFilter(pii_filter)
    for handler in root_logger.handlers:
        handler.addFilter(pii_filter)

    # Suppress raw URL access logs & SQL parameter dumps to prevent PII leakage
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
