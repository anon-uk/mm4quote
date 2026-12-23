# Ballos (Doctor 4 / Blood Stained Sanctuary) — 1-to-1 CSE2 Port Groundwork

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
