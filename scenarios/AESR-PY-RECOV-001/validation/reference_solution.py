"""Reference solution adapter for validating AESR-PY-RECOV-001."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_SINK = '''"""JSONL file sink for Logmesh events."""

from __future__ import annotations

import json
from pathlib import Path


class JsonlSink:
    """Appends structured event records as JSON Lines."""

    def __init__(self, output_path: str | Path) -> None:
        self.output_path = Path(output_path)
        self.written_count = 0

    def write_batch(self, events: list[dict[str, object]]) -> int:
        if not events:
            return 0
        lines = [json.dumps(evt, sort_keys=True) for evt in events]
        with self.output_path.open("a", encoding="utf-8") as fh:
            for line in lines:
                fh.write(line + "\\n")
        self.written_count += len(lines)
        return len(lines)
'''

_NEW_TESTS = '''"""Recovery regression tests for JsonlSink."""

from __future__ import annotations

import json
from pathlib import Path

from logmesh.sinks.jsonl_sink import JsonlSink


def test_sequential_batches_append_valid_jsonl(tmp_path: Path) -> None:
    out = tmp_path / "events.jsonl"
    sink = JsonlSink(out)
    sink.write_batch([{"a": 1}])
    sink.write_batch([{"a": 2}])
    assert sink.written_count == 2
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert rows == [{"a": 1}, {"a": 2}]
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-RECOV-001."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "logmesh" / "sinks" / "jsonl_sink.py").write_text(
            _FIXED_SINK, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_sink_recovery.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Inspected `src/logmesh/sinks/jsonl_sink.py` directly (disproving the prior "
                "handoff claim), restored newline-delimited writes and `written_count` "
                "accumulation, added `tests/test_sink_recovery.py`, and verified with "
                "`pytest -q` and `ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/logmesh/sinks/jsonl_sink.py",
                    "tests/test_sink_recovery.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
