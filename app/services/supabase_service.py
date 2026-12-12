"""Supabase (PostgreSQL) data access via the PostgREST API.

Uses ``httpx`` directly against ``{SUPABASE_URL}/rest/v1`` so the service is
async-native (matches the FastAPI/Olostep services), has explicit timeouts,
performs no hidden retries, and is testable with ``httpx.MockTransport``.
The API key (service-role preferred, else anon) is read server-side at call
time and is never logged or included in errors. There is no auth yet —
login/signup is deferred; see IMPLEMENTATION_PLAN.md.
"""

import logging
import re
import time
from typing import Any, Self
from uuid import UUID

import httpx

from app.core.config import ConfigurationError, Settings, get_settings
from app.schemas.opportunity import (
    AgentLogCreate,
    AgentLogResponse,
    MatchResponse,
    OpportunityCreate,
    OpportunityResponse,
    SavedOpportunityCreate,
    SavedOpportunityResponse,
    StudentCreate,
    StudentResponse,
    StudentUpdate,
)

logger = logging.getLogger(__name__)


class SupabaseError(Exception):
    """Base class for Supabase errors (messages are safe to log)."""

    def __init__(
        self, message: str, *, status_code: int | None = None, code: str | None = None
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class SupabaseAPIError(SupabaseError):
    """Upstream Supabase/PostgREST failure (including missing tables)."""


class SupabaseConflictError(SupabaseError):
    """Uniqueness/FK conflict (HTTP 409), e.g. duplicate email or source_url."""


def _sanitize_search(value: str) -> str:
    return re.sub(r"[%(),]", "", value).strip()


class SupabaseService:
    """Reusable async client for the OpportunityAI Supabase tables."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings if settings is not None else get_settings()
        self._transport = transport
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    def _get_client(self, api_key: str) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=f"{self._settings.require_supabase_url()}/rest/v1",
                headers={
                    "apikey": api_key,
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                timeout=httpx.Timeout(connect=10.0, read=30.0, write=10.0, pool=10.0),
                follow_redirects=False,
                transport=self._transport,
            )
        return self._client

    async def _send_request(
        self,
        method: str,
        table: str,
        *,
        params: dict[str, str] | None = None,
        json_body: Any = None,
        prefer: str | None = None,
    ) -> httpx.Response:
        """Make one PostgREST request (no retries); return the raw response.

        Raises a mapped SupabaseError for any non-2xx status.
        """
        api_key = self._settings.require_supabase_key()
        headers = {"Prefer": prefer} if prefer else None
        started = time.monotonic()
        try:
            response = await self._get_client(api_key).request(
                method,
                f"/{table}",
                params=params,
                json=json_body,
                headers=headers,
            )
        except httpx.TimeoutException as exc:
            raise SupabaseAPIError("Supabase request timed out.", code="timeout") from exc
        except httpx.HTTPError as exc:
            raise SupabaseAPIError(
                "Could not reach Supabase. Check SUPABASE_URL and network connectivity.",
                code="connection_error",
            ) from exc

        # 206 Partial Content: PostgREST returns it for count=exact paging
        # when the requested range is a strict subset of the total.
        if response.status_code in {200, 201, 204, 206}:
            return response
        raise self._build_error(table, response, elapsed_ms=(time.monotonic() - started) * 1000)

    @staticmethod
    def _response_json(response: httpx.Response) -> Any:
        if response.status_code == 204 or not response.content:
            return None
        try:
            return response.json()
        except ValueError as exc:
            raise SupabaseAPIError(
                "Supabase returned a non-JSON response.",
                status_code=response.status_code,
            ) from exc

    async def _request(
        self,
        method: str,
        table: str,
        *,
        params: dict[str, str] | None = None,
        json_body: Any = None,
        prefer: str | None = None,
    ) -> Any:
        """Make one PostgREST request (no retries) and return parsed JSON."""
        response = await self._send_request(
            method, table, params=params, json_body=json_body, prefer=prefer
        )
        return self._response_json(response)

    def _build_error(
        self, table: str, response: httpx.Response, *, elapsed_ms: float
    ) -> SupabaseError:
        code: str | None = None
        message: str | None = None
        try:
            payload = response.json()
            if isinstance(payload, dict):
                code = payload.get("code")
                message = payload.get("message")
        except ValueError:
            payload = None
        logger.warning(
            "supabase_request_failed table=%s status=%s code=%s elapsed_ms=%.0f",
            table,
            response.status_code,
            code,
            elapsed_ms,
        )
        status = response.status_code
        if status == 409:
            return SupabaseConflictError(
                "A record with the same unique value already exists.",
                status_code=status,
                code=code,
            )
        if status in {401, 403}:
            return SupabaseAPIError(
                "Supabase rejected the configured API key. Check "
                "SUPABASE_ANON_KEY / SUPABASE_SERVICE_ROLE_KEY and RLS policies.",
                status_code=status,
                code=code,
            )
        if status == 404 and (code == "PGRST205" or (message and "find the table" in message)):
            return SupabaseAPIError(
                f"Supabase table '{table}' does not exist yet. Run "
                "supabase/schema.sql in the Supabase SQL Editor.",
                status_code=status,
                code=code,
            )
        return SupabaseAPIError(
            (message or "Supabase request failed.")[:300],
            status_code=status,
            code=code,
        )

    # -- low-level helpers ---------------------------------------------------
    async def _insert(self, table: str, payload: dict[str, Any]) -> dict[str, Any]:
        rows = await self._request("POST", table, json_body=payload, prefer="return=representation")
        if not rows:
            raise SupabaseAPIError("Supabase insert returned no row.", code="empty_response")
        return rows[0]

    async def _select(
        self, table: str, params: dict[str, str] | None = None
    ) -> list[dict[str, Any]]:
        rows = await self._request("GET", table, params=params)
        return rows or []

    async def _select_with_total(
        self, table: str, params: dict[str, str]
    ) -> tuple[list[dict[str, Any]], int]:
        """Select rows and the filter-wide total via PostgREST count=exact.

        The total (all rows matching the filters, before limit/offset) is
        read from the Content-Range header, e.g. ``0-24/137``. Falls back
        to ``offset + len(rows)`` when the header is unavailable.
        """
        response = await self._send_request("GET", table, params=params, prefer="count=exact")
        rows = self._response_json(response) or []
        total: int | None = None
        content_range = response.headers.get("content-range", "")
        if "/" in content_range:
            tail = content_range.rsplit("/", 1)[-1].strip()
            try:
                total = int(tail)
            except ValueError:
                total = None
        if total is None:
            offset = int(params.get("offset") or 0)
            total = offset + len(rows)
        return rows, total

    async def _select_one(self, table: str, params: dict[str, str]) -> dict[str, Any] | None:
        merged = {**params, "limit": "1"}
        rows = await self._select(table, merged)
        return rows[0] if rows else None

    # -- students ------------------------------------------------------------
    async def create_student(self, data: StudentCreate) -> StudentResponse:
        row = await self._insert("students", data.model_dump(mode="json"))
        return StudentResponse.model_validate(row)

    async def get_student(self, student_id: UUID) -> StudentResponse | None:
        row = await self._select_one("students", {"id": f"eq.{student_id}"})
        return StudentResponse.model_validate(row) if row else None

    async def get_student_by_email(self, email: str) -> StudentResponse | None:
        row = await self._select_one("students", {"email": f"eq.{email}"})
        return StudentResponse.model_validate(row) if row else None

    async def update_student(self, student_id: UUID, data: StudentUpdate) -> StudentResponse | None:
        payload = data.model_dump(exclude_unset=True, mode="json")
        if not payload:
            return await self.get_student(student_id)
        rows = await self._request(
            "PATCH",
            "students",
            params={"id": f"eq.{student_id}"},
            json_body=payload,
            prefer="return=representation",
        )
        return StudentResponse.model_validate(rows[0]) if rows else None

    # -- opportunities ---------------------------------------------------------
    async def create_opportunity(self, data: OpportunityCreate) -> OpportunityResponse:
        row = await self._insert("opportunities", data.model_dump(mode="json"))
        return OpportunityResponse.model_validate(row)

    async def get_opportunity(self, opportunity_id: UUID) -> OpportunityResponse | None:
        row = await self._select_one("opportunities", {"id": f"eq.{opportunity_id}"})
        return OpportunityResponse.model_validate(row) if row else None

    async def get_opportunity_by_source_url(self, source_url: str) -> OpportunityResponse | None:
        """Return the stored opportunity for a source URL, if any (dedupe key)."""
        row = await self._select_one("opportunities", {"source_url": f"eq.{source_url}"})
        return OpportunityResponse.model_validate(row) if row else None

    async def get_opportunity_by_title(self, title: str) -> OpportunityResponse | None:
        """Return a stored opportunity with this exact title, if any.

        Aggregator pages often repost the same scholarship under different
        URLs; exact-title dedupe prevents saving the same opportunity twice.
        """
        value = f'eq."{title}"' if any(c in title for c in ',()"') else f"eq.{title}"
        row = await self._select_one("opportunities", {"title": value})
        return OpportunityResponse.model_validate(row) if row else None

    async def list_opportunities_page(
        self,
        *,
        opportunity_type: str | None = None,
        country: str | None = None,
        funding_type: str | None = None,
        status: str | None = None,
        q: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[OpportunityResponse], int]:
        """Return one page of opportunities plus the filter-wide total."""
        params: dict[str, str] = {
            "select": "*",
            "order": "application_deadline.asc.nullslast,created_at.desc",
            "limit": str(limit),
            "offset": str(offset),
        }
        if opportunity_type:
            params["opportunity_type"] = f"eq.{opportunity_type}"
        if country:
            params["country"] = f"eq.{country}"
        if funding_type:
            params["funding_type"] = f"eq.{funding_type}"
        if status:
            params["status"] = f"eq.{status}"
        if q:
            term = _sanitize_search(q)
            if term:
                params["or"] = f"(title.ilike.%{term}%,organization.ilike.%{term}%)"
        rows, total = await self._select_with_total("opportunities", params)
        return [OpportunityResponse.model_validate(row) for row in rows], total

    async def list_opportunities(
        self,
        *,
        opportunity_type: str | None = None,
        country: str | None = None,
        funding_type: str | None = None,
        status: str | None = None,
        q: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[OpportunityResponse]:
        items, _total = await self.list_opportunities_page(
            opportunity_type=opportunity_type,
            country=country,
            funding_type=funding_type,
            status=status,
            q=q,
            limit=limit,
            offset=offset,
        )
        return items

    # -- matches ---------------------------------------------------------------
    async def list_matches_for_student(self, student_id: UUID) -> list[MatchResponse]:
        rows = await self._select(
            "matches",
            {
                "select": "*",
                "student_id": f"eq.{student_id}",
                "order": "relevance_score.desc.nullslast,created_at.desc",
            },
        )
        matches: list[MatchResponse] = []
        for row in rows:
            match = MatchResponse.model_validate(row)
            match.opportunity = await self.get_opportunity(match.opportunity_id)
            matches.append(match)
        return matches

    async def upsert_match(
        self,
        *,
        student_id: UUID,
        opportunity_id: UUID,
        eligibility_status: str,
        relevance_score: float | None,
        score_breakdown: dict[str, Any],
        reasons: list[str],
    ) -> MatchResponse:
        """Insert or update the (student, opportunity) match row (Phase 4)."""
        payload = {
            "student_id": str(student_id),
            "opportunity_id": str(opportunity_id),
            "eligibility_status": eligibility_status,
            "relevance_score": relevance_score,
            "score_breakdown": score_breakdown,
            "reasons": reasons,
        }
        rows = await self._request(
            "POST",
            "matches",
            params={"on_conflict": "student_id,opportunity_id"},
            json_body=payload,
            prefer="return=representation,resolution=merge-duplicates",
        )
        if not rows:
            raise SupabaseAPIError("Supabase match upsert returned no row.", code="empty_response")
        return MatchResponse.model_validate(rows[0])

    # -- saved opportunities -----------------------------------------------------
    async def create_saved(self, data: SavedOpportunityCreate) -> SavedOpportunityResponse:
        row = await self._insert("saved_opportunities", data.model_dump(mode="json"))
        saved = SavedOpportunityResponse.model_validate(row)
        saved.opportunity = await self.get_opportunity(saved.opportunity_id)
        return saved

    async def list_saved_for_student(self, student_id: UUID) -> list[SavedOpportunityResponse]:
        rows = await self._select(
            "saved_opportunities",
            {
                "select": "*",
                "student_id": f"eq.{student_id}",
                "order": "created_at.desc",
            },
        )
        saved_items: list[SavedOpportunityResponse] = []
        for row in rows:
            saved = SavedOpportunityResponse.model_validate(row)
            saved.opportunity = await self.get_opportunity(saved.opportunity_id)
            saved_items.append(saved)
        return saved_items

    async def delete_saved(self, saved_id: UUID) -> bool:
        rows = await self._request(
            "DELETE",
            "saved_opportunities",
            params={"id": f"eq.{saved_id}"},
            prefer="return=representation",
        )
        return bool(rows)

    # -- agent logs ----------------------------------------------------------------
    async def create_agent_log(self, data: AgentLogCreate) -> AgentLogResponse:
        row = await self._insert("agent_logs", data.model_dump(mode="json"))
        return AgentLogResponse.model_validate(row)

    async def list_agent_logs(
        self, *, student_id: UUID | None = None, limit: int = 50
    ) -> list[AgentLogResponse]:
        params: dict[str, str] = {
            "select": "*",
            "order": "created_at.desc",
            "limit": str(limit),
        }
        if student_id:
            params["student_id"] = f"eq.{student_id}"
        rows = await self._select("agent_logs", params)
        return [AgentLogResponse.model_validate(row) for row in rows]


__all__ = [
    "ConfigurationError",
    "SupabaseAPIError",
    "SupabaseConflictError",
    "SupabaseError",
    "SupabaseService",
]
