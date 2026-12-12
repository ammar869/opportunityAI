"""Centralized, server-side configuration for the Olostep integration.

Credentials are read exclusively from environment variables (optionally via a
local, git-ignored ``.env`` file). The API key is stored as a
:class:`pydantic.SecretStr` so it can never leak through ``repr()`` output,
logs, or error messages.
"""

from functools import lru_cache

from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_API_KEYS = frozenset(
    {
        "",
        "your-api-key-here",
        "your_olostep_api_key",
        "replace-with-your-olostep-api-key",
        "replace-with-your-supabase-anon-key",
        "replace-with-your-supabase-service-role-key",
        "replace-with-your-openai-api-key",
        "replace-with-your-groq-api-key",
        "your-openai-api-key",
        "your-groq-api-key",
        "changeme",
        "<your-api-key>",
    }
)

#: Default extraction endpoints/models per detected LLM provider. Groq keys
#: start with ``gsk_``; OpenRouter keys start with ``sk-or-`` and are also
#: accepted via ``GROQ_API_KEY`` (both expose an OpenAI-compatible API, so the
#: ``openai`` SDK can drive either with a custom ``base_url``).
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENAI_BASE_URL = "https://api.openai.com/v1"
GROQ_DEFAULT_MODEL = "llama-3.3-70b-versatile"
# Free-tier OpenRouter keys cannot call paid models, so the default is a
# :free model verified live to support JSON extraction. Override with
# GROQ_MODEL when a funded key/model is available.
OPENROUTER_DEFAULT_MODEL = "nvidia/nemotron-3.5-super-vl:free"
OPENAI_DEFAULT_MODEL = "gpt-4o-mini"


class ConfigurationError(RuntimeError):
    """Raised when required server configuration (e.g. the API key) is missing."""


class Settings(BaseSettings):
    """Application settings loaded from the environment / ``.env`` file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,
    )

    olostep_api_key: SecretStr | None = Field(default=None)
    olostep_base_url: str = "https://api.olostep.com/v1"
    olostep_connect_timeout_seconds: float = Field(default=10.0, gt=0)
    olostep_read_timeout_seconds: float = Field(default=90.0, gt=0)

    # Supabase (server-side only; service-role preferred when provided).
    # NOTE: Supabase Auth (login/signup) is deferred — see IMPLEMENTATION_PLAN.md.
    supabase_url: str | None = Field(default=None)
    supabase_anon_key: SecretStr | None = Field(default=None)
    supabase_service_role_key: SecretStr | None = Field(default=None)

    # LLM extraction (Phase 3): Groq is the primary provider, reached through
    # its OpenAI-compatible API. ``GROQ_API_KEY``/``LLM_API_KEY`` may hold a
    # Groq key (``gsk_...``) or an OpenRouter key (``sk-or-v1-...``); the
    # endpoint is auto-detected from the key prefix unless explicitly set.
    groq_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("GROQ_API_KEY", "LLM_API_KEY")
    )
    groq_base_url: str | None = Field(
        default=None, validation_alias=AliasChoices("GROQ_BASE_URL", "LLM_BASE_URL")
    )
    groq_model: str | None = Field(
        default=None, validation_alias=AliasChoices("GROQ_MODEL", "LLM_MODEL")
    )

    # Legacy OpenAI settings (deprecated; still honoured when no Groq/OpenRouter
    # key is configured so older ``.env`` files keep working).
    openai_api_key: SecretStr | None = Field(default=None)
    openai_model: str | None = Field(default=None)

    cors_allow_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"
    )

    @field_validator("olostep_base_url", mode="after")
    @classmethod
    def _normalize_base_url(cls, value: str) -> str:
        normalized = value.strip().rstrip("/")
        if not normalized.startswith(("https://", "http://")):
            raise ValueError("OLOSTEP_BASE_URL must start with https:// or http://")
        return normalized

    @field_validator("supabase_url", mode="after")
    @classmethod
    def _normalize_supabase_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().rstrip("/")
        if not normalized or normalized.lower() in _PLACEHOLDER_API_KEYS:
            return None
        if not normalized.startswith(("https://", "http://")):
            raise ValueError("SUPABASE_URL must start with https:// or http://")
        return normalized

    @field_validator("groq_base_url", mode="after")
    @classmethod
    def _normalize_groq_base_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().rstrip("/")
        if not normalized:
            return None
        if not normalized.startswith(("https://", "http://")):
            raise ValueError("GROQ_BASE_URL must start with https:// or http://")
        return normalized

    @field_validator("groq_model", "openai_model", mode="after")
    @classmethod
    def _normalize_llm_model(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]

    @property
    def api_key_configured(self) -> bool:
        """Return True when a real (non-placeholder) API key is configured."""
        return self._raw_api_key() is not None

    def require_api_key(self) -> str:
        """Return the configured API key or raise a clear ConfigurationError.

        The returned value must only be used server-side (e.g. to build the
        ``Authorization`` header) and must never be logged or returned to
        clients.
        """
        api_key = self._raw_api_key()
        if api_key is None:
            raise ConfigurationError(
                "OLOSTEP_API_KEY is not configured. Copy .env.example to .env "
                "and set OLOSTEP_API_KEY to your Olostep API key."
            )
        return api_key

    @property
    def supabase_configured(self) -> bool:
        """Return True when Supabase URL and a usable API key are configured."""
        return self.supabase_url is not None and self._raw_supabase_key() is not None

    @property
    def llm_provider(self) -> str:
        """Detected LLM provider: ``groq``, ``openrouter``, or ``openai``.

        A key in ``GROQ_API_KEY`` starting with ``sk-or-`` is OpenRouter;
        any other Groq-env key is treated as Groq. Legacy ``OPENAI_API_KEY``
        (with no Groq key) resolves to ``openai``. Defaults to ``groq`` when
        no key is configured.
        """
        groq_key = self._raw_secret(self.groq_api_key)
        if groq_key is not None:
            return "openrouter" if groq_key.startswith("sk-or-") else "groq"
        if self._raw_secret(self.openai_api_key) is not None:
            return "openai"
        return "groq"

    @property
    def llm_base_url(self) -> str:
        """Resolved OpenAI-compatible base URL for the detected provider."""
        if self.groq_base_url:
            return self.groq_base_url
        return {
            "groq": GROQ_BASE_URL,
            "openrouter": OPENROUTER_BASE_URL,
            "openai": OPENAI_BASE_URL,
        }[self.llm_provider]

    @property
    def llm_model(self) -> str:
        """Resolved extraction model (explicit setting wins over the default)."""
        explicit = self.groq_model or self.openai_model
        if explicit:
            return explicit
        return {
            "groq": GROQ_DEFAULT_MODEL,
            "openrouter": OPENROUTER_DEFAULT_MODEL,
            "openai": OPENAI_DEFAULT_MODEL,
        }[self.llm_provider]

    @property
    def groq_configured(self) -> bool:
        """Return True when a Groq/OpenRouter extraction key is configured."""
        return self._raw_secret(self.groq_api_key) is not None

    @property
    def llm_configured(self) -> bool:
        """Return True when any usable extraction LLM key is configured."""
        return self._raw_llm_key() is not None

    @property
    def openai_configured(self) -> bool:
        """Deprecated alias for :attr:`llm_configured` (kept for compatibility)."""
        return self.llm_configured

    def require_groq_key(self) -> str:
        """Return the extraction LLM key or raise ConfigurationError (server-side only)."""
        api_key = self._raw_llm_key()
        if api_key is None:
            raise ConfigurationError(
                "GROQ_API_KEY is not configured. Set GROQ_API_KEY in the "
                "server-side .env to your Groq API key "
                "(console.groq.com/keys; OpenRouter sk-or-... keys also work)."
            )
        return api_key

    def require_openai_key(self) -> str:
        """Deprecated alias for :meth:`require_groq_key`."""
        return self.require_groq_key()

    def _raw_llm_key(self) -> str | None:
        return self._raw_secret(self.groq_api_key) or self._raw_secret(self.openai_api_key)

    def require_supabase_url(self) -> str:
        """Return the Supabase project URL or raise ConfigurationError."""
        if not self.supabase_url:
            raise ConfigurationError(
                "SUPABASE_URL is not configured. Set SUPABASE_URL in the "
                "server-side .env to your Supabase project URL."
            )
        return self.supabase_url

    def require_supabase_key(self) -> str:
        """Return the preferred Supabase API key (service-role if set).

        Server-side only: never log or return this value to clients.
        """
        api_key = self._raw_supabase_key()
        if api_key is None:
            raise ConfigurationError(
                "No Supabase API key is configured. Set "
                "SUPABASE_SERVICE_ROLE_KEY (preferred, server-side) or "
                "SUPABASE_ANON_KEY in the server-side .env."
            )
        return api_key

    def _raw_supabase_key(self) -> str | None:
        return self._raw_secret(self.supabase_service_role_key) or self._raw_secret(
            self.supabase_anon_key
        )

    def _raw_api_key(self) -> str | None:
        return self._raw_secret(self.olostep_api_key)

    @staticmethod
    def _raw_secret(value: SecretStr | None) -> str | None:
        if value is None:
            return None
        raw = value.get_secret_value().strip()
        if raw.lower() in _PLACEHOLDER_API_KEYS:
            return None
        return raw


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance (loaded once)."""
    return Settings()
