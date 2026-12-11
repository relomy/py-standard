# 04: Toolchain pin check

**What to build:** The check compares ruff, ty and xenon pins with the tag's tested toolchain (ruff 0.17.6, ty 1.3.0, xenon at its currently locked version). It reads both the consumer's `pyproject.toml` specifier and its `uv.lock` locked version, so a loose specifier with a different locked version is caught. Each mismatch is one message naming the tool, the source (spec or lock), the found value and the expected value.

**Blocked by:** 01: Project skeleton and vendored-base check

**Status:** done (2026-12-11)

- [x] Passing fixture with exact pins in both files exits 0
- [x] Wrong ruff version in `pyproject.toml` fails with a message naming tool, found and expected
- [x] Loose specifier whose lock resolves to a different version fails
- [x] Wrong ty version in `uv.lock` fails
- [x] Missing tool in the lock is reported
- [x] Toolchain versions live in one place in py-standard so a tag bump changes one data entry
