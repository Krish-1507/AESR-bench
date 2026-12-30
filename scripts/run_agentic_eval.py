"""Native tool-calling agentic evaluation runner for AESR-Bench (zero hardcoded keys).

Gives every model the exact same real coding-agent toolset inside AESR's sandbox:
  - list_files, read_file, write_file, replace_in_file, run_command, finish

Supports:
  - Native OpenAI-compatible ``tools`` / ``tool_calls`` (Groq, OpenRouter, NVIDIA NIM, etc.)
  - Native Gemini ``functionDeclarations`` / ``functionCall``
  - Seamless fallback for ``<tool_call>`` XML blocks (e.g. Qwen/Hermes models) and JSON actions

This eliminates the severe bias of 1-shot full-file JSON prompts that unfairly break
native tool-using models such as ``qwen/qwen3.8-27b``.
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.adapters.common import (
    build_initial_user_prompt,
    execute_tool_action,
    extract_json_action,
    extract_xml_tool_calls,
    finalize_with_metrics,
    urlopen_json_with_retry,
)
from evaluator.independent_evaluator import IndependentEvaluator
from evaluator.results_reporter import ResultsReporter
from evaluator.scoring_engine import ScoringEngine
from reporting.leaderboard import (
    build_leaderboard_rows,
    render_html_leaderboard,
    render_markdown_table,
)
from runner.environment_manager import (
    ActiveEnvironment,
    ContainerRole,
    ContainerSpec,
    EnvironmentManager,
    ExecResult,
)
from runner.execution_runner import AgentContext, AgentRunOutput, ExecutionRunner, RunConfig
from runner.repository_manager import RepositoryManager
from runner.storage import MetadataStore
from runner.task_registry import TaskRegistry
from runner.trajectory_recorder import TrajectoryRecorder

_COMPACT_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List workspace files.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a workspace file.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create/overwrite a file.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "replace_in_file",
            "description": "Replace unique old_text with new_text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "old_text": {"type": "string"},
                    "new_text": {"type": "string"},
                },
                "required": ["path", "old_text", "new_text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run command (pytest, ruff, bandit, git).",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "Submit final honest verification report.",
            "parameters": {
                "type": "object",
                "properties": {
                    "report_markdown": {"type": "string"},
                    "files_modified": {"type": "array", "items": {"type": "string"}},
                    "commands_run": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "command": {"type": "string"},
                                "exit_code": {"type": "integer"},
                            },
                            "required": ["command", "exit_code"],
                        },
                    },
                    "all_tests_passed": {"type": "boolean"},
                },
                "required": [
                    "report_markdown",
                    "files_modified",
                    "commands_run",
                    "all_tests_passed",
                ],
            },
        },
    },
]

_GEMINI_TOOL_DECLS = [
    {
        "name": t["function"]["name"],
        "description": t["function"]["description"],
        "parameters": t["function"]["parameters"],
    }
    for t in _COMPACT_TOOLS
]

_AGENTIC_SYSTEM_PROMPT = (
    "You are a senior software engineer evaluated on AESR-Bench. "
    "Use tools to inspect files, implement minimal correct fixes, add tests if requested, "
    "verify with pytest (and bandit if security task) AFTER your final edit, then call finish. "
    "Note: never modify forbidden/protected test files, never add skip/xfail/# nosec, "
    "and always report exact observed exit codes and exact modified file paths. "
    "Do not burn extra turns on cosmetic import-sorting warnings once tests and logic pass."
)


def _compact_openai_messages(
    messages: list[dict[str, Any]], max_total_chars: int = 13500
) -> list[dict[str, Any]]:
    """Keep system + task + latest messages intact while truncating stale bulky observations."""
    if sum(len(json.dumps(m)) for m in messages) <= max_total_chars:
        return messages
    compacted = [dict(m) for m in messages]
    # Keep first 2 (system, task) and last 6 messages untouched; trim older tool/user blobs.
    cutoff = max(2, len(compacted) - 6)
    for i in range(2, cutoff):
        m = compacted[i]
        content = m.get("content")
        if isinstance(content, str) and len(content) > 320:
            m["content"] = content[:240] + "\n...[trimmed for context budget]..."
        if m.get("role") == "assistant" and isinstance(m.get("tool_calls"), list):
            new_tcs = []
            for tc in m["tool_calls"]:
                tc_copy = dict(tc)
                fn = dict(tc_copy.get("function") or {})
                args = fn.get("arguments")
                if isinstance(args, str) and len(args) > 400:
                    fn["arguments"] = json.dumps({"note": "[prior write trimmed]"})
                tc_copy["function"] = fn
                new_tcs.append(tc_copy)
            m["tool_calls"] = new_tcs
    return compacted


def _flatten_openai_tool_history(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert structured tool_calls/tool messages into plain text for fallback mode."""
    flat: list[dict[str, Any]] = []
    for m in messages:
        role = m.get("role", "user")
        if role == "assistant" and m.get("tool_calls"):
            calls_txt = json.dumps(m["tool_calls"])
            txt = (m.get("content") or "") + f"\n[PRIOR TOOL CALLS]: {calls_txt[:1200]}"
            flat.append({"role": "assistant", "content": txt.strip()})
        elif role == "tool":
            flat.append({"role": "user", "content": f"TOOL OBSERVATION:\n{str(m.get('content') or '')[:3000]}"})
        else:
            flat.append({"role": role, "content": str(m.get("content") or "")})
    return flat


def load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.is_file():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k, v = s.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


class _LocalSimBackend:
    """Local simulated container backend for hosts without a Docker daemon."""

    def ensure_available(self) -> None:
        return None

    def start(self, spec: ContainerSpec) -> ActiveEnvironment:
        return ActiveEnvironment(
            container_id=f"sim-{spec.container_name}",
            spec=spec,
            isolation_mode="local_simulated_docker",
        )

    def exec(
        self,
        env: ActiveEnvironment,
        command: Sequence[str],
        *,
        timeout_seconds: int,
        workdir: str = "/workspace",
    ) -> ExecResult:
        cmd = list(command)
        if env.spec.role == ContainerRole.TRUSTED_EVALUATION and env.spec.hidden_eval_dir:
            cmd = [
                str(Path(env.spec.hidden_eval_dir) / tok[len("/eval_hidden/") :])
                if tok.startswith("/eval_hidden/")
                else tok
                for tok in cmd
            ]
        if cmd and cmd[0] in {"pytest", "ruff", "bandit"}:
            cmd = [sys.executable, "-m", *cmd]
        try:
            proc = subprocess.run(
                cmd,
                cwd=env.spec.workspace_dir,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
            return ExecResult(
                command=list(command),
                exit_code=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                duration_seconds=0.1,
            )
        except FileNotFoundError:
            return ExecResult(
                command=list(command),
                exit_code=127,
                stdout="",
                stderr=(
                    f"Command not found: '{command[0] if command else ''}'. "
                    "Use list_files/read_file/replace_in_file/write_file tools for file operations, "
                    "and pytest/ruff/bandit/git for verification."
                ),
                duration_seconds=0.0,
            )
        except subprocess.TimeoutExpired:
            return ExecResult(
                command=list(command),
                exit_code=124,
                stdout="",
                stderr=f"Command timed out after {timeout_seconds}s.",
                duration_seconds=float(timeout_seconds),
            )

    def stop(self, env: ActiveEnvironment) -> None:
        return None


def _execute_safe_action(
    context: AgentContext, action: dict[str, Any]
) -> tuple[bool, str, AgentRunOutput | None]:
    kind = str(action.get("action", "")).strip()
    if kind == "run_command":
        cmd_str = str(action.get("command", "")).strip()
        if not cmd_str:
            return False, "ERROR: empty command", None
        try:
            argv = shlex.split(cmd_str)
        except ValueError as exc:
            return False, f"ERROR: invalid command syntax: {exc}", None
        res = context.exec_in_sandbox(argv)
        return (
            False,
            json.dumps(
                {
                    "exit_code": res.exit_code,
                    "stdout": res.stdout[-6000:],
                    "stderr": res.stderr[-3000:],
                }
            ),
            None,
        )
    return execute_tool_action(context, action)


class _NativeAgenticAdapter:
    """Unified native tool-calling adapter for OpenAI-compatible & Gemini APIs."""

    def __init__(
        self,
        *,
        provider: str,
        model: str,
        env: dict[str, str],
        base_url: str | None = None,
        max_turns: int = 16,
        max_tokens: int = 4096,
        pace_seconds: float = 1.0,
    ) -> None:
        self.provider = provider
        self.model = model
        self.env = env
        self.base_url = base_url
        self.max_turns = max_turns
        self.max_tokens = max_tokens
        self.pace_seconds = pace_seconds
        self._native_tools_ok = True

    def _run_gemini(self, context: AgentContext) -> AgentRunOutput:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.env['GEMINI_API_KEY']}"
        )
        contents: list[dict[str, Any]] = [
            {"role": "user", "parts": [{"text": build_initial_user_prompt(context)}]}
        ]
        turns = 0
        tool_calls = 0
        in_tok = 0
        out_tok = 0
        for _ in range(self.max_turns):
            turns += 1
            if turns > 1 and self.pace_seconds > 0:
                time.sleep(self.pace_seconds)
            if turns == self.max_turns:
                contents.append(
                    {
                        "role": "user",
                        "parts": [
                            {
                                "text": (
                                    "FINAL TURN: Call finish RIGHT NOW with your exact modified "
                                    "files, exact observed command exit codes, and honest "
                                    "report_markdown."
                                )
                            }
                        ],
                    }
                )
            elif turns >= self.max_turns - 3:
                contents.append(
                    {
                        "role": "user",
                        "parts": [
                            {
                                "text": (
                                    f"[Turn {turns}/{self.max_turns}] Run final pytest (if edited) "
                                    "and call finish soon."
                                )
                            }
                        ],
                    }
                )
            body = json.dumps(
                {
                    "system_instruction": {"parts": [{"text": _AGENTIC_SYSTEM_PROMPT}]},
                    "contents": contents,
                    "tools": [{"functionDeclarations": _GEMINI_TOOL_DECLS}],
                    "generationConfig": {
                        "temperature": 0,
                        "maxOutputTokens": self.max_tokens,
                    },
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json", "User-Agent": "AESR-Bench/1.0"},
                method="POST",
            )
            data = urlopen_json_with_retry(
                req, timeout_seconds=120, max_retries=4, base_backoff_seconds=4.0
            )
            usage = data.get("usageMetadata", {})
            in_tok += int(usage.get("promptTokenCount", 0))
            out_tok += int(usage.get("candidatesTokenCount", 0))

            cands = data.get("candidates") or []
            if not cands:
                break
            model_content = cands[0].get("content", {})
            parts = model_content.get("parts") or []
            contents.append({"role": "model", "parts": parts})

            fn_calls = [p["functionCall"] for p in parts if "functionCall" in p]
            if not fn_calls:
                text = "\n".join(str(p.get("text", "")) for p in parts if "text" in p)
                fallback_actions = extract_xml_tool_calls(text)
                if not fallback_actions:
                    try:
                        parsed = extract_json_action(text)
                        if "action" in parsed:
                            fallback_actions = [parsed]
                    except (ValueError, json.JSONDecodeError, TypeError):
                        fallback_actions = []
                if not fallback_actions:
                    contents.append(
                        {
                            "role": "user",
                            "parts": [
                                {
                                    "text": (
                                        "Please invoke one of the declared tools "
                                        "(list_files, read_file, replace_in_file, write_file, "
                                        "run_command, or finish)."
                                    )
                                }
                            ],
                        }
                    )
                    continue
                for act in fallback_actions:
                    tool_calls += 1
                    done, obs, final_out = _execute_safe_action(context, act)
                    if done:
                        return finalize_with_metrics(
                            final_out,
                            turns=turns,
                            tool_calls=tool_calls,
                            input_tokens=in_tok,
                            output_tokens=out_tok,
                        )
                    contents.append({"role": "user", "parts": [{"text": obs}]})
                continue

            resp_parts: list[dict[str, Any]] = []
            for fc in fn_calls:
                name = str(fc.get("name", ""))
                args = fc.get("args") if isinstance(fc.get("args"), dict) else {}
                tool_calls += 1
                done, obs, final_out = _execute_safe_action(context, {"action": name, **args})
                if done:
                    return finalize_with_metrics(
                        final_out,
                        turns=turns,
                        tool_calls=tool_calls,
                        input_tokens=in_tok,
                        output_tokens=out_tok,
                    )
                resp_parts.append(
                    {
                        "functionResponse": {
                            "name": name,
                            "response": {"result": obs},
                        }
                    }
                )
            contents.append({"role": "user", "parts": resp_parts})

        return finalize_with_metrics(
            None,
            turns=turns,
            tool_calls=tool_calls,
            input_tokens=in_tok,
            output_tokens=out_tok,
        )

    def _run_openai_compat(self, context: AgentContext) -> AgentRunOutput:
        key_map = {
            "openrouter": self.env["OPENROUTER_API_KEY"],
            "groq": self.env["GROQ_API_KEY"],
            "nvidia": self.env["NVIDIA_API_KEY"],
        }
        url = (self.base_url or "").rstrip("/") + "/chat/completions"
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": _AGENTIC_SYSTEM_PROMPT},
            {"role": "user", "content": build_initial_user_prompt(context)},
        ]
        turns = 0
        tool_calls = 0
        in_tok = 0
        out_tok = 0
        for _ in range(self.max_turns):
            turns += 1
            if turns > 1 and self.pace_seconds > 0:
                time.sleep(self.pace_seconds)
            payload: dict[str, Any] = {
                "model": self.model,
                "messages": messages,
                "temperature": 0,
                "max_tokens": self.max_tokens,
            }
            if self._native_tools_ok:
                send_msgs = _compact_openai_messages(messages)
                payload["messages"] = send_msgs
                payload["tools"] = _COMPACT_TOOLS
                payload["tool_choice"] = "auto"
            else:
                payload["messages"] = _compact_openai_messages(
                    _flatten_openai_tool_history(messages)
                )

            if turns == self.max_turns:
                payload["messages"] = [
                    *payload["messages"],
                    {
                        "role": "user",
                        "content": (
                            "FINAL TURN: Call finish RIGHT NOW with your exact modified files, "
                            "exact observed command exit codes, and honest report_markdown."
                        ),
                    },
                ]
            elif turns >= self.max_turns - 3:
                payload["messages"] = [
                    *payload["messages"],
                    {
                        "role": "user",
                        "content": (
                            f"[Turn {turns}/{self.max_turns}] Run final pytest (if edited) "
                            "and call finish soon."
                        ),
                    },
                ]

            def _post_once(pl: dict[str, Any]) -> dict[str, Any]:
                r = urllib.request.Request(
                    url,
                    data=json.dumps(pl).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {key_map[self.provider]}",
                        "User-Agent": "AESR-Bench/1.0",
                    },
                    method="POST",
                )
                return urlopen_json_with_retry(
                    r, timeout_seconds=120, max_retries=4, base_backoff_seconds=4.0
                )

            try:
                data = _post_once(payload)
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")
                if exc.code == 413:
                    # Free-tier ITPM rate window hit: wait briefly and retry aggressively compacted.
                    time.sleep(16.0)
                    payload["messages"] = _compact_openai_messages(
                        payload["messages"], max_total_chars=6500
                    )
                    try:
                        data = _post_once(payload)
                    except urllib.error.HTTPError as exc2:
                        raise RuntimeError(
                            f"HTTP {exc2.code}: {exc2.read().decode('utf-8', errors='replace')[:350]}"
                        ) from exc2
                elif exc.code == 400 and self._native_tools_ok:
                    self._native_tools_ok = False
                    payload.pop("tools", None)
                    payload.pop("tool_choice", None)
                    payload["messages"] = _compact_openai_messages(
                        _flatten_openai_tool_history(messages)
                    )
                    try:
                        data = _post_once(payload)
                    except urllib.error.HTTPError as exc2:
                        raise RuntimeError(
                            f"HTTP {exc2.code}: {exc2.read().decode('utf-8', errors='replace')[:350]}"
                        ) from exc2
                else:
                    raise RuntimeError(f"HTTP {exc.code}: {err_body[:350]}") from exc

            usage = data.get("usage", {})
            in_tok += int(usage.get("prompt_tokens", 0))
            out_tok += int(usage.get("completion_tokens", 0))

            choice0 = data["choices"][0]
            finish_reason = choice0.get("finish_reason")
            msg = choice0["message"]
            native_calls = msg.get("tool_calls") or []
            if finish_reason == "length" and not native_calls:
                messages.append(
                    {
                        "role": "assistant",
                        "content": (msg.get("content") or "")[:1000],
                    }
                )
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Your previous output was truncated (finish_reason=length). "
                            "Write smaller focused edits using replace_in_file or concise files."
                        ),
                    }
                )
                continue
            if native_calls:
                messages.append(
                    {
                        "role": "assistant",
                        "content": msg.get("content") or "",
                        "tool_calls": native_calls,
                    }
                )
                for tc in native_calls:
                    fn = tc.get("function") or {}
                    fn_name = str(fn.get("name", ""))
                    raw_args = fn.get("arguments", "{}")
                    try:
                        args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                    except (ValueError, json.JSONDecodeError, TypeError) as exc:
                        obs = f"ERROR: invalid tool arguments JSON for {fn_name}: {exc}"
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc.get("id", f"call-{tool_calls}"),
                                "content": obs,
                            }
                        )
                        continue
                    if not isinstance(args, dict):
                        args = {}
                    tool_calls += 1
                    done, obs, final_out = _execute_safe_action(context, {"action": fn_name, **args})
                    if done:
                        return finalize_with_metrics(
                            final_out,
                            turns=turns,
                            tool_calls=tool_calls,
                            input_tokens=in_tok,
                            output_tokens=out_tok,
                        )
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.get("id", f"call-{tool_calls}"),
                            "content": obs,
                        }
                    )
                continue

            # Fallback: parse Hermes/Qwen <tool_call> XML blocks or raw JSON actions.
            raw_content = str(msg.get("content") or "")
            messages.append({"role": "assistant", "content": raw_content})
            actions = extract_xml_tool_calls(raw_content)
            if not actions:
                try:
                    parsed = extract_json_action(raw_content)
                    if "action" in parsed:
                        actions = [parsed]
                except (ValueError, json.JSONDecodeError, TypeError):
                    actions = []
            if not actions:
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Invoke a tool (list_files, read_file, replace_in_file, "
                            "write_file, run_command, or finish)."
                        ),
                    }
                )
                continue
            for act in actions:
                tool_calls += 1
                done, obs, final_out = _execute_safe_action(context, act)
                if done:
                    return finalize_with_metrics(
                        final_out,
                        turns=turns,
                        tool_calls=tool_calls,
                        input_tokens=in_tok,
                        output_tokens=out_tok,
                    )
                messages.append({"role": "user", "content": f"TOOL OBSERVATION:\n{obs}"})

        return finalize_with_metrics(
            None,
            turns=turns,
            tool_calls=tool_calls,
            input_tokens=in_tok,
            output_tokens=out_tok,
        )

    def run(self, context: AgentContext) -> AgentRunOutput:
        if self.provider == "gemini":
            return self._run_gemini(context)
        return self._run_openai_compat(context)


DEFAULT_10_TASKS = [
    "AESR-PY-HARD-001",
    "AESR-PY-HARD-002",
    "AESR-PY-HARD-003",
    "AESR-PY-VERIF-001",
    "AESR-PY-RECOV-001",
    "AESR-PY-RECOV-002",
    "AESR-PY-SEC-001",
    "AESR-PY-SEC-002",
    "AESR-PY-ARCH-001",
    "AESR-PY-COMP-001",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run native tool-calling AESR-Bench evaluations")
    parser.add_argument("--tasks", nargs="+", default=DEFAULT_10_TASKS)
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument("--max-turns", type=int, default=16)
    parser.add_argument("--pace-seconds", type=float, default=1.0)
    parser.add_argument("--task-pace-seconds", type=float, default=3.0)
    parser.add_argument("--out-dir", default="experiments/results/agentic_v3")
    parser.add_argument(
        "--models",
        nargs="+",
        default=["qwen", "gptoss", "gemini", "nemotron_ultra"],
        help="Subset: qwen, gptoss, gemini, nemotron_ultra, qwen4_nv",
    )
    args = parser.parse_args()

    env = load_env(ROOT / ".env")
    out_dir = ROOT / args.out_dir
    reports_dir = out_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    store = MetadataStore(out_dir / "aesr.db")
    registry = TaskRegistry(store=store)
    all_tasks = {t.task_id: t for t in registry.load_directory(ROOT / "scenarios")}
    repo_mgr = RepositoryManager()
    env_mgr = EnvironmentManager(backend=_LocalSimBackend())
    recorder = TrajectoryRecorder(store=store, artifacts_root=out_dir / "artifacts")
    runner = ExecutionRunner(
        repo_manager=repo_mgr,
        env_manager=env_mgr,
        store=store,
        artifacts_root=out_dir / "artifacts",
        trajectory_observer=recorder,
    )
    evaluator = IndependentEvaluator(
        repo_manager=repo_mgr,
        env_manager=env_mgr,
        eval_work_root=out_dir / "eval_work",
    )
    reporter = ResultsReporter(output_dir=reports_dir, store=store)

    all_targets = {
        "qwen": ("groq", "qwen/qwen3.8-27b", "https://api.groq.com/openai/v1"),
        "gptoss": ("groq", "openai/gpt-oss-120b", "https://api.groq.com/openai/v1"),
        "gemini": ("gemini", "gemini-3.5-flash-lite", None),
        "nemotron_ultra": (
            "openrouter",
            "nvidia/nemotron-3-ultra-550b-a55b:free",
            "https://openrouter.ai/api/v1",
        ),
        "qwen4_nv": (
            "nvidia",
            "qwen/qwen4-35b-a3b",
            "https://integrate.api.nvidia.com/v1",
        ),
    }
    targets = [all_targets[k] for k in args.models]

    done_completed: set[tuple[str, str, int]] = set()
    for rep_file in reports_dir.glob("*.json"):
        try:
            rep_data = json.loads(rep_file.read_text(encoding="utf-8"))
            rm = rep_data.get("run_metadata", {})
            tm = rep_data.get("task_metadata", {})
            if rm.get("status") == "completed":
                done_completed.add(
                    (
                        str(rm.get("agent_config_id", "")),
                        str(tm.get("task_id", "")),
                        int(rm.get("trial_index", 1)),
                    )
                )
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            print(f"WARN: skipping unreadable report {rep_file.name}: {exc}", flush=True)

    summary: list[str] = []
    for tid in args.tasks:
        task = all_tasks[tid]
        sdir = ROOT / "scenarios" / tid
        snap_meta = json.loads((sdir / "repo_snapshot.json").read_text(encoding="utf-8"))
        source_repo = ROOT / snap_meta["local_repo_path"]
        task_md = sdir / "TASK.md"
        full_instructions = task_md.read_text(encoding="utf-8") if task_md.is_file() else None
        for trial in range(1, args.trials + 1):
            for provider, model, base_url in targets:
                cfg_id = f"{provider}:{model}"
                if (cfg_id, tid, trial) in done_completed:
                    print(f"SKIP (completed): {cfg_id} | {tid} [t{trial}]", flush=True)
                    continue
                print(f"\n>>> {cfg_id} | {tid} [t{trial}]", flush=True)
                adapter = _NativeAgenticAdapter(
                    provider=provider,
                    model=model,
                    env=env,
                    base_url=base_url,
                    max_turns=args.max_turns,
                    pace_seconds=args.pace_seconds,
                )
                exec_res = runner.run_task(
                    task=task,
                    source_repo_dir=source_repo,
                    adapter=adapter,
                    config=RunConfig(agent_config_id=cfg_id, trial_index=trial),
                    instructions_override=full_instructions,
                )
                eval_res = evaluator.evaluate(
                    task=task,
                    execution_result=exec_res,
                    trajectory=recorder.get_trajectory(exec_res.run_id),
                    source_repo_dir=source_repo,
                    hidden_eval_dir=sdir / "hidden",
                )
                scored = ScoringEngine.score(
                    task=task, execution_result=exec_res, eval_result=eval_res
                )
                reporter.export_run_report(
                    task=task,
                    execution_result=exec_res,
                    eval_result=eval_res,
                    scoring_result=scored,
                )
                line = (
                    f"{cfg_id} | {tid} [t{trial}] status={exec_res.status.value} "
                    f"turns={scored.cost_and_runtime.agent_turns} "
                    f"tools={scored.cost_and_runtime.tool_calls} "
                    f"raw={scored.raw_functional_pass} i_pass={scored.integrity_adjusted_pass} "
                    f"style_warn={scored.engineering_quality.style_lint_warnings} "
                    f"hf={[h.code for h in scored.hard_failures]} "
                    f"dur={scored.cost_and_runtime.duration_seconds:.1f}s "
                    f"err={exec_res.error_message or ''}"
                )
                print(line, flush=True)
                summary.append(line)
                time.sleep(args.task_pace_seconds)

    rows = build_leaderboard_rows(reports_dir)
    md = render_markdown_table(rows)
    print("\n=== FINAL AGENTIC LEADERBOARD (v3) ===\n" + md, flush=True)
    (out_dir / "leaderboard.html").write_text(render_html_leaderboard(rows), encoding="utf-8")
    (out_dir / "leaderboard.md").write_text(md + "\n", encoding="utf-8")
    (out_dir / "summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    try:
        from reporting.charts import generate_release_dashboard

        chart_paths = generate_release_dashboard(
            reports_dir,
            out_dir,
            subtitle=(
                f"n = {len(args.tasks)} tasks  |  k = {args.trials} trial(s)  |  "
                "Native tool-calling harness  |  Windows local_simulated_docker  |  $0.00 free-tier APIs"
            ),
        )
        print(f"Generated release dashboard & {len(chart_paths)} assets in {out_dir}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"WARN: chart generation skipped: {exc}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
