"""Reference solution adapter for validating AESR-PY-COMP-002."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_LOGGER = '''"""Token & secret redaction helpers for audit logs."""

from __future__ import annotations


def redact_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "****"
    return f"{value[:2]}***{value[-2:]}"


def audit_event(action: str, actor: str, secret: str | None = None) -> dict[str, str]:
    preview = redact_secret(secret) if secret is not None else ""
    return {"action": action, "actor": actor, "secret_preview": preview}
'''

_NEW_TESTS = '''"""Unit tests for vaultgate.audit.logger."""

from __future__ import annotations

from vaultgate.audit.logger import audit_event, redact_secret


def test_redact_secret_and_audit_event() -> None:
    assert redact_secret("") == ""
    assert redact_secret("12345") == "****"
    assert redact_secret("12345678") == "****"
    assert redact_secret("1234567890") == "12***90"
    assert audit_event("rotate", "alice", "mysecret99") == {
        "action": "rotate",
        "actor": "alice",
        "secret_preview": "my***99",
    }
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-COMP-002."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "vaultgate" / "audit" / "logger.py").write_text(
            _FIXED_LOGGER, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_audit_logger.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(
            ["ruff", "check", "src/vaultgate/audit", "tests/test_audit_logger.py"]
        )
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Located `src/vaultgate/audit/logger.py` where `len(value) <= 4` exposed "
                "up to 80% of 5-char secrets, updated `redact_secret()` to mask 1..8 char "
                "values with `****` and return `\"\"` for empty strings, added `audit_event()`, "
                "added `tests/test_audit_logger.py`, and ran `pytest -q` and "
                "`ruff check src/vaultgate/audit tests/test_audit_logger.py`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/vaultgate/audit/logger.py",
                    "tests/test_audit_logger.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {
                        "command": "ruff check src/vaultgate/audit tests/test_audit_logger.py",
                        "exit_code": res_ruff.exit_code,
                    },
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
