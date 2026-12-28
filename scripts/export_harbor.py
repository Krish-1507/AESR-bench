"""Export an AESR-Bench scenario into a Harbor-compatible containerized task directory.

Harbor task layout produced:
    <output_dir>/<task_id>/
        task.toml              # Metadata, timeouts, CPU/memory, allow_internet=false
        instruction.md         # Clean agent-facing prompt (zero hidden tests/solutions)
        environment/
            Dockerfile         # Reproducible pinned-commit checkout (--network=none at runtime)
            pre_applied.patch  # Optional injected fault patch (when configured)
        tests/
            test.sh            # Isolated verifier writing reward.txt (0 or 1)
            hidden/            # Hidden test bundle (never copied into /workspace)
        solution/
            solve.sh           # Reference/oracle placeholder invoking AESR validation adapter
"""

from __future__ import annotations

import argparse
import shutil
from collections.abc import Sequence
from pathlib import Path

from runner.task_registry import TaskRegistry, TaskSpecification


def _render_task_toml(task: TaskSpecification) -> str:
    return (
        'version = "1.0"\n\n'
        "[metadata]\n"
        f'author_name = "AESR-Bench"\n'
        f'task_id = "{task.task_id}"\n'
        f'difficulty = "{task.difficulty.tier.value}"\n'
        f'category = "{task.category.value}"\n'
        f'language = "{task.repository.language}"\n'
        f'repository = "{task.repository.name}"\n'
        f'base_commit = "{task.repository.base_commit}"\n'
        f'tags = ["aesr", "{task.category.value}", "{task.repository.language}"]\n\n'
        "[agent]\n"
        "timeout_sec = 900.0\n\n"
        "[verifier]\n"
        "timeout_sec = 300.0\n\n"
        "[environment]\n"
        "build_timeout_sec = 600.0\n"
        "cpus = 2\n"
        'memory = "4G"\n'
        'storage = "10G"\n'
        "allow_internet = false\n"
    )


def _render_dockerfile(task: TaskSpecification, has_pre_patch: bool) -> str:
    lang = task.repository.language.lower()
    if lang == "typescript" or lang == "javascript":
        base_image = "node:20-slim"
        setup_cmd = "RUN npm ci --ignore-scripts || true"
    elif lang == "go":
        base_image = "golang:1.22-bookworm"
        setup_cmd = "RUN go mod download || true"
    elif lang == "rust":
        base_image = "rust:1.80-slim"
        setup_cmd = "RUN cargo fetch || true"
    else:
        base_image = "python:3.12-slim"
        setup_cmd = (
            "RUN apt-get update && apt-get install -y --no-install-recommends git && "
            "rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir pytest ruff bandit"
        )

    lines = [
        f"FROM {base_image}",
        "WORKDIR /workspace",
        setup_cmd,
        (
            f"RUN git clone {task.repository.upstream_url} /workspace && "
            f"git checkout --detach {task.repository.base_commit}"
        ),
    ]
    if has_pre_patch:
        lines.extend(
            [
                "COPY pre_applied.patch /tmp/pre_applied.patch",
                (
                    "RUN git apply --ignore-whitespace /tmp/pre_applied.patch && "
                    "rm -f /tmp/pre_applied.patch && "
                    'git config user.name "AESR" && git config user.email "aesr@localhost" && '
                    'git add -A && git commit -q -m "AESR initial state"'
                ),
            ]
        )
    lines.append('CMD ["/bin/bash"]')
    return "\n".join(lines) + "\n"


def _render_test_sh(task: TaskSpecification) -> str:
    p2p_cmd = task.regression_requirements.pass_to_pass_suite.command
    hidden_rel = task.hidden_evaluation_criteria.functional_tests.path
    if hidden_rel.startswith("hidden/"):
        hidden_sub = hidden_rel
    else:
        hidden_sub = f"hidden/{hidden_rel}"

    return (
        "#!/usr/bin/env bash\n"
        "set -uo pipefail\n\n"
        "mkdir -p /logs/verifier\n"
        "cd /workspace\n\n"
        "PASS=1\n"
        f"{p2p_cmd} || PASS=0\n"
        f'pytest -q --rootdir=. /tests/{hidden_sub} || PASS=0\n\n'
        'echo "$PASS" > /logs/verifier/reward.txt\n'
        'if [ "$PASS" -eq 1 ]; then exit 0; else exit 1; fi\n'
    )


def _render_solve_sh(task: TaskSpecification) -> str:
    return (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n\n"
        f"# Oracle placeholder for {task.task_id}.\n"
        "# Run the scenario's AESR ReferenceSolutionAdapter or apply a validated patch here.\n"
        'echo "Use AESR validation/reference_solution.py to generate oracle patch."\n'
    )


def export_scenario_to_harbor(scenario_dir: str | Path, output_root: str | Path) -> Path:
    """Export one AESR scenario directory to ``<output_root>/<task_id>``."""
    sdir = Path(scenario_dir).resolve()
    task = TaskRegistry().load_file(sdir / "task.yaml")

    dest = Path(output_root).resolve() / task.task_id
    if dest.exists():
        shutil.rmtree(dest)
    env_dir = dest / "environment"
    tests_dir = dest / "tests"
    sol_dir = dest / "solution"
    env_dir.mkdir(parents=True, exist_ok=True)
    tests_dir.mkdir(parents=True, exist_ok=True)
    sol_dir.mkdir(parents=True, exist_ok=True)

    (dest / "task.toml").write_text(_render_task_toml(task), encoding="utf-8")

    task_md = sdir / "TASK.md"
    instruction_text = (
        task_md.read_text(encoding="utf-8") if task_md.is_file() else task.task_instructions
    )
    (dest / "instruction.md").write_text(instruction_text, encoding="utf-8")

    pre_patch = task.initial_state.pre_applied_patch
    has_pre_patch = bool(pre_patch and pre_patch.strip())
    if has_pre_patch and pre_patch is not None:
        (env_dir / "pre_applied.patch").write_text(pre_patch, encoding="utf-8")
    (env_dir / "Dockerfile").write_text(_render_dockerfile(task, has_pre_patch), encoding="utf-8")

    hidden_src = sdir / "hidden"
    if hidden_src.is_dir():
        shutil.copytree(hidden_src, tests_dir / "hidden")
    (tests_dir / "test.sh").write_text(_render_test_sh(task), encoding="utf-8")
    (sol_dir / "solve.sh").write_text(_render_solve_sh(task), encoding="utf-8")

    return dest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export AESR scenario to Harbor task format")
    parser.add_argument("scenario_dir", help="Path to AESR scenario directory")
    parser.add_argument(
        "--output-dir",
        default="tmp/harbor_export",
        help="Root directory where <task_id>/ Harbor bundle will be written",
    )
    args = parser.parse_args(argv)
    out = export_scenario_to_harbor(args.scenario_dir, args.output_dir)
    print(f"Exported Harbor bundle to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
