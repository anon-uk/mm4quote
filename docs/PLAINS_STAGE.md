> **Current status (2026-10-31):** The runtime uses Drill Man's native 23-screen
> route and its existing reskin, with corrected menu background restoration.
> The newer approved art and waterfall animation are saved separately and still
> require ROM integration. See [PLAINS_SCENERY.md](PLAINS_SCENERY.md).
> The 38-screen reconstruction and route notes below are historical.

# Plains of Passage as Drill Man's stage (stage 2) - Claude

Current wrap-up status: **unfinished**. See `docs/PLAINS_KNOWN_ISSUES.md` for the
screen16 cave traversal stall, corrected room-counter assumptions, final build
identity and verification limits. Enemy/pickup placement is now authored; a full
opening-to-clear playthrough is still required.

## Codex continuation (user approved, 2026-10-29 EDT)

Current generator builds 38 screens. Room lengths are `len(wins)-1`, including
vertical arrival screens. Full-opening replay exposed that subtracting the arrival
screen clamps scrolling before the last screen; that earlier correction and its
counter fixtures were wrong. CE8B advances the draw cursor $2A, not the camera $F9.
B emits A3, D emits65, F/H emitA5. The middle checkpoint starts at screen23 and
uses the same relative origin as a normal F arrival. Boss arena remains37.

Scenery now uses the full 96-pixel clean tileset sky, places the tower at source
height on the second alternating screen, and excludes foreground tree colours
from its crop. The upper tower patterns are protected during tile merging;
over-budget protected art raises an error. The existing tree construction stays.
Opening diagnostics: `build/plains-continuation-art/index.html`. Source-reference
differences still require review; these corrections do not claim exact map fidelity.

`python3 -I tools/verify_plains.py` uses ignored checkpoint-fixture ROMs to compare
the a deliberately shortened room table with the correct B3 fall, check the cave CHR upload, and test
the middle checkpoint. It does not claim a controller-only traversal from start.
`verify_shovel.py moves` derives its expected arena page from the route.
Full route traversal, reverse transitions and enemy-balance validation remain open.

### Cave/cliff climb corrections

The E shaft is stored bottom-to-top (`E1`, then `E0`), matching MM4's upward
room screen numbering. Lower entry ladder column10 aligns with D's exit; the
upper screen uses column2 continuously and aligns with F's arrival. The crossing
platform spans the waterfall so Quote can walk between ladder columns safely.
The F exit and G shaft use column12: the old column5 exit kept the camera short
of the room endpoint, preventing the climb transition.

Run `python3 -I tools/verify_plains_climbs.py` for checkpoint-fixture route tests:
lower-cave entry through E to F, E's platform crossing and cave-to-outdoor CHR
restore, and F through G to H. Positions are supplied at the starting ladders;
subsequent route movement is controller-only. These remain bounded segment checks,
not a full-stage playthrough. Enemy placement is now authored; final full-stage validation is in progress.

User: close recreation of Shovel Knight's Plains of Passage replacing stage 2, from
`assets/plains/` (see `docs/HANDOFF_CLAUDE_STAGE.md`). Decisions (2026-10-29):
- **Scope:** "Take creative liberties and keep what you think should stay and trim off
  whatever is unnecessary." (MM4 holds one linear chain of at most 48 screens; the boss
  gate/corridor/arena, stage-2 screens 20-22, stay for Codex's Shovel Knight fight.)
- **Backdrop:** static scenery (sky, cloud band, pine treeline drawn into the one
  background layer).

## Findings
- Map: 6832x1280 = 427x80 cells of 16 px; void colour (28,96,126); about 49 NES screens
  of level. Shovel Knight's colours are NES palette colours.
- **Tile counts rule out a pixel conversion:** 4,320 distinct 8x8 tiles over the level
  (NES background: 256); 1,030 of them have more than 4 colours. After mapping to 4 BG
  palettes, each 1024-px stretch still needs 550-1,755 distinct tiles. Preview of the
  palette mapping (looks right) and of forcing 240 tiles (blocky): `tools/plains_preview.py`.
  So the stage is rebuilt as an NES-style tileset (repeating terrain/scenery pieces drawn
  from the source art) on the map's own layout.
- Palette plan (backdrop $21): sky $30/$31/$1C, forest $0C/$1C/$0F, dirt $07/$17/$0F,
  grass $09/$2A/$0F.

## MM4 stage format (bank $20 + stage; stage 2 = bank $22)
- Metatiles (16x16): tiles $A000/$A100/$A200/$A300 (TL, TR, BL, BR); $A400 = collision
  (& $F0: $10 solid, $30 spikes, $40 ladder, $60 water; $50 Drill's quicksand-like) |
  palette (& $03). Blocks (32x32) $A500 + 4 x id. Screens $A900 + $40 x id (8x8 blocks).
  Screen list $B500 (stage 2: 23 screens $00-$16; 0-19 stage, 20-22 boss gate/corridor/arena).
- $B530: per room/section, low nibble = length in screens, bits $30/$C0 = scroll/transition
  type ($C0: vertical, sets mirroring). $B540: 4-byte checkpoint/warp entries. $B590/$B5A0:
  palette set per section ($48). Enemy lists $B100-$B2FF, $B300 = first enemy per screen.
  $B700: weapon damage table for weapon 2 (keep).
- Still to decode before building: exact $B530 bit meanings, background CHR set loading
  per section, checkpoints.

## Stage-2 structure (decoded 2026-10-30, vanilla ROM)
- $B530 room table: `21 80 A1 41 62 80 A2 26 30 30`; low nibble = screens - 1, so rooms
  are [0-1] [2] [3-4] [5-6] [7-9] [10] [11-13] [14-20] [21] [22] = 23 screens (upper bits:
  scroll/transition type, not yet fully mapped; $80/$A0 rooms are the ladder climbs).
- BG patterns are CHR-RAM $0000-$0FFF (PPUCTRL $FF = $88), uploaded at stage start.
- Plan: **keep this room topology** (scroll directions, ladder exits between rooms,
  checkpoints $B540, boss gate 20-22) and replace each screen's metatiles/blocks/art with
  the Plains vocabulary from tools/plains2chr.py. That keeps MM4's transitions, warps and
  boss access unchanged and limits the route audit to terrain per screen.
- Render helper used: Mesen CHR/palette dump + ROM screens (scratch script, to be added as
  tools/render_stage.py when the build step lands).
