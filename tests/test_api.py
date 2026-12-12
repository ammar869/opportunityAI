"""API tests for the FastAPI app with a stubbed Olostep service."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import ConfigurationError
from app.main import app, get_olostep_service
from app.schemas.olostep import ScrapeRequest, ScrapeResponse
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
