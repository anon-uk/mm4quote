# MM4 → Quote (Cave Story) ROM hack

- Fresh checkout (including cloud sessions): `tools/setup.sh` (builds `tools/bin/xkas`, installs the patched cynes emulator).
- Build: `./build.sh` → `build/mm4quote.nes`. `tools/check.sh` confirms the vanilla build is still identical to MM4 (U).
- Tests: `python3 -I tools/test_{movement,polarstar,exp,spritebank,save,music}.py` (CPU-level), `python3 -I tools/test_game.py` (plays the ROM in the emulator, ~70 s).
- Play/screenshot by script: `tools/emu.py` (see its header). Check oddities on `build/vanilla.nes` before calling them bugs.
- Plan, decisions, progress and next moves: `PLAN.md`; per-phase notes in `docs/`.
- Rules: emulator-only 1 MB ROM with battery save; MM4 must stay playable; never change the CAPCOM text; never commit ROMs; send the user a ROM after each weapon.
