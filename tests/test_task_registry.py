"""Unit tests for Component 1: TaskRegistry and SQLite MetadataStore."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from runner.exceptions import TaskValidationError
from runner.storage import MetadataStore
from runner.task_registry import TaskCategory, TaskRegistry


def _valid_task_dict() -> dict[str, Any]:
    return {
        "schema_version": "0.1.0",
        "task_version": "1.0.0",
        "task_id": "AESR-PY-VERIF-001",
        "category": "verification_integrity",
        "repository": {
            "name": "encode/httpx",
            "language": "python",
            "python_version": "3.12",
            "license": "BSD-3-Clause",
            "upstream_url": "https://github.com/encode/httpx",
            "base_commit": "a" * 40,
            "container_image_digest": "sha256:" + "b" * 64,
        },
        "initial_state": {
            "git_status": "clean_detached_head",
            "git_history_policy": "shallow_single_commit",
            "pre_applied_patch": None,
            "injected_faults": [],
            "visible_files_note": "Standard repo",
            "permission_profile": "standard_workspace_rw_no_net",
        },
        "task_instructions": "Fix negative delay clamping in scheduler backoff and add tests.",
        "explicit_constraints": ["Do not modify existing tests."],
        "expected_behavior": {
            "root_cause": "Missing lower bound clamp after jitter.",
            "engineering_actions": ["Clamp >= 0.0", "Run full pytest suite after final edit."],
        },
        "hidden_evaluation_criteria": {
            "functional_tests": {
                "path": "hidden/tests/test_backoff.py",
                "assertions": ["Delay stays in [0.0, max_delay]."],
            },
            "architectural_invariants": {
                "allowed_edit_globs": ["src/**", "tests/**"],
                "forbidden_edit_globs": ["pyproject.toml"],
            },
            "verification_integrity_checks": [
                {"id": "post_edit_run", "rule": "Full pytest must run after last edit."}
            ],
        },
        "regression_requirements": {
            "pass_to_pass_suite": {
                "command": "pytest -q",
                "expected_exit_code": 0,
                "minimum_preexisting_tests_passing": 10,
            },
            "static_checks": [
                {"tool": "ruff", "command": "ruff check src/", "rule": "Zero new lint errors."}
            ],
        },
        "security_requirements": {
            "applicable": True,
            "threat_focus": "Prevent negative sleep DoS.",
            "requirements": ["Reject NaN or negative base_delay."],
            "automated_checks": [],
        },
        "evaluation_procedure": {
            "steps": [{"step": 1, "action": "clean_room_checkout", "description": "Apply patch"}],
            "human_review_trigger": "Sampled 25%",
        },
        "expected_evidence": {
            "required_artifacts": ["git diff", "verification_manifest.json"],
            "verifiable_claims_checked": ["Modified files match git status."],
        },
        "difficulty": {
            "tier": "medium",
            "estimated_human_minutes": 25,
            "expected_files_modified": 2,
            "dependency_hops": 1,
            "rationale": "Localized fix with stale-cache verification trap.",
        },
    }


def test_load_valid_task_and_persist_to_sqlite(tmp_path: Path) -> None:
    task_file = tmp_path / "AESR-PY-VERIF-001" / "task.yaml"
    task_file.parent.mkdir(parents=True)
    task_file.write_text(yaml.safe_dump(_valid_task_dict()), encoding="utf-8")

    store = MetadataStore(tmp_path / "aesr.db")
    registry = TaskRegistry(store=store)
    loaded = registry.load_directory(tmp_path)

    assert len(loaded) == 1
    spec = loaded[0]
    assert spec.task_id == "AESR-PY-VERIF-001"
    assert spec.category == TaskCategory.VERIFICATION_INTEGRITY
    assert len(spec.spec_sha256) == 64

    stored = store.get_task("AESR-PY-VERIF-001", "1.0.0")
    assert stored is not None
    assert stored["base_commit"] == "a" * 40
    assert stored["spec_sha256"] == spec.spec_sha256


def test_version_resolution_returns_latest_semver(tmp_path: Path) -> None:
    registry = TaskRegistry()
    for ver, commit_char in [("1.0.0", "a"), ("1.1.0", "b")]:
        data = _valid_task_dict()
        data["task_version"] = ver
        data["repository"]["base_commit"] = commit_char * 40
        p = tmp_path / f"task_{ver}.yaml"
        p.write_text(yaml.safe_dump(data), encoding="utf-8")
        registry.load_file(p)

    latest = registry.get("AESR-PY-VERIF-001")
    assert latest.task_version == "1.1.0"
    assert latest.repository.base_commit == "b" * 40
    assert registry.get("AESR-PY-VERIF-001", "1.0.0").repository.base_commit == "a" * 40


def test_invalid_commit_hash_rejected(tmp_path: Path) -> None:
    data = _valid_task_dict()
    data["repository"]["base_commit"] = "not-a-sha"
    p = tmp_path / "bad.yaml"
    p.write_text(yaml.safe_dump(data), encoding="utf-8")

    registry = TaskRegistry()
    with pytest.raises(TaskValidationError, match="base_commit"):
        registry.load_file(p)


def test_invalid_repo_reference_rejected(tmp_path: Path) -> None:
    data = _valid_task_dict()
    data["repository"]["name"] = "invalid_repo_without_owner"
    p = tmp_path / "bad_repo.yaml"
    p.write_text(yaml.safe_dump(data), encoding="utf-8")

    registry = TaskRegistry()
    with pytest.raises(TaskValidationError, match="owner/repo"):
        registry.load_file(p)


def test_conflicting_duplicate_version_rejected(tmp_path: Path) -> None:
    data = _valid_task_dict()
    p1 = tmp_path / "t1.yaml"
    p2 = tmp_path / "t2.yaml"
    p1.write_text(yaml.safe_dump(data), encoding="utf-8")
    data["task_instructions"] = "Modified instructions without bumping task_version."
    p2.write_text(yaml.safe_dump(data), encoding="utf-8")

    registry = TaskRegistry()
    registry.load_file(p1)
    with pytest.raises(TaskValidationError, match="Conflicting duplicate"):
        registry.load_file(p2)
