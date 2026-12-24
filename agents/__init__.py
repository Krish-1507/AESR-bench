"""AESR pluggable agent adapters (zero hardcoded credentials)."""

from __future__ import annotations

from agents.adapters.anthropic_adapter import AnthropicAdapter
from agents.adapters.cli_adapter import CliSubprocessAdapter
from agents.adapters.gemini_adapter import GeminiAdapter
from agents.adapters.noop_adapter import NoOpAdapter
from agents.adapters.openai_compat import OpenAICompatibleAdapter

__all__ = [
    "AnthropicAdapter",
    "CliSubprocessAdapter",
    "GeminiAdapter",
    "NoOpAdapter",
    "OpenAICompatibleAdapter",
]
