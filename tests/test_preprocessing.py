"""Tests for text preprocessing helpers."""
from __future__ import annotations

from email_summarizer.nlp.preprocessing import EmailPreprocessor


def test_preprocessor_removes_reply_headers_and_quotes() -> None:
    text = "From: Bob <bob@example.com>\nOn Tue, Alice wrote:\n> Old message\nHello team, please review the deck."
    cleaned = EmailPreprocessor().clean(text)
    assert "From:" not in cleaned
    assert "> Old message" not in cleaned
    assert "Hello team" in cleaned


def test_sentence_split_handles_short_email() -> None:
    sentences = EmailPreprocessor().sentence_split("Please review the deck. Deadline is Friday.")
    assert sentences == ["Please review the deck.", "Deadline is Friday."]
