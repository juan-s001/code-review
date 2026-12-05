"""Anthropic Claude provider — Messages API (stdlib only).

Endpoint: POST https://api.anthropic.com/v1/messages
Auth: x-api-key header. Env: ANTHROPIC_API_KEY.
Default model: claude-sonnet-4-5 — chosen over Opus as the default
because it is the thorough-but-cheaper review workhorse; set
ANTHROPIC_MODEL=claude-opus-4-5 for the strongest (priciest) pass.
API version header: anthropic-version 2023-06-01.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from .base import MissingCredentialError, env_first
from .openai_compatible import ProviderError


class ClaudeProvider:
    def __init__(self, model: str | None = None) -> None:
        self._model = model or env_first("ANTHROPIC_MODEL") or "claude-sonnet-4-5"
        self._api_key = env_first("ANTHROPIC_API_KEY")

    @property
    def name(self) -> str:
        return "claude"

    @property
    def provider_name(self) -> str:
        return "Anthropic Claude"

    @property
    def model(self) -> str:
        return self._model

    def required_env_vars(self) -> list[str]:
        return ["ANTHROPIC_API_KEY"]

    def check_config(self) -> None:
        if not self._api_key:
            raise MissingCredentialError(self.provider_name, self.required_env_vars())

    def complete(self, prompt: str, system: str = "", max_tokens: int = 8192) -> str:
        self.check_config()
        body = json.dumps(
            {
                "model": self._model,
                "max_tokens": max_tokens,
                "temperature": 0.2,
                "system": system,
                "messages": [{"role": "user", "content": prompt}],
            }
        ).encode()
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=body,
            headers={
                "Content-Type": "application/json",
                "x-api-key": self._api_key or "",
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                payload = json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:500]
            raise ProviderError(f"Claude HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ProviderError(f"Claude network error: {exc}") from exc
        try:
            blocks = payload["content"]
            return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        except (KeyError, TypeError) as exc:
            raise ProviderError(
                f"Claude: unexpected response shape: {json.dumps(payload)[:500]}"
            ) from exc
