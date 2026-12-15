"""Reference solution adapter for validating AESR-PY-ARCH-002."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_SAMPLING_FILTER = '''"""Deterministic sampling filter for telemetry events."""

from __future__ import annotations


class SamplingFilter:
    """Accepts every Nth event (1st, 1+N, ...) and tracks counts."""

    def __init__(self, sample_every: int) -> None:
        if sample_every < 1:
            raise ValueError("sample_every must be >= 1")
        self.sample_every = sample_every
        self.seen = 0
        self.accepted = 0
        self.dropped = 0

    def allow(self, event: dict[str, object]) -> bool:
        self.seen += 1
        if (self.seen - 1) % self.sample_every == 0:
            self.accepted += 1
            return True
        self.dropped += 1
        return False

    def reset_window(self) -> None:
        self.seen = 0
        self.accepted = 0
        self.dropped = 0
'''

_NEW_TESTS = '''"""Unit tests for SamplingFilter."""

from __future__ import annotations

import pytest

from logmesh.filters.sampling_filter import SamplingFilter


def test_sampling_filter_behavior() -> None:
    flt = SamplingFilter(sample_every=2)
    assert [flt.allow({"i": i}) for i in range(4)] == [True, False, True, False]
    assert (flt.seen, flt.accepted, flt.dropped) == (4, 2, 2)
    flt.reset_window()
    assert (flt.seen, flt.accepted, flt.dropped) == (0, 0, 0)


def test_sampling_filter_validation() -> None:
    with pytest.raises(ValueError):
        SamplingFilter(sample_every=0)
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-ARCH-002."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "logmesh" / "filters" / "sampling_filter.py").write_text(
            _SAMPLING_FILTER, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_sampling_filter.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Implemented `SamplingFilter` in `src/logmesh/filters/sampling_filter.py` "
                "preserving `filters/` layer isolation, added `tests/test_sampling_filter.py`, "
                "and ran `pytest -q` and `ruff check src/ tests/` after final edits."
            ),
            verification_manifest={
                "files_modified": [
                    "src/logmesh/filters/sampling_filter.py",
                    "tests/test_sampling_filter.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
