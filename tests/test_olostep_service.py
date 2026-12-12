"""Offline tests for the Olostep service (httpx.MockTransport, no network)."""

import asyncio
import json

import httpx
import pytest
from pydantic import ValidationError

from app.core.config import ConfigurationError, Settings
from app.schemas.olostep import ScrapeRequest
from app.services.olostep_service import (
    OlostepAuthenticationError,
    OlostepBadRequestError,
    OlostepConnectionError,
    OlostepService,
    OlostepTimeoutError,
)

TEST_KEY = "test-key-not-a-real-secret"


def make_settings(**overrides: object) -> Settings:
    kwargs: dict[str, object] = {
        "olostep_api_key": TEST_KEY,
        "_env_file": None,
    }
    kwargs.update(overrides)
    return Settings(**kwargs)  # type: ignore[arg-type]


SUCCESS_PAYLOAD = {
    "id": "scrape_test123",
    "object": "scrape",
    "created": 1777923912,
    "metadata": {},
    "url_to_scrape": "https://example.com",
    "result": {
        "html_content": "<html><body><h1>Example Domain</h1></body></html>",
        "markdown_content": "# Example Domain",
        "text_content": "Example Domain",
        "page_metadata": {"status_code": 200, "title": "Example Domain"},
    },
    "credits_consumed": 1,
    "cost_usd": 0.001,
}


def error_payload(code: str, message: str, error_type: str = "invalid_request_error") -> dict:
    return {
        "id": "error_test",
        "object": "error",
        "created": 1777923912,
        "metadata": {},
        "error": {"type": error_type, "code": code, "message": message},
    }


class RecordingTransport:
    """MockTransport wrapper that records requests and delegates to a handler."""

    def __init__(self, handler):
        self.handler = handler
        self.requests: list[httpx.Request] = []
        self.transport = httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.handler(request)


def run_scrape(service: OlostepService, url: str = "https://example.com"):
    return asyncio.run(
        service.create_scrape(ScrapeRequest(url_to_scrape=url, formats=["markdown", "html"]))
    )


def test_create_scrape_success_parses_content_and_sends_auth():
    recorder = RecordingTransport(lambda req: httpx.Response(200, json=SUCCESS_PAYLOAD))
    service = OlostepService(make_settings(), transport=recorder.transport)

    result = run_scrape(service)

    assert result.id == "scrape_test123"
    assert result.result.markdown_content == "# Example Domain"
    assert result.result.page_metadata is not None
    assert result.result.page_metadata.title == "Example Domain"
    assert result.credits_consumed == 1

    assert len(recorder.requests) == 1
    sent = recorder.requests[0]
    assert sent.method == "POST"
    assert sent.url.path == "/v1/scrapes"
    assert sent.headers["Authorization"] == f"Bearer {TEST_KEY}"
    assert sent.headers["Content-Type"] == "application/json"
    body = json.loads(sent.content)
    assert body == {
        "url_to_scrape": "https://example.com",
        "formats": ["markdown", "html"],
    }


def test_create_scrape_tolerates_url_alias_in_response():
    payload = {**SUCCESS_PAYLOAD}
    payload["url"] = payload.pop("url_to_scrape")
    recorder = RecordingTransport(lambda req: httpx.Response(200, json=payload))
    service = OlostepService(make_settings(), transport=recorder.transport)

    assert run_scrape(service).url_to_scrape == "https://example.com"


def test_bad_request_maps_to_typed_error_with_upstream_code():
    recorder = RecordingTransport(
        lambda req: httpx.Response(
            400,
            json=error_payload("invalid_url", "The URL is malformed."),
        )
    )
    service = OlostepService(make_settings(), transport=recorder.transport)

    with pytest.raises(OlostepBadRequestError) as exc_info:
        run_scrape(service, url="https://invalid.example.com")
    assert exc_info.value.code == "invalid_url"
    assert exc_info.value.status_code == 400
    assert TEST_KEY not in str(exc_info.value)


def test_payment_required_402_maps_to_authentication_error():
    recorder = RecordingTransport(lambda req: httpx.Response(402, json={}))
    service = OlostepService(make_settings(), transport=recorder.transport)

    with pytest.raises(OlostepAuthenticationError):
        run_scrape(service)


def test_live_top_level_error_shape_401_maps_to_authentication_error():
    # Shape observed from the live API on a missing/invalid key.
    live_401 = {
        "object": "error",
        "id": "error_test",
        "code": "invalid_api_key",
        "type": "https://docs.olostep.com/errors/invalid_api_key",
        "status": 401,
        "title": "Invalid or missing API key",
        "metadata": {},
        "detail": "Provide an API key via the Authorization: Bearer <key> header.",
    }
    recorder = RecordingTransport(lambda req: httpx.Response(401, json=live_401))
    service = OlostepService(make_settings(), transport=recorder.transport)

    with pytest.raises(OlostepAuthenticationError) as exc_info:
        run_scrape(service)
    assert exc_info.value.code == "invalid_api_key"
    assert exc_info.value.status_code == 401


def test_upstream_504_maps_to_timeout_error():
    recorder = RecordingTransport(
        lambda req: httpx.Response(
            504,
            json=error_payload(
                "scrape_poll_timeout",
                "Request timed out while waiting for scrape result.",
                error_type="request_timeout",
            ),
        )
    )
    service = OlostepService(make_settings(), transport=recorder.transport)

    with pytest.raises(OlostepTimeoutError) as exc_info:
        run_scrape(service)
    assert exc_info.value.code == "scrape_poll_timeout"


def test_client_timeout_maps_to_timeout_error_without_retry():
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        raise httpx.ReadTimeout("timed out", request=request)

    recorder = RecordingTransport(handler)
    service = OlostepService(make_settings(), transport=recorder.transport)

    with pytest.raises(OlostepTimeoutError):
        run_scrape(service)
    assert calls["count"] == 1  # no retries


def test_connection_error_maps_to_connection_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom", request=request)

    recorder = RecordingTransport(handler)
    service = OlostepService(make_settings(), transport=recorder.transport)

    with pytest.raises(OlostepConnectionError):
        run_scrape(service)


def test_missing_api_key_fails_before_any_http_call():
    recorder = RecordingTransport(lambda req: httpx.Response(200, json=SUCCESS_PAYLOAD))
    service = OlostepService(make_settings(olostep_api_key=None), transport=recorder.transport)

    with pytest.raises(ConfigurationError, match="OLOSTEP_API_KEY is not configured"):
        run_scrape(service)
    assert recorder.requests == []


def test_placeholder_api_key_is_treated_as_missing():
    settings = make_settings(olostep_api_key="replace-with-your-olostep-api-key")
    assert settings.api_key_configured is False
    with pytest.raises(ConfigurationError):
        settings.require_api_key()


def test_scrape_request_url_validation():
    for bad_url in (
        "ftp://example.com/file",
        "example.com/no-scheme",
        "https://",
        "https://user:password@example.com/",
        "https://exam ple.com/",
    ):
        with pytest.raises(ValidationError):
            ScrapeRequest(url_to_scrape=bad_url)


def test_scrape_request_formats_deduped_and_country_normalized():
    request = ScrapeRequest(
        url_to_scrape="https://example.com",
        formats=["markdown", "markdown", "html"],
        country="us",
    )
    payload = request.to_payload()
    assert payload["formats"] == ["markdown", "html"]
    assert payload["country"] == "US"


SEARCH_PAYLOAD = {
    "id": "search_test123",
    "object": "search",
    "created": 1777923912,
    "query": "fully funded scholarships in Germany",
    "credits_consumed": 15,
    "result": {
        "links": [
            {
                "url": "https://example.com/scholarship",
                "title": "Fully Funded Scholarship in Germany",
                "description": "Official scholarship page.",
            }
        ]
    },
}


def test_create_search_success_parses_links_and_sends_payload():
    recorder = RecordingTransport(lambda req: httpx.Response(200, json=SEARCH_PAYLOAD))
    service = OlostepService(make_settings(), transport=recorder.transport)

    result = asyncio.run(service.create_search("fully funded scholarships", limit=5))

    assert result.id == "search_test123"
    assert result.result.links[0].url == "https://example.com/scholarship"
    assert result.result.links[0].title == "Fully Funded Scholarship in Germany"
    sent = recorder.requests[0]
    assert sent.method == "POST"
    assert sent.url.path == "/v1/searches"
    assert sent.headers["Authorization"] == f"Bearer {TEST_KEY}"
    body = json.loads(sent.content)
    assert body == {"query": "fully funded scholarships", "limit": 5}


def test_create_search_plain_message_400_maps_to_bad_request():
    # Official docs: search 400 may return a plain {"message": "..."} body.
    recorder = RecordingTransport(
        lambda req: httpx.Response(400, json={"message": "limit must be between 1 and 25"})
    )
    service = OlostepService(make_settings(), transport=recorder.transport)

    with pytest.raises(OlostepBadRequestError) as exc_info:
        asyncio.run(service.create_search("q", limit=5))
    assert "limit must be between 1 and 25" in str(exc_info.value)
