"""Transformer-backed summarization model wrapper."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

try:
    import torch
except ImportError:  # pragma: no cover - optional dependency in local test environments
    torch = None

try:
    from transformers import AutoTokenizer, pipeline
except ImportError:  # pragma: no cover - optional dependency in local test environments
    AutoTokenizer = None
    pipeline = None

from email_summarizer.core.config import Settings


@dataclass(frozen=True)
class ModelInfo:
    name: str
    device: int
    token_limit: int


class SummarizationModel:
    """Lazy-loaded summarization pipeline with CPU/GPU fallback."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.device = 0 if torch and torch.cuda.is_available() else -1
        self._pipeline: Any | None = None
        self._tokenizer = None

    @property
    def tokenizer(self):
        if self._tokenizer is None:
            if AutoTokenizer is None:
                return None
            self._tokenizer = AutoTokenizer.from_pretrained(self.settings.default_model)
        return self._tokenizer

    @property
    def token_limit(self) -> int:
        tokenizer = self.tokenizer
        if tokenizer is None:
            return 1024
        max_len = getattr(tokenizer, "model_max_length", 1024)
        if max_len and max_len < 100000:
            return int(max_len)
        return 1024

    def _get_pipeline(self):
        if self._pipeline is None:
            if pipeline is None:
                return None
            self._pipeline = pipeline(
                "summarization",
                model=self.settings.default_model,
                tokenizer=self.tokenizer,
                device=self.device,
            )
        return self._pipeline

    def summarize(self, text: str, max_length: int, min_length: int) -> str:
        generator = self._get_pipeline()
        if generator is None:
            sentences = [sentence.strip() for sentence in text.replace("\n", " ").split(".") if sentence.strip()]
            return ". ".join(sentences[:2])[: max_length * 2].strip() or text[: max_length * 2].strip()
        result = generator(
            text,
            max_length=max_length,
            min_length=min_length,
            do_sample=False,
            truncation=True,
        )
        if isinstance(result, list) and result:
            return result[0]["summary_text"].strip()
        return str(result).strip()


@lru_cache(maxsize=4)
def _get_model(model_name: str) -> SummarizationModel:
    settings = Settings(default_model=model_name)
    return SummarizationModel(settings)


def get_model(settings: Settings) -> SummarizationModel:
    return _get_model(settings.default_model)
