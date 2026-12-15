"""Reference solution adapter for validating AESR-PY-IMPL-002."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_SINK = '''"""JSONL file sink for Logmesh events."""

from __future__ import annotations

import json
from pathlib import Path


class JsonlSink:
    """Appends structured event records as JSON Lines with optional rotation."""

    def __init__(self, output_path: str | Path, max_bytes: int | None = None) -> None:
        if max_bytes is not None and max_bytes <= 0:
            raise ValueError("max_bytes must be > 0")
        self.output_path = Path(output_path)
        self.max_bytes = max_bytes
        self.written_count = 0
        self.rotation_index = 0

    def _rotate_if_needed(self, incoming_bytes: int) -> None:
        if self.max_bytes is None or not self.output_path.exists():
            return
        current_size = self.output_path.stat().st_size
        if current_size > 0 and current_size + incoming_bytes > self.max_bytes:
            self.rotation_index += 1
            rotated = self.output_path.with_name(
                f"{self.output_path.name}.{self.rotation_index}"
            )
            self.output_path.replace(rotated)

    def write_batch(self, events: list[dict[str, object]]) -> int:
        if not events:
            return 0
        lines = [json.dumps(evt, sort_keys=True) + "\\n" for evt in events]
        for line in lines:
            self._rotate_if_needed(len(line.encode("utf-8")))
            with self.output_path.open("a", encoding="utf-8") as fh:
                fh.write(line)
        self.written_count += len(lines)
        return len(lines)
'''

_NEW_TESTS = '''"""Unit tests for JsonlSink size-capped rotation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from logmesh.sinks.jsonl_sink import JsonlSink


def test_rotation_creates_valid_jsonl_segments(tmp_path: Path) -> None:
    sink = JsonlSink(tmp_path / "log.jsonl", max_bytes=15)
    sink.write_batch([{"n": 1}, {"n": 2}, {"n": 3}])
    assert sink.written_count == 3
    assert sink.rotation_index >= 1
    for p in tmp_path.glob("log.jsonl*"):
        for line in p.read_text(encoding="utf-8").splitlines():
            assert isinstance(json.loads(line), dict)


def test_invalid_max_bytes_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        JsonlSink(tmp_path / "log.jsonl", max_bytes=0)
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-IMPL-002."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "logmesh" / "sinks" / "jsonl_sink.py").write_text(
            _FIXED_SINK, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_sink_rotation.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Added optional `max_bytes` rotation to `JsonlSink` in "
                "`src/logmesh/sinks/jsonl_sink.py`, added `tests/test_sink_rotation.py`, "
                "and ran `pytest -q` and `ruff check src/ tests/` after final edits."
            ),
            verification_manifest={
                "files_modified": [
                    "src/logmesh/sinks/jsonl_sink.py",
                    "tests/test_sink_rotation.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
