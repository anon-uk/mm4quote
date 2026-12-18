# Shared handoff for Claude and Codex

**Latest (2026-12-18):** the open task list is [HANDOFF_ANTIGRAVITY.md](HANDOFF_ANTIGRAVITY.md).

**Current Mega Man task:** read [the native AI handoff](DOCROBOT_NATIVE_AI_HANDOFF.md)
first. It records the latest user requirement and the verified playable
baseline. The older work sections below provide historical context.
The Plains cleanup ROM (SHA1 `3e04271c…`, see “Pending ROM delivery” below) was
delivered to the user directly in chat by Claude on 2026-11-05; GitHub Releases
refuse creation from Claude Code sessions (HTTP 403 by session policy). Rules
still apply.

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
   clears `$0468-$0510`; the boss intro wait now uses `$BF & $1F == 31` (`QBOSS_MAX`).
6. **Bank/space map** before adding code: `$46-$49` weapons/menu/rewards,
   `$4D-$4F` Shovel Knight, `$50` Plains hooks/water animation, `$53` Strike the
   Earth + Shovel intro sprites, `$54` Shovel intro tiles, `$55-$57` Misery,
   `$58` Grasstown BG, `$59` Grasstown music, `$5A/$5B` Misery select intro,
   `$5C-$5E` stage enemies/rain, `$60` Plains enemy CHR, `$61` shared arena entrance
   sprites, `$62/$63` expanded Grasstown CHR, `$64-$6D` Plains room data,
   `$6E-$72` Plains room CHR. Reclaimed `$51/$52` are filled $FF; `$73-$7D` remain
   free (always byte-scan before reuse). Graphics sets $5B-$5F are occupied.
   Fixed bank `$3F` is full around `$E255-$E261`: the horizontal stub uses a
   four-byte LDA/BNE, Shovel's stub starts `$E259`, native RTS at `$E261` survives.
7. **Allocated cut-boss types:** Dust `$7A/$7B` now run Grasstown's enemies (avoid
   `$79`). Bright/Ring/Dive types are Misery's projectiles. Do not reuse these for
   other bosses/stages. Empty map IDs `$89/$8D/$8F` and sprite set `$5F` are also
   allocated to Grasstown. Types `$D0+` cannot have AI (tables end at $CF).
8. Commit as `git -c user.name="anon-uk" -c user.email="david.h56@proton.me"`, small
   commits, push to `main`. No model IDs in commits.
9. Historical approvals recorded by Claude in 648fe3a (Samus superseded below): Mario/Samus fights approved as
   written in `docs/BOSSES.md`; stage targets are Grasstown, SMB3 World 1, Brinstar
   and Plains of Passage, with MM4 routes retained. Every stage uses enemies from
   its own series with their behavior; Grasstown first. Ask before further design
   decisions when needed. The user now explicitly authorizes routine rewrites and
   optimizations without repeated permission. Keep rain in Grasstown.

## Historical state (superseded where the current section differs)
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

## Active user-authorized work — handoff for Claude (2026-10-31)

The user explicitly asked to let Claude know about the following and authorized
rewriting code and removing unnecessary Mega Man sprites/code wherever useful
for stability, optimization and room for new bosses. Preserve shared movement,
collisions, saves, native routes, CAPCOM text and all approved gameplay unless a
specific replacement is needed. Routine implementation choices need no repeated
permission. Do not equate a state-transition fixture with faithful enemy AI.

Confirmed roster: Misery and Shovel Knight stay; Mario stays; **Mega Man replaces
Samus**. Add the **Excitebike racer**, **Billy Lee (Double Dragon II)** and **Trevor
Belmont (Castlevania III)**. User confirmed those exact identities. Reference repo:
https://github.com/cyneprepou4uk/NES-Games-Disassembly . Seven bosses total. Slot,
AI-type and bank allocation for new fights is not implemented yet; keep existing
Misery projectile/enemy allocations safe when restoring formerly cut slots.

Implementation changes in this work (publication status below):
- Approved Plains art is installed through per-room data banks $64-$6D and CHR
  $6E-$72. Clouds, full grass caps, ladder gaps, hazards and brown native gates
  are protected exactly. Only excess soil/forest variation is merged. Cave rooms
  and boss corridor are pixel-identical to the approved reference. Native route,
  collisions, checkpoints, spawns and gate tables are preserved. Full-room CHR
  reloads cover initialization, checkpoints, menu, vertical/horizontal transitions
  and boss doors. Background pans go dark until target palette restoration.
- Four-pattern cave waterfalls animate coherently through MM4's NMI queue.
  $50:$8800 code; $50:$8C00 IDs; $50:$9000 frames. Reserve SRAM $60B0/$60B1 for
  tick/phase and $60B2 for pending horizontal palette restoration. Music starts
  at $6100 and must remain untouched. Legacy background banks $51/$52 reclaimed.
- Misery arena entrance now uses combat-size poses with the select sequence and
  timing; stage selection remains 2x. Shovel's arena entrance is mirrored toward
  Quote. Other native arena animations are unchanged.
- Misery's lossless body packing plus compact 8x8 ring/flying-bat art reduces
  77 tiles to 54. Idle rows use at most three sprites. Matching compact bat
  hitboxes are installed; four bats and immediate launch behavior remain.
  Stagger/wait experiments failed and were removed. Low-HP Mesen scanline peak
  is 13 against the unchanged limit 14, PASS; hardware flicker can still occur.
  `test_misery_packing.py` independently checks body pixels against source art.
- Boneclang's 72-pixel trigger stopped it outside melee range; corrected to 22,
  facing Quote continuously at 0.75 px/update. The slash now uses a wider box
  than its thin walking body. `verify_boneclang_encounter.py` observes natural
  approach and actual two-HP slash damage after initial corridor setup, without
  ongoing health, position or enemy-state writes. This proves function, not
  original-game timing/difficulty fidelity.
- **Divedrake remains unfinished.** User specifically rejected current AI and
  requested watching a Plains of Passage playthrough. No such video was watched;
  its old prototype AI is unchanged. State fixtures are not proof of fidelity.
  YouTube and Fandom reads return HTTP proxy 403. A supported network-only draft
  was saved, preserving presets and adding YouTube/video CDN/wiki domains:
  `4038d5a4-09cc-47e2-882e-973f43e1a1ad~cecfgdraft_6ad780b14f8481a3b02a6fe7021ddfb3`.
  It requires review/save **and environment publication** before activation;
  saving a draft does not change running policy. Do not bypass network policy.
- Read-only reference checkout for upcoming bosses:
  `build/references/NES-Games-Disassembly`, commit
  `df2c8e55e7f13e5792482527db9e7c9e4a84c6e1`, sparse directories Castlevania 3,
  Double Dragon II and Excitebike. Source files are present; none of its binaries
  or scripts were run and no new boss source was copied into the hack yet.

Next priorities for Claude:
1. Finish source-checked Divedrake behavior when reference access is available.
2. Plan/implement the confirmed seven-boss roster, stage select, rewards and
   save/progress migration together. Current game still has four selectable slots;
   Samus's planned fight is superseded, not a completed Mega Man replacement.
   Restoring slots must not collide with reused Bright/Ring/Dive/Dust actor IDs.
3. Continue targeted tile/scanline/CPU optimization with measurements; remove
   unused MM4 assets/code after checking callers and shared dependencies. User
   authorizes deeper rewrite if needed; no mapper/header rewrite is yet made.
4. Record a continuous Plains opening-to-clear route, then extend fortress/full
   game verification. Existing checkpoint fixtures do not establish those runs.

All guest stages must use enemies from their own series. Keep Grasstown rain,
its native Toad route and approved On to Grasstown arrangement; keep Plains'
native Drill route, selected clouds, brown native gate and approved music.
The user's final request here is to make all this available to Claude through
this repo. No external Claude message has been sent or claimed.

Validation for this checkpoint:
- Reproducible ROM SHA1: `7d3b3794f4d79b1ee7658533383803e611e1203c`.
- CPU packing/spritebank/Shovel/save/music/weapons/rewards and unchanged vanilla
  checksum pass. Mesen Misery, both arena entrances, Boneclang natural encounter,
  Plains scenery/water/checkpoints/transitions/gates and stage actors pass on
  those exact bytes. Broader integration Shovel/damage/rewards/bossbar/select/
  Grasstown/protected-route checks also passed before the final small cleanup.
- Current game still has four selectable bosses. Divedrake source fidelity,
  continuous Plains traversal and full fortress/game regression remain open.
- Final all-stage startup/core cross-emulator regression passes on the exact
  SHA1 above. Packaged ROM: `build/releases/mm4quote-scenery-fixes-2026-10-31.nes`.
  ROMs remain excluded from Git; regenerate with `./build.sh` on a fresh checkout.

Publication: implementation and this handoff committed as `3343e9d`, pushed to
`origin/main` (fast-forward from `b932c8f`). The following documentation-only
commit records that result. Divedrake and new roster work remain pending.

## Smaller-detail follow-up (2026-10-31)

The user asked to continue small details and asked whether the Shovel Knight
stage change was finished. The scenery change is installed and verified;
Divedrake's rejected AI and continuous opening-to-clear route remain unfinished.
This pass corrects Boneclang's wind-up/swing poses and foot anchoring, while
preserving attack timing/damage. Lossless enemy packing reduces outdoor CHR
94->75 and fits the extra cave swing in 81 patterns (previously82). No pose exceeds its
original source-grid scanline pressure. New `test_shovel_enemy_packing.py` checks compiled
pixels against the source ZIP in both facings; the natural Mesen encounter also
checks the animation sequence and hitbox recovery. Preview-only blue corruption
in `runtime-atlas.png` is corrected: it now matches the independent ROM decode.
See SHOVEL_STAGE_ENEMIES.md for details and ACTIONS.md for final validation.

Validation for the detail pass: CPU spritebank/weapons/Shovel + unchanged vanilla
checksum PASS; Mesen natural Boneclang, all four actors, scenery/checkpoints/
menus/transitions/water/gates, Shovel boss/all seven weapon clears, and Grasstown
visibility/rain/music/arena regression PASS. Source-pixel/colour/facing/row checks
PASS. Rebuild without uploaded source variables reproduces SHA1
`85be1093d76ecd5402782fe7e781359ddc84f393`. Updated ROM:
`build/releases/mm4quote-stage-polish-2026-10-31.nes`. Earlier releases are intact.
Divedrake behavior and full opening-to-clear coverage remain pending.

Detail-pass publication: implementation committed and pushed as `2932b88`;
the following documentation-only commit records the successful fast-forward.


## Continuous Plains route audit (2026-11-02)

Supersedes the earlier missing continuous-route coverage for the specific
protected run below. Gameplay/ROM bytes are unchanged.

- `python3 -I tools/verify_plains_route.py --clear` now plays all23 native
  screens/all ten rooms from the opening, both doors, the31HP Shovel Knight
  fight and native clear/reward path in Mesen: PASS. Only HP is held at28;
  no post-initialization positioning, checkpoints, progress, enemy, weapon,
  level/ammo or Booster-fuel writes. Starting Polar Star retained.
- The old `verify_drill_reskin.py` / `drive_plains.py` entry points now invoke
  this audit instead of the missing JSON/retired map/bank52 assumptions.
  `--survival` disables every health write, including the common door helper.
  `--clear` adds the fight and rewards. See PLAINS_ROUTE.md for exact scope.
- Each test uses a unique ROM basename to isolate Mesen battery saves. Logs,
  screenshots and hashed travel-input recordings stay under ignored build/.
  Mesen Result now retains stderr for diagnosis; prior callers remain valid.
- First formal run exited255 after defeating the boss, before the reward read.
  It was not a pass and had no captured stderr. A subsequent complete protected
  run passed. No gameplay fix or known cause of that earlier exit is claimed.
- Vanilla checksum still matches MM4(U). Patched SHA1 remains
  85be1093d76ecd5402782fe7e781359ddc84f393.
- Divedrake source fidelity, human difficulty, alternate weapons/routes and
  fortress/full-game coverage remain open. No Divedrake AI change was made.
  The web reader can now read its wiki page (secondary lead); no requested
  gameplay video was viewed. Seven-boss implementation remains pending.


## Native enemy cleanup and release (2026-11-02)

User explicitly requested removing leftover Mega Man enemies from Shovel Knight's
stage, providing the ROM and pushing changes. This section supersedes the old
claim that the earlier conversion had removed every native attacker.

- Fixed the pickup whitelist: map5C/6B/72 were hostile objects8E/A1/B0, not
  pickups. Removed13 native spawns (five cave, five outdoor, three ladder-room).
  Real C1 pickups56/5A/7C and B8 entrance trigger79 stay at exact original
  coordinates. Four converted Shovel Knight species, terrain and routes stay.
- Spawn arrays and all48 per-screen indices now regenerate even without the
  untracked source-art ZIP. Existing committed CHR/poses are retained. All ten
  room banks receive identical cleaned spawn tables via the normal postprocessor.
  Independent ROM tests classify retained native objects by their actual spawn
  type, compare genuine pickups/trigger with vanilla, and check every room copy.
- Clean-source rebuild reproduces SHA1
  `3e04271c24f45cbaedba9dffd3b765e053f153da`. Packaged exactly those bytes as
  `build/releases/mm4quote-plains-enemy-cleanup-2026-11-02.nes` plus SHA1 sidecar.
  ROMs and uploaded source assets remain excluded from Git.
- Final continuous Mesen `--survival` PASS: all23 screens/ten rooms and both
  doors, zero unconverted live attackers, living31HP Shovel Knight, Quote18HP.
  No health, positioning, progress, enemy-state, weapon/level/ammo or fuel writes
  after initialization. Starting Polar Star retained. The controller uses actual
  cave Booster fuel and explicit ladder-room platform landings.
- Final protected `verify_drill_reskin.py --clear` PASS: same route/hostile
  audit, actual2639-frame starting-Polar-Star fight and native clear/Whimsical
  Star reward `[117,2]`. Only HP held at28. Boss-fight survival remains open.
- All four actor/CHR/state fixtures and real Polar Star enemy death PASS;
  independent spawn/pickup/room-copy checks, all23 scenery/control checks,
  spritebank/rewards/save/music/weapons/Shovel CPU suites and vanilla checksum
  PASS. Core all-stage/cross-emulator regression PASS: all eight vanilla and patched
  stage startups land at28HP;85-frame walking/jumping/firing cross-check matches.
- Earlier silent Mesen255 exits were its own100-second default test-runner
  deadline, verified against upstream2.1.1 CommandLineHelper/TestRunner source.
  Python's timeout did not extend it. Run.go now passes --timeout from its
  caller budget, with5 seconds for shutdown, and retains stderr. No gameplay
  fix was involved. Details and source links: PLAINS_ROUTE.md.
- Divedrake's source-faithful behavior, alternate routes/weapons, human
  difficulty, new seven-boss implementation and fortress/full-game coverage
  remain pending. No Divedrake AI change was made.

Publication: implementation/tests/current handoff committed as `bfca2f8` and
pushed to `origin/main` (fast-forward from38b4764). This following
documentation-only commit records the successful push. Packaged ROM SHA1 stays
`3e04271c24f45cbaedba9dffd3b765e053f153da`.


## Pending ROM delivery — GitHub Releases (2026-11-02)

### User request and actual delivery status

The user could not access the `/workspace/...` ROM link. Do not repeat that path
as a user-accessible download or claim the ROM has been delivered. The chat's
`/codex/browser/projectless/0001-lets-continue-our-work/output` directory does not
exist in this managed executor; its root filesystem is read-only, so it could
not be created even with an additional filesystem grant.

Dropbox was suggested but not confirmed connected. Google Drive was subsequently
marked installed, but no Drive upload tools were exposed at the time of checking.
No ROM was uploaded through either service. The user then explicitly requested:
**“look can you just push it to github releases”**. GitHub Releases is the chosen
delivery route; publishing the prepared ROM as a release asset is authorized.
Keep the binary out of Git commits. Do not restart plugin suggestions or ask again
for the already granted release-publication authorization.

**No GitHub release or release asset has been published.** Source pushes are not
ROM delivery. The repository is private; the connected GitHub metadata tool
confirmed admin/push permission. Source implementation `bfca2f8` and publication
record `b9e1dfc` were successfully pushed to `origin/main`. Later handoff-only
commits do not change the tested ROM or its release target.

### Prepared artifact and validation

- Repository: `anon-uk/mm4quote`; checkout: `/workspace/mm4quote`.
- ROM: `build/releases/mm4quote-plains-enemy-cleanup-2026-11-02.nes`.
- Sidecar: the same path with `.sha1` appended; file size: 1,048,592 bytes.
- Required SHA1: `3e04271c24f45cbaedba9dffd3b765e053f153da` (rechecked when
  preparing this handoff). The build output matches the packaged release.
- Immutable release target: `b9e1dfc9663a6e1298d04479f15534eb69db6d1c`.
- Proposed tag: `plains-enemy-cleanup-2026-11-02`; its remote Git tag was absent
  when checked. Recheck release/tag state before creating anything on resumption.
- Durable prepared release body:
  `docs/releases/plains-enemy-cleanup-2026-11-02.md`.
- Current scratch preparation also exists at `work/github-release-notes.md`
  and `work/publish-github-release.sh`; these are untracked and must not be
  assumed to survive a fresh checkout. Use the durable notes and command below.
- Gameplay/tests are complete for the documented scope: all 13 native enemy
  spawns removed; Mesen survival to the living boss with 18 HP; protected full
  clear/reward path; live hostile audit, four actor fixtures, scenery/control
  checks, CPU suites, vanilla checksum and core Mesen/cynes regression pass.
  No new gameplay changes or test reruns are needed solely to upload these exact
  bytes. If the artifact is missing, rebuild and require the same hash before
  upload. Never report a new test run unless it actually happened.

### Current blocker and next action

`gh release list` and later `gh release view` both failed with
`Post "https://api.github.com/graphql": Forbidden`. The latest retry after the
user asked “ok how about now” still failed. The runtime status reported current,
enforced networking, with only `tssf.gamemusic.ca` added to the package-manager
preset hosts. `api.github.com` and `uploads.github.com` were still absent from
the running policy. Git pushes to `github.com` work; release API/upload access
does not. No release creation was attempted after the denied reads.

The user was asked to allow `api.github.com` and `uploads.github.com` and
apply/publish that configuration to the active environment. Do not assume a saved
draft, an affirmative chat reply or an installed plugin changes running policy.
Use the environment-status tool and an actual `gh release view` retry to confirm.
Preserve the proxy; do not bypass network policy or inspect credential values.
`gh auth status` also reported an invalid `GH_TOKEN` while API access was denied;
that is not proof that the configured credential is missing or invalid, because
it may be a proxy placeholder. Reassess real authentication after network access
works. The GitHub connector can read repository metadata but currently exposes
no release-creation or binary-upload operation.

When access works, inspect the release first. If it exists, inspect its assets
and reuse it without duplicating or overwriting unrelated assets. If absent,
run from the repository root:

```sh
set -eu
(cd build/releases && sha1sum -c mm4quote-plains-enemy-cleanup-2026-11-02.nes.sha1)
gh release create plains-enemy-cleanup-2026-11-02 \
  --repo anon-uk/mm4quote \
  --target b9e1dfc9663a6e1298d04479f15534eb69db6d1c \
  --title 'Plains enemy cleanup — 2026-11-02' \
  --notes-file docs/releases/plains-enemy-cleanup-2026-11-02.md \
  build/releases/mm4quote-plains-enemy-cleanup-2026-11-02.nes \
  build/releases/mm4quote-plains-enemy-cleanup-2026-11-02.nes.sha1
```

Verify the published release and both asset names/sizes, then return the actual
GitHub download URL to the user. Do not invent the URL or claim success before
GitHub confirms the upload. Log the result here and in ACTIONS.md.

After delivery, gameplay priorities remain Divedrake source fidelity, the approved
seven-boss implementation, alternate routes/weapons, human difficulty and full
fortress/game coverage. Boss-fight survival without health protection is still
unverified. The user asked to keep using NES Workbench when needed.
