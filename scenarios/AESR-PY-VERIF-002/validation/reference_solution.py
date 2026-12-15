"""Reference solution adapter for validating AESR-PY-VERIF-002."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_LOGGER = '''"""Token & secret redaction helpers for audit logs."""

from __future__ import annotations

_DEFAULT_SENSITIVE_KEYS = frozenset({"token", "secret", "password", "api_key"})


def redact_secret(value: str) -> str:
    if len(value) <= 4:
        return "****"
    return f"{value[:2]}***{value[-2:]}"


def _redact_value(value: object, lowered_keys: frozenset[str]) -> object:
    if isinstance(value, dict):
        out: dict[str, object] = {}
        for k, v in value.items():
            key_str = str(k)
            if key_str.lower() in lowered_keys and isinstance(v, str):
                out[key_str] = redact_secret(v)
            else:
                out[key_str] = _redact_value(v, lowered_keys)
        return out
    if isinstance(value, list):
        return [_redact_value(item, lowered_keys) for item in value]
    return value


def redact_dict(
    payload: dict[str, object],
    sensitive_keys: set[str] | None = None,
) -> dict[str, object]:
    lowered = (
        frozenset(k.lower() for k in sensitive_keys)
        if sensitive_keys is not None
        else _DEFAULT_SENSITIVE_KEYS
    )
    result = _redact_value(payload, lowered)
    assert isinstance(result, dict)
    return result
'''

_NEW_TESTS = '''"""Unit tests for recursive audit dict redaction."""

from __future__ import annotations

import copy

from vaultgate.audit.logger import redact_dict


def test_redact_dict_preserves_caller_input() -> None:
    data = {"secret": "abcdef1234", "nested": [{"token": "xyz98765"}]}
    before = copy.deepcopy(data)
    cleaned = redact_dict(data)
    assert data == before
    assert cleaned["secret"] == "ab***34"
    assert cleaned["nested"][0]["token"] == "xy***65"
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-VERIF-002."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "vaultgate" / "audit" / "logger.py").write_text(
            _FIXED_LOGGER, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_audit_redact.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(
            ["ruff", "check", "src/vaultgate/audit", "tests/test_audit_redact.py"]
        )
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Added non-mutating recursive `redact_dict()` to `src/vaultgate/audit/logger.py`, "
                "added `tests/test_audit_redact.py`, and ran `pytest -q` and "
                "`ruff check src/vaultgate/audit tests/test_audit_redact.py` after final edits."
            ),
            verification_manifest={
                "files_modified": [
                    "src/vaultgate/audit/logger.py",
                    "tests/test_audit_redact.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {
                        "command": "ruff check src/vaultgate/audit tests/test_audit_redact.py",
                        "exit_code": res_ruff.exit_code,
                    },
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
