"""Phase 4 tests: deterministic eligibility + relevance scoring + matching."""

import asyncio
from datetime import date
from uuid import uuid4

from app.schemas.matching import MatchingRunRequest
from app.schemas.opportunity import MatchResponse, OpportunityResponse, StudentResponse
from app.services.eligibility_service import evaluate_eligibility
from app.services.matching_service import MatchingService, compute_relevance

STUDENT_ID = uuid4()
TODAY = date(2026, 12, 12)


def make_student(**overrides) -> StudentResponse:
    values = {
        "id": str(STUDENT_ID),
        "email": "student@example.com",
        "name": "Test Student",
        "nationality": "Egyptian",
        "degree": "Master",
        "field_of_study": "Data Science",
        "cgpa": 3.8,
        "graduation_year": 2027,
        "skills": ["Python", "Data Analysis"],
        "preferred_countries": ["Germany"],
        "funding_preferences": ["fully_funded"],
        "opportunity_preferences": ["scholarship"],
    }
    values.update(overrides)
    return StudentResponse.model_validate(values)


def make_opportunity(**overrides) -> OpportunityResponse:
    values = {
        "id": str(uuid4()),
        "title": "Fully Funded Scholarship in Germany",
        "organization": "Example University",
        "opportunity_type": "scholarship",
        "description": "For students with Python and Data Analysis experience.",
        "country": "DE",
        "funding_type": "fully_funded",
        "accepted_nationalities": ["Egypt"],
        "eligible_degrees": ["Master"],
        "eligible_fields": ["Data Science"],
        "min_cgpa": 3.0,
        "application_deadline": "2027-03-15",
        "source_url": "https://example.com/scholarship",
        "status": "active",
    }
    values.update(overrides)
    return OpportunityResponse.model_validate(values)


def test_fully_matching_profile_is_eligible():
    result = evaluate_eligibility(make_student(), make_opportunity(), today=TODAY)
    assert result.status == "eligible"
    assert all(check.outcome == "pass" for check in result.checks)


def test_low_cgpa_is_ineligible_even_with_perfect_relevance():
    student = make_student(cgpa=3.8)
    opportunity = make_opportunity(min_cgpa=3.9)
    eligibility = evaluate_eligibility(student, opportunity, today=TODAY)
    relevance = compute_relevance(student, opportunity)
    assert eligibility.status == "ineligible"
    # Relevance is separate: it stays maximal but must NOT override eligibility.
    assert relevance.score == 100


def test_missing_student_cgpa_yields_uncertain_not_assumed_pass():
    result = evaluate_eligibility(make_student(cgpa=None), make_opportunity(), today=TODAY)
    assert result.status == "uncertain"
    cgpa_check = next(c for c in result.checks if c.name == "cgpa")
    assert cgpa_check.outcome == "unknown"


def test_unstated_requirement_yields_uncertain():
    result = evaluate_eligibility(make_student(), make_opportunity(min_cgpa=None), today=TODAY)
    assert result.status == "uncertain"


def test_past_deadline_is_ineligible():
    result = evaluate_eligibility(
        make_student(),
        make_opportunity(application_deadline="2026-01-01"),
        today=TODAY,
    )
    assert result.status == "ineligible"


def test_expired_status_is_ineligible():
    result = evaluate_eligibility(make_student(), make_opportunity(status="expired"), today=TODAY)
    assert result.status == "ineligible"


def test_degree_group_and_nationality_wildcard_pass():
    student = make_student(degree="MSc")
    opportunity = make_opportunity(
        eligible_degrees=["Master"],
        accepted_nationalities=["International students"],
    )
    result = evaluate_eligibility(student, opportunity, today=TODAY)
    outcomes = {c.name: c.outcome for c in result.checks}
    assert outcomes["degree"] == "pass"
    assert outcomes["nationality"] == "pass"


def test_wrong_nationality_is_ineligible():
    result = evaluate_eligibility(
        make_student(),
        make_opportunity(accepted_nationalities=["India"]),
        today=TODAY,
    )
    assert result.status == "ineligible"


def test_relevance_partial_skills_score():
    opportunity = make_opportunity(description="Requires Python only.")
    relevance = compute_relevance(make_student(), opportunity)
    assert relevance.breakdown["skills"] == 10  # 1 of 2 skills matched
    assert relevance.score == 90  # 30+20+20+10+10


def test_relevance_zero_when_nothing_matches():
    student = make_student(
        field_of_study="Medicine",
        degree="Bachelor",
        preferred_countries=["France"],
        skills=[],
        funding_preferences=[],
    )
    relevance = compute_relevance(student, make_opportunity())
    assert relevance.score == 0


class FakeSupabaseForMatching:
    def __init__(self, student, opportunities):
        self.student = student
        self.opportunities = opportunities
        self.upserts = []
        self.matches: dict = {}

    async def get_student(self, student_id):
        return self.student

    async def list_opportunities(self, **kwargs):
        return self.opportunities

    async def list_opportunities_page(self, *, limit=100, offset=0, **kwargs):
        return self.opportunities[offset : offset + limit], len(self.opportunities)

    async def upsert_match(self, **kwargs):
        self.upserts.append(kwargs)
        match = MatchResponse.model_validate(
            {
                "id": str(uuid4()),
                "student_id": str(kwargs["student_id"]),
                "opportunity_id": str(kwargs["opportunity_id"]),
                "eligibility_status": kwargs["eligibility_status"],
                "relevance_score": kwargs["relevance_score"],
                "score_breakdown": kwargs["score_breakdown"],
                "reasons": kwargs["reasons"],
            }
        )
        opportunity = next(o for o in self.opportunities if o.id == kwargs["opportunity_id"])
        match.opportunity = opportunity
        self.matches[kwargs["opportunity_id"]] = match
        return match

    async def list_matches_for_student(self, student_id):
        return list(self.matches.values())


def test_matching_service_generates_and_recommends_only_eligible():
    eligible_opp = make_opportunity(title="Eligible Scholarship")
    ineligible_opp = make_opportunity(
        title="High CGPA Scholarship",
        min_cgpa=3.9,
        source_url="https://example.com/other",
    )
    fake = FakeSupabaseForMatching(make_student(), [eligible_opp, ineligible_opp])
    service = MatchingService(fake)  # type: ignore[arg-type]

    summary = asyncio.run(service.generate_matches(STUDENT_ID, MatchingRunRequest()))

    assert summary.opportunities_evaluated == 2
    assert summary.eligible_count == 1
    assert summary.ineligible_count == 1
    assert len(summary.top_recommendations) == 1
    # Stored rows keep eligibility separate from the numeric score.
    by_status = {u["eligibility_status"]: u for u in fake.upserts}
    assert by_status["ineligible"]["relevance_score"] == 100

    recommendations = asyncio.run(service.get_recommendations(STUDENT_ID))
    assert len(recommendations) == 1
    assert recommendations[0].opportunity_id == eligible_opp.id


def test_matching_service_limit_caps_evaluated_opportunities():
    opps = [
        make_opportunity(title=f"Scholarship {i}", source_url=f"https://example.com/s{i}")
        for i in range(3)
    ]
    fake = FakeSupabaseForMatching(make_student(), opps)
    service = MatchingService(fake)  # type: ignore[arg-type]

    summary = asyncio.run(service.generate_matches(STUDENT_ID, MatchingRunRequest(limit=2)))

    assert summary.opportunities_evaluated == 2
