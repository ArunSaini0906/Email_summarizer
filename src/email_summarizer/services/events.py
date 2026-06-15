"""Streaming event models for email summarization."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel


class StreamEventType(StrEnum):
    """WebSocket event types for streaming summaries."""

    STARTED = "started"
    CHUNK = "chunk"
    PROGRESS = "progress"
    FINAL = "final"
    ERROR = "error"


class SummaryStreamEvent(BaseModel):
    """Single streaming frame emitted to clients."""

    type: StreamEventType
    message: str | None = None
    chunk_index: int | None = None
    chunks_total: int | None = None
    chunk_summary: str | None = None
    summary: str | None = None
    processing_time: str | None = None
