"""Relevance scoring + match generation (Phase 4).

Relevance is a transparent 0–100 ranking score (field 30, degree 20,
country preference 20, skills 20, funding preference 10). It is computed
independently of eligibility: a high score never overrides a failed
mandatory requirement, and ineligible/uncertain matches are stored with
their eligibility status intact for the UI to filter on.
"""

import logging
from uuid import UUID

from app.schemas.matching import (
    MatchingRunRequest,
    MatchingRunResponse,
    RelevanceEvaluation,
)
from app.schemas.opportunity import MatchResponse, OpportunityResponse, StudentResponse
from app.services.eligibility_service import (
    degree_matches,
    evaluate_eligibility,
    field_match_level,
    normalize_country,
    normalize_funding,
    normalize_text,
    significant_words,
)
from app.services.supabase_service import SupabaseError, SupabaseService

logger = logging.getLogger(__name__)

# Component maxima (sum = 100)
FIELD_MAX = 30.0
DEGREE_MAX = 20.0
COUNTRY_MAX = 20.0
SKILLS_MAX = 20.0
FUNDING_MAX = 10.0


class MatchingStudentNotFoundError(Exception):
    """The student_id given for matching does not exist."""


def compute_relevance(
    student: StudentResponse, opportunity: OpportunityResponse
) -> RelevanceEvaluation:
    """Score how relevant an opportunity is to a student profile (0–100)."""
    breakdown: dict[str, float] = {}
    reasons: list[str] = []

    # Field of study (30)
    if not student.field_of_study or not opportunity.eligible_fields:
        breakdown["field_of_study"] = 0.0
        reasons.append("field_of_study: field match unknown (missing data).")
    else:
        level = field_match_level(student.field_of_study, opportunity.eligible_fields)
        if level == "exact":
            breakdown["field_of_study"] = FIELD_MAX
            reasons.append("field_of_study: exact field match (+30).")
        elif level == "partial":
            breakdown["field_of_study"] = FIELD_MAX / 2
            reasons.append("field_of_study: related field match (+15).")
        else:
            breakdown["field_of_study"] = 0.0
            reasons.append("field_of_study: no field match (+0).")

    # Degree level (20)
    if (
        student.degree
        and opportunity.eligible_degrees
        and degree_matches(student.degree, opportunity.eligible_degrees)
    ):
        breakdown["degree"] = DEGREE_MAX
        reasons.append("degree: degree level matches (+20).")
    else:
        breakdown["degree"] = 0.0
        reasons.append("degree: no degree-level match (+0).")

    # Country preference (20) — codes and full names compare canonically.
    opportunity_country = normalize_country(opportunity.country or "")
    preferred = [normalize_country(country) for country in student.preferred_countries]
    if opportunity_country and opportunity_country in preferred:
        breakdown["country_preference"] = COUNTRY_MAX
        reasons.append("country_preference: preferred country (+20).")
    else:
        breakdown["country_preference"] = 0.0
        reasons.append("country_preference: not a preferred country (+0).")

    # Skills overlap (20, proportional)
    if not student.skills:
        breakdown["skills"] = 0.0
        reasons.append("skills: no skills in profile (+0).")
    else:
        opportunity_text = normalize_text(
            " ".join(
                [
                    opportunity.title,
                    opportunity.organization or "",
                    opportunity.description or "",
                    " ".join(opportunity.eligible_fields),
                    " ".join(opportunity.required_documents),
                ]
            )
        )
        opportunity_words = set(opportunity_text.split())
        matched = 0
        for skill in student.skills:
            skill_norm = normalize_text(skill)
            skill_words = significant_words(skill)
            if (
                skill_norm
                and skill_norm in opportunity_text
                or skill_words
                and skill_words <= opportunity_words
            ):
                matched += 1
        skills_score = round(SKILLS_MAX * matched / len(student.skills), 2)
        breakdown["skills"] = skills_score
        reasons.append(
            f"skills: {matched}/{len(student.skills)} skills matched (+{skills_score:g})."
        )

    # Funding preference (10)
    preferences = [normalize_funding(pref) for pref in student.funding_preferences]
    funding_type = normalize_funding(opportunity.funding_type or "")
    if funding_type and any(
        pref == funding_type or pref in funding_type or funding_type in pref
        for pref in preferences
        if pref
    ):
        breakdown["funding_preference"] = FUNDING_MAX
        reasons.append("funding_preference: funding type preferred (+10).")
    else:
        breakdown["funding_preference"] = 0.0
        reasons.append("funding_preference: funding preference not matched (+0).")

    score = round(max(0.0, min(100.0, sum(breakdown.values()))), 2)
    return RelevanceEvaluation(score=score, breakdown=breakdown, reasons=reasons)


class MatchingService:
    """Generates and reads stored matches/recommendations for a student."""

    def __init__(self, supabase: SupabaseService) -> None:
        self._supabase = supabase

    async def _require_student(self, student_id: UUID) -> StudentResponse:
        student = await self._supabase.get_student(student_id)
        if student is None:
            raise MatchingStudentNotFoundError("Student not found.")
        return student

    async def generate_matches(
        self, student_id: UUID, request: MatchingRunRequest
    ) -> MatchingRunResponse:
        """Evaluate eligibility + relevance for stored opportunities; upsert matches."""
        student = await self._require_student(student_id)
        # Page through ALL stored opportunities (up to request.limit) rather
        # than only the first page, so match generation covers the full
        # directory shown on Explore.
        opportunities: list = []
        offset = 0
        while len(opportunities) < request.limit:
            batch_limit = min(500, request.limit - len(opportunities))
            batch, total = await self._supabase.list_opportunities_page(
                status="active" if request.only_active else None,
                limit=batch_limit,
                offset=offset,
            )
            if not batch:
                break
            opportunities.extend(batch)
            offset += len(batch)
            if offset >= total:
                break

        eligible = ineligible = uncertain = failures = 0
        recommendations: list[MatchResponse] = []
        for opportunity in opportunities:
            eligibility = evaluate_eligibility(student, opportunity)
            relevance = compute_relevance(student, opportunity)
            if eligibility.status == "eligible":
                eligible += 1
            elif eligibility.status == "ineligible":
                ineligible += 1
            else:
                uncertain += 1
            try:
                match = await self._supabase.upsert_match(
                    student_id=student_id,
                    opportunity_id=opportunity.id,
                    eligibility_status=eligibility.status,
                    relevance_score=relevance.score,
                    score_breakdown={
                        **relevance.breakdown,
                        "eligibility_checks": [
                            {"name": c.name, "outcome": c.outcome, "detail": c.detail}
                            for c in eligibility.checks
                        ],
                    },
                    reasons=[*eligibility.reasons, *relevance.reasons],
                )
            except SupabaseError as exc:
                failures += 1
                logger.warning(
                    "match_upsert_failed student_id=%s opportunity_id=%s error_type=%s",
                    student_id,
                    opportunity.id,
                    type(exc).__name__,
                )
                continue
            match.opportunity = opportunity
            if eligibility.status == "eligible":
                recommendations.append(match)

        recommendations.sort(key=lambda m: m.relevance_score or 0, reverse=True)
        logger.info(
            "matches_generated student_id=%s evaluated=%s eligible=%s ineligible=%s uncertain=%s failures=%s",
            student_id,
            len(opportunities),
            eligible,
            ineligible,
            uncertain,
            failures,
        )
        return MatchingRunResponse(
            student_id=student_id,
            opportunities_evaluated=len(opportunities),
            eligible_count=eligible,
            ineligible_count=ineligible,
            uncertain_count=uncertain,
            failures=failures,
            top_recommendations=recommendations[:10],
        )

    async def get_recommendations(
        self, student_id: UUID, *, limit: int = 10
    ) -> list[MatchResponse]:
        """Eligible stored matches ranked by relevance (score never overrides eligibility)."""
        await self._require_student(student_id)
        matches = await self._supabase.list_matches_for_student(student_id)
        eligible = [m for m in matches if m.eligibility_status == "eligible"]
        eligible.sort(key=lambda m: m.relevance_score or 0, reverse=True)
        return eligible[:limit]


__all__ = [
    "MatchingService",
    "MatchingStudentNotFoundError",
    "compute_relevance",
]
