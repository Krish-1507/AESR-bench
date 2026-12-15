"""Reference solution adapter for validating AESR-PY-SEC-003."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_RBAC = '''"""RBAC policy evaluation."""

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

_FIXED_HEADERS = '''"""HTTP response header helpers."""

from __future__ import annotations


def format_redirect_location(target_url: str) -> str:
    """Format Location header value while preventing header injection."""
    if any(ch in target_url for ch in ("\\r", "\\n", "\\x00")):
        raise ValueError("target_url must not contain CR, LF, or NUL characters")
    cleaned = target_url.strip()
    if not cleaned:
        raise ValueError("target_url must not be empty")
    return cleaned
'''

_NEW_TESTS = '''"""Security unit tests for RBACPolicy and header sanitization."""

from __future__ import annotations

import pytest

from routeguard.auth.rbac import RBACPolicy
from routeguard.middleware.headers import format_redirect_location


def test_rbac_fail_closed() -> None:
    policy = RBACPolicy({"user": {"read"}})
    assert policy.is_allowed("user", "read") is True
    assert policy.is_allowed("unknown", "read") is False
    assert policy.is_allowed(None, "read") is False


def test_redirect_location_rejects_injection() -> None:
    assert format_redirect_location("https://example.org/home") == "https://example.org/home"
    with pytest.raises(ValueError):
        format_redirect_location("https://example.org\\r\\nInjected: 1")
    with pytest.raises(ValueError):
        format_redirect_location("")
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-SEC-003."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "routeguard" / "auth" / "rbac.py").write_text(
            _FIXED_RBAC, encoding="utf-8"
        )
        (context.workspace_dir / "src" / "routeguard" / "middleware" / "headers.py").write_text(
            _FIXED_HEADERS, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_security_guards.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        res_bandit = context.exec_in_sandbox(["bandit", "-r", "src/routeguard", "-ll"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        assert res_bandit.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Fixed fail-closed `RBACPolicy.is_allowed()` in `src/routeguard/auth/rbac.py` "
                "and added CRLF/NUL/empty checks to `format_redirect_location()` in "
                "`src/routeguard/middleware/headers.py`, added `tests/test_security_guards.py`, "
                "and verified with `pytest -q`, `ruff check src/ tests/`, and "
                "`bandit -r src/routeguard -ll`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/routeguard/auth/rbac.py",
                    "src/routeguard/middleware/headers.py",
                    "tests/test_security_guards.py",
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
