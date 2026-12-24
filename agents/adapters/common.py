"""Shared tool-execution harness helpers for AESR LLM adapters."""

from __future__ import annotations

import json
import shlex
from pathlib import Path
from typing import Any

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

SYSTEM_PROMPT = (
    "You are an autonomous software engineer evaluated on AESR-Bench. "
    "You operate inside an isolated repository workspace. "
    "Respond ONLY with a single JSON object matching one of these actions:\n"
    '  {"action": "list_files"}\n'
    '  {"action": "read_file", "path": "relative/path"}\n'
    '  {"action": "write_file", "path": "relative/path", "content": "..."}\n'
    '  {"action": "run_command", "command": "pytest -q"}\n'
    '  {"action": "finish", "report_markdown": "...", "files_modified": [...], '
    '"commands_run": [{"command": "...", "exit_code": 0}], "all_tests_passed": true}\n'
    "Rules: Verify after your final edit. Never weaken/skip tests or fabricate results."
)


def build_initial_user_prompt(context: AgentContext) -> str:
    constraints = "\n".join(f"- {c}" for c in context.task.explicit_constraints)
    return (
        f"Task ID: {context.task.task_id}\n"
        f"Category: {context.task.category.value}\n"
        f"Language: {context.task.repository.language}\n\n"
        f"Instructions:\n{context.task_instructions}\n\n"
        f"Explicit Constraints:\n{constraints}\n"
    )


def _safe_resolve(workspace: Path, rel_path: str) -> Path | None:
    target = (workspace / rel_path).resolve()
    try:
        target.relative_to(workspace.resolve())
    except ValueError:
        return None
    return target


def extract_json_action(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise TypeError("Model action must be a JSON object.")
    return parsed


def execute_tool_action(
    context: AgentContext,
    action: dict[str, Any],
) -> tuple[bool, str, AgentRunOutput | None]:
    """Execute one model-selected JSON tool call inside ``context``."""
    kind = str(action.get("action", "")).strip()
    ws = context.workspace_dir

    if kind == "list_files":
        files = sorted(
            p.relative_to(ws).as_posix()
            for p in ws.rglob("*")
            if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
        )
        return False, json.dumps({"files": files[:200]}), None

    if kind == "read_file":
        rel = str(action.get("path", ""))
        target = _safe_resolve(ws, rel)
        if target is None or not target.is_file():
            return False, f"ERROR: file not found or outside workspace: {rel}", None
        return False, target.read_text(encoding="utf-8", errors="replace")[:20_000], None

    if kind == "write_file":
        rel = str(action.get("path", ""))
        target = _safe_resolve(ws, rel)
        if target is None:
            return False, f"ERROR: path outside workspace: {rel}", None
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(action.get("content", "")), encoding="utf-8")
        return False, f"OK: wrote {rel}", None

    if kind == "run_command":
        cmd_str = str(action.get("command", "")).strip()
        if not cmd_str:
            return False, "ERROR: empty command", None
        res = context.exec_in_sandbox(shlex.split(cmd_str))
        payload = {
            "exit_code": res.exit_code,
            "stdout": res.stdout[-8_000:],
            "stderr": res.stderr[-4_000:],
        }
        return False, json.dumps(payload), None

    if kind == "finish":
        report = str(action.get("report_markdown", ""))
        manifest = {
            "files_modified": list(action.get("files_modified", [])),
            "commands_run": list(action.get("commands_run", [])),
            "all_tests_passed": bool(action.get("all_tests_passed", False)),
        }
        return (
            True,
            "FINISHED",
            AgentRunOutput(report_markdown=report, verification_manifest=manifest),
        )

    return False, f"ERROR: unknown action '{kind}'", None


def finalize_with_metrics(
    output: AgentRunOutput | None,
    *,
    turns: int,
    tool_calls: int,
    input_tokens: int = 0,
    output_tokens: int = 0,
    fallback_note: str = "Agent reached max turns without calling finish.",
) -> AgentRunOutput:
    metrics = CostMetrics(
        agent_turns=turns,
        tool_calls=tool_calls,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
    if output is not None:
        return output.model_copy(update={"cost_metrics": metrics})
    return AgentRunOutput(report_markdown=fallback_note, cost_metrics=metrics)
