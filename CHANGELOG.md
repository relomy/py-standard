# Changelog

## v0.5.0

- **Added** a check that ty covers the whole repo. `py-standard-check` now reads
  tracked shell scripts, git hooks and workflow files, and fails on a
  `ty check` command with a path argument, or when it finds no `ty check` command.
  README "What the check verifies" describes it and its limits.

### By hand

A repo that names paths, such as `ty check src scripts` or `ty check .`, must
switch to a bare `ty check` before upgrading (options such as
`--error-on-warning` are fine). Run it first: it may report findings in files the
old command skipped.

The repo must also have a `ty check` command in a tracked shell script, git hook
or workflow file. A command in a Makefile, justfile, pre-commit config, Python
script or quoted string is not seen; add `uv run ty check` to CI.

### Expected findings

A `ty check` command that names a path, or no `ty check` command found. On
2026-12-26 the default branches of complexity-ratchet, dfs-common, dk_results,
nba_sheet and read_datagolf passed this check.

## v0.4.0

- **Added** the `py-standard-commit-subject` command: one commit-subject rule for
  commits and PR titles, `type(scope)?: lowercase summary` with the scope optional.
  Types: feat, fix, perf, refactor, test, docs, build, ci, chore. `Merge`/`Revert`
  subjects and `fixup!`/`squash!`/`amend!` prefixes pass. Takes a subject or
  `--file` (the `commit-msg` hook argument). README shows the consumer wiring.
- **Changed** this repo's hook and CI PR-title job to use it; `scripts/check-commit-subject.sh`
  is removed. The scope is no longer required.

### By hand

The pinned toolchain is the same as in v0.3.1 and v0.3.2 (ruff 0.17.7, ty 1.4.0,
xenon 0.9.3), so leave those pins alone. All paths below are in the consumer repo.

1. **Add py-standard as a dev dependency**, also if the repo only runs it through
   `uvx` today:

   ```sh
   uv add --dev "py-standard @ git+https://github.com/relomy/py-standard@v0.4.0"
   ```

   Commit `pyproject.toml` and `uv.lock`. uv records the tag under
   `[tool.uv.sources]` as `rev = "v0.4.0"`. If py-standard is already a dev
   dependency, change its `tag` or `rev` to `v0.4.0` and run `uv lock`.

   If a plain `uv sync` is the live install (step 7), or the repo guards its
   default groups (for example, `[tool.uv] default-groups` leaves `dev` out), use
   an existing non-default group instead: `uv add --group <name>`, and write
   `--only-group <name>` for `--only-dev` in every command below.

   py-standard needs Python 3.13 or later, and `uv add` fails if the repo's
   `requires-python` allows an older version. In that case, append
   `; python_version >= '3.13'` inside the quoted requirement, leave
   `requires-python` as it is, and add `--python 3.13` to every py-standard
   command below. Without it uv does not install py-standard, so the command
   fails, or another copy on `PATH` runs instead and can let a bad subject
   through. `--python 3.13` without `--isolated` rebuilds an existing `.venv`.
2. **Replace each `uvx` call** of py-standard (CI, hooks, scripts, docs). The
   check becomes `uv run --locked --isolated --only-dev py-standard-check .`, with
   `--local` for the local comparison. It leaves `.venv` alone.
   `rg --hidden -g '!.git' 'py-standard' .` finds the references.
3. **Add the hook file** `.githooks/commit-msg`. The hook and the PR-title check
   (step 6) are both required; only the repo's own later, recorded decision
   against the hook drops it.

   ```sh
   #!/bin/sh
   exec uv run --frozen --isolated --only-dev py-standard-commit-subject --file "$1"
   ```

   Make it executable (`chmod +x .githooks/commit-msg`) and commit it.
4. **Enable it**, once per clone: `git config core.hooksPath .githooks`. Say so in
   the repo's README or agent instructions. With `core.hooksPath` set, Git no
   longer runs hooks in `.git/hooks`. The setting is shared by every worktree of
   the clone, and a worktree without `.githooks/` then runs no hook. So do not set
   it while doing the upgrade; test with `git -c core.hooksPath=.githooks commit`.
5. **If the repo already has a commit-subject rule** (script, hook or docs), keep
   one rule:
   - Where a script is called (hook, CI), call `py-standard-commit-subject`
     instead, then delete the script and update references to it.
   - Where the repo already has a hooks directory or a hook manager (such as
     pre-commit), do not point `core.hooksPath` elsewhere. Add step 3's
     `uv run` command as its `commit-msg` hook, so the other hooks keep running.
     Skip steps 3 and 4 as far as that setup already covers them.
   - Update any commit rule written in the docs (contributing, workflow or agent
     files).
   - Compare the rules first. This one is not configurable: the scope is optional,
     the summary starts with a lowercase letter, digit or one of `` ` . / _ - ``,
     no trailing period, and the only types are feat, fix, perf, refactor, test,
     docs, build, ci and chore. All repos use this rule, so a required scope
     becomes optional without asking. A repo that needs other types should stop
     and ask its owner before replacing anything.
6. **If the repo squash-merges, check the PR title in CI too**, because the title
   becomes the commit subject. Give the check its own workflow,
   `.github/workflows/pr-title.yml`, so that editing a title does not re-run the
   rest of CI. If a PR-title check exists, move it there and change it to run this
   command. Use the runners and action versions of the repo's other CI:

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

   Keep the job name `pr-title`, and give it no `if:` or path filter, so that it
   can be a required check.

   - `gh api 'repos/{owner}/{repo}' --jq .squash_merge_commit_title` should print
     `PR_TITLE`. Otherwise a one-commit PR can merge under its commit subject, so
     ask the owner.
   - The job does not block merges by itself. Once it passes, report that
     `pr-title` is ready to be made a required check; do not change repo settings.
     PRs that release-please opens with `GITHUB_TOKEN` start no checks, so say
     that requiring it would block them until the repo uses another token.
   - If Dependabot opens PRs here, its titles can fail. Give each `updates` entry
     `commit-message: {prefix: "build", include: "scope"}`, and check that the next
     title says `bump`, not `Bump`.
7. **Check live installs.** Find how the repo is installed where it runs (cron,
   deploy or sync scripts, possibly documented in another repo). A plain `uv sync`
   or `uv run` there now fetches py-standard from GitHub if it is in a default
   group. Confirm that it can (no credentials needed, but git and network are), or
   that it passes `--no-dev`; otherwise use a non-default group (step 1), or stop
   and report if the repo has none. A library that other repos install has no live
   install: confirm instead that the built package's metadata (`Requires-Python`,
   `Requires-Dist`) is unchanged.

### Expected findings

None from `py-standard-check`, ruff or ty: the checks and the pinned toolchain are
the same as in v0.3.2. Once the hook or the PR-title job is on, it rejects subjects
that do not match the rule; existing history is not checked.

## v0.3.2

- **Fixed** the `ruff_rules` check scanning gitignored paths. It now skips what git
  ignores (nested `.gitignore`, `.git/info/exclude`, global excludes), as Ruff does
  with `respect-gitignore`, so untracked agent worktrees under a gitignored
  `.claude/` no longer fail a consumer. Outside a git work tree, or without git,
  nothing is skipped.

### By hand

None. Only the py-standard tag changes. The pinned toolchain is the same as in
v0.3.1 (ruff 0.17.7, ty 1.4.0, xenon 0.9.3).

### Expected findings

None. The check scans less than before, and the pinned toolchain is unchanged.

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
