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
    DOCS_ENABLED: bool = True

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
    AI_PROVIDER: Literal["mock", "http", ""] | None = None
    HERMES_PROVIDER: Literal["mock", "http", ""] | None = None
    HERMES_CLINICAL_WORKUP_ORDERS_ENABLED: bool = False
    AI_READ_TIMEOUT_SECONDS: int = 120
    AI_JOB_LEASE_SECONDS: int = 180
    AI_MAX_ATTEMPTS: int = 3
    AI_SERVICE_TOKEN: str = ""
    AI_EXPECTED_CHECKPOINT_SHA256: str = ""
    INTEGRATION_TIMEOUT_SECONDS: int = 30
    INTEGRATION_API_TOKEN: str = ""
    AI_SERVICE_BASE_URL: str = ""
    HERMES_SERVICE_BASE_URL: str = ""
    HERMES_DEMO_BASE_URL: str = ""
    HERMES_DEMO_STUDY_ID: str = ""
    HERMES_DEMO_TOKEN_FILE: str = ""

    @property
    def ai_provider(self) -> str:
        return self.AI_PROVIDER or self.INTEGRATION_MODE

    @property
    def hermes_provider(self) -> str:
        return self.HERMES_PROVIDER or self.INTEGRATION_MODE

    @model_validator(mode="after")
    def secure_production(self) -> "Settings":
        if self.APP_ENV != "development" and (
            len(self.AUTH_SECRET_KEY) < 32 or self.AUTH_SECRET_KEY.startswith("CHANGE_ME") or not self.COOKIE_SECURE
        ):
            raise ValueError("Production requires a generated auth secret and secure cookies")
        if self.AI_READ_TIMEOUT_SECONDS <= 0 or self.AI_JOB_LEASE_SECONDS <= self.AI_READ_TIMEOUT_SECONDS or not 1 <= self.AI_MAX_ATTEMPTS <= 5:
            raise ValueError("Invalid AI timeout, lease or retry bounds")
        if self.APP_ENV != "development" and "mock" in {self.ai_provider, self.hermes_provider}:
            raise ValueError("Mock integrations are development-only")
        if self.APP_ENV != "development" and self.DOCS_ENABLED:
            raise ValueError("OpenAPI docs (DOCS_ENABLED) must be disabled in production")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
