"""Groq structured extraction of opportunity facts from scraped pages.

Uses the ``openai`` SDK against Groq's OpenAI-compatible API
(``https://api.groq.com/openai/v1``) — or OpenRouter / legacy OpenAI when
the configured key belongs to one of those providers (see
``app.core.config.Settings.llm_provider``). The model is instructed to
extract only facts present in the page, leave unknown values null, and
quote verbatim evidence — the separate validation service then verifies
that evidence actually appears in the source content before anything is
saved. The API key is read server-side at call time and never logged.

Primary path is the SDK's structured-outputs ``parse`` API with the
:class:`ExtractedOpportunity` Pydantic schema. Providers/models that do
not support structured outputs fall back to JSON-object mode plus local
Pydantic validation, so the same code works across Groq, OpenRouter,
and OpenAI models.
"""

import json
import logging
import time
from typing import Any, Self
from urllib.parse import urlparse

from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI
from pydantic import ValidationError

from app.core.config import ConfigurationError, Settings, get_settings
from app.schemas.discovery import ExtractedOpportunity

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You extract scholarship, fellowship, and internship details from a "
    "single web page. Rules: use ONLY information present in the page "
    "content. Never invent or guess deadlines, eligibility, funding, "
    "organizations, or URLs — use null (or [] for lists) when a fact is not "
    "stated. Copy short verbatim quotes into evidence exactly as they "
    "appear on the page, character for character — do not paraphrase, "
    "reword, or fix punctuation — including quotes supporting the title, the "
    "deadline, and eligibility requirements. Dates must be YYYY-MM-DD. "
    "opportunity_type must be one of scholarship, fellowship, internship, "
    "grant, other, or null."
)

_MAX_CONTENT_CHARS = 60_000

#: Keywords marking scholarship-relevant sections when a long page must be
#: windowed down to the extraction budget.
_CONTENT_KEYWORDS = (
    "scholarship",
    "fellowship",
    "deadline",
    "eligibility",
    "eligible",
    "funding",
    "stipend",
    "tuition",
    "apply",
    "application",
    "grant",
)


def select_content_for_extraction(content: str, max_chars: int = _MAX_CONTENT_CHARS) -> str:
    """Fit page content into the extraction budget without losing the facts.

    Short pages pass through untouched. Long pages (common for official
    program sites such as DAAD) keep the opening chunk plus the chunks
    richest in scholarship/funding/deadline keywords, reassembled in
    original order — so the model actually sees the details it must quote
    verbatim instead of only the page header/navigation.
    """
    if len(content) <= max_chars:
        return content
    chunk_size = 4_000
    chunks = [content[i : i + chunk_size] for i in range(0, len(content), chunk_size)]

    def score(chunk: str) -> int:
        lowered = chunk.lower()
        return sum(lowered.count(keyword) for keyword in _CONTENT_KEYWORDS)

    # Always keep the first chunk (title/navigation context), then fill the
    # remaining budget with the highest-scoring chunks.
    selected = {0}
    budget = max_chars
    used = len(chunks[0]) if chunks else 0
    ranked = sorted(range(len(chunks)), key=lambda i: (-score(chunks[i]), i))
    for index in ranked:
        if index in selected:
            continue
        size = len(chunks[index]) + len("\n...\n")
        if used + size > budget:
            continue
        selected.add(index)
        used += size
    joined = "\n...\n".join(chunks[i] for i in sorted(selected))
    return joined[:max_chars]


#: Substrings (lowercase) marking a structured-outputs capability failure,
#: which is safe to retry in JSON-object mode.
_STRUCTURED_OUTPUT_HINTS = (
    "response_format",
    "json_schema",
    "structured output",
    "structured_output",
    "does not support",
    "not supported",
)


def _is_structured_output_unsupported(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    message = str(exc).lower()
    hinted = any(hint in message for hint in _STRUCTURED_OUTPUT_HINTS)
    if hinted and (status in (None, 400, 404, 422) or "structured" in message):
        return True
    return status == 400 and "json" in message


class ExtractionError(Exception):
    """Base class for extraction failures (messages are safe to log)."""

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


class ExtractionAPIError(ExtractionError):
    """The LLM API call failed or returned no usable structured output."""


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
        """Fail fast with ConfigurationError when GROQ_API_KEY is missing."""
        self._settings.require_groq_key()

    def _get_client(self) -> Any:
        if self._client is None:
            # NOTE: pass a plain float timeout. The openai SDK 3.x bundles
            # httpx2 internally and rejects httpx.Timeout instances.
            self._client = AsyncOpenAI(
                api_key=self._settings.require_groq_key(),
                base_url=self._settings.llm_base_url,
                timeout=180.0,
                max_retries=0,
            )
        return self._client

    def _messages(self, content: str, source_url: str, *, json_mode: bool) -> list[dict[str, str]]:
        user_content = (
            f"Source URL: {source_url}\n\nPage content:\n{select_content_for_extraction(content)}"
        )
        if json_mode:
            schema = json.dumps(ExtractedOpportunity.model_json_schema())
            user_content += (
                "\n\nRespond with ONE JSON object matching this JSON schema "
                f"exactly (null for unknown scalars, [] for unknown lists):\n{schema}"
            )
        return [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

    async def _extract_via_json_mode(self, content: str, source_url: str) -> ExtractedOpportunity:
        """Fallback for providers/models without structured-outputs support."""
        completion = await self._get_client().chat.completions.create(
            model=self._settings.llm_model,
            messages=self._messages(content, source_url, json_mode=True),
            response_format={"type": "json_object"},
        )
        raw = ""
        if completion.choices:
            message = completion.choices[0].message
            raw = getattr(message, "content", None) or ""
        if not raw.strip():
            raise ExtractionAPIError(
                "Groq returned no structured extraction.",
                code="empty_response",
            )
        try:
            return ExtractedOpportunity.model_validate_json(raw)
        except ValidationError as exc:
            raise ExtractionAPIError(
                "Groq returned extraction that failed schema validation.",
                code="invalid_json",
            ) from exc

    async def extract_opportunity(self, content: str, *, source_url: str) -> ExtractedOpportunity:
        """Extract opportunity facts from ``content`` fetched from ``source_url``."""
        self.ensure_configured()
        host = urlparse(source_url).hostname or ""
        provider = self._settings.llm_provider
        model = self._settings.llm_model
        logger.info(
            "extraction_started host=%s provider=%s model=%s",
            host,
            provider,
            model,
        )
        started = time.monotonic()
        try:
            completion = await self._get_client().chat.completions.parse(
                model=model,
                messages=self._messages(content, source_url, json_mode=False),
                response_format=ExtractedOpportunity,
            )
        except (APITimeoutError, APIConnectionError) as exc:
            logger.warning(
                "extraction_failed host=%s provider=%s error_type=%s elapsed_ms=%.0f",
                host,
                provider,
                type(exc).__name__,
                (time.monotonic() - started) * 1000,
            )
            raise ExtractionAPIError(
                "Groq extraction timed out or could not be reached.",
                code="timeout_or_connection",
            ) from exc
        except APIStatusError as exc:
            if _is_structured_output_unsupported(exc):
                logger.info(
                    "extraction_structured_unsupported host=%s provider=%s model=%s "
                    "falling_back_to_json_mode",
                    host,
                    provider,
                    model,
                )
                return await self._extract_with_fallback(content, source_url, host, started)
            logger.warning(
                "extraction_failed host=%s provider=%s status=%s elapsed_ms=%.0f",
                host,
                provider,
                exc.status_code,
                (time.monotonic() - started) * 1000,
            )
            raise ExtractionAPIError(
                "Groq extraction request failed.",
                code=str(exc.status_code),
            ) from exc
        except ConfigurationError:
            raise
        except Exception as exc:  # SDK/transport boundary: map, never leak content
            if _is_structured_output_unsupported(exc):
                logger.info(
                    "extraction_structured_unsupported host=%s provider=%s model=%s "
                    "falling_back_to_json_mode",
                    host,
                    provider,
                    model,
                )
                return await self._extract_with_fallback(content, source_url, host, started)
            logger.warning(
                "extraction_failed host=%s provider=%s error_type=%s elapsed_ms=%.0f",
                host,
                provider,
                type(exc).__name__,
                (time.monotonic() - started) * 1000,
            )
            raise ExtractionAPIError(
                "Groq extraction failed unexpectedly.",
                code=type(exc).__name__,
            ) from exc

        parsed = completion.choices[0].message.parsed if completion.choices else None
        if parsed is None:
            # Some OpenAI-compatible providers return content without populating
            # ``parsed``; retry once in JSON-object mode and validate locally.
            fallback = await self._extract_with_fallback(
                content, source_url, host, started, missing_parsed=True
            )
            return fallback
        logger.info(
            "extraction_succeeded host=%s provider=%s elapsed_ms=%.0f has_title=%s evidence_items=%s",
            host,
            provider,
            (time.monotonic() - started) * 1000,
            bool(parsed.title),
            len(parsed.evidence),
        )
        return parsed

    async def _extract_with_fallback(
        self,
        content: str,
        source_url: str,
        host: str,
        started: float,
        *,
        missing_parsed: bool = False,
    ) -> ExtractedOpportunity:
        """Run JSON-mode extraction, mapping failures to safe errors."""
        try:
            parsed = await self._extract_via_json_mode(content, source_url)
        except ExtractionError:
            raise
        except (APITimeoutError, APIConnectionError) as exc:
            logger.warning(
                "extraction_failed host=%s error_type=%s elapsed_ms=%.0f",
                host,
                type(exc).__name__,
                (time.monotonic() - started) * 1000,
            )
            raise ExtractionAPIError(
                "Groq extraction timed out or could not be reached.",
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
                "Groq extraction request failed.",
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
                "Groq extraction failed unexpectedly.",
                code=type(exc).__name__,
            ) from exc
        logger.info(
            "extraction_succeeded host=%s provider=%s mode=%s elapsed_ms=%.0f "
            "has_title=%s evidence_items=%s",
            host,
            self._settings.llm_provider,
            "json_fallback_after_empty_parse" if missing_parsed else "json_fallback",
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
