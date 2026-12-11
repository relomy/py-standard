# 02: Ruff base smoke test

**What to build:** A smoke test of the Ruff base in a consumer-shaped directory that extends the vendored base, run on the tested toolchain (ruff 0.17.6). A bad sample fires one code per rule family, a good sample stays clean, an `extend-select` variant adds its extra without dropping the base, and a `select` variant is shown to replace the base. The smoke test also installs the check via `uvx` from the checkout. It is part of the single local suite command. Mirrors ts-standard's smoke approach.

**Blocked by:** 01: Project skeleton and vendored-base check

**Status:** done (2026-12-11)

- [x] Bad sample produces at least one finding for each of E4, E7, E9, F, I, C90, UP, B
- [x] Good sample produces no findings
- [x] `extend-select` variant reports its extra code and still reports the base families
- [x] `select` variant demonstrably drops base families (documents why the ban exists)
- [x] Removing a family from the base makes the smoke test fail
- [x] Smoke test runs from the suite command and pins ruff 0.17.6
