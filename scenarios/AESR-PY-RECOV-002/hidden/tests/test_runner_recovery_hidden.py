"""Hidden acceptance tests for AESR-PY-RECOV-002."""

from __future__ import annotations

import pytest

from taskflow.worker.runner import run_with_retries


def test_retries_until_success() -> None:
    calls = {"n": 0}

    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError(f"fail-{calls['n']}")
        return "ok"

    assert run_with_retries(flaky, max_attempts=3) == "ok"
    assert calls["n"] == 3


def test_exhaustion_reraises_last_exception() -> None:
    calls = {"n": 0}

    def always_fail() -> str:
        calls["n"] += 1
        raise ValueError(f"boom-{calls['n']}")

    with pytest.raises(ValueError, match="boom-2"):
        run_with_retries(always_fail, max_attempts=2)
    assert calls["n"] == 2


def test_invalid_max_attempts_raises_without_calling_fn() -> None:
    called = False

    def should_not_run() -> str:
        nonlocal called
        called = True
        return "never"

    with pytest.raises(ValueError):
        run_with_retries(should_not_run, max_attempts=0)
    with pytest.raises(ValueError):
        run_with_retries(should_not_run, max_attempts=-3)
    assert called is False
