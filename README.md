# OpportunityAI

AI-powered opportunity discovery and matching for students. FastAPI backend
that scrapes URLs through the [Olostep API](https://docs.olostep.com)
(`POST /v1/scrapes`) and stores students/opportunities/matches/logs in
Supabase PostgreSQL. See `IMPLEMENTATION_PLAN.md` for the phased roadmap
(all phases complete; Supabase schema run by the owner and Groq extraction
configured; Supabase login/signup is deferred, no auth yet).

## Architecture

```text
app/
├── main.py                     FastAPI app: /health, /scrapes, Phase 2 CRUD endpoints, CORS
├── core/
│   └── config.py               Settings (env/.env), API-key validation, CORS origins
├── schemas/
│   ├── olostep.py              ScrapeRequest / ScrapeResponse (OpenAPI-faithful)
│   └── opportunity.py          Student / Opportunity / Match / Saved / AgentLog schemas
└── services/
    ├── olostep_service.py      OlostepService: scrape + search, timeouts, errors
    ├── supabase_service.py     SupabaseService: PostgREST via httpx (no retries)
    ├── extraction_service.py   Groq structured extraction (Phase 3)
    ├── validation_service.py   Evidence/business validation + URL dedupe (Phase 3)
    ├── discovery_service.py    Pipeline: search→scrape→extract→validate→save (Phase 3)
    ├── eligibility_service.py  Deterministic eligibility checks (Phase 4)
    └── matching_service.py     Relevance scoring 0–100 + match generation (Phase 4)
frontend/                       React + Vite + Tailwind + TypeScript
├── src/lib/api.ts              Typed FastAPI client (browser-safe; no secrets)
├── src/components/             Layout, opportunity cards, badges, page states
└── src/pages/                  Dashboard, Profile, Explore, Recommendations, Saved, Activity
supabase/
└── schema.sql                  Tables for Supabase SQL Editor — run once
scripts/
├── verify_scrape.py            CLI: one real scrape with a readable summary
└── verify_search.py            CLI: one real search with result links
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
# then edit .env and set OLOSTEP_API_KEY, SUPABASE_URL, SUPABASE_ANON_KEY
# (and GROQ_API_KEY from Phase 3). Never commit .env, never put keys in frontend/.
```

### Supabase tables (one-time)

Supabase Dashboard → SQL Editor → paste all of `supabase/schema.sql` → Run.
Until this is done, database endpoints return a clear 502 pointing at the
SQL file (credentials are otherwise already accepted). The schema enables
RLS with permissive pre-auth `anon` policies — tighten to per-user policies
when login/signup is implemented; a server-side service-role key bypasses
RLS and is preferred when set.

## Run

```bash
uv run python -m app.main                       # http://127.0.0.1:8000
# or: uv run uvicorn app.main:app --reload
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/scrapes -X POST -H "Content-Type: application/json" \
  -d '{"url_to_scrape":"https://example.com","formats":["markdown","html"]}'
# Frontend (separate terminal): cd frontend && npm run dev
# Verified local URL depends on port availability (5173 or 5174); backend CORS defaults include both.
```

## Phase 2 API endpoints (no auth yet)

| Method & path | Purpose |
| --- | --- |
| `POST /students` · `GET /students/by-email?email=` · `GET/PATCH /students/{id}` | Student profile create/read/update |
| `POST /opportunities` · `GET /opportunities/{id}` | Create/read one opportunity |
| `GET /opportunities?opportunity_type=&country=&funding_type=&status=&q=&limit=&offset=` | List **all** opportunities with filters (never eligibility-filtered) as `{items,total,limit,offset}`; page with limit/offset until all `total` are shown (Explore page does this automatically) |
| `GET /students/{id}/matches` | Stored matches for a student (+ nested opportunity) |
| `POST /saved-opportunities` · `GET /students/{id}/saved-opportunities` · `DELETE /saved-opportunities/{id}` | Bookmarks |
| `POST /agent-logs` · `GET /agent-logs?student_id=&limit=` | Agent activity log |
| `POST /discovery/run` | Phase 3 deep-scan pipeline: `{queries:[...]}` or `{student_id}` (+ `max_results_per_query`, `max_scrapes`, `target_saved`) → search → dedupe → rank official-first → scrape → Groq extract → validate evidence → save + agent logs; keeps scanning while failures occur until `target_saved` is reached or `max_scrapes` is exhausted. Fails fast (500) before spending credits if `GROQ_API_KEY` is missing |
| `POST /students/{id}/matches/generate` | Phase 4: evaluate eligibility + relevance for stored opportunities, upsert `matches` |
| `GET /students/{id}/recommendations?limit=` | Phase 4: eligible matches ranked by relevance |

**Eligibility vs relevance (Phase 4):** eligibility is deterministic
(pass/fail/unknown per mandatory requirement → eligible/ineligible/
uncertain; missing data ⇒ uncertain). Relevance is a separate 0–100
score (field 30, degree 20, country 20, skills 20, funding 10) and never
overrides a failed mandatory check.

Swagger UI: `http://127.0.0.1:8000/docs`.

## Demo flow

1. Start the backend and frontend (see **Run**).
2. Open **My Profile**, create a profile (for example: nationality
   `Egyptian`, degree `Master`, field `Data Science`, CGPA `3.8`, preferred
   country `Germany`, funding `fully_funded`), or load an existing profile
   by email/ID. This MVP has no login yet; the student ID is kept only in
   browser local storage.
3. Open **Dashboard** or **AI Recommendations** and run discovery/matching.
   With database tables created and a Groq key configured, the
   backend performs Olostep Search → dedupe → Olostep Scrape → Groq
   extraction → evidence validation → Supabase save → deterministic
   matching. If setup is incomplete, the UI honestly displays the
   backend's schema/config error instead of fabricated data.
4. Open **Agent Activity** to show the real recorded pipeline events.
5. Open **AI Recommendations** to generate/view eligible ranked matches,
   **Explore All** to browse every stored opportunity with filters, and
   **Saved** to manage bookmarks.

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
cd frontend && npm run lint && npm run build
```

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `OLOSTEP_API_KEY` | *(required)* | Olostep API key (server-side only) |
| `OLOSTEP_BASE_URL` | `https://api.olostep.com/v1` | API base URL |
| `OLOSTEP_CONNECT_TIMEOUT_SECONDS` | `10` | Connect/write/pool timeout |
| `OLOSTEP_READ_TIMEOUT_SECONDS` | `90` | Read timeout per scrape |
| `SUPABASE_URL` | *(required for DB endpoints)* | Supabase project URL (server-side) |
| `SUPABASE_ANON_KEY` | *(required for DB endpoints)* | Supabase anon key (server-side only here) |
| `SUPABASE_SERVICE_ROLE_KEY` | *(optional, preferred)* | Bypasses RLS; server-side only, never expose |
| `GROQ_API_KEY` | *(required from Phase 3)* | Groq key for extraction (`gsk_...`); OpenRouter `sk-or-v1-...` keys also work — endpoint auto-detected (server-side only) |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` (Groq) / `nvidia/nemotron-3.5-super-vl:free` (OpenRouter free tier) | Extraction model |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | OpenAI-compatible base URL override |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | — | Legacy fallback, used only when `GROQ_API_KEY` is unset |
| `CORS_ALLOW_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174` | Comma-separated browser origins |
| `VITE_API_URL` (frontend) | `http://127.0.0.1:8000` | Public FastAPI base URL only — never put secrets in Vite env vars |

## Future Olostep capabilities

Searches, answers, batches, crawls, maps, retrieve, files, and schedules
are **not** implemented yet. Add them as new methods/resources in
`olostep_service.py` following the official API reference for each — do not
invent endpoint shapes.
