# 01: Project skeleton and vendored-base check

**What to build:** A buildable Python project with a console script that a consumer can run with `uvx --from <py-standard checkout or tag>`. It carries the Ruff base (select `E4, E7, E9, F, I, C90, UP, B`, no `target-version`, no `line-length`) as package data. Run against a consumer directory, it compares the consumer's vendored base byte-for-byte with the bundled one, prints one message per failure, and exits non-zero on any. A stale copy (matches an older bundled version) is reported differently from an edited copy. Includes the black-box fixture-consumer test harness that later tickets reuse (one passing fixture, stale-base and edited-base fixtures) and a single local command that runs the suite. See spec: Seams, Implementation Decisions, Testing Decisions.

**Blocked by:** None (can start immediately)

**Status:** done (2026-12-11)

**Amended 2026-12-11 (chief of staff):** v0.1 has no earlier base, so the stale-vs-edited split moved to `v0.2/12-stale-base-detection.md`. In v0.1, any mismatch gets one message: "differs from the base bundled with py-standard vX".

- [x] Running the console script through `uvx` from the repo checkout works against a fixture consumer
- [x] Passing fixture exits 0
- [x] A mismatched vendored base fails with the one "differs from bundled vX" message (amended)
- [ ] ~~Stale-base fixture fails with a message saying the base is stale~~ → moved to v0.2 ticket 12
- [x] A consumer `line-length` override in its own config does not fail the check
- [x] Multiple failures are all reported in one run
- [x] Only the standard library is a runtime dependency
- [x] One documented command runs the whole suite
