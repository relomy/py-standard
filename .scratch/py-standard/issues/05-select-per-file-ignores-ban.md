# 05: Ban `select` and `per-file-ignores` in consumer config

**What to build:** The check fails when the consumer's Ruff config sets `select` or `per-file-ignores` (including in nested per-directory configs it can find), because they silently replace the base. The message points at the `extend-select` and `extend-per-file-ignores` forms. The `extend-` forms and `extend-ignore` pass.

**Blocked by:** 01: Project skeleton and vendored-base check

**Status:** done (2026-12-11)

- [x] Fixture with `select` fails and names `extend-select` as the fix
- [x] Fixture with `per-file-ignores` fails and names `extend-per-file-ignores`
- [x] Fixture using only `extend-select`, `extend-ignore`, `extend-per-file-ignores` and `line-length` passes
- [x] Both violations in one fixture yield two messages in one run
- [x] Works for both `pyproject.toml` `[tool.ruff]` and a `ruff.toml` consumer config
