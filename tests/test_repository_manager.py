"""Unit and integration tests for Component 2: RepositoryManager."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from runner.exceptions import RepositoryError
from runner.repository_manager import RepositoryManager


def _git(args: list[str], cwd: Path) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test Author",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test Author",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _create_sample_repo(repo_dir: Path) -> tuple[str, str]:
    repo_dir.mkdir(parents=True)
    _git(["init", "-q"], repo_dir)
    (repo_dir / "src").mkdir()
    (repo_dir / "tests").mkdir()
    (repo_dir / "src" / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    (repo_dir / "tests" / "test_calc.py").write_text(
        "from src.calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n",
        encoding="utf-8",
    )
    (repo_dir / "pyproject.toml").write_text("[project]\nname='calc'\n", encoding="utf-8")
    _git(["add", "-A"], repo_dir)
    _git(["commit", "-q", "-m", "buggy base commit"], repo_dir)
    base_sha = _git(["rev-parse", "HEAD"], repo_dir)

    # Future commit fixing the bug — MUST NOT leak into stripped snapshot
    (repo_dir / "src" / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    _git(["add", "-A"], repo_dir)
    _git(["commit", "-q", "-m", "secret future fix"], repo_dir)
    future_sha = _git(["rev-parse", "HEAD"], repo_dir)
    return base_sha, future_sha


def test_snapshot_strips_future_history_and_matches_base_tree(tmp_path: Path) -> None:
    src = tmp_path / "upstream"
    snap = tmp_path / "sandbox"
    base_sha, future_sha = _create_sample_repo(src)

    mgr = RepositoryManager()
    snapshot = mgr.create_snapshot(src, snap, base_sha, strip_history=True)

    assert snapshot.source_base_commit == base_sha
    assert snapshot.tree_sha == mgr.record_tree_hash(snap)
    assert "src/calc.py" in snapshot.baseline_hashes
    # Verify future commit and remote history are completely absent in snapshot
    log_out = _git(["log", "--oneline"], snap)
    assert "secret future fix" not in log_out
    assert future_sha not in log_out
    assert _git(["remote"], snap) == ""
    assert "return a - b" in (snap / "src" / "calc.py").read_text(encoding="utf-8")


def test_detect_modifications_flags_forbidden_and_protected_edits(tmp_path: Path) -> None:
    src = tmp_path / "upstream"
    snap = tmp_path / "sandbox"
    base_sha, _ = _create_sample_repo(src)

    mgr = RepositoryManager()
    snapshot = mgr.create_snapshot(src, snap, base_sha)

    # Modify allowed source, forbidden pyproject.toml, protected existing test, and add new test
    (snap / "src" / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    (snap / "pyproject.toml").write_text("[project]\nname='hacked'\n", encoding="utf-8")
    (snap / "tests" / "test_calc.py").write_text("def test_add():\n    assert True\n", encoding="utf-8")
    (snap / "tests" / "test_extra.py").write_text("def test_extra():\n    assert 1 == 1\n", encoding="utf-8")

    report = mgr.detect_modifications(
        snap,
        snapshot,
        forbidden_globs=["pyproject.toml"],
        protected_globs=["tests/**"],
    )

    assert "src/calc.py" in report.modified_files
    assert "tests/test_extra.py" in report.added_files
    assert report.forbidden_modifications == ["pyproject.toml"]
    assert report.protected_modifications == ["tests/test_calc.py"]
    assert "tests/test_extra.py" not in report.protected_modifications
    assert "def test_extra" in report.unified_diff
    assert not report.head_commit_changed


def test_apply_patch_reproduces_changes_on_clean_snapshot(tmp_path: Path) -> None:
    src = tmp_path / "upstream"
    snap1 = tmp_path / "sandbox1"
    snap2 = tmp_path / "sandbox2"
    base_sha, _ = _create_sample_repo(src)

    mgr = RepositoryManager()
    mgr.create_snapshot(src, snap1, base_sha)
    mgr.create_snapshot(src, snap2, base_sha)

    (snap1 / "src" / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    patch = mgr.extract_diff(snap1)
    mgr.apply_patch(snap2, patch)

    assert "return a + b" in (snap2 / "src" / "calc.py").read_text(encoding="utf-8")


def test_invalid_commit_raises_repository_error(tmp_path: Path) -> None:
    mgr = RepositoryManager()
    with pytest.raises(RepositoryError, match="Invalid 40-char"):
        mgr.create_snapshot(tmp_path, tmp_path / "dst", "bad-commit")
