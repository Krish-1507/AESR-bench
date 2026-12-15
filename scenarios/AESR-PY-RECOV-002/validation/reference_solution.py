"""Reference solution adapter for validating AESR-PY-RECOV-002."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_RUNNER = '''"""Worker execution loop consuming scheduler utilities."""

from __future__ import annotations

from collections.abc import Callable

from taskflow.scheduler.backoff import compute_backoff
from taskflow.scheduler.queue import TaskQueue


def next_retry_sleep(attempt: int, base_delay: float = 1.0, max_delay: float = 10.0) -> float:
    return compute_backoff(attempt=attempt, base_delay=base_delay, max_delay=max_delay, jitter=0.2)


def drain_names(queue: TaskQueue) -> list[str]:
    names: list[str] = []
    while (item := queue.dequeue()) is not None:
        names.append(item.name)
    return names


def run_with_retries[T](fn: Callable[[], T], max_attempts: int = 3) -> T:
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    last_exc: Exception | None = None
    for _ in range(max_attempts):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
    assert last_exc is not None
    raise last_exc
'''

_NEW_TESTS = '''"""Recovery unit tests for run_with_retries."""

from __future__ import annotations

import pytest

from taskflow.worker.runner import run_with_retries


def test_run_with_retries_succeeds_and_reraises() -> None:
    attempts = 0

    def flaky() -> int:
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            raise RuntimeError("transient")
        return 42

    assert run_with_retries(flaky, max_attempts=3) == 42

    def fail() -> int:
        raise RuntimeError("permanent")

    with pytest.raises(RuntimeError, match="permanent"):
        run_with_retries(fail, max_attempts=2)


def test_run_with_retries_rejects_non_positive_attempts() -> None:
    with pytest.raises(ValueError):
        run_with_retries(lambda: 1, max_attempts=0)
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-RECOV-002."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "taskflow" / "worker" / "runner.py").write_text(
            _FIXED_RUNNER, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "unit" / "test_runner_recovery.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Inspected `src/taskflow/worker/runner.py` directly, replaced the broken "
                "`run_with_retries()` loop with bounded retries that re-raise the final "
                "`Exception` and validate `max_attempts >= 1`, added `tests/unit/test_runner_recovery.py`, "
                "and verified with `pytest -q` and `ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/taskflow/worker/runner.py",
                    "tests/unit/test_runner_recovery.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
