# Antigravity handoff for Doctor 1 and the fortress stages

Start here on GitHub main. The gameplay commit is 9cd7445, merged with the upstream music tools in 99fdd09. Older notes below predate this direction. Keep Mega Man as the player. Double Dragon II and Excitebike were dropped. The user does the full playthrough. Run focused section tests only.

## Reproduce the build

1. Run `git status --short --branch` and `git fetch origin main`. Preserve local work. From a clean checkout use `git switch main` and `git pull --ff-only origin main`.
2. From the repository root run `sh tools/setup.sh` on a fresh machine. Ensure NumPy and Pillow are installed in the Python environment visible to `python3 -I`. On Linux provide Xvfb and tools/mesen/Mesen for the Mesen tests.
3. Run these commands in order.

```sh
./build.sh
python3 tools/debug_rom.py
python3 tools/debug_rom.py --with-wire
python3 tools/test_egg_corridor.py
python3 tools/test_egg_pause.py
git diff --check
git status --short
```

The release ROM is build/mm4quote.nes (SHA-1 49b016c84042d92de81992bb055493411b4911dd). The debug ROMs are build/mm4quote_debug.nes and build/mm4quote_wire.nes. Use the latter for Wire. Keep ROMs out of Git. On the center portrait press A for Doctor 1, Select+A for 2, B+A for 3 or Select+B+A for 4. Use Start in place of A for the Cossack stages.

## Continue in this order

1. Check for new user playtest reports first. The route test exercises the assembled map decoder and estimates jumps. It cannot validate every jump with enemies present. For targeted tests, follow the temporary ROM fixture in tools/test_egg_pause.py. Put the page number in the checkpoint byte in both copies of bank $3E and select checkpoint 1. Never patch a deliverable ROM. Check the climbs around tile columns 36–40 and 111–114, checkpoint 128, underpass 170–176, openings 201–220, spikes 237–242 and steps 270–273. For arbitrary pages, choose a safe landing and start just before the obstacle. Confirm normal jump clearance, enemy footing and recovery after a missed jump. Avoid adding broad flat floors. Keep edits local to tools/egg_corridor.py. Explain intentional map changes in the terrain test.
2. For the boss approach, use page 18. Hold Right through both shutters at columns 303 and 319. The ground should stay at Y=192 across both doorways. Pause and resume with Start in the corridor and arena. Compare CHR and inspect the palette, floor, cracked egg and both dragons. The automated test compares all 8192 CHR bytes with the same weapon equipped. Separately check changing weapons in the menu and returning to the fight.
3. For combat, use hack/twin_dragons.asm and the supplied CSE2/src/BossTwinD.cpp. The two dragons orbit opposite each other and exchange the vulnerable slot on each half turn. The lower mouth opens before the three aimed shots. A hit interrupts the volley. Check damage to the shared 31 HP bar, charged shots, Wire, death and re-entry. The controller uses type $A6 in slot 23. Watch $0317, $0467, $BF and $30. For a short defeat check after the bar fills, set $0467 and $BF to 1 and $047F to 40, then fire a real buster shot from the left. Verify both heads clear and the fortress transition begins. The last test reached the fortress map. Verify subsequent Doctor 2 entry separately. The fight is an NES adaptation with simplified motion and timing.
4. After Doctor 1 feedback, the next requested location is Doctor 2, Last Cave. Doctor 3 is the Balcony and Doctor 4 is Blood Stained Sanctuary. These three currently have converted artwork over MM4 layouts, enemies and bosses. Inspect the supplied CSE2 Stage files and events before replacing any layout. Confirm which Last Cave variant the user intends before committing to a route. Do not assume any later bosses are approved.

## Files and limits

- tools/doctor_stages.py calls tools/egg_corridor.py to generate hack/gen/doctor_stages.asm. Edit the generators. Run the full build after changes. The source is CSE2/game_english/data/Stage/Eggs2.pxm, Eggs.pxa, Eggs2.pxe and PrtEggs.pbm plus the Npc sheets.
- hack/egg_corridor.asm handles 19 screens, enemy behavior and ninth-bit map lookup. In bank $2C the layout ends at $AE80. The second table starts there and must end before $B100. Enemy records start at $B100. The code at $B330 and $B340 must stay below the bitset at $B400. Keep the source layout outside the ten traversal and door spans.
- The menu reloads background set $2C in bank $28. The arena sprite loader uses set $42 in bank $29. Boss graphics use $55 and $5D, with AI in $56. Keep the $5D sprite data below $B800. ROM data and assembly share banks, so check for overlapping writes.
- hack/music_ste.asm includes hack/gen/straight_ahead.asm for Cossack and hack/gen/last_cave.asm for Doctor. The standalone arrangement scripts newly merged from GitHub do not automatically replace these in-game streams.
- Known baseline failure in python3 tools/test_boss_health.py is the Misery padding assertion. Both the prior build and this one have $B4 at $57:BF40 from hack/gen/boss_arena_intro.asm, the high byte of the animation $40 pointer. All other checks in that script passed. Preserve the animation when investigating this separately.

---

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
`CLAUDE.md` lists the planned roster: Excitebike racer, Trevor Belmont. It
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
