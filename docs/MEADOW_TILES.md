# Meadow tiles: original art for stage 2

`tools/meadow_tiles.py` draws the tileset for Shovel Knight's stage: a forest edge in full daylight, with standing stones in
a glade, a windmill above the treetops, an ivy-grown ruin, and caves ("meadow" is the first draft's name). Every pixel comes from that file (text or code). Nothing is
taken, traced or recoloured from `assets/plains/`, the earlier Plains art or another game.

    python3 -I tools/meadow_tiles.py                 # rule checks and pattern counts
    python3 -I tools/meadow_tiles.py <directory>     # also tiles_sheet.png and tiles_mock.png (3x)

`MEGAMAN_SHEET=<the user's sheet>` puts Mega Man in the mock picture (the sheet is not committed).

## Interface
- `TILES[set][name]` = (palette 0-3, 16x16 colour indices); sets `out` and `cave`.
- `PAL[set]` = four palettes of colours 1-3. Colour 0 is `$0F` everywhere.
- `compose(rows, set, landmark, x0)` = a 16x16 cell grid -> `(img 256x256, pal 16x16)`, the form
  `tools/plains_runtime_art.py` uses for its `images` / `palettes`. Cell letters: `CELLS`. It picks edges, ends, corners and
  variants by itself; `x0` (the screen number) varies them. Collision is not decided here.
- `backdrop(landmark)`: `trees`, `mill`, `stones` or `plain`; 256 px, seamless sideways, any order. All share clouds, bushes and forest floor.
- `cave_backdrop()`; `water_phase(0..7)`: the waterfall's four 8x8 patterns, 2 px further down each phase
  (`waterfall_0..3` are phases 0, 2, 4, 6).
- `landmark_cells(landmark)`, `clashes(rows, landmark)`: see Rules. `room([img, ...])`: a room's patterns (sky set, ground set, best split row).

## Palettes
| | outdoor | cave |
|---|---|---|
| 0 | air: sky `$21`, white `$30`, shade `$31` (clouds, water) | water `$31 $21 $11` |
| 1 | foliage: sky `$21`, fern `$1A`, deep `$0B` (forest, ivy, reeds) | rock and wood `$37 $17 $07` |
| 2 | earth: grass `$29`, clay `$17`, ochre `$27` (ground, logs, pits, ladders, gate) | stone `$10 $37 $00` |
| 3 | stone: sky `$21`, tan `$37`, grey `$00` (ruin, stones, windmill, spikes) | far arcade `$13 $03 $02` |

Colour 1 is the sky in palettes 0, 1 and 3, so clouds, trees and stones can end inside a cell. The forest is only black and two
deep greens; bright grass, clay and tan belong to things that can be stood on, climbed or feared. Light comes from the upper right.
The native gate needs its colours remapped (`GMAP` in `plains_runtime_art.py`), or use the `gate` tile.

## Names
**Ground (out):** `grass_mid`, `grass_mid_b`, `grass_mid_c`, `grass_left`, `grass_right`, `grass_single`; soil near the surface `soil_0..3`
(single cells) and `soil_a0..a3`, `soil_b0..b3` (2x2 groups, index = 2 * (row % 2) + column % 2); further down `deep_0..3` (same index);
sides `soil_left`, `soil_right`, `soil_column`, `deep_left`, `deep_right`; inner corners `soil_inner_left/_right/_both` (a wall beside lower ground: its turf
runs in); `soil_bottom`, `soil_bottom_left/_right/_single`; `ledge_left/_mid/_right/_single`; `pit_0`, `pit_1`, `pit` (a drop, from the top down).
**Wood (out):** `plank`, `plank_b`, `plank_left`, `plank_right` (a fallen log); `ladder`, `ladder_top` (in the ground); `ladder_sky`, `ladder_sky_top` (a pegged trunk, in the open).
**Hazards:** `spikes`, `spikes_down`.
**Ruin (both sets):** `ruin_wall_0..3`, `ruin_top`, `ruin_top_b`, `ruin_pillar_top/_mid/_base`, `ruin_arch_left/_right`, `ruin_window`; outdoors also
`ruin_arch_left_dark/_right_dark` (in front of the forest), `ivy` (on a wall), `ivy_hang`, `ivy_long`, `ivy_end` (hanging).
**Water:** `water_top`, `water`, `foam` (pool cell under a fall), `waterfall_0..3`. **Decor (out):** `tuft`, `reeds`, `mushroom`, `fringe_0/1` (blades behind the ground's edge).
**Cave:** `rock_0..3`, `rock_floor_0..3`, `rock_ceiling_0..3`, `rock_left_0..3`, `rock_right_0..3` (index as above: the slabs run on from cell to cell),
`rock_floor_left/_right/_single`, `rock_ceiling_left/_right`, `rock_column`, `rock_ledge`, `rock_ledge_left/_right/_single`, `plank`, `ladder`, `ladder_top`,
`crystal` (= `pebbles`, decor), `gate`. `rock_left`, `rock_right`, `rock_ceiling` = their variant 0.

## Rules
- **Logs and open ladders fill their whole cell**, so what is behind them does not matter. Logs show bark up to a thin line of moss; solid ground has deep turf.
- **Joins:** soil's layer lines meet at heights 3 and 11 of every cell border, turf is 6 deep at every border; `check()` tests the first.
- **Drops:** `compose` darkens an air cell from row 8 down when it lies between solid cells of its own screen with only air or
  spikes beneath it. A drop that crosses the screen's edge must be written with `p`.
- **Landmarks** fill whole cells (`landmark_cells`). Only solid ground or ruin wall that continues to the bottom of the screen may cover
  them. Logs, ledges and ladders must stay out: `clashes` must be empty.
- Hanging ivy (`I`) needs stone directly above. Decor has no collision of its own.

## Pattern counts
The limit is 256 patterns for each of a room's two sets. Check a real room with `room()`. The mock screens, as printed by the script:

```
out: 82 metatiles, 230 patterns with every tile used
cave: 60 metatiles, 128 patterns with every tile used
cave set, scenery plus every cave tile: 188
meadow 367 patterns, split at row 7: 209 in the fuller half landmark clashes: []
stones 340 patterns, split at row 8: 201 in the fuller half landmark clashes: []
ruin 254 patterns, split at row 10: 152 in the fuller half landmark clashes: []
cave 119 patterns landmark clashes: []
cave2 139 patterns landmark clashes: []
trees 338 patterns, split at row 8: 192 in the fuller half landmark clashes: []
one room with meadow + trees -> sky set, ground set, split row: (247, 216, 8)
one room with stones + trees -> sky set, ground set, split row: (253, 239, 8)
one room with meadow + ruin -> sky set, ground set, split row: (260, 266, 7)
one room with ruin + trees -> sky set, ground set, split row: (241, 235, 8)
```

Do not mix `mill` and `stones` in one room. A windmill screen with a full ruin screen is also over the limit.
Every outdoor tile together is 230 patterns, on top of 57 for the forest floor, so no room can use them all.
Not run in an emulator: the counts and pictures come from the drawing code.

## The boss arena's windmill (three frames, one tilemap)

`compose(rows, "out", "arena", x0, frame=0|1|2) -> (img, pal)`: the sails turn 30 degrees a frame, and four equal sails look the
same after 90, so frame 2 is followed by frame 0. Suggested speed: 10 game frames each. `pal` is the same in all three frames.
Everything that moves is above y = 112. Put nothing in front of rows 0-6, columns 5-10.

`pack_arena(frames, others=[]) -> dict`, where `frames` are the three images and `others` images that share the sets:
- `split`: the split row (7 for the empty arena). The sky set draws the rows down to and including it, the ground set the rows below.
- `ids`: 32 x 32 pattern numbers, one tilemap for all frames; `other_ids`: the same for each of `others`.
- `sky`: three lists of 256 patterns of 64 bytes (one colour index a byte). They differ only in $00-$7F.
- `ground`: 256 patterns.

To animate, switch only the 2 KB bank behind the sky set's $00-$7F: three banks, no tilemap, attribute or palette writes. The split
row's patterns have equal numbers in both sets, from $81 up, because $00-$7F belongs to the mill; $00 is blank. The function reads
its own result back and compares it with every picture. 127 patterns move, so the mill cannot take more.

`grove` is the arena's own wood and clouds without the mill, for the screens before it. `pack_arena` takes it: the arena with
screens 18-21 on `grove` as `others` needs 127 moving, 49 split-row, 78 sky and 69 ground patterns, so one sky set serves
all of them and nothing has to be changed at the arena's gate.
