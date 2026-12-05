"""OpenAI-compatible chat-completions provider (stdlib only).

One adapter covers Muse, Kimi (Moonshot), and any future
OpenAI-compatible model. The only things that differ are base URL,
API key env var, and model id — all passed in, never hardcoded here.

Endpoint: POST {base_url}/chat/completions
Body: {"model": ..., "messages": [{"role": "system"...}, {"role": "user"...}],
       "max_tokens": ..., "temperature": 0.2}
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from .base import MissingCredentialError, env_first


class ProviderError(RuntimeError):
    """Non-credential failure from a provider's HTTP API."""


class OpenAICompatibleProvider:
    """Generic OpenAI-compatible provider. Config-driven, no SDK."""

    def __init__(
        self,
        *,
        name: str,
        provider_name: str,
        model: str,
        base_url: str,
        api_key_env: str,
        api_key: str | None = None,
    ) -> None:
        self._name = name
        self._provider_name = provider_name
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._api_key_env = api_key_env
        self._api_key = api_key if api_key is not None else env_first(api_key_env)

    @property
    def name(self) -> str:
        return self._name

    @property
    def provider_name(self) -> str:
        return self._provider_name

    @property
    def model(self) -> str:
        return self._model

    @property
    def base_url(self) -> str:
        return self._base_url

    def required_env_vars(self) -> list[str]:
        return [self._api_key_env]

    def check_config(self) -> None:
        if not self._api_key:
            raise MissingCredentialError(self._provider_name, [self._api_key_env])

    def complete(self, prompt: str, system: str = "", max_tokens: int = 8192) -> str:
        self.check_config()
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        body = json.dumps(
            {
                "model": self._model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": 0.2,  # low: reviews should be deterministic
            }
        ).encode()
        req = urllib.request.Request(
            f"{self._base_url}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                payload = json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:500]
            raise ProviderError(
                f"{self._provider_name} HTTP {exc.code}: {detail}"
            ) from exc
        except urllib.error.URLError as exc:
            raise ProviderError(f"{self._provider_name} network error: {exc}") from exc
        try:
            return payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                f"{self._provider_name}: unexpected response shape: "
                f"{json.dumps(payload)[:500]}"
            ) from exc


def muse_provider(model: str | None = None, base_url: str | None = None) -> OpenAICompatibleProvider:
    """Muse (Muse Spark) via its OpenAI-compatible endpoint.

    Default base URL is a placeholder — set MUSE_BASE_URL to the real
    endpoint for your Muse deployment. Model default: ``muse-spark``.
    """
    return OpenAICompatibleProvider(
        name="muse",
        provider_name="Muse",
        model=model or env_first("MUSE_MODEL") or "muse-spark",
        base_url=base_url or env_first("MUSE_BASE_URL") or "https://api.muse.ai/v1",
        api_key_env="MUSE_API_KEY",
    )


def kimi_provider(model: str | None = None) -> OpenAICompatibleProvider:
    """Kimi (Moonshot AI) — OpenAI-compatible, model default ``kimi-k2``."""
    return OpenAICompatibleProvider(
        name="kimi",
        provider_name="Kimi (Moonshot)",
        model=model or env_first("MOONSHOT_MODEL") or "kimi-k2",
        base_url=env_first("MOONSHOT_BASE_URL") or "https://api.moonshot.ai/v1",
        api_key_env="MOONSHOT_API_KEY",
    )


def generic_provider(
    *, name: str = "generic", model: str | None = None, base_url: str | None = None
) -> OpenAICompatibleProvider:
    """Any other OpenAI-compatible model, config/env only, no code change.

    Env: OPENAI_COMPATIBLE_BASE_URL, OPENAI_COMPATIBLE_API_KEY,
    OPENAI_COMPATIBLE_MODEL.
    """
    return OpenAICompatibleProvider(
        name=name,
        provider_name="OpenAI-compatible (generic)",
        model=model or env_first("OPENAI_COMPATIBLE_MODEL") or "gpt-4o",
        base_url=base_url or env_first("OPENAI_COMPATIBLE_BASE_URL") or "https://api.openai.com/v1",
        api_key_env="OPENAI_COMPATIBLE_API_KEY",
    )
