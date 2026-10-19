import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PostKind = Literal["NEWS", "ANNOUNCEMENT"]
PostPriority = Literal["NORMAL", "IMPORTANT", "URGENT"]


def plain_text(value: str) -> str:
    value = value.strip()
    if "<" in value or ">" in value:
        raise ValueError("Only plain text is allowed")
    return value


class HospitalProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name_vi: str = Field(min_length=1, max_length=200)
    name_en: str = Field(default="", max_length=200)
    summary_vi: str = Field(default="", max_length=5000)
    summary_en: str = Field(default="", max_length=5000)
    address: str = Field(default="", max_length=500)
    phone: str = Field(default="", max_length=50)
    email: str = Field(default="", max_length=254)
    opening_hours_vi: str = Field(default="", max_length=500)
    opening_hours_en: str = Field(default="", max_length=500)

    @field_validator("name_vi", "name_en", "summary_vi", "summary_en", "address",
                     "phone", "email", "opening_hours_vi", "opening_hours_en")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return plain_text(value)


class PublicPostInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(min_length=3, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    kind: PostKind
    title_vi: str = Field(min_length=1, max_length=250)
    title_en: str = Field(default="", max_length=250)
    summary_vi: str = Field(default="", max_length=1000)
    summary_en: str = Field(default="", max_length=1000)
    body_vi: str = Field(min_length=1, max_length=30000)
    body_en: str = Field(default="", max_length=30000)
    priority: PostPriority = "NORMAL"
    expires_at: datetime | None = None

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
            raise ValueError("Slug must contain lowercase letters, numbers, and hyphens")
        return value

    @field_validator("title_vi", "title_en", "summary_vi", "summary_en", "body_vi", "body_en")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return plain_text(value)

    @model_validator(mode="after")
    def announcement_expiry(self) -> "PublicPostInput":
        if self.kind == "ANNOUNCEMENT" and self.expires_at is None:
            raise ValueError("Announcements require an expiry date")
        if self.expires_at is not None and self.expires_at.utcoffset() is None:
            raise ValueError("Expiry date must include a timezone")
        return self
