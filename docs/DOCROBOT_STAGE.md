# Doc Robot's stage: MM3's four Doc Robot stages in one

User direction (2026-11-07/08): the medley of MM4 stage excerpts "still doesn't look right";
"rework the whole thing, it should look seamless"; then "all the doc robot stages in one,
seamlessly connecting one another", joined at shutter doors, order Needle -> Gemini -> Spark ->
Shadow, "the connection points between stages need to make sense".

## Build
`tools/doc_mm3_stage.py` (reads `build/mm3/mm3.nes`, `tools/mm3_rom.sh`; MM3 format in
`tools/mm3stage.py`) -> `hack/gen/docrobot_stage.asm`, `docrobot_stage_defs.asm` (checkpoints),
`docrobot_stage.json` (rooms, doors, CHR, for the tests). Every screen is MM3's own: metatiles,
CHR (each section's tiles, padded to 256), palettes, collision (MM3 `$50` spikes -> MM4 `$30`,
`$80` water -> `$60`, Gemini's `$60` web crystals passable as in MM3).

| Room | Section | MM3 screens | Notes |
|---|---|---|---|
| 0 | Needle | 21-28 | stage start (17-20, ledges over a pit and a climb, cut) |
| 1-3 | Gemini | 15-22, 23, 24-26 | its mid-stage Doc Robot room (shutters opened); 23 alone (vertical exit) |
| 4 | Spark | 17-23 | |
| 5-6 | Shadow | 17-23, 24 | 24 = its boss corridor |
| 7 | arena | Skull Man's arena geometry in Shadow's tiles | Doc Robot's AI expects it |

36 screens, 8 rooms. Checkpoints: Gemini's start and the boss corridor (Select through loading
still jumps to the corridor).

Joins: each stage ends in MM4's own boss shutter (metatile `$FF`, tiles 1-4 of every section's
CHR) in its last column at the corridor's height; the next stage keeps a solid frame at column 0
and columns 1-3 open at the door's rows (MM4's door carries Quote 64 px). Changed cells take the
stage's own metatile for the same collision/neighbour/parity context. Between stages the pan is
black (tiles swapped behind it; the palette is also written to the PPU while rendering is off,
and palette cycles are parked until the camera arrives); within a stage a room change is native.

Adaptations for Quote (no slide, no Rush): MM3's one-cell passages Mega Man slides through get a
second row (Gemini's underwater tunnel 22/23, Spark 20); a step into Gemini 18's 4-cell block;
Gemini 26's ladder out of the excerpt sealed; MM3's mid-stage boss shutters opened (no boss).
A screen the route leaves vertically must be a one-screen room (MM4 changes rooms vertically
only with the camera on the room's last screen).

Engine (`hack/docrobot.asm`): data bank `$73 + room` (collision), render bank `$73 + screen/4`;
each bank holds every section its room and screen block touch. `Doc_RoomScene` + `$60DA` (loaded
section) skip the reload/black pan for same-stage room changes.

## Checks
- `tools/test_docrobot.py` (CPU): each room's scene loads its section's exact CHR, Quote's pages,
  Doc Robot's tiles in the arena; render banks; every join's door/frame/landing; checkpoints.
- `tools/test_doc_reach.py` (CPU, static): from the spawn and from each far side, the next door is
  reachable under an approximation of Quote's movement (jumps, ladders, swimming, spikes).
- `tools/verify_doc_joins.py` (Mesen): every join opens and carries Quote into the next stage,
  black pan between stages; Gemini's climb into the room above. Fixtures: patched checkpoint 1,
  a carry along open cells (stated in the tool).
- `tools/verify_docrobot.py` hallway/startup/menu/presentation/heal/boss (Mesen); `route` runs the
  two tools above (the walk-right bot can't play MM3's routes).

## Open
- No stage enemies (MM3's would need porting; MM4's would need their sprite sets per section).
- Whole-stage play by a human not verified; reachability is a model, joins/climb are fixtures.
