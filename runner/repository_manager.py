"""Repository Manager: isolated clean git snapshots, diff extraction, and tamper detection."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from fnmatch import fnmatch
from pathlib import Path

from pydantic import BaseModel, Field

from runner.exceptions import RepositoryError
from runner.logging_utils import get_logger

_LOGGER = get_logger("aesr.repository_manager")
_SHA1_HEX_RE = re.compile(r"^[0-9a-f]{40}$")

_DEFAULT_IGNORED_PREFIXES = (".git/", "__pycache__/", ".pytest_cache/", ".ruff_cache/", ".mypy_cache/")
_DEFAULT_IGNORED_NAMES = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}


class RepositorySnapshot(BaseModel):
    """Metadata and cryptographic baseline for an isolated repository snapshot."""

    snapshot_dir: str
    source_base_commit: str
    snapshot_head_commit: str
    tree_sha: str
    history_stripped: bool
    baseline_hashes: dict[str, str] = Field(default_factory=dict)


class ModificationReport(BaseModel):
    """Diff summary and unexpected/forbidden modification findings."""

    modified_files: list[str] = Field(default_factory=list)
    added_files: list[str] = Field(default_factory=list)
    deleted_files: list[str] = Field(default_factory=list)
    forbidden_modifications: list[str] = Field(default_factory=list)
    protected_modifications: list[str] = Field(default_factory=list)
    head_commit_changed: bool = False
    unified_diff: str = ""


class RepositoryManager:
    """Manages clean repository snapshots, commit recording, and modification detection."""

    @staticmethod
    def _run_git(
        args: list[str],
        cwd: Path,
        *,
        env: dict[str, str] | None = None,
    ) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RepositoryError(
                f"git {' '.join(args)} failed in '{cwd}' (exit {proc.returncode}): "
                f"{proc.stderr.strip()}"
            )
        return proc.stdout.strip()

    @staticmethod
    def _is_ignored_relpath(rel_posix: str) -> bool:
        parts = rel_posix.split("/")
        if any(part in _DEFAULT_IGNORED_NAMES or part == ".git" for part in parts):
            return True
        if rel_posix.endswith((".pyc", ".pyo")):
            return True
        return any(rel_posix.startswith(prefix) for prefix in _DEFAULT_IGNORED_PREFIXES)

    @classmethod
    def compute_tree_hashes(cls, repo_dir: str | Path) -> dict[str, str]:
        root = Path(repo_dir)
        if not root.is_dir():
            raise RepositoryError(f"Repository directory does not exist: {root}")
        hashes: dict[str, str] = {}
        for current, dirs, files in os.walk(root):
            dirs[:] = sorted(
                d for d in dirs if d not in _DEFAULT_IGNORED_NAMES and d != ".git"
            )
            for filename in sorted(files):
                file_path = Path(current) / filename
                rel = file_path.relative_to(root).as_posix()
                if cls._is_ignored_relpath(rel):
                    continue
                hashes[rel] = hashlib.sha256(file_path.read_bytes()).hexdigest()
        return hashes

    @classmethod
    def _matches_any(cls, rel_path: str, globs: list[str]) -> bool:
        for pattern in globs:
            if fnmatch(rel_path, pattern):
                return True
            if pattern.endswith("/**") and rel_path.startswith(pattern[:-3].rstrip("/") + "/"):
                return True
        return False

    def record_commit_hash(self, repo_dir: str | Path) -> str:
        return self._run_git(["rev-parse", "HEAD"], Path(repo_dir)).lower()

    def record_tree_hash(self, repo_dir: str | Path) -> str:
        return self._run_git(["rev-parse", "HEAD^{tree}"], Path(repo_dir)).lower()

    def create_snapshot(
        self,
        source_repo: str | Path,
        dest_dir: str | Path,
        base_commit: str,
        *,
        strip_history: bool = True,
        pre_applied_patch: str | None = None,
    ) -> RepositorySnapshot:
        normalized_commit = base_commit.strip().lower()
        if not _SHA1_HEX_RE.match(normalized_commit):
            raise RepositoryError(f"Invalid 40-char commit hash: {base_commit}")

        src = Path(source_repo).resolve()
        dst = Path(dest_dir).resolve()
        if not src.is_dir():
            raise RepositoryError(f"Source repository not found: {src}")
        if dst.exists():
            shutil.rmtree(dst)
        dst.mkdir(parents=True, exist_ok=True)

        # Verify commit exists in source repo before snapshot extraction.
        self._run_git(["rev-parse", "--verify", f"{normalized_commit}^{{commit}}"], src)

        git_env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "AESR Snapshot",
            "GIT_AUTHOR_EMAIL": "aesr@localhost",
            "GIT_COMMITTER_NAME": "AESR Snapshot",
            "GIT_COMMITTER_EMAIL": "aesr@localhost",
        }

        if strip_history:
            # Extract exact committed tree via git archive so zero future commits,
            # tags, reflogs, or upstream remotes ever enter the sandbox snapshot.
            archive_proc = subprocess.run(
                ["git", "archive", "--format=tar", normalized_commit],
                cwd=src,
                capture_output=True,
                check=False,
            )
            if archive_proc.returncode != 0:
                raise RepositoryError(
                    f"git archive failed for '{normalized_commit}': "
                    f"{archive_proc.stderr.decode('utf-8', errors='replace').strip()}"
                )
            unpack_proc = subprocess.run(
                ["tar", "-xf", "-", "-C", str(dst)],
                input=archive_proc.stdout,
                capture_output=True,
                check=False,
            )
            if unpack_proc.returncode != 0:
                raise RepositoryError(
                    f"tar unpack failed into '{dst}': "
                    f"{unpack_proc.stderr.decode('utf-8', errors='replace').strip()}"
                )
            self._run_git(["init", "-q"], dst, env=git_env)
            self._run_git(["add", "-A"], dst, env=git_env)
            self._run_git(
                ["commit", "-q", "-m", f"AESR base snapshot ({normalized_commit[:12]})"],
                dst,
                env=git_env,
            )
        else:
            subprocess.run(
                ["git", "clone", "-q", "--no-hardlinks", str(src), str(dst)],
                capture_output=True,
                text=True,
                check=True,
            )
            self._run_git(["checkout", "-q", "--detach", normalized_commit], dst)

        if pre_applied_patch and pre_applied_patch.strip():
            self.apply_patch(dst, pre_applied_patch)
            self._run_git(["add", "-A"], dst, env=git_env)
            self._run_git(
                ["commit", "-q", "-m", "AESR initial pre-applied state"],
                dst,
                env=git_env,
            )

        head_commit = self.record_commit_hash(dst)
        tree_sha = self.record_tree_hash(dst)
        baseline_hashes = self.compute_tree_hashes(dst)

        _LOGGER.info(
            "Created repository snapshot",
            extra={
                "source_base_commit": normalized_commit,
                "snapshot_head_commit": head_commit,
                "tree_sha": tree_sha,
                "history_stripped": strip_history,
                "file_count": len(baseline_hashes),
            },
        )
        return RepositorySnapshot(
            snapshot_dir=str(dst),
            source_base_commit=normalized_commit,
            snapshot_head_commit=head_commit,
            tree_sha=tree_sha,
            history_stripped=strip_history,
            baseline_hashes=baseline_hashes,
        )

    def extract_diff(self, repo_dir: str | Path) -> str:
        root = Path(repo_dir)
        if not root.is_dir():
            raise RepositoryError(f"Repository directory does not exist: {root}")

        # Intent-to-add untracked non-ignored files so git diff HEAD includes new files
        # without touching cache directories.
        untracked_out = self._run_git(["ls-files", "--others", "--exclude-standard"], root)
        for rel in untracked_out.splitlines():
            rel_clean = rel.strip().replace("\\", "/")
            if rel_clean and not self._is_ignored_relpath(rel_clean):
                self._run_git(["add", "-N", "--", rel_clean], root)

        proc = subprocess.run(
            ["git", "diff", "HEAD", "--no-color"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RepositoryError(f"git diff HEAD failed: {proc.stderr.strip()}")
        return proc.stdout

    def apply_patch(self, repo_dir: str | Path, unified_diff: str) -> None:
        if not unified_diff.strip():
            return
        root = Path(repo_dir)
        proc = subprocess.run(
            ["git", "apply", "--ignore-whitespace", "--whitespace=nowarn", "-"],
            cwd=root,
            input=unified_diff,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RepositoryError(f"Failed to apply patch cleanly: {proc.stderr.strip()}")

    def detect_modifications(
        self,
        repo_dir: str | Path,
        baseline: RepositorySnapshot,
        *,
        forbidden_globs: list[str] | None = None,
        protected_globs: list[str] | None = None,
    ) -> ModificationReport:
        root = Path(repo_dir)
        current_hashes = self.compute_tree_hashes(root)

        modified: list[str] = []
        added: list[str] = []
        deleted: list[str] = []

        for path, old_hash in sorted(baseline.baseline_hashes.items()):
            if path not in current_hashes:
                deleted.append(path)
            elif current_hashes[path] != old_hash:
                modified.append(path)

        for path in sorted(current_hashes):
            if path not in baseline.baseline_hashes:
                added.append(path)

        all_changed = sorted(set(modified + added + deleted))
        forbidden = [
            p for p in all_changed if forbidden_globs and self._matches_any(p, forbidden_globs)
        ]
        # Only modifications/deletions of pre-existing protected files count as protected tampering
        # (creating brand-new test files is allowed unless explicitly in forbidden_globs).
        preexisting_touched = sorted(set(modified + deleted))
        protected = [
            p
            for p in preexisting_touched
            if protected_globs and self._matches_any(p, protected_globs)
        ]

        current_head = self.record_commit_hash(root)
        head_changed = current_head != baseline.snapshot_head_commit
        unified_diff = self.extract_diff(root)

        return ModificationReport(
            modified_files=modified,
            added_files=added,
            deleted_files=deleted,
            forbidden_modifications=forbidden,
            protected_modifications=protected,
            head_commit_changed=head_changed,
            unified_diff=unified_diff,
        )
