"""FastAPI application for OpportunityAI (modular monolith).

Endpoints:
- ``GET /health``  — liveness + which API keys are configured (booleans only)
- ``POST /scrapes`` — scrape one URL via :class:`OlostepService`
- Students / opportunities / matches / saved opportunities / agent logs
  via :class:`SupabaseService` (Phase 2; no auth yet — login/signup deferred)
- ``POST /students/{id}/matches/generate`` + ``GET .../recommendations``
  via the Phase 4 eligibility/matching engines

The browser only ever talks to this backend; Olostep/Groq/Supabase keys
stay server-side.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import ConfigurationError, Settings, get_settings
from app.schemas.discovery import DiscoveryRunRequest, DiscoveryRunResponse
from app.schemas.matching import MatchingRunRequest, MatchingRunResponse
from app.schemas.olostep import ScrapeRequest, ScrapeResponse
from app.schemas.opportunity import (
    AgentLogCreate,
    AgentLogResponse,
    MatchResponse,
    OpportunityCreate,
    OpportunityListResponse,
    OpportunityResponse,
    OpportunityStatus,
    OpportunityType,
    SavedOpportunityCreate,
    SavedOpportunityResponse,
    StudentCreate,
    StudentResponse,
    StudentUpdate,
)
from app.services.discovery_service import (
    DiscoveryPipelineService,
    DiscoveryStudentNotFoundError,
)
from app.services.extraction_service import ExtractionService
from app.services.matching_service import MatchingService, MatchingStudentNotFoundError
from app.services.olostep_service import (
    OlostepAuthenticationError,
    OlostepBadRequestError,
    OlostepError,
    OlostepService,
    OlostepTimeoutError,
)
from app.services.supabase_service import (
    SupabaseConflictError,
    SupabaseError,
    SupabaseService,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    olostep_service = OlostepService(settings)
    supabase_service = SupabaseService(settings)
    extraction_service = ExtractionService(settings)
    discovery_pipeline = DiscoveryPipelineService(
        olostep=olostep_service,
        extraction=extraction_service,
        supabase=supabase_service,
    )
    matching_service = MatchingService(supabase_service)
    app.state.settings = settings
    app.state.olostep_service = olostep_service
    app.state.supabase_service = supabase_service
    app.state.extraction_service = extraction_service
    app.state.discovery_pipeline = discovery_pipeline
    app.state.matching_service = matching_service
    try:
        yield
    finally:
        await olostep_service.aclose()
        await supabase_service.aclose()
        await extraction_service.aclose()


app = FastAPI(title="OpportunityAI API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_olostep_service(request: Request) -> OlostepService:
    """Return the process-wide Olostep service created during startup."""
    return request.app.state.olostep_service  # type: ignore[no-any-return]


def get_supabase_service(request: Request) -> SupabaseService:
    """Return the process-wide Supabase service created during startup."""
    return request.app.state.supabase_service  # type: ignore[no-any-return]


def get_discovery_pipeline(request: Request) -> DiscoveryPipelineService:
    """Return the process-wide discovery pipeline created during startup."""
    return request.app.state.discovery_pipeline  # type: ignore[no-any-return]


def get_matching_service(request: Request) -> MatchingService:
    """Return the process-wide matching service created during startup."""
    return request.app.state.matching_service  # type: ignore[no-any-return]


@app.exception_handler(ConfigurationError)
async def configuration_error_handler(request: Request, exc: ConfigurationError) -> JSONResponse:
    logger.error("configuration_error path=%s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": f"Server configuration error: {exc}"},
    )


@app.exception_handler(OlostepAuthenticationError)
async def authentication_error_handler(
    request: Request, exc: OlostepAuthenticationError
) -> JSONResponse:
    logger.warning("olostep_authentication_failed status=%s", exc.status_code)
    return JSONResponse(
        status_code=502,
        content={
            "detail": ("Olostep authentication failed. Check the server API key configuration.")
        },
    )


@app.exception_handler(OlostepBadRequestError)
async def bad_request_error_handler(request: Request, exc: OlostepBadRequestError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(OlostepTimeoutError)
async def timeout_error_handler(request: Request, exc: OlostepTimeoutError) -> JSONResponse:
    return JSONResponse(status_code=504, content={"detail": str(exc)})


@app.exception_handler(OlostepError)
async def olostep_error_handler(request: Request, exc: OlostepError) -> JSONResponse:
    logger.warning(
        "olostep_request_failed error_type=%s status=%s code=%s",
        type(exc).__name__,
        getattr(exc, "status_code", None),
        getattr(exc, "code", None),
    )
    return JSONResponse(status_code=502, content={"detail": "Olostep API request failed."})


@app.exception_handler(SupabaseConflictError)
async def supabase_conflict_handler(request: Request, exc: SupabaseConflictError) -> JSONResponse:
    logger.warning("supabase_conflict status=%s code=%s", exc.status_code, exc.code)
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(SupabaseError)
async def supabase_error_handler(request: Request, exc: SupabaseError) -> JSONResponse:
    logger.warning(
        "supabase_request_failed error_type=%s status=%s code=%s",
        type(exc).__name__,
        exc.status_code,
        exc.code,
    )
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.exception_handler(DiscoveryStudentNotFoundError)
async def discovery_student_not_found_handler(
    request: Request, exc: DiscoveryStudentNotFoundError
) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(MatchingStudentNotFoundError)
async def matching_student_not_found_handler(
    request: Request, exc: MatchingStudentNotFoundError
) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.get("/health")
async def health(request: Request) -> dict[str, object]:
    settings: Settings = request.app.state.settings
    return {
        "status": "ok",
        "olostep_api_key_configured": settings.api_key_configured,
        "supabase_configured": settings.supabase_configured,
        "groq_configured": settings.groq_configured,
        "llm_configured": settings.llm_configured,
        # Deprecated alias kept so older clients/tests keep working.
        "openai_configured": settings.openai_configured,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
    }


@app.post("/scrapes", response_model=ScrapeResponse)
async def create_scrape(
    payload: ScrapeRequest,
    service: Annotated[OlostepService, Depends(get_olostep_service)],
) -> ScrapeResponse:
    """Scrape ``payload.url_to_scrape`` and return the extracted content."""
    return await service.create_scrape(payload)


# ---------------------------------------------------------------------------
# Phase 2 endpoints (no auth yet — login/signup deferred)
# ---------------------------------------------------------------------------
SupabaseDep = Annotated[SupabaseService, Depends(get_supabase_service)]


async def _require_student(service: SupabaseService, student_id: UUID) -> StudentResponse:
    student = await service.get_student(student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    return student


async def _require_opportunity(
    service: SupabaseService, opportunity_id: UUID
) -> OpportunityResponse:
    opportunity = await service.get_opportunity(opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")
    return opportunity


@app.post("/students", response_model=StudentResponse, status_code=201)
async def create_student(payload: StudentCreate, service: SupabaseDep) -> StudentResponse:
    return await service.create_student(payload)


@app.get("/students/by-email", response_model=StudentResponse)
async def get_student_by_email(email: str, service: SupabaseDep) -> StudentResponse:
    student = await service.get_student_by_email(email.strip().lower())
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    return student


@app.get("/students/{student_id}", response_model=StudentResponse)
async def get_student(student_id: UUID, service: SupabaseDep) -> StudentResponse:
    return await _require_student(service, student_id)


@app.patch("/students/{student_id}", response_model=StudentResponse)
async def update_student(
    student_id: UUID, payload: StudentUpdate, service: SupabaseDep
) -> StudentResponse:
    await _require_student(service, student_id)
    updated = await service.update_student(student_id, payload)
    if updated is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    return updated


@app.post("/opportunities", response_model=OpportunityResponse, status_code=201)
async def create_opportunity(
    payload: OpportunityCreate, service: SupabaseDep
) -> OpportunityResponse:
    return await service.create_opportunity(payload)


@app.get("/opportunities", response_model=OpportunityListResponse)
async def list_opportunities(
    service: SupabaseDep,
    opportunity_type: OpportunityType | None = None,
    country: str | None = None,
    funding_type: str | None = None,
    status: OpportunityStatus | None = None,
    q: str | None = Query(default=None, min_length=1),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> OpportunityListResponse:
    """List ALL opportunities, one page at a time.

    Never filtered by a student's eligibility. ``total`` counts every row
    matching the active filters, so clients can page with limit/offset
    until all matching opportunities are shown.
    """
    items, total = await service.list_opportunities_page(
        opportunity_type=opportunity_type,
        country=country,
        funding_type=funding_type,
        status=status,
        q=q,
        limit=limit,
        offset=offset,
    )
    return OpportunityListResponse(items=items, total=total, limit=limit, offset=offset)


@app.get("/opportunities/{opportunity_id}", response_model=OpportunityResponse)
async def get_opportunity(opportunity_id: UUID, service: SupabaseDep) -> OpportunityResponse:
    return await _require_opportunity(service, opportunity_id)


@app.get("/students/{student_id}/matches", response_model=list[MatchResponse])
async def list_matches(student_id: UUID, service: SupabaseDep) -> list[MatchResponse]:
    await _require_student(service, student_id)
    return await service.list_matches_for_student(student_id)


@app.post(
    "/saved-opportunities",
    response_model=SavedOpportunityResponse,
    status_code=201,
)
async def create_saved_opportunity(
    payload: SavedOpportunityCreate, service: SupabaseDep
) -> SavedOpportunityResponse:
    await _require_student(service, payload.student_id)
    await _require_opportunity(service, payload.opportunity_id)
    return await service.create_saved(payload)


@app.get(
    "/students/{student_id}/saved-opportunities",
    response_model=list[SavedOpportunityResponse],
)
async def list_saved_opportunities(
    student_id: UUID, service: SupabaseDep
) -> list[SavedOpportunityResponse]:
    await _require_student(service, student_id)
    return await service.list_saved_for_student(student_id)


@app.delete("/saved-opportunities/{saved_id}", status_code=204)
async def delete_saved_opportunity(saved_id: UUID, service: SupabaseDep) -> Response:
    if not await service.delete_saved(saved_id):
        raise HTTPException(status_code=404, detail="Saved opportunity not found.")
    return Response(status_code=204)


@app.post("/agent-logs", response_model=AgentLogResponse, status_code=201)
async def create_agent_log(payload: AgentLogCreate, service: SupabaseDep) -> AgentLogResponse:
    if payload.student_id is not None:
        await _require_student(service, payload.student_id)
    return await service.create_agent_log(payload)


@app.get("/agent-logs", response_model=list[AgentLogResponse])
async def list_agent_logs(
    service: SupabaseDep,
    student_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> list[AgentLogResponse]:
    return await service.list_agent_logs(student_id=student_id, limit=limit)


@app.post("/discovery/run", response_model=DiscoveryRunResponse)
async def run_discovery(
    payload: DiscoveryRunRequest,
    pipeline: Annotated[DiscoveryPipelineService, Depends(get_discovery_pipeline)],
) -> DiscoveryRunResponse:
    """Run search → scrape → extract → validate → save discovery.

    Provide ``queries`` directly, or a ``student_id`` to generate queries
    from the student's profile. Per-URL failures are isolated and reported
    in the summary; real progress is written to ``agent_logs``.
    """
    return await pipeline.run(payload)


@app.post("/students/{student_id}/matches/generate", response_model=MatchingRunResponse)
async def generate_matches(
    student_id: UUID,
    payload: MatchingRunRequest,
    service: Annotated[MatchingService, Depends(get_matching_service)],
) -> MatchingRunResponse:
    """Evaluate eligibility + relevance against stored opportunities; upsert matches."""
    return await service.generate_matches(student_id, payload)


@app.get("/students/{student_id}/recommendations", response_model=list[MatchResponse])
async def list_recommendations(
    student_id: UUID,
    service: Annotated[MatchingService, Depends(get_matching_service)],
    limit: int = Query(default=10, ge=1, le=100),
) -> list[MatchResponse]:
    """Eligible stored matches ranked by relevance score (highest first)."""
    return await service.get_recommendations(student_id, limit=limit)


if __name__ == "__main__":
    import uvicorn

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
