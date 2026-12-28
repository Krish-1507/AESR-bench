"""Google Gemini REST API adapter (reads GEMINI_API_KEY from env)."""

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
    urlopen_json_with_retry,
)
from runner.execution_runner import AgentContext, AgentRunOutput


class GeminiAdapter:
    """Bounded tool-use adapter targeting Gemini's ``generateContent`` endpoint."""

    def __init__(
        self,
        *,
        model: str | None = None,
        api_key: str | None = None,
        max_turns: int = 16,
        timeout_seconds: int = 120,
    ) -> None:
        self.model = model or os.environ.get("AESR_MODEL", "gemini-2.5-pro")
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self.max_turns = max_turns
        self.timeout_seconds = timeout_seconds

    def _chat(self, contents: list[dict[str, Any]]) -> tuple[str, int, int]:
        if not self.api_key:
            raise RuntimeError("Missing GEMINI_API_KEY environment variable.")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        body = json.dumps(
            {
                "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": contents,
                "generationConfig": {"temperature": 0},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "AESR-Bench/1.0"},
            method="POST",
        )
        data: dict[str, Any] = urlopen_json_with_retry(req, timeout_seconds=self.timeout_seconds)
        parts = data["candidates"][0]["content"]["parts"]
        text = "\n".join(str(p.get("text", "")) for p in parts if "text" in p)
        usage = data.get("usageMetadata", {})
        return (
            text,
            int(usage.get("promptTokenCount", 0)),
            int(usage.get("candidatesTokenCount", 0)),
        )

    def run(self, context: AgentContext) -> AgentRunOutput:
        contents: list[dict[str, Any]] = [
            {"role": "user", "parts": [{"text": build_initial_user_prompt(context)}]}
        ]
        turns = 0
        tool_calls = 0
        in_tok = 0
        out_tok = 0
        for _ in range(self.max_turns):
            turns += 1
            raw, p_tok, c_tok = self._chat(contents)
            in_tok += p_tok
            out_tok += c_tok
            contents.append({"role": "model", "parts": [{"text": raw}]})
            try:
                action = extract_json_action(raw)
            except (ValueError, json.JSONDecodeError) as exc:
                contents.append(
                    {"role": "user", "parts": [{"text": f"ERROR: invalid JSON action: {exc}"}]}
                )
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
            contents.append({"role": "user", "parts": [{"text": observation}]})
        return finalize_with_metrics(
            None,
            turns=turns,
            tool_calls=tool_calls,
            input_tokens=in_tok,
            output_tokens=out_tok,
        )
