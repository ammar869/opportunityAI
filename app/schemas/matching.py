"""Schemas for eligibility evaluation, relevance scoring, and match runs.

Eligibility (deterministic mandatory checks) and relevance (ranking score)
are deliberately separate types: a high relevance score must never change
an eligibility verdict.
"""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.opportunity import EligibilityStatus, MatchResponse

CheckOutcome = Literal["pass", "fail", "unknown"]


class EligibilityCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    outcome: CheckOutcome
    detail: str


class EligibilityEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: EligibilityStatus
    reasons: list[str] = Field(default_factory=list)
    checks: list[EligibilityCheck] = Field(default_factory=list)


class RelevanceEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score: float = Field(ge=0, le=100)
    breakdown: dict[str, float] = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)


class MatchingRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(default=100, ge=1, le=500)
    only_active: bool = True


class MatchingRunResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_id: UUID
    opportunities_evaluated: int = 0
    eligible_count: int = 0
    ineligible_count: int = 0
    uncertain_count: int = 0
    failures: int = 0
    top_recommendations: list[MatchResponse] = Field(default_factory=list)
