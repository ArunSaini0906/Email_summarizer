"""Structured logging utilities."""
from __future__ import annotations

import logging

try:
    import structlog
except ImportError:  # pragma: no cover - optional dependency in local test environments
    structlog = None


def configure_logging(log_level: str = "INFO") -> None:
    """Configure application logging."""

    logging.basicConfig(level=getattr(logging, log_level.upper(), logging.INFO))
    if structlog is not None:
        structlog.configure(
            processors=[
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.add_log_level,
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.JSONRenderer(),
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )
