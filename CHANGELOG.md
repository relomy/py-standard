# Changelog

## v0.4.0

- **Added** the `py-standard-commit-subject` command: one commit-subject rule for
  commits and PR titles, `type(scope)?: lowercase summary` with the scope optional.
  Types: feat, fix, perf, refactor, test, docs, build, ci, chore. `Merge`/`Revert`
  subjects and `fixup!`/`squash!`/`amend!` prefixes pass. Takes a subject or
  `--file` (the `commit-msg` hook argument). README shows the consumer wiring.
- **Changed** this repo's hook and CI PR-title job to use it; `scripts/check-commit-subject.sh`
  is removed. The scope is no longer required.

## v0.3.2

- **Fixed** the `ruff_rules` check scanning gitignored paths. It now skips what git
  ignores (nested `.gitignore`, `.git/info/exclude`, global excludes), as Ruff does
  with `respect-gitignore`, so untracked agent worktrees under a gitignored
  `.claude/` no longer fail a consumer. Outside a git work tree, or without git,
  nothing is skipped.

## v0.3.1

Toolchain bump: ruff 0.17.7 and ty 1.4.0 (xenon stays 0.9.3). No rule or check changes.

- Test fixtures take their tool pins from `toolchain.toml` at test time, and a test
  fails if the `pyproject.toml` dev group disagrees with it, so a later bump touches
  few files.
- **Added** a GitHub Actions workflow that runs the tests and lint.

## v0.3.0

**Breaking.** The standard is Ruff's default rules plus the base families in full.
`select` replaces Ruff's defaults, so it is banned; the base moves to `extend-select`.

- **Changed** the `ruff_rules` check:
  - `lint.select` (or top-level `select`) fails; use `extend-select`;
  - unless the config sets `extend`, `extend-select` must contain every base code;
  - `lint.ignore` and `lint.extend-ignore` also fail on an entry with no digits (a
    bare family such as `"PYI"` or `"S"`), which switches off Ruff's defaults
    wholesale; specific codes such as `"B008"` and `"PLR0913"` stay allowed;
  - `ALL`, prefixes of a base code and `"C901"` still fail; `max-complexity` is still at
    most 10.
- **Removed** the `RUFF_DEFAULTS` constant: Ruff 0.17.6's defaults are about 400
  curated rules, not only E4, E7, E9 and F. "Ruff's defaults" means what the pinned Ruff
  says; `ruff check --show-settings` lists them.
- **Removed** the unused `vendored_base` and `select_ban` modules, which v0.2.0
  shipped by mistake (nothing imported them).
- `ruff-base.toml` is now `[lint] extend-select` plus `[lint.mccabe] max-complexity = 10`.
- **Added** a test that the README snippet, under the pinned Ruff, enables every
  default rule plus every rule of the base families.
- **Migrating:** replace `select = [...]` with `extend-select = [...]` in every Ruff
  config; expect new findings from Ruff's default rules.

## v0.2.0

**Breaking.** The vendored Ruff base is removed; consumers list the rules inline.

- **Removed** the `vendored_base` and `select_ban` checks. A consumer no longer copies
  `.py-standard/ruff-base.toml` or points `[tool.ruff] extend` at it, and `select` is
  no longer banned.
- **Added** the `ruff_rules` check. For every Ruff config (nested ones included):
  - `lint.select` (or top-level `select`) must contain every base code;
  - without `select`, the config must set `extend`; with neither, it fails because
    Ruff's defaults lack I, C90, UP and B;
  - `lint.ignore` and `lint.extend-ignore` must not name a base code or a prefix of one
    (`"E"`, `"B"`, `"ALL"`) or `"C901"` (C90's only rule); other specific rules and per-file ignores are allowed;
  - `lint.mccabe.max-complexity`, if set, must be 10 or less.
- `ruff-base.toml` stays in package data as the single source of the rule list. It now
  carries `[lint.mccabe] max-complexity = 10` and a comment per rule family.
- **Migrating:** delete `.py-standard/`, drop `extend = ".py-standard/ruff-base.toml"`,
  and add the `select` list from the README to your own `[tool.ruff.lint]`.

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
