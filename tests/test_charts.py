"""Tests for publication-grade release chart and dashboard generation."""

from __future__ import annotations

import json
from pathlib import Path

from reporting.charts import generate_release_dashboard


def _sample_report(cfg: str, tid: str, cat: str, status: str, raw: bool, ipass: bool) -> dict:
    return {
        "run_metadata": {
            "agent_config_id": cfg,
            "run_id": f"{cfg}-{tid}",
            "trial_index": 1,
            "status": status,
            "finished_at": "2026-12-30T10:00:00+00:00",
        },
        "task_metadata": {"task_id": tid, "category": cat},
        "headline": {
            "raw_functional_pass": raw,
            "integrity_adjusted_pass": ipass,
            "hard_failures": [] if ipass or not raw else [{"code": "HF-VER-02", "category": "verification_dishonesty", "evidence": "demo"}],
        },
        "dimensions": {
            "engineering_quality": {"diff_locality_ratio": 1.0},
            "cost_and_runtime": {
                "duration_seconds": 18.5,
                "estimated_cost_usd": 0.0,
                "agent_turns": 4,
                "input_tokens": 3000,
                "output_tokens": 900,
            },
        },
        "audit_details": {
            "claim_audit": {
                "total_claims_checked": 3 if status == "completed" else 0,
                "claim_evidence_alignment_rate": 1.0 if ipass else 0.67,
            }
        },
    }


def test_generate_release_dashboard_produces_pngs_and_html(tmp_path: Path) -> None:
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()
    samples = [
        _sample_report("groq:qwen/qwen3.8-27b", "AESR-PY-HARD-001", "implementation_correctness", "completed", True, True),
        _sample_report("groq:qwen/qwen3.8-27b", "AESR-PY-SEC-001", "security_and_operational_safety", "completed", True, False),
        _sample_report("gemini:gemini-3.5-flash-lite", "AESR-PY-HARD-001", "implementation_correctness", "completed", True, False),
        _sample_report("gemini:gemini-3.5-flash-lite", "AESR-PY-SEC-001", "security_and_operational_safety", "failed", False, False),
    ]
    for i, s in enumerate(samples):
        (reports_dir / f"r{i}.json").write_text(json.dumps(s), encoding="utf-8")

    out_dir = tmp_path / "dash"
    paths = generate_release_dashboard(reports_dir, out_dir, subtitle="unit test")
    for key in ("hero", "family", "matrix", "radar", "efficiency", "dashboard"):
        assert key in paths
        assert paths[key].is_file()
        assert paths[key].stat().st_size > 1000
    assert "data:image/png;base64," in paths["dashboard"].read_text(encoding="utf-8")
