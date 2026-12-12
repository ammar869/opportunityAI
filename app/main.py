"""FastAPI application for OpportunityAI (modular monolith).

Endpoints:
- ``GET /health``  — liveness + which API keys are configured (booleans only)
- ``POST /scrapes`` — scrape one URL via :class:`OlostepService`
- Students / opportunities / matches / saved opportunities / agent logs
  via :class:`SupabaseService` (Phase 2; no auth yet — login/signup deferred)

The browser only ever talks to this backend; Olostep/OpenAI/Supabase keys
stay server-side.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import ConfigurationError, Settings, get_settings
from app.schemas.olostep import ScrapeRequest, ScrapeResponse
from app.schemas.opportunity import (
    AgentLogCreate,
    AgentLogResponse,
    MatchResponse,
    OpportunityCreate,
    OpportunityResponse,
    OpportunityStatus,
    OpportunityType,
    SavedOpportunityCreate,
    SavedOpportunityResponse,
    StudentCreate,
    StudentResponse,
    StudentUpdate,
)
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
    app.state.settings = settings
    app.state.olostep_service = olostep_service
    app.state.supabase_service = supabase_service
    try:
        yield
    finally:
        await olostep_service.aclose()
        await supabase_service.aclose()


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


@app.exception_handler(ConfigurationError)
async def configuration_error_handler(request: Request, exc: ConfigurationError) -> JSONResponse:
    logger.error("olostep_configuration_error path=%s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Server configuration error: OLOSTEP_API_KEY is not configured."},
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


@app.get("/health")
async def health(request: Request) -> dict[str, object]:
    settings: Settings = request.app.state.settings
    return {
        "status": "ok",
        "olostep_api_key_configured": settings.api_key_configured,
    }


@app.post("/scrapes", response_model=ScrapeResponse)
async def create_scrape(
    payload: ScrapeRequest,
    service: Annotated[OlostepService, Depends(get_olostep_service)],
) -> ScrapeResponse:
    """Scrape ``payload.url_to_scrape`` and return the extracted content."""
    return await service.create_scrape(payload)


if __name__ == "__main__":
    import uvicorn

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
