# 09: Ratchet list can only shrink

**What to build:** The check compares the declared ratchet set at head with the set at the merge-base and fails if an item is added or a scope is widened. Removal and narrowing are always allowed. The first adoption PR has no base declaration; decide in this ticket how that case is handled (the spec leaves it to this ticket) and document the rule.

**Blocked by:** 07: Touched-files ratchet for Ruff families

**Status:** deferred (v0.2)

Deferred 2026-12-11: only one consumer repo needs the ratchet, and it adopts last. Revisit after the pilot.

- [ ] Adding a ratchet item against the merge-base fails, naming the item
- [ ] Widening a scope (more directories or families) fails
- [ ] Removing an item passes
- [ ] Narrowing a scope passes
- [ ] Unchanged declaration passes
- [ ] The first-adoption case (no declaration at the merge-base) behaves as the ticket documents, with a fixture for it
- [ ] Works with the ratchet kinds from tickets 07 and 08 present in the declaration
