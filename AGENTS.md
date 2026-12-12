# Repository Instructions

py-standard is a shared Python lint and type-check standard: a Ruff base (Ruff's default rules plus the base families, which each consumer lists inline in `extend-select`; `select` is banned), canonical ty settings and a pinned toolchain, plus a `py-standard-check` command that verifies a consumer repo has not drifted from them.

Read `README.md` for usage and `docs/spec.md` for the design.

## Agent skills

### Issue tracker

When creating, reading, updating, labeling, commenting on, or closing an issue, use GitHub Issues for `relomy/py-standard`. Read `docs/agents/issue-tracker.md` first for the command conventions.

### Triage labels

When triaging an issue or changing its triage label, read `docs/agents/triage-labels.md` and use its mapping.

### Domain docs

Before exploring an unfamiliar area or making a design/refactor decision, read `docs/agents/domain.md`; it directs you to `GLOSSARY.md` and relevant ADRs for this single-context repo.
