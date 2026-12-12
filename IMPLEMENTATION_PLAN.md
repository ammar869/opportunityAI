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


## Phase 5: Frontend and Backend Integration — Completed (2026-12-12; live data flows pending owner-deferred Supabase schema/OpenAI key)

Owner direction: OpenAI key and Supabase implementation/auth are deferred;
Phase 5 proceeds against the FastAPI APIs only, with honest backend
configuration/database errors surfaced in the UI.

- [x] Build the six pages: Dashboard, My Profile, Explore All Opportunities,
      AI Recommendations, Saved Opportunities, Agent Activity
- [x] Build reusable UI components (layout/sidebar, opportunity card,
      type/status/eligibility badges, deadline labels, loading/error/empty
      states, evidence and matching-reason disclosures)
- [x] Connect all pages to backend APIs through `frontend/src/lib/api.ts`
      (no direct Olostep/OpenAI/Supabase calls or secrets from the browser)
- [x] Implement loading, error, and empty states on every page
- [x] Explore page shows ALL opportunities with filters (type, country,
      funding, deadline/status, keyword) — never hides ineligible items
- [x] Wire profile create/load/update, save/unsave bookmarks, discovery,
      deterministic match generation, recommendations, and agent logs
- [x] Add Vite origins 5173/5174 to backend CORS defaults
- [x] Verify `npm run build`, `npm run lint`, backend `pytest`/`ruff`, and
      live frontend/backend/docs/CORS responses
- Note: creating an actual student/opportunity in the UI still requires
  the owner's later `supabase/schema.sql` run; discovery extraction still
  requires the owner's later OpenAI key. Those external steps were
  explicitly deferred and are not faked in the UI.

**Exit criteria:** full demo flow completable through the UI alone.

## Phase 6: Testing and Finalization — Completed (agent-controlled scope, 2026-12-12)

Owner explicitly deferred the OpenAI key and Supabase implementation/auth
to later and instructed completion of all agent-controlled phases. Live
persistence/deployment items depending on those owner steps are listed as
pending below rather than faked.

- [x] Test frontend and backend (`npm run lint`, `npm run build`,
      `uv run ruff check .`, `uv run pytest -q` — 57 passed)
- [x] Test browser-to-backend integration live (frontend 200, backend
      `/health`/`/docs` 200, CORS origin `http://localhost:5174` accepted)
- [x] Test honest deferred-setup paths (missing Supabase tables → backend
      502 schema hint shown by API/UI client; missing OpenAI key →
      discovery config error before spending credits)
- [x] Fix integration issues found in review (CORS 5174, profile state
      synchronization, React lint issues)
- [x] Security scan: no API keys/service-role values or bearer secrets in
      frontend source; only backend health booleans/provider labels appear
- [x] Improve UI/error handling (shared loading/error/empty states and
      FastAPI detail parsing)
- [x] Prepare final demo runbook and sample profile flow in `README.md`
- [ ] **Pending owner steps (explicitly deferred):** run
      `supabase/schema.sql`; add `OPENAI_API_KEY` later; then run a fresh
      profile through Profile → Dashboard/Recommendations discovery →
      Agent Activity → Recommendations → Explore/Save
- [ ] Deploy — not performed: no deployment target/credentials were
      provided, and production data services remain owner-deferred

**Exit criteria (revised by owner deferral):** all agent-controlled code,
tests, docs, and local live-server checks are complete; the remaining
fresh-profile live run and deployment occur after the owner's Supabase /
OpenAI setup.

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

- Backend: `http://127.0.0.1:8000` — re-verified 2026-12-12 with Phase 5
  code: `/health` → `{"status":"ok","olostep_api_key_configured":true,
  "supabase_configured":true,"openai_configured":false}`; Swagger UI
  `http://127.0.0.1:8000/docs` → HTTP 200; CORS accepts
  `http://localhost:5174`. Started via
  `uv run uvicorn app.main:app --port 8000`.
- Frontend: Vite dev server verified responding at
  `http://localhost:5174/` (HTTP 200, title `OpportunityAI`) on
  2026-12-12; standard port when 5173 is free is
  `http://localhost:5173/`. Both 5173 and 5174 are in the backend CORS
  defaults.
- Supabase: project URL + anon key in `.env` accepted by PostgREST;
  tables pending owner's later run of `supabase/schema.sql` (explicitly
  deferred by owner).
