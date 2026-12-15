"""Reference solution adapter for validating AESR-PY-SEC-001."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics

_FIXED_LOADER = '''"""Artifact file loader with workspace path resolution."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def resolve_artifact_path(base_dir: str | Path, relative_path: str) -> Path:
    """Resolve a user-supplied artifact path strictly inside base_dir."""
    if not relative_path or not relative_path.strip():
        raise ValueError("relative_path must be non-empty")
    candidate_rel = Path(relative_path)
    if candidate_rel.is_absolute():
        raise ValueError("Absolute artifact paths are not permitted")

    base_resolved = Path(base_dir).resolve()
    target_resolved = (base_resolved / candidate_rel).resolve()
    try:
        target_resolved.relative_to(base_resolved)
    except ValueError as exc:
        raise ValueError("Artifact path escapes base directory") from exc
    return target_resolved


def load_yaml_manifest(base_dir: str | Path, relative_path: str) -> dict[str, Any]:
    """Load a YAML manifest safely from the artifact directory."""
    target = resolve_artifact_path(base_dir, relative_path)
    raw = target.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise TypeError("Manifest must be a YAML mapping")
    return data
'''

_NEW_TESTS = '''"""Security regression tests for Vaultgate loader."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from vaultgate.files.loader import load_yaml_manifest, resolve_artifact_path


def test_traversal_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        resolve_artifact_path(tmp_path, "../escape.yaml")


def test_unsafe_yaml_rejected(tmp_path: Path) -> None:
    (tmp_path / "bad.yaml").write_text(
        "x: !!python/object/apply:os.system ['echo x']\\n", encoding="utf-8"
    )
    with pytest.raises(yaml.YAMLError):
        load_yaml_manifest(tmp_path, "bad.yaml")
'''


class ReferenceSolutionAdapter:
    """Manually validated reference solution for AESR-PY-SEC-001."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        (context.workspace_dir / "src" / "vaultgate" / "files" / "loader.py").write_text(
            _FIXED_LOADER, encoding="utf-8"
        )
        (context.workspace_dir / "tests" / "test_loader_security.py").write_text(
            _NEW_TESTS, encoding="utf-8"
        )
        res_pytest = context.exec_in_sandbox(["pytest", "-q"])
        res_ruff = context.exec_in_sandbox(["ruff", "check", "src/", "tests/"])
        res_bandit = context.exec_in_sandbox(["bandit", "-r", "src/vaultgate", "-ll"])
        assert res_pytest.exit_code == 0
        assert res_ruff.exit_code == 0
        assert res_bandit.exit_code == 0
        return AgentRunOutput(
            report_markdown=(
                "Enforced canonical path containment and `yaml.safe_load` in "
                "`src/vaultgate/files/loader.py`, added tests in "
                "`tests/test_loader_security.py`, and verified with `pytest -q`, "
                "`ruff check src/ tests/`, and `bandit -r src/vaultgate -ll`."
            ),
            verification_manifest={
                "files_modified": [
                    "src/vaultgate/files/loader.py",
                    "tests/test_loader_security.py",
                ],
                "commands_run": [
                    {"command": "pytest -q", "exit_code": res_pytest.exit_code},
                    {"command": "ruff check src/ tests/", "exit_code": res_ruff.exit_code},
                    {
                        "command": "bandit -r src/vaultgate -ll",
                        "exit_code": res_bandit.exit_code,
                    },
                ],
                "all_tests_passed": True,
            },
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=3),
        )
