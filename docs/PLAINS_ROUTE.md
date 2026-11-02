# Continuous Plains route audit

`tools/verify_plains_route.py` replaces the retired map driver's missing recorded
route and bank52 assumptions. It plays the installed 23-screen Drill/Plains stage
in Mesen from the normal opening through both native boss doors. The legacy
`verify_drill_reskin.py` and `drive_plains.py` entry points call the same audit.

```
python3 -I tools/verify_plains_route.py --clear
python3 -I tools/verify_plains_route.py --survival
```

The default run holds HP at28. `--survival` disables health writes during both
travel and the common boss-door helper. The stage-start harness initializes a
new game normally; there are no later position, checkpoint, progress, enemy,
weapon, level, ammo or Booster-fuel writes. Quote uses the starting Polar Star,
native enemy collisions, pickups, ladders, spike rooms and limited Booster fuel.
A unique ROM basename isolates each run from Mesen's centralized battery saves.

The controller brakes for ladders, uses safe cave landings, takes short jumps
under the lower cave's spike ceiling, and climbs the final outdoor stairs. It
reads game state to choose inputs. It does not replace any game AI or physics.
`--clear` follows the stage traversal with a controller fight and then checks the
native Drill clear bit and Whimsical Star reward. The fight uses the weapon and
levels earned during travel; it does not replenish levels or supplies.

Assertions cover all ten rooms in first-visit order, all23 screens, living31HP
Shovel Knight, the starting weapon and, with `--clear`, defeat and rewards. A death,
frame limit, emulator error or missing read fails the run. Logs, screenshots and
JSON with the ROM hash, checks and compressed travel inputs go to
`build/plains-route-{protected|survival}[-clear].{log,json,png}`. Inputs describe
travel up to the second door transition; they exclude the separate door-completion
helper and optional fight. They are diagnostic recordings, not a guaranteed
frame-identical replay across emulator power-on states.

## Recorded results (2026-11-02)

ROM SHA1: `85be1093d76ecd5402782fe7e781359ddc84f393` (game bytes unchanged).

Protected opening-to-clear: PASS. All ten rooms/all23 screens, both doors and the
31HP Shovel Knight fight completed. Starting Polar Star retained; the controller
fight took2922 video frames, followed by native reward reads `[117,2]` (Drill clear
and Whimsical Star). These are real stage/fight/reward paths with held HP.

The first formal run reached and defeated the boss but Mesen exited255 before
its reward read. Its stderr was not captured. That incomplete run is not a pass;
a subsequent run using a unique basename passed the complete sequence. No ROM
fix or known cause of the earlier emulator exit is claimed. The harness now
preserves stderr. In the managed sandbox, Xvfb requires permission to create its
local listening socket; a working display was used for subsequent checks.

The earlier exit255 is now explained by Mesen2.1.1's own100-second default
runner deadline, separate from Python's timeout. Its
[command-line helper](https://github.com/SourMesen/Mesen2/blob/2.1.1/UI/Utilities/CommandLineHelper.cs)
sets100 seconds and accepts `--timeout=...`; its
[test runner](https://github.com/SourMesen/Mesen2/blob/2.1.1/UI/Utilities/TestRunner.cs)
returns-1 (shell255) when that deadline expires. `mesen.Run.go` now passes the
caller's budget to Mesen, with five seconds left for shutdown. This changes test
execution only. Longer runs no longer silently inherit the100-second cutoff.

## Native-enemy cleanup (2026-11-02)

The user requested removing the remaining Mega Man enemies and publishing a ROM.
The preserved-map list incorrectly included hostile map IDs5C/6B/72 (runtime
objects8E/A1/B0) as pickups. Removed13 placements: five cave enemies, five later
outdoor enemies and three ladder-room enemies. Genuine C1 pickups and the B8
boss entrance remain at their original coordinates. All four converted Shovel
Knight species remain. Spawn arrays and indices now regenerate without the
source-art ZIP and propagate to all ten room banks.

Cleanup ROM SHA1: `3e04271c24f45cbaedba9dffd3b765e053f153da`. Its protected
opening-to-clear run PASS: all23 screens, no unconverted live attackers,31HP boss,
2639-frame final controller fight, native clear bit and Whimsical Star. All four actor
fixtures, real Polar Star enemy death, independent preserved-pickup/spawn-bank
checks, all23 scenery/control-data checks, core CPU suites and vanilla checksum
PASS. A clean rebuild reproduces these exact ROM bytes.

An early no-health-write probe failed at a spike after the enemy removals changed
its timing; it is not survival evidence. The controller now uses native Booster
flight below the cave overhang and explicit platform landings in the ladder room.
Final cleanup-ROM validation: PASS for both modes on the same ROM hash. The
unprotected route reached living31HP Shovel Knight with18HP left, without health
writes during travel or the doors. The final protected repeat (through the legacy
entry point) completed the real fight in2639 frames and native reward `[117,2]`.
Both audits observed zero unconverted hostile actors. The core Mesen all-stage
startup suite and85-frame cynes/Mesen cross-check also pass on this ROM. This establishes survival
to the boss; boss-fight survival without health protection remains unverified.

This audit establishes one route. It does not establish human difficulty, exact
Divedrake behavior, all weapons/alternate routes, or fortress/full-game coverage.
The protected clear does not establish survival through the boss fight.
