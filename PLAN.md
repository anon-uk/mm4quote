# Mega Man 4 → Quote: implementation plan

Base: `megaman4-disassembly/` (NTSC-U, MMC3, 512 KB PRG, CHR-RAM, xkas-plus)
Reference: `CSE2/` (Cave Story decompilation; `src/MyChar.cpp`, `Shoot.cpp`, `Bullet.cpp`, `MycParam.cpp`, `game_english/data/MyChar.pbm`)

## Current handoff (2026-10-29)

Intro story premise recorded at the user's request only: the resurrected Doctor
has the Red Crystal and greater powers, summons multiverse characters, and convinces
them Quote is evil. See [INTRO_STORY.md](docs/INTRO_STORY.md). No implementation
was requested with that story note.

Shovel Knight: approved move/pose previews now have a first tested AI prototype
in Drill Man's slot (`hack/shovel.asm`). Approved sprites and shovel-tip hitboxes
are integrated and verified; name/portraits and stage music remain pending. See
[SHOVEL_KNIGHT.md](docs/SHOVEL_KNIGHT.md).

The progress and next-moves sections below contain historical plans. At commit
`3b1886e`, all seven retained weapons, the Cave Story HUD/menu, passive Booster
2.0, and Cossack 2's Balrog ride are implemented. This does not establish a full
game playthrough or complete Booster reachability audit.

The [boss-damage review](docs/BOSS_DAMAGE.md) records the current values.
Review them before changing balance; the main open interaction is
multi-hit weapons versus MM4's boss invulnerability. Phase 9 boss rewards,
overheal reserve, and terminal artwork are now implemented; see
[PHASE9.md](docs/PHASE9.md) for the approved defaults, save migration and tests.
The large boss-reward portrait is also converted to Quote. Full-game completion
and the broader Booster reachability audit remain open. The controller-only
Cossack 2 opening route and audit coverage are recorded in [PHASE10.md](docs/PHASE10.md).
Historical Phase 11
design notes do not mean the menu is absent.

Collaboration: record every action and outcome in
`docs/ACTIONS.md` so Claude can resume without overwriting
work. Flag material uncertainties, blockers and failed checks to the user.

## Scope (agreed)

| Area | Decision |
|---|---|
| Weapons | The Mega Buster becomes the **Polar Star** with Cave Story's 3 levels. Defeated enemies give EXP, shown on the HUD. The 8 boss weapons keep their MM4 behaviour. |
| Moves | **Slide and charge shot removed.** Before cutting the slide, check that no MM4 passage needs it (see 1.4). |
| Hitbox / aiming | Quote's 10×16 hitbox. **Shoot up** at any time, **shoot down** in mid-air. Bullets and boss hit detection need the new directions, which makes Phase 4 the biggest chunk. |
| Physics | Quote's physics, scaled from Cave Story's 50 fps to the NES's 60 fps (table below). |
| Sprite | Converted by script from Cave Story's own `MyChar.pbm`. Poses Quote doesn't have reuse existing Quote frames. |
| HUD | Restyled after Cave Story's: weapon icon, Lv, EXP bar, ammo, and HP as a number plus a bar, all in the top-left (Phase 5). |
| Weapon select | The MM4 pause menu is rebuilt to look like Cave Story's inventory, with an ARMS row on top and an ITEM grid below (Phase 6). |
| **Hard rule** | **MM4 must stay fully playable.** Every MM4 feature stays reachable. See "Playability guarantee". |

## Playability guarantee

The restyle may change how things look, never what the player can do. Every phase has to keep all of these working:

- **Weapons**: all 9 weapons are selectable, weapon energy is visible and refills (W-tank, energy pickups), and the Rush items (Coil, Marine, Jet) and the Wire and Balloon adaptors still work.
- **Tanks**: E-tanks and the W-tank are usable from the menu, and the count you hold is visible.
- **Lives and HP**: the lives count is visible somewhere (the menu is fine), and HP is readable at a glance during play, including during boss fights.
- **Boss HP bar** stays on screen during boss fights.
- **Password screen** still works. If EXP can't fit in the password, it resets to Lv1 on password load, and older passwords stay valid.
- **No new softlocks**: every stage, including the Cossack and Wily fortresses, can be finished with Lv1 Polar Star and the boss weapons, with the slide removed.
- **Sprite limit**: at most 6 HUD sprites on any scanline (user, 2026-10-29: Cave Story's HUD layout with 24 px bars instead of 40; was 4).

Every phase ends with a ROM that boots and plays at least one stage. Phase 8 checks the whole list above.

## What the disassembly tells us so far

The disassembly is almost entirely unlabelled. Only `NMI`/`IRQ`/`RESET` have names; everything else is `code_XXXXXX`. Mapped so far:

**Player engine = bank `$3C`** (`bank38_3F.asm` line 12570 on)
- `$3C80DA`: per-frame player update. It loads the player state from `$30` and dispatches through a 20-entry jump table (low bytes at `$3C80FA`, high bytes at `$3C810E`).
- State 0 (`$3C8130`) = standing/walking. State 2 = slide (entered at `$3C8156` on Down+A: x-speed `$02.80`, timer `$34 = $1A`). State 3 = ladder (`$3C81D6`).
- `$3C8073`: charge-shot counter `$35`, plus the charge palette flash written to `$0611-13`/`$0631-33`.
- `$3C93DB`: horizontal move routine. `$3ED428`: terrain collision probe. `$3FF446`: set player animation. `$3FF452`: spawn object.

**Object RAM**: 24 slots, `$18` stride, player = slot 0.

| Addr | Meaning (player) |
|---|---|
| `$0300` | active flag |
| `$0330` / `$0348` | X pixel / X screen |
| `$0378` | Y pixel |
| `$03A8` / `$03C0` | X speed sub / whole (**unsigned magnitude**; the facing flag sets direction) |
| `$03D8` / `$03F0` | Y speed sub / whole (**positive = up**) |
| `$0420`, `$31` | facing (1/2) |
| `$0558`, `$0540` | animation id / frame |

**Zero page**: `$30` player state, `$35` charge, `$A0` current weapon, `$14` buttons newly pressed, `$16` buttons held (`$80` A, `$40` B, `$04` Down, `$03` L/R).

**MM4's own numbers**: walk `$01.4C` (1.30 px/f), jump `$05.00`, slide `$02.80`, ladder `$01.4C`.

**ROM size: 2 MB PRG since 2026-12-24 (user: "just increase the rom size"); banks `$80-$84` hold the data centre's enemies, `$85-$FD` are free, the fixed banks run from `$FE/$FF`. Before: 1 MB PRG (emulator-only, agreed 2026-10-27).** MM4's fixed banks are copied to `$7E/$7F`; banks `$40-$7D` are free (`tools/expand.py`). Before that, **ROM free space was tight.** Every code bank (`$38-$3F`) is full to the end. The larger free blocks are about 2 KB each in data banks `$27`, `$2D` and `$31`, plus a few hundred bytes in `$02`, `$07`, `$1A` and `$23`. MMC3 tops out at 512 KB, so the ROM can't be expanded. Removing the slide and charge code frees space in bank `$3C`, and new routines go into the free data banks behind a small trampoline in the fixed bank.

## Physics conversion (CS 50 fps → NES 60 fps)

Velocity scales ×5/6 and acceleration ×25/36. CS units are 1/512 px; NES values are 8.8 fixed point.

| Quantity | Cave Story | px/f @60 | NES value |
|---|---|---|---|
| Max run speed | `0x32C` | 1.322 | `$01.52` |
| Ground accel (dash1) | `0x200/6` | 0.115 | `$00.1E` |
| Air accel (dash2) | `0x200/16` | 0.043 | `$00.0B` |
| Ground friction (resist) | `0x200/10` | 0.069 | `$00.12` |
| Jump impulse | `0x500` | 2.083 | `$02.15` |
| Gravity, jump held & rising | `0x20` | 0.043 | `$00.0B` |
| Gravity, normal | `0x50` | 0.109 | `$00.1C` |
| Max fall | `0x5FF` | 2.498 | `$02.80` |
| Polar Star bullet speed | `0x1000` | 6.667 | `$06.AB` |
| Bullet life Lv1/2/3 | 8/12/16 f | — | 10/14/19 f (range 64/96/128 px) |

Check: a fully held Quote jump peaks at 2.083² / (2 × 0.0434) ≈ **50 px**, and Mega Man's jump peaks at about 50 px too. MM4's level geometry should therefore stay passable. Tapped jumps come out much shorter, which is the Cave Story feel.

---

## Phase 0: Toolchain and baseline
1. Build **xkas-plus** from source for macOS, since the repo only ships `xkas.exe`. Confirm that `assemble.asm` builds a ROM whose CRC matches the user's own legit MM4 (U) dump.
2. Use **Mesen** as the test emulator (debugger, trace logger, memory watch, Lua scripting).
3. Put the project under git. The Claude sandbox currently blocks writing `.git` here, so either allow it or create the repo yourself.
4. Write `build.sh`: assemble, then generate an IPS/BPS patch. Distribute **only the patch**, never the ROM or extracted assets.

## Phase 1: Map the player code (prerequisite for everything)
1. Label the 20 player states, the weapon-fire routine (B press → spawn shot when `$A0 = 0`), the boss-weapon dispatch, player damage/knockback, the enemy-death → item-drop spawner, the HUD bar drawing, the pause menu (state machine, nametable layout, tank use), and the password encoder. Each label gets a name and a comment in the `.asm`, so later phases edit named code.
2. Find MM4's gravity (shared object physics, probably in bank `$3F`) and the player's terrain-probe offsets (head, feet and side points that `$3ED428` uses).
3. Find the player and weapon CHR (bank `$00` at `$8000` starts with Mega Man's tiles), the player metasprite/animation tables, and the per-weapon player palettes.
4. **Slide-passage audit.** Quote is 16 px tall, so any 16 px gap Mega Man slides through, Quote can walk through, provided the new head probe sits at 16 px. Confirm with a Mesen Lua pass over every stage (or a manual run) listing 1-tile-high corridors and any slide-triggered event.

## Phase 2: Sprite conversion
1. Write `tools/quote2chr.py`: `MyChar.pbm` (200×64, 4-bit, 16×16 cells) → 2bpp CHR tiles plus metasprite tables. Quote has more than 3 colours, so split each frame across **two sprite palettes** (MM4 already overlays a second palette for Mega Man's face). Bake the Polar Star gun into the frames (Cave Story draws it as a separate sprite from `Arms.pbm`), with separate frames for aiming up and aiming down.
2. Pose mapping. Cave Story has no ladder, hurt, teleport, victory or item-ride poses, so these reuse Quote frames:
   - Ladder climb → back-facing "look" frame, mirrored on alternate steps.
   - Ladder shoot → standing shoot frame.
   - Hurt → jump frame with the existing MM4 hit flicker.
   - Teleport in/out → MM4's beam, then Quote's standing frame.
   - Wire, Balloon, Rush Coil/Jet → standing/jump frames. Rush Marine already replaces the player sprite and stays as is.
   - Cutscenes and the ending → whatever pose they request maps through the same table.
3. Per-weapon recolour: MM4 swaps the player palette for each boss weapon. Quote's shirt/cap palette slot takes the weapon colour; skin and outline stay fixed.
4. Quote's frames are 16×16 (4 tiles) against Mega Man's 24×24-ish, so tile budget and per-scanline sprite flicker both improve.

## Phase 3: Movement
1. Replace the player's X movement with **signed momentum** (acceleration, friction, max speed). MM4 stores X speed as magnitude plus facing, so add a signed speed for slot 0 only. Leave the shared object code alone; enemies still use it.
2. New jump and gravity for slot 0: impulse `$02.15`, held-and-rising gravity `$0B`, otherwise `$1C`, max fall `$02.80`. Keep MM4's positive-up convention.
3. **Hitbox 10×16**: the damage box plus new terrain-probe offsets (head at 16 px).
4. Remove the slide (state 2 and its Down+A entry) and the charge counter `$35` with its palette flash. Down+A on the ground becomes a plain jump. Ladders, water physics, ice, conveyors and knockback still need to work. Re-tune knockback to feel like Cave Story (small hop back).
5. Check the screen-transition, ladder, boss-door and teleport code paths that write the player's speed or position directly.

## Phase 4: Polar Star and aiming (biggest chunk)
1. New player-shot object for weapon 0. Fire on B press only (no autofire), with at most 2 shots on screen, as in Cave Story. Speed `$06.AB`, and life per level 10/14/19 frames. Spawn offsets come from `Shoot.cpp`.
2. **Aiming**: Up+B fires up in any state. Down+B fires down only in mid-air. Hold-direction rules follow `MyChar.cpp` (`gMC.up`/`gMC.down`).
3. Hit detection: the shot's box rotates with its direction (CS: Lv1 thin, Lv2 wider, Lv3 widest). Audit every place MM4 assumes player shots move horizontally:
   - enemies and shields that reflect buster shots (the deflection direction must handle vertical shots)
   - boss hit routines and invulnerability windows
   - destructible blocks and switches the buster can hit
4. Damage: Lv1 1 / Lv2 2 / Lv3 4 (CS values) against normal enemies. Against bosses, use a separate per-level row in MM4's weapon×boss damage tables, starting at 1/2/3 so bosses don't melt; this needs playtest tuning.
5. Boss weapons (indexes 1-8 in `$A0`) and the Rush items: untouched, fired forward as in MM4.
6. Sound: reuse MM4's buster SFX for Lv1/Lv2 and pick another MM4 SFX for Lv3. Use a level-up jingle and a level-down "thud" from the existing sound bank.

## Phase 5: EXP and HUD
1. Defeated enemies drop **EXP crystals** through MM4's item-drop spawner: a small pickup object with a short lifetime and the Cave Story bounce. The EXP value per enemy is a new per-enemy-ID table (default 1-3, bosses 0).
2. Polar Star EXP thresholds come from CS `gArmsLevelTable[2]`: **10 to reach Lv2, 20 to reach Lv3, and a 10-point max bar at Lv3**.
3. **Taking damage while the Polar Star is equipped loses EXP and can drop its level**, as in Cave Story (CS loses 2× damage). MM4's damage numbers are bigger, so start at 1× MM damage and tune.
4. EXP persists across stages and is saved in passwords if bits allow; otherwise it resets to Lv1 on password load.

### 5b. Cave Story-style HUD
Cave Story's HUD (`MycParam.cpp`: `PutArmsEnergy`, `PutMyLife`) sits in the top-left corner:
```
[weapon icon]  ammo / max       ← "--" for Polar Star
Lv 2  [=====EXP=====]           ← "MAX" when full, flashes on gain
3 [=====HP bar======]
```
NES version:
1. **Rows**: (a) weapon icon (2 tiles), then the weapon energy as a short horizontal bar for boss weapons, or "--" for the Polar Star. (b) "Lv" + digit, then the EXP bar. (c) HP number (2 digits, 0-28), then the HP bar.
2. **Sprites vs. background**: MM4 draws its bars with sprites, so the HUD stays as sprites (no IRQ status bar, because several MM4 stages already use MMC3 IRQ splits). Each row stays at **4 sprites or fewer**, so bars are 3 tiles wide with 2 px per tile step, giving 28 HP across 24 px at about 1 px per unit (rounded up). Each row is staggered 8 px vertically so no two rows share a scanline. Count the sprites per scanline in Mesen before signing off.
3. **Boss HP bar**: keep MM4's vertical bar on the right side, so the HUD and the boss bar never share a scanline.
4. **Colours**: the HUD gets one sprite palette (white/yellow/red, as in Cave Story). Check that this doesn't steal a palette some stage's enemies need. If it does, fall back to MM4's HUD palette and keep the Cave Story layout.
5. **Tiles**: font digits, "Lv", "MAX", bar caps and 9 weapon icons drawn in the Cave Story style. These must fit in the sprite CHR left after Quote's tiles, which is helped by Quote's frames being smaller than Mega Man's.
6. **Fallback**: if a stage runs out of sprites or palettes, a per-stage flag switches that stage back to MM4's vertical bars. The game stays playable whatever happens.

## Phase 6: Cave Story-style weapon select
Cave Story's inventory (`ArmsItem.cpp`): a dark framed box with an **ARMS** title, a row of weapon icons 40 px apart each with **Lv** and **ammo** under it, a blinking cursor box, then an **ITEM** title over a 6-wide grid of item icons, with a description line at the bottom.

NES version:
1. **Layout** (a 256×240 nametable screen replacing MM4's menu):
   - ARMS (**decided: one row, as in Cave Story**): 9 weapon icons (16×16) at 24 px spacing = 216 px, which fits inside the 240 px box. The blinking cursor box surrounds the selected icon.
   - Under the row: a detail line **for the selected weapon only**, with **Lv n** and the EXP bar for the Polar Star, or the energy bar plus "nn/28" for a boss weapon. Every weapon's energy is still readable by moving the cursor, which keeps the playability rule.
   - ITEM grid: E-tank, W-tank, Rush Coil, Rush Marine, Rush Jet, Wire, Balloon, each with an icon and a count. Selecting a tank uses it, the same as MM4's menu.
   - Bottom line: lives count, plus the selected weapon or item name as text (Cave Story shows item descriptions there).
2. **Logic**: rebuild only the **drawing**. Keep MM4's menu state machine (cursor movement, item use, weapon equip, palette swap, exit) and remap it to the new cursor positions. MM4's tank-refill animation should be kept, redrawn as bars filling in the new layout.
3. **Art**: Cave Story's frame and box tiles, and weapon and item icons, are converted by the same script as the sprites (from `TextBox.pbm`, `ArmsImage.pbm`, `ItemImage.pbm`) and adapted to 4-colour background palettes. MM4 has weapons Cave Story doesn't, so those icons get drawn in Cave Story's style.
4. **Open/close**: Start opens the menu, as in MM4. Optional, Cave Story feel: in-game quick-switching through weapons with Select+A/B, standing in for Cave Story's Q/W. It only goes in if Phase 1 shows Select is free during gameplay.
5. **Fallback**: if the new screen runs out of tiles or space, the old MM4 menu stays one build flag away.

## Phase 7: Space and integration
- Reclaim the slide and charge code and the charge-flash palette tables.
- New code goes into free data banks `$27`/`$2D`/`$31` (~6 KB), called through a bank-switch trampoline in fixed bank `$3E`/`$3F`, which needs a few bytes found or reclaimed there.
- Keep a free-space ledger in `SPACE.md` so later phases don't collide.

## Phase 8: Playtest and tuning
- Go through the **Playability guarantee** list item by item.
- Full run: 8 Robot Masters, Cossack 1-4, Wily 1-4, all Rush/Wire/Balloon sections, all ladders and water stages (Dive Man).
- Menu: use every item, equip every weapon, refill with a W-tank, and enter and leave the menu during a boss fight and on a ladder.
- Things to watch: jump arcs on MM4's tightest platforming (Toad Man's rain, Pharaoh Man's pits, Ring Man's platforms), whether boss fights are winnable with Lv1, EXP loss making a stage impossible, and slide-passage audit results.
- Mesen Lua script that logs the player's speed and position every frame, to compare against CSE2 running the same input.

## Order and checkpoints
0 → 1 → 2 (visible win: Quote on screen with MM4's physics) → 3 (Quote moves right) → 4 → 5 (EXP, then HUD) → 6 (menu) → 7 runs alongside → 8.
Phase 1 also maps the HUD drawing, the pause-menu code and its nametable data, and whether Select is used during play.
Each phase ends with a ROM that boots and plays through at least one stage.

## Risks
- **Undocumented code**: Phase 1 is real reverse-engineering. Effort is front-loaded, and later phases depend on it.
- **Space**: if ~6 KB isn't enough, the next things to trim are unused debug code and duplicate tables. There is no ROM expansion route on MMC3.
- **CHR budget**: Quote's frames, the HUD font and icons, and the Polar Star shots all share sprite CHR with each stage's enemies. Phase 1 needs to measure the free tiles per stage. Bank-swapping CHR-RAM uploads is possible but costs vblank time.
- **Cutscenes and the ending** may drive the player sprite with hard-coded animation IDs, so the pose mapping has to cover them.
- **Assets**: Cave Story's sprites are Pixel's. This is fine for a personal hack shared as a patch; don't bundle the extracted graphics or the ROM.

---

# Revised scope (2026-10-28): Cave Story arsenal

Agreed with the user:
- **Quote starts with every weapon.** The 8 boss-weapon slots become Cave Story weapons, each **functioning identically** to Cave Story: Snake, Fireball, Missile Launcher, Bubbler, Blade, Super Missile, Nemesis, Spur. The Machine Gun is left out. The Polar Star stays in slot 0. Each weapon has its own levels and EXP, and Cave Story ammo where it has any (missiles); otherwise unlimited.
- **No boss weakness order.** Every weapon does its Cave Story damage to every boss. Fights are pure skill.
- **Bosses drop Cave Story upgrades instead of weapons:** Life Capsules (max HP) and other Cave Story items (see the open questions).
- **Booster 2.0 replaces Rush Coil and Rush Jet.** Wire and Balloon stay.

## Phases
| # | Work | Notes |
|---|---|---|
| 7 | **Weapon framework**: per-weapon level/EXP/ammo in save RAM; start with all weapons; uniform damage tables; the weapon-get screen gives the boss's upgrade instead of a weapon | the existing EXP crystal and HUD code generalises |
| 8 | **Weapons one at a time**, each converted from `CSE2/src/Shoot.cpp` + `Bullet.cpp` (50→60 fps), with tests on the ROM bytes and a ROM sent after each. Order: Fireball, Snake, Missile Launcher, Super Missile, Bubbler, Blade, Nemesis, Spur | CHR budget: bullets and explosions need sprite tiles. Each weapon's graphics may need to be loaded only while it's equipped. |
| 9 | **Boss rewards**: Life Capsules raise max HP, plus the other upgrades | |
| 10 | **Booster 2.0** (`MyChar.cpp`: fuel, thrust in 4 directions) replaces Rush Coil/Jet | **Audit needed:** every place MM4 requires Rush Coil or Jet must be reachable with the Booster 2.0's limited fuel |
| 11 | **Cave Story weapon menu** (mockup approved), now with Cave Story's real icons for every weapon | |

## Playability guarantee, updated
- **Wire, Balloon and Rush Marine** still work wherever MM4 needs them.
- **Rush Coil / Rush Jet sections** remain reachable with Booster 2.0, with the agreed Cossack 2 exception: native Rush Jet reskinned as flying Balrog.
- **Every boss** can be beaten with any weapon.

## Decisions (2026-10-30)
- **Project goal (user):** an extensive ROM hack. MM4 content may be changed or cut; the game must stay playable start to finish.
- **Four bosses only (user):** the stage select is cut from 8 robot masters to 4 guest bosses:
  1. **Shovel Knight** (Shovel Knight): in progress, Drill Man's slot, stage = Drill Man's layout in Plains of Passage art (`tools/drill_reskin.py`, `hack/shovel.asm`).
  2. **Misery** (Cave Story): behaviour from the CSE2 decompilation already in the repo, `CSE2/src/NpcAct240.cpp` (ActNpc247 "Misery (boss)", plus her vanishing, energy shot, lightning ball and lightning NPCs); sprites from CSE2's data.
  3. **Mario** (Super Mario Bros. 3): reference disassembly https://github.com/captainsouthbird/smb3.
  4. **Samus** (Metroid): reference = the user's commented Metroid source zip (Dirty McDingus disassembly, Ophis syntax; pages Brinstar/Norfair/Kraid/Ridley/Tourian/engine/graphics/defines). Kept out of git (third-party source), like the Shovel Knight sheet.
- **Answers (user, 2026-10-30):** each boss's stage is an MM4 stage layout reskinned as the boss's home world (as Drill -> Plains of Passage); Claude picks the MM4 stages by fit and shows the user before building; the Cossack and Wily fortresses stay as they are for now (their refights only include the 4 kept bosses); the 8 Phase 9 rewards are kept, 2 per boss.
- **Approved stage fit (recorded by Claude in 648fe3a):** Misery -> Toad Man (rain; Cave Story's Grasstown), Mario -> Pharaoh Man (SMB3 World 1 grassland), Samus -> Skull Man (Brinstar). Shovel Knight -> Drill Man (Plains of Passage). MM4 routes stay; each stage gets its own series' enemies and behavior. Misery first. Mario and Samus fights approved as written in docs/BOSSES.md. The cut slots: Bright, Ring, Dust, Dive.
- Unchanged: reference sources (Metroid source, SMB3 disassembly, Shovel Knight art) are read for behaviour/graphics; only our own conversions are committed. Every new boss gets CPU tests and a Mesen verify script, like Shovel Knight.

## Decisions (2026-10-29)
- **Eddie -> Curly (user):** MM4's item robot (enemy $31, object type $42) shows Cave Story's Curly (NpcRegu.pbm) with his behaviour unchanged. Colours option B (`docs/curly_preview.png`): hair and face in Quote's face palette, outfit in Quote's body palette (red with the Polar Star, follows the weapon).
- **Booster 2.0 (user):** passive from the start (Cave Story's: A again in mid-air + a direction). Rush Coil and Rush Jet leave the menu; Rush Marine, Wire and Balloon stay. In Dr. Cossack stage 2's Rush Jet section (reportedly the one place MM4 requires Rush) Quote rides Balrog instead (user, 2026-10-29: as Cave Story's ending): MM4's Rush Jet flight with Balrog's sprite (Cave Story's ending frames, NES palette E: black, white, orange; `docs/balrog_preview.png`); the Booster's fuel is normal everywhere.
- **E-tank look (user note, Phase 11):** use Cave Story's health refill terminal (CSE2 NpcAct000.cpp ActNpc017, NpcSym.pbm) as the E-tank's sprite / menu icon.
- **Phase 9 next to-do noted:** Life Capsules give the overheal reserve; the HUD life row has to show it.
- **Arsenal trimmed (user):** no Nemesis and no Super Missile. Slots 6 and 7 stay empty (`Quote_Arsenal` in save.asm); the Snake stays. Remaining weapons: Missile Launcher, Bubbler, Blade, Spur.

## Decisions (2026-10-28)
- **Rush Marine stays**, as in MM4 (with Wire and Balloon).
- **HP stays at MM4's 28.** Life Capsules add an **overheal reserve** on top of the full bar.
- **Boss rewards:** Life Capsules, Arms Barrier (halves EXP lost when hit), Whimsical Star (orbiting stars absorb hits) and Missile Expansions (more missile ammo).
- **Air Tank is permanent** from the start and can't be removed. MM4 has no drowning, so Quote simply never runs out of air.
- **Order: weapons first** (Phases 7 → 8), then boss rewards, Booster 2.0, and the menu.
- **Emulators (2026-10-29):** cynes for exploratory tests only; every verification (feature done, pass/fail, before a ROM goes to the user) runs in Mesen 2.

## Progress
- **Phase 9 and E-tank artwork (2026-10-29):** four +4 reserve capsules, two +5 missile packs, Arms Barrier and three-hit Whimsical Star, with save/load, HUD and passive menu support. The user approved compact Lv UP!/Lv DOWN notices to retain the terminal/Star art and preserve MM4's 1-up. See `docs/PHASE9.md`; action history in `docs/ACTIONS.md`. Boss-damage values are unchanged. The large reward-screen portrait is now converted to Quote; full playthrough/Booster reachability audit remain separate work.
- **Phase 7, part 1 (done):** Quote owns all 8 weapon slots from the first stage pick (new game, password or continue).
  - Every weapon keeps its own level and EXP (save RAM `$6030`/`$6040`). `Quote_SyncWeapon` swaps the equipped weapon's values in and out; it runs from the HUD, EXP gain/loss, firing and saving.
  - Saves store all weapons' levels and EXP (`$6050`/`$6060`). Tests are in `tools/test_save.py`.
  - The 8 slots still hold MM4's weapons until Phase 8 replaces them one by one.
- **Emulator testing (done, 2026-10-28):** `tools/emu.py` plays the ROM headless on the cynes emulator (patched for 1 MB MMC3 by `tools/setup.sh`): scripted pad input, RAM reads, screenshot grids. `tools/test_game.py` boots vanilla and all 8 stages, then checks landing, firing, momentum and jumping. `tools/mesen.py` runs the same routes in Mesen 2 itself (headless on Xvfb); `tools/test_mesen.py` boots all 8 stages on both ROMs in Mesen and checks cynes matches Mesen frame for frame. Feel and sound are still judged by the user.

- **Phase 8, boss fixture and damage (done, 2026-10-29):** tests start at any boss (`goto_boss`); every weapon does its Cave Story damage to every boss with no weaknesses. Verified in Mesen. Details in `docs/PHASE8.md`.
- **Phase 8, multi-hit bullets and the Fireball (done, 2026-10-29):** verified in Mesen; see `docs/PHASE8.md`. Snake done too (2026-10-29). Next weapon: Missile Launcher (then Bubbler, Blade, Spur; Super Missile and Nemesis dropped). The Cave Story menu (Phase 11) is in progress: `docs/PHASE11.md`.
- **Cave Story HUD (user request, 2026-10-29, after the Blade):** CSE2 `MycParam.cpp` layout (weapon icon + ammo n / max or `--`, `Lv` + digit + EXP bar with MAX and flash, life number + bar with the 30-frame damage trail, weapon icons sliding on a switch), bars 24 px (6 sprites a row at most). Mockup: `docs/hud_mockup.png`.
- **Spur (done, 2026-10-29)** and the **Cave Story HUD (2026-10-29)**: see `docs/PHASE8.md`. All seven weapons now exist; next: the boss damage table for the user's approval.
- **Missile Launcher (done, 2026-10-29):** slot 6, verified in Mesen; details and what's left out in `docs/PHASE8.md`. Next: Bubbler (7), Blade (10), Spur (11).
- **Slot remap (2026-10-29):** the Snake and Fireball had been put in `$A0` 1-2, which are Rush Coil/Marine. Moved to boss slots 4/5; Rush restored. Layout in `docs/PHASE8.md` ('Slot remap').
- **User requests (2026-10-29, done):** Down+A (MM4's slide input) = next weapon; Cave Story-style boss bar at the bottom (compact, 8-sprite limit). See `docs/PHASE8.md`.

## Next moves
Each step ends with the unit tests plus `tools/test_mesen.py` (and that step's own checks, in Mesen) passing, screenshots checked, and a ROM sent to the user.
1. **Boss-room fixture.** A `Game.goto_boss(stage)` helper that pokes MM4's checkpoint/screen RAM (to be found in the disassembly) so tests reach any boss in seconds. Every later step needs this to check damage on all 8 bosses.
2. **Weakness-free damage.** Patch `$3A8110` so lookups always use the buster table (bank `$20`); make `Quote_ShotDamage` (`$3A82F1`) multiply by the weapon/level's Cave Story damage. Test: every weapon does the same damage to all 8 bosses.
3. **Multi-hit bullets** (Cave Story bullet "life"): hook the shot delete at `$3A830C` so a bullet survives until its hit count runs out.
4. **Weapons, one at a time**, from `CSE2/src/Shoot.cpp` + `Bullet.cpp` (50 → 60 fps): Fireball, Snake, Missile Launcher, Super Missile, Bubbler, Blade, Nemesis, Spur. Per weapon: fire routine via the `Player_FireWeapon` table (`$3C91EB`/`$91F9` by `$A0`), bullet AI in shot slots 1-4, graphics in the CHR budget, tests comparing the trajectory frame by frame with the Cave Story numbers, and screenshots at Lv1-3.
5. **Phase 9 boss rewards**, **10 Booster 2.0** (the emulator lets tests play each Rush Coil/Jet section with the Booster), **11 weapon menu** (screenshots compared with `docs/menu_mockup.png`).
6. **Quote on the cutscene and weapon-get screens** (still scrambled Mega Man); now checkable by screenshot.

Main risk: CHR space for eight weapons' bullets and explosions. If it runs out, each weapon's tiles load only while it's equipped.

Stage redesign and Plains tileset mapping are assigned to Claude by the user.
See `docs/HANDOFF_CLAUDE_STAGE.md` and the supplied assets in `assets/plains/`;
the initial Codex stage palette study is not approved or integrated.
