"""Google Gemini provider — REST (stdlib only, no google-genai SDK needed).

Endpoint: POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent
Auth: API key as ``?key=`` query param (key is never logged).
Env: GEMINI_API_KEY (preferred) or GOOGLE_API_KEY.
Default model: gemini-2.5-pro. Override with GEMINI_MODEL.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

from .base import MissingCredentialError, env_first
from .openai_compatible import ProviderError


class GeminiProvider:
    def __init__(self, model: str | None = None) -> None:
        self._model = model or env_first("GEMINI_MODEL") or "gemini-2.5-pro"
        self._api_key = env_first("GEMINI_API_KEY", "GOOGLE_API_KEY")

    @property
    def name(self) -> str:
        return "gemini"

    @property
    def provider_name(self) -> str:
        return "Google Gemini"

    @property
    def model(self) -> str:
        return self._model

    def required_env_vars(self) -> list[str]:
        return ["GEMINI_API_KEY", "GOOGLE_API_KEY"]

    def check_config(self) -> None:
        if not self._api_key:
            raise MissingCredentialError(self.provider_name, self.required_env_vars())

    def complete(self, prompt: str, system: str = "", max_tokens: int = 8192) -> str:
        self.check_config()
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{urllib.parse.quote(self._model, safe='')}:generateContent"
            f"?key={urllib.parse.quote(self._api_key or '')}"
        )
        contents: list[dict] = []
        if system:
            contents.append({"role": "user", "parts": [{"text": system}]})
            contents.append({"role": "model", "parts": [{"text": "Understood."}]})
        contents.append({"role": "user", "parts": [{"text": prompt}]})
        body = json.dumps(
            {
                "contents": contents,
                "generationConfig": {
                    "maxOutputTokens": max_tokens,
                    "temperature": 0.2,
                },
            }
        ).encode()
        req = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                payload = json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:500]
            raise ProviderError(f"Gemini HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ProviderError(f"Gemini network error: {exc}") from exc
        try:
            parts = payload["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts)
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                f"Gemini: unexpected response shape: {json.dumps(payload)[:500]}"
            ) from exc
