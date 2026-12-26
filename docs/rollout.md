# Toolchain release and rollout

How to release a toolchain bump and move consumer repos to it. The pin rule is
in [ADR 0001](adr/0001-one-exact-toolchain-per-tag.md).

## 1. Release py-standard

1. Follow the upgrade checklist in ADR 0001 on a branch: `[tools]` in
   `toolchain.toml`; the `dev` group and package version in `pyproject.toml`;
   the `sync:toolchain` block in `README.md`; `uv lock`; `CHANGELOG.md`.
   Before tagging, the `## vX.Y.Z` entry needs both `### By hand` (what a consumer
   must do beyond moving the tag and pins) and `### Expected findings` (what the
   upgrade will newly flag). Write `None.` or `Not measured.` where that is the
   truth. The text must stand alone: it is copied into consumer upgrade issues.
   Keep the three headings exactly as written; a script parses them.
2. Run the checks listed under Develop in `README.md`. If a consumer command in
   `README.md` or `### By hand` changed, run it in a scratch project, including one
   whose `requires-python` allows less than 3.13. Do not start the rollout until
   CI is green.
3. Merge the PR once CI is green.
4. Tag the merge commit with an annotated tag whose message is the tag name:
   `git tag -a vX.Y.Z <merge-sha> -m vX.Y.Z`, then `git push origin vX.Y.Z`.
5. Do not create a GitHub Release. Earlier tags have none.
6. Run the operator's `standards-upgrade` script and read its dry run. Then run it
   with `--file` to open an upgrade issue in each repo that is behind.

## 2. Roll out to each consumer

Do this per repo, one repo at a time.

1. Clone the repo fresh. Read its `AGENTS.md` / `CLAUDE.md` and the docs they
   point to. Those outrank this page; if they conflict, stop and report.
2. Find every reference to the old tag:
   `rg -n --hidden -g '!.git' -g '!uv.lock' 'py-standard.*vOLD' .`. Check CI, hooks,
   scripts and docs, not only `pyproject.toml`. Bump every hit to `vNEW`.
3. Set the ruff and ty pins in the dependency groups to the new versions. Set
   xenon too if it changed.
4. Do the "By hand" steps of every `CHANGELOG.md` entry after `vOLD`, up to and
   including `vNEW`, in the upgrade PR.
5. Run `uv lock`. `git diff uv.lock` must touch only py-standard, the tools that
   changed and, if this upgrade adds py-standard or the `dev` group, the entries
   for that.
6. Run the repo's own completion checks, including `ruff format --check`.
7. If the new ruff or ty flags code:
   - Findings that predate the bump: fix them first in a separate PR and merge
     it. Then open the bump PR stacked on it. Example: complexity-ratchet, where
     a format-only PR came before the bump PR.
   - Findings caused by the new version: fix them in the bump PR only if the
     fixes are trivial. Otherwise stop and report the findings.
8. Commit, push a branch, and open the PR. Cite the py-standard release and the
   check output as evidence.

## 3. Find consumers

Do not keep a fixed list here; it goes stale. `standards-upgrade` finds consumers
by scanning every unarchived repo.

Without the script, do the same by hand:
`gh repo list relomy --no-archived --limit 200 --json name --jq '.[].name'`, then
shallow-clone each and run `rg -n --hidden -g '!.git' 'py-standard' .`. Do not rely on
`gh search code`; it has missed a consumer before.

## 4. Dependabot

A consumer that uses Dependabot for uv must ignore `ruff`, `ty` and `xenon` in
`.github/dependabot.yml`. Otherwise Dependabot bumps the pins and breaks CI.
Upgrades happen only through a tag bump. After the next grouped uv run, confirm
that the PR leaves those three out.

## 5. Drift check

A monthly py-standard drift check runs as a scheduled agent task
(`py-standard toolchain drift check (monthly)`). It proposes releases. It does
not replace sections 1 to 3.
