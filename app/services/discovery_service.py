"""Discovery pipeline: search → dedupe → rank → scrape → extract → validate → save.

Orchestrates the existing services (Olostep search/scrape, Groq
extraction, Supabase storage) into one opportunity-centric run. Every
stage is failure-isolated per URL: one bad page, extraction, or save never
stops the run. Every stage also writes a real ``agent_logs`` event when the
database is reachable; logging failures are suppressed so they can never
abort discovery. Nothing is fabricated — events reflect what actually
happened.

Coverage model (deep scan): candidates from all queries are pooled,
deduped, and ranked so official university/program pages are scraped
before aggregators. The run keeps scanning further candidates while
failures occur and stops once ``target_saved`` opportunities have been
stored (or the ``max_scrapes`` credit-safety cap / candidate pool is
exhausted). Scraping/extraction run with bounded concurrency; saves and
agent logs stay sequential in the main loop.
"""

import asyncio
import logging
import re
from dataclasses import dataclass, field
from urllib.parse import urlparse
from uuid import UUID

from app.schemas.discovery import (
    DiscoveryRunRequest,
    DiscoveryRunResponse,
    ExtractedOpportunity,
    SearchLink,
)
from app.schemas.olostep import ScrapeRequest, ScrapeResponse
from app.schemas.opportunity import AgentLogCreate, OpportunityResponse, StudentResponse
from app.services.extraction_service import ExtractionError, ExtractionService
from app.services.olostep_service import OlostepError, OlostepService
from app.services.supabase_service import (
    SupabaseConflictError,
    SupabaseError,
    SupabaseService,
)
from app.services.validation_service import (
    ValidationResult,
    canonicalize_url,
    validate_extracted,
)

logger = logging.getLogger(__name__)

_CONCURRENCY = 3

_VALID_TYPES = {"scholarship", "fellowship", "internship", "grant", "other"}

_OFFICIAL_HOST_TOKENS = (
    "daad",
    "fulbright",
    "erasmus",
    "chevening",
    "australiaawards",
    "campusfrance",
    "goethe",
)

_AGGREGATOR_HOST_TOKENS = (
    "scholarshiproar",
    "opportunitydesk",
    "scholarshipscorner",
    "globalsouthopportunities",
    "opportunitiesforyouth",
    "scholarshiptab",
    "fullyfundedscholars",
)


class DiscoveryStudentNotFoundError(Exception):
    """The student_id given for a discovery run does not exist."""


def generate_queries(student: StudentResponse | None) -> list[str]:
    """Deterministic profile-based search queries (no LLM involved).

    Uses every preferred country (up to four), the student's opportunity
    and funding preferences, and official-source wording so search results
    skew toward university/program pages instead of aggregators.
    """
    if student is None:
        return [
            "fully funded scholarships for international students 2026 official university",
            "fully funded masters scholarships abroad 2026 official",
            "fully funded fellowship programs for international students official university",
            "government scholarships for international students 2026 official apply",
        ]
    degree = (student.degree or "").strip()
    field = (student.field_of_study or "").strip()
    nationality = (student.nationality or "").strip()
    countries = [c.strip() for c in student.preferred_countries if c and c.strip()][:4] or [""]
    year = str(student.graduation_year) if student.graduation_year else ""

    types: list[str] = []
    for raw in student.opportunity_preferences or []:
        normalized = raw.strip().lower().replace(" ", "_")
        if normalized in _VALID_TYPES and normalized not in types:
            types.append(normalized)
    if not types:
        types = ["scholarship"]

    funding = ""
    if student.funding_preferences:
        funding = student.funding_preferences[0].replace("_", " ").strip()

    who = " ".join(part for part in [nationality, field, "students"] if part) or "students"
    primary_type = types[0]
    queries: list[str] = []
    for country in countries:
        where = f"in {country}" if country else "abroad"
        queries.append(
            f"{funding} {degree} {primary_type} programs for {who} {where} {year} "
            "official university"
        )
        queries.append(
            f"{primary_type} {field} {country} international students {year} "
            "official scholarship apply"
        )
    for extra_type in types[1:3]:
        first_country = countries[0]
        where = f"in {first_country}" if first_country else "abroad"
        queries.append(f"{extra_type} for {who} {where} {year} official university apply")
    queries.append(f"{funding} {primary_type} programs for international students {year} official")

    unique: list[str] = []
    for query in queries:
        normalized = " ".join(query.split())
        if normalized and normalized not in unique:
            unique.append(normalized)
    return unique[:10]


def _candidate_score(link: SearchLink) -> int:
    """Heuristic desirability of a search result for scraping (higher first)."""
    parsed = urlparse(link.url)
    host = (parsed.hostname or "").lower()
    path = parsed.path.lower()
    title = (link.title or "").lower()
    text = f"{title} {(link.description or '').lower()}"

    score = 0
    if host.endswith((".edu", ".gov", ".ac.uk")) or ".edu." in host or ".gov." in host:
        score += 40
    if "univ" in host:
        score += 25
    if any(token in host for token in _OFFICIAL_HOST_TOKENS):
        score += 30
    if any(token in host for token in _AGGREGATOR_HOST_TOKENS):
        score -= 25
    if "official" in text:
        score += 10
    if any(word in text for word in ("scholarship", "fellowship", "fully funded")):
        score += 5
    if re.search(r"\b(top|best)\s+\d+", title):
        score -= 15
    if "blog" in host or path.startswith("/blog"):
        score -= 10
    return score


def rank_candidates(links: list[SearchLink]) -> list[str]:
    """Order deduped search links official-first; stable for ties."""
    ranked = sorted(
        enumerate(links),
        key=lambda pair: (-_candidate_score(pair[1]), pair[0]),
    )
    return [link.url for _index, link in ranked]


@dataclass
class _CandidateOutcome:
    """Result of the scrape/extract/validate stages for one candidate URL."""

    kind: str
    url: str
    host: str
    existing_id: UUID | None = None
    duplicate_reason: str | None = None
    error: str | None = None
    scrape: ScrapeResponse | None = None
    content: str = ""
    extracted: ExtractedOpportunity | None = None
    validation: ValidationResult | None = None
    extra_errors: list[str] = field(default_factory=list)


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

    async def _process_candidate(
        self, url: str, attempts: list[int], max_scrapes: int
    ) -> _CandidateOutcome:
        """Scrape → extract → validate one URL (no logging/saving here).

        ``attempts`` is a one-element counter shared across the batch;
        it is incremented synchronously before the scrape await, which is
        race-free within a single event loop.
        """
        host = urlparse(url).hostname or ""

        try:
            existing = await self._supabase.get_opportunity_by_source_url(url)
        except SupabaseError as exc:
            return _CandidateOutcome(kind="db_error", url=url, host=host, error=str(exc))
        if existing is not None:
            return _CandidateOutcome(
                kind="duplicate",
                url=url,
                host=host,
                existing_id=existing.id,
                duplicate_reason="source_url",
            )
        if attempts[0] >= max_scrapes:
            return _CandidateOutcome(kind="skipped", url=url, host=host)

        attempts[0] += 1
        try:
            scrape = await self._olostep.create_scrape(
                ScrapeRequest(url_to_scrape=url, formats=["markdown", "text"])
            )
        except OlostepError as exc:
            return _CandidateOutcome(kind="scrape_error", url=url, host=host, error=str(exc))

        content = (
            scrape.result.markdown_content
            or scrape.result.text_content
            or scrape.result.html_content
            or ""
        )
        if not content.strip():
            return _CandidateOutcome(
                kind="empty", url=url, host=host, scrape=scrape, content=content
            )

        try:
            extracted = await self._extraction.extract_opportunity(content, source_url=url)
        except ExtractionError as exc:
            return _CandidateOutcome(
                kind="extraction_error",
                url=url,
                host=host,
                error=str(exc),
                scrape=scrape,
                content=content,
            )

        validation = validate_extracted(extracted, source_url=url, content=content)
        if validation.opportunity is None:
            return _CandidateOutcome(
                kind="validation_failed",
                url=url,
                host=host,
                scrape=scrape,
                content=content,
                extracted=extracted,
                validation=validation,
            )

        # Exact-title dedupe: the same opportunity reposted on another
        # aggregator URL must not be stored twice.
        try:
            existing_title = await self._supabase.get_opportunity_by_title(
                validation.opportunity.title
            )
        except SupabaseError as exc:
            return _CandidateOutcome(kind="db_error", url=url, host=host, error=str(exc))
        if existing_title is not None and existing_title.source_url != url:
            return _CandidateOutcome(
                kind="duplicate",
                url=url,
                host=host,
                existing_id=existing_title.id,
                duplicate_reason="same_title",
                scrape=scrape,
                content=content,
                extracted=extracted,
                validation=validation,
            )
        return _CandidateOutcome(
            kind="ready",
            url=url,
            host=host,
            scrape=scrape,
            content=content,
            extracted=extracted,
            validation=validation,
        )

    async def run(self, request: DiscoveryRunRequest) -> DiscoveryRunResponse:
        """Execute one discovery run and return a summary (never raises per-URL)."""
        # Fail fast on missing Groq key BEFORE spending search/scrape credits.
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
            {
                "queries": queries,
                "max_scrapes": request.max_scrapes,
                "max_results_per_query": request.max_results_per_query,
                "target_saved": request.target_saved,
            },
        )

        unique_links: list[SearchLink] = []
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
                    unique_links.append(link)

        candidates = rank_candidates(unique_links)
        await self._log(
            student_id,
            "urls_discovered",
            f"Discovered {len(candidates)} unique URLs.",
            {"count": len(candidates)},
        )

        attempts = [0]
        index = 0
        while index < len(candidates) and len(saved_ids) < request.target_saved:
            remaining_attempts = request.max_scrapes - attempts[0]
            if remaining_attempts <= 0:
                break
            remaining_target = request.target_saved - len(saved_ids)
            batch_size = min(
                _CONCURRENCY,
                remaining_attempts,
                remaining_target,
                len(candidates) - index,
            )
            if batch_size < 1:
                break
            batch = candidates[index : index + batch_size]
            index += len(batch)
            outcomes = await asyncio.gather(
                *(self._process_candidate(url, attempts, request.max_scrapes) for url in batch)
            )

            for outcome in outcomes:
                url = outcome.url
                host = outcome.host
                if outcome.kind == "skipped":
                    continue
                if outcome.kind == "duplicate":
                    duplicates += 1
                    await self._log(
                        student_id,
                        "duplicate_skipped",
                        "Opportunity already stored (same source URL or title).",
                        {
                            "source_url": url,
                            "opportunity_id": str(outcome.existing_id),
                            "reason": outcome.duplicate_reason or "source_url",
                        },
                    )
                    continue
                if outcome.kind == "db_error":
                    failures += 1
                    errors.append(f"database check failed for {host}: {outcome.error}")
                    await self._log(
                        student_id,
                        "error",
                        "Database duplicate check failed.",
                        {"host": host, "error": str(outcome.error)[:200]},
                    )
                    continue
                if outcome.kind == "scrape_error":
                    failures += 1
                    errors.append(f"scrape failed for {host}: {outcome.error}")
                    await self._log(
                        student_id,
                        "error",
                        "Page scrape failed.",
                        {"source_url": url, "error": str(outcome.error)[:200]},
                    )
                    continue
                if outcome.kind == "empty":
                    failures += 1
                    errors.append(f"empty content from {host}")
                    await self._log(
                        student_id,
                        "error",
                        "Scraped page returned no content.",
                        {"source_url": url},
                    )
                    continue

                # Page was scraped with usable content from here on.
                assert outcome.scrape is not None  # narrowed by kind above
                urls_scraped += 1
                await self._log(
                    student_id,
                    "page_scraped",
                    "Page scraped successfully.",
                    {
                        "source_url": url,
                        "content_chars": len(outcome.content),
                        "credits_consumed": outcome.scrape.credits_consumed,
                    },
                )

                if outcome.kind == "extraction_error":
                    failures += 1
                    errors.append(f"extraction failed for {host}: {outcome.error}")
                    await self._log(
                        student_id,
                        "error",
                        "Information extraction failed.",
                        {"source_url": url, "error": str(outcome.error)[:200]},
                    )
                    continue

                assert outcome.extracted is not None and outcome.validation is not None
                await self._log(
                    student_id,
                    "information_extracted",
                    "Structured information extracted from page.",
                    {"source_url": url, "title": (outcome.extracted.title or "")[:200]},
                )

                validation = outcome.validation
                if validation.opportunity is None:
                    failures += 1
                    errors.append(f"validation failed for {host}: {', '.join(validation.issues)}")
                    await self._log(
                        student_id,
                        "validation_failed",
                        "Extracted opportunity failed validation.",
                        {
                            "source_url": url,
                            "issues": validation.issues,
                            "evidence_sample": [
                                snippet[:160] for snippet in (outcome.extracted.evidence or [])[:2]
                            ],
                        },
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
                    saved: OpportunityResponse = await self._supabase.create_opportunity(
                        validation.opportunity
                    )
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
                "urls_discovered": len(candidates),
                "urls_scraped": urls_scraped,
                "scrape_attempts": attempts[0],
                "opportunities_saved": len(saved_ids),
                "target_saved": request.target_saved,
                "duplicates_skipped": duplicates,
                "failures": failures,
            },
        )
        return DiscoveryRunResponse(
            status=status,
            student_id=student_id,
            queries_used=queries,
            urls_discovered=len(candidates),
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
    "rank_candidates",
]
