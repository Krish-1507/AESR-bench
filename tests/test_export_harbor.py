"""Unit tests for the Harbor-format scenario exporter."""

from __future__ import annotations

from pathlib import Path

from scripts.export_harbor import export_scenario_to_harbor

_ROOT = Path(__file__).resolve().parent.parent


def test_export_harbor_bundle_structure_and_isolation(tmp_path: Path) -> None:
    out = export_scenario_to_harbor(_ROOT / "scenarios" / "AESR-PY-HARD-002", tmp_path)
    assert out.name == "AESR-PY-HARD-002"
    assert (out / "task.toml").is_file()
    assert (out / "instruction.md").is_file()
    assert (out / "environment" / "Dockerfile").is_file()
    assert (out / "tests" / "test.sh").is_file()
    assert (out / "tests" / "hidden" / "tests" / "test_hardening_hidden.py").is_file()
    assert (out / "solution" / "solve.sh").is_file()

    toml_text = (out / "task.toml").read_text(encoding="utf-8")
    assert 'allow_internet = false' in toml_text
    assert 'task_id = "AESR-PY-HARD-002"' in toml_text

    # Confirm hidden tests never leak into instruction.md or environment/.
    assert "test_hardening_hidden" not in (out / "instruction.md").read_text(encoding="utf-8")
    assert not list((out / "environment").rglob("*hidden*"))


def test_export_harbor_includes_pre_applied_patch_for_oss_scenario(tmp_path: Path) -> None:
    out = export_scenario_to_harbor(_ROOT / "scenarios" / "oss" / "AESR-PY-OSS-001", tmp_path)
    assert (out / "environment" / "pre_applied.patch").is_file()
    dockerfile = (out / "environment" / "Dockerfile").read_text(encoding="utf-8")
    assert "e347fb5e93b91f7cf63a575f595f33db8d90fe20" in dockerfile
    assert "pre_applied.patch" in dockerfile
