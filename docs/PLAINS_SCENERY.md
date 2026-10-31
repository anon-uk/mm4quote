# Approved Plains art and background-waterfall animation

The user approved the static scenery and waterfall animation on 2026-10-31.
The approved previews and their reproducible generators are saved in this repo.
**They are not integrated into the ROM yet.** The runtime retains its existing
Drill Man reskin, with the pause-menu restoration fix described below.

![Approved stage art](previews/plains/stage.png)

![Approved background-waterfall animation](previews/plains/waterfalls.gif)

## Reproduce the approved art

From the repository root, with the Python environment installed:

```sh
VANILLA=1 ./build.sh
python3 -I tools/plains_art_preview.py
python3 -I tools/plains_waterfalls.py
```

The generators use the two committed source references in `assets/plains/` and
the native route in `build/vanilla.nes`. No uploaded sheets, ignored intermediate
images, or previous preview folders are required. Both accept `--out`; the
waterfall generator also accepts `--atlas` to select another generated atlas.
Outputs are ignored under `build/plains-art/` and `build/plains-waterfalls/`.

- `tools/plains_art_preview.py` reproduces the approved 23-screen artwork and
  outputs the atlas, review image, indexed `art-data.npz`, and `art-report.json`.
  `tools/plains_art_scenery.py` supplies its source-derived backdrop elements;
  it is separate from the runtime's `tools/plains_scenery.py`.
- The selected clouds retain their white/pale-cyan/blue colours and contours.
  The normal MM4 gate keeps its original pixel patterns with a brown tint.
- The grass cap remains continuous, with source blade/leaf clumps and matching
  soil colours/texture underneath. Original ceiling hazards remain dangerous
  and point downward. All 50 ladder cells preserve the backdrop between bars.
- `tools/plains_waterfalls.py` animates the repeated source water texture in
  cave screens 5–9. Outlines, openings, foreground and other scenery stay fixed.
  Eight phases move downward by two pixels each, at roughly five game frames per
  phase. Four shared CHR patterns require 64 bytes per phase, 512 bytes total.
  It outputs a GIF, per-screen GIFs, CHR frames and `animation.json` with tile
  locations and timing. This is animation data and an art preview, not game code.

## Integration still needed

The approved detailed artwork exceeds the existing shared outdoor pattern and
metatile budgets. The report measures 469 outdoor patterns and 265 metatiles,
versus a 256-pattern set and the metatile space reserved around native doors.
The cave art measures 179 patterns. Some individual outdoor room sets also need
packing work. The generators intentionally do not merge away approved details.

The next implementation must resolve that allocation, install the approved data
and waterfall update routine, then verify it in Mesen. Preserve the selected
clouds, grass/soil treatment, native brown gate, native route, hazard meanings,
checkpoints, approved music, boss/intro and 31-HP boss health. Do not describe the
preview generators or GIF as a completed runtime implementation.

The enemy sprite ZIP was supplied "just for you to note" for a later pass. This
work does not replace Shovel Knight's remaining MM4 stage enemies.

## Runtime fix included with this work

Closing the native menu used a separate graphics set `$22` that restored MM4
patterns over the Plains background. Bank `$28:$BB89` now points its first-128-tile
restore descriptor at Plains CHR, preserving the `$FF` sentinel at `$BB88`.

Caves restore their own first 2 KB through `Plains_MenuRestore`, in bank `$47`
after `Quote_MenuCodeEnd`, below `$9000`. It runs while rendering is off, preserves
X and the prior `$F6` bank, and leaves sprite patterns alone. No extra fixed-bank
space, RAM, ROM banks, route data or enemy placements are allocated or changed.
The rejected draft-art tables are excluded from the runtime patch.

## Checks and limits

- Freshly generated atlas/review pixels and all eight GIF frames match the
  approved review artifacts exactly. Generation checks matching cap soil, all
  ladder backgrounds, source cloud pixels and the native gate patterns.
- Animation checks require an unchanged approved first frame, changes only in
  water tiles, downward movement, loop closure and exact decoded GIF colours.
- `python3 -I tools/verify_plains_scenery.py` independently decodes every runtime
  screen and checks native control/route contracts, all three checkpoints,
  palettes/menu restoration, both cave transitions and living boss access in
  Mesen. It verifies the current runtime, not installation of the approved art.
- Menu and Grasstown regression suites, CPU sprite-bank/Shovel/music checks, and
  the unchanged vanilla checksum also apply to the runtime menu fix.

A continuous controller-only opening-to-clear Drill-route run is still open;
`verify_drill_reskin.py` has no recorded route. Full-game/fortress regression
is not established by this work. See `docs/ACTIONS.md` for verification outcomes.
