# Ballos (Doctor 4, stage 15): the fight as it is (2026-12-23)

Code: `hack/ballos.asm` (bank `$79`: `$B900-$BFFF` script, `$AD00-$AFFF` what he throws). Its head comment lists the phases and
the RAM of each slot; this file says why. Art: `tools/ballos_sprites.py`; damage per weapon: `Wpn_Ballos` in
`hack/weapons_mm.asm`; song: docs/MUSIC.md. Checks: `python3 -I tools/verify_ballos.py [humanoid lightning head roll spikes kill]` (Mesen).
The plan from before the port is kept below as history.

| Phase | What he does | How to get through |
|---|---|---|
| 0 humanoid | stands, then 4 rushes: across (slides on past Mega Man), up, down; slams send two waves that drop bones; rests 30 ticks after a slam; every fifth round lightning: 3 bolts, then 2 between them | jump the rush, shoot in the rests; bolts show at the ceiling 30 frames before they fall |
| 1 stone head | 4 jumps at Mega Man, a skull for each landing; then 90 ticks on the floor with open eyes | only the open eyes can be hurt |
| 2 roll | floor, right wall, ceiling (skulls), left wall; four eyes orbit him, 3 buster hits each | on the floor the eyes tuck in and are harmless; jump towards him to clear him |
| 3 wounded head | glides to the middle (harmless), then eyes shut 60 ticks, open 120: bat, bolt, bat; four spikes on the floor | stand between the spikes; they come up 60 ticks before they hurt |

Each phase has 31 points and the buster does 2 (Mega Buster shots; the table has the others): 16 hits a phase. That is a balance choice.

## Rules that broke before
- **An object's energy may never reach 0 if its type is `$C4`.** MM4 turns a `$C4` without energy into `$CB`, the Doctor of the
  ending (`$3A:$84E3`). An orbiting eye shot down did that in the middle of the fight. Eyes start at 100 and burst below 95 (`Ballos_EyeTick`).
- **Free a slot with `$DC00`, never by clearing `$0300` alone.** `$05A0` keeps the old AI pointer, and MM4's object loop runs it for
  the next object in the slot, in that object's bank. His death explosion got such slots and never ended; the ending waits for
  slots 5-22 to be empty, so the game hung. `doctor_boss.asm` had the same fault between the Doctor's two forms.
- **`Sound_Play` and the spawners destroy A.** The lightning compared the clobbered A with its next time and ended early.
- **The room is one screen of 64 sprites, 8 a line.** The head takes 38-40, the bars and Mega Man about 24. So the spikes are
  background tiles (4 patterns at `$04-$07`, sent through the `$0780` queue over and over: closing the pause menu reloads the
  stage's patterns), the two platforms (decoration without collision) are gone, and waves drop a bone every 16 frames, not 8.
- **`$3C` (invulnerable) at 128 or more freezes Mega Man's first step.** The game never sets it that high; tests must not either.

## Not like the source, on purpose
Four orbiting eyes, not eight; no platforms; spikes that stay; the roll's contact box is 24 x 20, smaller than the picture; the eyes
tuck in on the floor (with an eye above him no jump cleared him: tried from five places in steps of 4-5 frames).

---

# History: the plan before the port

Target slot: **Doctor 4 (Stage 15, Blood Stained Sanctuary)** boss arena (`pages 20–21`, currently native Wily Capsule `$C4`, overlay `$03`).

## 1. Source Reference (CSE2)
- **Phase 1 (Humanoid Ballos):** `CSE2/src/NpcAct340.cpp` (`ActNpc340` body, `ActNpc341` head), `CSE2/src/NpcAct320.cpp` (`ActNpc331` bone, `ActNpc332` shockwave, `ActNpc333` lightning target), `CSE2/game_english/data/Npc/NpcPriest.pbm` (`48×40` poses `0..10`), `NpcSym.pbm` (`ActNpc146` lightning bolt).
- **Phases 2–4 (Giant Ballos):** `CSE2/src/BossBallos.cpp` (`ActBossChar_Ballos`, `ActBossChar_Eye`, `ActBossChar_Body`, `ActBossChar_HITAI`, `ActBossChar_HARA`), `CSE2/src/NpcAct340.cpp` (`ActNpc342` orbiting eye, `ActNpc345` falling skull, `ActNpc346` orbiting platform, `ActNpc348` floor spikes), `CSE2/game_english/data/Npc/NpcBallos.pbm` (`120×120` × 4 frames + `24×16` eyes).

## 2. NES Hardware Architecture

### Timing
- Drive all Ballos state machines at **exact 50 Hz** using a 5-of-6-frame divider (same pattern as `OgreClock` in `hack/red_ogre.asm` and `hack/twin_dragons.asm`), keeping CSE2 `act_wait`, velocity, and gravity constants 1-to-1.

### Phase 1 (`ActNpc340` — Standard OAM Sprites)
- **Sprite size:** `48×40` (6 sprites wide max, fits comfortably under the NES 8-sprites-per-scanline limit alongside Mega Man).
- **Compiled by `tools/ballos_sprites.py`:** Packs `ActNpc340` poses (`0..10`) + `ActNpc331` bone (`16×16`) + `ActNpc332` shockwave (`24×24`) + `ActNpc333` lightning marker (`24×24`) into **<= 96 CHR tiles** (`$1A00-$1FFF`), using two 3-color sprite palettes:
  - Palette 2 (robe/skin/outline): `[$0F, $06, $36, $30]` (black outline, dark crimson/shadow, pale flesh/stone, white highlight).
  - Palette 3 (crimson aura/lightning/bones): `[$0F, $16, $27, $30]` (black, crimson, gold/amber, white).
- **State machine (`ActNpc340`, 50 Hz):**
  - `110/111` (hover & face player): 150 ticks or `-50 HP` (scaled to `-4` of `31` HP) -> `count2 % 5 < 4 ? 200 (charge) : 300 (lightning)`.
  - `200..232` (4-step charge combo): decelerate (`8/9`) 20 ticks -> horizontal rush (`±4 px/tick`, `ani 6/7`, SFX `$24`, wall slam SFX `$2B`) or vertical rush up/down (`±4 px/tick`, `ani 8/9` or `4/5`, ceiling/floor shockwaves `ActNpc332` spawning `ActNpc331` bones, SFX `$2B`).
  - `300..311` (lightning cast): hover to center, spawn 5 vertical `ActNpc333` markers -> bolts (`ActNpc146`).
  - `1000..1005` (Phase 1 defeat): fall, shake 150 ticks, rocket upward (`ym = -$A00`) off top of screen -> flash & transition to Phase 2!

### Phases 2–4 (`BossBallos.cpp` — Background-Layer Giant Head + OAM Sub-Objects)
- **Why BG layer:** `NpcBallos.pbm` body is `120×120` (**15 sprites wide**), which exceeds the NES 8-sprites-per-scanline hardware limit by nearly 2×.
- **Solution:** Render the `120×120` stone/crimson Ballos body in **nametable background tiles** (scrolled via PPU `$2005` with fixed top HUD/ceiling split or single-screen scroll offset, mirroring MM4's giant-boss technique), reserving OAM sprites exclusively for:
  - `ActBossChar_Eye` (left/right `24×16` vulnerable eyes, 3 sprites wide each).
  - `ActNpc342` (Phase 3: 8 orbiting eyes around the body; cap simultaneous rendered eyes or compact to `16×16` to stay <= 8 sprites/scanline).
  - `ActNpc345` (Phase 2/4 falling skulls) and `ActNpc346` (Phase 4 orbiting platforms Mega Man stands on).
  - `ActNpc348` (Phase 4 floor spikes, can be BG tile swap at arena floor row 12!).
- **Phase transitions (native MM4 `$C4` slot `$17`):**
  - Phase 1 (`31` HP) -> Phase 2 (`31` HP, crush-jump `case 100..204` + ceiling skulls) -> Phase 3 (`31` HP, perimeter roll `case 300..314` + 8 orbiting eyes) -> Phase 4 (`31` HP, central hover `case 400..421` + orbiting platforms, floor spikes, red bats & lightning) -> native fortress clear / ending!

## 3. Bank & Memory Allocation Plan
Keep `tools/sanctuary_music.py` slots untouched (`$41/$42/$44/$45/$48/$49/$4A/$4E/$4F:$B200/$53/$61`).
- **Phase 1 CHR (<= 96 tiles = 1,536 bytes):** Free tail of bank `$55` (`$9700-$9CFF`) or bank `$53` (`$AC00-$B1FF`).
- **Phase 1 AI + projectile code (~1.2 KB):** Free space in bank `$49` (`$A800-$AFFF`) or bank `$5F` (`$A600-$AFFF`, currently only 1,436/8,192 bytes used!).
- **Phase 1 sprite metadata:** Free space in bank `$57` or dedicated bank `$5F` sprite bank.
- **Phase 2–4 BG CHR (`120×120` = <= 225 tiles, deduplicated <= 180 tiles):** Dedicated free expansion window (e.g. bank `$64-$6D` tail or bank `$73`/`$76` free 4 KB half).

## 4. Completed Groundwork
- `tools/ballos_sprites.py`: Compiles 1-to-1 Phase 1 (`ActNpc340`, `ActNpc331`, `ActNpc332`, `ActNpc333`) sprites from `NpcPriest.pbm` + audits `NpcBallos.pbm` Phase 2–4 tile count, generating `build/doctor-sections/ballos_preview.png`.
- `tools/test_ballos_sprites.py`: Unit tests verifying Phase 1 tile budget (`<= 96`), scanline width (`<= 6` sprites/row), and Phase 2–4 tile audit.

## 5. Next Implementation Steps
1. Wire `tools/ballos_sprites.py` into `tools/doctor_stages.py` (emitting Phase 1 CHR + metadata into bank `$5F`) and hook `$C4` (`hack/ballos.asm`) for Phase 1 (`ActNpc340`) combat in Mesen 2.
2. Add Phase 1 -> Phase 2 arena transition and BG-scrolled `120×120` Ballos head renderer for Phases 2–4.
3. Add Phase 3 orbiting eyes (`ActNpc342`) and Phase 4 orbiting platforms (`ActNpc346`) + floor spikes (`ActNpc348`).
