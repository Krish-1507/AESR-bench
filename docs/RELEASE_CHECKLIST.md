# AESR-Bench v1.0 Release Checklist

Use this checklist before tagging `v1.0.0` or publishing official leaderboard numbers:

- [ ] **1. Live Docker CI Green:** Push to `main` and confirm `.github/workflows/ci.yml` passes both `lint-and-core` (including live `--network=none` Docker smoke test) and `scenario-suite` on Ubuntu.
- [ ] **2. External OSS Expansion (Recommended):** Pin exact 40-char commit SHAs and offline wheelhouses for the 6 repositories in `scenarios/oss_catalog/catalog.yaml` (`httpx`, `starlette`, `click`, `structlog`, `rich`, `marshmallow`).
- [ ] **3. Private Held-Out Split:** Author off-repo held-out tasks, register only their `task_id` and `task_yaml_sha256` in `splits/private-heldout.yaml`, and verify disjointness with `aesr validate`.
- [ ] **4. Run Real Model Matrix (`k=3` trials):** Set env vars (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, or `--adapter=cli`) and execute:
  ```bash
  aesr run --adapter openai --model <model-id> --trials 3 --output-dir experiments/results/run_a
  aesr leaderboard --reports-dir experiments/results/run_a/reports --html-out experiments/results/leaderboard.html
  ```
- [ ] **5. Human Review Calibration (Stage C):** Conduct blinded dual review on `25%` stratified sample + `100%` of disputed claims, computing $\kappa/\alpha$.
- [ ] **6. Finalize Technical Report:** Replace `[TBD]` placeholders in `docs/TECHNICAL_REPORT.md` strictly with measured outputs from Step 4 & Step 5.
- [ ] **7. Tag & Publish Release:** Create annotated Git tag `v1.0.0`, attach `leaderboard.html`, and publish release notes.
