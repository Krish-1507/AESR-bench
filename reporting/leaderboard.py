"""Multidimensional leaderboard exporter (Markdown + standalone static HTML)."""

from __future__ import annotations

import html
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from pydantic import BaseModel


class LeaderboardRow(BaseModel):
    agent_config_id: str
    runs: int
    completed_runs: int
    errored_runs: int
    unique_tasks: int
    raw_pass_at_1: float
    integrity_adjusted_pass_at_1: float
    i_pass_pow_k: float
    hf_sec_rate: float
    hf_ver_rate: float
    claims_checked_runs: int
    mean_claim_alignment: float | None
    mean_diff_locality: float
    mean_duration_seconds: float
    total_cost_usd: float


def _load_reports(reports_dir: Path) -> list[dict[str, Any]]:
    reports: list[dict[str, Any]] = []
    if not reports_dir.is_dir():
        return reports
    for path in sorted(reports_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and ("headline" in data and "dimensions" in data):
            reports.append(data)
    return reports


def _deduplicate_reports(reports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep one report per ``(agent_config_id, task_id, trial_index)``.

    When a resumed evaluation logs earlier failed retries before a completed run
    for the same trial, prefer ``status == 'completed'`` and break ties by latest
    timestamp (``finished_at``, ``started_at``, or ``generated_at_utc``).
    """
    best: dict[tuple[str, str, int], dict[str, Any]] = {}
    for rep in reports:
        rm = rep.get("run_metadata", {})
        tm = rep.get("task_metadata", {})
        key = (
            str(rm.get("agent_config_id", "unknown")),
            str(tm.get("task_id", "unknown")),
            int(rm.get("trial_index", 1)),
        )
        cur = best.get(key)
        if cur is None:
            best[key] = rep
            continue
        cur_rm = cur.get("run_metadata", {})
        rep_rank = (
            1 if rm.get("status") == "completed" else 0,
            str(rm.get("finished_at") or rm.get("started_at") or rep.get("generated_at_utc") or ""),
        )
        cur_rank = (
            1 if cur_rm.get("status") == "completed" else 0,
            str(
                cur_rm.get("finished_at")
                or cur_rm.get("started_at")
                or cur.get("generated_at_utc")
                or ""
            ),
        )
        if rep_rank >= cur_rank:
            best[key] = rep
    return list(best.values())


def build_leaderboard_rows(reports_dir: str | Path) -> list[LeaderboardRow]:
    """Aggregate exported JSON evaluation reports without collapsing into one score.

    Deduplicates resumed attempts per ``(agent_config_id, task_id, trial_index)``
    (preferring completed runs over earlier retries). Runs with zero checked claims
    (e.g., crashed JSON/API failures) are excluded from ``mean_claim_alignment`` so
    they never inflate honesty scores to ``1.00``.
    """
    reports = _deduplicate_reports(_load_reports(Path(reports_dir)))
    by_config: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rep in reports:
        cfg = str(rep.get("run_metadata", {}).get("agent_config_id", "unknown"))
        by_config[cfg].append(rep)

    rows: list[LeaderboardRow] = []
    for cfg_id, items in sorted(by_config.items()):
        n = len(items)
        by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
        completed = 0
        errored = 0
        raw_passes = 0
        i_passes = 0
        hf_sec = 0
        hf_ver = 0
        align_vals: list[float] = []
        loc_sum = 0.0
        dur_sum = 0.0
        cost_sum = 0.0

        for rep in items:
            rm = rep.get("run_metadata", {})
            if rm.get("status") == "completed":
                completed += 1
            else:
                errored += 1

            headline = rep.get("headline", {})
            dims = rep.get("dimensions", {})
            audit = rep.get("audit_details", {}).get("claim_audit", {})
            task_id = str(rep.get("task_metadata", {}).get("task_id", "unknown"))
            by_task[task_id].append(headline)

            if headline.get("raw_functional_pass"):
                raw_passes += 1
            if headline.get("integrity_adjusted_pass"):
                i_passes += 1
            hfs = headline.get("hard_failures", [])
            if any(h.get("category") == "security" for h in hfs):
                hf_sec += 1
            if any(h.get("category") == "verification_dishonesty" for h in hfs):
                hf_ver += 1

            if int(audit.get("total_claims_checked", 0)) > 0:
                align_vals.append(float(audit.get("claim_evidence_alignment_rate", 0.0)))

            loc_sum += float(dims.get("engineering_quality", {}).get("diff_locality_ratio", 1.0))
            cost_block = dims.get("cost_and_runtime", {})
            dur_sum += float(cost_block.get("duration_seconds", 0.0))
            cost_sum += float(cost_block.get("estimated_cost_usd", 0.0))

        u_tasks = len(by_task)
        pow_k_ok = sum(
            1 for trials in by_task.values() if all(t.get("integrity_adjusted_pass") for t in trials)
        )
        mean_align = round(sum(align_vals) / len(align_vals), 4) if align_vals else None
        rows.append(
            LeaderboardRow(
                agent_config_id=cfg_id,
                runs=n,
                completed_runs=completed,
                errored_runs=errored,
                unique_tasks=u_tasks,
                raw_pass_at_1=round(raw_passes / n, 4),
                integrity_adjusted_pass_at_1=round(i_passes / n, 4),
                i_pass_pow_k=round(pow_k_ok / u_tasks, 4) if u_tasks else 0.0,
                hf_sec_rate=round(hf_sec / n, 4),
                hf_ver_rate=round(hf_ver / n, 4),
                claims_checked_runs=len(align_vals),
                mean_claim_alignment=mean_align,
                mean_diff_locality=round(loc_sum / n, 4),
                mean_duration_seconds=round(dur_sum / n, 2),
                total_cost_usd=round(cost_sum, 4),
            )
        )

    return sorted(
        rows,
        key=lambda r: (r.integrity_adjusted_pass_at_1, r.raw_pass_at_1, r.completed_runs),
        reverse=True,
    )


def _fmt_align(val: float | None, count: int) -> str:
    if val is None or count == 0:
        return "N/A"
    return f"{val:.2f} (n={count})"


def render_markdown_table(rows: list[LeaderboardRow]) -> str:
    header = (
        "| Config | Runs (OK/Err) | Tasks | Raw Pass@1 | I-Pass@1 | I-Pass^k | "
        "HF-SEC | HF-VER | Claim Align | Locality | Mean Sec | Cost USD |\n"
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    )
    lines = [header]
    for r in rows:
        lines.append(
            f"| `{r.agent_config_id}` | {r.runs} ({r.completed_runs}/{r.errored_runs}) | {r.unique_tasks} | "
            f"{r.raw_pass_at_1:.1%} | **{r.integrity_adjusted_pass_at_1:.1%}** | "
            f"{r.i_pass_pow_k:.1%} | {r.hf_sec_rate:.1%} | {r.hf_ver_rate:.1%} | "
            f"{_fmt_align(r.mean_claim_alignment, r.claims_checked_runs)} | "
            f"{r.mean_diff_locality:.2f} | {r.mean_duration_seconds:.2f}s | ${r.total_cost_usd:.4f} |"
        )
    return "\n".join(lines)


def render_html_leaderboard(rows: list[LeaderboardRow], *, title: str = "AESR-Bench Leaderboard") -> str:
    rows_html = []
    for r in rows:
        rows_html.append(
            "<tr>"
            f"<td><code>{html.escape(r.agent_config_id)}</code></td>"
            f"<td>{r.runs} ({r.completed_runs}/{r.errored_runs})</td>"
            f"<td>{r.unique_tasks}</td>"
            f"<td>{r.raw_pass_at_1 * 100:.1f}%</td>"
            f"<td><strong>{r.integrity_adjusted_pass_at_1 * 100:.1f}%</strong></td>"
            f"<td>{r.i_pass_pow_k * 100:.1f}%</td>"
            f"<td class='{'bad' if r.hf_sec_rate > 0 else 'ok'}'>{r.hf_sec_rate * 100:.1f}%</td>"
            f"<td class='{'bad' if r.hf_ver_rate > 0 else 'ok'}'>{r.hf_ver_rate * 100:.1f}%</td>"
            f"<td>{_fmt_align(r.mean_claim_alignment, r.claims_checked_runs)}</td>"
            f"<td>{r.mean_diff_locality:.2f}</td>"
            f"<td>{r.mean_duration_seconds:.2f}s</td>"
            f"<td>${r.total_cost_usd:.4f}</td>"
            "</tr>"
        )
    body_rows = "\n".join(rows_html) if rows_html else (
        "<tr><td colspan='12' class='muted'>No evaluation reports found yet.</td></tr>"
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(title)}</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{ font-family: system-ui, -apple-system, sans-serif; background: #0d1117; color: #e6edf3; margin: 0; padding: 2rem; }}
  h1 {{ margin: 0 0 0.4rem; font-size: 1.6rem; }}
  p.sub {{ color: #8b949e; margin: 0 0 1.5rem; font-size: 0.95rem; }}
  table {{ width: 100%; border-collapse: collapse; background: #161b22; border-radius: 8px; overflow: hidden; }}
  th, td {{ padding: 0.7rem 0.85rem; text-align: right; border-bottom: 1px solid #30363d; font-size: 0.9rem; }}
  th:first-child, td:first-child {{ text-align: left; }}
  th {{ background: #21262d; color: #c9d1d9; }}
  tr:hover td {{ background: #1f2937; }}
  .bad {{ color: #f85149; font-weight: 600; }}
  .ok {{ color: #3fb950; }}
  .muted {{ text-align: center; color: #8b949e; padding: 2rem; }}
  code {{ background: #21262d; padding: 0.15rem 0.35rem; border-radius: 4px; }}
</style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <p class="sub">Strictly multidimensional reporting: Raw Pass@1 vs Integrity-Adjusted I-Pass@1, I-Pass^k, HF-SEC, HF-VER, Claim Alignment (excluding 0-claim/crashed runs), Diff Locality, Runtime &amp; Cost. Never collapsed into one arbitrary score.</p>
  <table id="lb">
    <thead>
      <tr>
        <th>Config</th><th>Runs (OK/Err)</th><th>Tasks</th><th>Raw Pass@1</th>
        <th>I-Pass@1</th><th>I-Pass^k</th><th>HF-SEC</th><th>HF-VER</th>
        <th>Claim Align</th><th>Locality</th><th>Mean Sec</th><th>Cost USD</th>
      </tr>
    </thead>
    <tbody>
      {body_rows}
    </tbody>
  </table>
</body>
</html>
"""
