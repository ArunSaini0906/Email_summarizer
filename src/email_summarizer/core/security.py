"""Security helpers for API key authentication and rate limiting."""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status

from email_summarizer.core.config import Settings, get_settings


def require_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    settings: Settings = Depends(get_settings),
) -> None:
    """Reject requests without a valid API key."""

    if not settings.api_key or settings.api_key == "change-me":
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="API key not configured")
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
