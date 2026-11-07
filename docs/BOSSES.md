# Boss designs and current roster

Current roster revision (user confirmed 2026-10-31): Misery, Shovel Knight and Mario
stay; Mega Man replaces the planned Samus fight. Add Excitebike racer, Billy Lee
(Double Dragon II) and Trevor Belmont (Castlevania III), with reference source at
https://github.com/cyneprepou4uk/NES-Games-Disassembly. New fights/slots and their
progress/reward changes are pending. The Samus design below is historical and
superseded. See `HANDOFF_GPT.md` for current implementation and resource constraints.

Historical four-boss plan (user, 2026-10-30): Shovel Knight (done, `hack/shovel.asm`), Misery
(Toad Man's slot), Mario (Pharaoh Man's), Samus (Skull Man's). Same integration as
Shovel Knight: the native boss object keeps MM4's spawner, HP bar (31), weapon damage,
hurt immunity, defeat and reward pipeline; only its AI bank/pointer, sprite bank and
arena sprite set change.

| Boss | MM4 slot | object type | arena sprite set | AI bank | sprite tables / tiles |
|---|---|---|---|---|---|
| Misery | Toad (stage 1, room 12) | `$8D` | `$2E` (bank `$29`, only Toad's arena) | `$56` | `$57` / `$55` |
| Mario | Pharaoh (stage 3) | `$84` (and his fireballs) | `$2C` (bank `$29`, Pharaoh's arena, rewritten) | `$5B` | `$55` / `$55` |
| Samus | Skull (stage 7) | `$71` | (tbd) | (tbd) | (tbd) |

Projectile object types: the cut bosses' own types are free (their stages only run in
test fixtures and their fights never start): Bright `$8B`/`$8C`, Ring `$75`/`$76`,
Dive `$7C`/`$7D` (Dust's `$79`-`$7B` avoided: Drill's enemy list also uses id `$79`).
Dust's `$7A/$7B` are now allocated to Grasstown's Critter/frog and bat AI in bank
`$5C`, with sprite bank `$5D`, tiles `$5E`, and map IDs `$89/$8D/$8F`.
Bank `$3A` tables: AI bank `$85B3`+type, init pointer `$8683`/`$8753`+type, contact
damage `$8413`+type; sprite bank `$3EDFFA`+type (crosses into bank `$3F`).

## Misery (done: all attacks; CSE2 `NpcAct240.cpp` ActNpc247-252, ActNpc279)

Code `hack/misery.asm` (bank `$56`), art `tools/misery2chr.py` -> `hack/gen/misery_gfx.asm`
(tiles bank `$55` via Toad's arena sprite set `$2E`, sprites/anims bank `$57`).
Check: `python3 -I tools/verify_misery.py [cycle] [bats] [fair] [clear]` (Mesen, all pass).

| Type | Object | Contact | Shootable |
|---|---|---|---|
| `$8D` | Misery (Toad's type) | 4 | in hover/lightning; not while charging, attacking or vanished |
| `$8B` | orb, aimed, 3 px/frame, bursts of 5 | 3 | no |
| `$8C` | teleport sparkle | 0 | no |
| `$75` | bat: orbits 40 px out, launches at Quote (1.5 px/frame) on her next teleport | 2 | yes (1 HP) |
| `$76` | lightning ball: drifts to Quote's x, flashes 12 frames above him | 3 | no |
| `$7C` | lightning bolt, falls 6 px/frame | 4 | no |
| `$7D` | falling block from 64 px above Quote, lands with a screen shake | 4 | no |

States: 0/1 hover (240 frames or 4 HP), 2/3 charge (36), 4 orb burst (36) or, every 3rd
cycle, 7 falling block (36), 5/6 teleport (60; sparkles at the destination 16 frames
before she appears; never within 48 px of Quote), then 8/9 lightning (86 frames, a ball
every 29) when Quote is over 112 px away, else hover. Bats: 2 at <= 21 HP, 4 at <= 11
(Cave Story 340/180 of 500); only when none are left (at most 4 alive).

MM4 adaptations (user, 2026-10-30: "don't make it too easy, just make sure she isn't up
at the ceiling"): hover y 136 and teleport y 128-144 (a full jump peaks at y 131), hitbox
`$01` (19x16; Toad's `$23` was 36x18), contact 4 (Toad 8, CS 1), Cave Story's
not-shootable windows kept on top of MM4's 48-frame hurt immunity, orbs at Cave Story's
speed (3 px/frame at 60 fps) and 3 damage, one palette for orbs/balls/bats/sparkles
(sprite width), fixed teleport shuffle (`Misery_TeleX/Y`) instead of Cave Story's random.
Contact damage lives in two tables: MM4's `$3A:$8413+type` and this hack's
`Reward_ContactDamage` (`$49:$9E00+type`, what actually applies). Weapons can only hit
types with a nonzero `$20:$B700+type` (the table every weapon uses here; bats 1, her projectiles 0).
Art changes (user): no second charge-flash frame (column 5 of the preview).

Current packing (2026-10-31): body poses retain every source pixel/colour, with
idle rows reduced to at most three sprites. Ring/flying bats are an explicit NES
adaptation to one 8x8 sprite apiece, with matching smaller bat collision boxes.
The original four-bat count, immediate launch behavior and other attack cadence
remain. Timing-stagger experiments were removed. The complete set uses 54 tiles
instead of 77, and the measured low-HP Mesen peak is now 13 (limit 14), PASS.
This reduces crowding; it does not remove the NES eight-sprites-per-line limit.
`test_misery_packing.py` checks body pixels independently against CSE2 and compact
bat/mirror/transparent-tile contracts. The select intro stays 2x (peak 7); the
arena sequence now uses combat-size poses. Boss music remains Eyes of Flame.

Projectile death regression: type $75 inherited Ring Man's death-response object
$77, which triggered boss defeat when a bat was shot. All six reused projectile
types now select ordinary enemy death. Misery's own $8D -> $77 stays intact. The
Mesen `projectiles` case checks real collisions with all seven weapons.

Boss health is now 31 (five-bit maximum, user request). The native common entrance,
intro completion, phase/refight resets and proportional bar support it; the player
retains 28 HP. Wily phases each have their own 31-HP pool. Full fortress traversal
has not been validated.

## Mario (done: Fire Mario, user 2026-11-07 "it'll be fireball mario")

Code `hack/mario.asm` (bank `$5B` `$A400`), art `tools/mario2chr.py` -> `hack/gen/mario_gfx.asm`
(tiles `$55:$8400` loaded to sprite tiles `$A0`+ by Pharaoh's arena set `$2C`; sprites, offsets
and animations in sprite bank `$55`). SMB3 source: `captainsouthbird/smb3` (SMB3_DIR).
No Mario boss exists in SMB3: an original fight from his SMB3 moveset and physics.
- Art: SMB3's own Fire Mario frames (PRG029 SPPF_Table, CHR page `$54`+offset, PowerUp_Palettes
  Fire `$27 $36 $16`), his fireball (PlayerFireball_Pats from sprite page `$04`, 4 frames with
  SMB3's flips, palette `$17 $27 $36`). Animation ids `$39`-`$40` (never 0: MM4 neither draws
  id 0 nor counts down the hurt blink then).
- Physics (SMB3 PRG008, 1/16 px/f): walk `$18`, run `$28`, jump `-$38` minus Player_SpeedJumpInc,
  gravity +5 (+1 while rising faster than `-$20`, a full jump), fall cap `$40`. Collision is
  Mario's own, against the arena's floor table `Mario_ArenaFloor` (columns 0/15 walls, the stepped
  hump): MM4's terrain movers `$F0F8`/`$F3ED` cost ~25% of the frames in lag (Mesen: 30% lag,
  so SMB3's arc ran at ~70% speed; own collision: 5%, Misery's fight 3%).
- Fireballs: SMB3's player fireball (3 px/f, Y +3 at the throw, +1 every 4 frames to 4, bounce
  at -3, pop on a wall), type `$84` with their own AI pointer, not shootable; at most 2 on
  screen (SMB3's limit), 3 below half HP. Floor bounces use the arena's floor table.
- Fight: decide (random, MM4's `$E4/$E6`) between running at Quote (jumping a step or when
  within 40 px: a stomp) and standing to throw a burst (2 fireballs, 16 frames apart).
  Below half HP (16 of 31): run speed, bursts of 3, a fireball at the top of every jump.
- Presentation: arena entrance and stage-select intro (type `$DC`, sprite bank `$55`, intro set
  `$1B` loads his tiles) use his anim `$47` (falls in, stands); intro palettes stage 3.
- Power-down (user, 2026-11-07): the first lethal hit leaves him at 1 HP and starts the
  SMB3 shrink (big/small flicker, anim `$48`, immune, form byte `$0510` bit 7); his bar refills
  to 31 as Small Mario (SMB3 small frames, palette `$16 $36 $0F`, no fireballs). If he isn't
  beaten within 900 frames (`$04C8` x4) he grows back into Fire Mario (palette restored, form 2)
  and the next lethal hit is final. Damage guard `Mario_Guard` in bank `$46` (Doc_HealGuard's
  type branch).
- Fireballs copy Mario's facing `$0420` (they sometimes flew the wrong way when he turned in
  the throw frame).
- Sounds (user, 2026-11-07: "mario lacks his sound effects"): SMB3's own jump, fireball, bump
  (a fireball hitting a wall, PRG007; the arena's side walls now pop fireballs too), pipe
  (power-down) and power-up, as sound ids `$47`-`$4B` (`tools/mario_sfx.py` ->
  `hack/gen/mario_sfx.asm`). MM4's sound-effect records reach the registers only on frames that
  read no new record (2 frames per change at least), too coarse for SMB3's hardware sweeps, so a
  placeholder sound effect holds SMB3's pulse (music off it, MM4's priorities and end) while a
  hook after the driver's frame (`$1E:$8000`) replays SMB3's register writes; the real APU
  sweeps/decays as in SMB3. Priorities: jump/fire/bump 7 (Quote's buster, 8, cuts them),
  power-down/up `$15` (MM4's highest; the boss-hit sound `$29` is `$15`). Code and data in Dust
  Man's cut stage song space (track `$07`, `$1F:$A78A`; track `$07` now plays Dive's song `$05`), state `$60D1-$60D5`. Checks: `tools/test_mario_sfx.py`
  (driver output = SMB3 model, frame by frame), `tools/verify_mario_sfx.py` (Mesen: all five
  play at their triggers in the fight; pipe/power/bump streams complete).
- The approved Raccoon phase is superseded (user: Fire Mario).
- Checks (Mesen): `verify_damage.py pharaoh` (all weapons, `boss_pin` holds him on the low
  floor), fight recordings (states, fireball limits, phases), defeat sets the beaten bit.

## Samus (approved by the user, 2026-10-30)

Also original, from Metroid's moveset and sprites (the user's Metroid source):
1. Run, stop and fire arm-cannon beams (short-range Power Beam, then Ice/Wave later).
2. Missiles (Metroid's missile sprite) aimed straight at Quote.
3. Morph Ball roll across the floor dropping bombs; Screw Attack jump below half HP.

## Stages and enemies (user, 2026-10-30)

"Make them actually look like the real thing visually (not even referring to layout)",
and "remove all the enemies and replace them with the enemies from Cave Story, Mario and
Samus respectively, using each game's logic". Decisions (user):
- Layouts stay MM4's; the art, palettes and backgrounds are each game's real ones:
  Misery = Cave Story's Grasstown (Toad Man's stage), Mario = SMB3 World 1 grassland
  (Pharaoh Man's), Samus = Metroid's Brinstar (Skull Man's), Shovel Knight = Plains of
  Passage redone with its real tiles (Drill Man's).
- Every MM4 enemy goes; each stage gets its own game's enemies with that game's behaviour,
  Shovel Knight's Plains included (Beeto, Blorb, Divedrake, ...).
- Order: Misery / Grasstown first, then the others.
