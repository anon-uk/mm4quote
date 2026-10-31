# How this ROM hack is made: what was done and the process behind it

A plain-language record for future reference (written 2026-10-30). The details live in
the per-phase notes (`docs/PHASE*.md`, `docs/BOSSES.md`, `docs/SHOVEL_KNIGHT.md`,
`docs/MUSIC.md`); the day-by-day log is `docs/ACTIONS.md`; the plan is `PLAN.md`.

## 1. What the project is
Mega Man 4 (NES, US version) turned into a Cave Story game: Mega Man becomes Quote, with
Cave Story's movement, weapons, HUD, menu and items. Since 2026-10-30 it is also a
multiverse boss rush. Four guest bosses replace the robot masters: Shovel Knight, Misery
(Cave Story), Mario (SMB3) and Samus (Metroid). The other four robot masters are cut. The
result is an emulator-only 1 MB ROM with a battery save. Mega Man 4 must stay playable
from start to finish, and the CAPCOM screen is never changed.

## 2. The toolchain
| Piece | What it is for |
|---|---|
| `megaman4-disassembly/` | MM4's code, readable and re-assemblable; the base everything is patched onto |
| `xkas` (`tools/bin/xkas`) | the 6502 assembler that applies our patches (`hack/*.asm`) to MM4 |
| `CSE2/` | Cave Story's decompiled source and its data: the reference for Quote's physics, weapons, Misery and the art |
| `build.sh` | regenerates every generated file, assembles, then expands the ROM to 1 MB |
| `tools/check.sh` | proves an unpatched build is byte-identical to the original MM4 (a safety net) |
| cynes (`tools/emu.py`) | a fast emulator for quick experiments driven by Python, frame by frame |
| Mesen 2 (`tools/mesen.py`) | the user's emulator; every pass/fail check and every ROM sent to the user goes through it |

## 3. The working loop (used for every feature)
1. **Read the original first.** Find how MM4 does it in the disassembly, and how Cave
   Story (or the guest game) does it in its source. Do not guess an address or a value.
2. **Plan, and ask the user when a choice is theirs.** Design calls such as which
   bosses, which stage or how hard are the user's. They are recorded in `PLAN.md` and
   `docs/ACTIONS.md`.
3. **Write a generator for anything converted.** Art, music, maps and tables come from a
   Python script that reads the source and writes `hack/gen/*.asm`. Nothing is
   hand-copied, so a change is one rerun. The user's own source files (sprite sheets,
   NSF, WAV, portraits) are never committed; the generated output is.
4. **Patch with the smallest hook.** Keep MM4's own systems (spawning, HP, damage, death,
   rewards) and redirect only what must change. Typical hooks are a pointer, a table
   entry, or one `JSR` into new code placed in an empty expansion bank.
5. **Explore in cynes, then verify in Mesen.** cynes is for poking around. A feature counts
   as done only when a Mesen script (`tools/verify_*.py`) passes. Each script states its
   fixtures (anything it forces, such as holding HP or placing Quote).
6. **Run the related test suites, log, commit, push.** Each action and its outcome goes
   into `docs/ACTIONS.md`, so the other assistant (Codex/GPT) can continue without
   undoing work. ROMs are never committed; they are sent to the user directly.

## 4. What was done, phase by phase (short; see the phase notes)
- **Phases 1-3: mapping MM4, Quote's sprite, movement.** Labelled the player code, converted
  Quote from Cave Story's `MyChar.pbm`, replaced the movement with Cave Story's physics
  scaled from 50 to 60 fps, removed the slide and charge shot, and added shooting up and
  down.
- **Phases 4-5: Polar Star, EXP, HUD.** Cave Story's levelled gun, EXP crystals from
  enemies, and a Cave Story HUD and boss bar within the NES's 8-sprites-per-line limit.
- **Phase 7-8: weapons.** Every weapon has its own level and EXP. Cave Story's Snake,
  Fireball, Missile Launcher, Bubbler, Blade and Spur are rebuilt from `Shoot.cpp` and
  `Bullet.cpp`, with Cave Story damage and no boss weaknesses. Each weapon was
  Mesen-verified before the next one was started.
- **Phase 9: rewards.** Bosses give Cave Story items (Life Capsules, Missile packs, Arms
  Barrier, Whimsical Star) with save/load support. Since the cut to four bosses, each
  boss gives two.
- **Phase 10-11: Booster 2.0, menu, extras.** Passive Booster, a Cave Story inventory
  menu, Curly in place of Eddie, and Balrog in place of Rush Jet in Cossack 2.
- **Shovel Knight (Drill Man's slot).** AI rewritten on MM4's boss pipeline, with large
  sprites streamed into a few tiles each frame. Then faster movement, dirt debris and
  screen shake on his shovel drop, the user's 4-frame intro pose, and his name and
  portrait. His music is *Strike the Earth!*, transcribed from the user's NSF onto MM4's
  sound driver: the 2A03 parts, read frame by frame so bends and vibrato don't turn into
  wobble, and compressed with the driver's own repeat command.
- **Drill Man's stage reskin.** The user chose to keep MM4's own layout and redraw it in
  Plains of Passage art over a faithful map recreation, which kept hitting NES
  tile limits. Every cell is redrawn from its collision type, with open sky outdoors and
  a separate cave tile set swapped in during room transitions.
- **Four-boss stage select.** The cut bosses count as already beaten, so MM4 blanks their
  portraits by itself. New portraits come from Cave Story's dialogue face (Misery), SMB3's
  small Mario, Metroid's forward-facing Samus, and the user's Shovel Knight image. They
  are written straight to the screen because the stage select's own building blocks were
  full.
- **Misery (Toad Man's slot).** Her complete Cave Story fight (`NpcAct240.cpp`): aimed orb
  bursts, falling block, teleport with sparkles, homing lightning, and orbiting bats at
  low HP. Her projectiles reuse the cut bosses' object types. She was then tuned for
  MM4's engine. The user asked for her not to be up at the ceiling and not to be too easy:
  she hovers where a full jump reaches, keeps Cave Story's untouchable windows, and has
  a sprite-sized hitbox and MM4-scale damage.

## 5. Techniques worth reusing
- **Expansion banks** (`$40-$7F`) hold all new code and data. MM4's fixed bank is almost
  full, so new features add only tiny stubs there.
- **MM4's own systems are reused.** Bosses keep the native spawner, HP bar,
  invulnerability and defeat sequence. Only the AI pointer, sprite bank and arena tile
  set change.
- **Free resources come from what was cut.** Cut bosses' object types became Misery's
  projectiles. Their unused text records hold new data. Unused song data hosts a sound
  driver extension.
- **Fixtures are stated, never hidden.** A test that holds HP or places a character says
  so in its header, and says what the fixture means it does not prove.
- **Measure against vanilla.** Before calling something a bug, check what the original
  MM4 does. Before a limit is called exceeded, measure MM4's own fights for comparison
  (for example, sprites per scanline).

## 6. Lessons learned (mistakes that cost time)
- The assembler silently turns undefined names into `$0000`: a define without braces, or
  a local label used outside its scope. The bugs look like wrong behaviour, not errors.
  After building, scan new code for jumps to `$0000`.
- MM4 deletes an object whose current frame draws nothing. An "invisible" state needs a
  transparent tile.
- A render or test that silently uses the wrong input misleads: a WAV rendered from the
  vanilla ROM, or a test window too short. Check the input before trusting the output.
- Several emulator copies can differ by CPU/PPU alignment, so blind recorded inputs drift
  between runs. Reactive or tolerant tests are more reliable than fixed button lists.

## 7. Status and what's next (2026-10-30)
Done: everything in section 4. Open: a full start-to-finish run of Shovel Knight's
stage; human survival/difficulty assessment of the new Grasstown scenery/enemy integration (continuous Mesen routes with and without health protection now pass); Mario and
Samus (fight designs approved, implementation pending); the reskins of Pharaoh's
(SMB3 World 1) and Skull's (Brinstar) stages. Misery's approved song and intro are
implemented; her current stage changes and verification limits are in
`docs/MISERY_STAGE.md`. Each guest stage must use its own series' enemies and logic. The older Spur speed and Bubbler count failures were resolved in their test
fixtures (2026-10-30); both Mesen suites pass, with no gameplay changes. Observed
game slowdown remains; see `docs/ACTIONS.md`.
Strict rules for the next assistant: `docs/HANDOFF_GPT.md`.

## Current direction (2026-10-31; supersedes the four-boss/Samus plan above)

The user authorizes substantial rewrites and removal of unnecessary MM4 code/art
where needed for stability and resource use. Preserve playable shared systems and
CAPCOM text. The confirmed roster is Misery, Shovel Knight, Mario, Mega Man in
Samus's place, Excitebike racer, Billy Lee and Trevor Belmont. The extra slots,
new fights and progress/reward migration are still to implement. See the current
section of `HANDOFF_GPT.md` for sources, tested fixes and Divedrake's pending work.
