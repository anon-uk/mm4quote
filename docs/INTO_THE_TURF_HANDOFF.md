# Billy Lee stage | implementation plan and handoff

**Next task — implement the first Williams encounter in the standalone preview.** Start from current main on a new branch. Keep the four existing screens and controls. Deliver the first encounter with working combat, camera lock, release and a section test before extending the route. The user tests the full game. Run focused Mesen sections only. Record results and any differences from the reference in docs/ACTIONS.md.

## What is decided

- Excitebike is dropped. Billy Lee takes Bright's stage ID 0. Trevor stays in 6. Doc Robot is Shadow only in 7. The old Needle, Gemini and Spark chain is inactive. Leave other slots alone.
- Use the uploaded Japanese NES Double Dragon II disassembly as the authority for maps, sprite frames, timing, attacks, waves, hazards and music. Preserve the original behavior wherever the new player permits. Document adaptations explicitly. Never substitute invented enemies or generic projectiles.
- Mega Man remains the player. Left/right set facing. Up/down move in depth. Diagonals work. A jumps, Down+A slides, B uses the equipped weapon, holding B charges where supported, Start opens MM4's menu. Ladders take priority at their openings. Keep the same controls for Billy. No melee toggle, separate left/right attack buttons or forced disarm.
- Preserve Mega Man's inventory, weapon costs, health, lives, checkpoints, pause and Continue. Wire is a Doc Shadow mid-boss pickup, locked even on fresh debug starts. Balloon and Wire retain directional controls when active. Test them using explicit equipment fixtures.

## Reproduce before editing

Use the repository root. Read CLAUDE.md, the newest entries of docs/ACTIONS.md, tools/into_the_turf.py, hack/turf_depth.asm and both preview tests. The older tools/rooftop_preview.py and tools/verify_rooftop.py describe a superseded experiment. Do not extend it.

The source ZIP stays **outside Git**. Set DD2_ZIP to the absolute path of the user's Double Dragon II.zip. Its SHA-256 is b3092bbee5e3a57786bf007525d96f530ed41e137184b87865984aac05cf3227. The directory inside is exactly "Double Dragon II/". The matching [upstream folder](https://github.com/cyneprepou4uk/NES-Games-Disassembly/tree/df2c8e55e7f13e5792482527db9e7c9e4a84c6e1/Double%20Dragon%20II) is pinned. If the attachment is unavailable, use a checkout of that revision and zip only that directory from its parent with the command below. A repacked ZIP has a different archive hash. Check its contents against the source revision. Do not run bundled executables.

    (cd "$DD2_CHECKOUT" && zip -qr "$DD2_ZIP" "Double Dragon II")

Use Python 3 with NumPy, Pillow and the project's patched cynes. On Linux install Xvfb or use a working DISPLAY. Run tools/setup.sh once for the assembler and emulators. Then run

    VANILLA=1 ./build.sh
    ./build.sh
    python3 -I tools/debug_rom.py
    python3 -I tools/into_the_turf.py "$DD2_ZIP"
    python3 -I tools/debug_rom.py build/into_the_turf.nes build/into_the_turf_debug.nes
    python3 -I tools/verify_into_the_turf.py "$DD2_ZIP"
    python3 -I tools/verify_turf_depth.py
    python3 -I tools/verify_debug_rom.py

Open build/into_the_turf.nes or build/into_the_turf_debug.nes. From the center press Right then Start. The preview restores the right slot by patching bank $39 at $8875 and $9408. Its portrait, intro, boss and reward are unfinished. The normal build does **not** enable this stage. Both previews currently stop at the warehouse landing. There are no live DDII enemies or boss yet.

The clean build at handoff produced SHA-1 acbac5b3bf47bb25d37914cae05dc3fbd30d6208 for mm4quote.nes, aed6ac4dbde1b0b610c4cf34a998e8d5c255f2f9 for into_the_turf.nes and 2953a864a8be59e9011403b08d83fff2bf2ddfa5 for into_the_turf_debug.nes. These are baseline diagnostics, not permanent assertions.

## Current implementation and constraints

- tools/into_the_turf.py reads the listed bytes of banks 00 and FF and CHR_ROM.chr. FF:$C933 and $C9D8 select screens 01, 02, 03, 07. Palette pointers start at $E2FA. MM4 replaces the lower HUD. The opening capture includes the hidden prefetched column. Keep the exact tile and attribute checks.
- Bank $20 contains 247 metatiles and 155 blocks. The $FF metatile is reserved. The preview overlays $AD00 onward with movement code, limiting layouts to 16. Do not append the remaining mission to this table blindly. Split graphics and collision by room before exceeding the budget. See hack/plains_split.asm and hack/madforest_engine.asm. Audit PRG bank use, RAM, CHR upload, mirroring and NMI timing before allocating space.
- hack/turf_depth.asm hooks $3C:$80E0, $8214, $82A9 and $834B. It uses the retired stock Wire and Balloon bodies and transient $7FF5–$7FF9. The signed depth offset at $7FF5 is added to the front floor Y=192. The player walks with feet at Y=144–192 on the street and 168–192 upstairs. Use the floor and offset for depth, not the player's visible Y while jumping. The source's $02:$8240, $9E4B and $9F02 give $FF and $B5 fractional depth steps. MM4 still owns horizontal speed. The hook is stage-wide. There is no arena to test yet.
- For reference, the Japanese original matched the uploaded _misc/dd2_walkthrough.fm2 ROM checksum 7uL1Td9mkHzpzDZvElp0ww==. For an opening reference capture in Mesen, wait 550 frames from boot, press Start for six frames three times with 100 frames after each press. Inspect nametable $2800. RAM $D0–$D3 holds camera coordinates, $0422/$0423 mission state, $BF+slot actor ID, $43+slot state, $77/$80 X, $92/$9B depth and $030F direction. Use bank_ram.inc to confirm indexing. The preview generator's bank() handles literal data, not every symbolic expression. Use a verified assembly or resolve operands before porting scripts.

## Implementation order

### 1. Williams and the first camera lock

1. Trace bank_06.asm $994B and $9A9F, then $9ACC and $9AD7. Decode script fields into a stage-specific generator with tests for object, spawn coordinates, flags, HP, wave count and camera limits. DDII uses enemy slots 2/3, their weapon slots 4/5 and slot 6 for the hand cursor or weapon. Keep those logical indices separate from MM4's live object slots.
2. Start with camera X locked at zero. The first record selects Williams $02, CHR $4E and counter 4. The first two X positions are $00F0 and $0110 at depths $70 and $33. The first HP is $0B. Trace how the original counter is consumed and how replacements enter. Do not treat four as simultaneous actors.
3. Trace the DDII bank 02 state dispatcher, walking at $81F2, movement at $9E4B and Williams decision tables around $9171. Capture positions, states, durations, frames, facing, attack windows, recovery, damage, knockdown and removal from the original. Import original sprite pieces, palettes and held weapons. Respect NES sprite scanline limits. Use the Mad Forest proxy bridge as a reference, with separate stage-owned state. Do not overwrite player, weapon or HUD slots.
4. Resolve combat in world X, lane depth and height above the floor. Preserve DDII attack windows and depth tolerance from the original collision routines. Store projectile depth when fired so sidestepping afterward cannot steer an existing shot. Keep native MM4 attack damage, charge, invulnerability and collision rules. Release camera X to $00FF through the source hand-cursor event only when the wave clears.
5. Add tools/verify_turf_williams.py. Check correct two-actor entry, same-lane damage, a different-lane miss in both directions, jump avoidance, hits during recovery, camera lock, replacements, last kill, cursor and release. Exercise death, respawn, pause and leaving the stage mid-wave. No stale slots, duplicated enemies or free progress. Preserve the existing movement tests by adding a documented isolated traversal fixture once enemies block the route. Keep a separate real encounter test without bypasses.

### 2. Weapons and subsequent waves

- Use DDII bank 06 script indices in order. $03 Roper at $9ADB, $04–05 release/events, $06 Linda at $9AFD, $07 Williams, $08–0A transitions, $0B Linda at $9B51, $0C Williams, $0D–0E transitions, $0F Roper, $10 Williams, $11 event, $12 Williams, $13–14 events, $15 Burnov at $9C34, $16–17 termination. Decode each record's actual weapon, spawn, door, camera and completion behavior. Never assume every actor carries every available weapon.
- Verify each encounter in isolation. Test enemy weapons as distinct objects with their own trajectories, depth and lifetime. Maintain contact immunity while held by Wire. Keep native attacks directed away from Mega Man and friendly, keep passive enemies passive, and enforce existing heavy and boss exceptions. Check throwing, splash, shield break, projectile capture and item retrieval. Balloon must protect against enemies and shots while respecting terrain, energy, countdown and drop behavior.
- Test Buster taps and charge, all earned weapons, Rush, Wire and Balloon at front and back, in midair, near ladders and after pausing. The current test checks activation only. Add real damage, lane ownership, hit count, ammo and cleanup assertions.

### 3. Finish the mission map and presentation

- Derive the full route from the mission camera limits, not numerical screen order. The original grid reads 01/02/03/04, 01/01/07/08, 01/01/05/06. Follow the script to identify reachable areas. Separate projected depth from jump height, preserve ramps, drops, doors and climb points, and replace rectangular lane limits with source walkable regions. Align feet to visible surfaces.
- Restore the appropriate original background and sprite banks, palettes, animation, mission music and effects. Use the project's existing sound driver and verify music resumes after weapon sounds, pause, death and transitions. Test scrolling seams both directions and reload each checkpoint. Proposed checkpoints are after the first ascent and before the final fight. Confirm placement against the encounter script.

### 4. Burnov and Billy Lee

- Mission 1 ends with Burnov in the source. Billy is the requested crossover boss. **Proposal pending user decision** — retain Burnov as a mid-boss, then fight Billy. If Billy replaces Burnov instead, keep the preceding waves and skip Burnov's combat. Do not make an intermediate kill clear the stage.
- Derive Billy's moves, animation, velocity, damage windows and recovery from DDII's player routines. A CPU opponent needs new move selection. Document that adaptation separately from the sourced moves. Give attacks readable approaches and leave a lane to escape. No new player control scheme. Verify every move at both depths, recovery openings, corner escape, death, retry, and one final clear. Do not assign a reward, weakness or extra missions without the user's decision.

### 5. Integrate into normal builds

- Once the route and boss are playable, move preview-only patches into the normal assembly and generator flow. Reconcile hack/stage_select.asm, tools/stage_select.py, tools/emu.py, the intro and portraits, menu, weapon-get, debug inventory, checkpoint flags, fortress gate, refights and Continue. Audit legacy Bright-specific code and DocChain_Tick before using an arena. Never allow a Billy clear to advance to Gemini. Preserve Shadow-only Doc Robot and the existing Wire unlock.
- Old saves force Bright's bit set. Design a versioned migration before enabling the slot so the new stage does not start cleared. Test new saves, old saves, new clears, restart and Continue. Keep source assets, ZIPs, ROMs, recorded gameplay and screenshots out of Git. Support clean builds without a private source path via the existing generated-data convention.
- Deliver normal and debug builds with specific section results, remaining limitations and any design choices. The user owns the full playthrough.
