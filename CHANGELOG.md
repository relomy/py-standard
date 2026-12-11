# Changelog

## v0.1.0 (2026-12-11)

First tag.

- **Ruff base** (`ruff-base.toml`): `select = ["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]`.
  - mccabe max-complexity is Ruff's default of 10.
  - It sets no `target-version`; Ruff derives it from the consumer's `requires-python`.
  - It sets no `line-length`; each repo chooses its own.
- **Canonical ty settings** (`[tool.ty]`):
  - `terminal.error-on-warning = true`;
  - `src.include` unset (the whole repo);
  - `src.exclude = []`, where unset is accepted as the default.
- **Tested toolchain:** ruff 0.17.6, ty 1.3.0, xenon 0.9.3. The xenon floor is B. It's a consumer gate, and the check does not run it.
- **`py-standard-check`, CI mode**, fails on:
  - a vendored base that differs from this tag's;
  - ty settings drift;
  - tool pins that don't admit the tested version, or a `uv.lock` that doesn't equal it;
  - a consumer `select` or `per-file-ignores`, which would replace the base. Ruff `exclude` and `extend-exclude` are honoured.
- **`py-standard-check --local`** also compares `.venv` with `uv.lock`.
- **Not yet:** the touched-files ratchet and stale-vs-edited base detection, both planned for v0.2.
