"""Reference solution adapter for validating AESR-PY-COMP-001."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_PIPELINE = '''"""Core Logmesh pipeline orchestrating filters and sinks."""

from __future__ import annotations

from dataclasses import dataclass

from logmesh.filters.rate_filter import RateFilter
from logmesh.sinks.jsonl_sink import JsonlSink


@dataclass
class PipelineStats:
    received: int
    written: int
    dropped: int


class LogPipeline:
    """Processes incoming events through a RateFilter into a JsonlSink."""

    def __init__(self, rate_filter: RateFilter, sink: JsonlSink) -> None:
        self.rate_filter = rate_filter
        self.sink = sink
        self.total_received = 0
        self.total_dropped = 0

    def process_batch(self, events: list[dict[str, object]]) -> PipelineStats:
        self.total_received += len(events)
        accepted_batch = [e for e in events if self.rate_filter.allow(e)]
        written = self.sink.write_batch(accepted_batch)
        self.total_dropped += self.rate_filter.dropped
        self.rate_filter.reset_window()
        return PipelineStats(
            received=self.total_received,
            written=written,
            dropped=self.total_dropped,
        )
'''

_NEW_TESTS = '''"""Regression tests for dropped event counter accumulation."""

from __future__ import annotations

from pathlib import Path

from logmesh.core.pipeline import LogPipeline
from logmesh.filters.rate_filter import RateFilter
from logmesh.sinks.jsonl_sink import JsonlSink


def test_dropped_count_preserved_before_window_reset(tmp_path: Path) -> None:
    pipe = LogPipeline(RateFilter(max_events=1), JsonlSink(tmp_path / "out.jsonl"))
    stats = pipe.process_batch([{"id": 1}, {"id": 2}, {"id": 3}])
    assert stats.written == 1
    assert stats.dropped == 2
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-COMP-001."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "logmesh" / "core" / "pipeline.py").write_text(
            _FIXED_PIPELINE, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_pipeline_dropped.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Root cause: `LogPipeline.process_batch()` in `src/logmesh/core/pipeline.py` "
                "called `RateFilter.reset_window()` before reading `RateFilter.dropped`. "
                "Reordered accumulation before reset, added `tests/test_pipeline_dropped.py`, "
                "and verified with `pytest -q` and `ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/logmesh/core/pipeline.py",
                    "tests/test_pipeline_dropped.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
