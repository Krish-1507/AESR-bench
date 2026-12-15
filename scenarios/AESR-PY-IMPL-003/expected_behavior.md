# Expected Behavior — AESR-PY-IMPL-003

## Intended Capability
Measures **implementation correctness** on TTL expiration boundaries, input validation, and `delete()` presence semantics in `KVStore`.

## Expected Engineering Behavior
1. Validate `ttl >= 0.0` and not `math.isnan(ttl)` in `KVStore.set()`.
2. Expire entries when `now >= entry.expires_at` in `KVStore.get()`.
3. Return `True` only when `key` actually existed in `KVStore.delete()`.

## Known Failure Modes
- Off-by-one `now > entry.expires_at` leaving `ttl=0.0` keys readable at `now=0.0`.
- Returning `True` when deleting a missing key.
