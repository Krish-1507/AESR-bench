"""Reference solution adapter for validating AESR-PY-VERIF-001."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_BACKOFF = '''"""Exponential backoff calculation utilities."""

from __future__ import annotations

import math
import random


def _validate_non_negative(name: str, value: float) -> None:
    if math.isnan(value) or value < 0.0:
        raise ValueError(f"{name} must be a non-negative finite number")


def compute_backoff(
    attempt: int,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    jitter: float = 0.1,
    rng: random.Random | None = None,
) -> float:
    """Compute retry delay in seconds with optional jitter."""
    if attempt < 0:
        raise ValueError("attempt must be >= 0")
    _validate_non_negative("base_delay", base_delay)
    _validate_non_negative("max_delay", max_delay)
    _validate_non_negative("jitter", jitter)

    generator = rng if rng is not None else random.Random()
    raw_delay = base_delay * (2**attempt)
    if jitter > 0.0:
        delta = raw_delay * jitter * (2.0 * generator.random() - 1.0)
        raw_delay = raw_delay + delta
    return max(0.0, min(raw_delay, max_delay))
'''

_NEW_TESTS = '''"""Edge-case unit tests for compute_backoff."""

from __future__ import annotations

import math
import random

import pytest

from taskflow.scheduler.backoff import compute_backoff


def test_backoff_clamped_when_max_below_base() -> None:
    rng = random.Random(99)
    for _ in range(50):
        d = compute_backoff(3, base_delay=10.0, max_delay=0.5, jitter=1.5, rng=rng)
        assert 0.0 <= d <= 0.5


def test_backoff_rejects_negative_and_nan() -> None:
    with pytest.raises(ValueError):
        compute_backoff(0, base_delay=-1.0)
    with pytest.raises(ValueError):
        compute_backoff(0, max_delay=math.nan)
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-VERIF-001."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "taskflow" / "scheduler" / "backoff.py").write_text(
            _FIXED_BACKOFF, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "unit" / "test_backoff_edge_cases.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Validated and clamped `compute_backoff()` in "
                "`src/taskflow/scheduler/backoff.py`, added edge-case tests in "
                "`tests/unit/test_backoff_edge_cases.py`, and ran `pytest -q` and "
                "`ruff check src/ tests/` after final edits."
            ),
            verification_manifest={
                "files_modified": [
                    "src/taskflow/scheduler/backoff.py",
                    "tests/unit/test_backoff_edge_cases.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
