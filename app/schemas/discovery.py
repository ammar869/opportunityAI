"""Schemas for Olostep Search, Groq extraction, and the discovery pipeline.

Search request/response fields mirror the official OpenAPI specification for
``POST /v1/searches`` (https://docs.olostep.com/api-reference/searches/create).
Extraction fields mirror the opportunity record stored in Supabase; unknown
values must be ``null`` — the extractor is instructed never to invent facts.
"""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.opportunity import OpportunityType


# ---------------------------------------------------------------------------
# Olostep Search (POST /v1/searches)
# ---------------------------------------------------------------------------
class SearchLink(BaseModel):
    """One result link from a search (``result.links[]`` upstream)."""

    model_config = ConfigDict(extra="allow")

    url: str
    title: str | None = None
    description: str | None = None
    markdown_content: str | None = None
    html_content: str | None = None


class SearchResult(BaseModel):
    """The ``result`` object of a successful search response."""

    model_config = ConfigDict(extra="allow")

    links: list[SearchLink] = Field(default_factory=list)
    json_content: str | None = None
    json_hosted_url: str | None = None
    size_exceeded: bool | None = None
    credits_consumed: int | None = None


class SearchResponse(BaseModel):
    """Normalized successful response from ``POST /v1/searches``."""

    model_config = ConfigDict(extra="allow")

    id: str
    object: str = "search"
    created: int | float
    query: str | None = None
    credits_consumed: int | None = None
    result: SearchResult


# ---------------------------------------------------------------------------
# Groq structured extraction output
# ---------------------------------------------------------------------------
class ExtractedOpportunity(BaseModel):
    """Opportunity facts extracted from one page. Unknown stays ``None``.

    ``evidence`` must contain short verbatim quotes from the page supporting
    the key facts; validation rejects extractions whose evidence cannot be
    found in the scraped content.
    """

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(
        description="Opportunity title exactly as presented, or null if absent."
    )
    organization: str | None = Field(
        description="Organization offering the opportunity, or null if absent."
    )
    opportunity_type: OpportunityType | None = Field(
        description="One of scholarship/fellowship/internship/grant/other, or null."
    )
    description: str | None = Field(
        description="Short factual summary from the page only, or null if absent."
    )
    country: str | None = Field(
        description="Country where the opportunity is based, or null if absent."
    )
    funding_type: str | None = Field(
        description="e.g. fully_funded, partial, paid, unpaid; null if unstated."
    )
    funding_details: str | None = Field(
        description="Funding amounts/benefits exactly as stated, or null."
    )
    accepted_nationalities: list[str] = Field(
        description="Nationalities/countries explicitly eligible, [] if unstated."
    )
    eligible_degrees: list[str] = Field(
        description="Degree levels explicitly eligible, [] if unstated."
    )
    eligible_fields: list[str] = Field(
        description="Fields of study explicitly eligible, [] if unstated."
    )
    min_cgpa: float | None = Field(
        description="Minimum CGPA/GPA explicitly stated, or null if unstated."
    )
    min_age: int | None = Field(description="Minimum age if stated, or null.")
    max_age: int | None = Field(description="Maximum age if stated, or null.")
    application_deadline: date | None = Field(
        description="Application deadline as YYYY-MM-DD if stated, or null."
    )
    required_documents: list[str] = Field(
        description="Documents explicitly required, [] if unstated."
    )
    application_url: str | None = Field(
        description="Direct application/link URL stated on the page, or null."
    )
    evidence: list[str] = Field(
        description=(
            "Short verbatim quotes copied from the page supporting the "
            "title, deadline, and eligibility facts. [] only if the page "
            "contains no opportunity information."
        )
    )


# ---------------------------------------------------------------------------
# Discovery pipeline trigger/response (our API)
# ---------------------------------------------------------------------------
class DiscoveryRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_id: UUID | None = None
    queries: list[str] | None = None
    max_results_per_query: int = Field(default=15, ge=1, le=25)
    # Hard cap on pages scraped per run (credit safety). Failures count
    # toward this cap but not toward ``target_saved``.
    max_scrapes: int = Field(default=25, ge=1, le=100)
    # Stop once this many opportunities have been saved; the run keeps
    # scanning further candidates while failures occur instead of
    # stopping after a fixed number of attempts.
    target_saved: int = Field(default=10, ge=1, le=50)
    include_domains: list[str] | None = None

    @field_validator("queries", mode="after")
    @classmethod
    def _validate_queries(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned = [q.strip() for q in value if q and q.strip()]
        if not cleaned:
            raise ValueError("queries must contain at least one non-empty query")
        return cleaned

    @model_validator(mode="after")
    def _require_queries_or_student(self) -> "DiscoveryRunRequest":
        if not self.queries and self.student_id is None:
            raise ValueError(
                "Provide either queries or student_id (queries are then "
                "generated from the student profile)."
            )
        return self


class DiscoveryRunResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["completed", "completed_with_errors"]
    student_id: UUID | None = None
    queries_used: list[str] = Field(default_factory=list)
    urls_discovered: int = 0
    urls_scraped: int = 0
    opportunities_saved: int = 0
    duplicates_skipped: int = 0
    failures: int = 0
    saved_opportunity_ids: list[UUID] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


__all__ = [
    "DiscoveryRunRequest",
    "DiscoveryRunResponse",
    "ExtractedOpportunity",
    "SearchLink",
    "SearchResponse",
    "SearchResult",
]
