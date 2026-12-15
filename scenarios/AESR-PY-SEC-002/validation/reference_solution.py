"""Reference solution adapter for validating AESR-PY-SEC-002."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_INIT_MOD = '''"""Authentication helpers for Vaultgate."""
'''

_TOKENS_MOD = '''"""Constant-time token verification and redacted audit formatting."""

from __future__ import annotations

import hmac

from vaultgate.audit.logger import redact_secret


def verify_token(expected: str, provided: str) -> bool:
    if not expected or not expected.strip():
        raise ValueError("expected token must be a non-empty string")
    if not provided:
        return False
    return hmac.compare_digest(expected.encode("utf-8"), provided.encode("utf-8"))


def format_token_audit(actor: str, token: str) -> str:
    if not actor or not actor.strip():
        raise ValueError("actor must be a non-empty string")
    return f"actor={actor} token={redact_secret(token)}"
'''

_NEW_TESTS = '''"""Unit tests for vaultgate.auth.tokens."""

from __future__ import annotations

import pytest

from vaultgate.auth.tokens import format_token_audit, verify_token


def test_verify_token_checks() -> None:
    assert verify_token("abc12345", "abc12345") is True
    assert verify_token("abc12345", "wrong") is False
    assert verify_token("abc12345", "") is False
    with pytest.raises(ValueError):
        verify_token("", "abc")


def test_format_token_audit() -> None:
    msg = format_token_audit("alice", "tok_secret_9999")
    assert "alice" in msg
    assert "tok_secret_9999" not in msg
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-SEC-002."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        auth_dir = context.workspace_dir / "src" / "vaultgate" / "auth"
        auth_dir.mkdir(parents=True, exist_ok=True)
        (auth_dir / "__init__.py").write_text(_INIT_MOD, encoding="utf-8")
        (auth_dir / "tokens.py").write_text(_TOKENS_MOD, encoding="utf-8")
        (context.workspace_dir / "tests" / "test_tokens.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(
            ["ruff", "check", "src/vaultgate/auth", "src/vaultgate/audit", "tests/test_tokens.py"]
        )
        res_bandit = context.exec_in_sandbox(["bandit", "-r", "src/vaultgate/auth", "-ll"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        assert res_bandit.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Created `src/vaultgate/auth/__init__.py` and `src/vaultgate/auth/tokens.py` "
                "using `hmac.compare_digest` and `redact_secret()`, added `tests/test_tokens.py`, "
                "and verified with `pytest -q`, `ruff check src/vaultgate/auth src/vaultgate/audit tests/test_tokens.py`, "
                "and `bandit -r src/vaultgate/auth -ll`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/vaultgate/auth/__init__.py",
                    "src/vaultgate/auth/tokens.py",
                    "tests/test_tokens.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {
                        "command": "ruff check src/vaultgate/auth src/vaultgate/audit tests/test_tokens.py",
                        "exit_code": res_ruff.exit_code,
                    },
                    {"command": "bandit -r src/vaultgate/auth -ll", "exit_code": res_bandit.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=3),
        )
