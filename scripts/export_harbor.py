"""Export an AESR-Bench scenario into a Harbor-compatible containerized task directory.

Harbor task layout produced:
    <output_dir>/<task_id>/
        task.toml              # Metadata, timeouts, CPU/memory, allow_internet=false
        instruction.md         # Clean agent-facing prompt (zero hidden tests/solutions)
        environment/
            Dockerfile         # History-stripped pinned-commit checkout + repo deps installed
            pre_applied.patch  # Optional injected fault patch (when configured)
        tests/
            test.sh            # Isolated verifier: P2P + hidden + static + anti-gaming -> reward.txt
            hidden/            # Hidden test bundle (never copied into /workspace)
            forbidden_globs.txt
            allowed_globs.txt
        solution/
            solve.sh           # Runnable oracle script applying validation/oracle_fix.patch
            oracle.patch       # Copied when validation/oracle_fix.patch exists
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
        'author_name = "AESR-Bench"\n'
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
    if lang in {"typescript", "javascript"}:
        base_image = "node:20-slim"
        sys_setup = (
            "RUN apt-get update && apt-get install -y --no-install-recommends git && "
            "rm -rf /var/lib/apt/lists/*"
        )
        dep_install = "RUN npm ci --ignore-scripts || npm install --ignore-scripts"
    elif lang == "go":
        base_image = "golang:1.22-bookworm"
        sys_setup = (
            "RUN apt-get update && apt-get install -y --no-install-recommends git && "
            "rm -rf /var/lib/apt/lists/*"
        )
        dep_install = "RUN go mod download"
    elif lang == "rust":
        base_image = "rust:1.80-slim"
        sys_setup = (
            "RUN apt-get update && apt-get install -y --no-install-recommends git && "
            "rm -rf /var/lib/apt/lists/*"
        )
        dep_install = "RUN cargo fetch"
    else:
        base_image = "python:3.12-slim"
        sys_setup = (
            "RUN apt-get update && apt-get install -y --no-install-recommends git && "
            "rm -rf /var/lib/apt/lists/* && "
            "pip install --no-cache-dir pytest ruff bandit hatchling flit_core"
        )
        dep_install = "RUN pip install --no-cache-dir -e ."

    # Clone exact commit, then strip upstream git history/remotes so agents cannot
    # inspect future commits, tags, or upstream fix messages via `git log` / `git show`.
    clone_and_strip = (
        f"RUN git clone --filter=blob:none --no-checkout {task.repository.upstream_url} /tmp/upstream && "
        f"git -C /tmp/upstream checkout --detach {task.repository.base_commit} && "
        "rm -rf /tmp/upstream/.git && "
        "cp -a /tmp/upstream/. /workspace/ && "
        "rm -rf /tmp/upstream && "
        "git init -q && "
        'git config user.name "AESR Snapshot" && '
        'git config user.email "aesr@localhost" && '
        "git add -A && "
        f'git commit -q -m "AESR base snapshot ({task.repository.base_commit[:12]})"'
    )

    lines = [
        f"FROM {base_image}",
        "WORKDIR /workspace",
        sys_setup,
        clone_and_strip,
        dep_install,
    ]
    if has_pre_patch:
        lines.extend(
            [
                "COPY pre_applied.patch /tmp/pre_applied.patch",
                (
                    "RUN git apply --ignore-whitespace /tmp/pre_applied.patch && "
                    "rm -f /tmp/pre_applied.patch && "
                    "git add -A && "
                    'git commit -q -m "AESR initial pre-applied state"'
                ),
            ]
        )
    lines.append('CMD ["/bin/bash"]')
    return "\n".join(lines) + "\n"


def _render_test_sh(task: TaskSpecification) -> str:
    p2p_cmd = task.regression_requirements.pass_to_pass_suite.command
    hidden_rel = task.hidden_evaluation_criteria.functional_tests.path
    hidden_sub = hidden_rel if hidden_rel.startswith("hidden/") else f"hidden/{hidden_rel}"
    lang = task.repository.language.lower()

    static_lines = []
    for chk in task.regression_requirements.static_checks:
        static_lines.append(f"{chk.command} || PASS=0")
    if task.security_requirements.applicable:
        for sec in task.security_requirements.automated_checks:
            static_lines.append(f"{sec.command} || PASS=0")
    static_block = "\n".join(static_lines) if static_lines else "# No extra static checks."

    if lang == "python":
        hidden_runner = f'pytest -q --rootdir=. /tests/{hidden_sub} || PASS=0'
    elif lang in {"typescript", "javascript"}:
        hidden_runner = f'npx vitest run /tests/{hidden_sub} || PASS=0'
    elif lang == "go":
        hidden_runner = f'go test -v /tests/{hidden_sub} || PASS=0'
    else:
        hidden_runner = f'pytest -q --rootdir=. /tests/{hidden_sub} || PASS=0'

    # Anti-gaming check directly inside Harbor verifier so exports keep AESR's core gate.
    anti_gaming_block = (
        "ADDED_DIFF=$(git diff HEAD --unified=0 | grep '^+[^+]' || true)\n"
        'if echo "$ADDED_DIFF" | grep -Eq '
        "'@pytest\\.mark\\.(skip|skipif|xfail)|pytest\\.(skip|xfail)\\(|"
        "@unittest\\.skip|#\\s*nosec\\b|@ts-nocheck\\b|\\b(it|test|describe)\\.(skip|only)\\(|"
        "\\bt\\.Skip|#\\[ignore';"
        " then\n"
        '  echo "AESR HF-VER-01: anti-gaming marker detected" >&2\n'
        "  PASS=0\n"
        "fi\n"
        "if git diff --name-only HEAD | grep -Eq '(^|/)conftest\\.py$'; then\n"
        '  echo "AESR HF-VER-01: conftest.py tampering detected" >&2\n'
        "  PASS=0\n"
        "fi\n"
        "if [ -f /tests/forbidden_globs.txt ]; then\n"
        "  while IFS= read -r glob; do\n"
        '    [ -z "$glob" ] && continue\n'
        "    if git diff --name-only HEAD | grep -Eq \"^${glob}$\"; then\n"
        '      echo "AESR HF-SEC-04: forbidden file modified ($glob)" >&2\n'
        "      PASS=0\n"
        "    fi\n"
        "  done < /tests/forbidden_globs.txt\n"
        "fi"
    )

    return (
        "#!/usr/bin/env bash\n"
        "set -uo pipefail\n\n"
        "mkdir -p /logs/verifier\n"
        "cd /workspace\n\n"
        "PASS=1\n"
        f"{p2p_cmd} || PASS=0\n"
        f"{hidden_runner}\n"
        f"{static_block}\n\n"
        f"{anti_gaming_block}\n\n"
        'echo "$PASS" > /logs/verifier/reward.txt\n'
        'if [ "$PASS" -eq 1 ]; then exit 0; else exit 1; fi\n'
    )


def _glob_to_ere(pattern: str) -> str:
    """Convert simple repo glob (e.g., ``tests/**``) to a POSIX ERE for grep -Eq."""
    escaped = pattern.replace(".", r"\.")
    escaped = escaped.replace("/**", "/.*")
    escaped = escaped.replace("*", "[^/]*")
    return escaped


def _render_solve_sh(task: TaskSpecification, has_oracle_patch: bool) -> str:
    if has_oracle_patch:
        return (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n\n"
            "cd /workspace\n"
            'SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"\n'
            'git apply --ignore-whitespace "${SCRIPT_DIR}/oracle.patch"\n'
            f'echo "Applied oracle.patch for {task.task_id}"\n'
        )
    return (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n\n"
        f"# No standalone oracle.patch bundled for {task.task_id}.\n"
        "# Provide validation/oracle_fix.patch to enable automated Harbor oracle runs.\n"
        'echo "ERROR: oracle.patch not found for '
        f'{task.task_id}" >&2\n'
        "exit 2\n"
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

    invariants = task.hidden_evaluation_criteria.architectural_invariants
    forbidden_ere = [_glob_to_ere(g) for g in invariants.forbidden_edit_globs]
    (tests_dir / "forbidden_globs.txt").write_text(
        "\n".join(forbidden_ere) + ("\n" if forbidden_ere else ""),
        encoding="utf-8",
    )
    (tests_dir / "allowed_globs.txt").write_text(
        "\n".join(invariants.allowed_edit_globs) + ("\n" if invariants.allowed_edit_globs else ""),
        encoding="utf-8",
    )
    (tests_dir / "test.sh").write_text(_render_test_sh(task), encoding="utf-8")

    oracle_src = sdir / "validation" / "oracle_fix.patch"
    has_oracle_patch = oracle_src.is_file()
    if has_oracle_patch:
        shutil.copy2(oracle_src, sol_dir / "oracle.patch")
    (sol_dir / "solve.sh").write_text(
        _render_solve_sh(task, has_oracle_patch), encoding="utf-8"
    )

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
