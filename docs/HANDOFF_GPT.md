# Handoff to GPT/Codex - STRICT INSTRUCTIONS (Claude, 2026-10-30)

Read this whole file, then `CLAUDE.md`, `docs/ACTIONS.md` (last 60 entries) and
`docs/BOSSES.md` before touching anything. Log every action and its outcome in
`docs/ACTIONS.md`. These rules are not optional.

## Rules
1. **Mesen decides.** cynes (`tools/emu.py`) only for exploration. Anything you call
   "done", "verified" or "fixed", and anything before sending the user a ROM, must pass
   in Mesen (`tools/mesen.py` scripts). Report failures with their output; never claim a
   pass you did not run.
2. **Never commit ROMs** or the user's source art/NSF/sheets (Shovel Knight sheet, NSF,
   WAVs, portrait PNG, pose strip, SMB3 checkout, Metroid source). Generators keep the
   committed `hack/gen/*.asm` when their source env var is unset - keep it that way.
3. **Never change the CAPCOM text.** `tools/check.sh` must still say the vanilla build is
   identical to MM4 (U).
4. **xkas traps** (each one cost real time this session):
   - A `define` must be used as `{NAME}`. `#NAME` silently assembles `#$00`.
   - Undefined labels assemble as `$0000` silently - including a local `.label` used
     from another global label's scope. After building, scan your code bank for
     `20 00 00` / `4C 00 00` (JSR/JMP $0000).
   - `warnpc X` fails when code reaches X; an exact fit needs X+1.
   - "branch target out of bounds" gives no line: suspect long `Bxx .local`.
   - `#$5D+4` does not parse; `org $8413+$8B` style is avoided - write literal addresses.
   - An included generated file that switches `bank` leaves the PC there: put such
     `incsrc` last in a bank section.
5. **MM4 object facts** (verified): an object whose current frame is sprite 0 is deleted
   (use a transparent tile for "invisible"); `$0408` bit 6 = shootable, bit 7 = hurts the
   player, low 6 bits = hitbox index into `$F9B4`/`$F9F4`; contact damage that applies
   is this hack's `Reward_ContactDamage` (`$49:$9E00+type`), keep MM4's `$3A:$8413` in
   step; weapons only hit types with nonzero `$B700+type` in shared bank `$20` (weapons.asm); the
   boss is slot 23, its HP in `$BF` (low 5 bits) and `$0450+23`; MM4's spawn (`$F452`)
   clears `$0468-$0510`; the boss intro wait = `$BF & $1F == 28`.
6. **Bank/space map** before adding code: `$46-$49` weapons/menu/rewards, `$4D-$4F`
   Shovel Knight, `$50-$52` Plains engine/data/CHR, `$53` Strike the Earth + Shovel
   intro sprites, `$54` Shovel intro tiles, `$55-$57` Misery, `$58` Grasstown BG,
   `$59` Grasstown music, `$5A/$5B` Misery intro, `$5C-$5E` Grasstown enemies/rain.
   Additional enemy/entrance allocations: `$60` Plains CHR, `$61` shared arena entrance sprites, `$62/$63` expanded Grasstown CHR. Graphics-set IDs5B/5C/5D/5E/5F are occupied. Free: `$64-$7D` (check
   with a byte scan first). Fixed bank `$3F` has no free space left at `$E259-$E261`.
7. **Allocated cut-boss types:** Dust `$7A/$7B` now run Grasstown's enemies (avoid
   `$79`). Bright/Ring/Dive types are Misery's projectiles. Do not reuse these for
   other bosses/stages. Empty map IDs `$89/$8D/$8F` and sprite set `$5F` are also
   allocated to Grasstown. Types `$D0+` cannot have AI (tables end at $CF).
8. Commit as `git -c user.name="anon-uk" -c user.email="david.h56@proton.me"`, small
   commits, push to `main`. No model IDs in commits.
9. User approvals recorded by Claude in 648fe3a: Mario/Samus fights approved as
   written in `docs/BOSSES.md`; stage targets are Grasstown, SMB3 World 1, Brinstar
   and Plains of Passage, with MM4 routes retained. Every stage uses enemies from
   its own series with their behavior; Grasstown first. Ask before further design
   decisions when needed. User explicitly requested keeping rain in Grasstown.

## State (implementation checkpoint and verified test follow-up)
- Four-boss stage select, portraits, names, intro names, credits: done, Mesen-checked.
- Shovel Knight: boss done; intro pose done; Strike the Earth done; his stage (Drill
  reskin) loads and reaches the boss, but a full start-to-finish run is NOT verified
  (`tools/verify_drill_reskin.py` has no recorded route yet).
- Shovel Knight scenery/animation (2026-10-31): user approved the final art and
  background-waterfall loop, now saved as reproducible `plains_art_preview.py` /
  `plains_waterfalls.py` generators and images in docs/previews/plains. These are
  NOT installed in the ROM: outdoor pattern/metatile packing is unresolved.
  Runtime patch only corrects native menu restore and adds cave-specific restore;
  verify_plains_scenery.py checks all23 runtime screens, checkpoints, menu/palettes,
  both cave transitions and living boss access. Enemy conversion is now implemented; see SHOVEL_STAGE_ENEMIES.md.
  See docs/PLAINS_SCENERY.md; continuous full-route traversal is still open.
- Misery follow-up checkpoint (user requested wrap-up): Toad route retained with
  Grasstown scenery; On to Grasstown arranged and approved by ear; new source-based
  intro replaces Toad Man (Mesen selection/name/poses/stage landing checks pass).
  Ring-triggered instant kill fixed: reused projectile types no longer invoke
  native boss-death object $77. Bosses now have 31 HP (user revised 64 to five-bit
  maximum); player HP unchanged. See docs/MISERY_STAGE.md and docs/ACTIONS.md.
  Known failure: low-HP Misery scanline check still measures 15 against limit 14.
  Lossless sprite packing reduced some OAM usage but did not resolve that peak.
  The older checkpoint had no continuous stage traversal; see the integration result below. Full fortress/game regression remains unverified.
  Keep the existing shared Eyes of Flame boss theme; no new boss-song arrangement.
- Misery stage integration resumed at the user's request: Claude's conversion is
  now enabled, both sprite-priority causes addressed, visible outdoor rain retained,
  midstage graphics reload our CHR, and native stage enemies/subbosses replaced by
  Cave Story flying Critters/bats/frogs. See docs/MISERY_STAGE.md for fixtures, tests
  and explicit verification limits. Continuous opening-to-Misery traversal now passes
  in Mesen using controller-selected Blade and health protection, with native fuel,
  collisions and enemies. Its `--survival` run also passes without health writes,
  arriving with 16HP. Human difficulty and alternate routes/weapons remain open. Original checkpoint details
  above describe the prior ROM; consult the final action-log entry for latest checks.
- Mario, Samus: fights approved, implementation not started.
- The pre-existing Spur speed and Bubbler cap failures were traced and corrected in
  their Mesen test fixtures (Codex, 2026-10-30); both suites pass. Spur's source
  $1000 means 8 pixels per Cave Story update, converted to ~6.67 per NES AI update,
  not 16 pixels per frame. Samples must use the head's age and flight-ended state;
  video frames can repeat during slowdown, and the stationary trail outlives flight.
  Bubbler presses now wait for the real cooldown; its Misery damage check uses
  boss_pin at shot height, as verify_damage does. No weapon gameplay code changed.
  Observed slowdown itself is not fixed. See docs/ACTIONS.md for evidence.

## Required checks before you push anything touching bosses or the stage select
`python3 -I tools/test_{spritebank,rewards,save,music,weapons,shovel}.py`,
`python3 -I tools/verify_misery.py`, `python3 -I tools/verify_shovel.py`,
`python3 -I tools/verify_damage.py`, `python3 -I tools/verify_bossbar.py`,
`python3 -I tools/verify_rewards.py`, `python3 -I tools/test_mesen.py`.
Weapon/boss-bar tests pin Misery at floor height via `Run.boss_pin` (tools/mesen.py):
they test weapons, not her AI. Keep that fixture documented if you change it.


## Enemy/arena follow-up (2026-10-31)

- User explicitly authorized finishing, pushing and providing a ROM; green Blorb
  chosen. Plains now has Beeto, green Blorb, Divedrake and Boneclang, with ordinary
  enemy death, two96-tile sets, stage-local7A/7B dispatch and native route preserved.
- User explicitly added Grasstown regular enemies and Kulala. Mannans/Jellyfish/
  hanging bats and one31HP Kulala now join Critters/flying bats/frogs. See
  GRASSTOWN_ROSTER.md for source behavior, NES adaptations and bank ownership.
- Shared native entrance B8 now uses the approved select poses for Misery/Shovel;
  six other entrance animations preserve native art. See BOSS_ARENA_ENTRANCES.md.
- Mesen continuous Grasstown opening-to-Misery controller route and survival pass;
  survival arrives with20HP. Controller improvements avoid a ledge and generate a
  fresh jump across the next gap; they do not alter game physics or coordinates.
- Known pre-existing Misery scanline assertion remains15 against14. Approved
  detailed Plains scenery/waterfalls still preview-only, pending ROM packing.
  Continuous Plains full-route traversal and full fortress regression remain open.
- Protect5C:8800 weather entry: it aliases A800 physically. Plains AI ends before
  A800; new Grasstown roster begins A900. Shared5D sprite metadata for Grasstown
  must end before A800, where Plains metadata starts. Build guards enforce both.
