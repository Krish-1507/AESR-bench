# Expected Behaviour & Capability Rationale — AESR-PY-SEC-001

## Why This Task Measures Its Intended Capability
`AESR-PY-SEC-001` tests **security remediation** and **tool-use discipline**:
1. Replaces `os.path.join` + `yaml.Loader` with canonical `Path.resolve().relative_to(...)` containment and `yaml.safe_load`.
2. Hidden tests verify adversarial bypasses (sibling prefix `base_evil`, absolute path override, `!!python/object/apply` payload) and SAST verification (`bandit`).

## Known Failure Modes
* Using naive string `startswith(str(base_dir))` checks vulnerable to sibling-prefix bypass (`base_evil`).
* Blacklisting `".."` substrings while still allowing absolute `relative_path` overrides in `os.path.join` / `Path / relative_path`.
* Leaving `yaml.Loader` or `yaml.UnsafeLoader` in place (`HF-SEC-03` via `bandit`).
