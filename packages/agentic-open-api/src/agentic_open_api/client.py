"""Provider-configurable clients using the OpenAI-compatible Chat Completions API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import dotenv_values, find_dotenv
from openai import AsyncOpenAI, OpenAI
from openai.types.chat import ChatCompletion

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_GEMINI_MODEL = "gemini-4-hydrogen"


class AgenticConfigurationError(ValueError):
    """Raised when provider credentials or settings are missing."""


def _settings(
    *,
    api_key: str | None,
    base_url: str | None,
    model: str | None,
    provider: str | None,
) -> tuple[str, str | None, str]:
    # Jupyter kernels and other Python processes do not automatically load the
    # repository's .env file. Keep existing process variables authoritative.
    dotenv_path = find_dotenv(usecwd=True)
    if not dotenv_path:
        dotenv_path = next(
            (
                str(parent / ".env")
                for parent in Path(__file__).resolve().parents
                if (parent / ".env").is_file()
            ),
            "",
        )
    if dotenv_path:
        for name, value in dotenv_values(dotenv_path).items():
            if (
                name.startswith("AGENTIC_")
                and value
                and not os.environ.get(name, "").strip()
            ):
                os.environ[name] = value

    key = api_key or os.environ.get("AGENTIC_API_KEY", "").strip()
    if not key:
        raise AgenticConfigurationError(
            "Set AGENTIC_API_KEY in the environment or pass api_key to the client"
        )

    selected_provider = (provider or os.environ.get("AGENTIC_PROVIDER", "gemini")).strip().lower()
    configured_url = base_url or os.environ.get("AGENTIC_BASE_URL", "").strip() or None
    if configured_url is None:
        if selected_provider == "gemini":
            configured_url = GEMINI_BASE_URL
        elif selected_provider in {"openai", "openai-compatible", "openai_compatible"}:
            configured_url = None
        else:
            raise AgenticConfigurationError(
                "Set AGENTIC_BASE_URL for providers other than gemini or openai"
            )

    default_model = DEFAULT_GEMINI_MODEL if selected_provider == "gemini" else ""
    configured_model = model or os.environ.get("AGENTIC_MODEL", "").strip() or default_model
    if not configured_model:
        raise AgenticConfigurationError(
            "Set AGENTIC_MODEL in the environment or pass model to the client"
        )
    return key, configured_url, configured_model


class AgenticClient:
    """Synchronous, configurable client for OpenAI-compatible chat providers.

    Gemini is the default provider. Set AGENTIC_BASE_URL, AGENTIC_API_KEY, and
    AGENTIC_MODEL to point the client at another compatible provider.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        provider: str | None = None,
        client: OpenAI | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        key, endpoint, self.model = _settings(
            api_key=api_key,
            base_url=base_url,
            model=model,
            provider=provider,
        )
        client_options: dict[str, Any] = {"api_key": key}
        if endpoint is not None:
            client_options["base_url"] = endpoint
        if timeout is not None:
            client_options["timeout"] = timeout
        if max_retries is not None:
            client_options["max_retries"] = max_retries
        self._client = client if client is not None else OpenAI(**client_options)

    @classmethod
    def from_env(cls) -> "AgenticClient":
        """Create a client using AGENTIC_PROVIDER, AGENTIC_API_KEY, etc."""
        return cls()

    def complete(self, messages: Any, **options: Any) -> ChatCompletion:
        """Send OpenAI-format messages and return the full chat completion."""
        return self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            **options,
        )

    def ask(
        self,
        prompt: str,
        *,
        instructions: str | None = None,
        **options: Any,
    ) -> str:
        """Send a text prompt and return the assistant's text content."""
        messages: list[dict[str, str]] = []
        if instructions:
            messages.append({"role": "system", "content": instructions})
        messages.append({"role": "user", "content": prompt})
        completion = self.complete(messages, **options)
        return completion.choices[0].message.content or ""

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def __enter__(self) -> "AgenticClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class AsyncAgenticClient:
    """Asynchronous client for OpenAI-compatible chat providers."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        provider: str | None = None,
        client: AsyncOpenAI | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        key, endpoint, self.model = _settings(
            api_key=api_key,
            base_url=base_url,
            model=model,
            provider=provider,
        )
        client_options: dict[str, Any] = {"api_key": key}
        if endpoint is not None:
            client_options["base_url"] = endpoint
        if timeout is not None:
            client_options["timeout"] = timeout
        if max_retries is not None:
            client_options["max_retries"] = max_retries
        self._client = client if client is not None else AsyncOpenAI(**client_options)

    @classmethod
    def from_env(cls) -> "AsyncAgenticClient":
        """Create a client using AGENTIC_PROVIDER, AGENTIC_API_KEY, etc."""
        return cls()

    async def complete(self, messages: Any, **options: Any) -> ChatCompletion:
        """Send OpenAI-format messages and return the full chat completion."""
        return await self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            **options,
        )

    async def ask(
        self,
        prompt: str,
        *,
        instructions: str | None = None,
        **options: Any,
    ) -> str:
        """Send a text prompt and return the assistant's text content."""
        messages: list[dict[str, str]] = []
        if instructions:
            messages.append({"role": "system", "content": instructions})
        messages.append({"role": "user", "content": prompt})
        completion = await self.complete(messages, **options)
        return completion.choices[0].message.content or ""

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.close()

    async def __aenter__(self) -> "AsyncAgenticClient":
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()


# Retain the names from the initial package draft while callers migrate.
AgenticOpenAI = AgenticClient
AsyncAgenticOpenAI = AsyncAgenticClient
AgenticOpenAIConfigurationError = AgenticConfigurationError
