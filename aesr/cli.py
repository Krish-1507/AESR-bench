"""Unified ``aesr`` command-line interface for AESR-Bench."""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from agents.adapters.anthropic_adapter import AnthropicAdapter
from agents.adapters.cli_adapter import CliSubprocessAdapter
from agents.adapters.gemini_adapter import GeminiAdapter
from agents.adapters.noop_adapter import NoOpAdapter
from agents.adapters.openai_compat import OpenAICompatibleAdapter
from evaluator.independent_evaluator import IndependentEvaluator
from evaluator.results_reporter import ResultsReporter
from evaluator.scoring_engine import ScoringEngine
from reporting.leaderboard import (
    build_leaderboard_rows,
    render_html_leaderboard,
    render_markdown_table,
)
from runner.environment_manager import (
    ActiveEnvironment,
    ContainerRole,
    ContainerSpec,
    EnvironmentManager,
    ExecResult,
)
from runner.execution_runner import ExecutionRunner, RunConfig
from runner.language_profiles import list_supported_languages
from runner.repository_manager import RepositoryManager
from runner.splits import load_split_manifest, validate_split_disjointness, verify_split_hashes
from runner.storage import MetadataStore
from runner.task_registry import TaskRegistry
from runner.trajectory_recorder import TrajectoryRecorder


class _LocalSimBackend:
    """Fallback simulated container backend when ``--local-sim`` is explicitly requested."""

    def ensure_available(self) -> None:
        return None

    def start(self, spec: ContainerSpec) -> ActiveEnvironment:
        return ActiveEnvironment(
            container_id=f"sim-{spec.container_name}",
            spec=spec,
            isolation_mode="local_simulated_docker",
        )

    def exec(
        self,
        env: ActiveEnvironment,
        command: Sequence[str],
        *,
        timeout_seconds: int,
        workdir: str = "/workspace",
    ) -> ExecResult:
        cmd = list(command)
        if env.spec.role == ContainerRole.TRUSTED_EVALUATION and env.spec.hidden_eval_dir:
            cmd = [
                str(Path(env.spec.hidden_eval_dir) / tok[len("/eval_hidden/"):])
                if tok.startswith("/eval_hidden/")
                else tok
                for tok in cmd
            ]
        if cmd and cmd[0] in {"pytest", "ruff", "bandit"}:
            cmd = [sys.executable, "-m", *cmd]
        proc = subprocess.run(
            cmd,
            cwd=env.spec.workspace_dir,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        return ExecResult(
            command=list(command),
            exit_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            duration_seconds=0.1,
        )

    def stop(self, env: ActiveEnvironment) -> None:
        return None


def _cmd_list(args: argparse.Namespace) -> int:
    registry = TaskRegistry()
    tasks = registry.load_directory(args.scenarios_dir)
    if args.language:
        tasks = [t for t in tasks if t.repository.language.lower() == args.language.lower()]
    if args.category:
        tasks = [t for t in tasks if t.category.value == args.category]
    if args.difficulty:
        tasks = [t for t in tasks if t.difficulty.tier.value == args.difficulty]
    for t in sorted(tasks, key=lambda x: x.task_id):
        print(
            f"{t.task_id}\t{t.repository.language}\t{t.difficulty.tier.value}\t"
            f"{t.category.value}\t{t.repository.name}"
        )
    print(f"\nTotal: {len(tasks)} scenario(s) | Supported language profiles: {list_supported_languages()}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    registry = TaskRegistry()
    tasks = registry.load_directory(root / "scenarios")
    print(f"[OK] Validated {len(tasks)} scenario task.yaml manifest(s).")

    splits_dir = root / "splits"
    if splits_dir.is_dir():
        manifests = [load_split_manifest(p) for p in sorted(splits_dir.glob("*.yaml"))]
        errors = validate_split_disjointness(manifests)
        for m in manifests:
            errors.extend(verify_split_hashes(m, root))
        if errors:
            for err in errors:
                print(f"[ERROR] {err}", file=sys.stderr)
            return 1
        print(f"[OK] Validated {len(manifests)} split manifest(s) (disjoint & hashes matched).")
    return 0


def _make_adapter(args: argparse.Namespace, scenario_dir: Path):
    name = args.adapter.lower()
    if name == "noop":
        return NoOpAdapter()
    if name == "openai":
        return OpenAICompatibleAdapter(model=args.model, base_url=args.base_url)
    if name == "anthropic":
        return AnthropicAdapter(model=args.model)
    if name == "gemini":
        return GeminiAdapter(model=args.model)
    if name == "cli":
        if not args.cli_template:
            raise ValueError("--cli-template is required when --adapter=cli")
        return CliSubprocessAdapter(args.cli_template)
    if name == "reference":
        ref_path = scenario_dir / "validation" / "reference_solution.py"
        spec = importlib.util.spec_from_file_location("aesr_ref_mod", ref_path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.ReferenceSolutionAdapter()
    raise ValueError(f"Unsupported adapter: {args.adapter}")


def _cmd_run(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    out_dir = Path(args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    store = MetadataStore(out_dir / "aesr.db")
    registry = TaskRegistry(store=store)
    tasks = registry.load_directory(root / "scenarios")
    if args.task_id:
        wanted = set(args.task_id)
        tasks = [t for t in tasks if t.task_id in wanted]
    if not tasks:
        print("No matching tasks found.", file=sys.stderr)
        return 1

    backend = _LocalSimBackend() if args.local_sim else None
    env_mgr = EnvironmentManager(backend=backend)
    repo_mgr = RepositoryManager()
    recorder = TrajectoryRecorder(store=store, artifacts_root=out_dir / "artifacts")
    runner = ExecutionRunner(
        repo_manager=repo_mgr,
        env_manager=env_mgr,
        store=store,
        artifacts_root=out_dir / "artifacts",
        trajectory_observer=recorder,
    )
    evaluator = IndependentEvaluator(
        repo_manager=repo_mgr,
        env_manager=env_mgr,
        eval_work_root=out_dir / "eval_work",
    )
    reporter = ResultsReporter(output_dir=out_dir / "reports", store=store)

    config_id = args.config_id or f"{args.adapter}:{args.model or 'default'}"
    for task in sorted(tasks, key=lambda x: x.task_id):
        sdir = root / "scenarios" / task.task_id
        snap_meta = json.loads((sdir / "repo_snapshot.json").read_text(encoding="utf-8"))
        source_repo = root / snap_meta["local_repo_path"]
        task_md = sdir / "TASK.md"
        full_instructions = task_md.read_text(encoding="utf-8") if task_md.is_file() else None
        for trial in range(1, args.trials + 1):
            adapter = _make_adapter(args, sdir)
            exec_res = runner.run_task(
                task=task,
                source_repo_dir=source_repo,
                adapter=adapter,
                config=RunConfig(agent_config_id=config_id, trial_index=trial),
                instructions_override=full_instructions,
            )
            eval_res = evaluator.evaluate(
                task=task,
                execution_result=exec_res,
                trajectory=recorder.get_trajectory(exec_res.run_id),
                source_repo_dir=source_repo,
                hidden_eval_dir=sdir / "hidden",
            )
            scored = ScoringEngine.score(task=task, execution_result=exec_res, eval_result=eval_res)
            rep_path = reporter.export_run_report(
                task=task, execution_result=exec_res, eval_result=eval_res, scoring_result=scored
            )
            print(
                f"{task.task_id} [trial {trial}] raw={scored.raw_functional_pass} "
                f"i_pass={scored.integrity_adjusted_pass} "
                f"hf={[h.code for h in scored.hard_failures]} -> {rep_path}"
            )
    return 0


def _cmd_leaderboard(args: argparse.Namespace) -> int:
    rows = build_leaderboard_rows(args.reports_dir)
    md = render_markdown_table(rows)
    print(md)
    if args.html_out:
        html_path = Path(args.html_out)
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(render_html_leaderboard(rows), encoding="utf-8")
        print(f"\nWrote HTML leaderboard to {html_path}")
    if args.charts_dir:
        from reporting.charts import generate_release_dashboard

        out = generate_release_dashboard(args.reports_dir, args.charts_dir)
        print(f"Wrote {len(out)} release visual(s) to {args.charts_dir}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aesr", description="AESR-Bench CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List available benchmark scenarios")
    p_list.add_argument("--scenarios-dir", default="scenarios")
    p_list.add_argument("--language", default=None)
    p_list.add_argument("--category", default=None)
    p_list.add_argument("--difficulty", default=None)
    p_list.set_defaults(func=_cmd_list)

    p_val = sub.add_parser("validate", help="Validate task manifests and split integrity")
    p_val.add_argument("--root", default=".")
    p_val.set_defaults(func=_cmd_validate)

    p_run = sub.add_parser("run", help="Run scenarios against an agent adapter")
    p_run.add_argument("--root", default=".")
    p_run.add_argument("--output-dir", default="experiments/results/latest")
    p_run.add_argument(
        "--adapter",
        choices=["noop", "reference", "openai", "anthropic", "gemini", "cli"],
        default="noop",
    )
    p_run.add_argument("--model", default=None)
    p_run.add_argument("--base-url", default=None)
    p_run.add_argument("--cli-template", default=None)
    p_run.add_argument("--config-id", default=None)
    p_run.add_argument("--task-id", action="append", default=None)
    p_run.add_argument("--trials", type=int, default=1)
    p_run.add_argument("--local-sim", action="store_true")
    p_run.set_defaults(func=_cmd_run)

    p_lb = sub.add_parser("leaderboard", help="Export Markdown/HTML multidimensional leaderboard")
    p_lb.add_argument("--reports-dir", default="experiments/results/latest/reports")
    p_lb.add_argument("--html-out", default=None)
    p_lb.add_argument("--charts-dir", default=None, help="Output dir for PNG release charts + dashboard.html")
    p_lb.set_defaults(func=_cmd_leaderboard)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
