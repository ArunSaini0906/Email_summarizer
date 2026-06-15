"""Streaming summarization service for WebSocket clients."""

from __future__ import annotations

from typing import AsyncIterator

from email_summarizer.core.config import Settings
from email_summarizer.nlp.preprocessing import EmailPreprocessor
from email_summarizer.nlp.pipeline import EmailSummarizationPipeline
from email_summarizer.services.events import StreamEventType, SummaryStreamEvent


class StreamingSummaryService:
    """Generate summary events as each chunk is processed."""

    def __init__(self, settings: Settings, pipeline: EmailSummarizationPipeline) -> None:
        self.settings = settings
        self.pipeline = pipeline
        self.preprocessor = EmailPreprocessor()

    async def stream_summary(self, email_text: str) -> AsyncIterator[SummaryStreamEvent]:
        """Yield progress frames and a final summary frame."""

        yield SummaryStreamEvent(type=StreamEventType.STARTED, message="stream_started")
        preprocessed = self.preprocessor.preprocess(email_text)
        chunks = self.pipeline.chunker.chunk_sentences(preprocessed.sentences)
        if not chunks:
            result = await self.pipeline.summarize(email_text)
            yield SummaryStreamEvent(type=StreamEventType.FINAL, summary=result.summary, processing_time=result.processing_time, message="stream_completed")
            return

        chunk_summaries: list[str] = []
        for chunk_index, chunk in enumerate(chunks, start=1):
            chunk_summary = self.pipeline.model.summarize(
                chunk.text,
                self.settings.summary_max_length,
                self.settings.summary_min_length,
            )
            chunk_summaries.append(chunk_summary)
            yield SummaryStreamEvent(
                type=StreamEventType.CHUNK,
                chunk_index=chunk_index,
                chunks_total=len(chunks),
                chunk_summary=chunk_summary,
                message="chunk_completed",
            )
            yield SummaryStreamEvent(
                type=StreamEventType.PROGRESS,
                chunk_index=chunk_index,
                chunks_total=len(chunks),
                message=f"processed_{chunk_index}_of_{len(chunks)}",
            )

        result = await self.pipeline.summarize(email_text)
        yield SummaryStreamEvent(
            type=StreamEventType.FINAL,
            summary=result.summary,
            processing_time=result.processing_time,
            message="stream_completed",
        )
