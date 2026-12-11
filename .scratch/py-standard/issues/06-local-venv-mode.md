# 06: Local mode: `.venv` versus `uv.lock`

**What to build:** A local mode of the check that, in addition to the CI-mode checks, compares the versions of ruff, ty and xenon installed in the consumer's `.venv` with those in `uv.lock`. It says which tool differs and by how much, and reports a `.venv` that is missing tools or absent. CI mode never needs a `.venv`.

**Blocked by:** 04: Toolchain pin check

**Status:** done (2026-12-11)

- [x] CI mode passes on a fixture with no `.venv`
- [x] Local mode passes when `.venv` matches the lock
- [x] Local mode fails when an installed tool version differs, naming tool, installed and locked versions
- [x] Local mode fails on a `.venv` missing a tool, naming the tool
- [x] Local mode fails clearly when there is no `.venv`
- [x] The message suggests running `uv sync`
