"""API tests for the FastAPI application."""
from __future__ import annotations

from fastapi.testclient import TestClient

from email_summarizer.core.security import require_api_key
from email_summarizer.main import app


class FakeResult:
    def __init__(self) -> None:
        self.summary = "Project update ready. Action items: review the proposal."
        self.chunks_processed = 2
        self.model_used = "sshleifer/distilbart-cnn-12-6"


class FakeService:
    async def summarize_email(self, email_text: str) -> FakeResult:
        assert email_text
        return FakeResult()


app.dependency_overrides[require_api_key] = lambda: None
app.state.service = FakeService()


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_ready": True}


def test_summarize_endpoint() -> None:
    client = TestClient(app)
    response = client.post("/summarize", json={"email_text": "Please review the proposal by Friday."})
    assert response.status_code == 200
    body = response.json()
    assert body["summary"].startswith("Project update")
    assert body["chunks_processed"] == 2
    assert body["model_used"] == "sshleifer/distilbart-cnn-12-6"
