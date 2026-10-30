# The three new bosses: Misery, Mario, Samus

Four-boss plan (user, 2026-10-30): Shovel Knight (done, `hack/shovel.asm`), Misery
(Toad Man's slot), Mario (Pharaoh Man's), Samus (Skull Man's). Same integration as
Shovel Knight: the native boss object keeps MM4's spawner, HP bar (28), weapon damage,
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
Bank `$3A` tables: AI bank `$85B3`+type, init pointer `$8683`/`$8753`+type, contact
damage `$8413`+type; sprite bank `$3EDFFA`+type (crosses into bank `$3F`).

## Misery (faithful to Cave Story: CSE2 `NpcAct240.cpp` ActNpc247-252)

Source art: `CSE2/game_english/data/Npc/NpcMiza.pbm` (16x16 frames; in the repo).
Cave Story HP 500 -> MM4's 28: thresholds scale (340 -> 19, 180 -> 10).

Cycle (Cave Story frames are 50 fps; NES timings x1.2):
1. Hover (act 100-101): faces Quote, bobs toward a target height (accel 0x20, max
   1 px/frame), shootable. Lasts 240 frames, or ends early after 4 HP lost (CS: 80).
2. Charge (110-111): stops, not shootable, flashes frames 5/6 for 36 frames.
3. Attack: 2 of every 3 cycles a burst (112): every 7 frames an aimed dark orb (CS 248,
   speed 4 with +/-4 degrees spread) for 36 frames = 5 orbs; every 3rd cycle (113) a
   large block falls from 64 px above Quote (CS 279).
4. Teleport (150-151): vanishes, energy-shot sparkles left/right at the old spot, 50
   frames later sparkles at a random spot (x tiles 9-31 of the room, y 5-7 -> arena x
   32-224, y 80-112) and she reappears there.
5. If Quote is more than 112 px away: lightning (160-161) - three homing lightning
   balls (CS 250: drift toward Quote's x, strike when above him with a falling
   lightning bolt, CS 251), one every 29 frames; else back to 1.
6. Bats (252): at <= 19 HP two orbit her (opposite phases), at <= 10 HP four.

Damage to Quote (Cave Story values on this hack's 28 HP scale, to tune): orb 4, block 6,
lightning 6, bat 2, contact 2.

Milestones: (1) art + hover/charge/aimed burst/teleport cycle; (2) falling block,
lightning balls and bolt, bats; (3) Mesen verify script like `verify_shovel.py`.

## Mario (proposal - awaiting the user's OK)

No Mario boss exists in SMB3, so this is an original fight built from his SMB3 moveset,
using SMB3's own sprites (`captainsouthbird/smb3` CHR, Super/Fire Mario):
1. Run and jump toward Quote (SMB3 run speed / jump arc), stomp landing.
2. Fire Mario: bouncing fireballs (SMB3's fireball, bouncing along the floor), 2-3 in
   a row.
3. Below half HP: Raccoon tail spin when close, and a flying jump across the arena.

## Samus (proposal - awaiting the user's OK)

Also original, from Metroid's moveset and sprites (the user's Metroid source):
1. Run, stop and fire arm-cannon beams (short-range Power Beam, then Ice/Wave later).
2. Missiles (Metroid's missile sprite) aimed straight at Quote.
3. Morph Ball roll across the floor dropping bombs; Screw Attack jump below half HP.
