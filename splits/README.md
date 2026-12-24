# AESR-Bench Dataset Splits & Contamination Policy

To prevent training-data leakage and reward hacking, AESR separates tasks into three strictly disjoint splits:

1. **`public-dev.yaml` (`public-dev`):** Open calibration tasks for harness debugging, adapter development, and prompt checks. Never report leaderboard claims solely on `public-dev`.
2. **`public-test.yaml` (`public-test`):** Harder open evaluation tasks (including multi-file security, concurrency, and regression traps).
3. **`private-heldout.yaml` (`private-heldout`):** Encrypted / off-repo private task bundle whose task IDs and SHA-256 digests are registered publicly without publishing `TASK.md`, `hidden/` tests, or solutions. Refreshed quarterly with post-cutoff repositories.

## Rules

* **Strict Disjointness:** A `task_id` must never appear in more than one split (`validate_split_disjointness`).
* **Hash Pinning:** Every entry pins `task_yaml_sha256` so silent edits invalidate prior comparisons.
* **No Public Solutions:** Never commit reference solutions for `private-heldout` tasks into any public branch.
