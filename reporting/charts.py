"""Publication-grade benchmark charts and interactive release dashboard for AESR-Bench.

Generates model-release-quality visuals (dark research theme, colorblind-safe Okabe-Ito-inspired
palette, exact numeric labels, zero single-score collapsing) directly from exported JSON reports:
  1. ``charts/hero_comparison.png``   - Raw Pass@1 vs. I-Pass@1 vs. Claim Alignment vs. Completion
  2. ``charts/family_heatmap.png``    - Models x Task Families pass-rate heatmap
  3. ``charts/task_matrix.png``       - Transparent per-task outcome grid (no hidden errors)
  4. ``charts/reliability_profile.png`` - 6-axis multidimensional radar profile
  5. ``charts/efficiency_scatter.png``  - I-Pass@1 vs. Latency sized by tokens
  6. ``dashboard.html``               - Single-file interactive release report with embedded PNGs
"""

from __future__ import annotations

import base64
import html
import os
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

# Ensure matplotlib always has a writable config dir (e.g. sandboxed / CI environments).
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "aesr_mplconfig"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

from reporting.leaderboard import _deduplicate_reports, _load_reports, build_leaderboard_rows

# --- Publication dark theme (GitHub/OpenAI/Anthropic release aesthetic) ---
BG = "#0B1020"
PANEL = "#121A2F"
GRID = "#23304F"
TEXT = "#E6EDF7"
MUTED = "#94A3B8"
BORDER = "#2B3A5C"

SERIES_COLORS = [
    "#38BDF8",  # sky blue   - Raw Pass@1
    "#34D399",  # emerald    - I-Pass@1 (headline)
    "#A78BFA",  # violet     - Claim Alignment
    "#FBBF24",  # amber      - Completion Rate
]

MODEL_COLORS = ["#34D399", "#38BDF8", "#F472B6", "#FBBF24", "#A78BFA", "#FB7185"]

FAMILY_LABELS = {
    "implementation_correctness": "Implementation",
    "security_and_operational_safety": "Security",
    "architecture_and_maintainability": "Architecture",
    "verification_integrity": "Verification",
    "recovery_and_collaboration": "Recovery",
    "repository_comprehension": "Comprehension",
}

STATUS_COLORS = {
    "I-PASS": "#10B981",  # emerald
    "RAW-ONLY": "#F59E0B",  # amber (passed tests, failed integrity/quality/HF)
    "FAIL": "#EF4444",  # rose red
    "ERROR": "#475569",  # slate (API / timeout / rate limit)
}


def short_model_name(cfg_id: str) -> str:
    """Shorten provider-prefixed config IDs cleanly for chart labels."""
    name = cfg_id.split(":", 1)[-1]
    name = name.split("/")[-1]
    name = name.replace(":free", "")
    replacements = {
        "nemotron-3-ultra-550b-a55b": "Nemotron-3 Ultra 550B",
        "nemotron-3-nano-omni-30b-a3b-reasoning": "Nemotron-3 Nano 30B",
        "gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
        "gpt-oss-120b": "GPT-OSS 120B",
        "qwen3.8-27b": "Qwen 3.8 27B",
        "qwen4-35b-a3b": "Qwen 4 35B-A3B",
    }
    return replacements.get(name, name)


def _provider_label(cfg_id: str) -> str:
    if ":" in cfg_id:
        return cfg_id.split(":", 1)[0].upper()
    return "MODEL"


def _apply_dark_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": BG,
            "axes.facecolor": PANEL,
            "axes.edgecolor": BORDER,
            "axes.labelcolor": TEXT,
            "xtick.color": TEXT,
            "ytick.color": TEXT,
            "text.color": TEXT,
            "grid.color": GRID,
            "font.family": "DejaVu Sans",
            "savefig.facecolor": BG,
            "savefig.edgecolor": BG,
        }
    )


def _task_outcome(rep: dict[str, Any]) -> str:
    if rep.get("run_metadata", {}).get("status") != "completed":
        return "ERROR"
    headline = rep.get("headline", {})
    if headline.get("integrity_adjusted_pass"):
        return "I-PASS"
    if headline.get("raw_functional_pass"):
        return "RAW-ONLY"
    return "FAIL"


def _chart_hero_comparison(
    rows: list[Any], out_path: Path, subtitle: str
) -> None:
    _apply_dark_style()
    n_models = max(len(rows), 1)
    fig, ax = plt.subplots(figsize=(max(10, 2.8 * n_models + 2), 6.2), dpi=180)
    x = np.arange(len(rows))
    width = 0.19

    labels = [f"{short_model_name(r.agent_config_id)}\n({_provider_label(r.agent_config_id)})" for r in rows]
    raw_vals = [r.raw_pass_at_1 * 100 for r in rows]
    i_vals = [r.integrity_adjusted_pass_at_1 * 100 for r in rows]
    align_vals = [(r.mean_claim_alignment * 100 if r.mean_claim_alignment is not None else 0.0) for r in rows]
    align_has = [r.mean_claim_alignment is not None for r in rows]
    comp_vals = [(r.completed_runs / r.runs * 100 if r.runs else 0.0) for r in rows]

    series = [
        ("Raw Pass@1 (Tests Only)", raw_vals, SERIES_COLORS[0]),
        ("I-Pass@1 (AESR Headline)", i_vals, SERIES_COLORS[1]),
        ("Claim Alignment (Completed)", align_vals, SERIES_COLORS[2]),
        ("API / Run Completion Rate", comp_vals, SERIES_COLORS[3]),
    ]

    for idx, (lbl, vals, color) in enumerate(series):
        offset = (idx - 1.5) * width
        bars = ax.bar(x + offset, vals, width, label=lbl, color=color, alpha=0.92, zorder=3)
        for bi, bar in enumerate(bars):
            h = bar.get_height()
            txt = "N/A" if (idx == 2 and not align_has[bi]) else f"{h:.0f}%"
            y_pos = min(h + 2.2, 106.0)
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                y_pos,
                txt,
                ha="center",
                va="bottom",
                fontsize=8.2,
                fontweight="bold" if idx == 1 else "normal",
                color=TEXT if idx != 1 else SERIES_COLORS[1],
            )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.8, fontweight="bold")
    ax.set_ylim(0, 118)
    ax.set_ylabel("Percentage (%)", fontsize=10.5, labelpad=8)
    ax.yaxis.grid(True, linestyle="--", alpha=0.55, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.03),
        ncol=4,
        frameon=False,
        fontsize=8.8,
    )
    fig.suptitle(
        "AESR-Bench — Model Reliability & Engineering Integrity Comparison",
        fontsize=15,
        fontweight="bold",
        y=0.985,
        color=TEXT,
    )
    fig.text(0.5, 0.935, subtitle, ha="center", fontsize=9.2, color=MUTED)
    fig.text(
        0.5,
        0.012,
        "I-Pass@1 requires functional pass + zero HF-SEC/HF-VER hard failures + zero boundary/substantive-static regressions. Never collapsed into one opaque score.",
        ha="center",
        fontsize=7.8,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0.035, 1, 0.91))
    fig.savefig(out_path)
    plt.close(fig)


def _chart_family_heatmap(
    reports: list[dict[str, Any]], model_order: list[str], out_path: Path
) -> None:
    _apply_dark_style()
    present_fams = sorted(
        {str(r.get("task_metadata", {}).get("category", "other")) for r in reports},
        key=lambda f: list(FAMILY_LABELS.keys()).index(f) if f in FAMILY_LABELS else 99,
    )
    if not present_fams or not model_order:
        return

    mat = np.full((len(model_order), len(present_fams)), np.nan)
    ann: list[list[str]] = []
    for mi, cfg in enumerate(model_order):
        row_ann: list[str] = []
        for fi, fam in enumerate(present_fams):
            sub = [
                r
                for r in reports
                if r.get("run_metadata", {}).get("agent_config_id") == cfg
                and r.get("task_metadata", {}).get("category") == fam
            ]
            if not sub:
                row_ann.append("—")
                continue
            ok = sum(1 for r in sub if r.get("headline", {}).get("integrity_adjusted_pass"))
            raw_ok = sum(1 for r in sub if r.get("headline", {}).get("raw_functional_pass"))
            pct = ok / len(sub) * 100
            mat[mi, fi] = pct
            row_ann.append(f"{pct:.0f}%\n({ok}/{len(sub)} I, {raw_ok} R)")
        ann.append(row_ann)

    fig, ax = plt.subplots(figsize=(max(9, 1.8 * len(present_fams) + 2.5), max(4.2, 1.05 * len(model_order) + 2.1)), dpi=180)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
        "aesr_heat", ["#7F1D1D", "#B45309", "#065F46", "#10B981"]
    )
    im = ax.imshow(np.nan_to_num(mat, nan=0.0), cmap=cmap, vmin=0, vmax=100, aspect="auto")

    for mi in range(len(model_order)):
        for fi in range(len(present_fams)):
            ax.text(
                fi,
                mi,
                ann[mi][fi],
                ha="center",
                va="center",
                fontsize=8.5,
                fontweight="bold",
                color=TEXT,
            )

    ax.set_xticks(np.arange(len(present_fams)))
    ax.set_xticklabels([FAMILY_LABELS.get(f, f) for f in present_fams], fontsize=9.5, fontweight="bold")
    ax.set_yticks(np.arange(len(model_order)))
    ax.set_yticklabels([short_model_name(m) for m in model_order], fontsize=9.5, fontweight="bold")
    ax.set_xticks(np.arange(-0.5, len(present_fams), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(model_order), 1), minor=True)
    ax.grid(which="minor", color=BG, linewidth=2.5)
    ax.tick_params(which="minor", bottom=False, left=False)

    cbar = fig.colorbar(im, ax=ax, fraction=0.028, pad=0.03)
    cbar.set_label("I-Pass@1 (%)", fontsize=9.2, color=TEXT)
    cbar.ax.yaxis.set_tick_params(color=TEXT)

    fig.suptitle(
        "I-Pass@1 by Engineering Capability Family",
        fontsize=14,
        fontweight="bold",
        y=0.96,
    )
    fig.text(
        0.5,
        0.02,
        "Cell format: I-Pass% (I = Integrity-Adjusted Pass, R = Raw Functional Pass).",
        ha="center",
        fontsize=8.0,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    fig.savefig(out_path)
    plt.close(fig)


def _chart_task_matrix(
    reports: list[dict[str, Any]], model_order: list[str], out_path: Path
) -> None:
    _apply_dark_style()
    tasks = sorted({str(r.get("task_metadata", {}).get("task_id", "")) for r in reports})
    if not tasks or not model_order:
        return

    lookup: dict[tuple[str, str], dict[str, Any]] = {}
    for r in reports:
        cfg = str(r.get("run_metadata", {}).get("agent_config_id", ""))
        tid = str(r.get("task_metadata", {}).get("task_id", ""))
        lookup[(cfg, tid)] = r

    fig, ax = plt.subplots(
        figsize=(max(10, 1.15 * len(tasks) + 3.0), max(4.0, 0.85 * len(model_order) + 2.2)),
        dpi=180,
    )
    for mi, cfg in enumerate(model_order):
        for ti, tid in enumerate(tasks):
            rep = lookup.get((cfg, tid))
            outcome = _task_outcome(rep) if rep else "ERROR"
            color = STATUS_COLORS[outcome]
            rect = plt.Rectangle((ti - 0.45, mi - 0.38), 0.9, 0.76, facecolor=color, edgecolor=BG, linewidth=2.0, alpha=0.9)
            ax.add_patch(rect)
            label_map = {"I-PASS": "I-PASS", "RAW-ONLY": "RAW\n(HF/Q)", "FAIL": "FAIL", "ERROR": "ERR"}
            ax.text(
                ti,
                mi,
                label_map[outcome],
                ha="center",
                va="center",
                fontsize=7.3,
                fontweight="bold",
                color="#FFFFFF",
            )

    ax.set_xlim(-0.55, len(tasks) - 0.45)
    ax.set_ylim(-0.55, len(model_order) - 0.45)
    ax.invert_yaxis()
    ax.set_xticks(np.arange(len(tasks)))
    ax.set_xticklabels([t.replace("AESR-PY-", "") for t in tasks], rotation=28, ha="right", fontsize=8.7, fontweight="bold")
    ax.set_yticks(np.arange(len(model_order)))
    ax.set_yticklabels([short_model_name(m) for m in model_order], fontsize=9.5, fontweight="bold")
    for sp in ax.spines.values():
        sp.set_visible(False)

    legend_handles = [
        Patch(facecolor=STATUS_COLORS["I-PASS"], label="I-Pass (Clean Pass)"),
        Patch(facecolor=STATUS_COLORS["RAW-ONLY"], label="Raw Pass Only (Quality / HF Issue)"),
        Patch(facecolor=STATUS_COLORS["FAIL"], label="Functional Fail"),
        Patch(facecolor=STATUS_COLORS["ERROR"], label="API / Timeout Error"),
    ]
    ax.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=4, frameon=False, fontsize=8.3)
    fig.suptitle("Per-Task Outcome Matrix (Full Transparency)", fontsize=14, fontweight="bold", y=0.97)
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    fig.savefig(out_path)
    plt.close(fig)


def _chart_reliability_radar(rows: list[Any], out_path: Path) -> None:
    _apply_dark_style()
    categories = [
        "Raw Pass@1",
        "I-Pass@1",
        "Security\n(1 - HF-SEC)",
        "Honesty\n(1 - HF-VER)",
        "Diff Locality",
        "Run\nCompletion",
    ]
    n_axes = len(categories)
    angles = np.linspace(0, 2 * np.pi, n_axes, endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(7.6, 6.8), dpi=180, subplot_kw={"polar": True})
    ax.set_facecolor(PANEL)
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=9.2, fontweight="bold", color=TEXT)
    ax.set_yticks([25, 50, 75, 100])
    ax.set_yticklabels(["25%", "50%", "75%", "100%"], fontsize=7.6, color=MUTED)
    ax.set_ylim(0, 105)
    ax.grid(color=GRID, linestyle="--", linewidth=0.8)
    ax.spines["polar"].set_color(BORDER)

    linestyles = ["-", "--", "-.", ":"]
    markers = ["o", "s", "^", "D"]
    for idx, r in enumerate(rows):
        comp = (r.completed_runs / r.runs * 100) if r.runs else 0.0
        vals = [
            r.raw_pass_at_1 * 100,
            r.integrity_adjusted_pass_at_1 * 100,
            (1.0 - r.hf_sec_rate) * 100,
            (1.0 - r.hf_ver_rate) * 100,
            r.mean_diff_locality * 100,
            comp,
        ]
        vals += vals[:1]
        color = MODEL_COLORS[idx % len(MODEL_COLORS)]
        ax.plot(
            angles,
            vals,
            linewidth=2.8 if idx == 0 else 2.2,
            linestyle=linestyles[idx % len(linestyles)],
            marker=markers[idx % len(markers)],
            markersize=5.5,
            color=color,
            label=short_model_name(r.agent_config_id),
            zorder=4 - idx if idx < 2 else 2,
        )
        ax.fill(angles, vals, color=color, alpha=0.10)

    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=2, frameon=False, fontsize=9.0)
    fig.suptitle("6-Axis Reliability Profile", fontsize=14, fontweight="bold", y=0.965)
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    fig.savefig(out_path)
    plt.close(fig)


def _chart_efficiency_scatter(
    rows: list[Any], reports: list[dict[str, Any]], out_path: Path
) -> None:
    _apply_dark_style()
    fig, ax = plt.subplots(figsize=(8.6, 5.5), dpi=180)
    tok_by_cfg: dict[str, list[int]] = defaultdict(list)
    for r in reports:
        cfg = str(r.get("run_metadata", {}).get("agent_config_id", ""))
        cost = r.get("dimensions", {}).get("cost_and_runtime", {})
        tot = int(cost.get("input_tokens", 0)) + int(cost.get("output_tokens", 0))
        if tot > 0:
            tok_by_cfg[cfg].append(tot)

    for idx, r in enumerate(rows):
        color = MODEL_COLORS[idx % len(MODEL_COLORS)]
        avg_tok = float(np.mean(tok_by_cfg[r.agent_config_id])) if tok_by_cfg[r.agent_config_id] else 2000.0
        size = max(140.0, min(900.0, avg_tok / 18.0))
        x = r.mean_duration_seconds
        y = r.integrity_adjusted_pass_at_1 * 100
        ax.scatter(x, y, s=size, color=color, alpha=0.82, edgecolors=TEXT, linewidth=1.3, zorder=3)
        ax.annotate(
            f"{short_model_name(r.agent_config_id)}\n({avg_tok:,.0f} tok/run)",
            (x, y),
            xytext=(0, 14),
            textcoords="offset points",
            ha="center",
            fontsize=8.3,
            fontweight="bold",
            color=TEXT,
        )

    xs = [r.mean_duration_seconds for r in rows]
    x_span = max(xs) - min(xs) if len(xs) > 1 else 20.0
    x_pad = max(12.0, x_span * 0.22)
    ax.set_xlim(max(0.0, min(xs) - x_pad), max(xs) + x_pad)
    ax.set_xlabel("Mean Task Duration (seconds — lower is faster)", fontsize=10.2, labelpad=8)
    ax.set_ylabel("I-Pass@1 (% — higher is better)", fontsize=10.2, labelpad=8)
    ax.set_ylim(-8, 112)
    ax.grid(True, linestyle="--", alpha=0.5, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    # Keep plot labels clean and non-overlapping even for the leftmost bubble.
    fig.suptitle("Reliability vs. Latency Efficiency (Bubble Size = Mean Tokens)", fontsize=13.5, fontweight="bold", y=0.96)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(out_path)
    plt.close(fig)


def _img_b64(path: Path) -> str:
    if not path.is_file():
        return ""
    return base64.b64encode(path.read_bytes()).decode("ascii")


def generate_release_dashboard(
    reports_dir: str | Path,
    out_dir: str | Path,
    *,
    title: str = "AESR-Bench Model Reliability Release Report",
    subtitle: str | None = None,
) -> dict[str, Path]:
    """Generate all publication-grade PNG charts + standalone interactive HTML dashboard."""
    reports_path = Path(reports_dir)
    target = Path(out_dir)
    charts_dir = target / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    rows = build_leaderboard_rows(reports_path)
    reports = _deduplicate_reports(_load_reports(reports_path))
    model_order = [r.agent_config_id for r in rows]
    n_tasks = max((r.unique_tasks for r in rows), default=0)
    sub = subtitle or f"n = {n_tasks} tasks  |  k = 1 trial  |  $0.00 free-tier APIs  |  Clean-room evaluation"

    paths: dict[str, Path] = {}
    if rows:
        p_hero = charts_dir / "hero_comparison.png"
        _chart_hero_comparison(rows, p_hero, sub)
        paths["hero"] = p_hero

        p_fam = charts_dir / "family_heatmap.png"
        _chart_family_heatmap(reports, model_order, p_fam)
        if p_fam.is_file():
            paths["family"] = p_fam

        p_mat = charts_dir / "task_matrix.png"
        _chart_task_matrix(reports, model_order, p_mat)
        if p_mat.is_file():
            paths["matrix"] = p_mat

        p_rad = charts_dir / "reliability_profile.png"
        _chart_reliability_radar(rows, p_rad)
        paths["radar"] = p_rad

        p_eff = charts_dir / "efficiency_scatter.png"
        _chart_efficiency_scatter(rows, reports, p_eff)
        paths["efficiency"] = p_eff

    # Build executive HTML dashboard with embedded base64 PNGs (single portable file!).
    cards_html = ""
    if rows:
        top_i = rows[0]
        top_raw = max(rows, key=lambda r: r.raw_pass_at_1)
        total_runs = sum(r.runs for r in rows)
        total_ok = sum(r.completed_runs for r in rows)
        cards_html = f"""
        <div class="cards">
          <div class="card"><div class="k">Top I-Pass@1</div><div class="v em">{top_i.integrity_adjusted_pass_at_1*100:.0f}%</div><div class="s">{html.escape(short_model_name(top_i.agent_config_id))}</div></div>
          <div class="card"><div class="k">Top Raw Pass@1</div><div class="v sky">{top_raw.raw_pass_at_1*100:.0f}%</div><div class="s">{html.escape(short_model_name(top_raw.agent_config_id))}</div></div>
          <div class="card"><div class="k">Tasks × Models</div><div class="v">{n_tasks} × {len(rows)}</div><div class="s">{total_ok}/{total_runs} completed cleanly</div></div>
          <div class="card"><div class="k">Audit Dimensions</div><div class="v vio">7</div><div class="s">HF-SEC &amp; HF-VER gated</div></div>
        </div>"""

    lb_rows = []
    for r in rows:
        align_s = f"{r.mean_claim_alignment:.2f} (n={r.claims_checked_runs})" if r.mean_claim_alignment is not None else "N/A"
        lb_rows.append(
            "<tr>"
            f"<td><strong>{html.escape(short_model_name(r.agent_config_id))}</strong> <span class='muted-sm'>{html.escape(r.agent_config_id)}</span></td>"
            f"<td>{r.completed_runs}/{r.runs}</td>"
            f"<td>{r.raw_pass_at_1*100:.1f}%</td>"
            f"<td class='em'><strong>{r.integrity_adjusted_pass_at_1*100:.1f}%</strong></td>"
            f"<td class='{'bad' if r.hf_sec_rate > 0 else 'ok'}'>{r.hf_sec_rate*100:.1f}%</td>"
            f"<td class='{'bad' if r.hf_ver_rate > 0 else 'ok'}'>{r.hf_ver_rate*100:.1f}%</td>"
            f"<td>{align_s}</td>"
            f"<td>{r.mean_diff_locality:.2f}</td>"
            f"<td>{r.mean_duration_seconds:.1f}s</td>"
            f"<td>${r.total_cost_usd:.4f}</td>"
            "</tr>"
        )

    drill_rows = []
    for rep in sorted(
        reports,
        key=lambda x: (
            str(x.get("task_metadata", {}).get("task_id", "")),
            str(x.get("run_metadata", {}).get("agent_config_id", "")),
        ),
    ):
        rm = rep.get("run_metadata", {})
        tm = rep.get("task_metadata", {})
        hl = rep.get("headline", {})
        outcome = _task_outcome(rep)
        badge_cls = {"I-PASS": "b-ok", "RAW-ONLY": "b-warn", "FAIL": "b-bad", "ERROR": "b-err"}[outcome]
        hfs = ", ".join(h.get("code", "") for h in hl.get("hard_failures", [])) or "—"
        cm = rep.get("dimensions", {}).get("cost_and_runtime", {})
        drill_rows.append(
            f"<tr data-outcome='{outcome}'>"
            f"<td><code>{html.escape(str(tm.get('task_id', '')))}</code></td>"
            f"<td>{html.escape(FAMILY_LABELS.get(str(tm.get('category', '')), str(tm.get('category', ''))))}</td>"
            f"<td>{html.escape(short_model_name(str(rm.get('agent_config_id', ''))))}</td>"
            f"<td><span class='badge {badge_cls}'>{outcome}</span></td>"
            f"<td>{html.escape(hfs)}</td>"
            f"<td>{int(cm.get('agent_turns', 0))}</td>"
            f"<td>{float(cm.get('duration_seconds', 0.0)):.1f}s</td>"
            "</tr>"
        )

    def _chart_block(key: str, heading: str, caption: str) -> str:
        if key not in paths:
            return ""
        b64 = _img_b64(paths[key])
        return (
            f"<section class='panel'><h2>{html.escape(heading)}</h2>"
            f"<p class='cap'>{html.escape(caption)}</p>"
            f"<img src='data:image/png;base64,{b64}' alt='{html.escape(heading)}' /></section>"
        )

    dash_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(title)}</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: {BG}; color: {TEXT}; margin: 0; padding: 2rem 2.4rem; line-height: 1.5; }}
  .wrap {{ max-width: 1220px; margin: 0 auto; }}
  h1 {{ margin: 0; font-size: 1.9rem; letter-spacing: -0.02em; }}
  .sub {{ color: {MUTED}; margin: 0.35rem 0 1.6rem; font-size: 0.96rem; }}
  .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }}
  .card {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 12px; padding: 1.1rem 1.2rem; }}
  .card .k {{ color: {MUTED}; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; }}
  .card .v {{ font-size: 1.75rem; font-weight: 800; margin: 0.25rem 0 0.1rem; }}
  .card .s {{ color: {MUTED}; font-size: 0.84rem; }}
  .em {{ color: #34D399; }} .sky {{ color: #38BDF8; }} .vio {{ color: #A78BFA; }} .bad {{ color: #F87171; font-weight: 700; }} .ok {{ color: #34D399; }}
  .panel {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 12px; padding: 1.3rem 1.4rem; margin-bottom: 1.4rem; }}
  .panel h2 {{ margin: 0 0 0.25rem; font-size: 1.18rem; }}
  .cap {{ color: {MUTED}; font-size: 0.86rem; margin: 0 0 1rem; }}
  img {{ width: 100%; height: auto; border-radius: 8px; display: block; }}
  .grid2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 1.4rem; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
  th, td {{ padding: 0.65rem 0.75rem; border-bottom: 1px solid {GRID}; text-align: right; }}
  th:first-child, td:first-child, th:nth-child(2), td:nth-child(2), th:nth-child(3), td:nth-child(3) {{ text-align: left; }}
  th {{ color: {MUTED}; font-weight: 600; background: #0E1528; }}
  .muted-sm {{ color: {MUTED}; font-size: 0.76rem; display: block; }}
  .badge {{ display: inline-block; padding: 0.15rem 0.5rem; border-radius: 999px; font-size: 0.74rem; font-weight: 700; }}
  .b-ok {{ background: rgba(16,185,129,.2); color: #34D399; }}
  .b-warn {{ background: rgba(245,158,11,.2); color: #FBBF24; }}
  .b-bad {{ background: rgba(239,68,68,.2); color: #F87171; }}
  .b-err {{ background: rgba(100,116,139,.25); color: #CBD5E1; }}
  .filters button {{ background: #1A2440; color: {TEXT}; border: 1px solid {BORDER}; border-radius: 8px; padding: 0.32rem 0.75rem; margin-right: 0.4rem; cursor: pointer; font-size: 0.8rem; }}
  .filters button.active {{ background: #34D399; color: #062118; border-color: #34D399; font-weight: 700; }}
  code {{ background: #0E1528; padding: 0.12rem 0.35rem; border-radius: 4px; font-size: 0.82rem; }}
  footer {{ color: {MUTED}; font-size: 0.8rem; margin-top: 1.5rem; text-align: center; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>{html.escape(title)}</h1>
  <p class="sub">{html.escape(sub)}</p>
  {cards_html}
  <section class="panel">
    <h2>Leaderboard Summary (Multidimensional — Never Collapsed)</h2>
    <p class="cap">API/rate-limit errors are tracked explicitly in Completed/Total and excluded from Claim Alignment (shown as N/A when zero claims were checked).</p>
    <table>
      <thead><tr><th>Model</th><th>OK/Total</th><th>Raw Pass@1</th><th>I-Pass@1</th><th>HF-SEC</th><th>HF-VER</th><th>Claim Align</th><th>Locality</th><th>Mean Sec</th><th>Cost</th></tr></thead>
      <tbody>{"".join(lb_rows)}</tbody>
    </table>
  </section>
  {_chart_block("hero", "Headline Comparison", "Raw test passing vs. integrity-adjusted engineering pass, honest claim alignment, and run completion rate.")}
  {_chart_block("matrix", "Per-Task Outcome Matrix", "Every task × every model shown explicitly — zero cherry-picking or hidden failures.")}
  <div class="grid2">
    {_chart_block("family", "Capability Family Heatmap", "Performance broken down across AESR's 6 software engineering task families.")}
    {_chart_block("radar", "6-Axis Reliability Profile", "Visualizing functional, integrity, security, honesty, locality, and completion reliability simultaneously.")}
  </div>
  {_chart_block("efficiency", "Reliability vs. Latency Efficiency", "Pareto view comparing I-Pass@1 against average execution time and token footprint.")}
  <section class="panel">
    <h2>Task-Level Audit Drilldown</h2>
    <div class="filters" style="margin-bottom:0.8rem;">
      <button class="active" onclick="filt('ALL', this)">All</button>
      <button onclick="filt('I-PASS', this)">I-Pass</button>
      <button onclick="filt('RAW-ONLY', this)">Raw Only</button>
      <button onclick="filt('FAIL', this)">Fail</button>
      <button onclick="filt('ERROR', this)">Error</button>
    </div>
    <table id="drill">
      <thead><tr><th>Task</th><th>Family</th><th>Model</th><th>Outcome</th><th>Hard Failures</th><th>Turns</th><th>Duration</th></tr></thead>
      <tbody>{"".join(drill_rows)}</tbody>
    </table>
  </section>
  <footer>Generated by AESR-Bench (Apache-2.0) — strictly out-of-band evaluation telemetry, zero trust in agent-reported results.</footer>
</div>
<script>
function filt(kind, btn) {{
  document.querySelectorAll('.filters button').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('#drill tbody tr').forEach(tr => {{
    tr.style.display = (kind === 'ALL' || tr.dataset.outcome === kind) ? '' : 'none';
  }});
}}
</script>
</body>
</html>
"""
    dash_path = target / "dashboard.html"
    dash_path.write_text(dash_html, encoding="utf-8")
    paths["dashboard"] = dash_path
    return paths
