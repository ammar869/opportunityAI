"""Validation of extracted opportunities + URL canonicalization for dedupe.

Rules (Phase 3): an extraction is only saved when it has a title and at
least one verbatim evidence quote that actually appears in the scraped
content. Unknown facts stay null. Past deadlines are kept but marked
``expired`` — never silently dropped or rewritten.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from urllib.parse import urlparse, urlunparse

from app.schemas.discovery import ExtractedOpportunity
from app.schemas.olostep import validate_scrape_url
from app.schemas.opportunity import OpportunityCreate

logger = logging.getLogger(__name__)

__all__ = [
    "ValidationResult",
    "canonicalize_url",
    "validate_extracted",
]


def canonicalize_url(url: str) -> str:
    """Canonical form for in-run dedupe: lowercase scheme/host, no fragment.

    Trailing slash is normalized (root keeps none). Query strings are kept
    because they often identify different pages.
    """
    parsed = urlparse(url.strip())
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/") or "/"
    if path == "/":
        path = ""
    return urlunparse((parsed.scheme.lower(), netloc, path, parsed.params, parsed.query, ""))


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


@dataclass
class ValidationResult:
    opportunity: OpportunityCreate | None
    issues: list[str] = field(default_factory=list)  # blocking problems
    warnings: list[str] = field(default_factory=list)  # dropped/cleaned fields


def _evidence_found(snippet: str, normalized_content: str) -> bool:
    normalized_snippet = _normalize_text(snippet)
    if len(normalized_snippet) < 12:
        return False
    return normalized_snippet in normalized_content


def validate_extracted(
    extracted: ExtractedOpportunity,
    *,
    source_url: str,
    content: str,
    today: date | None = None,
) -> ValidationResult:
    """Convert an extraction into a storable record, or report blocking issues."""
    today = today or date.today()
    issues: list[str] = []
    warnings: list[str] = []

    title = (extracted.title or "").strip()
    if not title:
        issues.append("missing_title")

    normalized_content = _normalize_text(content)
    verified_evidence = [
        snippet.strip()
        for snippet in extracted.evidence
        if snippet and _evidence_found(snippet, normalized_content)
    ]
    if not extracted.evidence:
        issues.append("missing_evidence")
    elif not verified_evidence:
        issues.append("evidence_not_in_source")

    application_url = extracted.application_url
    if application_url:
        try:
            application_url = validate_scrape_url(application_url)
        except ValueError:
            application_url = None
            warnings.append("invalid_application_url_dropped")

    min_cgpa = extracted.min_cgpa
    if min_cgpa is not None and min_cgpa < 0:
        min_cgpa = None
        warnings.append("negative_min_cgpa_dropped")

    min_age, max_age = extracted.min_age, extracted.max_age
    if min_age is not None and min_age < 0:
        min_age = None
        warnings.append("negative_min_age_dropped")
    if max_age is not None and max_age < 0:
        max_age = None
        warnings.append("negative_max_age_dropped")
    if min_age is not None and max_age is not None and min_age > max_age:
        max_age = None
        warnings.append("min_age_greater_than_max_age")

    if issues:
        logger.info(
            "opportunity_validation_failed source_host=%s issues=%s",
            urlparse(source_url).hostname or "",
            issues,
        )
        return ValidationResult(opportunity=None, issues=issues, warnings=warnings)

    deadline = extracted.application_deadline
    status = "expired" if deadline is not None and deadline < today else "active"
    opportunity = OpportunityCreate(
        title=title,
        organization=extracted.organization,
        opportunity_type=extracted.opportunity_type,
        description=extracted.description,
        country=extracted.country.strip().upper() if extracted.country else None,
        funding_type=extracted.funding_type,
        funding_details=extracted.funding_details,
        accepted_nationalities=extracted.accepted_nationalities,
        eligible_degrees=extracted.eligible_degrees,
        eligible_fields=extracted.eligible_fields,
        min_cgpa=min_cgpa,
        min_age=min_age,
        max_age=max_age,
        application_deadline=deadline,
        required_documents=extracted.required_documents,
        application_url=application_url,
        source_url=source_url,
        evidence=" | ".join(verified_evidence)[:2000],
        status=status,
        last_verified_at=datetime.now(UTC),
    )
    return ValidationResult(opportunity=opportunity, issues=[], warnings=warnings)
