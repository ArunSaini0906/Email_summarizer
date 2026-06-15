"""Application service layer for summarization orchestration."""
from __future__ import annotations

from dataclasses import asdict

from email_summarizer.core.cache import SummaryCache
from email_summarizer.core.config import Settings
from email_summarizer.nlp.pipeline import EmailSummarizationPipeline, SummaryResult
from email_summarizer.nlp.model import get_model
from email_summarizer.services.events import SummaryStreamEvent
from email_summarizer.services.streaming_service import StreamingSummaryService


class EmailServiceFacade:
    """Expose a single async summary method for the API layer."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model = get_model(settings)
        self.cache = SummaryCache(settings.redis_url, settings.cache_ttl_seconds) if settings.cache_ttl_seconds else None
        self.pipeline = EmailSummarizationPipeline(settings=settings, model=self.model, cache=self.cache)
        self.streaming = StreamingSummaryService(settings, self.pipeline)

    async def summarize_email(self, email_text: str) -> SummaryResult:
        """Summarize a single email body."""

        return await self.pipeline.summarize(email_text)

    async def stream_email_summary(self, email_text: str):
        """Yield streaming summary events for websocket clients."""

        async for event in self.streaming.stream_summary(email_text):
            yield event
