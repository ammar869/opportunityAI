"""Phase 3 tests: extraction (stubbed OpenAI), validation, pipeline (fakes)."""

import asyncio
from datetime import date
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.config import ConfigurationError, Settings
from app.schemas.discovery import (
    DiscoveryRunRequest,
    ExtractedOpportunity,
    SearchResponse,
)
from app.schemas.olostep import ScrapeResponse
from app.schemas.opportunity import AgentLogResponse, OpportunityResponse, StudentResponse
from app.services.discovery_service import (
    DiscoveryPipelineService,
    generate_queries,
)
from app.services.extraction_service import ExtractionAPIError, ExtractionService
from app.services.olostep_service import OlostepAPIError
from app.services.validation_service import validate_extracted

GOOD_URL = "https://example.com/scholarship"
BAD_URL = "https://bad.example.com/scholarship"
CONTENT = (
    "# Fully Funded Scholarship in Germany\n"
    "Example University offers a fully funded scholarship. "
    "Application deadline: March 15, 2027. "
    "Open to international students with a related bachelor degree."
)


def canned_extraction(**overrides) -> ExtractedOpportunity:
    values = {
        "title": "Fully Funded Scholarship in Germany",
        "organization": "Example University",
        "opportunity_type": "scholarship",
        "description": "Fully funded scholarship for international students.",
        "country": "de",
        "funding_type": "fully_funded",
        "funding_details": "Tuition and monthly stipend covered.",
        "accepted_nationalities": [],
        "eligible_degrees": ["Bachelor"],
        "eligible_fields": [],
        "min_cgpa": None,
        "min_age": None,
        "max_age": None,
        "application_deadline": date(2027, 3, 15),
        "required_documents": [],
        "application_url": "https://example.com/apply",
        "evidence": ["Application deadline: March 15, 2027"],
    }
    values.update(overrides)
    return ExtractedOpportunity(**values)


def scrape_response(url: str, content: str = CONTENT) -> ScrapeResponse:
    return ScrapeResponse.model_validate(
        {
            "id": "scrape_test",
            "object": "scrape",
            "created": 1777923912,
            "url_to_scrape": url,
            "result": {
                "markdown_content": content,
                "page_metadata": {"status_code": 200, "title": "Scholarship"},
            },
            "credits_consumed": 1,
        }
    )


class FakeOlostep:
    def __init__(self, links, scrape_results):
        self.links = links
        self.scrape_results = scrape_results
        self.scrape_calls: list[str] = []

    async def create_search(self, query, *, limit=12, include_domains=None):
        return SearchResponse.model_validate(
            {
                "id": "search_test",
                "object": "search",
                "created": 1777923912,
                "query": query,
                "result": {"links": [{"url": url} for url in self.links]},
            }
        )

    async def create_scrape(self, request):
        self.scrape_calls.append(request.url_to_scrape)
        result = self.scrape_results[request.url_to_scrape]
        if isinstance(result, Exception):
            raise result
        return result


class FakeExtraction:
    def __init__(self, extracted=None, fail_urls=()):
        self.extracted = extracted or canned_extraction()
        self.fail_urls = set(fail_urls)

    def ensure_configured(self):
        return None

    async def extract_opportunity(self, content, *, source_url):
        if source_url in self.fail_urls:
            from app.services.extraction_service import ExtractionError

            raise ExtractionError("stub extraction failure")
        return self.extracted


class FakeSupabase:
    def __init__(self, student=None, existing_sources=None):
        self.student = student
        self.existing_sources = existing_sources or {}
        self.saved = []
        self.logs = []

    async def get_student(self, student_id):
        return self.student

    async def get_opportunity_by_source_url(self, source_url):
        return self.existing_sources.get(source_url)

    async def create_opportunity(self, data):
        row = data.model_dump(mode="json")
        row["id"] = str(uuid4())
        opportunity = OpportunityResponse.model_validate(row)
        self.saved.append(opportunity)
        self.existing_sources[data.source_url] = opportunity
        return opportunity

    async def create_agent_log(self, data):
        self.logs.append(data)
        return AgentLogResponse.model_validate(
            {
                "id": str(uuid4()),
                "student_id": str(data.student_id) if data.student_id else None,
                "event_type": data.event_type,
                "message": data.message,
                "metadata": data.metadata,
            }
        )


def make_pipeline(olostep, extraction, supabase):
    return DiscoveryPipelineService(olostep=olostep, extraction=extraction, supabase=supabase)


def run_pipeline(pipeline, **request_kwargs):
    return asyncio.run(
        pipeline.run(DiscoveryRunRequest(queries=["fully funded scholarships"], **request_kwargs))
    )


def test_pipeline_happy_path_saves_and_logs_real_events():
    olostep = FakeOlostep(
        links=[GOOD_URL, GOOD_URL + "/"],  # canonical duplicate in results
        scrape_results={GOOD_URL: scrape_response(GOOD_URL)},
    )
    supabase = FakeSupabase()
    pipeline = make_pipeline(olostep, FakeExtraction(), supabase)

    result = run_pipeline(pipeline)

    assert result.status == "completed"
    assert result.urls_discovered == 1
    assert result.opportunities_saved == 1
    assert result.failures == 0
    assert supabase.saved[0].title == "Fully Funded Scholarship in Germany"
    assert supabase.saved[0].country == "DE"
    assert supabase.saved[0].application_deadline == date(2027, 3, 15)
    events = [log.event_type for log in supabase.logs]
    assert events[0] == "search_started"
    assert "page_scraped" in events
    assert "opportunity_saved" in events
    assert events[-1] == "discovery_completed"


def test_pipeline_skips_already_stored_url_without_scraping():
    existing = OpportunityResponse.model_validate(
        {
            "id": str(uuid4()),
            "title": "Already Stored",
            "source_url": GOOD_URL,
        }
    )
    olostep = FakeOlostep(links=[GOOD_URL], scrape_results={})
    supabase = FakeSupabase(existing_sources={GOOD_URL: existing})
    pipeline = make_pipeline(olostep, FakeExtraction(), supabase)

    result = run_pipeline(pipeline)

    assert result.duplicates_skipped == 1
    assert result.opportunities_saved == 0
    assert olostep.scrape_calls == []


def test_pipeline_scrape_failure_is_isolated():
    olostep = FakeOlostep(
        links=[BAD_URL, GOOD_URL],
        scrape_results={
            BAD_URL: OlostepAPIError("upstream down", status_code=500),
            GOOD_URL: scrape_response(GOOD_URL),
        },
    )
    supabase = FakeSupabase()
    pipeline = make_pipeline(olostep, FakeExtraction(), supabase)

    result = run_pipeline(pipeline)

    assert result.status == "completed_with_errors"
    assert result.failures == 1
    assert result.opportunities_saved == 1


def test_pipeline_rejects_extraction_with_unverifiable_evidence():
    olostep = FakeOlostep(links=[GOOD_URL], scrape_results={GOOD_URL: scrape_response(GOOD_URL)})
    extraction = FakeExtraction(
        extracted=canned_extraction(evidence=["This sentence is nowhere on the page"])
    )
    supabase = FakeSupabase()
    pipeline = make_pipeline(olostep, extraction, supabase)

    result = run_pipeline(pipeline)

    assert result.opportunities_saved == 0
    assert result.failures == 1
    assert "validation_failed" in [log.event_type for log in supabase.logs]


def test_validate_extracted_marks_past_deadline_expired():
    extracted = canned_extraction(application_deadline=date(2020, 1, 1))
    result = validate_extracted(extracted, source_url=GOOD_URL, content=CONTENT)
    assert result.opportunity is not None
    assert result.opportunity.status == "expired"


def test_validate_extracted_missing_title_is_blocking():
    extracted = canned_extraction(title=None)
    result = validate_extracted(extracted, source_url=GOOD_URL, content=CONTENT)
    assert result.opportunity is None
    assert "missing_title" in result.issues


def test_generate_queries_uses_student_profile():
    student = StudentResponse.model_validate(
        {
            "id": str(uuid4()),
            "email": "s@example.com",
            "nationality": "Egyptian",
            "degree": "Master",
            "field_of_study": "Data Science",
            "preferred_countries": ["Germany"],
            "graduation_year": 2027,
        }
    )
    queries = generate_queries(student)
    joined = " ".join(queries)
    assert "Egyptian" in joined
    assert "Data Science" in joined
    assert "Germany" in joined


class _StubCompletions:
    def __init__(self, parsed=None, error=None):
        self.parsed = parsed
        self.error = error

    async def parse(self, **kwargs):
        assert kwargs["response_format"] is ExtractedOpportunity
        if self.error is not None:
            raise self.error
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(parsed=self.parsed))]
        )


def _stub_openai_client(parsed=None, error=None):
    completions = _StubCompletions(parsed=parsed, error=error)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


def _settings_with_key():
    return Settings(openai_api_key="test-openai-key", _env_file=None)


def test_extraction_service_parses_structured_output():
    service = ExtractionService(
        _settings_with_key(), client=_stub_openai_client(parsed=canned_extraction())
    )
    result = asyncio.run(service.extract_opportunity(CONTENT, source_url=GOOD_URL))
    assert result.title == "Fully Funded Scholarship in Germany"
    assert result.application_deadline == date(2027, 3, 15)


def test_extraction_service_maps_sdk_failures_without_details():
    service = ExtractionService(
        _settings_with_key(),
        client=_stub_openai_client(error=RuntimeError("boom with secrets")),
    )
    with pytest.raises(ExtractionAPIError) as exc_info:
        asyncio.run(service.extract_opportunity(CONTENT, source_url=GOOD_URL))
    assert "secrets" not in str(exc_info.value)


def test_extraction_service_missing_key_fails_fast():
    service = ExtractionService(Settings(_env_file=None))
    with pytest.raises(ConfigurationError, match="OPENAI_API_KEY"):
        service.ensure_configured()
