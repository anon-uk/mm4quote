# Handoff for Google Antigravity (from Claude, 2026-12-18)

The user asked Claude to leave the remaining actions to you, with instructions. This
file is that list. Each task says what to do, where, and how to prove it is done.

## Before anything

1. Read, in this order:
   - `CLAUDE.md`;
   - the **Rules** section of `docs/HANDOFF_GPT.md` (xkas traps, MM4 object facts);
   - the last ~60 entries of `docs/ACTIONS.md`;
   - `docs/MISERY_STAGE.md` (Grasstown).
2. Run `tools/setup.sh` on a fresh checkout. It builds xkas and installs cynes (patched)
   and Mesen 2. `python3 -I tools/emu.py --check-emulator` must print
   `cynes OK: 1 MB MMC3 banking, 32 KB CHR-RAM`. An older cynes build silently
   corrupts PRG-RAM.
3. Build with `./build.sh`. `tools/check.sh` must say the vanilla build is identical to MM4 (U).
4. Branch: `wip/megaman-medley-running-sky`. The last Claude commit is 824cfa2.
   - ROM SHA1 `2d63ea94a94c88619e216b8601f5c405ba015aee`.
   - Debug ROM SHA1 `ce381c1d30e8fa780002c63d2aec197294181258`.
   - Both were sent to the user.

## Rules that bite (summary; the full list is in CLAUDE.md / HANDOFF_GPT.md)

- **Mesen decides** pass/fail and anything before a ROM goes to the user. Use cynes only
  for exploration. If they disagree, Mesen is right. Check oddities on `build/vanilla.nes`
  (`VANILLA=1 ./build.sh`) before calling them bugs.
- Never commit ROMs, NSFs or the user's source art. Never change the CAPCOM text.
- Every ROM sent to the user goes with a debug ROM (`python3 -I tools/debug_rom.py`).
- Log every action and outcome in `docs/ACTIONS.md`. Update `CLAUDE.md` when tests or
  tools change.
- Use `python3 -I`. The game must stay playable start to finish.
- **xkas does not report overlapping `org`s.** This cost a bug on 2026-12-18. When you
  add bytes to a routine that sits before another fixed `org`, put a
  `warnpc <next org>+1` after it. Check label addresses in `build/mm4quote.sym`.
- Bank `$50` layout (Grasstown/Plains helpers):

  | Range | Contents |
  |---|---|
  | `$8800-$88E5` | Plains_WaterTick |
  | `$8900-$89F1` | Grass_Tick / Grass_LoadRain |
  | `$8C00-$8C2F` | Plains tables |
  | `$8C40-$8D9F` | Grass_WaterChr |
  | `$9000+` | Plains waterfall frames |
  | `$9200` | Doc Robot MM3 |
  | `$9A00` | Plains_SplitTick |
  | `$9C00` | Mario desert |

- The `$0780` PPU queue is shared: `$19` = MM4's queue, `$1A` = a scroll column
  (`$3E:D04B`). Write it only when both are 0, and keep one frame's upload small
  (32 bytes worked; 64 overran vblank while scrolling).

## Open tasks (in suggested order)

- **Mad Forest: exact CV3 enemies** (user, 2026-12-19): full instructions in `docs/HANDOFF_ANTIGRAVITY_CV3_ENEMIES.md`.

### 1. Ask the user about sprite corruption (blocked on the user)
The user reported "color and sprite corruptions in e0.png and other images".
- The colour (background) corruption is fixed. See ACTIONS, 2026-12-18: the water upload
  ran over MM4's scroll column.
- Claude found no sprite corruption: bats, critters, jellies and MM4's white hurt sparks
  match the previous build.

Ask the user which sprites look wrong in the current ROM, and where (stage, screen),
before changing sprite code. If they name something:
1. Reproduce it with a Mesen script.
2. Compare against the previous build. Rebuild it from a worktree:
   `git worktree add <dir> 25d1a5e` (ROM SHA1 a36fe3de…), copy `tools/bin`, symlink `tools/mesen`, run `./build.sh`.
3. Fix it, and add a check.

### 2. Walk to the Grasstown Kulalas in Mesen
- Kulala now spawns in MM4's two Escaroo rooms: screens 18 and 21 (room sets 6 and 9 =
  `$5B`, see `tools/grasstown_enemies.py` `KULALA_ROOMS`).
- The spawn data is checked statically, and Kulala's AI by `tools/verify_grasstown_roster.py`
  (fixture). Nobody has walked there with the controller.
- Task: a Mesen script that starts at `start_stage('toad', checkpoint=1)` (lands on
  screen 19) and reaches screen 21 by input only. HP may be held: write `$B0 = $9C`
  each frame and say so.
- Pass when:
  - Kulala (type `$7A`, animation `$19-$1C` in `$0558+slot`) appears on screen;
  - it can be shot and killed with the buster;
  - Mega Man can continue to screen 22.
- Do the same for screen 18 if the route reaches it.
- If Kulala blocks progress or is unfair, report to the user rather than silently
  moving it.

### 3. Rewrite the Quote-era route scripts for Mega Man
These fail on the committed build too. They drive Quote (Polar Star, Booster fuel,
Blade):
- `tools/verify_plains_route.py --clear` stops on screen 1;
- `tools/verify_grasstown_route.py` was not run; assume it is broken the same way.

Rewrite their waypoints for Mega Man: jump height, no Booster, buster only (Rush Coil
is available from the start). Keep the fixture rules in their docstrings: no position
or checkpoint writes during traversal; any health hold stated.
- **Plains pass:** opening to Shovel Knight's defeat, with the Drill clear bit set
  (`$A9`).
- **Grasstown pass:** opening (and checkpoint 1) to Misery.

Note that Plains now scrolls horizontally (fixed 2026-12-18), so old x-based waypoints
may need retiming.

### 4. Pre-existing failing tests (same on the previous build, commit 25d1a5e / ROM a36fe3de; not caused by the last change)
For each: decide whether the test or the ROM is wrong. Check on `build/vanilla.nes`
and in Mesen. Fix the one that is wrong, and log the reasoning.

- **`tools/verify_plains.py`**, 4 FAIL:
  - "shortened room count reproduces fatal fall";
  - "fixed fall enters waterfall alive";
  - "cave CHR upload matches built cave set";
  - "middle checkpoint lands on playable upper plains" (reads `[11,156,0]`).

  Likely stale after the Plains rework. Check against `docs/PLAINS_ROUTE.md`.
- **`tools/verify_plains_climbs.py`** dies on `assert data[p:p+2] == bytes([0xA9, 0])`
  (line 34): the byte pattern it patches has moved. Find the new site in
  `build/mm4quote.sym` / `hack/plains*.asm`, rather than deleting the assert.
- **`tools/verify_grasstown_enemies.py`**: "bat: source attack states execute ([0])".
  The fixture bat (checkpoint 2, page 26, x152, y120) never dives. Mega Man's position or
  hitbox differs from Quote's. Move the fixture so Mega Man passes under the bat, or
  check the dive trigger in `hack/grasstown.asm`.
- **`tools/test_boss_health.py`**: "Misery native intro padding survives adding later
  banks". Known since before Quote was removed. See `tools/misery2chr.py`
  (animation high-pointer init) and the note in `docs/MISERY_STAGE.md`.
- **`tools/verify_mario_sfx.py`** failed on an earlier commit too; not investigated.

### 5. Small known issues (pre-existing; fix only if cheap, else leave logged)
- Weapon-get screen: a one-frame flash of garbled tiles when Rush appears.
- Pharaoh's stage: BG tiles `$16-$26` differ after closing the pause menu (vanilla
  restores them). No visible effect seen yet; confirm with a screenshot.
- Grasstown bats use sprite palette 2 (`$0F,$11,$30`): dark blue on the dark blue
  backdrop, hard to see. Ask the user before changing colours. The art and palettes
  were user-approved.
- Grasstown sprite sets still carry the old rain tile at `$FF` (unused now). It can be
  reclaimed: `tools/grasstown_enemies.py`, `rain=` / the `[rain]` entry.

### 6. Roster work (only on the user's request)
`CLAUDE.md` lists the planned roster: Excitebike racer, Billy Lee, Trevor Belmont. It
also lists new fights/slots. None of these are implemented. Do not start them unless
the user asks.
**Excitebike (Dive's stage 6) has a full build spec: [HANDOFF_ANTIGRAVITY_EXCITEBIKE.md](HANDOFF_ANTIGRAVITY_EXCITEBIKE.md)** (user asked for it, 2026-12-19). Start it when the user gives it to you.

## Test suite to run before sending a ROM

```
tools/check.sh
for t in save music boss_health shovel docrobot mario_sfx doc_reach misery_packing grasstown_music; do python3 -I tools/test_$t.py; done
python3 -I tools/verify_weapon_charge.py
python3 -I tools/verify_misery_weapon.py
python3 -I tools/verify_docrobot_weapon.py
python3 -I tools/verify_shield_transitions.py
python3 -I tools/verify_weapon_get.py
python3 -I tools/verify_bossmusic.py
python3 -I tools/test_game.py
python3 -I tools/test_mesen.py
python3 -I tools/verify_grasstown.py
python3 -I tools/verify_grasstown_roster.py
python3 -I tools/verify_plains_scenery.py
python3 -I tools/verify_menu_names.py
python3 -I tools/debug_rom.py && python3 -I tools/verify_debug_rom.py
```

These passed on 2d63ea94. The failures listed in task 4 are known; anything else
failing is new.
