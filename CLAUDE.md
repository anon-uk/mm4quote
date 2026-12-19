# MM4 → Quote (Cave Story) ROM hack

**Player (2026-12-18): stock Mega Man again.** Quote's code is gone; `hack/core.asm` holds the shared far calls, HUD hooks, reset, battery save (MM4 state) and damage guards. The four new boss weapons (Toad slot 4 Misery, Drill 9 Shovel, Pharaoh 11 Mario, Skull 13 Doc Robot) and the menu/weapon-get screens are in progress; the cut bosses' weapons (slots 7/8/$0A/$0C) are cleared at every stage select; see docs/ACTIONS.md. Notes below about Quote, Booster, Curly, Balrog, rewards and Cave Story weapons are historical.

**Open tasks for the next agent (Google Antigravity or anyone): [docs/HANDOFF_ANTIGRAVITY.md](docs/HANDOFF_ANTIGRAVITY.md)** (user, 2026-12-18). Exact CV3 enemies for Mad Forest: [docs/HANDOFF_ANTIGRAVITY_CV3_ENEMIES.md](docs/HANDOFF_ANTIGRAVITY_CV3_ENEMIES.md) (reference tool `tools/cv3_enemy_ref.py`). Excitebike stage (dropped by the user, 2026-12-19: Trevor Belmont took stage 6; design kept for reference): [docs/HANDOFF_ANTIGRAVITY_EXCITEBIKE.md](docs/HANDOFF_ANTIGRAVITY_EXCITEBIKE.md) (design: docs/EXCITEBIKE_STAGE.md).

**Current direction for Claude:** read the latest section of
[docs/HANDOFF_GPT.md](docs/HANDOFF_GPT.md) before acting on historical plans below.

**ROM delivery (2026-11-05):** GitHub Releases refuse creation from Claude Code
sessions (HTTP 403, session policy). Claude sent the tested cleanup ROM (SHA1
`3e04271c…`) to the user directly in chat instead. Current Mega Man work: branch
`wip/megaman-medley-running-sky`, `docs/DOCROBOT_NATIVE_AI_PLAN.md`; Doc Robot's stage = MM3's four Doc Robot stages, complete, chained in stages 0/4/5/7 (`tools/doc_mm3_stages.py`, `hack/docrobot_stages.asm`), `docs/DOCROBOT_STAGE.md`.

- Fresh checkout (including cloud sessions): `tools/setup.sh` (builds `tools/bin/xkas`, installs the patched cynes emulator and, on Linux, Mesen 2 in `tools/mesen/`).
- Build: `./build.sh` → `build/mm4quote.nes`. `tools/check.sh` confirms the vanilla build is still identical to MM4 (U).
- Tests: `python3 -I tools/test_{save,music,boss_health,shovel,docrobot,mario_sfx,doc_reach,misery_packing,grasstown_music,madforest}.py` (CPU-level), `python3 -I tools/test_game.py` (plays the ROM in cynes, ~70 s), `python3 -I tools/test_mesen.py` (all stages in Mesen 2 + cynes/Mesen frame-for-frame cross-check, ~3 min), `python3 -I tools/verify_bossmusic.py` (Mesen, ~1 min), `python3 -I tools/verify_mario_sfx.py` (Mesen, ~2 min), `python3 -I tools/verify_doc_joins.py` (Mesen, Doc Robot stages), `python3 -I tools/verify_misery_weapon.py` (Mesen, Misery's weapon slot 4; art: `tools/weapon_gfx.py`), `python3 -I tools/verify_pile_drive.py` (Mesen, Shovel Knight's charged Pile Drive, slot 9), `python3 -I tools/verify_bat_fetch.py` (Mesen, Black Wind bats fetch pickups and come back with a ring), `python3 -I tools/verify_docrobot_weapon.py` (Mesen, Doc Robot's weapon slot 13), `python3 -I tools/verify_weapon_charge.py` (Mesen, charge sound/flash for slots 11/13), `python3 -I tools/verify_shield_transitions.py` (Mesen, Misery's shield through a vertical scroll and a door), `python3 -I tools/verify_menu_names.py` (Mesen, pause menu names and icons; art: `tools/menu_icons.py`), `python3 -I tools/verify_weapon_get.py` (Mesen, weapon get names), `python3 -I tools/verify_trevor.py` (Mesen, Trevor fight: stays when passed, faces Mega Man, takes damage, clear gives Vampire Killer), `python3 -I tools/verify_trevor_ai.py` (Mesen, Trevor's spacing AI: every move, stands guard, no pursuit, backs off), `python3 -I tools/verify_vk_whip.py` (Mesen, Vampire Killer: CV3 whip art/palette, unfurls 2+2 frames then 9 that hit, own damage table bank $44 from `tools/vk_damage_post.py`), `python3 -I tools/verify_debug_rom.py` (Mesen, after `tools/debug_rom.py`), `python3 -I tools/verify_madforest_tiles.py` (Mesen, Mad Forest BG tiles at all start points), `python3 -I tools/verify_madforest_route.py` (Mesen, ~2 min: the whole CV3 Forest route R0 -> R9 -> arena by controller, stairs and room transfers; engine: docs/MADFOREST_ENGINE.md). `python3 -I tools/test_mad_forest_music.py` (CPU; CV3_DIR for the source comparison) and `python3 -I tools/verify_mad_forest_music.py` (Mesen, stage 6 plays Mad Forest: `tools/mad_forest_music.py`, bank $4B), `python3 -I tools/verify_trevor.py` / `verify_trevor_ai.py` / `verify_vk_whip.py` (Mesen, Trevor and the Vampire Killer). `tools/mesen.py` `Run.log_writes(lo, hi)` logs CPU writes (e.g. the APU). Stage/boss checks: verify_plains_*, verify_shovel*, verify_misery*, verify_grasstown*, verify_docrobot*, verify_boss_*. Quote's weapon/menu/reward/Booster/Curly tests were deleted with Quote (2026-12-18).
- Play/screenshot by script: `tools/emu.py` (cynes, step by step, Python can react each frame) or `tools/mesen.py` (Mesen 2, the user's emulator: steps queued, then run in one go).
- **Emulator rule (user's decision):** cynes only for exploratory, non-consequential tests (probing, iterating). Anything that verifies a feature, decides pass/fail, or comes before sending the user a ROM must be checked in Mesen. If they disagree, Mesen is right. Check oddities on `build/vanilla.nes` before calling them bugs.
- **ROM delivery (user, 2026-12-18):** every time a ROM is sent, also send a debug ROM with all weapons unlocked (`tools/debug_rom.py`).
- Plan, decisions, progress and next moves: `PLAN.md`; per-phase notes in `docs/`.
- Rules: emulator-only 1 MB ROM with battery save; goal is an extensive ROM hack (user, 2026-10-30): MM4 content may be changed or cut, but the game must stay playable start to finish; never change the CAPCOM text; never commit ROMs; verify each weapon (CPU tests + its Mesen script + the full suite) before moving on to the next (user, 2026-10-29: no ROM needed after each weapon).
- Weapon code lives in bank `$46` (`Quote_Bank46`, table at `$8800`; `$8000-$87FF` free), weapon tile pages in bank `$48`; `Quote_CSReady` (weapons.asm) marks converted weapon slots.
- xkas silently assembles undefined labels as `$0000`: check new jump/far tables in tests. Write `ASL`/`LSR` alone for the accumulator (`ASL A` assembles as zero page `$0A`). `warnpc X` fails when the code reaches X (an exact fit needs X+1); `#$5D+4` doesn't parse (use a define); it reports long branches without a line.
- Bank `$27` is tight: check end labels before adding code. Phase 9 moved save/title bodies to `$49`; prefer expansion banks for new substantial routines/tables.
- Phase 9 rewards: `hack/rewards.asm` in bank `$49` (dispatch `$8800`), including relocated save/title bodies behind compatible `$27` wrappers. Details/memory map: `docs/PHASE9.md`. Checks: `python3 -I tools/test_rewards.py` and `python3 -I tools/verify_rewards.py` (Mesen; optional case arguments `menu tank contact clear pickups death`).
- Native Rush IDs: Coil=1, Jet/Balrog=2, Marine=3. Earlier notes reversed Jet/Marine. Balrog uses set `$32` / anim `$24`, only offered in Cossack 2. `tools/verify_balrog.py` checks rendering, transport and actual underwater Marine entry; it does not prove a full stage route.
- Collaboration: read `docs/ACTIONS.md` and record every action/outcome for the other assistant. Preserve existing edits and report material uncertainty or failed checks. Workspace environment details remain in `/workspace/.mm4quote-env/`.
- Booster/route audit: `python3 -I tools/verify_booster.py` (Mesen, controller-only Cossack 2 opening ascent and fuel/direction checks). See `docs/PHASE10.md` for the tested route and explicit remaining coverage. Stage initialization is a fixture; full fortress traversal is still open.
- Cossack 2 continuation: `python3 -I tools/verify_cossack2.py` (Mesen; stage/boss-progress fixture before initialization, then controller-only Blade/Booster route to X $02F3). Full stage and later Balrog section remain unverified; see PHASE10.
- Shovel Knight integration: `hack/shovel.asm`, object $7E now bank $4D, entry $A000; approved art streams via $4E/$4F, safe cache $60A7-$60AF; shovel tip4/body8. Tests: `tools/test_shovel.py`, `tools/verify_shovel.py` (Mesen). Per-object state only; see docs/SHOVEL_KNIGHT.md for pending name/portraits/music and test-fixture limits.
- Drill Man's stage (Claude, 2026-10-30): the user chose a reskin of MM4's own stage 2 in Plains art (`tools/drill_reskin.py`, run by build.sh; `tools/plains_build.py` is now a helper library). Strike the Earth! is its music (`tools/strike_the_earth.py`, bank $53, docs/MUSIC.md). Continuous protected opening-to-clear now passes in Mesen (`tools/verify_plains_route.py --clear`); the unprotected route also reaches Shovel Knight with18HP. See docs/PLAINS_ROUTE.md for fixtures and coverage.
- **Handoff for GPT/Codex: read `docs/HANDOFF_GPT.md` first (strict rules).** Project overview and process: `docs/PROCESS.md`. Misery (Toad's slot): `hack/misery.asm`, `tools/misery2chr.py`, `tools/verify_misery.py` (Mesen); design and MM4 adaptations in `docs/BOSSES.md`.
- Four bosses (user, 2026-10-30): Shovel Knight (Drill's slot), Misery (Toad's), Mario (Pharaoh's), Samus (Skull's); Bright/Ring/Dust/Dive are cut: always counted as beaten ($A9 |= $71), blanked and unselectable on the stage select, rewards moved two per boss (hack/rewards.asm). `hack/stage_select.asm`: portraits/names/intro names/credits for all four (`tools/stage_select.py`: SHOVEL_PORTRAIT, SMB3_DIR = captainsouthbird/smb3 checkout, METROID_SRC = the user's Metroid source folder; Misery from CSE2 Face.pbm), Shovel Knight's boss-intro pose (`tools/shovel_intro.py`, object type $DF -> bank $53, tiles bank $54). Test harness: `start_stage("bright")` etc. still work via the CUT fixture (Drill's slot + $22); stages 0/4/5 now hold Doc Needle/Gemini/Spark (MM3), no Bright/Ring/Dust bosses. Source art/NSF are not committed: SHOVEL_SHEET / SHOVEL_PORTRAIT / SHOVEL_POSE / SHOVEL_NSF regenerate, otherwise the committed gen files are used.

- Castlevania III stage (Antigravity 2026-12-19, fixes Claude 2026-12-19): stage 6 (Dive's slot) = Mad Forest, boss Trevor Belmont, weapon Vampire Killer (slot 7, $B7, type $07 AI bank $4A, VK_Fire in bank $78). Enemies `hack/madforest_enemies.asm` (AI bank $45): map IDs $37-$3A/$45 (only stage 6 uses them) -> types $37 zombie, $4E crow, $39 owl, $3A skeleton, $3E spider, $5F bone; Trevor `hack/trevor.asm` type $57, sub-weapons $69. New types must be ones no other stage or shared code creates (`tools/test_madforest.py` checks; $38/$45/$5D/$83/$87 are used by fortress stages and Drill/Doc Robot code). Facing is `$0528` bit 6; `$0390` is the Y screen (MM4 deletes an object whose $0390 != 0). Art/music generators: `tools/madforest_{gfx,stage}.py`. Open: whip has no visible sprite; Mad Forest music not ported (see docs/ACTIONS.md).
- Grasstown rain/water (2026-12-18): `hack/grasstown_fx.asm`. Rain is BG CHR bank cycling (bank $7A copies in CHR units 8-15). Water patterns $FA-$FF go through $0780 only when $19 and $1A are both 0. Screen_Off ($3E:C369) runs RAM `Split_ScreenOff` first. Enemies follow MM4's Toad spawns (`tools/grasstown_enemies.py`). Plains scroll needs $69/$6A = $FC/$FD (SPLIT_IDX >= 9).
- Grasstown enemy AI (2026-12-18): `hack/grasstown_roster.asm` is a port of CSE2 ActNpc026/028/031/035/094/095/103/104 (50->60 Hz scaling rules and deviations in docs/GRASSTOWN_ROSTER.md); CS state in $7D00-$7E81. Checks: verify_grasstown_enemies, verify_grasstown_roster (Mesen).
- Misery stage now uses Claude's Grasstown conversion (`tools/grasstown_reskin.py`), with visibility/rain/enemy integration in `hack/grasstown.asm` and source art/spawns in `tools/grasstown_enemies.py`. Banks58/59 BG/music,5A/5B intro,5C-5E stage enemies/weather. New checks: `tools/verify_grasstown.py`, `tools/verify_grasstown_enemies.py`; legacy verify_misery_stage forwards to the former. Every stage enemy/subboss is now Cave Story content; health pickups and boss trigger retained. Keep rain/wind (user). See docs/MISERY_STAGE.md for adaptations and verification limits.

- Approved Shovel Knight art/animation is now in the runtime via per-room data
  $64-$6D and CHR $6E-$72 (`tools/plains_runtime_art.py`). Clouds/grass/ladders/
  hazards/gates are exact; excess soil/forest patterns are merged as documented
  in docs/PLAINS_SCENERY.md. Waterfalls animate through four NMI-queued patterns.
  Legacy $51/$52 backgrounds reclaimed. Continuous protected opening-to-clear now passes; see docs/PLAINS_ROUTE.md for exact coverage.

- Enemy/arena update: docs/SHOVEL_STAGE_ENEMIES.md, docs/GRASSTOWN_ROSTER.md,
  docs/BOSS_ARENA_ENTRANCES.md. Plains has four series enemies (green Blorb);
  Grasstown now adds Mannans/Jellyfish/hanging bats/Kulala. Bank60=Plains CHR,
  61=arena entrance sprites,62/63=Grasstown sets. New AI5C:A900 avoids the
  physical weather entry at8800/A800. Expanded Grasstown survival route passes
  with20HP. Misery's scanline check now passes at13 (limit14) with compact8x8 bats/rings
  and lossless body packing (`tools/test_misery_packing.py`). Arena Misery is
  combat-size; Shovel faces Quote.

- **Latest user direction for Claude (2026-10-31):** read the current section of
  docs/HANDOFF_GPT.md. Rewrite/optimize as needed, including removing unused MM4
  assets/code after checking shared dependencies. Confirmed roster: Misery,
  Shovel Knight, Mario, Mega Man replacing Samus, Excitebike racer, Billy Lee
  (Double Dragon II), Trevor Belmont (Castlevania III). New fights/slots are
  planned, not implemented. Reference: cyneprepou4uk/NES-Games-Disassembly.
  Boneclang approach/slash functionality is corrected; Divedrake's source-based
  rewrite remains blocked on reference review (YouTube/Fandom proxy403).

- **Native Plains enemy cleanup (2026-11-02):** removed13 hostile map5C/6B/72
  spawns accidentally preserved as pickups. Only real C1 pickups56/5A/7C and
  boss-entrance trigger79 remain native. Spawn arrays/indices always regenerate
  without the source ZIP; committed art remains intact. Release SHA1
  3e04271c24f45cbaedba9dffd3b765e053f153da. Protected opening-to-clear and
  unprotected opening-to-living-boss (18HP) pass in Mesen. The helper now passes
  Mesen its explicit timeout instead of inheriting the100-second default.
