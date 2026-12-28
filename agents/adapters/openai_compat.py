"""OpenAI-compatible HTTP API adapter (OpenAI, OpenRouter, Groq, vLLM, Ollama, etc.)."""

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


class OpenAICompatibleAdapter:
    """Bounded tool-use adapter targeting any ``/v1/chat/completions`` endpoint."""

    def __init__(
        self,
        *,
        model: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        max_turns: int = 16,
        timeout_seconds: int = 120,
    ) -> None:
        self.model = model or os.environ.get("AESR_MODEL", "")
        self.base_url = (
            base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        ).rstrip("/")
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.max_turns = max_turns
        self.timeout_seconds = timeout_seconds

    def _chat(self, messages: list[dict[str, str]]) -> tuple[str, int, int]:
        if not self.model:
            raise RuntimeError("Missing model id (pass --model or set AESR_MODEL).")
        url = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json", "User-Agent": "AESR-Bench/1.0"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        body = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "temperature": 0,
            }
        ).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        data: dict[str, Any] = urlopen_json_with_retry(req, timeout_seconds=self.timeout_seconds)
        content = str(data["choices"][0]["message"]["content"])
        usage = data.get("usage", {})
        return content, int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))

    def run(self, context: AgentContext) -> AgentRunOutput:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_initial_user_prompt(context)},
        ]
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
