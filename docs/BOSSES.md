# The three new bosses: Misery, Mario, Samus

Four-boss plan (user, 2026-10-30): Shovel Knight (done, `hack/shovel.asm`), Misery
(Toad Man's slot), Mario (Pharaoh Man's), Samus (Skull Man's). Same integration as
Shovel Knight: the native boss object keeps MM4's spawner, HP bar (31), weapon damage,
hurt immunity, defeat and reward pipeline; only its AI bank/pointer, sprite bank and
arena sprite set change.

| Boss | MM4 slot | object type | arena sprite set | AI bank | sprite tables / tiles |
|---|---|---|---|---|---|
| Misery | Toad (stage 1, room 12) | `$8D` | `$2E` (bank `$29`, only Toad's arena) | `$56` | `$57` / `$55` |
| Mario | Pharaoh (stage 3) | `$84` | (tbd) | (tbd) | (tbd) |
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

Known items (wrap-up checkpoint): play-area scanline peak 15 at low HP; the existing
Mesen test limit is 14, so that check remains FAILED. Historical Pharaoh reference:
10. Lossless tile-grid packing preserves every source pixel/colour while reducing
hover/blink from 8 to 7 pieces and one flying bat frame from 4 to 3; the peak remains.
The falling block is generated stone art. Her intro now uses 2x CSE2 hover/blink/cast
poses (Mesen checked, peak 7); boss music remains the shared Eyes of Flame.

Projectile death regression: type $75 inherited Ring Man's death-response object
$77, which triggered boss defeat when a bat was shot. All six reused projectile
types now select ordinary enemy death. Misery's own $8D -> $77 stays intact. The
Mesen `projectiles` case checks real collisions with all seven weapons.

Boss health is now 31 (five-bit maximum, user request). The native common entrance,
intro completion, phase/refight resets and proportional bar support it; the player
retains 28 HP. Wily phases each have their own 31-HP pool. Full fortress traversal
has not been validated.

## Mario (approved by the user, 2026-10-30)

No Mario boss exists in SMB3, so this is an original fight built from his SMB3 moveset,
using SMB3's own sprites (`captainsouthbird/smb3` CHR, Super/Fire Mario):
1. Run and jump toward Quote (SMB3 run speed / jump arc), stomp landing.
2. Fire Mario: bouncing fireballs (SMB3's fireball, bouncing along the floor), 2-3 in
   a row.
3. Below half HP: Raccoon tail spin when close, and a flying jump across the arena.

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
