"""Centralized application settings using pydantic-settings."""

import json
from typing import Annotated, Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    APP_NAME: str = "MedVision AI Platform"
    APP_ENV: str = "development"
    APP_VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str
    REDIS_URL: str

    CORS_ORIGINS: Annotated[list[str], NoDecode] = []

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            if v.lstrip().startswith("["):
                decoded = json.loads(v)
                if not isinstance(decoded, list):
                    raise ValueError("CORS_ORIGINS must be a list")
                return decoded
            return [i.strip() for i in v.split(",") if i.strip()]
        if isinstance(v, list):
            return v
        raise ValueError(v)

    AUTH_SECRET_KEY: str = ""
    ACCESS_TOKEN_MINUTES: int = 15
    REFRESH_TOKEN_DAYS: int = 7
    COOKIE_SECURE: bool = False
    DEV_SEED_PASSWORD: str = ""

    MAX_UPLOAD_BYTES: int = 67108864
    STORAGE_ROOT: str = "/data/medvision-storage"
    INTEGRATION_MODE: Literal["mock", "http"] = "http"
    INTEGRATION_TIMEOUT_SECONDS: int = 30
    INTEGRATION_API_TOKEN: str = ""
    AI_SERVICE_BASE_URL: str = ""
    HERMES_SERVICE_BASE_URL: str = ""

    @model_validator(mode="after")
    def secure_production(self) -> "Settings":
        if self.APP_ENV != "development" and (
            len(self.AUTH_SECRET_KEY) < 32 or self.AUTH_SECRET_KEY.startswith("CHANGE_ME") or not self.COOKIE_SECURE
        ):
            raise ValueError("Production requires a generated auth secret and secure cookies")
        if self.APP_ENV != "development" and self.INTEGRATION_MODE == "mock":
            raise ValueError("Mock integrations are development-only")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
