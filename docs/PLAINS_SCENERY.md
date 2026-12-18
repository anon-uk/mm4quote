# Approved Plains scenery and animated waterfalls

The approved detailed art and background-waterfall animation are now installed
in the runtime ROM. The native 23-screen Drill route, collisions, ceiling hazards,
checkpoints, pickups, music and boss trigger remain intact.

![Approved stage art](previews/plains/stage.png)

![Approved waterfall loop](previews/plains/waterfalls.gif)

## Rebuild and allocation

Run `./build.sh`. It regenerates the approved art with `plains_art_preview.py`,
the eight animation phases with `plains_waterfalls.py`, and room-specific runtime
data with `plains_runtime_art.py`. Inputs are the committed references in
`assets/plains/` and the native vanilla route; no uploaded source sheets are needed.
Generated previews/reports are ignored under `build/plains-art/` and
`build/plains-waterfalls/`. The packed runtime atlas is `runtime-atlas.png` and
its budget report is `runtime-report.json`.

A single outdoor set could not hold the approved artwork. Each of the ten native
rooms now owns a data bank ($64–$6D); five CHR banks ($6E–$72) each store two 4 KB
room backgrounds. Logical stage-data bank $22 selects the current room. Shared
routing, spawn and door tables are copied by `plains_post.py`; inactive screens
retain collision-identical blank placeholders for transition access. Native gate
metatiles $FD–$FF are reserved. Room sets fit 256 patterns, 256 blocks and the
available metatile IDs. The old $51/$52 backgrounds are reclaimed and filled $FF.
The ROM header/mapper are unchanged by this optimization.

Cloud contours/colours, full grass-cap cells with matching soil, transparent ladder
gaps, correctly directed hazards and the brown native gate retain exact approved
pixels. Rooms exceeding 256 patterns reuse nearest unprotected soil/forest
variations. This is a measured compromise: room 8 (boss corridor) is completely
pixel-identical; the largest room 7 changes 4,232 indexed pixels across seven
screens. Both cave rooms preserve every approved pixel. See the generated report
for each room, rather than assuming the entire runtime is lossless.

`hack/plains.asm` loads the complete room background at initialization, checkpoint,
menu restoration and room changes, with rendering off. During room pans the
background stays dark until the target palette can be restored. This avoids
showing the old nametable with the new room's pattern meanings. Sprite patterns
are left alone. The fixed-bank stubs are tightly packed: the horizontal branch
must remain four bytes; $E261's native RTS and Shovel's $E259 stub must survive.

## Runtime animation

`hack/plains_water.asm` runs in bank $50:$8800 through the HUD's bank dispatcher.
In cave rooms 3/4, it updates four shared patterns through MM4's normal NMI queue,
with four 16-byte records in one coherent update. Eight phases move downward by
two pixels; the interval is five available game updates and respects queue busy
state. Only water patterns change, never foreground, outlines or sprite CHR.
Pattern IDs live at $50:$8C00, with 512 frame bytes at $50:$9000.

SRAM $60B0/$60B1 hold tick/phase; $60B2 marks a pending horizontal palette restore.
These are reserved scratch bytes below protected music at $6100. Room loading
resets the animation; initialization clears pending palette state.

## Verification and limits

`tools/verify_plains_scenery.py` independently decodes all 23 runtime screens,
compares them with the packed reference and checks unchanged control/route data.
Mesen checks all checkpoints, exact CHR/menu/palettes, cave entry/exit, coherent
water animation and both boss gates to living 31-HP Shovel Knight. Animation
checks require complete CHR to match one of the eight phases, at least four
observed phases, and no changes outside the four water patterns.

A continuous controller-only opening-to-clear Plains route and complete fortress
regression remain open. Checkpoint/transition fixtures do not establish those.
See `ACTIONS.md` for exact test outcomes, and `SHOVEL_STAGE_ENEMIES.md` for the
separate enemy implementation and unfinished Divedrake behavior correction.

The runtime atlas renderer now uses the ROM's black universal background rather
than the legacy helper's sky blue. This corrects the review image only; the ROM
already used black. The resulting `runtime-atlas.png` matches the independently
decoded `build/plains-review/rom-atlas.png` pixel for pixel.

## Sky/ground pattern split and kit clouds (2026-12-17, Claude)
User: "the clouds do not match" (and "terrain/dirt blocks"). Changes:
- Sky: the kit's own parallax cloud layer (`plainsOfPassage.png` rows 0-107 from x=65, 256 px wide;
  its wrap seam is a minimum-error vertical cut against the kit pixels before x=65), with the
  128-px map window's pines/hills composited in front (`plains_art_preview.py` `_cloud_band`).
- That needs >256 background patterns, so outdoor rooms are split: `plains_runtime_art.py` picks a
  metatile row per room (`Plains_SplitRow`, bank $50 $8C20; 5-6 today); rows above use a sky set
  (CHR banks $73-$77), rows below the ground set ($6E-$72); the split row, gates and blank are
  shared IDs. Raw 444-488 patterns per room now pack with 54-1605 changed pixels (was a 256 merge).
- Runtime: `hack/plains_split.asm`. NES 2.0 header with 32 KB CHR-RAM (`tools/expand.py`). The NMI
  lookup at $3E:C0E1 calls save-RAM code at $7F20 that maps the sky set (1 KB banks 8-11) when $F0 = 90;
  an MMC3 IRQ 4 lines into the split row maps the ground set (0-3). `Plains_SplitTick` (from the
  waterfall tick) keeps $F0 = 90 while in an outdoor room and leaves other code's $F0 alone; a 3-frame
  keepalive makes a stale 90 harmless elsewhere. Reset: `Quote_Reset`'s body moved to bank $49
  (`Quote_Reset49`, called after MM4's RAM clear at $FE7F; $FE02 is MM4's own again) and copies the code.
  The sound path ($3F:FF60) now keeps $F2 current so the handlers' "$8000 from $F2" restore is race-free.
- Grass caps: the source cap's dark-green underside stays a separate shade (terrain brown), so the blade
  fringe is jagged over the soil instead of a flat lime bar; still no black pixels in the grass.
- Caves fit in 256 patterns already (133/152); their noise is the cave art itself, not packing (open).
- Checks (Mesen): verify_plains_scenery (static decode now reads the sky set), route protected / --clear /
  --survival, shovel enemies, boneclang, menu, test_mesen, test_game all pass. cynes renders the split
  too (test_game passes) but Mesen is authoritative.

## Cave rock (2026-12-18, Claude)
User: "cave tiles look noisy". Cave rock was dense cobble in every solid cell. Now, as in the source
caves, rock is black inside with a 10-px cobble rim along every exposed side/corner (the kit's sparse
edge tiles are no longer used in caves; grass caps and spikes unchanged). Rooms 3/4: 173/191 patterns.
Mesen: scenery, route protected/--survival/--clear, shovel enemies, boneclang PASS.
