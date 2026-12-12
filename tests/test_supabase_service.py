"""Offline tests for SupabaseService (httpx.MockTransport, no network)."""

import asyncio
from uuid import uuid4

import httpx
import pytest

from app.core.config import ConfigurationError, Settings
from app.schemas.opportunity import OpportunityCreate, StudentCreate
from app.services.supabase_service import (
    SupabaseAPIError,
    SupabaseConflictError,
    SupabaseService,
)

TEST_KEY = "test-supabase-key-not-real"
STUDENT_ID = str(uuid4())
OPPORTUNITY_ID = str(uuid4())

STUDENT_ROW = {
    "id": STUDENT_ID,
    "email": "student@example.com",
    "name": "Test Student",
    "nationality": "EG",
    "degree": "Bachelor",
    "field_of_study": "Computer Science",
    "cgpa": 3.5,
    "graduation_year": 2027,
    "skills": ["Python"],
    "preferred_countries": ["DE"],
    "funding_preferences": ["fully_funded"],
    "opportunity_preferences": ["scholarship"],
    "created_at": "2026-12-12T00:00:00Z",
    "updated_at": "2026-12-12T00:00:00Z",
}


def make_settings(**overrides: object) -> Settings:
    kwargs: dict[str, object] = {
        "supabase_url": "https://test-project.supabase.co",
        "supabase_anon_key": TEST_KEY,
        "_env_file": None,
    }
    kwargs.update(overrides)
    return Settings(**kwargs)  # type: ignore[arg-type]


class RecordingTransport:
    def __init__(self, handler):
        self.handler = handler
        self.requests: list[httpx.Request] = []
        self.transport = httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.handler(request)


def test_create_student_sends_key_headers_and_parses_row():
    recorder = RecordingTransport(lambda req: httpx.Response(201, json=[STUDENT_ROW]))
    service = SupabaseService(make_settings(), transport=recorder.transport)

    student = asyncio.run(
        service.create_student(StudentCreate(email="student@example.com", name="Test Student"))
    )

    assert str(student.id) == STUDENT_ID
    assert student.email == "student@example.com"
    sent = recorder.requests[0]
    assert sent.method == "POST"
    assert sent.url.path == "/rest/v1/students"
    assert sent.headers["apikey"] == TEST_KEY
    assert sent.headers["Authorization"] == f"Bearer {TEST_KEY}"


def test_create_opportunity_conflict_maps_to_conflict_error_without_leaking_key():
    recorder = RecordingTransport(
        lambda req: httpx.Response(409, json={"code": "23505", "message": "duplicate key value"})
    )
    service = SupabaseService(make_settings(), transport=recorder.transport)

    with pytest.raises(SupabaseConflictError) as exc_info:
        asyncio.run(
            service.create_opportunity(
                OpportunityCreate(
                    title="Fully Funded Scholarship in Germany",
                    source_url="https://example.com/scholarship",
                )
            )
        )
    assert TEST_KEY not in str(exc_info.value)


def test_missing_table_error_gives_schema_sql_hint():
    recorder = RecordingTransport(
        lambda req: httpx.Response(
            404,
            json={
                "code": "PGRST205",
                "message": "Could not find the table 'public.students' in the schema cache",
            },
        )
    )
    service = SupabaseService(make_settings(), transport=recorder.transport)

    with pytest.raises(SupabaseAPIError, match="schema.sql"):
        asyncio.run(service.get_student(uuid4()))


def test_list_opportunities_builds_postgrest_filters():
    recorder = RecordingTransport(lambda req: httpx.Response(200, json=[]))
    service = SupabaseService(make_settings(), transport=recorder.transport)

    result = asyncio.run(
        service.list_opportunities(opportunity_type="scholarship", q="Germany study")
    )

    assert result == []
    params = recorder.requests[0].url.params
    assert params["opportunity_type"] == "eq.scholarship"
    assert "title.ilike.%Germany study%" in params["or"]


def test_list_opportunities_page_reads_total_from_content_range():
    row = {
        "id": OPPORTUNITY_ID,
        "title": "Fully Funded Scholarship in Germany",
        "source_url": "https://example.com/scholarship",
        "status": "active",
    }
    recorder = RecordingTransport(
        lambda req: httpx.Response(206, json=[row], headers={"Content-Range": "0-0/42"})
    )
    service = SupabaseService(make_settings(), transport=recorder.transport)

    items, total = asyncio.run(
        service.list_opportunities_page(opportunity_type="scholarship", limit=1, offset=0)
    )

    assert total == 42
    assert len(items) == 1
    assert items[0].title == "Fully Funded Scholarship in Germany"
    sent = recorder.requests[0]
    assert sent.headers["Prefer"] == "count=exact"
    assert sent.url.params["limit"] == "1"


def test_get_student_returns_none_when_no_row():
    recorder = RecordingTransport(lambda req: httpx.Response(200, json=[]))
    service = SupabaseService(make_settings(), transport=recorder.transport)

    assert asyncio.run(service.get_student(uuid4())) is None


def test_missing_supabase_config_fails_before_any_http_call():
    recorder = RecordingTransport(lambda req: httpx.Response(200, json=[]))
    service = SupabaseService(
        make_settings(supabase_url=None, supabase_anon_key=None),
        transport=recorder.transport,
    )

    with pytest.raises(ConfigurationError):
        asyncio.run(service.create_student(StudentCreate(email="a@b.com")))
    assert recorder.requests == []


def test_service_role_key_preferred_over_anon():
    settings = make_settings(supabase_service_role_key="service-role-test-key")
    assert settings.require_supabase_key() == "service-role-test-key"
    assert settings.supabase_configured is True
