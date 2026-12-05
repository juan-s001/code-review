"""Model-agnostic provider interface.

Every model adapter implements this one small interface. The reviewer
never imports a provider-specific SDK directly — it only talks to a
``Provider``. Adding a new model means adding one thin adapter (or,
for any OpenAI-compatible API, one config entry — no code at all).

All credentials come from environment variables only. No provider
reads a key from a file, and no key is ever logged.
"""

from __future__ import annotations

import os
from typing import Protocol, runtime_checkable


class MissingCredentialError(RuntimeError):
    """Raised when the env var(s) for a provider are not set.

    Carries the exact env var name(s) so the CLI can tell the user
    what to set, instead of crashing with a traceback.
    """

    def __init__(self, provider: str, env_vars: list[str]) -> None:
        self.provider = provider
        self.env_vars = env_vars
        vars_str = " or ".join(f"${v}" for v in env_vars)
        super().__init__(
            f"{provider}: missing credential. Set {vars_str} "
            f"(see .env.example). No key is stored in this repo."
        )


@runtime_checkable
class Provider(Protocol):
    """A single chat-completion call. That's the whole contract."""

    @property
    def name(self) -> str:
        """Registry key, e.g. ``"claude"``."""
        ...

    @property
    def provider_name(self) -> str:
        """Human name, e.g. ``"Anthropic Claude"``."""
        ...

    @property
    def model(self) -> str:
        """Model id actually sent to the API."""
        ...

    def required_env_vars(self) -> list[str]:
        """Env vars this provider needs (empty if none, e.g. local)."""
        ...

    def check_config(self) -> None:
        """Raise MissingCredentialError if this provider can't run."""
        ...

    def complete(self, prompt: str, system: str = "", max_tokens: int = 8192) -> str:
        """Return the model's raw text response for ``prompt``."""
        ...


def env_first(*names: str, default: str | None = None) -> str | None:
    """First set, non-empty env var among ``names``, else ``default``."""
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return default
