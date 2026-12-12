"""Olostep API client service (Scrapes initially).

Talks to ``POST https://api.olostep.com/v1/scrapes`` with Bearer auth using
``httpx`` directly rather than the official Python SDK: SDK 1.2.3 requires
Python <3.14, hardcodes a 150s timeout, and retries by default (caller-level
5 retries plus 3 transport retries), which conflicts with this integration's
requirements (explicit timeouts, no unnecessary retries). The direct REST
client keeps request/response handling transparent and testable via
``httpx.MockTransport``. See README.md for details.

Security: the API key is read from server-side configuration at call time,
sent only as an ``Authorization`` header to the configured base URL, and is
never logged, included in exceptions, or returned to callers.
"""

import logging
import time
from typing import Self
from urllib.parse import urlparse

import httpx
from pydantic import ValidationError

from app.core.config import ConfigurationError, Settings, get_settings
from app.schemas.olostep import OlostepErrorResponse, ScrapeRequest, ScrapeResponse

logger = logging.getLogger(__name__)

__all__ = [
    "ConfigurationError",
    "OlostepAPIError",
    "OlostepAuthenticationError",
    "OlostepBadRequestError",
    "OlostepConnectionError",
    "OlostepError",
    "OlostepService",
    "OlostepTimeoutError",
]


class OlostepError(Exception):
    """Base class for Olostep integration errors (messages are safe to log)."""

    def __init__(
        self, message: str, *, status_code: int | None = None, code: str | None = None
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class OlostepAuthenticationError(OlostepError):
    """The API key was rejected (HTTP 401) or is invalid/exhausted (HTTP 402)."""


class OlostepBadRequestError(OlostepError):
    """The target URL was rejected by Olostep (HTTP 400, e.g. invalid_url)."""


class OlostepTimeoutError(OlostepError):
    """The scrape exceeded the client or upstream wait budget (HTTP 504)."""


class OlostepConnectionError(OlostepError):
    """The Olostep API could not be reached (network/DNS/TLS failure)."""


class OlostepAPIError(OlostepError):
    """Any other upstream failure, including malformed success responses."""


def _safe_message(message: str | None, fallback: str) -> str:
    if message:
        return message.strip()[:300]
    return fallback


class OlostepService:
    """Reusable async client for Olostep endpoints. One instance per process."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings if settings is not None else get_settings()
        self._transport = transport
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the underlying HTTP client, if it was created."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self._settings.olostep_base_url,
                headers={"Content-Type": "application/json"},
                timeout=httpx.Timeout(
                    connect=self._settings.olostep_connect_timeout_seconds,
                    read=self._settings.olostep_read_timeout_seconds,
                    write=self._settings.olostep_connect_timeout_seconds,
                    pool=self._settings.olostep_connect_timeout_seconds,
                ),
                follow_redirects=False,
                transport=self._transport,
            )
        return self._client

    async def create_scrape(self, request: ScrapeRequest) -> ScrapeResponse:
        """Scrape one URL via ``POST /scrapes`` and return normalized content.

        Makes exactly one HTTP request (no retries). Raises
        :class:`ConfigurationError` before any HTTP call when the API key is
        not configured, and typed :class:`OlostepError` subclasses otherwise.
        """
        api_key = self._settings.require_api_key()
        host = urlparse(request.url_to_scrape).hostname or ""
        logger.info(
            "olostep_scrape_started host=%s formats=%s",
            host,
            request.formats or "default",
        )
        started = time.monotonic()
        try:
            response = await self._get_client().post(
                "/scrapes",
                json=request.to_payload(),
                headers={"Authorization": f"Bearer {api_key}"},
            )
        except httpx.TimeoutException as exc:
            logger.warning(
                "olostep_scrape_timeout host=%s elapsed_ms=%.0f",
                host,
                (time.monotonic() - started) * 1000,
            )
            raise OlostepTimeoutError(
                "Olostep scrape timed out. The target page may be slow or temporarily unavailable."
            ) from exc
        except httpx.HTTPError as exc:
            logger.warning(
                "olostep_scrape_connection_error host=%s error_type=%s",
                host,
                type(exc).__name__,
            )
            raise OlostepConnectionError(
                "Could not reach the Olostep API. Check network connectivity."
            ) from exc

        elapsed_ms = (time.monotonic() - started) * 1000
        if response.status_code == 200:
            return self._parse_success(response, elapsed_ms=elapsed_ms)
        raise self._build_error(response, elapsed_ms=elapsed_ms)

    def _parse_success(self, response: httpx.Response, *, elapsed_ms: float) -> ScrapeResponse:
        try:
            payload = response.json()
        except ValueError as exc:
            logger.warning("olostep_scrape_invalid_json status=%s", response.status_code)
            raise OlostepAPIError(
                "Olostep returned a non-JSON response.",
                status_code=response.status_code,
            ) from exc
        try:
            parsed = ScrapeResponse.model_validate(payload)
        except ValidationError as exc:
            logger.warning(
                "olostep_scrape_unexpected_shape status=%s errors=%s",
                response.status_code,
                exc.error_count(),
            )
            raise OlostepAPIError(
                "Olostep returned an unexpected response shape.",
                status_code=response.status_code,
            ) from exc
        logger.info(
            "olostep_scrape_succeeded scrape_id=%s elapsed_ms=%.0f "
            "credits_consumed=%s has_markdown=%s has_html=%s has_text=%s",
            parsed.id,
            elapsed_ms,
            parsed.credits_consumed,
            parsed.result.markdown_content is not None,
            parsed.result.html_content is not None,
            parsed.result.text_content is not None,
        )
        return parsed

    def _build_error(self, response: httpx.Response, *, elapsed_ms: float) -> OlostepError:
        upstream: OlostepErrorResponse | None = None
        try:
            upstream = OlostepErrorResponse.model_validate(response.json())
        except (ValueError, ValidationError):
            upstream = None
        detail = upstream.error if upstream else None
        code = (detail.code if detail else None) or (upstream.code if upstream else None)
        upstream_message = (
            (detail.message if detail else None)
            or (upstream.detail if upstream else None)
            or (upstream.title if upstream else None)
        )
        logger.warning(
            "olostep_scrape_failed status=%s code=%s elapsed_ms=%.0f",
            response.status_code,
            code,
            elapsed_ms,
        )

        status = response.status_code
        if status in {401, 402}:
            return OlostepAuthenticationError(
                "Olostep authentication failed. Check that OLOSTEP_API_KEY is "
                "valid and has available credits.",
                status_code=status,
                code=code,
            )
        if status == 400:
            return OlostepBadRequestError(
                _safe_message(upstream_message, "Olostep rejected the scrape URL."),
                status_code=status,
                code=code,
            )
        if status == 504:
            return OlostepTimeoutError(
                _safe_message(
                    upstream_message,
                    "Olostep scrape timed out. The target page may be slow, "
                    "bot-protected, or temporarily unavailable.",
                ),
                status_code=status,
                code=code,
            )
        return OlostepAPIError(
            _safe_message(upstream_message, "Olostep API request failed."),
            status_code=status,
            code=code,
        )
