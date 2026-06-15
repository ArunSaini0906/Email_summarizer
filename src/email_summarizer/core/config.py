"""Application settings and environment handling."""
from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Email Summarizer"
    app_env: str = "development"
    api_key: str = Field(default="change-me")
    allowed_origins: str = Field(default="http://localhost:3000")
    default_model: str = Field(default="sshleifer/distilbart-cnn-12-6")
    max_input_chars: int = Field(default=50000, ge=1000)
    chunk_max_tokens: int = Field(default=900, ge=100)
    chunk_overlap_sentences: int = Field(default=2, ge=0, le=8)
    summary_max_length: int = Field(default=180, ge=32)
    summary_min_length: int = Field(default=60, ge=16)
    redis_url: str | None = None
    cache_ttl_seconds: int = Field(default=3600, ge=0)
    rate_limit_requests_per_minute: int = Field(default=30, ge=1)
    rate_limit_window_seconds: int = Field(default=60, ge=1)
    request_timeout_seconds: int = Field(default=45, ge=1)
    log_level: str = "INFO"
    backend_base_url: str = "http://localhost:8000"
    cors_allow_credentials: bool = True
    enable_streaming: bool = True
    enable_distributed_rate_limiting: bool = True

    @field_validator("allowed_origins")
    @classmethod
    def normalize_allowed_origins(cls, value: str) -> str:
        return value.strip()

    def allowed_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return memoized application settings."""

    return Settings()
