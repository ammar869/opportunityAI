# Olostep Integration

FastAPI backend that scrapes URLs through the
[Olostep API](https://docs.olostep.com) (`POST /v1/scrapes`) and returns
normalized content (markdown / HTML / text, page metadata, credits used).

## Architecture

```text
app/
├── main.py                     FastAPI app: GET /health, POST /scrapes
├── core/
│   └── config.py               Settings (env/.env), API-key validation
├── schemas/
│   └── olostep.py              ScrapeRequest / ScrapeResponse (OpenAPI-faithful)
└── services/
    └── olostep_service.py      OlostepService: httpx client, timeouts, errors
scripts/
└── verify_scrape.py            CLI: one real scrape with a readable summary
tests/                          Offline pytest suite (httpx.MockTransport)
.env.example                    Placeholder config — copy to .env, never commit .env
```

- `config.py` loads `OLOSTEP_API_KEY` (as a `SecretStr`) from the environment
  or a local `.env`. A missing/placeholder key raises `ConfigurationError`
  before any HTTP call; `/health` only reports whether a key is configured.
- `olostep_service.py` makes exactly **one** request per scrape (**no
  retries**), with explicit connect/read timeouts (default 10s/90s — the API
  itself times out slow pages at ~55s with HTTP 504). It maps upstream errors
  to typed exceptions (`OlostepAuthenticationError` for 401/402,
  `OlostepBadRequestError` for 400, `OlostepTimeoutError` for 504/client
  timeouts, `OlostepConnectionError`, `OlostepAPIError`) and never logs the
  API key, headers, or scraped content.
- `schemas/olostep.py` validates URLs (http/https only, host required, no
  embedded credentials) and mirrors the documented request/response fields.
  Additional upstream options (actions, parsers, `llm_extract`, storage)
  are deliberately not wired up yet — add them per the official docs when
  needed.

### Why httpx instead of the official Python SDK?

The task allows either. SDK 1.2.3 (`olostep` on PyPI) requires Python
`<3.14`, hardcodes a 150s timeout, and retries by default (5 caller-level
retries + 3 transport retries). That conflicts with this project's
requirements (explicit timeouts, no unnecessary retries, Python 3.14), so
the service calls the documented REST API directly with `httpx`. Swapping
in the SDK later only touches `olostep_service.py`.

## Setup

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
# Windows (PowerShell):  Copy-Item .env.example .env
# macOS/Linux:           cp .env.example .env
# then edit .env and set OLOSTEP_API_KEY=<your key>   (never commit .env)
```

## Run

```bash
uv run python -m app.main                       # http://127.0.0.1:8000
# or: uv run uvicorn app.main:app --reload
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/scrapes -X POST -H "Content-Type: application/json" \
  -d '{"url_to_scrape":"https://example.com","formats":["markdown","html"]}'
```

## Verify with one real scrape

```bash
uv run python scripts/verify_scrape.py https://example.com
```

Prints the scrape ID, page status/title, credits consumed, content lengths,
and a short extracted-content preview. Exit code 2 means the API key is not
configured.

## Test / lint

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `OLOSTEP_API_KEY` | *(required)* | Olostep API key (server-side only) |
| `OLOSTEP_BASE_URL` | `https://api.olostep.com/v1` | API base URL |
| `OLOSTEP_CONNECT_TIMEOUT_SECONDS` | `10` | Connect/write/pool timeout |
| `OLOSTEP_READ_TIMEOUT_SECONDS` | `90` | Read timeout per scrape |

## Future Olostep capabilities

Searches, answers, batches, crawls, maps, retrieve, files, and schedules
are **not** implemented yet. Add them as new methods/resources in
`olostep_service.py` following the official API reference for each — do not
invent endpoint shapes.
# opportunityAI
