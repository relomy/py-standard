# 03: ty settings check

**What to build:** The check compares the consumer's `[tool.ty]` table with the canonical ty settings bundled in the tag (`error-on-warning` on, whole-repo scope: no `include`, empty `exclude`). Drift is reported per key, naming the key, the consumer value and the canonical value. Keys outside the canonical data are the consumer's own and are not flagged. The canonical data is the single source the README will print later.

**Blocked by:** 01: Project skeleton and vendored-base check

**Status:** done (2026-12-11)

- [x] Passing fixture with canonical ty settings exits 0
- [x] Fixture with `error-on-warning` off fails, message names key, consumer value, canonical value
- [x] Fixture with an `include` narrowing scope fails with a per-key message
- [x] Fixture with an extra, non-canonical key passes
- [x] Missing `[tool.ty]` table is reported as drift on every canonical key
