# py-standard

Shared Python lint baseline: a Ruff base, canonical ty settings, a tested
toolchain, and `py-standard-check`, the command that keeps a consumer repo on
them. It is a git repo consumed by tag, not a published package. See
`docs/spec.md` for the design.

All rights reserved. This repository is public so it can be installed without
credentials, but it carries no license and grants no open-source rights.
Contributions are not accepted.

## Contents

- `src/py_standard/data/ruff-base.toml`: the Ruff base. A consumer vendors a
  copy and extends it.
- `src/py_standard/data/toolchain.toml`: the tested tool versions for this tag.
- `src/py_standard/ty_settings.py`: the canonical `[tool.ty]` settings. ty cannot
  inherit config, so the check compares the consumer's table with these.
- `src/py_standard/checks/`: one module per failure family; `py-standard-check`
  runs them all.
- `README.md`: install, use and adoption guidance.

## Install

There is nothing to install in the consumer. CI runs the check from a pinned
tag; upgrades are manual tag bumps.

```sh
uvx --from git+https://github.com/relomy/py-standard@v0.1.0 py-standard-check
```

From a local checkout, run `uv run py-standard-check <dir>`. The command takes zero
or more consumer directories (default `.`), prints one line per failure and
exits non-zero on any failure. Add `--local` for the local-mode comparison
below.

## Use

Vendor the base, unedited, from the tag you pin:

```sh
mkdir -p .py-standard
cp <py-standard checkout>/src/py_standard/data/ruff-base.toml .py-standard/ruff-base.toml
```

Point Ruff at it. `extend` takes a file path only, resolved relative to the
extending file, never a URL:

```toml
[tool.ruff]
extend = ".py-standard/ruff-base.toml"
```

The check compares the vendored file byte-for-byte with the tag's copy, so run
no formatter over it. A mismatch fails with the tag's version in the message:
revert a hand edit, or re-vendor after a tag bump.

### Extras: use the `extend-` forms

`select` and `per-file-ignores` in a child config replace the base value; they
do not add to it. A consumer `select` drops the whole rule list and the base's
`ignore`. Add with:

```toml
[tool.ruff.lint]
extend-select = ["SIM", "PT"]
extend-ignore = ["B008"]
extend-per-file-ignores = { "tests/*" = ["B011"] }
```

The check fails on any `select` or `per-file-ignores`, top-level or under
`lint`, in `pyproject.toml`, `ruff.toml` or `.ruff.toml`, including nested
config files. It honours the root config's `exclude` and `extend-exclude`: a
file or directory excluded there is not scanned. Patterns match the path
relative to the root with `PurePath.full_match`, so `*` does not cross `/`
(`vendor_*` does not match `a/vendor_x/b`; write `**/vendor_*`). A malformed TOML
file fails with one message naming it.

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

## Ruff base

Exactly these rule families. Broader rules are per-repo extras.

<!-- sync:rules -->

```toml
[lint]
select = ["E4", "E7", "E9", "F", "I", "C90", "UP", "B"]
```

<!-- /sync:rules -->

`C90` uses Ruff's default `max-complexity` of 10. `target-version` is omitted;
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
ruff = "0.17.6"
ty = "1.3.0"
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

CI mode (the default) checks the vendored base, ty settings, tool pins and the
`select` ban. It needs no `.venv`.

Local mode (`--local`) adds a comparison of `.venv` with `uv.lock` for ruff, ty
and xenon. It reports a missing `.venv`, a tool that is not installed, and a
version that differs, each with the fix `uv sync`. A local pass then predicts a
CI pass.

```sh
uvx --from git+https://github.com/relomy/py-standard@v0.1.0 py-standard-check --local
```

## Adoption guidance

- Fix straightforward violations. Grandfather only larger backlogs.
- Prefer a file-level exemption (`extend-per-file-ignores` listing files) over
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
- The check does not run Ruff, ty or xenon. It checks config and pins.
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
samples in a consumer-shaped directory. The rule list, ty settings and toolchain
above sit between `sync` markers; `tests/test_readme.py` fails if they differ
from the bundled data, so edit the data and then the README. There is no CI
until the remote exists; a tag is cut only after the suite is green.

To add a check, add a module under `src/py_standard/checks/` exposing
`run(consumer: Consumer) -> list[str]` (read config through `Consumer` in
`src/py_standard/config.py`), list it in `CI_CHECKS` or `LOCAL_ONLY_CHECKS` in
`checks/__init__.py`, add fixtures under `tests/fixtures/<mode>/`, and a
`tests/test_<family>.py` using the `check` fixture from `tests/conftest.py`.
