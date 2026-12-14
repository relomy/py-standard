# Toolchain release and rollout

How to release a toolchain bump and move consumer repos to it. The pin rule is
in [ADR 0001](adr/0001-one-exact-toolchain-per-tag.md).

## 1. Release py-standard

1. Follow the upgrade checklist in ADR 0001 on a branch: `[tools]` in
   `toolchain.toml`; the `dev` group and package version in `pyproject.toml`;
   the `sync:toolchain` block in `README.md`; `uv lock`; `CHANGELOG.md`.
2. Run the checks listed under Develop in `README.md`. Do not start the rollout
   until CI is green.
3. Merge the PR once CI is green.
4. Tag the merge commit with an annotated tag whose message is the tag name:
   `git tag -a vX.Y.Z <merge-sha> -m vX.Y.Z`, then `git push origin vX.Y.Z`.
5. Do not create a GitHub Release. Earlier tags have none.

## 2. Roll out to each consumer

Do this per repo, one repo at a time.

1. Clone the repo fresh. Read its `AGENTS.md` / `CLAUDE.md` and the docs they
   point to. Those outrank this page; if they conflict, stop and report.
2. Find every reference to the old tag: `rg -n 'py-standard@vOLD'`. Check
   scripts and docs, not only `pyproject.toml`. Bump every hit to `vNEW`.
3. Set the ruff and ty pins in the dependency groups to the new versions. Set
   xenon too if it changed.
4. Run `uv lock`. `git diff uv.lock` must touch only the tools that changed.
5. Run the repo's own completion checks, including `ruff format --check`.
6. If the new ruff or ty flags code:
   - Findings that predate the bump: fix them first in a separate PR and merge
     it. Then open the bump PR stacked on it. Example: complexity-ratchet, where
     a format-only PR came before the bump PR.
   - Findings caused by the new version: fix them in the bump PR only if the
     fixes are trivial. Otherwise stop and report the findings.
7. Commit, push a branch, and open the PR. Cite the py-standard release and the
   check output as evidence.

## 3. Find consumers

Do not keep a fixed list here; it goes stale.

- `gh search code 'py-standard@' --owner relomy`
- This search has missed a consumer before. Also scan every repo:
  `gh repo list relomy --no-archived --limit 200 --json name --jq '.[].name'`,
  then shallow-clone each and run `rg -n 'py-standard@'`.

## 4. Dependabot

A consumer that uses Dependabot for uv must ignore `ruff`, `ty` and `xenon` in
`.github/dependabot.yml`. Otherwise Dependabot bumps the pins and breaks CI.
Upgrades happen only through a tag bump. After the next grouped uv run, confirm
that the PR leaves those three out.

## 5. Drift check

A monthly py-standard drift check runs as a scheduled agent task
(`py-standard toolchain drift check (monthly)`). It proposes releases. It does
not replace sections 1 to 3.
