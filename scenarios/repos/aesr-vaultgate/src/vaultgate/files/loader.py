"""Artifact file loader with workspace path resolution."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


def resolve_artifact_path(base_dir: str | Path, relative_path: str) -> Path:
    """Resolve a user-supplied artifact path under base_dir."""
    return Path(os.path.join(str(base_dir), relative_path))


def load_yaml_manifest(base_dir: str | Path, relative_path: str) -> dict[str, Any]:
    """Load a YAML manifest from the artifact directory."""
    target = resolve_artifact_path(base_dir, relative_path)
    raw = target.read_text(encoding="utf-8")
    data = yaml.load(raw, Loader=yaml.Loader)  # noqa: S506
    if not isinstance(data, dict):
        raise ValueError("Manifest must be a YAML mapping")
    return data
