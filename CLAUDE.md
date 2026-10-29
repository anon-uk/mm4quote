# MM4 → Quote (Cave Story) ROM hack

- Fresh checkout (including cloud sessions): `tools/setup.sh` (builds `tools/bin/xkas`, installs the patched cynes emulator and, on Linux, Mesen 2 in `tools/mesen/`).
- Build: `./build.sh` → `build/mm4quote.nes`. `tools/check.sh` confirms the vanilla build is still identical to MM4 (U).
- Tests: `python3 -I tools/test_{movement,polarstar,exp,spritebank,save,music,weapons}.py` (CPU-level), `python3 -I tools/test_game.py` (plays the ROM in cynes, ~70 s), `python3 -I tools/test_mesen.py` (all stages in Mesen 2 + cynes/Mesen frame-for-frame cross-check, ~3 min), `python3 -I tools/verify_damage.py` (Mesen, damage on all 8 bosses, ~5 min), `python3 -I tools/verify_multihit.py` (Mesen, bullet life), `python3 -I tools/verify_fireball.py` (Mesen, ~1 min), `python3 -I tools/verify_switch.py` (Mesen, Down+A weapon switch), `python3 -I tools/verify_bossbar.py` (Mesen, ~2 min), `python3 -I tools/verify_snake.py` (Mesen, ~1 min), `python3 -I tools/verify_menu.py` (Mesen, Cave Story menu + Rush, ~2 min), `python3 -I tools/verify_missile.py` (Mesen, ~2 min).
- Play/screenshot by script: `tools/emu.py` (cynes, step by step, Python can react each frame) or `tools/mesen.py` (Mesen 2, the user's emulator: steps queued, then run in one go).
- **Emulator rule (user's decision):** cynes only for exploratory, non-consequential tests (probing, iterating). Anything that verifies a feature, decides pass/fail, or comes before sending the user a ROM must be checked in Mesen. If they disagree, Mesen is right. Check oddities on `build/vanilla.nes` before calling them bugs.
- Plan, decisions, progress and next moves: `PLAN.md`; per-phase notes in `docs/`.
- Rules: emulator-only 1 MB ROM with battery save; MM4 must stay playable; never change the CAPCOM text; never commit ROMs; send the user a ROM after each weapon.
- Weapon code and per-level tile pages live in bank `$46` (`Quote_Bank46`); `Quote_CSReady` (weapons.asm) marks converted weapon slots.
- xkas silently assembles undefined labels as `$0000`: check new jump/far tables in tests. `warnpc X` fails when the code reaches X (an exact fit needs X+1); `#$5D+4` doesn't parse (use a define); it reports long branches without a line.
- Bank `$27` is full: move tables to bank `$46` before adding bank `$27` code.
