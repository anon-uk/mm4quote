# Review of Claude's Plains build, 2026-10-30

Follow-up: the reusable checker proposed here is implemented in
`tools/check_plains_art.py`. See `docs/PLAINS_ART_CHECK.md` for usage, reference
configuration and the distinction between diagnostic art differences and ROM errors.

Reviewed runtime/source commit `97a2a11`, after reading the user feedback in
`docs/ACTIONS.md`: trees almost perfect; clouds and towers need correct placement
and alignment. This is a review, not a stage redesign or approval of its artwork.

## Findings and next work

1. **Repair the broken route before calling the stage playable.** Claude reports
   falling from B3 toward C kills Quote, with room-relative screen `$2E=2` while
   the room endpoint `$2D=3`. This remains a reported issue, not independently
   reproduced by this review. Native code at `$3E:CD3E-CD44` requires those counters
   to agree before advancing to the next room. At the end of an `$A0` arrival,
   `$3E:CE87-CE8B` advances the absolute screen `$2A`, without advancing `$2E`.
   Trace arrival-screen semantics in Mesen before changing room lengths; blanket
   changes could move checkpoints or the boss gate. Test every climb/drop in both
   directions where return travel is intended, then checkpoints and boss access.

2. **Scenery placement already diverges before compression.**
   `tools/plains_scenery.py:elements/compose` rebuilds clouds from a tileset strip,
   puts the tower at a constant X=76, and composites fixed tree positions. The
   builder alternates tower/no-tower screens using `n % 2`; it does not use each
   screen's original map coordinates for the backdrop. This is a static backdrop
   approximation, not source-aware placement. The user's latest feedback should
   guide revising those element placements while preserving the liked trees.

3. **Compression can further damage connected scenery.**
   `tools/plains_build.py:reduce_blocks` matches whole 32x32 blocks by rendered
   colour error, restricted only by collision equality. It has no cloud/tower/tree
   identity or boundary constraints. `reduce_tiles` can then approximate individual
   8x8 patterns; only boss-door patterns are protected. A local before/block/after
   comparison confirms changes to the cloud band: block reduction alone changes
   220, 267, and 220 colour indices in the first three screens' 256x64 cloud bands.
   These counts do not establish that compression explains all visual problems:
   the pre-compression image already differs from the source placement. Review
   `build/plains-review/reduction.png` locally for that distinction.

4. **A source-aware alignment checker would help, with explicit expectations.**
   Record each element's source crop, transparent mask, intended placement and
   approved palette conversion. Render reference and actual element boundaries,
   report shifted/missing cells, and show screen seams side by side. Compare
   pre-compression, post-compression and decoded-ROM screens separately, so a
   conversion error cannot pass by comparing an output with itself. Protect
   connected cloud/tower pieces as units when reducing the tile budget. A raw
   whole-map pixel comparison would reject intentional route edits and valid NES
   palette changes; art expectations need to distinguish those from alignment.

5. **Integration remains unfinished.** The emitted enemy list contains only the
   boss-trigger object; there are no normal stage enemies. The cave-bank/CHR swap,
   new checkpoints, and repurposed fixed-bank code need bounded Mesen checks and a
   full route playthrough. The old stage notes still describe retaining 23 screens
   and native topology, whereas the current generator emits 38 screens in a new
   route; update those notes once transition semantics are settled. Strike the
   Earth and the boss name/portrait remain separate outstanding work.

6. **Boss verification still hardcodes the old arena screen.**
   `tools/verify_shovel.py:movement` requires screen/page 22, but the new 38-screen
   route puts the arena at screen 37. The unmodified test reaches the boss and
   executes normal and low-HP movement, but fails both arena assertions. Keep the
   position bounds and derive the expected page from the route when updating the
   test; do not remove the assertion to get a passing result.

## Validation

- Fresh build succeeded, ROM SHA1 `8513710f5d55bf1657a96d136e1beed9115b812c`.
  Regeneration left tracked generated data unchanged.
- Generator budgets observed: outdoor 581 raw patterns reduced to 256, 356 raw
  blocks reduced to 250; cave uses 137 patterns and 131 blocks. These fit data
  limits but do not establish appearance or traversability.
- CPU Shovel Knight checks and music checks passed on this build (logs:
  `build/plains-review-cpu-shovel.log`, `build/plains-review-cpu-music.log`).
- All 17 `tools/test_mesen.py` checks passed: eight vanilla and eight hacked stage
  landings, plus an 85-frame Bright-stage movement cross-check. Log:
  `build/plains-review-mesen.log`. These cannot clear the reported B3 fall or
  prove the full route playable.
- Unmodified boss movement verification: 10 passes, 2 failures due to the obsolete
  expected arena page 22. An in-memory diagnostic changing only that expectation
  to 37 passed all 12 checks. Both HP cases stayed at page 37, X=24..216 and
  Y=117..176, with all intended states and unchanged boss HP. Logs:
  `build/plains-review-boss.log`, `build/plains-review-boss-page37.log`. These runs
  start at the boss checkpoint; they do not verify traversal from the stage start.
  No tracked test was altered, so the existing suite still needs that fixture fix.

No runtime files or source assets changed during this review. Claude's existing
stage implementation claim is preserved; this document supplies findings and a
recommended order for continuation.
