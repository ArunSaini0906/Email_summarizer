"""Text preprocessing for email summarization."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable


EMAIL_REPLY_PATTERNS = (
    r"^On .* wrote:$",
    r"^From:.*$",
    r"^Sent:.*$",
    r"^To:.*$",
    r"^Subject:.*$",
    r"^-{2,}\s*Original Message\s*-{2,}$",
)


@dataclass(frozen=True)
class PreprocessedEmail:
    text: str
    sentences: list[str]


class EmailPreprocessor:
    """Normalize raw email content while preserving semantic cues."""

    def clean(self, text: str) -> str:
        cleaned = re.sub(r"\r\n?", "\n", text).strip()
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        lines = []
        for line in cleaned.split("\n"):
            if any(re.match(pattern, line.strip(), flags=re.IGNORECASE) for pattern in EMAIL_REPLY_PATTERNS):
                continue
            if line.strip().startswith(">"):
                continue
            lines.append(line.rstrip())
        cleaned = "\n".join(lines).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned

    def sentence_split(self, text: str) -> list[str]:
        text = text.strip()
        if not text:
            return []
        split_points = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text)
        return [sentence.strip() for sentence in split_points if sentence.strip()]

    def preprocess(self, text: str) -> PreprocessedEmail:
        cleaned = self.clean(text)
        return PreprocessedEmail(text=cleaned, sentences=self.sentence_split(cleaned))
