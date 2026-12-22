# Misery's stage: Grasstown scenery on Toad Man's route

The user selected keeping Toad Man's route (2026-10-30), using the supplied Grasstown
map as an art/design reference. The cues are grass-rimmed blue rock, dark recessed
vine walls, ruined masonry and narrow shafts, with structures interrupting open
passages. This is a scenery conversion, not a copy of Grasstown's map geometry.

The active conversion is Claude's `tools/grasstown_reskin.py`, integrated with
`hack/grasstown.asm`. It learns terrain/grass placement from CSE2 `Weed.pxm/pxa`,
uses `PrtWeed.pbm` over `bkBlue.pbm`, and repacks the native route cell by cell.
All six collision/control bits are retained per cell, including bits 2/3 which
the first conversion dropped. Rooms, checkpoints, doors, water and current physics
are preserved; blocks/metatiles/layout indices are repacked. Art is quantized and
reduced to fit the NES budget (255 tiles, 250 blocks, 28 unique layouts).

Background bank `$58` is loaded by stage set 1 at `$28:$B909`. The native middle-stage
overlay now reloads our matching `$0800-$0CFF` slice instead of sewer art. Its native
enemy graphics entries are stopped so they cannot overwrite the new sprites.
Initial/checkpoint loading and later room sprite sets both load our enemy CHR.
Pause-menu return has its own graphics set `$21`; its first-128-tile restore now
also reads bank `$58`, rather than putting native sewer art over the new map.
Menu-borrowed background/enemy tiles are checked after a full open/close cycle.
The older `misery_stage.py`/`gen/misery_stage.asm` conversion is no longer included.

Quote's invisibility had two causes: stage 1's player priority entry `$3E:$C86C`
and its per-room priority cutoff table `$3E:$CFA1`. Both put sprites behind the
new opaque rock backdrop. They now keep sprites in front. Water/current collision
and movement code is untouched. Native palette events/animations are removed so they
cannot replace Grasstown's colours.

Rain and water (2026-12-18, `hack/grasstown_fx.asm`; the twelve rain sprites are gone):
- Rain is in the background, as in MM4. `tools/grasstown_reskin.py` numbers the
  backdrop-only patterns (palette 3, IDs 1-79) first and writes four copies of patterns
  $00-$7F with diagonal streaks (bank `$7A`). The stage load copies them into CHR-RAM
  units 8-15. Outdoors (`$F9 < 8`), Split_Nmi maps R0 to the next copy every 2 frames:
  the streaks fall and drift left with the wind. RAIN_LIVE (`$7FF4`) lasts 3 frames
  (lag), and Screen_Off (`$3E:C369` -> RAM `Split_ScreenOff`) puts R0 back before any
  menu or loader writes patterns. No rain underground.
- Water (redone 2026-12-22; user: "in certain areas ... it's just the same water stacked on top
  of itself"). Before: every cell showed one 16x16 picture for its collision code, surface line
  included. The canal (`$60`, screens 22-25) was Cave Story's still wave tile three rows deep;
  flow cells (`$80`/`$A0`) where water spills over a ledge (screens 11-13, 19-21) stacked a second
  surface; five flow cells MM4 leaves empty (screen 11, column 3) were painted as water; the falls
  repeated every 8 px. Now `water_kind` in `tools/grasstown_reskin.py` picks by place:
  one surface row, then calmer and darker rows in the canal; a flow with its surface only at the
  top; a fall for `$C0` and for flow cells under water; nothing in the empty ones. The spikes on
  the canal's bed stand in the dark water. Collision codes and currents are unchanged.
- Patterns `$F2-$FF` move: the canal's three pairs a step every 10 frames, on screens 22-25 only;
  elsewhere the falls (16 px period, 3 px a step) and the flows (2 px) a step every 5. Data and
  tables: bank `$50` `$8C40-$8F3F`. One pair a frame goes through MM4's `$0780` queue, only when
  neither `$19` (queue) nor `$1A` (scroll column, `$3E:D04B`) is set. Writing over a scroll column
  left stale columns: the green strips and broken stones the user saw in a first build.
- Check: `tools/verify_grasstown_water.py` (static, CPU and all 17 water screens in Mesen).
- 64 bytes in one frame overran vblank while scrolling (blank frames in Mesen); 32 do not.
- Palette 3 is `$0C,$01,$21` (light-blue streaks and water highlights).

## Enemies

`tools/grasstown_enemies.py` converts `NpcWeed.pbm`; `hack/grasstown_roster.asm` ports
the Cave Story AI (ActNpc026/028/031/035/094/095/103/104). Native health pickups
and Misery's boss trigger remain.

Placement (2026-12-18, user: "work on the Grasstown enemies"): the 34 spawns follow MM4's own Toad Man
list, each robot replaced by the Grasstown actor in its role:
- flier generator `$05` (screens 1-7) -> bat crossing the walkway;
- parachute robot `$14` -> jelly or flying critter on the ground below it (alternating);
- ground robot `$11` -> critter, with Mannans at two spots and a frog in the screen 20 shaft;
- ceiling robot `$47` -> hanging bat;
- canal fish `$4D` -> jelly in the water;
- Escaroo mid-boss (screens 18 and 21) -> Kulala, whose rooms (6, 9) load the Kulala set.

This replaces the earlier heuristic (24-28 spawns on wide landings).

All eight Grasstown actors (Critter, bat, hanging bat, Jelly, Kulala, Mannan, the
Mannan's shot, frog) now run a port of their CSE2 functions (2026-12-18, user: "exact
to cave story"): see docs/GRASSTOWN_ROSTER.md for the conversion rules and the few
deviations. MM4 supplies terrain collision, weapon hits, death and drops.

Types `$7A/$7B` reuse cut Dust projectiles. Empty map IDs `$89/$8D/$8F` select the
three enemies. Code/weather is bank `$5C`, sprite tables `$5D`, tiles `$5E`.
Sprite set `$5F` loads palettes 2/3 and tiles `$A0-$FF`; the arena reloads Misery's
own set `$2E`. Tile `$FF` of the sprite sets (the old sprite rain) is now unused. RAM: `$7FF3/$7FF4` (rain), `$6050/$6051` (water: frame and step).

Adding a later bank exposed an xkas gap-fill issue: the unused tail of Misery's sprite
animation table became zero instead of the previous expansion fill `$FF`. That could
delete her during the native intro. `tools/misery2chr.py` now explicitly initializes
the animation high-pointer table before writing its live pointers.

## Music

`tools/on_to_grasstown.py` arranges CSE2 `Weed.org` (On to Grasstown). Grasstown's script
selects `<CMU0005`, and `Stage.cpp` maps music 5 to WEED. Two pulses carry melody,
octave-answer and reduced harmony/countermelody; triangle carries bass; noise merges
kick/snare/hat parts. The original 256-step intro and 768-step repeat are retained.

The 3,463-byte compressed song is in bank `$59`, addressed by the driver at
`$F000-$FFFF`. Toad's native stage track is `$01`, header `$1E:$9073`.
`hack/music_ste.asm` now distinguishes Grasstown's `$F000+` window from Strike the
Earth's `$E000-$EFFF` window (bank `$53`). Boss music remains the RAM copy of Eyes of
Flame. No new song state occupies battery RAM.

Preview: `build/audio/on_to_grasstown.wav`, rendered from the built ROM. The user
requested listening before committing; the user approved the arrangement after listening.

## Verification and limits

- `tools/verify_grasstown.py` (also `verify_misery_stage.py` compatibility entry):
  per-cell control-bit invariants, all three live checkpoint loads, exact background
  and enemy CHR, actual Quote OAM priority, moving outdoor rain, boss access and music.
- `tools/verify_grasstown_enemies.py`: real AI state/movement and weapon defeat in
  Mesen. Explicit fixtures isolate enemies on the checkpoint-2 floor and hold Quote's
  HP. The bat fixture stays below the ceiling; placing it at y88 was inside terrain.
- `tools/test_grasstown_music.py`: actual MM4 driver pitches, tempo, intro/loop, noise,
  generated storage and optional Strike the Earth output comparison.
- `tools/verify_misery.py`: independent AI/damage/defeat checks plus real projectile
  collisions. A type-$75 bat formerly inherited Ring Man's `$77` boss-death response;
  projectile deaths now use ordinary enemy death, while Misery retains boss defeat.
- `tools/test_boss_health.py` and `tools/verify_boss_health.py`: 31 HP (the five-bit
  maximum), repeat-entry protection, full-bar/phase resets, proportional HUD and actual
  weapon damage. The common entrance includes fortress/refights; Wily phases each
  have their own 31-HP pool. This does not establish a full fortress playthrough.

`tools/verify_grasstown_route.py` verifies a continuous opening-to-Misery route in
Mesen, traversing the native main route and both boss doors. Blade is selected through
normal menu input. The fixture holds Quote's HP at 28; there are no position,
fuel, checkpoint, movement or enemy writes during traversal. Nine waterfall
waypoints and twelve water/spike landings use normal Booster fuel and native
momentum. This proves one protected controller route, not human survival difficulty.
The same test with `--survival` removes health holding from traversal and the
boss-door walk. It also passes; the expanded-roster follow-up arrives at Misery with 20 HP. Human difficulty
assessment, alternate routes/weapons and a full fortress/game run remain open. Misery's new intro uses 2x CSE2 hover/blink/cast poses, her existing name/portrait,
and the native intro timing. `tools/verify_misery_intro.py` checks live pose tiles,
name, sprite limit, stage landing, and preservation of Shovel Knight’s intro.

Low-HP Misery's scanline check now passes at 13 against the existing limit 14.
Lossless body-grid packing plus compact 8x8 ring/flying-bat artwork reduce CHR
from 77 to 54 tiles. Bat hitboxes match the compact art; four-bat launch timing
and other attacks remain. The source-pixel packing test and real projectile-death
regressions remain required. This does not eliminate NES hardware flicker.
Her arena entrance uses combat-size poses; only stage selection remains 2x.
The complete game/fortress regression and human survival/difficulty assessment remain unverified.
