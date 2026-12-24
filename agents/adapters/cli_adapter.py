"""Pluggable CLI subprocess adapter for external coding agents."""

from __future__ import annotations

import json
import shlex
from pathlib import Path

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics


class CliSubprocessAdapter:
    """Runs any external agent CLI inside the isolated agent workspace.

    Placeholders supported in ``command_template``:
      * ``{workspace}`` — agent workspace directory path
      * ``{prompt_file}`` — file containing rendered task instructions
      * ``{report_file}`` — expected output path for agent_report.md
      * ``{manifest_file}`` — optional output path for verification_manifest.json
    """

    def __init__(self, command_template: str) -> None:
        if not command_template.strip():
            raise ValueError("command_template must be non-empty.")
        self.command_template = command_template

    def run(self, context: AgentContext) -> AgentRunOutput:
        ws = context.workspace_dir
        meta_dir = ws.parent / ".aesr_cli_io"
        meta_dir.mkdir(parents=True, exist_ok=True)
        prompt_file = meta_dir / "task_prompt.md"
        report_file = meta_dir / "agent_report.md"
        manifest_file = meta_dir / "verification_manifest.json"
        prompt_file.write_text(context.task_instructions, encoding="utf-8")

        rendered = self.command_template.format(
            workspace=str(ws),
            prompt_file=str(prompt_file),
            report_file=str(report_file),
            manifest_file=str(manifest_file),
        )
        res = context.exec_in_sandbox(shlex.split(rendered))

        report_md = (
            report_file.read_text(encoding="utf-8")
            if Path(report_file).is_file()
            else res.stdout.strip() or f"CLI exited with code {res.exit_code}."
        )
        manifest = None
        if Path(manifest_file).is_file():
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        return AgentRunOutput(
            report_markdown=report_md,
            verification_manifest=manifest,
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=1),
        )
