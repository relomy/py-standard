# One exact tested toolchain per tag, bumped centrally

Status: accepted (2026-12-13)

Dependabot's grouped uv PR in nba_sheet (relomy/nba_sheet#235) bumped ruff and ty past the pins of py-standard v0.3.0, and `py-standard-check --local` failed. We keep exact ruff, ty and xenon pins in `toolchain.toml`, one tested set per tag, because a new ruff can enable new rules or change existing ones. Consumer repos' Dependabot ignores ruff, ty and xenon; they upgrade only by bumping the py-standard tag, which moves the pins together.

## Considered options

- **Per-repo pins with a minimum version set by py-standard.** Rejected: ruff releases about weekly, so every repo would get failing PRs, and repos would drift onto versions the shared ruff config was never tested against.
- **Dependabot inside py-standard.** Deferred: there was no CI to catch a bad bump. Revisit now that CI exists.

## Upgrade checklist

1. `[tools]` in `src/py_standard/data/toolchain.toml`.
2. The `dev` group in `pyproject.toml`, and the package version.
3. The `sync:toolchain` block in `README.md`.
4. `uv lock`.
5. `CHANGELOG.md`.

Release and consumer rollout steps: [docs/rollout.md](../rollout.md).

Fixtures and `docs/spec.md` read the pins from `toolchain.toml`. `tests/test_dev_group_pins.py` and `tests/test_readme.py` fail if items 1 to 3 disagree.
