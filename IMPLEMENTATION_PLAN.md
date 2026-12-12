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
| 3 | AI Agent and Opportunity Discovery | In Progress |
| 4 | Eligibility and Matching Engine | Completed |
| 5 | Frontend and Backend Integration | In Progress |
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

## Phase 3: AI Agent and Opportunity Discovery — In Progress (code complete 2026-12-12; live run pending owner steps)

- [x] Integrate Olostep Search API (`discovery`): `POST /v1/searches` via
      `OlostepService.create_search` (verified live: HTTP 200, 5 links,
      15 credits, `scripts/verify_search.py`)
- [x] Integrate Olostep Scrape API (`scraping`): existing service reused;
      per-URL failures isolated so one bad page never stops the run
- [x] Integrate OpenAI for structured information extraction
      (`extraction`): structured-outputs parse into `ExtractedOpportunity`
      (unknown ⇒ null, verbatim evidence quotes required)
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
- [ ] **Pending owner steps for live end-to-end verification:**
      (1) add `OPENAI_API_KEY` to `.env`; (2) run `supabase/schema.sql`
      in the Supabase SQL Editor. Then `POST /discovery/run` completes
      the exit criterion (saved opportunities + agent logs).
- Note: live search returned aggregator/blog pages for the test query —
  prefer official sources via query wording/`include_domains` when
  tuning discovery in Phase 5/6.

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

**Live verification (2026-12-12):** real Olostep search HTTP 200 (5 links,
15 credits, `search_i9r3ax7z5t`); `POST /discovery/run` without OpenAI key
→ fast HTTP 500 config error (verified live, no credits spent by that
call). Full save run awaits `OPENAI_API_KEY` + `schema.sql` run (above).

## Phase 4: Eligibility and Matching Engine — Completed (2026-12-12; live DB generation pending `schema.sql` run)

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
- Note: live generation awaits owner's `supabase/schema.sql` run
  (endpoints verified live returning the clear 502 schema hint).

**Exit criteria:** a test profile yields correct Eligible/Ineligible/
Uncertain verdicts, and recommendations rank eligible items highest.


## Phase 5: Frontend and Backend Integration — InProgress (started 2026-12-12)

Owner direction: OpenAI key and Supabase implementation/auth are deferred;
Phase 5 proceeds against the FastAPI APIs only, with honest backend
configuration/database errors surfaced in the UI.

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
