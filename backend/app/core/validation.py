"""Vietnamese healthcare boundary validators (Phone, CCCD/CMND, BHYT, Birth Date, Decimal limits)."""
import re
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.core.config import settings

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
MIN_BIRTH_DATE = date(1900, 1, 1)
MAX_MONETARY_AMOUNT = Decimal("999999999999.99")

_PHONE_RE = re.compile(r"^0[1-9]\d{8,9}$")
_CCCD_PROD_RE = re.compile(r"^(\d{9}|\d{12})$")
_CCCD_SYNTHETIC_DEV_RE = re.compile(r"^(TEST|GUARD|DEMO)-[A-Z0-9-]{3,24}$")
_BHYT_PROD_RE = re.compile(r"^([A-Z]{2}\d{13}|\d{10})$")
_BHYT_DEV_EXTRA_RE = re.compile(r"^([A-Z]{2}\d{12}|(TEST|BHYT)-[A-Z0-9-]{3,30})$")


def vn_today() -> date:
    return datetime.now(VN_TZ).date()


def validate_vn_birth_date(value: date) -> date:
    if value < MIN_BIRTH_DATE:
        raise ValueError("Date of birth cannot be earlier than 1900-01-01")
    if value > vn_today():
        raise ValueError("Date of birth cannot be in the future")
    return value


def validate_vn_phone(value: str) -> str:
    raw = value.strip()
    if not raw:
        return ""
    cleaned = re.sub(r"[\s.\-()]+", "", raw)
    if cleaned.startswith("+84"):
        cleaned = "0" + cleaned[3:]
    if not _PHONE_RE.fullmatch(cleaned):
        raise ValueError("Invalid Vietnamese phone number (expected 10-11 digits starting with 0)")
    return cleaned


def validate_vn_citizen_id(value: str, *, allow_empty: bool = True) -> str:
    cleaned = value.strip()
    if not cleaned:
        if allow_empty:
            return ""
        raise ValueError("Citizen identifier is required")
    if _CCCD_PROD_RE.fullmatch(cleaned):
        return cleaned
    if settings.APP_ENV == "development" and _CCCD_SYNTHETIC_DEV_RE.fullmatch(cleaned.upper()):
        return cleaned.upper()
    raise ValueError("Invalid citizen identifier (expected 9-digit CMND or 12-digit CCCD)")


def validate_vn_insurance_number(value: str, *, allow_empty: bool = True) -> str:
    raw = value.strip().upper()
    if not raw:
        if allow_empty:
            return ""
        raise ValueError("Insurance policy number is required")
    if settings.APP_ENV == "development" and _BHYT_DEV_EXTRA_RE.fullmatch(raw):
        return raw
    compact = re.sub(r"[\s\-]+", "", raw)
    if _BHYT_PROD_RE.fullmatch(compact):
        return compact
    if settings.APP_ENV == "development" and _BHYT_DEV_EXTRA_RE.fullmatch(compact):
        return compact
    raise ValueError("Invalid BHYT/BHXH number (expected 15-character BHYT or 10-digit BHXH code)")
