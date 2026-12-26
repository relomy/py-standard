# py-standard

Shared Python lint baseline: a Ruff base, canonical ty settings, a tested
toolchain, and `py-standard-check`, the command that keeps a consumer repo on
them. It is a git repo consumed by tag, not a published package. See
`docs/spec.md` for the design.

All rights reserved. This repository is public so it can be installed without
credentials, but it carries no license and grants no open-source rights.
Contributions are not accepted.

## Contents

- `src/py_standard/data/ruff-base.toml`: the Ruff base, the single source for the
  rule list. A consumer lists those codes in its own Ruff config.
- `src/py_standard/data/toolchain.toml`: the tested tool versions for this tag.
- `src/py_standard/ty_settings.py`: the canonical `[tool.ty]` settings. ty cannot
  inherit config, so the check compares the consumer's table with these.
- `src/py_standard/checks/`: one module per failure family; `py-standard-check`
  runs them all.
- `docs/rollout.md`: how to release a toolchain bump and roll it out to consumers.
- `README.md`: install, use and adoption guidance.

## Install

Add py-standard to the consumer as a tag-pinned dev dependency, so the version is
pinned once, in `pyproject.toml` and `uv.lock`:

```sh
uv add --dev "py-standard @ git+https://github.com/relomy/py-standard@v0.4.0"
```

Run the check in CI, on a fresh checkout or a synced one:

```sh
uv run --locked --isolated --only-dev py-standard-check .
```

`--only-dev` installs the `dev` group without the project, and `--isolated` puts
it in a temporary environment, so `.venv` is left alone. To upgrade, change the
tag in `pyproject.toml` and run `uv lock`.

The command takes zero or more consumer directories (default `.`), prints one
line per failure and exits non-zero on any failure. Add `--local` for the
local-mode comparison below. From a checkout of this repo, `uv run
py-standard-check <dir>` checks another directory.

### Where the commands differ

- **`requires-python` allows less than 3.13**, which py-standard needs. Append
  `; python_version >= '3.13'` inside the quoted requirement above, and add
  `--python 3.13` to the check, the hook and the title check. Without it uv does
  not install py-standard, so the command fails, or another copy on `PATH` runs
  instead and can let a bad subject through. Keep `--isolated` wherever `.venv`
  exists: `--python 3.13` alone rebuilds it.
- **A plain `uv sync` is the live install, or the repo guards its default
  groups.** Add py-standard to an existing non-default group
  (`uv add --group <name>`) instead of `dev`, and write `--only-group <name>` for
  `--only-dev`. `--local` then needs `uv sync --group <name>` first.

Where the repo is installed and run (cron, deploy or sync scripts), a plain
`uv sync` or `uv run` with py-standard in a default group fetches it from GitHub,
which needs git and network access but no credentials. A library that other
repos install has no such place: check instead that the built package's metadata
(`Requires-Python`, `Requires-Dist`) is unchanged.

## Use

List the base families in your own Ruff config, so the config shows what is
enforced on top of Ruff's own default rules. Nothing is copied into the repo and
nothing is inherited.

<!-- sync:setup -->

```toml
[tool.ruff.lint]
# py-standard: Ruff's default rules, plus these families in full
extend-select = ["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]
```

<!-- /sync:setup -->

The same table works as `[lint]` in `ruff.toml` or `.ruff.toml`. Add your own
rules to the same `extend-select` list. Do not use `select`: it replaces Ruff's
default rules.

"Ruff's defaults" are fixed by the pinned Ruff version (0.17.7 for this tag), not
by this repo. `ruff check --show-settings` lists them under
`linter.rules.enabled` when no `select` is set. A test runs the snippet above under
the pinned Ruff and confirms it enables every default rule plus every rule of the
base families.

### What the check verifies

For every Ruff config in the repo (`pyproject.toml` with a `[tool.ruff]` table,
`ruff.toml`, `.ruff.toml`, including nested ones):

1. **No `select`.** `lint.select` (or top-level `select`) fails: it replaces
   Ruff's default rules. Use `extend-select`.
2. **Base families.** Unless the config sets `extend` (it then inherits and need
   not list them), `extend-select` must contain every base code, spelled out
   (`"E"` does not stand in for `"E4"`). Extra entries are fine.
3. **Ignore.** `lint.ignore` and `lint.extend-ignore` (and the top-level forms)
   must not switch off a base family: an entry equal to a base code or a prefix
   of one (`"E"`, `"B"`, `"C"`, `"U"`, `"ALL"`) fails, as does `"C901"`, the only
   rule in C90. An entry with no digits (a bare family such as `"PYI"` or `"S"`)
   fails too, because it switches off Ruff's default rules in that family.
   Specific rules (`"B008"`, `"PLR0913"`) and per-file ignores are fine.
4. **Complexity.** `lint.mccabe.max-complexity`, if set, must be 10 or less.

The check honours the root config's `exclude` and `extend-exclude`: a file or
directory excluded there is not scanned. Patterns match the path relative to the
root with `PurePath.full_match`, so `*` does not cross `/` (`vendor_*` does not
match `a/vendor_x/b`; write `**/vendor_*`). A `pyproject.toml` without a
`[tool.ruff]` table is not a Ruff config and is skipped. A malformed TOML file
fails with one message naming it.

### ty

ty has no config inheritance, so each consumer carries the canonical settings
itself. The check compares them key by key and names the key, your value and the
canonical value.

<!-- sync:ty -->

```toml
[tool.ty.terminal]
error-on-warning = true

[tool.ty.src]
exclude = []
```

<!-- /sync:ty -->

Keys that must be absent: <!-- sync:ty-unset -->`src.include`<!-- /sync:ty-unset -->
(ty covers the whole repo). Leaving `src.exclude` unset also passes, since unset
is ty's default and equals the canonical `[]`; only a different value is drift.
Other keys are the consumer's own and are not flagged.

The settings alone do not show what ty runs on, so the check also reads the
commands. It reads tracked shell scripts (`.sh`, `.bash`, `.zsh`, or a shell
shebang), git hooks (also those without a shebang in `.githooks/` or `.husky/`)
and GitHub workflow and composite action files. Outside a git
work tree it reads every file of those kinds. It fails:

- on a `ty check` command with a path argument, naming the file and line. Drop the
  path. This includes `ty check .`, which means the current directory and so
  narrows the check wherever a script or step runs from a subfolder; a bare
  `ty check` checks the whole project.
- when it finds no `ty check` command, since then nothing shows that ty runs.

Options such as `--error-on-warning` or `--python-version 3.13` are accepted.
Comments, Markdown, workflow `name:` lines and `echo`/`printf` arguments do not
count.

**Limit:** the check reads text, one line at a time (backslash continuations are
joined). It does not see:

- a path hidden in a variable (`ty check $DIRS`);
- a command built by another program: a Makefile, justfile, pre-commit config or
  Python script;
- a command inside quotes, such as `bash -c "ty check src"` or
  `out="$(ty check src)"`;
- a path on a later line of a folded (`run: >`) or multi-line YAML value;
- other ways to narrow a run: `cd`, `working-directory:`, `--project` or
  `--exclude`;
- whether a command it found is ever run.

A repo whose only `ty check` is in one of the first three places fails as having
no command. Here-document bodies and multi-line strings are read like commands, so
a `ty check src` written in one fails; the message names the line.

## Ruff base

Ruff's default rules plus exactly these rule families, in full. Broader rules
are per-repo extras.

<!-- sync:rules -->

```toml
[lint]
extend-select = [
    "E4",  # pycodestyle: import placement
    "E7",  # pycodestyle: statement style (E701, E711, E721, ...)
    "E9",  # pycodestyle: syntax and IO errors
    "F",  # pyflakes: unused names, undefined names
    "I",  # isort: import order
    "C90",  # mccabe: function complexity, capped below
    "UP",  # pyupgrade: modern syntax for the target Python
    "B",  # flake8-bugbear: likely bugs
]

[lint.mccabe]
max-complexity = 10
```

<!-- /sync:rules -->

`C90` is capped at `max-complexity = 10`; a consumer may set a lower cap. The check
reads this file for the codes and the cap. `target-version` is omitted;
`requires-python` drives it.

### Line length

Line length is per-repo and not in the base. Keep your own `line-length`; the
check allows an override. For a new repo, 100 is suggested (a suggestion, not a
requirement). Changing `line-length` in an existing repo reformats files, because
`ruff format` honours it whether or not `E501` is selected.

## Toolchain

One set of exact versions per tag. In `pyproject.toml`, each tool may use any
specifier that admits the tested version (`==` is the simplest). In `uv.lock`,
the locked version must equal the tested one exactly. The check reads both, so a
loose specifier that locks a different version fails.

<!-- sync:toolchain -->

```toml
[tools]
ruff = "0.17.7"
ty = "1.4.0"
xenon = "0.9.3"
```

<!-- /sync:toolchain -->

### xenon floor

The xenon floor is B. This is a consumer gate: the consumer runs xenon in its
own CI (for example `xenon --max-absolute B src`). `py-standard-check` verifies
only xenon's pin and never runs it. Complexity ratchets such as
complexity-ratchet stay in the consumer, and the base never replaces a stricter
local mechanism.

## CI mode and local mode

CI mode (the default) checks the Ruff rules, ty settings, `ty check` commands and
tool pins. It needs no `.venv`.

Local mode (`--local`) adds a comparison of `.venv` with `uv.lock` for ruff, ty
and xenon. It reports a missing `.venv`, a tool that is not installed, and a
version that differs, each with the fix `uv sync`. A local pass then predicts a
CI pass.

```sh
uv run --locked --isolated --only-dev py-standard-check --local .
```

## Commit subjects

`py-standard-commit-subject` enforces one rule for commits and PR titles:
`type(scope)?: lowercase summary`, no trailing period, optional ` (#N)` suffixes,
scope optional. Types: feat, fix, perf, refactor, test, docs, build, ci, chore.
`Merge`/`Revert` subjects and `fixup!`/`squash!`/`amend!` prefixes pass. It takes
a subject, or `--file PATH` for a commit message file.

Consumers need both the `commit-msg` hook and the PR-title check. A repo's own
later, recorded decision against the hook wins; the title check still applies.
Install py-standard as shown under "Install"; "Where the commands differ" applies
to both.

For the hook, add an executable `.githooks/commit-msg` and run
`git config core.hooksPath .githooks` once per clone:

```sh
#!/bin/sh
exec uv run --frozen --isolated --only-dev py-standard-commit-subject --file "$1"
```

`--frozen` means a commit never re-resolves or rewrites `uv.lock`; CI uses
`--locked` so a stale lockfile fails the build. The hook works before `uv sync`.
If uv has not cached the `dev` group yet, the first commit needs network access.

Squash-merge repos also check the PR title, because it becomes the commit
subject. Give the check its own workflow, so that editing a title does not re-run
the rest of CI. Use the runners and action versions of the repo's other CI:

```yaml
name: PR title
on:
  pull_request:
    types: [opened, edited, synchronize, reopened]
jobs:
  pr-title:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
      - run: uv run --locked --only-dev py-standard-commit-subject "$PR_TITLE"
        env:
          PR_TITLE: ${{ github.event.pull_request.title }}
```

Keep the job name `pr-title`, with no `if:` or path filter, so it can be a
required check. PRs that release-please opens with `GITHUB_TOKEN` start no
checks, so requiring it blocks them until the repo uses another token.

## Adoption guidance

- Fix straightforward violations. Grandfather only larger backlogs.
- Prefer a file-level exemption (`per-file-ignores` listing files) over
  turning a rule off repo-wide, so the rule stays active everywhere else.
- Exemptions must not grow in ordinary development without justification and
  operator approval. This is a review rule with no mechanism behind it.
- Land cleanup PRs first, then enable the check in CI. It blocks from the first
  day; there is no report-only mode.
- UP findings are fixed in one cleanup PR per repo. UP042 (Enum to StrEnum)
  changes `str()` and `format()` output, so review those fixes by hand.
- Repos with a complexity ratchet keep it.

## Known limits

- A grandfathered file can worsen unnoticed. An exemption list is not a
  guarantee that the exempted file stays as it was.
- The check does not run Ruff, ty or xenon. It checks config, pins and the text of
  `ty check` commands.
- Python files outside a consumer's configured scope are not covered.

## Not yet

The touched-files ratchet (v0.2).

## Develop

Run the whole suite and the lint, which py-standard runs against its own base:

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
uv run ty check
uv run py-standard-check . && uv run py-standard-check --local .
```

The smoke test (`tests/test_ruff_base_smoke.py`) runs Ruff on good and bad
samples in a consumer-shaped directory whose `extend-select` lists the bundled codes. The rule list, ty settings and toolchain
above sit between `sync` markers; `tests/test_readme.py` fails if they differ
from the bundled data, so edit the data and then the README. CI
(`.github/workflows/ci.yml`) runs the tests and lint on every push and pull
request; a tag is cut only after it is green.

Fixtures spell the tool pins as `@ruff@`, `@ty@` and `@xenon@`; `tests/conftest.py`
fills them from `toolchain.toml`. To bump the toolchain (see `docs/adr/0001-one-exact-toolchain-per-tag.md`), edit the `[tools]` entries
in `src/py_standard/data/toolchain.toml`, the `dev` group in `pyproject.toml`, the
matching block under `sync:toolchain` in this README, and run `uv lock`. The `tests/test_dev_group_pins.py` and
`tests/test_readme.py` tests fail if any of these disagree.

Commit subjects and PR titles follow `type(scope): lowercase summary` (scope
optional), checked by `py-standard-commit-subject` (see "Commit subjects" above).
Enable this repo's `commit-msg` hook once per clone:

```sh
git config core.hooksPath .githooks
```

To add a check, add a module under `src/py_standard/checks/` exposing
`run(consumer: Consumer) -> list[str]` (read config through `Consumer` in
`src/py_standard/config.py`), list it in `CI_CHECKS` or `LOCAL_ONLY_CHECKS` in
`checks/__init__.py`, add fixtures under `tests/fixtures/<mode>/`, and a
`tests/test_<family>.py` using the `check` fixture from `tests/conftest.py`.
