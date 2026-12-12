# OpportunityAI

**AI-powered opportunity discovery, structured extraction, and deterministic eligibility matching for students.**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-6.0-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS v4](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?logo=supabase&logoColor=white)](https://supabase.com/)

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [How It Works](#how-it-works)
- [API Documentation](#api-documentation)
- [Testing & Verification](#testing--verification)
- [Challenges and Solutions](#challenges-and-solutions)
- [Future Improvements](#future-improvements)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgements](#acknowledgements)

---

## Overview

Finding scholarships, fellowships, grants, and internships is fragmented and time-consuming. Students often wade through outdated blog posts, vague eligibility criteria, and broken links.

**OpportunityAI** automates the entire pipeline:
1. **Discovers** live opportunities from the web using **Olostep** search and scraping.
2. **Extracts** structured fields (deadlines, funding type, degree level, nationality/country rules, required skills) using **Groq** (or OpenRouter / OpenAI-compatible LLMs).
3. **Validates** records and filters out incomplete or low-quality entries.
4. **Matches** students deterministically in Python (`0–100` relevance score + explicit eligibility status), never leaving eligibility decisions to LLM guesswork.

### Who Can Benefit
- **Undergraduate, Master's, and PhD students** searching for funded scholarships, fellowships, grants, and internships.
- **University career & advising teams** looking for evidence-backed, structured opportunity feeds.

### Screenshots

#### 1. Landing Page
Interactive hero and category deck (`SCHOLARSHIPS`, `FELLOWSHIPS`, `GRANTS`, `INTERNSHIPS`) with quick navigation into the dashboard.

![OpportunityAI Landing Page](frontend/src/assets/Screenshot%202026-12-13%20025450.png)

#### 2. Dashboard Overview
Live opportunity counts, upcoming deadlines, top recommendations, and a **Quick discovery** panel powered by Olostep Search, Olostep Scrape, and Groq Extract.

![OpportunityAI Dashboard](frontend/src/assets/Screenshot%202026-12-13%20025558.png)

#### 3. Explore All Opportunities
Filterable directory of all discovered opportunities (by type, country, funding, status, and keyword) with structured deadlines, degree levels, and source evidence.

![Explore All Opportunities](frontend/src/assets/Screenshot%202026-12-13%20025618.png)

#### 4. AI Recommendations
Deterministic eligibility breakdown (`Eligible`, `Uncertain`, `Ineligible`) with one-click match generation and discovery.

![AI Recommendations](frontend/src/assets/Screenshot%202026-12-13%20025630.png)

---

## Key Features

- **Automated Web Discovery (`POST /discovery/run`)**: Generates targeted search queries from a student's profile, searches via Olostep, scrapes candidate pages, and extracts structured opportunity records.
- **Deterministic Eligibility Engine**: Pure Python rules evaluate nationality, degree level, field of study, CGPA, and skills to classify opportunities as `eligible`, `partial`, or `ineligible` with transparent reasons.
- **Personalized Relevance Scoring**: Ranks opportunities on a `0–100` scale based on profile alignment.
- **Full-Stack Dashboard**:
  - **Landing Page**: Interactive story deck and opportunity preview.
  - **Dashboard**: Live counts, quick discovery trigger, top recommendations, upcoming deadlines, and recent agent activity.
  - **My Profile**: Create, load by email, or update student profiles.
  - **Explore All**: Filterable catalog of all discovered opportunities.
  - **AI Recommendations**: Personalized, eligibility-checked matches.
  - **Saved**: Bookmark and manage opportunities.
  - **Agent Activity**: Real-time pipeline logs for discovery, extraction, and matching events.

---

## System Architecture

```mermaid
flowchart LR
    UI["React + Vite Frontend\n(Landing + 6-Tab Dashboard)"] -->|REST / JSON| API["FastAPI Backend\n(app/main.py)"]
    API --> DISC["Discovery Service\n(Olostep Search + Scrape)"]
    DISC --> EXT["Extraction Service\n(Groq / OpenRouter LLM)"]
    EXT --> VAL["Validation Service\n(Pydantic + Rules)"]
    VAL --> DB[("Supabase PostgreSQL\n(supabase/schema.sql)")]
    API --> MATCH["Deterministic Matching\n& Eligibility Engine"]
    MATCH --> DB
```

---

## Technology Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS v4 | Landing page and 6-tab interactive dashboard |
| **Backend** | Python 3.11+, FastAPI, Pydantic v2, Uvicorn | REST API, request validation, CORS, and pipeline orchestration |
| **Web Discovery** | Olostep API (`/v1/searches`, `/v1/scrapes`) via `httpx` | Live web search and clean Markdown/HTML page scraping |
| **LLM Extraction** | Groq (`llama-3.3-70b-versatile`) / OpenRouter / OpenAI SDK | Structured JSON extraction from scraped web pages |
| **Database** | Supabase PostgreSQL (`supabase/schema.sql`) | Persistent storage for students, opportunities, matches, bookmarks, and logs |
| **Testing & Lint** | `pytest`, `ruff`, `eslint`, `tsc` | Unit/API tests and static type/lint checks |

---

## Project Structure

```text
.
├── app/
│   ├── core/
│   │   └── config.py               # Environment settings (Pydantic Settings)
│   ├── schemas/                    # Pydantic request/response models
│   ├── services/
│   │   ├── discovery_service.py    # Query generation + discovery pipeline
│   │   ├── eligibility_service.py  # Deterministic Python eligibility rules
│   │   ├── extraction_service.py   # LLM-based structured data extraction
│   │   ├── matching_service.py     # 0–100 relevance scoring
│   │   ├── olostep_service.py      # Olostep Search & Scrape API client
│   │   ├── supabase_service.py     # Supabase REST persistence layer
│   │   └── validation_service.py   # Opportunity data validation
│   └── main.py                     # FastAPI application & route definitions
├── frontend/
│   ├── public/assets/              # Visual assets (bali.jpg, bg.jpg, sprout.jpg)
│   ├── src/
│   │   ├── components/             # Layout, OpportunityCard, StatusBadge, States
│   │   ├── lib/                    # API client (api.ts) and formatters
│   │   ├── pages/                  # LandingPage, DashboardPage, ExplorePage, etc.
│   │   ├── App.tsx                 # Root state & navigation
│   │   └── types.ts                # Shared TypeScript interfaces
│   ├── package.json
│   └── vite.config.ts
├── scripts/
│   ├── verify_scrape.py            # Manual Olostep scrape check
│   └── verify_search.py            # Manual Olostep search check
├── supabase/
│   └── schema.sql                  # PostgreSQL schema for Supabase
├── tests/                          # Pytest suite (API, matching, discovery, services)
├── .env.example                    # Backend environment template
├── pyproject.toml                  # Python dependencies & tool config
└── README.md
```

---

## Getting Started

### Prerequisites

- **Python 3.11+** (recommended: [`uv`](https://docs.astral.sh/uv/) or `pip`)
- **Node.js 18+** and **npm**
- Accounts / API keys for:
  - [Olostep](https://www.olostep.com/)
  - [Supabase](https://supabase.com/)
  - [Groq](https://console.groq.com/) (or OpenRouter / OpenAI)

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd Olostep
```

### 2. Configure Environment Variables

Copy the example environment file and fill in your credentials:

```bash
# Windows (PowerShell)
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```

Optionally configure `frontend/.env` if your backend runs on a non-default URL (defaults to `http://127.0.0.1:8000`).

### 3. Set Up the Database

Run the SQL in [`supabase/schema.sql`](supabase/schema.sql) inside your Supabase project's **SQL Editor** to create the required tables (`students`, `opportunities`, `matches`, `saved_opportunities`, `agent_logs`).

### 4. Install & Run the Backend

Using `uv` (recommended):

```bash
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

Or using `pip`:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload --port 8000
```

The backend API will be available at `http://127.0.0.1:8000` (interactive docs at `http://127.0.0.1:8000/docs`).

### 5. Install & Run the Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` in your browser.

---

## Environment Variables

### Backend (`.env`)

| Variable | Required | Description | Example |
| :--- | :--- | :--- | :--- |
| `OLOSTEP_API_KEY` | Yes | API key for Olostep search & scrape | `your-olostep-api-key` |
| `SUPABASE_URL` | Yes | Your Supabase project URL | `https://your-project-ref.supabase.co` |
| `SUPABASE_ANON_KEY` | Yes | Supabase anonymous/public key | `your-supabase-anon-key` |
| `SUPABASE_SERVICE_ROLE_KEY` | Optional | Service role key (server-side only) | `your-service-role-key` |
| `GROQ_API_KEY` | Yes* | Groq (`gsk_...`) or OpenRouter (`sk-or-v1-...`) key | `gsk_your-groq-key` |
| `GROQ_MODEL` | Optional | Override extraction model | `llama-3.3-70b-versatile` |
| `GROQ_BASE_URL` | Optional | Override OpenAI-compatible base URL | `https://api.groq.com/openai/v1` |
| `OPENAI_API_KEY` | Fallback | Used only if `GROQ_API_KEY` is unset | `sk-your-openai-key` |
| `CORS_ALLOW_ORIGINS` | Optional | Comma-separated allowed frontend origins | `http://localhost:5173,http://127.0.0.1:5173` |

> *Security note: Never place backend API keys in `frontend/` or prefix them with `VITE_`, as Vite exposes `VITE_*` variables in the browser bundle.*

### Frontend (`frontend/.env`)

| Variable | Required | Description | Default |
| :--- | :--- | :--- | :--- |
| `VITE_API_URL` | Optional | Base URL of the FastAPI backend | `http://127.0.0.1:8000` |

---

## How It Works

1. **Profile Creation**: A student creates or loads their profile (degree, field of study, nationality, CGPA, skills, preferred countries, and funding preferences).
2. **Discovery Pipeline**: Triggering discovery (`POST /discovery/run`) builds targeted search queries, fetches results via Olostep, scrapes the resulting pages, extracts structured opportunity JSON via Groq, validates the schema, and stores unique opportunities in Supabase.
3. **Deterministic Matching**: Running match generation (`POST /students/{student_id}/matches/generate`) evaluates every stored opportunity against the student's profile using pure Python rules, producing an eligibility status and `0–100` relevance score.
4. **Review & Bookmark**: Students browse recommendations, inspect eligibility reasoning, bookmark opportunities, and monitor pipeline events in **Agent Activity**.

---

## API Documentation

<details>
<summary>Click to view core FastAPI endpoints (verified in <code>app/main.py</code>)</summary>

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Health check |
| `POST` | `/scrapes` | Run an Olostep scrape on a target URL |
| `POST` | `/students` | Create a new student profile |
| `GET` | `/students/by-email` | Look up a student profile by email |
| `GET` | `/students/{student_id}` | Fetch a student profile by ID |
| `PATCH` | `/students/{student_id}` | Update a student profile |
| `POST` | `/opportunities` | Create/store an opportunity |
| `GET` | `/opportunities` | List opportunities with optional filters |
| `GET` | `/opportunities/{opportunity_id}` | Fetch a single opportunity |
| `POST` | `/discovery/run` | Run automated Olostep + LLM discovery pipeline |
| `POST` | `/students/{student_id}/matches/generate` | Generate deterministic matches for a student |
| `GET` | `/students/{student_id}/matches` | List stored matches for a student |
| `GET` | `/students/{student_id}/recommendations` | Get ranked eligible recommendations |
| `POST` | `/students/{student_id}/saved-opportunities` | Bookmark an opportunity |
| `GET` | `/students/{student_id}/saved-opportunities` | List bookmarked opportunities |
| `DELETE` | `/saved-opportunities/{saved_id}` | Remove a bookmark |
| `POST` | `/agent-logs` | Create an agent activity log entry |
| `GET` | `/agent-logs` | List agent activity logs |

</details>

---

## Testing & Verification

### Backend Tests & Linting

```bash
# Run pytest suite
uv run pytest

# Run ruff linter
uv run ruff check .
```

### Frontend Build & Linting

```bash
cd frontend
npm run build
npm run lint
```

---

## Challenges and Solutions

- **LLM Hallucinations in Eligibility**: Relying on LLMs to decide whether a student qualifies for a scholarship can produce false positives. **Solution**: Separated concerns—LLMs only extract structured facts from scraped pages, while `eligibility_service.py` and `matching_service.py` compute eligibility and scores deterministically in Python.
- **Provider Flexibility**: Different environments may use Groq or OpenRouter keys. **Solution**: `app/core/config.py` auto-detects the provider endpoint and default model from the API key prefix (`gsk_` vs `sk-or-v1-`).

---

## Future Improvements

- Add user authentication (e.g., Supabase Auth) so students can securely manage personal profiles across devices.
- Schedule automated background discovery runs for saved student preferences.
- Add deadline reminder notifications and application checklist tracking.

---

## Contributing

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/your-feature`).
3. Commit your changes and ensure `pytest`, `ruff check .`, and `npm run build` pass.
4. Open a Pull Request describing your changes.

---

## License

`TODO`: Add a `LICENSE` file to the repository root and specify the chosen license here.

---

## Acknowledgements

- [Olostep](https://www.olostep.com/) for web search and scraping APIs
- [Groq](https://groq.com/) for fast LLM inference
- [Supabase](https://supabase.com/) for PostgreSQL hosting
- [FastAPI](https://fastapi.tiangolo.com/), [React](https://react.dev/), and [Tailwind CSS](https://tailwindcss.com/)
