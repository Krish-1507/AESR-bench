"""Anthropic Messages API adapter (reads ANTHROPIC_API_KEY from env)."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

from agents.adapters.common import (
    SYSTEM_PROMPT,
    build_initial_user_prompt,
    execute_tool_action,
    extract_json_action,
    finalize_with_metrics,
)
from runner.execution_runner import AgentContext, AgentRunOutput


class AnthropicAdapter:
    """Bounded tool-use adapter targeting Anthropic's ``/v1/messages`` API."""

    def __init__(
        self,
        *,
        model: str | None = None,
        api_key: str | None = None,
        max_turns: int = 16,
        timeout_seconds: int = 120,
    ) -> None:
        self.model = model or os.environ.get("AESR_MODEL", "claude-sonnet-4-20250514")
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        self.max_turns = max_turns
        self.timeout_seconds = timeout_seconds

    def _chat(self, messages: list[dict[str, str]]) -> tuple[str, int, int]:
        if not self.api_key:
            raise RuntimeError("Missing ANTHROPIC_API_KEY environment variable.")
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "AESR-Bench/1.0",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }
        body = json.dumps(
            {
                "model": self.model,
                "max_tokens": 4096,
                "system": SYSTEM_PROMPT,
                "messages": messages,
                "temperature": 0,
            }
        ).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
            data: dict[str, Any] = json.loads(resp.read().decode("utf-8"))
        text_blocks = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
        usage = data.get("usage", {})
        return (
            "\n".join(text_blocks),
            int(usage.get("input_tokens", 0)),
            int(usage.get("output_tokens", 0)),
        )

    def run(self, context: AgentContext) -> AgentRunOutput:
        messages = [{"role": "user", "content": build_initial_user_prompt(context)}]
        turns = 0
        tool_calls = 0
        in_tok = 0
        out_tok = 0
        for _ in range(self.max_turns):
            turns += 1
            raw, p_tok, c_tok = self._chat(messages)
            in_tok += p_tok
            out_tok += c_tok
            messages.append({"role": "assistant", "content": raw})
            try:
                action = extract_json_action(raw)
            except (ValueError, json.JSONDecodeError) as exc:
                messages.append({"role": "user", "content": f"ERROR: invalid JSON action: {exc}"})
                continue
            tool_calls += 1
            done, observation, final_out = execute_tool_action(context, action)
            if done:
                return finalize_with_metrics(
                    final_out,
                    turns=turns,
                    tool_calls=tool_calls,
                    input_tokens=in_tok,
                    output_tokens=out_tok,
                )
            messages.append({"role": "user", "content": observation})
        return finalize_with_metrics(
            None,
            turns=turns,
            tool_calls=tool_calls,
            input_tokens=in_tok,
            output_tokens=out_tok,
        )
