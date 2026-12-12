"""Deterministic eligibility engine (Phase 4).

Pure Python rules — no LLM. Mandatory requirements (deadline/status,
nationality, degree, field, CGPA, age) each produce pass / fail / unknown.
Overall: any fail → ``ineligible``; else any unknown → ``uncertain``; else
``eligible``. Missing information always yields ``unknown``, never an
assumed pass. Student age is not part of the profile yet, so stated age
limits yield ``unknown`` rather than a guessed comparison.
"""

import re
from datetime import date
from typing import Literal

from app.schemas.matching import EligibilityCheck, EligibilityEvaluation
from app.schemas.opportunity import OpportunityResponse, StudentResponse

FieldMatchLevel = Literal["exact", "partial", "none"]

_GENERIC_FIELD_WORDS = frozenset(
    {"science", "sciences", "studies", "study", "engineering", "technology", "arts", "general"}
)
_WILDCARD_NATIONALITIES = frozenset({"international", "all", "any", "worldwide", "everyone"})

_DEGREE_GROUPS: dict[str, tuple[str, ...]] = {
    "bachelor": (
        "bachelor",
        "bachelors",
        "undergraduate",
        "bsc",
        "btech",
        "be",
        "ba",
        "bcom",
        "bba",
        "beng",
    ),
    "master": (
        "master",
        "masters",
        "msc",
        "ma",
        "meng",
        "mba",
        "mtech",
        "mph",
        "ms",
        "mcom",
    ),
    "phd": ("phd", "doctorate", "doctoral", "dphil"),
}


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", value.lower())).strip()


# Canonical country name <- common aliases/codes (deterministic, no guessing
# beyond these explicit equivalences).
_COUNTRY_ALIASES: dict[str, str] = {
    "de": "germany",
    "us": "united states",
    "usa": "united states",
    "united states of america": "united states",
    "uk": "united kingdom",
    "gb": "united kingdom",
    "great britain": "united kingdom",
    "eg": "egypt",
    "in": "india",
    "ca": "canada",
    "au": "australia",
    "fr": "france",
    "it": "italy",
    "es": "spain",
    "nl": "netherlands",
    "se": "sweden",
    "no": "norway",
    "fi": "finland",
    "dk": "denmark",
    "jp": "japan",
    "cn": "china",
    "kr": "south korea",
    "korea": "south korea",
    "tr": "turkey",
    "sa": "saudi arabia",
    "ae": "united arab emirates",
    "uae": "united arab emirates",
    "pk": "pakistan",
    "bd": "bangladesh",
    "ng": "nigeria",
    "ke": "kenya",
}


def normalize_country(value: str) -> str:
    """Canonical country key: known codes/names map together, else normalized text."""
    normalized = normalize_text(value)
    return _COUNTRY_ALIASES.get(normalized, normalized)


def significant_words(value: str) -> set[str]:
    return {
        word
        for word in normalize_text(value).split()
        if len(word) >= 4 and word not in _GENERIC_FIELD_WORDS
    }


def degree_group(value: str) -> str | None:
    """Map a free-text degree to bachelor/master/phd, or None if unknown."""
    key = re.sub(r"[^a-z0-9]", "", value.lower())
    normalized = normalize_text(value)
    for group in ("phd", "master", "bachelor"):
        for alias in _DEGREE_GROUPS[group]:
            if key == alias or alias in normalized.split() or normalized == alias:
                return group
    return None


def degree_matches(student_degree: str, eligible_degrees: list[str]) -> bool:
    student_group = degree_group(student_degree)
    student_norm = normalize_text(student_degree)
    for eligible in eligible_degrees:
        if student_group and degree_group(eligible) == student_group:
            return True
        eligible_norm = normalize_text(eligible)
        if student_norm and (
            student_norm == eligible_norm
            or student_norm in eligible_norm
            or eligible_norm in student_norm
        ):
            return True
    return False


def field_match_level(student_field: str, eligible_fields: list[str]) -> FieldMatchLevel:
    """Exact = normalized equality/containment or significant-token subset."""
    student_norm = normalize_text(student_field)
    student_words = significant_words(student_field)
    best: FieldMatchLevel = "none"
    for eligible in eligible_fields:
        eligible_norm = normalize_text(eligible)
        eligible_words = significant_words(eligible)
        if student_norm and (
            student_norm == eligible_norm
            or student_norm in eligible_norm
            or eligible_norm in student_norm
        ):
            return "exact"
        if (
            student_words
            and eligible_words
            and (student_words <= eligible_words or eligible_words <= student_words)
        ):
            return "exact"
        if student_words & eligible_words:
            best = "partial"
    return best


def nationality_matches(student_nationality: str, accepted: list[str]) -> bool:
    student_norm = normalize_text(student_nationality)
    for entry in accepted:
        entry_norm = normalize_text(entry)
        if _WILDCARD_NATIONALITIES & set(entry_norm.split()):
            return True
        if (
            student_norm
            and entry_norm
            and (
                student_norm == entry_norm
                or (len(student_norm) >= 3 and student_norm in entry_norm)
                or (len(entry_norm) >= 3 and entry_norm in student_norm)
            )
        ):
            return True
    return False


def normalize_funding(value: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", value.lower())).strip("_")


def _check(checks: list[EligibilityCheck], name: str, outcome: str, detail: str) -> None:
    checks.append(EligibilityCheck(name=name, outcome=outcome, detail=detail))  # type: ignore[arg-type]


def evaluate_eligibility(
    student: StudentResponse,
    opportunity: OpportunityResponse,
    *,
    today: date | None = None,
) -> EligibilityEvaluation:
    """Evaluate mandatory requirements for one student/opportunity pair."""
    today = today or date.today()
    checks: list[EligibilityCheck] = []

    # Deadline / opportunity status ------------------------------------------------
    if opportunity.status != "active":
        _check(checks, "deadline", "fail", f"Opportunity is marked {opportunity.status}.")
    elif opportunity.application_deadline is None:
        _check(checks, "deadline", "unknown", "No application deadline is stated.")
    elif opportunity.application_deadline < today:
        _check(
            checks,
            "deadline",
            "fail",
            f"Application deadline {opportunity.application_deadline.isoformat()} has passed.",
        )
    else:
        _check(
            checks,
            "deadline",
            "pass",
            f"Application deadline is {opportunity.application_deadline.isoformat()}.",
        )

    # Nationality -------------------------------------------------------------------
    if not opportunity.accepted_nationalities:
        _check(checks, "nationality", "unknown", "Eligible nationalities are not stated.")
    elif not student.nationality:
        _check(checks, "nationality", "unknown", "Student nationality is not in the profile.")
    elif nationality_matches(student.nationality, opportunity.accepted_nationalities):
        _check(checks, "nationality", "pass", "Student nationality is accepted.")
    else:
        _check(
            checks,
            "nationality",
            "fail",
            f"Accepted nationalities are {', '.join(opportunity.accepted_nationalities)}; "
            f"student nationality is {student.nationality}.",
        )

    # Degree -------------------------------------------------------------------------
    if not opportunity.eligible_degrees:
        _check(checks, "degree", "unknown", "Eligible degrees are not stated.")
    elif not student.degree:
        _check(checks, "degree", "unknown", "Student degree is not in the profile.")
    elif degree_matches(student.degree, opportunity.eligible_degrees):
        _check(checks, "degree", "pass", "Student degree level is eligible.")
    else:
        _check(
            checks,
            "degree",
            "fail",
            f"Eligible degrees are {', '.join(opportunity.eligible_degrees)}; "
            f"student degree is {student.degree}.",
        )

    # Field of study -------------------------------------------------------------------
    if not opportunity.eligible_fields:
        _check(checks, "field_of_study", "unknown", "Eligible fields are not stated.")
    elif not student.field_of_study:
        _check(checks, "field_of_study", "unknown", "Student field of study is not in the profile.")
    elif field_match_level(student.field_of_study, opportunity.eligible_fields) in (
        "exact",
        "partial",
    ):
        _check(checks, "field_of_study", "pass", "Student field matches an eligible field.")
    else:
        _check(
            checks,
            "field_of_study",
            "fail",
            f"Eligible fields are {', '.join(opportunity.eligible_fields)}; "
            f"student field is {student.field_of_study}.",
        )

    # CGPA -----------------------------------------------------------------------------
    if opportunity.min_cgpa is None:
        _check(checks, "cgpa", "unknown", "Minimum CGPA is not stated.")
    elif student.cgpa is None:
        _check(checks, "cgpa", "unknown", "Student CGPA is not in the profile.")
    elif student.cgpa >= opportunity.min_cgpa:
        _check(
            checks,
            "cgpa",
            "pass",
            f"Student CGPA {student.cgpa} meets minimum {opportunity.min_cgpa}.",
        )
    else:
        _check(
            checks,
            "cgpa",
            "fail",
            f"Student CGPA {student.cgpa} is below minimum {opportunity.min_cgpa}.",
        )

    # Age ----------------------------------------------------------------------------------
    # No stated limits = no age restriction to satisfy (pass). Stated limits
    # cannot be verified because the profile stores no age/date of birth —
    # that yields unknown, never a guessed age from graduation year.
    if opportunity.min_age is not None or opportunity.max_age is not None:
        _check(
            checks,
            "age",
            "unknown",
            "Age limits are stated, but student age is not stored in the profile.",
        )
    else:
        _check(checks, "age", "pass", "No age requirements are stated.")

    outcomes = {check.outcome for check in checks}
    if "fail" in outcomes:
        status = "ineligible"
    elif "unknown" in outcomes:
        status = "uncertain"
    else:
        status = "eligible"
    reasons = [f"{check.name}: {check.detail}" for check in checks]
    return EligibilityEvaluation(status=status, reasons=reasons, checks=checks)
