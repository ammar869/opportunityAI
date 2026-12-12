"""API tests for the FastAPI app with stubbed Olostep/Supabase services."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import ConfigurationError
from app.main import (
    app,
    get_discovery_pipeline,
    get_matching_service,
    get_olostep_service,
    get_supabase_service,
)
from app.schemas.discovery import DiscoveryRunResponse
from app.schemas.matching import MatchingRunResponse
from app.schemas.olostep import ScrapeRequest, ScrapeResponse
from app.schemas.opportunity import (
    AgentLogResponse,
    OpportunityResponse,
    SavedOpportunityResponse,
    StudentResponse,
)
from app.services.matching_service import MatchingStudentNotFoundError
from app.services.olostep_service import OlostepAuthenticationError


def sample_response() -> ScrapeResponse:
    return ScrapeResponse.model_validate(
        {
            "id": "scrape_test123",
            "object": "scrape",
            "created": 1777923912,
            "url_to_scrape": "https://example.com",
            "result": {
                "markdown_content": "# Example Domain",
                "page_metadata": {"status_code": 200, "title": "Example Domain"},
            },
            "credits_consumed": 1,
        }
    )


class StubService:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.last_request: ScrapeRequest | None = None

    async def create_scrape(self, request: ScrapeRequest) -> ScrapeResponse:
        self.last_request = request
        if self.error is not None:
            raise self.error
        return self.result


def make_client(service: StubService) -> TestClient:
    app.dependency_overrides[get_olostep_service] = lambda: service
    return TestClient(app, raise_server_exceptions=False)


STUDENT_ID = uuid4()
OPPORTUNITY_ID = uuid4()
SAVED_ID = uuid4()


def sample_student() -> StudentResponse:
    return StudentResponse.model_validate(
        {
            "id": str(STUDENT_ID),
            "email": "student@example.com",
            "name": "Test Student",
            "degree": "Bachelor",
            "field_of_study": "Computer Science",
        }
    )


def sample_opportunity() -> OpportunityResponse:
    return OpportunityResponse.model_validate(
        {
            "id": str(OPPORTUNITY_ID),
            "title": "Fully Funded Scholarship in Germany",
            "organization": "Example University",
            "opportunity_type": "scholarship",
            "country": "DE",
            "source_url": "https://example.com/scholarship",
            "status": "active",
        }
    )


class StubSupabaseService:
    def __init__(self, student=None, opportunity=None, saved_exists=True):
        self.student = student
        self.opportunity = opportunity
        self.saved_exists = saved_exists
        self.last_list_kwargs = None

    async def create_student(self, data):
        return sample_student()

    async def get_student(self, student_id):
        if self.student is not None and str(student_id) == str(STUDENT_ID):
            return self.student
        return None

    async def get_student_by_email(self, email):
        return self.student

    async def update_student(self, student_id, data):
        return self.student

    async def create_opportunity(self, data):
        return sample_opportunity()

    async def get_opportunity(self, opportunity_id):
        return self.opportunity

    async def list_opportunities(self, **kwargs):
        self.last_list_kwargs = kwargs
        return [sample_opportunity()] if self.opportunity else []

    async def list_opportunities_page(self, **kwargs):
        self.last_list_kwargs = kwargs
        items = [sample_opportunity()] if self.opportunity else []
        offset = kwargs.get("offset", 0)
        limit = kwargs.get("limit", 100)
        return items[offset : offset + limit], len(items)

    async def list_matches_for_student(self, student_id):
        return []

    async def create_saved(self, data):
        saved = SavedOpportunityResponse.model_validate(
            {
                "id": str(SAVED_ID),
                "student_id": str(data.student_id),
                "opportunity_id": str(data.opportunity_id),
            }
        )
        saved.opportunity = self.opportunity
        return saved

    async def list_saved_for_student(self, student_id):
        return []

    async def delete_saved(self, saved_id):
        return self.saved_exists

    async def create_agent_log(self, data):
        return AgentLogResponse.model_validate(
            {
                "id": str(uuid4()),
                "student_id": str(data.student_id) if data.student_id else None,
                "event_type": data.event_type,
                "message": data.message,
                "metadata": data.metadata,
            }
        )

    async def list_agent_logs(self, *, student_id=None, limit=50):
        return []


def make_supabase_client(service: StubSupabaseService) -> TestClient:
    app.dependency_overrides[get_supabase_service] = lambda: service
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


def test_health_endpoint_reports_key_presence_as_boolean_only():
    with make_client(StubService()) as client:
        response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert isinstance(body["olostep_api_key_configured"], bool)


def test_post_scrapes_returns_normalized_content():
    stub = StubService(result=sample_response())
    with make_client(stub) as client:
        response = client.post(
            "/scrapes",
            json={"url_to_scrape": "https://example.com", "formats": ["markdown"]},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == "scrape_test123"
    assert body["result"]["markdown_content"] == "# Example Domain"
    assert stub.last_request is not None
    assert stub.last_request.url_to_scrape == "https://example.com"


def test_post_scrapes_rejects_invalid_url_with_422():
    with make_client(StubService(result=sample_response())) as client:
        response = client.post("/scrapes", json={"url_to_scrape": "ftp://example.com"})
    assert response.status_code == 422


def test_missing_api_key_returns_500_without_leaking_secrets():
    stub = StubService(error=ConfigurationError("OLOSTEP_API_KEY is not configured."))
    with make_client(stub) as client:
        response = client.post("/scrapes", json={"url_to_scrape": "https://example.com"})
    assert response.status_code == 500
    assert "OLOSTEP_API_KEY is not configured" in response.json()["detail"]


def test_auth_failure_returns_502():
    stub = StubService(error=OlostepAuthenticationError("auth failed", status_code=402))
    with make_client(stub) as client:
        response = client.post("/scrapes", json={"url_to_scrape": "https://example.com"})
    assert response.status_code == 502


def test_health_reports_supabase_and_openai_presence_as_booleans():
    with make_client(StubService()) as client:
        body = client.get("/health").json()
    assert isinstance(body["supabase_configured"], bool)
    assert isinstance(body["openai_configured"], bool)
    assert isinstance(body["groq_configured"], bool)
    assert isinstance(body["llm_configured"], bool)
    assert body["llm_provider"] in {"groq", "openrouter", "openai"}
    assert isinstance(body["llm_model"], str)


def test_cors_allows_localhost_frontend_origin():
    with make_client(StubService()) as client:
        response = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_create_and_get_student():
    stub = StubSupabaseService(student=sample_student())
    with make_supabase_client(stub) as client:
        created = client.post(
            "/students", json={"email": "student@example.com", "name": "Test Student"}
        )
        assert created.status_code == 201
        assert created.json()["email"] == "student@example.com"

        fetched = client.get(f"/students/{STUDENT_ID}")
        assert fetched.status_code == 200

        missing = client.get(f"/students/{uuid4()}")
        assert missing.status_code == 404


def test_list_opportunities_passes_filters_and_never_requires_eligibility():
    stub = StubSupabaseService(opportunity=sample_opportunity())
    with make_supabase_client(stub) as client:
        response = client.get(
            "/opportunities", params={"opportunity_type": "scholarship", "q": "Germany"}
        )
    assert response.status_code == 200
    body = response.json()
    assert body["items"][0]["title"] == "Fully Funded Scholarship in Germany"
    assert body["total"] == 1
    assert body["limit"] == 100
    assert body["offset"] == 0
    assert stub.last_list_kwargs is not None
    assert stub.last_list_kwargs["opportunity_type"] == "scholarship"
    assert stub.last_list_kwargs["q"] == "Germany"


def test_list_opportunities_pagination_total_ignores_limit_offset():
    stub = StubSupabaseService(opportunity=sample_opportunity())
    with make_supabase_client(stub) as client:
        first = client.get("/opportunities", params={"limit": 1, "offset": 0})
        second = client.get("/opportunities", params={"limit": 1, "offset": 1})
    assert first.status_code == 200
    assert len(first.json()["items"]) == 1
    assert first.json()["total"] == 1
    assert second.status_code == 200
    assert second.json()["items"] == []
    assert second.json()["total"] == 1
    assert second.json()["offset"] == 1


def test_saved_opportunity_create_and_delete():
    stub = StubSupabaseService(student=sample_student(), opportunity=sample_opportunity())
    with make_supabase_client(stub) as client:
        created = client.post(
            "/saved-opportunities",
            json={
                "student_id": str(STUDENT_ID),
                "opportunity_id": str(OPPORTUNITY_ID),
            },
        )
        assert created.status_code == 201

        deleted = client.delete(f"/saved-opportunities/{SAVED_ID}")
        assert deleted.status_code == 204

    stub_missing = StubSupabaseService(saved_exists=False)
    with make_supabase_client(stub_missing) as client:
        missing = client.delete(f"/saved-opportunities/{SAVED_ID}")
    assert missing.status_code == 404


def test_agent_log_create():
    stub = StubSupabaseService(student=sample_student())
    with make_supabase_client(stub) as client:
        response = client.post(
            "/agent-logs",
            json={
                "student_id": str(STUDENT_ID),
                "event_type": "search_started",
                "message": "Discovery started.",
            },
        )
    assert response.status_code == 201
    assert response.json()["event_type"] == "search_started"


class StubPipeline:
    def __init__(self):
        self.last_request = None

    async def run(self, request):
        self.last_request = request
        return DiscoveryRunResponse(
            status="completed",
            queries_used=request.queries or [],
            urls_discovered=1,
            urls_scraped=1,
            opportunities_saved=1,
            saved_opportunity_ids=[OPPORTUNITY_ID],
        )


def test_discovery_run_endpoint_returns_summary():
    stub = StubPipeline()
    app.dependency_overrides[get_discovery_pipeline] = lambda: stub
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(
            "/discovery/run",
            json={"queries": ["fully funded scholarships Germany"], "max_scrapes": 3},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["opportunities_saved"] == 1
    assert stub.last_request is not None
    assert stub.last_request.queries == ["fully funded scholarships Germany"]


def test_discovery_run_requires_queries_or_student():
    stub = StubPipeline()
    app.dependency_overrides[get_discovery_pipeline] = lambda: stub
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post("/discovery/run", json={})
    assert response.status_code == 422


class StubMatchingService:
    def __init__(self, found=True):
        self.found = found

    async def generate_matches(self, student_id, request):
        return MatchingRunResponse(student_id=student_id, opportunities_evaluated=2)

    async def get_recommendations(self, student_id, *, limit=10):
        if not self.found:
            raise MatchingStudentNotFoundError("Student not found.")
        return []


def test_generate_matches_endpoint():
    app.dependency_overrides[get_matching_service] = lambda: StubMatchingService()
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(f"/students/{STUDENT_ID}/matches/generate", json={"limit": 50})
    assert response.status_code == 200
    assert response.json()["opportunities_evaluated"] == 2


def test_recommendations_endpoint_and_unknown_student_404():
    app.dependency_overrides[get_matching_service] = lambda: StubMatchingService()
    with TestClient(app, raise_server_exceptions=False) as client:
        ok = client.get(f"/students/{STUDENT_ID}/recommendations")
    assert ok.status_code == 200
    assert ok.json() == []

    app.dependency_overrides[get_matching_service] = lambda: StubMatchingService(found=False)
    with TestClient(app, raise_server_exceptions=False) as client:
        missing = client.get(f"/students/{uuid4()}/recommendations")
    assert missing.status_code == 404
