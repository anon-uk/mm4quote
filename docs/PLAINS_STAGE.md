# Plains of Passage as Drill Man's stage (stage 2) - Claude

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
