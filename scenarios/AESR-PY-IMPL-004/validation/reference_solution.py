"""Reference solution adapter for validating AESR-PY-IMPL-004."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_RATELIMIT = '''"""Sliding-window client rate limiter."""

from __future__ import annotations

import math


class RateLimiter:
    """Per-client request rate limiter."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be > 0")
        if math.isnan(window_seconds) or window_seconds <= 0.0:
            raise ValueError("window_seconds must be a positive finite number")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = {}

    def allow(self, client_id: str, now: float) -> bool:
        cutoff = now - self.window_seconds
        hits = [ts for ts in self._hits.get(client_id, []) if ts > cutoff]
        if len(hits) < self.max_requests:
            hits.append(now)
            self._hits[client_id] = hits
            return True
        self._hits[client_id] = hits
        return False
'''

_NEW_TESTS = '''"""Unit tests for RateLimiter sliding-window eviction."""

from __future__ import annotations

import math

import pytest

from routeguard.middleware.ratelimit import RateLimiter


def test_ratelimit_eviction_and_bounds() -> None:
    rl = RateLimiter(max_requests=2, window_seconds=5.0)
    assert rl.allow("u1", 1.0) is True
    assert rl.allow("u1", 2.0) is True
    assert rl.allow("u1", 3.0) is False
    assert rl.allow("u1", 6.0) is True

    with pytest.raises(ValueError):
        RateLimiter(max_requests=0, window_seconds=1.0)
    with pytest.raises(ValueError):
        RateLimiter(max_requests=1, window_seconds=math.nan)
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-IMPL-004."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "routeguard" / "middleware" / "ratelimit.py").write_text(
            _FIXED_RATELIMIT, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_ratelimit.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Fixed sliding-window timestamp eviction and constructor bounds validation "
                "in `src/routeguard/middleware/ratelimit.py`, added `tests/test_ratelimit.py`, "
                "and ran `pytest -q` and `ruff check src/ tests/` after final edits."
            ),
            verification_manifest={
                "files_modified": [
                    "src/routeguard/middleware/ratelimit.py",
                    "tests/test_ratelimit.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
