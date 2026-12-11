# 08: Ratchet kinds for format target and ty directories

**What to build:** Two more ratchet item kinds on top of the ratchet core. The format target: the formatter in check mode, run on changed files only, against the consumer's own `line-length`. ty diagnostics under named directories: ty runs on the whole project (it needs it for resolution) and only diagnostics in changed files under the declared directories count. Both feed the same visibility output (ratcheted items, remaining counts, clearable).

**Blocked by:** 07: Touched-files ratchet for Ruff families

**Status:** deferred (v0.2)

Deferred 2026-12-11: only one consumer repo needs the ratchet, and it adopts last. Revisit after the pilot.

- [ ] Touched file not meeting the consumer's `line-length` fails the format item; untouched one passes
- [ ] ty diagnostic in a touched file under a declared directory fails
- [ ] ty diagnostic in an untouched file under a declared directory passes
- [ ] Touched file outside the declared directories is not held to the ty item
- [ ] Both kinds print remaining counts and report zero-finding items as clearable
- [ ] Failure messages name file, diagnostic and ratcheted item
- [ ] Fixtures run on ruff 0.17.6 and ty 1.3.0
