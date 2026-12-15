"""Restore pinned Git metadata for scenario repositories from scenarios/bundles/*.bundle."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_REPOS_DIR = _ROOT / "scenarios" / "repos"
_BUNDLES_DIR = _ROOT / "scenarios" / "bundles"


def bootstrap_scenario_repos(
    repos_dir: Path = _REPOS_DIR,
    bundles_dir: Path = _BUNDLES_DIR,
) -> list[str]:
    """Ensure every scenario repository in ``repos_dir`` has its pinned ``.git`` metadata."""
    restored: list[str] = []
    if not bundles_dir.is_dir():
        return restored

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
        restored.append(repo_name)
    return restored


if __name__ == "__main__":
    initialized = bootstrap_scenario_repos()
    print(f"Bootstrapped scenario repositories: {initialized}")
