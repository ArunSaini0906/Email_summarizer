"""Entity and signal extraction for email intelligence."""
from __future__ import annotations

import re
from dataclasses import dataclass, field


ACTION_PATTERNS = (
    r"\b(action item|follow up|please review|please confirm|need by|due by|by EOD|deadline)\b",
)
MEETING_PATTERNS = (
    r"\b(meeting|call|sync|standup|calendar|invite|zoom|teams|webex)\b",
)
PRIORITY_PATTERNS = (
    r"\b(urgent|asap|critical|high priority|blocker|immediately)\b",
)
ENTITY_PATTERNS = (
    r"\b[A-Z][a-z]+\s[A-Z][a-z]+\b",
    r"\b[A-Z]{2,}\b",
)


@dataclass
class EmailSignals:
    action_items: list[str] = field(default_factory=list)
    meetings: list[str] = field(default_factory=list)
    priority_score: float = 0.0
    entities: list[str] = field(default_factory=list)


class SignalExtractor:
    """Lightweight enterprise signals for summarization metadata."""

    def extract(self, text: str) -> EmailSignals:
        lowered = text.lower()
        action_items = [match.group(0) for pattern in ACTION_PATTERNS for match in re.finditer(pattern, lowered, flags=re.IGNORECASE)]
        meetings = [match.group(0) for pattern in MEETING_PATTERNS for match in re.finditer(pattern, lowered, flags=re.IGNORECASE)]
        priority_hits = sum(1 for pattern in PRIORITY_PATTERNS if re.search(pattern, lowered, flags=re.IGNORECASE))
        entities = []
        for pattern in ENTITY_PATTERNS:
            entities.extend(match.group(0) for match in re.finditer(pattern, text))
        unique_entities = list(dict.fromkeys(entities))[:12]
        return EmailSignals(
            action_items=list(dict.fromkeys(action_items))[:10],
            meetings=list(dict.fromkeys(meetings))[:10],
            priority_score=min(1.0, priority_hits / 3.0),
            entities=unique_entities,
        )
