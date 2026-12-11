# 12: Stale-base detection

**What to build:** Tell a stale vendored base (matches an older tag's base) from a locally edited one, once a second tag exists. v0.1 reports any mismatch as "differs from v<this version>". Test history through fixtures at the black-box seam, not shipped placeholder data.

**Blocked by:** v0.1 tag

**Status:** deferred (v0.2)

- [ ] Stale copy fails with a message saying the base is stale and should be re-vendored
- [ ] Edited copy fails with a message saying the base was edited locally
