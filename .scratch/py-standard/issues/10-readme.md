# 10: README

**What to build:** A README following ts-standard's structure and tone: contents, install by tag with the `uvx --from git+...@<tag>` command, use (vendoring location, `extend`, extras via the `extend-` forms), the base rule list, the canonical ty settings (printed from the same data the check uses), the tested toolchain, line-length suggestion for new repos, adoption guidance (fix straightforward violations, prefer file-level exemptions, rollout blocks from day one), CI mode vs local mode, known limits, how to run the suite, and the private-repo credentials path. The public/private notice is left until that decision is made.

**Blocked by:** 03, 05, 06

**Status:** done (2026-12-11)

- [x] Every section above is present
- [x] The printed ty settings and rule list match the bundled data (checked by a test or a generation step, not by hand)
- [x] The README states that `select` and `per-file-ignores` replace the base
- [x] A reader can run the check against a consumer using only the README
- [x] No claim about a remote, CI or licence that is not yet true
