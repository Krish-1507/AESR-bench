"""Session-level pytest setup ensuring scenario repos have pinned Git metadata."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest


@pytest.fixture(scope="session", autouse=True)
def _ensure_scenario_repo_git_metadata() -> None:
    root = Path(__file__).resolve().parent.parent
    repos_dir = root / "scenarios" / "repos"
    bundles_dir = root / "scenarios" / "bundles"
    if not bundles_dir.is_dir():
        return

    for bundle_path in sorted(bundles_dir.glob("*.bundle")):
        repo_name = bundle_path.stem
        target_repo = repos_dir / repo_name
        git_dir = target_repo / ".git"
        if git_dir.is_dir():
            continue
        target_repo.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_clone = Path(tmp_dir) / repo_name
            subprocess.run(
                ["git", "clone", "-c", "core.autocrlf=false", "-q", str(bundle_path), str(tmp_clone)],
                check=True,
            )
            shutil.copytree(tmp_clone / ".git", git_dir)
