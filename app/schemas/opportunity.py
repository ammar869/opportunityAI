"""Pydantic schemas for OpportunityAI records stored in Supabase.

Unknown facts stay ``None``/empty — schemas never invent deadlines,
eligibility criteria, or funding information. Auth (login/signup) is
deferred, so there are intentionally no credential fields here.
"""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.olostep import validate_scrape_url

OpportunityType = Literal["scholarship", "fellowship", "internship", "grant", "other"]
OpportunityStatus = Literal["active", "expired", "closed"]
EligibilityStatus = Literal["eligible", "ineligible", "uncertain"]


def _validate_email(value: str) -> str:
    candidate = value.strip().lower()
    if "@" not in candidate or "." not in candidate.rsplit("@", 1)[-1]:
        raise ValueError("email must be a valid email address")
    if any(char.isspace() for char in candidate):
        raise ValueError("email must not contain whitespace")
    return candidate


def _validate_optional_url(value: str | None) -> str | None:
    if value is None:
        return None
    return validate_scrape_url(value)


def _validate_cgpa(value: float | None) -> float | None:
    if value is not None and value < 0:
        raise ValueError("cgpa must not be negative")
    return value


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------
class StudentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str
    name: str | None = None
    nationality: str | None = None
    current_country: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    cgpa: float | None = None
    graduation_year: int | None = None
    skills: list[str] = Field(default_factory=list)
    preferred_countries: list[str] = Field(default_factory=list)
    funding_preferences: list[str] = Field(default_factory=list)
    opportunity_preferences: list[str] = Field(default_factory=list)

    @field_validator("email", mode="after")
    @classmethod
    def _validate_email_field(cls, value: str) -> str:
        return _validate_email(value)

    @field_validator("cgpa", mode="after")
    @classmethod
    def _validate_cgpa_field(cls, value: float | None) -> float | None:
        return _validate_cgpa(value)


class StudentUpdate(BaseModel):
    """Partial profile update (PATCH semantics: only sent fields change)."""

    model_config = ConfigDict(extra="forbid")

    email: str | None = None
    name: str | None = None
    nationality: str | None = None
    current_country: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    cgpa: float | None = None
    graduation_year: int | None = None
    skills: list[str] | None = None
    preferred_countries: list[str] | None = None
    funding_preferences: list[str] | None = None
    opportunity_preferences: list[str] | None = None

    @field_validator("email", mode="after")
    @classmethod
    def _validate_email_field(cls, value: str | None) -> str | None:
        return _validate_email(value) if value is not None else None

    @field_validator("cgpa", mode="after")
    @classmethod
    def _validate_cgpa_field(cls, value: float | None) -> float | None:
        return _validate_cgpa(value)


class StudentResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: UUID
    email: str
    name: str | None = None
    nationality: str | None = None
    current_country: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    cgpa: float | None = None
    graduation_year: int | None = None
    skills: list[str] = Field(default_factory=list)
    preferred_countries: list[str] = Field(default_factory=list)
    funding_preferences: list[str] = Field(default_factory=list)
    opportunity_preferences: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None


# ---------------------------------------------------------------------------
# Opportunities
# ---------------------------------------------------------------------------
class OpportunityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    organization: str | None = None
    opportunity_type: OpportunityType | None = None
    description: str | None = None
    country: str | None = None
    funding_type: str | None = None
    funding_details: str | None = None
    accepted_nationalities: list[str] = Field(default_factory=list)
    eligible_degrees: list[str] = Field(default_factory=list)
    eligible_fields: list[str] = Field(default_factory=list)
    min_cgpa: float | None = None
    min_age: int | None = Field(default=None, ge=0)
    max_age: int | None = Field(default=None, ge=0)
    application_deadline: date | None = None
    required_documents: list[str] = Field(default_factory=list)
    application_url: str | None = None
    source_url: str
    evidence: str | None = None
    status: OpportunityStatus = "active"
    last_verified_at: datetime | None = None

    @field_validator("source_url", mode="after")
    @classmethod
    def _validate_source_url(cls, value: str) -> str:
        return validate_scrape_url(value)

    @field_validator("application_url", mode="after")
    @classmethod
    def _validate_application_url(cls, value: str | None) -> str | None:
        return _validate_optional_url(value)


class OpportunityResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: UUID
    title: str
    organization: str | None = None
    opportunity_type: OpportunityType | None = None
    description: str | None = None
    country: str | None = None
    funding_type: str | None = None
    funding_details: str | None = None
    accepted_nationalities: list[str] = Field(default_factory=list)
    eligible_degrees: list[str] = Field(default_factory=list)
    eligible_fields: list[str] = Field(default_factory=list)
    min_cgpa: float | None = None
    min_age: int | None = None
    max_age: int | None = None
    application_deadline: date | None = None
    required_documents: list[str] = Field(default_factory=list)
    application_url: str | None = None
    source_url: str
    evidence: str | None = None
    status: OpportunityStatus = "active"
    last_verified_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class OpportunityListResponse(BaseModel):
    """One page of opportunities plus the total matching the filters.

    ``total`` counts every stored row matching the active filters (before
    limit/offset), so clients can page until all opportunities are shown.
    """

    model_config = ConfigDict(extra="forbid")

    items: list[OpportunityResponse] = Field(default_factory=list)
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)


# ---------------------------------------------------------------------------
# Matches / saved opportunities / agent logs
# ---------------------------------------------------------------------------
class MatchResponse(BaseModel):
    """A stored match. ``opportunity`` is attached by the API when available."""

    model_config = ConfigDict(extra="allow")

    id: UUID
    student_id: UUID
    opportunity_id: UUID
    eligibility_status: EligibilityStatus = "uncertain"
    relevance_score: float | None = None
    score_breakdown: dict = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None
    opportunity: OpportunityResponse | None = None


class SavedOpportunityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_id: UUID
    opportunity_id: UUID


class SavedOpportunityResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: UUID
    student_id: UUID
    opportunity_id: UUID
    created_at: datetime | None = None
    opportunity: OpportunityResponse | None = None


class AgentLogCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_id: UUID | None = None
    event_type: str = Field(min_length=1)
    message: str | None = None
    metadata: dict = Field(default_factory=dict)


class AgentLogResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: UUID
    student_id: UUID | None = None
    event_type: str
    message: str | None = None
    metadata: dict = Field(default_factory=dict)
    created_at: datetime | None = None
