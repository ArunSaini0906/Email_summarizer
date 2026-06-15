# Enterprise AI Email Summarizer

Production-ready email summarization system built with FastAPI, Hugging Face Transformers, PyTorch, and a Manifest V3 Chrome extension.

## Architecture

The system is organized as a clean, modular stack:

- `FastAPI` exposes `POST /summarize`, `GET /health`, and `WS /ws/summarize`.
- `EmailSummarizationPipeline` handles preprocessing, sentence-aware chunking, recursive reduction, and metadata extraction.
- `SummarizationModel` lazily loads the transformer pipeline and falls back to extractive summarization when optional runtime dependencies are unavailable.
- The Chrome extension extracts the current email from Gmail or Outlook Web, sends it to the backend, and renders the summary in a floating panel and popup.
- Docker and GitHub Actions provide containerized deployment and CI.

## Folder Structure

```text
.
├── README.md
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
├── .env.example
├── .github/workflows/ci.yml
├── extension/
│   ├── manifest.json
│   ├── background.js
│   ├── content.js
│   ├── popup.html
│   ├── popup.js
│   ├── styles.css
│   └── README.md
├── src/email_summarizer/
│   ├── main.py
│   ├── models.py
│   ├── core/
│   │   ├── config.py
│   │   ├── cache.py
│   │   ├── logging.py
│   │   └── security.py
│   ├── nlp/
│   │   ├── preprocessing.py
│   │   ├── chunking.py
│   │   ├── entities.py
│   │   ├── model.py
│   │   └── pipeline.py
│   └── services/
│       └── email_service.py
└── tests/
		├── test_api.py
		└── test_preprocessing.py
```

## Backend

### API Endpoints

- `POST /summarize`
- `GET /health`
- `WS /ws/summarize`

Example request:

```json
{
	"email_text": "Please review the proposal by Friday and join the sync at 2:30 PM."
}
```

Example response:

```json
{
	"summary": "...",
	"chunks_processed": 4,
	"model_used": "sshleifer/distilbart-cnn-12-6",
	"processing_time": "0.842s"
}
```

### NLP Pipeline

The pipeline is designed for long, enterprise-grade email bodies:

1. Normalize HTML, quoted replies, signatures, and whitespace.
2. Split into sentence-aware chunks with overlap so context carries across boundaries.
3. Summarize each chunk with a seq2seq model using token-safe limits.
4. Merge chunk summaries and recursively summarize again when needed.
5. Post-process to reduce duplication and attach high-signal metadata such as action items and meeting cues.

### Why DistilBART

`sshleifer/distilbart-cnn-12-6` is a strong default because it is smaller and faster than full `bart-large-cnn` while still producing good abstractive summaries for email-like content. For production workloads:

- `DistilBART` is best for lower latency and lower cost.
- `BART-large-CNN` is usually higher quality, but heavier on memory and slower.
- `FLAN-T5-large` is useful when instruction-following behavior matters, but it is usually more expensive to serve for summarization-only workloads.

### Token Limits

Tokenization is handled defensively:

- The tokenizer’s model window is read dynamically.
- Chunks are kept under the effective limit with a safety margin.
- Sentence overlap preserves context continuity.
- Very long inputs can recursively reduce through multi-stage summarization.

## Chrome Extension

The extension uses a standard message-passing architecture:

- `content.js` extracts currently visible email content.
- `background.js` sends the text to the backend API and stores the latest state.
- `popup.html` and `popup.js` provide a minimal control panel for configuration and quick actions.
- `styles.css` provides the floating summary panel, responsive UI, loading states, and light/dark themes.

Secure communication is handled by:

- HTTPS in production.
- An API key passed in the `X-API-Key` header.
- CORS restrictions in the backend.
- Optional Redis-backed caching to reduce duplicate inference.

## Deployment

### Local Development

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
cp .env.example .env
python -m uvicorn email_summarizer.main:app --reload --host 0.0.0.0 --port 8000
```

### Docker

```bash
docker build -t email-summarizer .
docker run -p 8000:8000 --env-file .env email-summarizer
```

### Docker Compose

```bash
docker compose up --build
```

### Cloud Targets

The project is suitable for AWS, Azure, GCP, Render, Railway, or a Docker VPS. Typical production setup:

- container image deployment
- managed Redis for cache and rate-limiting enhancements
- load balancer or API gateway
- environment-based secret injection
- GPU-backed node pools when higher-throughput summarization is needed

## Security

- Input validation with Pydantic models.
- API key authentication via `X-API-Key`.
- CORS allowlist.
- Rate limiting middleware.
- Structured logging.
- Request length caps.
- Optional Redis caching to prevent redundant model invocations.

## Testing

Run tests with:

```bash
PYTHONPATH=src pytest -q
```

The current test suite covers:

- email preprocessing behavior
- sentence splitting
- health endpoint
- summarize endpoint with a fake summarization service

## Performance Notes

- The model is lazily loaded.
- CUDA is used automatically when available.
- CPU fallback is supported.
- The backend caches summaries by normalized input.
- WebSocket support is available for streaming or future real-time UI work.

## Advanced Features

The architecture supports extensions for:

- multi-language summarization
- priority detection
- sentiment analysis
- email category classification
- key entity extraction
- meeting detection
- action item extraction
- thread-level summarization
- real-time streaming summaries
- WebSocket updates

## Notes

The repository ships with a production-oriented scaffold. In a real deployment, install the full ML stack from `requirements.txt` so the transformer-backed summarization path is active instead of the lightweight fallback used when optional dependencies are absent in a local development container.