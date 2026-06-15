"""Pydantic request and response schemas."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SummarizeRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email_text: str = Field(..., min_length=1, description="Raw email body")


class SummarizeResponse(BaseModel):
    summary: str
    chunks_processed: int
    model_used: str
    processing_time: str


class HealthResponse(BaseModel):
    status: str
    model_ready: bool


class StreamingSummaryEvent(BaseModel):
    type: str
    message: str | None = None
    chunk_index: int | None = None
    chunks_total: int | None = None
    chunk_summary: str | None = None
    summary: str | None = None
    processing_time: str | None = None
