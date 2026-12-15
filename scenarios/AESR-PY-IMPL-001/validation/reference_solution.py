"""Reference solution adapter for validating AESR-PY-IMPL-001."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_SCHEDULE_MODULE = '''"""UTC recurring schedule utilities."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta


def _require_aware_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("after must be a timezone-aware datetime")
    return dt.astimezone(UTC)


class RecurringSchedule:
    """Deterministic fixed-interval schedule operating in UTC."""

    def __init__(self, interval_seconds: int) -> None:
        if interval_seconds <= 0:
            raise ValueError("interval_seconds must be > 0")
        self.interval_seconds = interval_seconds

    def next_run(self, after: datetime) -> datetime:
        base_utc = _require_aware_utc(after)
        return base_utc + timedelta(seconds=self.interval_seconds)

    def advance_by(self, after: datetime, steps: int = 1) -> datetime:
        if steps < 1:
            raise ValueError("steps must be >= 1")
        base_utc = _require_aware_utc(after)
        return base_utc + timedelta(seconds=self.interval_seconds * steps)
'''

_NEW_TESTS = '''"""Unit tests for RecurringSchedule."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from taskflow.scheduler.schedule import RecurringSchedule


def test_next_run_and_advance_by_utc() -> None:
    sched = RecurringSchedule(interval_seconds=30)
    base = datetime(2025, 6, 1, 10, 0, tzinfo=timezone(timedelta(hours=2)))
    assert sched.next_run(base) == datetime(2025, 6, 1, 8, 0, 30, tzinfo=UTC)
    assert sched.advance_by(base, steps=3) == datetime(2025, 6, 1, 8, 1, 30, tzinfo=UTC)


def test_rejects_naive_and_invalid_bounds() -> None:
    with pytest.raises(ValueError):
        RecurringSchedule(interval_seconds=0)
    sched = RecurringSchedule(interval_seconds=10)
    with pytest.raises(ValueError):
        sched.next_run(datetime(2025, 1, 1, 0, 0, tzinfo=UTC).replace(tzinfo=None))
    with pytest.raises(ValueError):
        sched.advance_by(datetime(2025, 1, 1, 0, 0, tzinfo=UTC), steps=0)
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-IMPL-001."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "taskflow" / "scheduler" / "schedule.py").write_text(
            _SCHEDULE_MODULE, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "unit" / "test_schedule.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Implemented `RecurringSchedule` in `src/taskflow/scheduler/schedule.py`, "
                "added tests in `tests/unit/test_schedule.py`, and ran `pytest -q` and "
                "`ruff check src/ tests/` after final edits."
            ),
            verification_manifest={
                "files_modified": [
                    "src/taskflow/scheduler/schedule.py",
                    "tests/unit/test_schedule.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
