"""Request/response schemas for the Olostep Scrapes API.

Field names, enums, and shapes mirror the official OpenAPI specification for
``POST /v1/scrapes`` (https://docs.olostep.com/api-reference/scrapes/create).
No fields are invented; upstream-only options (actions, parsers, LLM
extraction, storage, ...) are intentionally left for future iterations.
"""

from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ScrapeFormat = Literal["html", "markdown", "text", "json", "raw_pdf", "screenshot"]


def validate_scrape_url(value: str) -> str:
    """Validate that ``value`` is an absolute http(s) URL to scrape.

    Rejects non-http(s) schemes, missing hosts, whitespace/control
    characters, and URLs embedding credentials (userinfo), which could leak
    secrets into logs or third-party requests.
    """
    candidate = value.strip()
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in candidate) or " " in candidate:
        raise ValueError("url_to_scrape must not contain whitespace or control characters")
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("url_to_scrape must be an http:// or https:// URL")
    if not parsed.hostname:
        raise ValueError("url_to_scrape must include a host")
    if parsed.username or parsed.password:
        raise ValueError("url_to_scrape must not embed credentials")
    return candidate


class ScrapeRequest(BaseModel):
    """Validated input for ``POST /scrapes`` (subset wired up initially)."""

    model_config = ConfigDict(extra="forbid")

    url_to_scrape: str
    formats: list[ScrapeFormat] | None = None
    wait_before_scraping: int | None = Field(default=None, ge=0)
    remove_images: bool | None = None
    country: str | None = None
    transformer: Literal["postlight", "none"] | None = None

    @field_validator("url_to_scrape", mode="after")
    @classmethod
    def _validate_url(cls, value: str) -> str:
        return validate_scrape_url(value)

    @field_validator("formats", mode="after")
    @classmethod
    def _dedupe_formats(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        if not value:
            raise ValueError("formats must not be empty when provided")
        return list(dict.fromkeys(value))

    @field_validator("country", mode="after")
    @classmethod
    def _normalize_country(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if normalized != "RANDOM" and len(normalized) != 2:
            raise ValueError("country must be a two-letter code or RANDOM")
        return normalized

    def to_payload(self) -> dict[str, Any]:
        """Serialize to the exact JSON body expected by ``POST /v1/scrapes``."""
        return self.model_dump(exclude_none=True)


class PageMetadata(BaseModel):
    """Metadata about the scraped page (``result.page_metadata`` upstream)."""

    model_config = ConfigDict(extra="allow")

    status_code: int | None = None
    title: str | None = None


class ScrapeResult(BaseModel):
    """Extracted content returned in ``result`` on a successful scrape."""

    model_config = ConfigDict(extra="allow")

    html_content: str | None = None
    markdown_content: str | None = None
    text_content: str | None = None
    # Documented as a string (parser output); tolerate already-parsed JSON.
    json_content: str | dict[str, Any] | list[Any] | None = None
    screenshot_hosted_url: str | None = None
    html_hosted_url: str | None = None
    markdown_hosted_url: str | None = None
    text_hosted_url: str | None = None
    links_on_page: list[str] | None = None
    page_metadata: PageMetadata | None = None


class ScrapeResponse(BaseModel):
    """Normalized successful response from ``POST /v1/scrapes``."""

    model_config = ConfigDict(extra="allow")

    id: str
    object: str = "scrape"
    created: int | float
    metadata: dict[str, Any] | None = None
    url_to_scrape: str
    result: ScrapeResult
    credits_consumed: int | None = None
    cost_usd: float | None = None

    @model_validator(mode="before")
    @classmethod
    def _accept_url_alias(cls, data: Any) -> Any:
        # The OpenAPI spec documents `url_to_scrape`; tolerate a `url` alias
        # if the API ever returns that name instead.
        if isinstance(data, dict) and "url_to_scrape" not in data and data.get("url"):
            data = {**data, "url_to_scrape": data["url"]}
        return data


class UpstreamErrorDetail(BaseModel):
    """The ``error`` object on a non-2xx Olostep response."""

    model_config = ConfigDict(extra="allow")

    type: str | None = None
    code: str | None = None
    message: str | None = None
    detail: str | None = None


class OlostepErrorResponse(BaseModel):
    """Best-effort parsed shape of an upstream error response.

    Tolerates both the documented nested ``error`` object and the top-level
    ``code``/``title``/``detail`` shape returned by the live API (observed
    on HTTP 401 ``invalid_api_key`` responses).
    """

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    object: str | None = None
    created: int | float | None = None
    error: UpstreamErrorDetail | None = None
    # Some endpoints (e.g. POST /v1/searches 400) return {"message": "..."}.
    message: str | None = None
    code: str | None = None
    title: str | None = None
    detail: str | None = None
    status: int | None = None
