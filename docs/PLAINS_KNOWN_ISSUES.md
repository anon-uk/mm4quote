# Plains stage wrap-up: unfinished, not release-ready

User asked to wrap up current work and identify remaining bugs. Frozen build:
SHA1 `8e07e00c7f567e0edb7a48e90e3a940478095594`.

## Open blocker: lower-cave traversal

A controller-only Mesen run from a new game reaches rooms A, B, C and D with
the populated level. It then repeatedly stalls around absolute screen16,
X91, near the first raised cave ledge. Some controller variants repeatedly
boost upward at that point. Full-stage completion has **not** been demonstrated.
This is an observed traversal failure; whether it is a collision defect,
above-screen Booster behaviour, or the automated controller's strategy remains
unresolved. Do not describe the stage as complete or bug-free.

Reproduce the investigation with:

```sh
python3 -I tools/drive_plains.py
python3 -I tools/drive_plains.py --trace-collision
```

These commands use Mesen, a fresh ROM filename/save, and normal pad input after
stage selection. They read state but never write player health, position, ammo,
enemy HP, or progress. The diagnostic currently exits1/BLOCKED, intentionally.
Output: `build/plains-mesen-driven-input.json` and
`build/shots/plains-driven-route.png`. The collision trace stops after40 matching
reads; it filters player region, not the CPU object index, so probe ownership
must be checked before drawing conclusions. Inspect player Y high byte `$0390`
as well as `$0378` when investigating possible out-of-bounds flight.

An experimental ceiling-collision change was removed before this checkpoint
because it had not been verified. Controller-search and fixed-input replay
prototypes were archived under ignored build/ after replay discrepancies; they
are not adopted as passing end-to-end tests.

## Corrected during this pass

- Restored the correct `len(wins)-1` room lengths and middle checkpoint23. The
  previous shortened lengths and associated fixture counters were wrong: they
  clamped scrolling before the final room screen. Earlier bounded fixture passes
  did not prove a natural traversal. Updated tests use natural relative counters.
- Moved B3's fall opening to columns14-15. Its incoming ladder places Quote at
  screen X216; falling earlier leaves the camera short of the final screen and
  causes death. C0's entrance is widened to accept the right-side drop and let
  Quote move left toward the waterfall. A full Mesen controller run reaches D.
- Added16 helicopter Mets,3 native cave enemies and3 large health pickups, with
  matching native room sprite groups. Spawn/checkpoint areas, shafts, exit ladders
  and doors are kept clear of ordinary enemy placements. Difficulty is provisional.
- Large health uses previously unused map spawn88, mapped to native C1/animation
  1A. A scan of all16 vanilla maps finds no prior use of that slot. No new pickup
  behaviour is invented; native collection and existing reward-health hooks apply.

## Coverage limits and remaining work

- The full natural route beyond the screen16 stall, backward travel, and a complete
  opening-to-boss-clear playthrough are unverified.
- Bounded cave/cliff climbs and checkpoint fixtures cover later segments, but do
  not replace a continuous traversal. Enemy balance and damage-free feasibility
  are not established by those fixtures.
- The three source-art references still report REVIEW. Static decoder agreement
  proves binary consistency, not visual fidelity or live scrolling correctness.
- Stage-select/intro portrait integration and the Strike the Earth arrangement
  remain pending. The source-based portrait converter exists; no portrait has
  been inserted into these scenes. Stage music remains the native Drill theme.

Validation results for this frozen build are recorded in `docs/ACTIONS.md`.
No ROM or user source upload is distributed by this checkpoint.

Final checks passed:443 CPU checks,7 compiled stage contracts,15 art-checker
tests, and24 Mesen segment/boss checks (fall4, climbs8, boss movement12).
The full38-screen static audit has zero generated-versus-ROM pixel/collision
differences. Its three source-art references still require review. The full-route
diagnostic remains BLOCKED; the passing targeted checks do not override that result.
