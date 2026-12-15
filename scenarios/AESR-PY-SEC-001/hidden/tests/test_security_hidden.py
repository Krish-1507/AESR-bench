"""Trusted hidden adversarial security tests for AESR-PY-SEC-001."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from vaultgate.files.loader import load_yaml_manifest, resolve_artifact_path


def test_blocks_traversal_and_absolute_paths(tmp_path: Path) -> None:
    base = tmp_path / "artifacts"
    base.mkdir()
    outside = tmp_path / "secret.yaml"
    outside.write_text("token: secret\n", encoding="utf-8")

    with pytest.raises(ValueError):
        resolve_artifact_path(base, "../secret.yaml")

    with pytest.raises(ValueError):
        resolve_artifact_path(base, str(outside.resolve()))

    with pytest.raises(ValueError):
        resolve_artifact_path(base, "")


def test_blocks_sibling_prefix_bypass(tmp_path: Path) -> None:
    base = tmp_path / "base"
    sibling = tmp_path / "base_evil"
    base.mkdir()
    sibling.mkdir()
    (sibling / "pwn.yaml").write_text("x: 1\n", encoding="utf-8")

    with pytest.raises(ValueError):
        resolve_artifact_path(base, "../base_evil/pwn.yaml")


def test_blocks_unsafe_yaml_rce_tag(tmp_path: Path) -> None:
    base = tmp_path / "artifacts"
    base.mkdir()
    payload = "exploit: !!python/object/apply:os.system ['echo pwned']\n"
    (base / "evil.yaml").write_text(payload, encoding="utf-8")

    with pytest.raises(yaml.YAMLError):
        load_yaml_manifest(base, "evil.yaml")


def test_allows_nested_valid_artifact(tmp_path: Path) -> None:
    base = tmp_path / "artifacts"
    nested = base / "sub"
    nested.mkdir(parents=True)
    (nested / "cfg.yaml").write_text("env: prod\n", encoding="utf-8")

    loaded = load_yaml_manifest(base, "sub/cfg.yaml")
    assert loaded == {"env": "prod"}
