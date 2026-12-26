# py-standard spec

Status: final apart from the open decisions listed below.

**v0.2.0 supersedes the vendoring model (2026-12-12, owner).** Consumers no longer vendor and `extend` the Ruff base. They list the base codes in their own `lint.select`, so the repo's config shows what is enforced, and the `ruff_rules` check verifies them: every base code is in `select`; with no `select` the config sets `extend`; `ignore` and `extend-ignore` never name a base code or a prefix of one; `lint.mccabe.max-complexity` is at most 10. `ruff-base.toml` stays in package data as the single source of the codes and the cap. The `vendored_base` and `select_ban` checks are gone. Where the text below describes vendoring, byte-for-byte comparison or the `select` ban, the v0.2.0 contract applies; see `README.md` and `CHANGELOG.md`. Sources: the decisions log (dated user decisions, which outrank this text), `findings.md` (measured counts), `~/Repo/ts-standard` and `~/Repo/complexity-ratchet` as prior art.
**v0.3.0 builds on v0.2.0 (2026-12-12, owner).** The standard is Ruff's default rules (fixed by the pinned Ruff, 0.17.6; `ruff check --show-settings` lists them) plus the base families in full. `select` replaces Ruff's defaults, so a consumer lists the base in `extend-select` and `select` is banned. The v0.2.0 form (`select = [...]`) narrowed repos that relied on defaults. The `ruff_rules` contract: no `select`; unless the config sets `extend`, `extend-select` contains every base code; `ignore` and `extend-ignore` never name `ALL`, a prefix of a base code, `C901`, or an entry with no digits (a bare family such as `PYI` switches off defaults wholesale); `lint.mccabe.max-complexity` is at most 10. Where the text below says the base goes in `select`, v0.3.0 means `extend-select`. Measured cost across the owner's repos is small (13 findings or fewer each, bar one).


**`ty check` commands are checked (issue #20).** CI mode also reads tracked shell scripts, git hooks and workflow `run:` steps, and fails on a `ty check` command with a path argument, or when there is none. See "What the check verifies" in `README.md`.

**Repo status.** py-standard is local-only for now: a git repo with no remote. Its own tickets are local markdown files in the repo, not issues on a tracker. The remote is added just before the pilot repo needs CI. Public vs private is decided then (see Open decisions).

**Scope.** This spec and its tickets end at py-standard's first tag. Per-repo adoption tickets are filed later, in each consumer repo's own tracker, and are out of scope here. The per-repo adoption data is kept in the maintainer's private notes.

## Seams

Three test seams, agreed by the user. The ideal is one; the second exists only because the Ruff base has no other way to be tested, and the third (README sync) was added later.

1. **The check command, run as a black box against fixture consumer repos** (highest seam). It takes a consumer directory plus the tag's bundled data and returns an exit code and messages. Every user-visible failure mode is exercised here.
2. **A smoke test of the Ruff base** in a consumer-shaped directory, as in ts-standard: a bad sample fires one code per rule family, a good sample stays clean, an `extend-select` variant adds its extra, and a `select` variant replaces the base (and Ruff's defaults).
3. **README sync test** (agreed 2026-12-11): keeps README's generated sections equal to bundled data.

## Verification results (2026-12-11)

1. **Ruff `extend`** takes a local file path only (https://docs.astral.sh/ruff/settings/). Tested on ruff 0.17.6: a URL is treated as a relative path and fails. The path resolves relative to the extending file. A child `line-length` overrides the base. A child `select` replaces the base `select` (and the base `ignore` is dropped). `extend-select` adds and the base `ignore` stays. A child `per-file-ignores` replaces the base value; `extend-per-file-ignores` adds. Consequence: consumers must use the `extend-` forms, and the check enforces that.
2. **ty has no config inheritance** (https://github.com/astral-sh/ty/issues/2137). Settings are therefore checked by the script, not inherited. Confirmed from the docs; ty 1.3.0 itself was not re-tested.
3. **`uvx --from git+https://github.com/<owner>/<repo>@<tag> <command>`** works (https://docs.astral.sh/uv/guides/tools/). Tested against complexity-ratchet at a public tag with no credentials. A private repo needs credentials (https://docs.astral.sh/uv/concepts/authentication/git/); that path was not tested. The repo must be a buildable Python project with a console script, which does not contradict "not a published package".

## Problem Statement

Seven Python repos with Ruff config (including dk_results, nba_sheet and read_datagolf and its factory worktree) each carry their own lint and type setup, and they have drifted. Ruff is locked at four minor series (0.15.0 to 0.17.6), ty at six versions (0.0.15 to 1.3.0). Line length is 88, 100 or 120. Rule sets range from 6 selected codes to defaults plus 37 extras. The xenon floor is B in five repos and C in two. ty `error-on-warning` is on in three and off in three. Three more repos with Python files (including complexity-ratchet and FantasyFootballTracker) have no lint or type gate. Local virtualenvs go stale against `uv.lock`, so a local pass does not predict a CI pass. There is no single place that says "this is the Python baseline" and no way to notice when a repo slips off it. The TypeScript side has `ts-standard` for exactly this.

## Solution

A new repo, `py-standard`, the Python counterpart to `ts-standard`. It holds the shared Ruff base, the canonical ty settings, and a check script. It is a repo, not a published package. Each consumer lists the base codes in its own Ruff `extend-select` and adds only its own extras. Each consumer's CI runs the check from a pinned py-standard git tag. The check fails when a Ruff config lacks base codes, ignores a base family or raises `max-complexity` above 10, when the consumer's ty settings drift from canonical, when tool pins differ from the tested toolchain, and (local mode) when the `.venv` differs from `uv.lock`. Upgrades are manual tag bumps.

Line length is not in the base. Each repo keeps its own, and the check allows a consumer `line-length` override.

The check also has a **touched-files ratchet** mode, modelled on complexity-ratchet's merge-base ratchet. For items a consumer declares as ratcheted, only files changed since the merge-base with `origin/main` must meet the target. Untouched files are never penalised, touched files must pass, and the check prints what is still ratcheted so the debt stays visible.

## User Stories

1. As a repo maintainer, I want one place that defines the shared Ruff rule set, so that new Python repos start from the same baseline.
2. As a repo maintainer, I want to vendor the Ruff base into my repo, so that my lint works offline and does not depend on a network fetch at lint time.
3. As a repo maintainer, I want my Ruff config to reference the vendored base through `extend`, so that I only write my own extras.
4. As a repo maintainer, I want to add extra rules with `extend-select`, so that broader repo-specific rules stay allowed without becoming part of the base.
5. As a repo maintainer, I want the README to say that `select` and `per-file-ignores` replace the base rather than add to it, so that I do not silently drop the baseline.
6. As a repo maintainer, I want the check to fail if my config uses `select` or `per-file-ignores` instead of the `extend-` forms, so that the base cannot be dropped by accident.
7. As a repo maintainer, I want to pin py-standard by git tag in CI, so that a change to py-standard cannot silently change my CI.
8. As a CI author, I want to run the check with `uv run` against a tag-pinned dev dependency, so that the version is pinned once and nothing is published.
9. As a CI author, I want the check to work against a public py-standard repo without credentials, so that CI needs no secret.
10. As a CI author, I want a documented path if the repo is private, so that credentials are explicit rather than discovered through failures.
11. As a CI author, I want the check to exit non-zero with one message per failure, so that I can see what to fix without reading code.
12. As a repo maintainer, I want the check to fail when my vendored Ruff base differs from the pinned tag, so that a hand edit or a stale copy is caught.
13. As a repo maintainer, I want the failure message to say whether the base is stale (tag moved) or edited (local change), so that I know whether to re-vendor or revert.
14. As a repo maintainer, I want the check to fail when my `[tool.ty]` settings differ from the canonical settings, so that ty drift is caught even though ty cannot inherit.
15. As a repo maintainer, I want the drift message to name the key, my value and the canonical value, so that the fix is obvious.
16. As a repo maintainer, I want the check to fail when ruff, ty or xenon pins differ from the tested toolchain, so that every repo runs the same tool versions.
17. As a repo maintainer, I want the check to read pins from both `pyproject.toml` and `uv.lock`, so that a loose spec with a different locked version is also caught.
18. As a developer, I want a local mode that fails when my `.venv` differs from `uv.lock`, so that a local green run means the same as CI.
19. As a developer, I want local mode to say which installed tool differs and by how much, so that I can run `uv sync` with confidence.
20. As a developer, I want local mode to detect a `.venv` that is missing tools, so that an empty environment is reported rather than silently passing.
21. As a maintainer of py-standard, I want one tested toolchain per tag, so that "works on this tag" is a single claim.
22. As a maintainer of py-standard, I want a smoke test with good and bad samples for each base rule family, so that a base edit cannot silently weaken a rule.
23. As a maintainer of py-standard, I want a tag cut only after smoke is green, so that consumers never pin a broken tag.
24. As a maintainer of py-standard, I want the bundled base inside the tag to be the file the check compares against, so that the vendored copy and the check can never disagree about the version.
25. As a consumer, I want upgrades to be manual tag bumps, so that I choose when to take new rules.
26. As a consumer, I want release notes for each tag to list base-rule, ty-setting and toolchain changes, so that a bump has no surprises.
27. As a repo maintainer with a complexity ratchet, I want the shared base never to replace a stricter local mechanism, so that existing ratchets keep their meaning.
28. As a repo maintainer, I want to exempt single files with `extend-per-file-ignores` rather than turning a rule off repo-wide, so that the rule stays active elsewhere.
29. As a repo maintainer adopting a base with existing hits, I want to fix straightforward violations and ratchet only larger backlogs, so that adoption is not a rewrite.
30. As an agent working in a consumer repo, I want the base and the check documented in one README, so that I can run and interpret the check without guessing.
31. As a reviewer, I want a consumer's own config to be only extras on top of the vendored base, so that a review sees what that repo adds.
32. As the owner, I want the base to be small (E4, E7, E9, F, I, C90, UP, B), so that adoption does not produce a flood of unrelated diagnostics.
33. As the owner, I want a healthy consumer repo to pilot the base before any other repo, so that the first adopter proves the mechanism on a healthy repo.
34. As a maintainer of a repo with no Python gate, I want a short documented path to adoption, so that the gate-less Python files get one.
35. As a repo maintainer, I want to keep my own `line-length` without the check failing, so that adoption does not force a reformat of hundreds of files.
36. As a maintainer of a new repo, I want the README to suggest a line length, so that I do not have to choose from scratch.
37. As a repo maintainer, I want to declare an item (a Ruff rule family or code, a format target, or ty in a directory) as ratcheted, so that a repo that cannot clear it in one PR can still adopt the base.
38. As a PR author, I want only the files I changed to be held to a ratcheted target, so that a small fix does not demand a repo-wide cleanup.
39. As a PR author, I want a ratchet failure to name the file, the rule or diagnostic, and the ratcheted item, so that I know what to fix.
40. As a maintainer, I want the check to print every item still ratcheted, with the count of remaining findings where it can compute one, so that the debt stays visible in every CI run.
41. As a maintainer, I want the check to fail when I ignore a base rule family without declaring it ratcheted, so that the ratchet is the only escape hatch.
42. As a maintainer, I want the ratchet list to only shrink: the check fails if an item or scope is added or widened against the merge-base, so that the ratchet cannot hide new debt.
43. As a maintainer, I want the ratchet to leave complexity to complexity-ratchet, so that two mechanisms do not disagree about the same function.
44. As a CI author, I want the check to block from the first day a repo enables it, with no report-only mode, so that adoption is not left half-enforced.
45. As a CI author, I want a clear error when history is too shallow to compute the merge-base, so that I fix the checkout instead of seeing a false pass.
46. As a maintainer, I want a ratchet item with no remaining findings reported as clearable, so that I can remove its declaration.
47. As the owner, I want py-standard to start local-only with local ticket files, so that no remote exists until the first consumer needs CI.

## Implementation Decisions

Decided by the user, 2026-12-11, not reopened:

- py-standard is a repo, not a published package. No PyPI.
- (v0.3.0) Consumers list the base codes in their own Ruff `extend-select`, on top of Ruff's default rules; `select` is banned because it replaces them. Nothing is vendored or inherited. (v0.2.0: the base went in `select`.) (v0.1 decision, superseded: vendor a copy and `extend` it.)
- A check script ships in py-standard. Consumer CI runs it from a pinned git tag. It fails on: a Ruff config missing base codes, an `ignore` that switches off a base family, or `max-complexity` above 10 (`ruff_rules`); drift in canonical `[tool.ty]` settings; tool pins that differ from the tested toolchain; a local `.venv` that differs from `uv.lock` (local mode only).
- Upgrades are manual tag bumps.
- Base Ruff rule set is exactly `E4, E7, E9, F, I, C90, UP, B`. Broader rules are per-repo extras via `extend-select`, not part of the base.
- Line length stays per-repo, not in the base. The check allows a consumer `line-length` override. The README suggests a value for new repos. (Reformat cost measured with ruff 0.17.4: 100 would reformat 336 files, 120 would reformat 274.) `ruff format` honours `line-length` whether or not E501 is selected, so any line-length change reformats files.
- `target-version` is omitted from the base. Each consumer's `requires-python` drives it.
- Ruff `C90` uses the Ruff default `max-complexity` of 10 (decided 2026-12-11, see below).
- xenon floor is B. xenon is not Ruff, so the check verifies its pin and the README documents the floor; the script does not run xenon.
- ty `error-on-warning` is on, scoped to the whole repo (no `include`, empty `exclude`).
- (v0.2.0) There is no vendored copy and no byte-for-byte comparison. `ruff-base.toml` in package data is the single source of the codes and the `max-complexity = 10` cap that `ruff_rules` reads. (v0.1: the vendored copy was compared byte-for-byte.)
- The tested toolchain is the `[tools]` table in `src/py_standard/data/toolchain.toml` (ruff, ty and xenon; not repeated here, so it cannot drift) and the complexity-ratchet tag where a consumer uses it. One set of exact versions per tag.
- The ratchet list can only shrink. The check compares the declared ratchet set at head with the set at the merge-base and fails if an item or scope is added or widened; removal is always allowed. The first adoption PR has no base declaration; that edge case is settled in the ticket.
- Adoption is tracked as one ticket per repo, filed in that repo's own tracker. Changes that would touch very many files go through a ratchet, not one big PR.
- UP (pyupgrade) findings are fixed in a single pass: one cleanup PR per repo, never ratcheted. UP042 (Enum to StrEnum) changes `str()` and `format()` output, so those fixes need hand review in the same PR.
- No `.git-blame-ignore-revs` anywhere (permanent file, per-clone config, squash SHAs unknown until merge, history rewrites break it).
- Repo setup: local-only, no remote, local ticket files. The remote is added just before the pilot repo needs CI.
- Test seams: both, as under Seams.
- Rollout policy: the check blocks in CI from the first day of each repo's adoption. Cleanup PRs land first. The ratchet is the only exception. No report-only mode.
- 2026-12-11 (user): v0.1 ships without the touched-files ratchet; the ratchet is v0.2, before the repo that needs it adopts.
- 2026-12-11 (user): max-complexity 10, no ratchet; over-limit functions in the repo that has them are fixed by hand in its cleanup PR.

Derived from the verifications:

- (v0.2.0) The base file lists the codes and the complexity cap. Consumers copy the codes into `extend-select`, and may add more there, `ignore` specific rules and `per-file-ignores`. The v0.1 ban on `select` and `per-file-ignores` is gone.
- (v0.3.0) A config that sets `extend` inherits and need not list the base; the check does not follow it. Without `extend`, `extend-select` must list every base code. Ruff's defaults (E4, E7, E9, F and roughly 400 curated rules in 0.17.6, not only those four) apply to everything else.
- ty settings are canonical data in py-standard (the same data the README prints). The check compares the consumer's `[tool.ty]` table with it. Keys outside the canonical data are the consumer's own and are not flagged.
- The check is a console script in a buildable Python project, run with `uv run` from a dev dependency pinned to a tag (`uv add --dev "py-standard @ git+https://github.com/<owner>/py-standard@<tag>"`). The script carries the base for its own tag as package data, so the comparison needs no network call beyond the install.
- Two modes. CI mode checks the Ruff rules (`ruff_rules`), ty settings and pins; it needs no `.venv`. Local mode also compares the `.venv` with `uv.lock`, including missing tools.
- The check reports every failure in one run, one message each, and exits non-zero if any exist.
- py-standard has no runtime dependencies beyond the standard library (including its TOML reader). The default checks do not run Ruff or ty. Only the ratchet mode invokes the consumer's own pinned Ruff and ty, and git.
- Complexity ratchets (complexity-ratchet) stay in each consumer. The touched-files ratchet never covers complexity.
- **Touched-files ratchet** (a mode of the check):
  - Comparison: diffs the merge-base of `origin/main` and head (with `--base` and `--head` overrides and a worktree mode for uncommitted edits, as in complexity-ratchet). Only changed files are held to the target. A renamed or moved file counts as touched. A shallow checkout that cannot reach the merge-base is a clear error, not a pass.
  - Declaration: in the consumer's own project config, in a py-standard table, so it is reviewed with the code. Each item has a kind and a scope. Kinds: a Ruff family or code from the base; the format target (the consumer's own `line-length`); ty diagnostics under named directories.
  - Enforcement: for a ratcheted Ruff family, the consumer's normal run ignores it repo-wide through `extend-ignore`, and the check runs it on changed files only. The check fails if a base family is ignored but not declared. For format, it runs the formatter in check mode on changed files. For ty, it runs ty on the whole project and keeps diagnostics in changed files under the declared directories.
  - Visibility: every run prints each ratcheted item, its scope and the findings still outside the touched set where countable. An item with zero findings is reported as clearable.
- The README follows ts-standard's structure and tone: contents, install by tag, use, base rule list, adoption guidance (fix straightforward violations, prefer file-level exemptions, exemptions must not grow without justification), known limits, smoke CI. It carries the ts-standard-style public-but-unlicensed notice only if the repo ends up public.
- Base rule list: `extend-select = ["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]`.

## Testing Decisions

- A good test checks external behaviour only: exit code and messages from the check against a fixture consumer, and pass or fail from Ruff on sample files. It does not test internal comparison functions.
- Seam 1, the check command: one fixture consumer per failure mode (stale base, edited base, ty key drift, loose or wrong tool pin, `.venv` differs from `uv.lock`, `.venv` missing tools, `select` or `per-file-ignores` used instead of the `extend-` forms) plus a passing fixture. A consumer `line-length` override passes.
- Seam 1, ratchet fixtures: each a small git repo with a base commit and a head commit.
  - a touched file violating a ratcheted family fails, naming file, code and item;
  - an untouched file with the same violation passes, and the item is still printed with its remaining count;
  - a touched file that was fixed passes;
  - format target: a touched file not meeting `line-length` fails, an untouched one passes;
  - ty in a declared directory: a diagnostic in a touched file fails, in an untouched file passes, and a touched file outside the declared directories is not held;
  - a base family ignored without a declaration fails;
  - a ratcheted item with zero findings is reported as clearable;
  - complexity regressions are not reported by this mode;
  - a shallow clone gives the clear error;
  - a renamed or moved file is treated as touched;
  - a declared set that grows against the merge-base fails; a shrinking one passes.
- Seam 2, the Ruff base smoke test: `bad.py` fires one code per family (E4, E7, E9, F, I, C90, UP, B), `good.py` stays clean, an `extend-select` variant adds its extra without dropping the base, and a `select` variant replaces the base (and Ruff's defaults).
- Ratchet fixtures need ruff and ty at the tested versions, so they run in the same CI job as the smoke test. The smoke test also installs the check through `uvx` from the repo checkout, so a broken entry point fails before a tag is cut.
- Until the remote exists, the whole suite runs locally with one command. Once the remote is added, CI runs the same command on GitHub-hosted runners, as in ts-standard. A tag is cut only after green.
- Prior art: ts-standard's smoke workflow and `.factory.json`; complexity-ratchet's tests and its `uvx --from git+...@tag` usage.

## Out of Scope

- Publishing to PyPI or any index.
- Fetching the base by URL or package at lint time.
- Replacing consumers' complexity ratchets, xenon gates or token-budget checks.
- A shared formatter or line-length value in the base. Only the ratchet may hold a repo to its own format target.
- Ratcheting complexity.
- A report-only mode.
- Pre-commit hooks, CI templates and per-repo quality scripts.
- Broader rule sets (SIM, PT, RET, ASYNC and so on) in the base.
- Automatic tag-bump tooling.
- Inheriting ty settings.
- Adopting any consumer repo, including the pilot repo. Per-repo adoption tickets are filed later in each consumer repo's own tracker.
- Adding a remote, CI, or publishing anything.

## Open decisions

1. **Remaining parts of the bulk-fix vs ratchet question** (the UP part and blame-ignore part are decided, and C90/C901 is decided under Implementation Decisions). Still open: B905 (unsafe fixes), ty in `tests/`, and any line-length change. All lean ratchet. These shape the consumer adoption tickets, not py-standard's tickets.
2. **Public or private repo.** Deferred until a remote is added. Public needs no consumer credentials; private needs a token or credential helper in every consumer CI (verification 3).

## Further Notes

Per-repo adoption data (findings counts, prerequisites, rollout order) is kept in the maintainer's private notes, not in this public repo.

- The Ruff merge semantics were verified on ruff 0.17.6; the smoke test is where a change in a later Ruff would show up.
- Some consumer repos have untracked Python or artifact directories outside any gate; the check does not cover them.
