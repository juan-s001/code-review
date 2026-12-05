"""Provider package — one thin adapter per model, one shared contract."""

from .base import MissingCredentialError, Provider
from .claude import ClaudeProvider
from .ergo import ErgoProvider
from .gemini import GeminiProvider
from .openai_compatible import (
    ProviderError,
    generic_provider,
    kimi_provider,
    muse_provider,
)

__all__ = [
    "ClaudeProvider",
    "ErgoProvider",
    "GeminiProvider",
    "MissingCredentialError",
    "Provider",
    "ProviderError",
    "generic_provider",
    "kimi_provider",
    "muse_provider",
]
