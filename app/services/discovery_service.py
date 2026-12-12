"""Discovery pipeline: search → dedupe → scrape → extract → validate → save.

Orchestrates the existing services (Olostep search/scrape, OpenAI
extraction, Supabase storage) into one opportunity-centric run. Every
stage is failure-isolated per URL: one bad page, extraction, or save never
stops the run. Every stage also writes a real ``agent_logs`` event when the
database is reachable; logging failures are suppressed so they can never
abort discovery. Nothing is fabricated — events reflect what actually
happened.
"""

import logging
from urllib.parse import urlparse
from uuid import UUID

from app.schemas.discovery import DiscoveryRunRequest, DiscoveryRunResponse
from app.schemas.olostep import ScrapeRequest
from app.schemas.opportunity import AgentLogCreate, StudentResponse
from app.services.extraction_service import ExtractionError, ExtractionService
from app.services.olostep_service import OlostepError, OlostepService
from app.services.supabase_service import (
    SupabaseConflictError,
    SupabaseError,
    SupabaseService,
)
from app.services.validation_service import canonicalize_url, validate_extracted

logger = logging.getLogger(__name__)


class DiscoveryStudentNotFoundError(Exception):
    """The student_id given for a discovery run does not exist."""


def generate_queries(student: StudentResponse | None) -> list[str]:
    """Deterministic profile-based search queries (no LLM involved)."""
    if student is None:
        return [
            "fully funded scholarships for international students 2026",
            "fully funded masters scholarships abroad 2026",
        ]
    degree = (student.degree or "").strip()
    field = (student.field_of_study or "").strip()
    nationality = (student.nationality or "").strip()
    country = student.preferred_countries[0] if student.preferred_countries else ""
    year = str(student.graduation_year) if student.graduation_year else ""

    who = " ".join(part for part in [nationality, field, "students"] if part) or "students"
    where = f"in {country}" if country else "abroad"
    queries = [
        f"fully funded {degree} scholarships for {who} {where} {year}".strip(),
        f"{degree} {field} fellowship {country} international students {year}".strip(),
        f"fully funded {degree} programs for international students {field}".strip(),
        "fully funded scholarships for international students 2026",
    ]
    unique: list[str] = []
    for query in queries:
        normalized = " ".join(query.split())
        if normalized and normalized not in unique:
            unique.append(normalized)
    return unique[:4]


class DiscoveryPipelineService:
    """Runs one discovery pass end to end. One instance per process."""

    def __init__(
        self,
        *,
        olostep: OlostepService,
        extraction: ExtractionService,
        supabase: SupabaseService,
    ) -> None:
        self._olostep = olostep
        self._extraction = extraction
        self._supabase = supabase

    async def _log(
        self,
        student_id: UUID | None,
        event_type: str,
        message: str,
        metadata: dict | None = None,
    ) -> None:
        """Best-effort agent log write; never aborts the pipeline."""
        try:
            await self._supabase.create_agent_log(
                AgentLogCreate(
                    student_id=student_id,
                    event_type=event_type,
                    message=message[:500],
                    metadata=metadata or {},
                )
            )
        except Exception as exc:  # noqa: BLE001 — logging must never kill discovery
            logger.warning(
                "agent_log_write_failed event_type=%s error_type=%s",
                event_type,
                type(exc).__name__,
            )

    async def run(self, request: DiscoveryRunRequest) -> DiscoveryRunResponse:
        """Execute one discovery run and return a summary (never raises per-URL)."""
        # Fail fast on missing OpenAI key BEFORE spending search/scrape credits.
        self._extraction.ensure_configured()

        student: StudentResponse | None = None
        if request.student_id is not None:
            student = await self._supabase.get_student(request.student_id)
            if student is None:
                raise DiscoveryStudentNotFoundError("Student not found for discovery run.")
        queries = request.queries or generate_queries(student)
        student_id = request.student_id

        failures = 0
        errors: list[str] = []
        duplicates = 0
        urls_scraped = 0
        saved_ids: list[UUID] = []

        await self._log(
            student_id,
            "search_started",
            "Opportunity discovery started.",
            {"queries": queries, "max_scrapes": request.max_scrapes},
        )

        discovered: list[str] = []
        seen: set[str] = set()
        for query in queries:
            try:
                found = await self._olostep.create_search(
                    query,
                    limit=request.max_results_per_query,
                    include_domains=request.include_domains,
                )
            except OlostepError as exc:
                failures += 1
                errors.append(f"search failed: {exc}")
                await self._log(
                    student_id,
                    "error",
                    "Olostep search failed for a query.",
                    {"query": query[:200], "error": str(exc)[:200]},
                )
                continue
            for link in found.result.links:
                canonical = canonicalize_url(link.url)
                if canonical not in seen:
                    seen.add(canonical)
                    discovered.append(link.url)

        await self._log(
            student_id,
            "urls_discovered",
            f"Discovered {len(discovered)} unique URLs.",
            {"count": len(discovered)},
        )

        scraped_attempts = 0
        for url in discovered:
            if scraped_attempts >= request.max_scrapes:
                break
            host = urlparse(url).hostname or ""

            try:
                existing = await self._supabase.get_opportunity_by_source_url(url)
            except SupabaseError as exc:
                failures += 1
                errors.append(f"database check failed for {host}: {exc}")
                await self._log(
                    student_id,
                    "error",
                    "Database duplicate check failed.",
                    {"host": host, "error": str(exc)[:200]},
                )
                continue
            if existing is not None:
                duplicates += 1
                await self._log(
                    student_id,
                    "duplicate_skipped",
                    "Opportunity already stored for this source URL.",
                    {"source_url": url, "opportunity_id": str(existing.id)},
                )
                continue

            scraped_attempts += 1
            try:
                scrape = await self._olostep.create_scrape(
                    ScrapeRequest(url_to_scrape=url, formats=["markdown", "text"])
                )
            except OlostepError as exc:
                failures += 1
                errors.append(f"scrape failed for {host}: {exc}")
                await self._log(
                    student_id,
                    "error",
                    "Page scrape failed.",
                    {"source_url": url, "error": str(exc)[:200]},
                )
                continue

            content = (
                scrape.result.markdown_content
                or scrape.result.text_content
                or scrape.result.html_content
                or ""
            )
            if not content.strip():
                failures += 1
                errors.append(f"empty content from {host}")
                await self._log(
                    student_id,
                    "error",
                    "Scraped page returned no content.",
                    {"source_url": url},
                )
                continue
            urls_scraped += 1
            await self._log(
                student_id,
                "page_scraped",
                "Page scraped successfully.",
                {
                    "source_url": url,
                    "content_chars": len(content),
                    "credits_consumed": scrape.credits_consumed,
                },
            )

            try:
                extracted = await self._extraction.extract_opportunity(content, source_url=url)
            except ExtractionError as exc:
                failures += 1
                errors.append(f"extraction failed for {host}: {exc}")
                await self._log(
                    student_id,
                    "error",
                    "Information extraction failed.",
                    {"source_url": url, "error": str(exc)[:200]},
                )
                continue
            await self._log(
                student_id,
                "information_extracted",
                "Structured information extracted from page.",
                {"source_url": url, "title": (extracted.title or "")[:200]},
            )

            validation = validate_extracted(extracted, source_url=url, content=content)
            if validation.opportunity is None:
                failures += 1
                errors.append(f"validation failed for {host}: {', '.join(validation.issues)}")
                await self._log(
                    student_id,
                    "validation_failed",
                    "Extracted opportunity failed validation.",
                    {"source_url": url, "issues": validation.issues},
                )
                continue
            await self._log(
                student_id,
                "validation_completed",
                "Extracted opportunity passed validation.",
                {
                    "source_url": url,
                    "title": validation.opportunity.title[:200],
                    "warnings": validation.warnings,
                },
            )

            try:
                saved = await self._supabase.create_opportunity(validation.opportunity)
            except SupabaseConflictError:
                duplicates += 1
                await self._log(
                    student_id,
                    "duplicate_skipped",
                    "Opportunity already stored for this source URL.",
                    {"source_url": url},
                )
                continue
            except SupabaseError as exc:
                failures += 1
                errors.append(f"save failed for {host}: {exc}")
                await self._log(
                    student_id,
                    "error",
                    "Saving opportunity failed.",
                    {"source_url": url, "error": str(exc)[:200]},
                )
                continue

            saved_ids.append(saved.id)
            await self._log(
                student_id,
                "opportunity_saved",
                "Opportunity validated and saved.",
                {
                    "source_url": url,
                    "opportunity_id": str(saved.id),
                    "title": saved.title[:200],
                },
            )

        status = "completed_with_errors" if failures else "completed"
        await self._log(
            student_id,
            "discovery_completed",
            "Opportunity discovery run finished.",
            {
                "urls_discovered": len(discovered),
                "urls_scraped": urls_scraped,
                "opportunities_saved": len(saved_ids),
                "duplicates_skipped": duplicates,
                "failures": failures,
            },
        )
        return DiscoveryRunResponse(
            status=status,
            student_id=student_id,
            queries_used=queries,
            urls_discovered=len(discovered),
            urls_scraped=urls_scraped,
            opportunities_saved=len(saved_ids),
            duplicates_skipped=duplicates,
            failures=failures,
            saved_opportunity_ids=saved_ids,
            errors=errors[:20],
        )


__all__ = [
    "DiscoveryPipelineService",
    "DiscoveryStudentNotFoundError",
    "generate_queries",
]
