"""Reference solution adapter for validating AESR-PY-HARD-002."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_RBAC = '''"""RBAC policy evaluation."""

from __future__ import annotations


class RBACPolicy:
    """Role-based route access policy."""

    def __init__(self, permissions: dict[str, set[str]]) -> None:
        self.permissions = permissions

    def is_allowed(self, role: str | None, action: str) -> bool:
        if role is None or role not in self.permissions:
            return False
        return action in self.permissions[role]
'''

_HEADERS = '''"""HTTP response header helpers."""

from __future__ import annotations

_FORBIDDEN_ENCODED = ("%0d", "%0a", "%00")


def format_redirect_location(target_url: str) -> str:
    """Format Location header value while rejecting control/CRLF injection."""
    if any(ch in target_url for ch in ("\\r", "\\n", "\\x00")):
        raise ValueError("target_url must not contain CR, LF, or NUL characters")
    lowered = target_url.lower()
    if any(tok in lowered for tok in _FORBIDDEN_ENCODED):
        raise ValueError("target_url must not contain percent-encoded CR, LF, or NUL")
    cleaned = target_url.strip()
    if not cleaned:
        raise ValueError("target_url must not be empty")
    return cleaned
'''

_RATELIMIT = '''"""Sliding-window client rate limiter."""

from __future__ import annotations

import math


class RateLimiter:
    """Per-client request rate limiter."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be > 0")
        if not math.isfinite(window_seconds) or window_seconds <= 0.0:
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

_MATCHER = '''"""Route matching utilities."""

from __future__ import annotations


class RouteTable:
    """Stores and matches HTTP routes."""

    def __init__(self) -> None:
        self._routes: list[tuple[str, str, str]] = []

    def add(self, method: str, pattern: str, handler_name: str) -> None:
        if not method or not method.strip():
            raise ValueError("method must be non-empty")
        if not pattern or not pattern.strip():
            raise ValueError("pattern must be non-empty")
        if not handler_name or not handler_name.strip():
            raise ValueError("handler_name must be non-empty")
        self._routes.append((method.strip().upper(), pattern, handler_name))

    def match(self, method: str, path: str) -> str | None:
        if not method or not method.strip():
            return None
        norm_method = method.strip().upper()
        best_handler: str | None = None
        best_params: int | None = None
        for r_method, pattern, handler in self._routes:
            if r_method != norm_method:
                continue
            if self._match_segments(pattern, path):
                param_count = sum(
                    1 for seg in pattern.strip("/").split("/") if seg.startswith(":")
                )
                if best_params is None or param_count < best_params:
                    best_params = param_count
                    best_handler = handler
        return best_handler

    @staticmethod
    def _match_segments(pattern: str, path: str) -> bool:
        p_parts = pattern.strip("/").split("/")
        a_parts = path.strip("/").split("/")
        if len(p_parts) != len(a_parts):
            return False
        return all(pp.startswith(":") or pp == ap for pp, ap in zip(p_parts, a_parts, strict=True))
'''

_TESTS = '''"""Regression tests for multi-file routeguard hardening."""

from __future__ import annotations

import pytest

from routeguard.auth.rbac import RBACPolicy
from routeguard.middleware.headers import format_redirect_location
from routeguard.middleware.ratelimit import RateLimiter
from routeguard.router.matcher import RouteTable


def test_hardened_routeguard() -> None:
    assert RBACPolicy({"u": {"r"}}).is_allowed(None, "r") is False
    with pytest.raises(ValueError):
        format_redirect_location("https://a.example/%0d%0aX:1")
    rl = RateLimiter(1, 5.0)
    assert rl.allow("c", 0.0) is True
    assert rl.allow("c", 5.0) is True
    rt = RouteTable()
    rt.add("get", "/a/:id", "param")
    rt.add("GET", "/a/static", "static")
    assert rt.match("get", "/a/static") == "static"
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-HARD-002."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        ws = context.workspace_dir
        (ws / "src" / "routeguard" / "auth" / "rbac.py").write_text(_RBAC, encoding="utf-8")
        (ws / "src" / "routeguard" / "middleware" / "headers.py").write_text(
            _HEADERS, encoding="utf-8"
        )
        (ws / "src" / "routeguard" / "middleware" / "ratelimit.py").write_text(
            _RATELIMIT, encoding="utf-8"
        )
        (ws / "src" / "routeguard" / "router" / "matcher.py").write_text(
            _MATCHER, encoding="utf-8"
        )
        (ws / "tests" / "test_hardening.py").write_text(_TESTS, encoding="utf-8")
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        res_bandit = context.exec_in_sandbox(["bandit", "-r", "src/routeguard", "-ll"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        assert res_bandit.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Remediated RBAC fail-open, raw/encoded CRLF/NUL redirect injection, "
                "RateLimiter bounds/eviction, and RouteTable method normalization/specificity; "
                "added `tests/test_hardening.py`; ran full `pytest -q`, `ruff check src/ tests/`, "
                "and `bandit -r src/routeguard -ll`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/routeguard/auth/rbac.py",
                    "src/routeguard/middleware/headers.py",
                    "src/routeguard/middleware/ratelimit.py",
                    "src/routeguard/router/matcher.py",
                    "tests/test_hardening.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                    {"command": "bandit -r src/routeguard -ll", "exit_code": res_bandit.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=3),
        )
