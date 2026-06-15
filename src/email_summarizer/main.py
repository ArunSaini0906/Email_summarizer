"""FastAPI app for enterprise email summarization."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from email_summarizer.core.config import Settings, get_settings
from email_summarizer.core.logging import configure_logging
from email_summarizer.core.security import require_api_key
from email_summarizer.core.rate_limiting import build_rate_limit_store, enforce_rate_limit
from email_summarizer.models import HealthResponse, StreamingSummaryEvent, SummarizeRequest, SummarizeResponse
from email_summarizer.services.email_service import EmailServiceFacade


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    app.state.settings = settings
    app.state.service = EmailServiceFacade(settings)
    app.state.rate_limit_store = build_rate_limit_store(settings)
    yield


def get_service(request: Request) -> EmailServiceFacade:
    return request.app.state.service


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""

    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list(),
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        return HealthResponse(status="ok", model_ready=True)

    @app.post("/summarize", response_model=SummarizeResponse, dependencies=[Depends(require_api_key)])
    async def summarize(
        request: Request,
        payload: SummarizeRequest,
        service: EmailServiceFacade = Depends(get_service),
    ) -> SummarizeResponse:
        settings = get_settings()
        if len(payload.email_text) > settings.max_input_chars:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="email_text exceeds maximum allowed length",
            )

        if request is not None and settings.enable_distributed_rate_limiting:
            rate_limit_store = getattr(request.app.state, "rate_limit_store", None) or build_rate_limit_store(settings)
            await enforce_rate_limit(request, settings, rate_limit_store)

        started_at = perf_counter()
        result = await asyncio.wait_for(service.summarize_email(payload.email_text), timeout=settings.request_timeout_seconds)
        elapsed = perf_counter() - started_at
        return SummarizeResponse(
            summary=result.summary,
            chunks_processed=result.chunks_processed,
            model_used=result.model_used,
            processing_time=f"{elapsed:.3f}s",
        )

    @app.websocket("/ws/summarize")
    async def websocket_summarize(websocket: WebSocket) -> None:
        await websocket.accept()
        try:
            while True:
                payload = await websocket.receive_json()
                email_text = str(payload.get("email_text", "")).strip()
                incoming_api_key = str(payload.get("api_key", "")).strip()
                if get_settings().api_key and incoming_api_key != get_settings().api_key:
                    await websocket.send_json({"type": "error", "message": "Invalid API key"})
                    continue
                if not email_text:
                    await websocket.send_json({"type": "error", "message": "email_text is required"})
                    continue
                await websocket.send_json({"type": "status", "message": "processing"})
                async for event in websocket.app.state.service.stream_email_summary(email_text):
                    event_payload = StreamingSummaryEvent(**event.model_dump()).model_dump()
                    await websocket.send_json(event_payload)
        except WebSocketDisconnect:
            return

    @app.exception_handler(HTTPException)
    async def handle_http_exception(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    return app


app = create_app()
