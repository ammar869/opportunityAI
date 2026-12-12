"""OpenAI structured extraction of opportunity facts from scraped pages.

Uses the official ``openai`` SDK's structured-outputs ``parse`` API with the
:class:`ExtractedOpportunity` Pydantic schema. The model is instructed to
extract only facts present in the page, leave unknown values null, and
quote verbatim evidence — the separate validation service then verifies
that evidence actually appears in the source content before anything is
saved. The API key is read server-side at call time and never logged.
"""

import logging
import time
from typing import Any, Self
from urllib.parse import urlparse

import httpx
from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI

from app.core.config import ConfigurationError, Settings, get_settings
from app.schemas.discovery import ExtractedOpportunity

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You extract scholarship, fellowship, and internship details from a "
    "single web page. Rules: use ONLY information present in the page "
    "content. Never invent or guess deadlines, eligibility, funding, "
    "organizations, or URLs — use null (or [] for lists) when a fact is not "
    "stated. Copy short verbatim quotes into evidence exactly as they "
    "appear on the page, including quotes supporting the title, the "
    "deadline, and eligibility requirements. Dates must be YYYY-MM-DD. "
    "opportunity_type must be one of scholarship, fellowship, internship, "
    "grant, other, or null."
)

_MAX_CONTENT_CHARS = 15_000


class ExtractionError(Exception):
    """Base class for extraction failures (messages are safe to log)."""

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


class ExtractionAPIError(ExtractionError):
    """The OpenAI API call failed or returned no usable structured output."""


class ExtractionService:
    """Extracts structured opportunity data from scraped page content."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: Any | None = None,
    ) -> None:
        self._settings = settings if settings is not None else get_settings()
        self._client = client

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._client is not None:
            close = getattr(self._client, "close", None)
            if close is not None:
                result = close()
                if hasattr(result, "__await__"):
                    await result
            self._client = None

    def ensure_configured(self) -> None:
        """Fail fast with ConfigurationError when OPENAI_API_KEY is missing."""
        self._settings.require_openai_key()

    def _get_client(self) -> Any:
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self._settings.require_openai_key(),
                timeout=httpx.Timeout(connect=10.0, read=180.0, write=10.0, pool=10.0),
                max_retries=0,
            )
        return self._client

    async def extract_opportunity(self, content: str, *, source_url: str) -> ExtractedOpportunity:
        """Extract opportunity facts from ``content`` fetched from ``source_url``."""
        self.ensure_configured()
        host = urlparse(source_url).hostname or ""
        logger.info("extraction_started host=%s model=%s", host, self._settings.openai_model)
        started = time.monotonic()
        try:
            completion = await self._get_client().chat.completions.parse(
                model=self._settings.openai_model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": (
                            f"Source URL: {source_url}\n\n"
                            f"Page content:\n{content[:_MAX_CONTENT_CHARS]}"
                        ),
                    },
                ],
                response_format=ExtractedOpportunity,
            )
        except (APITimeoutError, APIConnectionError) as exc:
            logger.warning(
                "extraction_failed host=%s error_type=%s elapsed_ms=%.0f",
                host,
                type(exc).__name__,
                (time.monotonic() - started) * 1000,
            )
            raise ExtractionAPIError(
                "OpenAI extraction timed out or could not be reached.",
                code="timeout_or_connection",
            ) from exc
        except APIStatusError as exc:
            logger.warning(
                "extraction_failed host=%s status=%s elapsed_ms=%.0f",
                host,
                exc.status_code,
                (time.monotonic() - started) * 1000,
            )
            raise ExtractionAPIError(
                "OpenAI extraction request failed.",
                code=str(exc.status_code),
            ) from exc
        except ConfigurationError:
            raise
        except Exception as exc:  # SDK/transport boundary: map, never leak content
            logger.warning(
                "extraction_failed host=%s error_type=%s elapsed_ms=%.0f",
                host,
                type(exc).__name__,
                (time.monotonic() - started) * 1000,
            )
            raise ExtractionAPIError(
                "OpenAI extraction failed unexpectedly.",
                code=type(exc).__name__,
            ) from exc

        parsed = completion.choices[0].message.parsed if completion.choices else None
        if parsed is None:
            raise ExtractionAPIError(
                "OpenAI returned no structured extraction.",
                code="empty_response",
            )
        logger.info(
            "extraction_succeeded host=%s elapsed_ms=%.0f has_title=%s evidence_items=%s",
            host,
            (time.monotonic() - started) * 1000,
            bool(parsed.title),
            len(parsed.evidence),
        )
        return parsed


__all__ = [
    "ConfigurationError",
    "ExtractionAPIError",
    "ExtractionError",
    "ExtractionService",
]
