"""Sentence-aware chunking with overlap windows."""
from __future__ import annotations

from dataclasses import dataclass

from email_summarizer.core.config import Settings


@dataclass(frozen=True)
class Chunk:
    index: int
    text: str
    sentences: list[str]


class Chunker:
    """Create token-safe chunks from sentence lists."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _estimate_tokens(self, text: str) -> int:
        return max(1, len(text.split()))

    def chunk_sentences(self, sentences: list[str]) -> list[Chunk]:
        if not sentences:
            return []

        chunks: list[Chunk] = []
        current: list[str] = []
        current_tokens = 0
        overlap = max(0, self.settings.chunk_overlap_sentences)

        for sentence in sentences:
            sentence_tokens = self._estimate_tokens(sentence)
            if current and current_tokens + sentence_tokens > self.settings.chunk_max_tokens:
                chunks.append(Chunk(index=len(chunks), text=" ".join(current), sentences=current.copy()))
                current = current[-overlap:] if overlap else []
                current_tokens = sum(self._estimate_tokens(item) for item in current)
            current.append(sentence)
            current_tokens += sentence_tokens

        if current:
            chunks.append(Chunk(index=len(chunks), text=" ".join(current), sentences=current.copy()))

        return chunks
