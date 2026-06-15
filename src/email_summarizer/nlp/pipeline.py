"""Enterprise email summarization orchestration pipeline."""
from __future__ import annotations

import time
from dataclasses import dataclass

from email_summarizer.core.config import Settings
from email_summarizer.core.cache import SummaryCache
from email_summarizer.nlp.chunking import Chunker
from email_summarizer.nlp.entities import EmailSignals, SignalExtractor
from email_summarizer.nlp.model import SummarizationModel
from email_summarizer.nlp.preprocessing import EmailPreprocessor


@dataclass(frozen=True)
class SummaryResult:
    summary: str
    chunks_processed: int
    model_used: str
    processing_time: str
    signals: EmailSignals


class EmailSummarizationPipeline:
    """Token-safe, chunked summarization pipeline for long emails."""

    def __init__(
        self,
        settings: Settings,
        model: SummarizationModel,
        cache: SummaryCache | None = None,
    ) -> None:
        self.settings = settings
        self.model = model
        self.cache = cache
        self.preprocessor = EmailPreprocessor()
        self.chunker = Chunker(settings)
        self.signals = SignalExtractor()

    def _deduplicate_sentences(self, sentences: list[str]) -> list[str]:
        seen: set[str] = set()
        cleaned: list[str] = []
        for sentence in sentences:
            normalized = sentence.strip().lower()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            cleaned.append(sentence.strip())
        return cleaned

    def _recursive_summarize(self, text: str) -> str:
        token_count = len(text.split())
        if token_count <= self.model.token_limit:
            return self.model.summarize(text, self.settings.summary_max_length, self.settings.summary_min_length)

        sentences = self.preprocessor.sentence_split(text)
        chunks = self.chunker.chunk_sentences(sentences)
        chunk_summaries = [self.model.summarize(chunk.text, self.settings.summary_max_length, self.settings.summary_min_length) for chunk in chunks]
        merged = " ".join(chunk_summaries)
        if len(merged.split()) <= self.model.token_limit:
            return self.model.summarize(merged, self.settings.summary_max_length, self.settings.summary_min_length)
        return self._recursive_summarize(merged)

    async def summarize(self, email_text: str) -> SummaryResult:
        started_at = time.perf_counter()
        preprocessed = self.preprocessor.preprocess(email_text)
        signals = self.signals.extract(preprocessed.text)

        if not preprocessed.text:
            return SummaryResult(summary="", chunks_processed=0, model_used=self.settings.default_model, processing_time="0.000s", signals=signals)

        cache_key = SummaryCache.make_key(preprocessed.text, self.settings.default_model)
        if self.cache:
            cached = await self.cache.get(cache_key)
            if cached:
                return SummaryResult(
                    summary=cached["summary"],
                    chunks_processed=cached["chunks_processed"],
                    model_used=cached["model_used"],
                    processing_time=cached["processing_time"],
                    signals=signals,
                )

        chunks = self.chunker.chunk_sentences(preprocessed.sentences)
        if not chunks:
            summary = self._recursive_summarize(preprocessed.text)
            chunks_processed = 1
        elif len(chunks) == 1:
            summary = self.model.summarize(chunks[0].text, self.settings.summary_max_length, self.settings.summary_min_length)
            chunks_processed = 1
        else:
            chunk_summaries = [self.model.summarize(chunk.text, self.settings.summary_max_length, self.settings.summary_min_length) for chunk in chunks]
            chunk_summaries = self._deduplicate_sentences(chunk_summaries)
            merged = " ".join(chunk_summaries)
            summary = self._recursive_summarize(merged)
            chunks_processed = len(chunks)

        if signals.action_items:
            summary = f"{summary} Action items: {', '.join(signals.action_items[:3])}."
        if signals.meetings:
            summary = f"{summary} Meeting cues: {', '.join(signals.meetings[:3])}."

        elapsed = time.perf_counter() - started_at
        result = SummaryResult(
            summary=summary.strip(),
            chunks_processed=chunks_processed,
            model_used=self.settings.default_model,
            processing_time=f"{elapsed:.3f}s",
            signals=signals,
        )
        if self.cache:
            await self.cache.set(cache_key, {
                "summary": result.summary,
                "chunks_processed": result.chunks_processed,
                "model_used": result.model_used,
                "processing_time": result.processing_time,
            })
        return result
