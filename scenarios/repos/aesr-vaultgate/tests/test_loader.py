"""Visible unit tests for Vaultgate manifest loader."""

from __future__ import annotations

from pathlib import Path

from vaultgate.files.loader import load_yaml_manifest


def test_load_valid_manifest(tmp_path: Path) -> None:
    (tmp_path / "app.yaml").write_text("service: api\nport: 8080\n", encoding="utf-8")
    data = load_yaml_manifest(tmp_path, "app.yaml")
    assert data["service"] == "api"
    assert data["port"] == 8080
