# Meadow tiles: original art for stage 2

**2026-12-22: now a forest edge** (user: less pastel, "more like a forest"). The outdoor palettes and scenery below are being rewritten; `PAL` and `report()` in the code are right where this file differs.

`tools/meadow_tiles.py` draws a new tileset for Shovel Knight's stage: a late-afternoon meadow with standing stones,
a windmill, ivy-grown limestone ruins and clay caves. Every pixel comes from that file (text or code). Nothing is taken,
traced or recoloured from `assets/plains/`, the earlier Plains art or another game, and the earlier motifs
(pines, streaky clouds, cobbled soil, flat lime grass bar) are not used.

    python3 -I tools/meadow_tiles.py                 # rule checks and pattern counts
    python3 -I tools/meadow_tiles.py <directory>     # also tiles_sheet.png and tiles_mock.png (3x)

`MEGAMAN_SHEET=<the user's sheet>` puts Mega Man in the mock picture (the sheet is not committed).

## Interface
- `TILES[set][name]` = (palette 0-3, 16x16 colour indices); sets `out` and `cave`.
- `PAL[set]` = four palettes of colours 1-3. Colour 0 is `$0F` everywhere.
- `compose(rows, set, landmark, x0)` = a 16x16 cell grid -> `(img 256x256, pal 16x16)`, the form
  `tools/plains_runtime_art.py` uses for its `images` / `palettes`. It picks edges by neighbours. Cell letters: `CELLS`.
  Collision is not decided here. `x0` (the screen number) varies the soil.
- `backdrop(landmark)` with `trees`, `mill`, `stones` or `plain`: 256 px, seamless sideways, and the four have the same
  meadow (rows 10-15) and clouds. `cave_backdrop()` for caves.
- `water_phase(0..7)`: the waterfall's four 8x8 patterns, 2 px further down each phase, for the present eight-phase
  animation. `waterfall_0..3` are phases 0, 2, 4, 6.
- `landmark_cells(landmark)`, `clashes(rows, landmark)`: see "Landmarks".

## Palettes
| | outdoor | cave |
|---|---|---|
| 0 | air: sky `$31`, cream `$37`, haze `$22` (clouds, downs, water) | water `$31 $21 $11` |
| 1 | foliage: sky `$31`, lime `$39`, leaf `$29` (trees, field, ivy, reeds) | rock and wood `$37 $17 $07` |
| 2 | earth: grass `$1A`, clay `$17`, ochre `$27` (ground, gate, pits, buried ladder) | stone `$10 $37 $00` |
| 3 | stone: sky `$31`, cream `$37`, grey `$00` (ruins, stones, windmill, spikes) | far arcade `$13 $03 $02` |

Colour 1 is the sky in palettes 0, 1 and 3, so clouds, trees and stones can end inside a cell. The field is pale and has
no black; all ground, hazards and stepping places are dark or outlined in black. That is what separates them.

The native gate's pixels need their colours remapped (`GMAP` in `plains_runtime_art.py`) for these palettes, or use the
`gate` tile here: earth palette outdoors, rock palette in caves.

## Names
**Ground (out):** `grass_mid`, `grass_mid_b`, `grass_left`, `grass_right`, `grass_single`; `soil_0..3` (any order),
`soil_left`, `soil_right`, `soil_column`, `soil_bottom`, `soil_bottom_left/_right/_single`; `ledge_left/_mid/_right/_single`
(one cell high); `pit_0`, `pit_1`, `pit` (a drop, from the top down).
**Wood:** `ladder`, `ladder_top` (inside ground, black behind); `ladder_sky`, `ladder_sky_top`, `plank` (in front of the scenery).
**Hazards:** `spikes`, `spikes_down`. Soil continues under spikes, not grass.
**Ruin (both sets):** `ruin_wall_0..2`, `ruin_top`, `ruin_pillar_top/_mid/_base`, `ruin_arch_left/_right`, `ruin_window`;
outdoors `ivy` (on a wall), `ivy_hang` (= `ivy_end`, hanging free).
**Water (both sets):** `water_top`, `water`, `foam` (pool cell under a fall), `waterfall_0..3`. **Decor:** `tuft`, `reeds`.
**Cave:** `rock_0`, `rock_1` (inside), `rock_floor_0/_1`, `rock_floor_left/_right/_single`, `rock_left`, `rock_right`,
`rock_column`, `rock_ceiling`, `rock_ceiling_left/_right`, `rock_ledge`, `rock_ledge_left/_right/_single`, `plank`,
`ladder`, `ladder_top`, `crystal` (= `pebbles`: low round stones, decor only), `gate`.

## Rules
- **Planks and ladders in front of the scenery** use only black and the shared pale blue, so they look the same over sky,
  downs, trees and field. `compose` lets the scenery show through (`OPEN`, `BEAM`). Placing `TILES['out']['plank']`
  without `compose` gives a sky-coloured box in front of the field.
- **Drops:** `compose` darkens an air cell from row 8 down when it lies between solid cells of its own screen and has
  only air or spikes beneath it. A drop that crosses the screen's edge must be written with `p`.
- **Landmarks:** the windmill and the standing stones fill whole cells (`landmark_cells`). Only solid ground or ruin wall
  that continues to the bottom of the screen may cover them. Planks, ledges, ladders and enemies' ledges must stay out:
  `clashes` lists offending cells and must be empty. Use `trees` or `plain` where a screen needs the space.
- Ruin pillars, arches and windows have sky-coloured openings: keep them above row 9, or accept a pale opening in front of the field.
- Decor (`tuft`, `reeds`, `crystal`, ivy) has no collision of its own.
- The turf has no black inside it: its only dark line is the shadow under the lobes (`check()` tests this).

## Pattern counts
The room limit is 256 patterns for each set. A split at row 8 (the last row of sky) or row 9 (the
top of the field) both work; `plains_runtime_art.py` picks the better one for each room:

```
out: 53 metatiles, 137 patterns with every tile used
cave: 42 metatiles, 95 patterns with every tile used
scenery trees: whole 212, rows 0-8 130, rows 9-15 83
scenery mill: whole 258, rows 0-8 176, rows 9-15 83
scenery stones: whole 235, rows 0-8 153, rows 9-15 83
scenery plain: whole 166, rows 0-8 84, rows 9-15 83
a room with trees + mill, split at row 8: sky set 200, ground set with every tile but the ruin's 241, with those too 268
a room with trees + mill, split at row 9: sky set 241, ground set with every tile but the ruin's 195, with those too 222
a room with trees + stones, split at row 8: sky set 180, ground set with every tile but the ruin's 242, with those too 269
a room with trees + stones, split at row 9: sky set 221, ground set with every tile but the ruin's 195, with those too 222
a room with mill + stones, split at row 8: sky set 227, ground set with every tile but the ruin's 259, with those too 286
a room with mill + stones, split at row 9: sky set 270, ground set with every tile but the ruin's 197, with those too 224
a room with plain + mill, split at row 8: sky set 196, ground set with every tile but the ruin's 242, with those too 269
a room with plain + mill, split at row 9: sky set 239, ground set with every tile but the ruin's 197, with those too 224
cave set, scenery plus every cave tile: 155
```

A room should mix at most two landmarks; all four together need more than 256 sky patterns. A real screen uses far fewer
ground tiles than the worst case above: the mock screens need 123-178 patterns in their fuller half.
