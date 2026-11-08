# Doc Robot's stages: MM3's four Doc Robot stages, complete, chained

User direction (2026-11-08): "can you not just straight up pull the stages from mega man 3?";
chose complete MM3 Doc Robot stages in the cut stage slots, chained, with MM3's Doc Robots as
the mid-bosses (the bosses are the next step, not done). Replaces the 2026-11-07 version (excerpts
of the four stages joined into one stage, `tools/doc_mm3_stage.py`, removed).

## Layout
| MM4 stage | slot | MM3 stage | screens / rooms | CHR (4 KB) |
|---|---|---|---|---|
| 0 | Bright Man's (cut) | 8 Doc Needle | 31 / 16 | `$4D:$A600` |
| 4 | Ring Man's (cut) | 9 Doc Gemini | 31 / 14 | `$5A:$A200` |
| 5 | Dust Man's (cut) | 10 Doc Spark | 26 / 15 | `$4C:$A100` |
| 7 | Doc Robot's own (Skull's) | 11 Doc Shadow | 26 / 14 | `$57:$A300` |

Each stage is MM3's own data in MM4's stage format in bank `$20 + stage`: metatiles, 32x32
blocks, screens, room table (same bit meanings as MM4's), palettes (MM3's sets, no cycling),
checkpoints (MM3's two: `$C8A7 + stage * 8`), and MM3's two BG CHR banks verbatim as MM4's 256
BG tiles (every bank-`$28` graphics entry that loaded the slot's vanilla BG, including the pause
menu's restore, points at it). Rooms end at MM3's arena (the room after its boss corridor).
Music: Running Sky in all four. Stage enemies: none yet (MM3's would need porting).
Collision: MM3 `$10` solid, `$20` ladder, `$40` ladder top, `$50` spikes -> MM4 `$30`, `$80`
water -> `$60`; Gemini's `$60` web crystals passable as in MM3.

Generator: `tools/doc_mm3_stages.py` (needs `build/mm3/mm3.nes`, `tools/mm3_rom.sh`; without it
the committed `hack/gen/docrobot_stages*.{asm,json}` are kept). `preview DIR` renders each stage.

## The chain (`hack/docrobot_stages.asm`, `Plains_Start` in `hack/plains.asm`)
- Choosing Doc Robot (stage 7, checkpoint 0) starts stage 0, Doc Needle's opening.
- Entering a chain stage's arena (stages 0/4/5; door pan over, Quote standing or in the air)
  sets the next stage and MM4's own restart (state `$11`, `$0133` = 1): the next stage loads at
  its opening, no life lost. Needle -> Gemini -> Spark -> Shadow.
- `$60DB` (battery RAM) = 1 once the chain reaches stage 7, so that start is not redirected; the
  stage select clears it. A death restarts the current stage at its checkpoint.
- Doc Shadow's arena (room set `$28`) loads Doc Robot's palettes and tiles: the fight, clear and
  rewards are Skull's slot's, as before.
- Test shortcut: Select held through loading = stage 7 at checkpoint 2 (MM3's boss corridor).
- Stage-`$22`-keyed code: `Plains_OwnRooms` takes the checkpoint's room from the table row for
  stages 0, 2, 4, 5, 7.

## Shutters
Where two rooms meet sideways and both edge columns are solid over 3+ rows that are open on both
inner sides (preferring rows standing on floor), MM3 has a boss shutter: it becomes MM4's door
(metatile `$FF`, collision `$50`, drawn as the stage's own shutter metatile), 4 cells tall, in the
outgoing screen's last column; the far side's column 0 stays a solid frame and columns 1-3 open
(MM4's door carries Quote 64 px). Five per stage: three around the mid-stage Doc Robot room,
two around the boss corridor.

## Adaptations for Quote (MM3 data otherwise unchanged)
Quote has no slide; Booster 2.0 (passive from the start) is this hack's Rush Coil/Jet.
- Slide passages one cell tall get a second row (`CARVE`): Needle 3/4, Gemini 12, 22/23
  (underwater tunnel), Spark 8, 9, 12, 20; a step into Gemini 18's 4-cell block.
- MM3's Rush Coil spots (ladders ending ~6 cells above the floor) are left as they are: jump +
  boost up reaches them (Mesen, `verify_doc_joins.py booster`).
- Needle 12-18 is a Rush Jet crossing with no floor (MM3 objects there: Yambow, Parasyu only).
  MM3's own floating girder (screen 13) is repeated across it with 5-cell gaps (`_girders`).
- Shadow 8-11 is crossed on MM3's trap platforms (objects `$5A`, not ported): a static 2-cell
  platform (the tanks' top edge) at each one's MM3 spawn point (`TRAPS`).
- Gemini's `$70` cells are MM3's shootable egg blocks (MM3 redraws them when hit, stages 2/9);
  MM4 has no breakable tiles, so they start cleared.
- Doc Shadow's first screen: MM3 drops Mega Man in below an invisible solid row (row 5); MM4's
  teleport would stop on it, so its collision is cleared, art kept (`RECOLL`).
- Not replaced: Spark's spinning wheels and Bolton & Nutton (the static route works without them).

## Checks
- `tools/test_docrobot.py` (CPU): graphics entries load MM3's exact CHR (with the MM3 ROM),
  Running Sky, the arena's Doc Robot set, every shutter, checkpoint rows, `Plains_Start` (chain
  start, checkpoints, Select shortcut, chain arrival, native stages untouched), `DocChain_Tick`
  (fires only in a chain arena with the pan over and Quote standing), the stage select reset.
- `tools/test_doc_reach.py` (CPU, static): in each stage, from the spawn and from beyond each
  door, the next door is reachable under a model of Quote's movement (measured jump arc, air
  steering, ladders, swimming, spikes, Booster 2.0). `--no-booster`: the Rush spots fail, as in
  MM3 without Rush.
- `tools/verify_doc_joins.py` (Mesen): all 20 shutters open and carry Quote on (fixture: patched
  checkpoint 1, a 1 px/frame carry; MM4's camera stalls behind faster carries); the three chain
  warps from checkpoint 2 by input; the Booster onto Needle's high ladder.
- `tools/verify_docrobot.py` hallway/startup/menu/presentation/heal/boss (Mesen); `route` runs
  the two tools above.

## Open
- MM3's mid-stage and end Doc Robots (8 fights: MM2 Robot Masters) - next step (user choice).
- No stage enemies; MM3's moving platforms are static stand-ins or absent.
- Whole-stage play by a human not verified: reachability is a model; Mesen covers the doors,
  chain and one Booster spot.
