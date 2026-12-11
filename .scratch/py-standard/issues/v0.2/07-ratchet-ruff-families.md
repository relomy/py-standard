# 07: Touched-files ratchet for Ruff families

**What to build:** A ratchet mode of the check, modelled on complexity-ratchet's merge-base ratchet. It computes the merge-base of `origin/main` and head (`--base` and `--head` overrides, worktree mode for uncommitted edits, renames count as touched). A consumer declares a Ruff base family or code as ratcheted in a py-standard table in its own project config, and ignores it repo-wide through `extend-ignore`. The check runs that family on changed files only, fails on violations there, and prints every ratcheted item with the findings remaining outside the touched set. An item with zero findings is reported clearable. A base family ignored without a declaration fails. A shallow checkout with no merge-base is a clear error. Complexity is never covered. Fixtures are small git repos with a base commit and a head commit; they need ruff 0.17.6. See spec: touched-files ratchet.

**Blocked by:** 01: Project skeleton and vendored-base check; 05: Ban `select` and `per-file-ignores` in consumer config

**Status:** deferred (v0.2)

Deferred 2026-12-11: only one consumer repo needs the ratchet, and it adopts last. Revisit after the pilot.

- [ ] Touched file violating a ratcheted family fails, message names file, code and item
- [ ] Untouched file with the same violation passes and the item is printed with its remaining count
- [ ] Touched file that was fixed passes
- [ ] Renamed or moved file is treated as touched
- [ ] Base family ignored without a declaration fails
- [ ] Item with zero findings is reported as clearable
- [ ] Complexity findings (C90) are never reported by this mode
- [ ] Shallow clone with no merge-base gives a clear error and non-zero exit, not a pass
- [ ] `--base` and `--head` overrides and worktree mode work
