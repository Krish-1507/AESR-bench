"""Dataset split manifests and contamination-control validation."""

from __future__ import annotations

import hashlib
from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field


class SplitVisibility(StrEnum):
    PUBLIC_DEV = "public-dev"
    PUBLIC_TEST = "public-test"
    PRIVATE_HELDOUT = "private-heldout"


class SplitEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    task_path: str
    language: str
    category: str
    difficulty: str
    repository: str
    task_yaml_sha256: str | None = None


class SplitManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    split_id: str
    version: str
    visibility: SplitVisibility
    contamination_policy: str
    entries: list[SplitEntry] = Field(default_factory=list)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def load_split_manifest(path: str | Path) -> SplitManifest:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return SplitManifest.model_validate(data)


def validate_split_disjointness(manifests: list[SplitManifest]) -> list[str]:
    """Return error strings if any task_id appears in more than one split."""
    seen: dict[str, str] = {}
    errors: list[str] = []
    for manifest in manifests:
        for entry in manifest.entries:
            prev = seen.get(entry.task_id)
            if prev is not None and prev != manifest.split_id:
                errors.append(
                    f"Contamination violation: '{entry.task_id}' appears in both "
                    f"'{prev}' and '{manifest.split_id}'."
                )
            seen[entry.task_id] = manifest.split_id
    return errors


def verify_split_hashes(manifest: SplitManifest, root_dir: str | Path) -> list[str]:
    """Verify SHA-256 digests of task.yaml files for entries present on disk."""
    root = Path(root_dir)
    errors: list[str] = []
    for entry in manifest.entries:
        if not entry.task_yaml_sha256:
            continue
        task_yaml = root / entry.task_path / "task.yaml"
        if not task_yaml.is_file():
            if manifest.visibility != SplitVisibility.PRIVATE_HELDOUT:
                errors.append(f"Missing task.yaml for '{entry.task_id}': {task_yaml}")
            continue
        actual = sha256_file(task_yaml)
        if actual != entry.task_yaml_sha256:
            errors.append(
                f"Hash mismatch for '{entry.task_id}': expected {entry.task_yaml_sha256}, got {actual}"
            )
    return errors
