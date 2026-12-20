# Handoff for Google Antigravity: build the Excitebike stage (from Claude, 2026-12-19)

The user asked for "a fully fleshed doc that I can give to antigravity to make it a fully
fleshed stage". This is that doc. The design (what the player sees) is in
`docs/EXCITEBIKE_STAGE.md`; this file says how to build it: phases in order, files, banks,
hooks, numbers, tests, and when each phase counts as done.

Nothing here is implemented. ROM facts below were read from this repo and from
`build/mm4quote.nes` / `build/vanilla.nes` on commit 96b753c. Excitebike facts marked
**(disasm)** were read from cyneprepou4uk/NES-Games-Disassembly `Excitebike/bank_FF.asm`
and `bank_ram.inc` (commit df2c8e5). Facts marked **(inference)** are Claude's reading of
that code and must be confirmed in Mesen before you rely on them.

## 0. Before anything

1. Do everything in "Before anything" and "Rules that bite" in
   `docs/HANDOFF_ANTIGRAVITY.md` (setup, build, `check.sh`, Mesen decides, never commit
   ROMs/NSFs/source art, debug ROM with every ROM, log in `docs/ACTIONS.md`, xkas traps).
2. Read `docs/EXCITEBIKE_STAGE.md` (the design), then these as patterns to copy:
   - `docs/DOCROBOT_STAGE.md` + `tools/doc_mm3_stages.py`: a whole new layout written into a
     stage's data bank (screens, 32x32 blocks, metatiles, room table, checkpoints, BG CHR).
   - `docs/MISERY_STAGE.md` + `hack/grasstown.asm` + `tools/grasstown_enemies.py`: a guest
     series' enemies running on MM4's object system, with stage-local dispatch.
   - `docs/BOSSES.md`, `docs/SHOVEL_KNIGHT.md`, `hack/shovel.asm`: a guest boss on MM4's
     boss pipeline (spawner, HP bar, hurt immunity, defeat, clear bit, weapon get).
   - `hack/weapons_mm.asm`: the four live guest weapons (fire dispatch, hit test, ammo,
     menu names/icons, weapon get).
   - `docs/MUSIC.md` (Strike the Earth!): a guest song in MM4's driver.
3. Reference source, read-only, outside the repo or under ignored `build/references/`:
   `git clone --depth 1 https://github.com/cyneprepou4uk/NES-Games-Disassembly` and use
   `Excitebike/` (assembler sources, `CHR_ROM.chr`, FCEUX movies in `_misc/`). Do not commit
   anything from it. Committed outputs are generated data (`hack/gen/*`), as for the other
   guests.
4. **User approval gates.** Stop and show the user previews (PNG) before putting into the ROM:
   stage tiles and palettes, Mega Man on the bike, the champion's sprites, the stage-select
   portrait, and the music. This is how Plains and Grasstown were done (art first).

## Decisions already made (user, 2026-12-18): do not reopen
1. Stage shape: on foot plus one riding section.
2. Slot: Dive Man's stage (stage 6).
3. Boss takes double damage while his bike is overheated; normal damage otherwise.
4. Weapon reward: Turbo Bike, with a heat gauge as its energy.

## Defaults for the open questions (use these unless the user says otherwise)
Ask the user these four in one message when you start, then go ahead with the defaults
if they don't answer.
5. **Shooting in the race: none.** Mega Man crashes riders by landing on them, as in
   Excitebike. (The alternative: Select fires the buster.)
6. **Boss weakness: Shovel Drop** (slot 9). A Pile Drive landing on him while he rides
   also knocks him off the bike (crash).
7. **Enemies: Excitebike riders only.** There are no new characters.
8. **Boss name: EXCITEBIKER** (11 letters; it must fit the intro and select-name
   fields; check the field lengths in `tools/stage_select.py`).

## Hard facts from this repo (checked 2026-12-19)

| Fact | Value | Where |
|---|---|---|
| Dive's stage number | 6 | `$22` |
| Its data bank | `$26` (`$20 + stage`) | as `tools/doc_mm3_stages.py` |
| Stage-select grid cell | `$39:$8871` = `$80` now; vanilla `$06` | `hack/stage_select.asm` `org $8870` |
| Beaten bit | `$A9` bit 6 (`$40`); `CUT_BOSSES = $71` forces it | `hack/stage_select.asm` |
| Weapon slot | 7 (`$93B1+6` = `$07`); ammo/owned byte `$B7` | vanilla `$39:$93B1` |
| `$B7` cleared every stage select | `Sel_ClearCut` | `hack/stage_select.asm` |
| Stage music | stage 6 plays track `$05` (`$3E:$C85B+6`) | vanilla, unchanged |
| Track `$07` | its pointer names track `$05`'s song (Mario SFX code sits in `$07`'s old data) | `docs/ACTIONS.md` 2026-11-07 |
| Weapon-get names | `WGet_Entry` = 2,3,4,8,9,10 (entry = stage + 1); stage 6 needs entry 7 | `hack/weapons_mm.asm` |
| Menu font | glyphs C/F/V/W were uploaded over **Dive's menu icon tiles `$54/$55/$64/$65`** | `docs/ACTIONS.md` (menu names) |
| Boss intro type per stage | `Guest_IntroTypes` (16 bytes, entry 6 = `$81`) | `hack/stage_select.asm` |
| Test fixtures | `tools/emu.py` `CUT = {..., "dive": 6}` starts stage 6 through Drill's slot | `tools/emu.py` |

**Object types `$7C/$7D` are not free.** `docs/EXCITEBIKE_STAGE.md` said they were. In fact
Misery's lightning bolt (`$7C`) and falling block (`$7D`) use them (`hack/misery.asm`), as
do `$75/$76/$8B/$8C`. Dive Man's boss spawns as `$7C`, so **stage 6's boss spawn must be
changed to a new type** (phase 4).

**Banks.** These 8 KB banks are blank in the current ROM, and no `bank $xx` line in
`hack/` names them: `$40 $41 $44 $45 $47 $48 $4A $4B $7B $7C`.
- Before you use one, grep `tools/*.py` for writers to it. `tools/boss_arena_intro.py` has
  dict keys `0x45/0x46/0x47/0x4B`; find out whether those are banks or animation ids.
- Keep `$7B/$7C` for Billy Lee and Trevor.

Proposed allocation:

| Bank | Use |
|---|---|
| `$26` | stage 6 data: rewritten in full (as the Doc stages) |
| `$40` | BG CHR: paddock + grandstand set (`$8000`, 256 tiles) and crowd-wave frames (`$9000`) |
| `$41` | BG CHR: race track set + finish/arena set |
| `$44` | riding engine: ride mode, track pieces, heat, lanes, HUD bar |
| `$45` | enemies (rider variants) + champion AI |
| `$47` | sprite tables/anims (MM4 format, `tools/mm4spr.py`): riders, champion, Mega Man on bike, Turbo Bike |
| `$48` | sprite CHR pages |
| `$4A` | Turbo Bike weapon code |
| `$4B` | music: race theme loop (+ boss theme if new) |

**RAM.**
- Transient state: `$7EA0-$7EFF`. The only nearby use found is `$7E97`. Confirm with a
  Mesen write watch over a full playthrough of the other stages.
- Battery RAM `$603C-$604F` is unused by `hack/`. Don't put ride state there; nothing about
  the ride needs saving.

## Excitebike mechanics from the disassembly (what to port)

Both games are NTSC 60 Hz, so frame counts and px/frame port 1:1. There is no 50→60 scaling
as Cave Story needed.

- **Temperature (disasm):** a 16-bit value `$03B6` (hi) / `$03B5` (lo), updated every frame
  in `sub_E359_display_temperature_meter_with_sprites`.
  - A mode `Y` picks a target and a heat rate: `tbl_D8FB` targets = `$08, $20, $11, $11`;
    `tbl_D8F7` rates = `$3F, $0F, $07, $07` (added to lo).
  - Above the target, it cools by `$0B` lo per frame.
  - `Y = 2*bit7 + bit6` of `$5C & $C0`. Before the race starts, any of those bits gives
    `Y = 2`.
  - **(inference)** `$5C` holds the throttle/turbo buttons: idle settles at 8, B (turbo)
    heads to `$20`, A to `$11`. Confirm which bit is A and which is B in Mesen.
- **Overheat (disasm):** when hi ≥ `$20`, the value is stored in timer `$3C` and flag
  `$03E0`. `$3C` is one of the timers decremented every 10 frames (`sub_D310`). At `$3C <
  8` the flag clears and the temperature is set to 5 (`$DDC1`).
  - **(inference)** That is about 24 × 10 = 240 frames (4 s) of stall. Measure it.
- **Warning (disasm):** an alarm sound when hi ≥ `$1A` while in mode 1.
- **Cooling arrow (disasm, `$E8D6`):** if not overheated (and the object's flags allow),
  the temperature is set to 8. It is not set to 0.
- **The bar (disasm):** sprites at Y `$CF`, X = temperature + `$50`, slid behind the HUD
  background (priority bit) so only part shows; tile `$FE`, blinking `$FC`/`$FE` while
  overheated.
  - Copy this technique: the HUD frame is BG tiles at the bottom of the race rooms, and the
    bar is 4-5 sprites behind it. It costs no PPU uploads.
- **Still to find in the disassembly:**
  - bike speed/acceleration tables;
  - lane Y positions;
  - ramp profiles and track-piece format;
  - crash/tumble timings;
  - rider AI;
  - palettes (search for `$3F00` writes).

  `_misc/playthrough.fm2` (FCEUX movie) can drive a trace. Record numbers you measure in
  `docs/EXCITEBIKE_STAGE.md` with their source.
- **Camera (inference, confirm):** in Excitebike the screen follows the player's bike; it
  is not a fixed auto-scroll. **Build it that way.** MM4's camera already follows Mega Man.
  This removes the "no auto-scroll camera" risk and the "left edge = crash" rule from the
  design. Update the design doc if you confirm it.

## Phase 1: give stage 6 back to the stage select (do this first; Billy Lee and Trevor will reuse it)

Steps:
1. `hack/stage_select.asm`:
   - `CUT_BOSSES` `$71` → `$31`;
   - grid `$8871` back to `$06`;
   - `Sel_ClearCut` no longer clears `$B7`;
   - `Guest_IntroTypes+6` = the champion's intro type (phase 4; keep `$81` until then).
2. `tools/stage_select.py`: portrait, select name, intro name, credits line for stage 6
   (Excitebike art; approval gate).
3. Weapon get: add entry 7 to `WGet_Entry`/`WGet_Lo`/`WGet_Hi` with "TURBO BIKE".
4. Pause menu: slot 7 shows "TURBO BIKE" and an icon (`tools/menu_icons.py`).
   - **Move the C/F/V/W glyphs off `$54/$55/$64/$65` first.** Those are Dive's icon tiles.
     Find 4 tiles that no owned line uses (check all five live weapons plus Rush), and
     update `verify_menu_names.py`.
5. `tools/emu.py`: remove `"dive"` from `CUT` and add `"excite": ("up",)` (or whatever
   reaches cell `$8871`) to `STAGES`. Update every test that starts `"dive"`:
   - `test_mesen.py`: stage 6 now lands in the Excitebike stage;
   - Quote-era `verify_curly` / `verify_balrog` use Dive's water. They are historical: log
     them as obsolete rather than "fixing" them.
6. `tools/debug_rom.py`: all weapons now includes slot 7.

Pass when (Mesen, new `tools/verify_excite_select.py`):
- the select screen shows five bosses;
- the top-middle cell starts stage 6;
- after a forced clear: `$A9` bit 6 is set, `$B7` = `$9C`, the weapon-get screen prints
  TURBO BIKE, and the cell blanks;
- save → power cycle → CONTINUE keeps all of that;
- the other three cut cells stay blank and unselectable;
- `check.sh` is still identical;
- the full suite is unchanged apart from the expected fixture updates.

## Phase 2: art (approval gate)

New `tools/excitebike_art.py`:
- **Input:** the disassembly's `CHR_ROM.chr` and palettes found in its code (env
  `EXCITEBIKE_DIR`). **Output:** `hack/gen/excitebike_*.asm` (committed), previews in
  `build/excitebike/`. Without the input, keep the committed gen files (as every other guest
  tool does).
- **BG set A (paddock + grandstand):** dirt floor, fence, parked bikes, tyre stacks, crowd
  tiers, stairs, scoreboard/billboard platforms, press box.
  - Use Excitebike's own tiles. Build only gates/scaffolding/garages in their style, and list
    which tiles are new.
  - Crowd wave/bob: 2-4 CHR frames cycled by bank switching, like Grasstown's rain
    (`hack/grasstown_fx.asm`, BG CHR bank cycling). This means **no PPU uploads**.
- **BG set B (race + finish + arena):**
  - four-lane track;
  - ramps (all sizes the race uses);
  - rough patch, cooling arrows, finish line;
  - the bottom HUD frame for the temperature bar;
  - the arena with its end ramps and arrow strip.
- **Palettes:** MM4's four BG palettes per room set. Map Excitebike's NES colours 1:1;
  both are NES, so no colour conversion is needed.
- **Sprites:**
  - CPU riders (Excitebike's), including the red variant;
  - tumbling rider + bike, dirt clods, exhaust puffs, flame trail;
  - the champion;
  - **Mega Man on the bike:** new art, MM4's Mega Man head/arms on Excitebike's bike. It is
    the riskiest art piece; show the user 2-3 options;
  - Turbo Bike projectile (small bike, 16x16).

Pass when: the user approves the previews. `tools/excitebike_art.py` regenerates the same
bytes twice in a row, and the art fits its banks with `warnpc`.

## Phase 3: stage layout

New `tools/excitebike_stage.py`. Write rooms as text maps (one char per 16x16 metatile) and
emit MM4's stage format into bank `$26`, reusing `tools/doc_mm3_stages.py`'s emitter (room
table, blocks, screens, checkpoints, every bank-`$28` graphics entry that loads stage 6's BG,
including the pause menu's restore).

| Section | Screens | Rooms | Content |
|---|---|---|---|
| 1 Paddock | 4, horizontal | 1 room | dirt floor, 2 small ramps (as 8 px stair steps), 1 rough patch, 1 gap (pit), parked bikes as scenery |
| 2 Grandstand | 3, vertical | 1 room | ladders = stairways, tiers as platforms, press-box door at the top |
| 3 Race | 6, horizontal | 1 room | four lanes; track pieces in order: open → small ramps → rough patches → arrows → two-lane bottleneck → double ramp over a gap → long jump → finish line |
| 4 Corridor | 1 | 1 room | finish line stripe, refill pickup (MM4 big health), boss door |
| Arena | 1 | 1 room | flat floor, a small ramp at each end, arrow strip in the middle |

Checkpoints (MM4's, in the stage's checkpoint table):
- 0: stage start;
- 1: race start, on the bike;
- 2: corridor.

Collision:
- MM4 codes only: solid, ladder, ladder top, spikes `$30`, boss door `$50`.
- Rough patches and arrows are **not** collision codes. They are an area table (screen,
  x0, x1, lane mask, kind) read by the code in phases 4/5. That avoids hunting for a free
  collision code.
- The race room's floor is flat solid; ramps there are handled by the ride engine (phase 5),
  not by tiles.

Pass when:
- a new `tools/test_excite_reach.py` (like `test_doc_reach.py`) shows every section reachable
  with Mega Man's jump;
- a Mesen screenshot of each room matches the preview;
- the game builds;
- `start_stage("excite")` and `checkpoint=1/2` land alive.

## Phase 4: on-foot enemies and the champion's object

**Types.** Choose them with a tool, and put its output in the doc:
- List the object types that only vanilla stage 6's enemy lists use. Spawn lists are in bank
  `$20+stage` `$B100-$B2FF` (`docs/ACTIONS.md`); map id → type through MM4's spawn
  definitions.
- Remove those used by any other stage, by Doc Robot's copy (`tools/docrobot_post.py`
  remaps), by Misery, or by Grasstown.
- You need:
  - 1 type for riders (species from the spawn id, as Grasstown does);
  - 1 for small projectiles (clods, flames, tumbling bike);
  - 1 for the champion.

**Champion's spawn.**
- Trace where stage 6's arena spawns type `$7C` (Mesen write breakpoint on `$0300+slot` at
  arena entry) and change it for stage 6 only.
- Set the bank `$3A` tables for the new type:
  - AI bank `$85B3+t` = `$45`;
  - init `$8683/$8753+t`;
  - contact damage `$8413+t`;
  - sprite bank `$3E:DFFA+t` = `$47`.
- **xkas: undefined labels become `$0000`.** Add a CPU test that the table entries are
  nonzero and point inside bank `$45`.

Rider species. Proposed numbers; tune in Mesen and record them:

| Species | HP | Contact | Behaviour |
|---|---|---|---|
| Parked rider | 3 | 4 | Waits. When Mega Man is ahead within 128 px on the same floor: revs 30 frames (puffs), then rides at 2.5 px/f in a straight line. Hits a wall/step: crash (tumble 60 f, rider runs back 1 px/f to the bike, remounts, waits again). |
| Ramp rider | 3 | 4 | Rides back and forth (1.5 px/f) between two x limits across a ramp, jumping at its top (MM4 gravity). |
| Turbo rider (red) | 5 | 6 | As parked rider at 3.5 px/f; after 2 runs: overheats, stops smoking for 180 f. While overheated it is harmless to touch. |
| Stand rider (grandstand) | 3 | 4 | Rides off an upper tier, arcs across the shaft, lands below and leaves; spawns once per pass. |
| Tumbling bike (projectile) | – | 3 | Falls down the stairs bouncing (from a crashed stand rider). |

- Use MM4's death, explosion and drop roll (`$3B:BB6C`), so health drops work. Facing must
  follow MM4's bit 6 of `$0528` (Grasstown's Mandrakes faced the wrong way once).

Pass when: a new `tools/verify_excite_enemies.py` (Mesen, fixtures stated in the docstring)
shows each species' states running, the buster killing each, a crash happening, and drops
appearing.

## Phase 5: the ride (biggest piece)

In bank `$44`, called once per frame from Mega Man's update while `RIDE` is set
(`$7EA0`). Hook it like `Core_Hooks` in `hack/core.asm`.

**Mount/dismount.**
- At the race start (checkpoint 1, or walking into the start gate) the bike object is
  there. Touching it mounts: `RIDE = 1`, Mega Man's sprite switches to the bike set, the
  weapon bar is hidden, and the temperature bar is shown.
- At the finish line: `RIDE = 0`, Mega Man steps off, and the bike rolls away.

**State.**
- lane 0-3;
- speed (8.8 fixed);
- height above track, vertical speed;
- lean;
- temperature (16-bit, Excitebike's model above);
- overheat timer;
- crash timer.

**Controls** (Excitebike's):
- A throttle, B turbo;
- Up/Down change lane (one lane per press, about 8 frames to slide);
- Left/Right in the air lean;
- Start: no menu while riding (default; MM4's menu would switch weapons mid-ride).

**Speed.**
- Throttle accelerates toward the normal top speed; turbo toward the higher one; no
  input decelerates.
- Take the accelerations and top speeds from Excitebike's tables (find them).
- Write X speed into Mega Man's object so MM4's camera follows as usual.

**Heat.** Port the disassembly's model exactly:
- targets/rates as listed above;
- overheat at hi ≥ `$20`;
- stall while the timer counts (10-frame ticks), then temperature 5;
- an arrow sets 8 when not overheated;
- warning sound at ≥ `$1A`;
- the bar at Y `$CF`, X = temperature + `$50`, behind BG.

While overheated, speed falls to 0 and Mega Man can't throttle.

**Lanes and track.**
- Lane `n` puts the bike's ground at a fixed Y per lane (take Excitebike's lane Ys).
- Ramps are a track-piece table (x0, length, profile id, lanes) with height profiles
  (Excitebike's).
- Ground height = profile(x - x0) in the bike's lane.
- Leaving a ramp's top with upward speed is a jump. Gravity is MM4's.
- Landing angle = lean vs slope. Too far off is a crash.

**Crash** (Excitebike's crash, in MM4 terms):
- Causes: bad landing, a rival's rear wheel, a gap landing.
- Effect: Mega Man takes 2 damage (MM4's hurt routine and immunity), tumbles 60 frames,
  runs back to the bike, remounts, and the overheat clears (temperature 5, timer 0).
- Dying from crash damage works like any death and respawns at checkpoint 1, on the bike.

**Rivals.**
- CPU riders in other lanes at their own speed (rider type, "race" species).
- Touching a rival's rear 8 px from behind is a crash.
- Landing on a rival (from above, falling) crashes the rival.
- No shooting (default 5).

**Sprites.** Count per scanline: bike + rider ≈ 4-6 sprites wide. Keep at most 2 rivals on
screen; the bar's row (`$CF`) must have no other sprites. MM4 already rotates sprite order
(flicker) when over 8 per line; check in Mesen.

Pass when: a new `tools/verify_excite_ride.py` (Mesen) checks each of these:
- B held raises the temperature to overheat in N frames (measure N in Excitebike's ROM
  built from the disassembly, and assert the same N ±2);
- the stall length matches Excitebike's ±10 frames;
- an arrow sets 8;
- a crash clears overheat;
- a lane change takes the set frames;
- a small ramp makes Mega Man airborne;
- a bad landing crashes him and costs 2 HP;
- touching a rear wheel crashes him;
- landing on a rival crashes it;
- the finish line dismounts him;
- dying in the race respawns him on the bike at checkpoint 1;
- the camera follows with no torn columns (screenshot).

## Phase 6: the champion

AI in bank `$45`, on the native boss pipeline (as `hack/shovel.asm`). The pipeline already
handles HP bar, hurt immunity (48 frames), defeat, clear bit and weapon get; leave those
alone.

- **HP 28.** Size about 24x24.
- **Intro:** rides in from the left, wheelie, stops facing Mega Man (`docs/BOSS_ARENA_ENTRANCES.md`).
- **Heat:** 0-3 segments.
  - Gauge sprite above his head; bike palette normal → orange → flashing red. Do it with a
    sprite palette swap; don't upload new palettes mid-frame.
  - Turbo +1.
  - On the arrow strip for 60 frames uninterrupted: 0.

**Attacks.** Pick with MM4's RNG (`$E6 += $E4`, as Doc Robot does); never the same twice in a
row.

| Attack | When | Numbers |
|---|---|---|
| Charge | heat 0-2 | rev 30 f (puffs), ride 2.5 px/f to the far end, wheelie turn 20 f |
| Ramp leap | any | ride to an end ramp, leap in an arc landing at Mega Man's x at takeoff (airtime 48 f, MM4 gravity); on landing, 2 dirt clods slide left/right at 1.5 px/f, 3 damage, stop at walls |
| Turbo charge | heat 0-2 | rev 20 f, 4.5 px/f, heat +1, flame trail: one flame every 8 px, lives 60 f, 3 damage |
| Cooling run | heat 2 | rides onto the strip and slows; 60 f there sets heat 0; **any hit while on the strip cancels it** (heat stays) |

Weights:
- heat 0: Charge 50 / Leap 30 / Turbo 20;
- heat 1: 30 / 30 / 40;
- heat 2: Cooling 50 / Turbo 30 / Leap 20.

**Damage and states.**
- **Overheat** (heat 3; 2 in the second half): stalls 180 f, climbs off and kicks the
  bike. **All weapon damage ×2 in this window** (user decision 3).
  - Hook the boss damage subtraction used by `hack/boss_health.asm` / `docs/BOSS_DAMAGE.md`:
    double the value for this type while its stall flag is set, and cap at the remaining
    HP.
  - Then he remounts with heat 0.
- **Crash:** any damaging hit while he is airborne: rider and bike tumble apart 120 f,
  then he remounts. Normal damage. Shovel Drop landing on him while riding also crashes
  him (default 6).
- **Second half** (HP ≤ 14, latched):
  - a rival crosses the floor every 240 f at 3 px/f, alternating sides, 4 contact damage;
  - if the champion touches its rear 8 px, he crashes;
  - Leap chains straight into Turbo 50% of the time;
  - he overheats at 2 segments.
- **Contact damage:** 6 riding, 4 stalled/tumbling. Contact damage lives in two tables;
  see `docs/BOSSES.md`.
- **Weapon damage table:** follow `docs/BOSS_DAMAGE.md`'s conventions. Shovel Drop gets the
  weakness value the other bosses' weaknesses use. Every live weapon must be able to finish
  him.

Pass when: a new `tools/verify_excite_boss.py` (Mesen; HP held for Mega Man only, and say
so) checks:
- the intro plays;
- each attack is seen at least once in 3600 frames;
- the gauge and palette change;
- overheat happens and a buster shot then takes 2 HP where it took 1;
- a hit on the strip cancels cooling;
- an air hit crashes him;
- the second half starts at 14 and a rival crash happens;
- he can be defeated with the buster alone and with Shovel Drop;
- the clear sets `$A9` bit 6 and the weapon-get screen shows TURBO BIKE.

## Phase 7: Turbo Bike (weapon slot 7)

Code in bank `$4A`, called through `hack/core.asm`'s far-call like slots 4/9/13
(`Wpn_FireTramp`). Wire up:
- Player_FireWeapon (bank `$3C`);
- Weapon_HitTest (`$FAC2` area: slot 7's objects in weapon slots 1-3);
- Weapon_SpendAmmo (`$FD92` area);
- weapon set / tile page (bank `$28` entries like `$BC0C` → a new page in bank `$79`; it
  has ~7.5 KB free);
- charge sound/flash through the existing `DOC_CH` system (`verify_weapon_charge.py`
  pattern).

| | Value |
|---|---|
| Shot | a small bike on the ground in front of Mega Man, 3 px/f, falls with gravity, hops off ledges/ramps, 2 damage, dies on a wall or after 1 hit; at most 2 on screen |
| Energy = heat | 28 units as usual. A shot costs 3. It refills 1 unit every 20 frames while B is not held (cooling). At 0: lockout 120 frames, bar blinks, then refills normally |
| Charged (hold B as the buster charge) | Mega Man rides the bike: a 96 px dash at 4 px/f, 4 damage to what he hits, no contact damage taken during the dash, costs 7 |

Pass when: a new `tools/verify_turbo_bike.py` (Mesen) checks:
- shot travel and hop;
- damage;
- the 2-on-screen limit;
- cost and refill;
- lockout;
- charged dash damage and immunity;
- menu name and icon (`verify_menu_names.py`);
- weapon get (`verify_weapon_get.py`);
- the debug ROM has it.

## Phase 8: music (approval gate)

- **Source:** the user's Excitebike NSF (not committed; env `EXCITEBIKE_NSF`). The
  disassembly also has the music data.
- Make the race theme a looping stage song the way `tools/strike_the_earth.py` does (MM4
  driver, expansion bank `$4B`).
- Stage 6 plays track `$05`. **Track `$07`'s pointer also names `$05`'s song**: nothing plays
  `$07` now (stage 5 plays `$06`), but check that, and keep `test_mario_sfx.py`'s
  "no header points into `$A78A-$AB06`" check passing.
- Boss: the shared boss theme (track `$11`) unless the user wants Excitebike's.

Pass when: the user approves a WAV (`tools/apu_render.py <track> <frames> out.wav
build/mm4quote.nes`); `test_music.py` passes; the song loops without drift for 10 minutes in
the interpreter.

## Phase 9: whole-stage route and delivery

- New `tools/verify_excite_route.py` (Mesen): controller only, no position/checkpoint
  writes during traversal; a health hold only if stated.
  - Run 1: opening → race start → finish → boss door.
  - Run 2: unprotected, reports HP left at the boss.
- Then the full suite from `docs/HANDOFF_ANTIGRAVITY.md` plus all `verify_excite_*` and
  `verify_turbo_bike.py`, in Mesen.
- Update `CLAUDE.md` (tests list, banks, a short Excitebike note), `docs/EXCITEBIKE_STAGE.md`
  (measured numbers, deviations), `docs/ACTIONS.md`.
- Send the ROM **and** the debug ROM (`tools/debug_rom.py`) with SHA1s.

## Known traps for this stage

- `$0780` PPU queue: stay below `$07A0` (the menu keeps the stage palette there), keep
  one frame's upload ≤ 32 bytes while scrolling, and write only when `$19` and `$1A` are 0.
  The crowd animation and HUD bar need no uploads by design; keep it that way.
- `xkas`:
  - `warnpc X+1` for an exact fit;
  - no `#{DEF}+1`;
  - long branches need an inverted branch plus `JMP`;
  - it doesn't report overlapping `org`s;
  - check `build/mm4quote.sym` for every new label in a table.
- Doc Robot's Dive pattern runs from its own copy (bank `$5F`) and Dive's vanilla CHR (bank
  `$7D`). Rewriting stage 6 does not touch it; `verify_docrobot*` must still pass.
- Misery's `$7C/$7D` are live. Never reuse them.
- Anything odd: check `build/vanilla.nes` first; Mesen decides.
