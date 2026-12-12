# OpportunityAI — Implementation Plan

**Project:** OpportunityAI — AI-powered opportunity discovery and matching
for students (one-day hackathon MVP).
**Stack:** React + Vite + Tailwind CSS · Python + FastAPI (uv) · Supabase
PostgreSQL · Olostep Search/Scrape APIs · Groq API (OpenAI-compatible;
OpenRouter keys auto-detected) · Pydantic · httpx
**Created:** 2026-12-12
**Auth note:** Supabase login/signup is **deferred** by owner decision and
will be implemented in a later phase. Until then the backend accesses
Supabase with the configured anon key (service-role key supported
server-side when provided).

**Core demo flow:** Student profile → Olostep Search discovery → Olostep
Scrape of official pages → Groq structured extraction → Pydantic/business
validation → dedupe → Supabase storage → deterministic eligibility →
relevance scoring → frontend display.

**Engineering principles:** never invent deadlines/eligibility/funding
(unknown ⇒ Uncertain); deterministic eligibility separate from relevance
scoring; every opportunity keeps source URL + evidence + last-verified
timestamp; one scrape failure must not stop discovery; discover/store each
opportunity once, match against many profiles; all API keys and the
Supabase service-role key stay backend-only.

## Phase Status

| Phase | Name | Status |
|---|---|---|
| 1 | Project Setup | Completed |
| 2 | Database and Backend | Completed |
| 3 | AI Agent and Opportunity Discovery | Completed |
| 4 | Eligibility and Matching Engine | Completed |
| 5 | Frontend and Backend Integration | Completed |
| 6 | Testing and Finalization | Completed |

Status values: Pending · In Progress · Completed. This file is updated
after every phase; work stops after each phase for approval.

---

## Phase 1: Project Setup — Completed (2026-12-12)

- [x] Create project folder structure (backend: `app/core`, `app/schemas`,
      `app/services`, `scripts/`, `tests/`; frontend: `frontend/`)
- [x] Set up Python + FastAPI backend using uv (`pyproject.toml`, `uv.lock`)
- [x] Set up React + Vite frontend (`frontend/`, react-ts template,
      `npm install` completed by owner)
- [x] Configure environment variables (`.env.example` placeholder, `.env`
      git-ignored; Olostep + Supabase keys present in local `.env`)
- [x] Initial backend pieces proven: Olostep scrape client + offline tests;
      backend smoke-tested (`/health`, `/scrapes`)
- [x] Set up Tailwind CSS in the frontend (Tailwind v4 via
      `@tailwindcss/vite`; `npm run build` verified)
- [x] Verify both applications run together (frontend dev server responded
      at `http://localhost:5174/` — owner's already-running instance —
      and backend at `http://127.0.0.1:8000/`; on a free port Vite uses
      5173)
- [x] Live Olostep scrape verified with real key:
      `uv run python scripts/verify_scrape.py https://example.com` →
      HTTP 200, markdown/html/text returned (1 credit per run)

**Exit criteria:** `uv run python -m app.main` serves the backend and
`npm run dev` serves the frontend; both URLs verified live (no assumed URLs).

## Phase 2: Database and Backend — Completed (2026-12-12)

- [x] Set up Supabase (owner's project URL/anon key already in `.env`);
      **no login/signup yet** (deferred by owner)
- [x] Database schema written to `supabase/schema.sql`
      (`students`, `opportunities`, `matches`, `saved_opportunities`,
      `agent_logs` + indexes/triggers/permissive pre-auth RLS policies)
- [x] Run `supabase/schema.sql` in the Supabase SQL Editor — done by
      owner; verified live 2026-12-12: all five tables
      (`students`, `opportunities`, `matches`, `saved_opportunities`,
      `agent_logs`) return HTTP 200 via PostgREST
- [x] Configure database connection (`SupabaseService`, PostgREST via httpx,
      server-side keys only; service-role key supported when provided)
- [x] Implement backend API endpoints (students CRUD-by-email/id +
      PATCH profile, opportunities create/list-with-filters/get, student
      matches, saved opportunities create/list/delete, agent logs
      create/list) + CORS for the frontend origin
- [x] Implement Pydantic schemas and validation (`app/schemas/opportunity.py`)

**Exit criteria:** endpoints exercised against the real Supabase database
(or, if tables are not yet created, a clear tested error path plus the SQL
file ready to run in the Supabase SQL Editor).

## Phase 3: AI Agent and Opportunity Discovery — Completed (live-verified 2026-12-12 with Groq)

- [x] Integrate Olostep Search API (`discovery`): `POST /v1/searches` via
      `OlostepService.create_search` (verified live: HTTP 200, 5 links,
      15 credits, `scripts/verify_search.py`)
- [x] Integrate Olostep Scrape API (`scraping`): existing service reused;
      per-URL failures isolated so one bad page never stops the run
- [x] Integrate Groq for structured information extraction
      (`extraction`): structured-outputs parse into `ExtractedOpportunity`
      (unknown ⇒ null, verbatim evidence quotes required), with a
      JSON-object + local Pydantic fallback for providers/models without
      structured-outputs support. The owner's key in `GROQ_API_KEY` uses an
      OpenRouter `sk-or-...` prefix (free tier), so the endpoint/model are
      auto-detected: `https://openrouter.ai/api/v1` with
      `nvidia/nemotron-3.5-super-vl:free` (live-verified). A real Groq
      `gsk_...` key switches automatically to
      `https://api.groq.com/openai/v1` + `llama-3.3-70b-versatile`;
      `GROQ_MODEL`/`GROQ_BASE_URL` override either. Legacy `OPENAI_API_KEY`
      still works when no Groq key is set
- [x] Validate extracted opportunities (`validation`): title required,
      evidence must appear in scraped content, invalid fields dropped with
      warnings, past deadlines saved as `expired`
- [x] Handle evidence, duplicates, and errors: canonical-URL + DB
      `source_url` dedupe (checked before spending scrape credits),
      conflict-safe saves, per-URL failure isolation
- [x] Save opportunities in Supabase (code path complete; blocked live
      until tables exist — see below)
- [x] Implement agent activity logging: real events `search_started`,
      `urls_discovered`, `page_scraped`, `information_extracted`,
      `validation_completed`/`validation_failed`, `opportunity_saved`,
      `duplicate_skipped`, `error`, `discovery_completed`
- [x] Trigger endpoint `POST /discovery/run` (explicit queries or
      profile-generated queries from `student_id`); fails fast with a
      clear config error before spending any credits when keys are missing
- [x] Live end-to-end verification done: owner ran
      `supabase/schema.sql` and configured `GROQ_API_KEY`; a real
      `POST /discovery/run` (see live verification below) saved an
      evidence-backed opportunity with agent logs
- Note: live search returned aggregator/blog pages for the test query —
  prefer official sources via query wording/`include_domains` when
  tuning discovery in Phase 5/6.

**Exit criteria:** one real end-to-end discovery run produces saved,
evidence-backed opportunities in Supabase with agent logs.

**Live verification (2026-12-12):** real Olostep search HTTP 200 (5 links,
15 credits, `search_i9r3ax7z5t`); missing-key fast-fail verified earlier.
After the Groq migration and schema run, a profile-based discovery run
live-verified the full pipeline: 11 URLs discovered, 2 scraped, 1 saved
(Hertie School Data for Good Scholarship 2027, Germany, deadline
2027-01-15, `a7791169-5079-4668-af26-074238f7dcd0`), 1 correctly rejected
by evidence validation (`evidence_not_in_source`), 10 real agent-log
events. Extraction smoke tests also passed on synthetic content against
the configured free model. Note: the installed `openai` SDK 3.x bundles
httpx2 and rejects `httpx.Timeout` objects — extraction now passes a
plain float timeout (regression-tested).

## Phase 4: Eligibility and Matching Engine — Completed (2026-12-12; live DB generation verified 2026-12-12)

- [x] Implement deterministic eligibility (`eligibility_service.py`):
      mandatory checks on deadline/status, nationality, degree (bachelor/
      master/phd groups), field of study, CGPA, age — pure Python, no LLM
- [x] Eligible / ineligible / uncertain statuses: any fail ⇒ ineligible;
      else any unknown (missing requirement or missing profile data) ⇒
      uncertain; else eligible. Age limits stated on a page yield
      `unknown` because the profile stores no age (never guessed).
- [x] Implement relevance scoring (`matching_service.compute_relevance`,
      separate from eligibility): field 30 + degree 20 + country
      preference 20 (code/name canonicalized, e.g. DE = Germany) +
      skills overlap 20 (proportional) + funding preference 10 = 0–100,
      with per-component breakdown and reasons. A 100-point ineligible
      match stays ineligible (unit-tested).
- [x] Generate personalized recommendations:
      `POST /students/{id}/matches/generate` evaluates stored
      opportunities and upserts `matches` rows (status + score +
      breakdown + reasons); `GET /students/{id}/recommendations`
      returns eligible matches ranked by score. Explore/matches reads
      remain unfiltered by eligibility.
- [x] Connect matching results with backend APIs (above endpoints +
      existing `GET /students/{id}/matches`).
- Live-verified 2026-12-12 after the owner's schema run: demo profile
  match generation evaluated the stored Hertie scholarship (relevance
  40/100; ineligible on the strict field-of-study check — "Data Science"
  is not literally listed among the page's eligible fields, and the
  engine never guesses equivalences), so recommendations correctly
  returned none while Explore/Saved still show the opportunity.

**Exit criteria:** a test profile yields correct Eligible/Ineligible/
Uncertain verdicts, and recommendations rank eligible items highest.


## Phase 5: Frontend and Backend Integration — Completed (2026-12-12; live data flows verified 2026-12-12)

Phase 5 was built against the FastAPI APIs with honest backend
configuration/database errors surfaced in the UI; after the owner's
Supabase schema run and Groq key setup, the live data flows below were
verified end-to-end (profile → discovery → matches → saved).

- [x] Build the six pages: Dashboard, My Profile, Explore All Opportunities,
      AI Recommendations, Saved Opportunities, Agent Activity
- [x] Build reusable UI components (layout/sidebar, opportunity card,
      type/status/eligibility badges, deadline labels, loading/error/empty
      states, evidence and matching-reason disclosures)
- [x] Connect all pages to backend APIs through `frontend/src/lib/api.ts`
      (no direct Olostep/Groq/Supabase calls or secrets from the browser)
- [x] Implement loading, error, and empty states on every page
- [x] Explore page shows ALL opportunities with filters (type, country,
      funding, deadline/status, keyword) — never hides ineligible items
- [x] Wire profile create/load/update, save/unsave bookmarks, discovery,
      deterministic match generation, recommendations, and agent logs
- [x] Add Vite origins 5173/5174 to backend CORS defaults
- [x] Verify `npm run build`, `npm run lint`, backend `pytest`/`ruff`, and
      live frontend/backend/docs/CORS responses
- Live-verified 2026-12-12: student profile created via API (201),
  discovery saved a real opportunity, agent logs/audit trail written,
  matches generated, bookmark saved/listed — all against the real
  Supabase tables and configured Groq/OpenRouter key.

**Exit criteria:** full demo flow completable through the UI alone.

## Phase 6: Testing and Finalization — Completed (2026-12-12; live owner-setup run verified same day)

Owner has since run `supabase/schema.sql` and configured `GROQ_API_KEY`
(OpenRouter free-tier key, auto-detected), so the deferred live items
below were completed and verified rather than faked. Deployment still
requires a target/credentials decision from the owner.

- [x] Test frontend and backend (`npm run lint`, `npm run build`,
      `uv run ruff check .`, `uv run pytest -q` — 74 passed)
- [x] Test browser-to-backend integration live (frontend 200, backend
      `/health`/`/docs` 200, CORS origin `http://localhost:5174` accepted)
- [x] Test honest setup paths (missing key → discovery config error
      before spending credits; unverifiable evidence → validation
      rejection, both covered live and in tests)
- [x] Fix integration issues found in review (CORS 5174, profile state
      synchronization, React lint issues)
- [x] Security scan: no API keys/service-role values or bearer secrets in
      frontend source; only backend health booleans/provider labels appear
- [x] Improve UI/error handling (shared loading/error/empty states and
      FastAPI detail parsing)
- [x] Prepare final demo runbook and sample profile flow in `README.md`
- [x] Owner steps done: `supabase/schema.sql` run (all tables HTTP 200)
      and `GROQ_API_KEY` configured (OpenRouter `sk-or-...` key
      auto-detected; free model `nvidia/nemotron-3.5-super-vl:free`)
- [x] Fresh-profile live run: create profile → discovery (1 saved,
      1 evidence-rejected) → Agent Activity (10 events) → match
      generation (1 evaluated) → Explore/Save bookmark — all HTTP 200
      against the real backend/Supabase
- [ ] Deploy — not performed: no deployment target/credentials were
      provided, and production data services remain owner-deferred

**Exit criteria:** all phases complete with live verification; the
fresh-profile run above satisfies the original Phase 3/6 exit criteria.
Remaining (optional, owner-owned): pick a deployment target/credentials,
optionally swap in a funded model key (`GROQ_MODEL`), and implement
Supabase login/signup in a later phase.

## Post-completion improvements (2026-12-12, same day)

Owner feedback: Explore All must show **every** opportunity, and too few
were being discovered. Implemented and live-verified:

- **Explore pagination:** `GET /opportunities` now returns
  `{items,total,limit,offset}` (PostgREST `count=exact`; note PostgREST
  answers `206` for partial ranges — accepted by the client). Explore
  pages with limit/offset + "Load more", shows "Showing X of Y", resets
  to page 1 on filter changes, and never hides expired/closed or
  ineligible-for-you items. Match generation pages through all stored
  opportunities up to its limit. Verified live: paging with limit=2
  collected all 5 stored opportunities exactly once (`total=5`).
- **Deep-scan discovery:** `target_saved` stop condition (failures no
  longer consume the saved budget), caps raised (`max_scrapes` ≤100),
  official-domain-first candidate ranking, expanded profile queries
  (all preferred countries, opportunity/funding preferences, up to 10),
  bounded-concurrency scraping/extraction, exact-title dedupe, and a
  Quick/Standard/Deep scan-depth selector in the UI. Extraction now
  windows long pages to the scholarship-relevant sections (60k budget)
  instead of head-only truncation, and evidence matching tolerates
  curly quotes/dashes/markdown. Live yield improved from 1 saved of 12
  scraped to target reached (3 saved of 8 scraped); remaining rejections
  are genuine `evidence_not_in_source` cases on some official pages.
  Implausible far-future deadlines (>15 years out) are dropped with a
  warning instead of being stored.
- Known limitation: exact-title dedupe does not catch near-duplicates
  whose titles differ only in punctuation/encoding; a couple of
  same-scholarship records from different aggregator URLs can coexist.

## Execution Rules

1. Create this file first, then implement only the current phase.
2. After each phase: update statuses/checklists above and report what was
   implemented, files created/modified, what works, what is incomplete,
   tests performed and results.
3. Provide verified browser links (frontend URL, backend URL, Swagger
   `/docs`) — never fake or assumed URLs; start dev servers when possible.
4. Stop after every phase and wait for approval before proceeding.
5. Never implement future phases without explicit permission.

## Verified URLs

- Backend: `http://127.0.0.1:8000` — re-verified 2026-12-12 after the
  Groq migration: `/health` → `{"status":"ok",
  "olostep_api_key_configured":true,"supabase_configured":true,
  "groq_configured":true,"llm_configured":true,"openai_configured":true,
  "llm_provider":"openrouter",
  "llm_model":"nvidia/nemotron-3.5-super-vl:free"}` (`openai_configured`
  is a deprecated alias of `llm_configured`); Swagger UI
  `http://127.0.0.1:8000/docs` → HTTP 200; CORS accepts
  `http://localhost:5173`. Started via
  `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`.
- Frontend: Vite dev server verified responding at
  `http://localhost:5173/` (HTTP 200) on 2026-12-12
  (`npm run dev -- --host 127.0.0.1 --port 5173`); port 5174 also works
  when 5173 is busy. Both are in the backend CORS defaults.
- Supabase: project URL + anon key in `.env`; owner's
  `supabase/schema.sql` run verified live 2026-12-12 — all five tables
  return HTTP 200 via PostgREST (tables were empty before the demo run).
- Demo data (2026-12-12): student
  `demo-student-1797098607@example.com` /
  `9215d33b-4952-4ca5-b7d7-11da0d84c28f`; saved opportunity
  `a7791169-5079-4668-af26-074238f7dcd0` (Hertie School scholarship).
