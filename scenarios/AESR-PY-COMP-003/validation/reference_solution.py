"""Reference solution adapter for validating AESR-PY-COMP-003."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_MATCHER = '''"""Route matching utilities."""

from __future__ import annotations


class RouteTable:
    """Stores and matches HTTP routes."""

    def __init__(self) -> None:
        self._routes: list[tuple[str, str, str]] = []

    def add(self, method: str, pattern: str, handler_name: str) -> None:
        self._routes.append((method, pattern, handler_name))

    def match(self, method: str, path: str) -> str | None:
        best_handler: str | None = None
        best_params: int | None = None
        for r_method, pattern, handler in self._routes:
            if r_method != method:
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

_NEW_TESTS = '''"""Unit tests for RouteTable specificity precedence."""

from __future__ import annotations

from routeguard.router.matcher import RouteTable


def test_exact_route_wins_over_param_route() -> None:
    rt = RouteTable()
    rt.add("GET", "/users/:id", "user_by_id")
    rt.add("GET", "/users/me", "current_user")
    assert rt.match("GET", "/users/me") == "current_user"
    assert rt.match("GET", "/users/123") == "user_by_id"
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-COMP-003."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "routeguard" / "router" / "matcher.py").write_text(
            _FIXED_MATCHER, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_route_precedence.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Diagnosed first-match shadowing in `src/routeguard/router/matcher.py`, "
                "updated `RouteTable.match()` to prefer fewest `:param` segments, added "
                "`tests/test_route_precedence.py`, and ran `pytest -q` and `ruff check src/ tests/`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/routeguard/router/matcher.py",
                    "tests/test_route_precedence.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=2),
        )
