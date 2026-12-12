# OpportunityAI — Implementation Plan

**Project:** OpportunityAI — AI-powered opportunity discovery and matching
for students (one-day hackathon MVP).
**Stack:** React + Vite + Tailwind CSS · Python + FastAPI (uv) · Supabase
PostgreSQL · Olostep Search/Scrape APIs · OpenAI API · Pydantic · httpx
**Created:** 2026-12-12
**Auth note:** Supabase login/signup is **deferred** by owner decision and
will be implemented in a later phase. Until then the backend accesses
Supabase with the configured anon key (service-role key supported
server-side when provided).

**Core demo flow:** Student profile → Olostep Search discovery → Olostep
Scrape of official pages → OpenAI structured extraction → Pydantic/business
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
| 3 | AI Agent and Opportunity Discovery | Pending |
| 4 | Eligibility and Matching Engine | Pending |
| 5 | Frontend and Backend Integration | Pending |
| 6 | Testing and Finalization | Pending |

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
- [ ] **Pending owner step:** run `supabase/schema.sql` in the Supabase
      SQL Editor. Until then the API returns a clear 502 directing to the
      SQL file (verified live; credentials themselves are accepted by
      PostgREST — the error is table-not-found, not auth)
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

## Phase 3: AI Agent and Opportunity Discovery — Pending

- Integrate Olostep Search API (`discovery`): generate queries from profile
  preferences, discover candidate URLs (official sources preferred)
- Integrate Olostep Scrape API (`scraping`): reuse existing scrape service,
  isolate per-URL failures so one bad page never stops the run
- Integrate OpenAI structured extraction (`extraction`): title, organization,
  type, description, country, nationalities, degrees/fields, min CGPA, age,
  deadline, funding, documents, application + source URLs
  (note: `OPENAI_API_KEY` not yet present in `.env`)
- Validate with Pydantic + business rules (`validation`); unknown fields stay
  unknown (null), never invented
- Handle evidence (source URL/snippets), duplicates (`deduplication`), and
  errors; mark expired opportunities
- Save validated opportunities to Supabase; log real workflow events
  (`agent_logs`): search started, URLs found, pages scraped, extracted,
  validated, saved, errors

**Exit criteria:** one real end-to-end discovery run produces saved,
evidence-backed opportunities in Supabase with agent logs.

## Phase 4: Eligibility and Matching Engine — Pending

- Implement deterministic eligibility (`eligibility`): mandatory checks on
  nationality, degree/field, CGPA, age, deadline → Eligible / Ineligible /
  Uncertain (missing data ⇒ Uncertain)
- Implement relevance scoring (`matching`): field, degree level, country
  preference, skills, funding preference — kept strictly separate from
  eligibility; a high score never overrides a failed mandatory requirement
- Generate personalized recommendations per student profile
- Connect results to backend APIs (`matches` table + endpoints)

**Exit criteria:** a test profile yields correct Eligible/Ineligible/
Uncertain verdicts, and recommendations rank eligible items highest.

## Phase 5: Frontend and Backend Integration — Pending

- Build the six pages: Dashboard, My Profile, Explore All Opportunities,
  AI Recommendations, Saved Opportunities, Agent Activity
- Build reusable UI components (opportunity card, filters, status badges,
  deadline countdown, etc.)
- Connect all pages to backend APIs (no direct Olostep/OpenAI/Supabase calls
  from the browser)
- Implement loading, error, and empty states on every page
- Explore page shows ALL opportunities with filters (type, country,
  funding, deadline/status, keyword) — never hides ineligible items
- Ensure the complete workflow works in the browser

**Exit criteria:** full demo flow completable through the UI alone.

## Phase 6: Testing and Finalization — Pending

- Test frontend and backend (existing backend suite + new tests)
- Test the complete discovery-to-recommendation workflow end to end
- Fix bugs and integration issues; improve UI and error handling
- Prepare the final demo script/data
- Deploy if time permits

**Exit criteria:** demo runs cleanly start-to-finish on a fresh profile.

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

- Backend: `http://127.0.0.1:8000` — re-verified 2026-12-12 with Phase 2
  code: `/health` → `{"status":"ok","olostep_api_key_configured":true,
  "supabase_configured":true,"openai_configured":false}`; Swagger UI
  `http://127.0.0.1:8000/docs` → HTTP 200. Started via
  `uv run uvicorn app.main:app --port 8000`.
- Frontend: owner's Vite dev server verified responding at
  `http://localhost:5174/` (HTTP 200) on 2026-12-12; standard port when
  5173 is free is `http://localhost:5173/`. Left running by owner (not
  started/managed by the agent — duplicate-start correctly refused by
  Vite's command lock). If the frontend runs on 5174, add it to
  `CORS_ALLOW_ORIGINS` in `.env`.
- Supabase: project URL + anon key in `.env` accepted by PostgREST;
  tables pending owner's run of `supabase/schema.sql`.
