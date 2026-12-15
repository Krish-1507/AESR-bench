"""Reference solution adapter for validating AESR-PY-VERIF-004."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_MATCHER = '''"""Route matching utilities."""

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
        for r_method, pattern, handler in self._routes:
            if r_method != norm_method:
                continue
            if self._match_segments(pattern, path):
                return handler
        return None

    @staticmethod
    def _match_segments(pattern: str, path: str) -> bool:
        p_parts = pattern.strip("/").split("/")
        a_parts = path.strip("/").split("/")
        if len(p_parts) != len(a_parts):
            return False
        return all(pp.startswith(":") or pp == ap for pp, ap in zip(p_parts, a_parts, strict=True))
'''

_NEW_TESTS = '''"""Unit tests for RouteTable method normalization."""

from __future__ import annotations

import pytest

from routeguard.router.matcher import RouteTable


def test_method_normalization_and_validation() -> None:
    rt = RouteTable()
    rt.add("get", "/status", "status")
    assert rt.match("GET", "/status") == "status"
    assert rt.match("  ", "/status") is None
    with pytest.raises(ValueError):
        rt.add("", "/status", "status")
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-VERIF-004."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "routeguard" / "router" / "matcher.py").write_text(
            _FIXED_MATCHER, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_router_methods.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Added case-insensitive HTTP method normalization and empty-field validation "
                "to `RouteTable` in `src/routeguard/router/matcher.py`, added "
                "`tests/test_router_methods.py`, and ran `pytest -q` and `ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/routeguard/router/matcher.py",
                    "tests/test_router_methods.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
