# Phase 9: boss upgrades and overheal

Implemented 2026-10-29. The user approved four +4-HP reserve capsules, two +5
missile expansions, Arms Barrier, and a three-hit Whimsical Star replenished by
EXP at a full Lv3 bar. Weapon/boss damage values and boss invulnerability are
unchanged; see [BOSS_DAMAGE.md](BOSS_DAMAGE.md).

## Rewards

| Boss | Reward |
|---|---|
| Bright Man | Life Capsule: +4 reserve capacity |
| Toad Man | Missile Pack: +5 missile capacity |
| Drill Man | Whimsical Star |
| Pharaoh Man | Life Capsule: +4 reserve capacity |
| Ring Man | Life Capsule: +4 reserve capacity |
| Dust Man | Life Capsule: +4 reserve capacity |
| Dive Man | Missile Pack: +5 missile capacity |
| Skull Man | Arms Barrier |

MM4's stage order is Bright, Toad, Drill, Pharaoh, Ring, Dust, Dive, Skull. It is
different from the order of keys in the emulator helper's stage dictionary.

Permanent upgrades derive from MM4's existing cleared-boss bitmask `$A9`, so they
cannot be farmed by replaying a boss or visiting stage select again. The original
weapon grant is skipped; Quote already owns the seven chosen weapons. The reward
screen names the capsule, missile pack, Barrier or Star. The large reward-screen portrait is now Quote, converted from the source
`MyChar.pbm` standing pose at 3x scale (48x48 cell), facing the reward text.
It uses one red/white/black sprite palette and at most six pieces per scanline.
The portrait is static; the nine native frame IDs and duration remain intact
because the transition waits for frame index 8. The screen's background, font
and transition timing remain native.

The generator stores its isolated 4-KB sprite CHR in bank `$4A`, redirects only
graphics set `$16`'s sprite load, and replaces pose IDs `$BF-$C7` in the merged
sprite bank. Other valid native animations remain covered by sprite-bank
comparison. Palette 0 is fixed to Quote's colours in all nine reward palette
records, so the old boss-weapon colour flashes do not recolour the portrait.

## Health and equipment

- Base HP remains 28. Capsules add a separate reserve, up to 16 HP. Normal contact
  damage consumes that reserve before base HP. Any damage left over reaches the
  normal hurt/death paths. Existing instant-death hazards remain instant death.
- The HUD adds a separate `+nn/nn` reserve row below the base life row, using at
  most six sprites. The existing base-life damage trail remains intact.
- Health pickups fill base HP first, then reserve. E-tanks fill both pools and
  retain MM4's per-point refill ticks. A full base and reserve cannot spend a tank.
- Stage picks and respawns refill the reserve. Ordinary teleports do not provide
  free reserve HP. Death spends remaining stars; it does not restore them.
- Arms Barrier halves EXP loss, rounding odd losses up. It does not reduce HP
  damage. A hit absorbed by a star costs neither HP nor EXP.
- Whimsical Star grants three orbiting stars. Each normal contact hit consumes
  one star and is absorbed in full, retaining the normal hurt/invulnerability
  behaviour. Collecting an EXP crystal that fills an equipped weapon's Lv3 bar,
  or while that bar is full, restores one star, up to three. Charging the Spur
  does not itself produce free stars. This absorption behaviour is the user's
  chosen adaptation, not Cave Story's offensive star behaviour.
- Missile maximum starts at 10 and reaches 15/20 with the packs. Stage picks
  refill to the earned maximum; ammo pickups clamp to it. Both menu and HUD show
  the expanded maximum. Bubbler capacity is unchanged.

## Artwork and menu

The E-tank uses Cave Story's refill terminal (`ActNpc017`, NpcSym.pbm frame
`288,0..304,16`) both in the world and in the menu. It remains an E-tank in use and
inventory. Barrier and Star use their ItemImage artwork as passive menu entries.
Selecting a passive keeps the equipped weapon; it cannot accidentally consume a
tank or equip an invalid weapon. Down from the terminal reaches the second-row
Star when owned; Up returns to the first item row.

The user approved compact floating `Lv UP!` / `Lv DOWN` notices. Reusing the HUD's
Lv glyph frees retired bar tiles `$82-$84` for the Star and terminal's right-hand
halves. The terminal also uses its original `$8E/$8F` tiles. MM4's 1-up tiles
`$85-$87` and health/energy pickup tiles are preserved. Boss-room versions of the
shared graphics receive the same changes.

## Code and saved data

`hack/rewards.asm` uses bank `$49` with a jump table at `$8800`. It owns contact
protection, upgrades, refill, reward text and reward save lifecycle. The existing
save/title bodies moved into this bank; their public bank-$27 entry points remain
compatible. Shared helper calls retain `$27` at `$A000` and restore both caller
banks. The contact-damage table is copied byte-for-byte from vanilla into `$49`
by the menu asset generator, since the original code bank is not mapped there.

| SRAM | Meaning |
|---|---|
| `$6070` | live reward-state version `$D9` |
| `$6071` | reconciled cleared-boss mask |
| `$6072` | earned reserve capacity |
| `$6073` | current reserve |
| `$6074` | bit 0 Barrier, bit 1 Star ownership |
| `$6075` | missile maximum |
| `$6076` | current star count |
| `$6077` | pending death/respawn refill flag |
| `$6080-$6082` | saved version, reserve and star count |

These addresses do not overlap the existing weapon tables, saved weapon tables,
music copy or menu scratch. New games clear live upgrades without deleting an
older save. CONTINUE restores current counts with capacity clamps. Legacy saves
and passwords derive the appropriate upgrades from their cleared-boss bits.
Autosave still occurs when choosing a stage after the reward screen; do not
assume quitting on the reward screen has saved the new progress.

## Balrog/Marine correction found during regression

The existing Balrog test also failed on the untouched baseline ROM. The earlier
documentation had Rush Jet and Marine reversed: native slot 2 is Jet (graphics
set `$32`, animation `$24`), and native slot 3 is Marine (set `$33`, animation
`$26`). Balrog had been put on Marine's water-only summon path, so he fell away
on dry ground. The menu, palette and graphics now use the correct native slots.
Rush object type 4 also draws from the merged sprite bank, so Balrog's custom
frames are actually displayed; Coil/Marine retain their original animations.

The strengthened Mesen check verifies Balrog's availability in Cossack 2 only,
summon, palette, full 13-piece rendered metasprite and flight. A separate flat-room
fixture proves Quote is transported for 60 frames, maintaining his position on
the vehicle with no pad input. Marine is equipped and entered underwater through
the actual menu. These component checks do not claim completion of Cossack 2's
entire Jet section or the broader reachability audit.

## Validation

Run from the repository root with the workspace virtual environment activated:

```sh
python3 -I tools/test_rewards.py
python3 -I tools/verify_rewards.py
```

The CPU suite covers all 256 boss masks, idempotence, old/corrupt save handling,
reserve spill and fatal hits, Barrier rounding, Star recharge, health/tank
refills, ordinary teleport versus respawn, 1-up graphics preservation, dispatch
targets and nested bank restoration. The Mesen suite exercises real boss contact,
world pickups, EXP recharge, menu navigation, ammo/reserve display, tank use,
boss-clear reward text, actual stage-pick autosave, reset/CONTINUE and respawn.
Its boss fixture lowers the actual boss object's HP to shorten the fight; it
does not bypass the collision or boss-clear code. Captured screenshots and logs
are under `build/shots/rewards_*` and `build/rewards/`.

The pre-portrait Phase 9 regression checkpoint passed on ROM SHA1
`61280ded49f68364b21c925e26a5a9a601cb85f7`:

| Verification | Passed checks |
|---|---:|
| CPU: movement / Polar Star / EXP / sprite bank | 39 / 27 / 68 / 74 |
| CPU: save / music / weapons / rewards | 25 / 10 / 131 / 28 |
| Mesen: all-stage baseline / menu / missiles | 17 / 27 / 22 |
| Mesen: rewards / Balrog and Marine | 30 / 11 |

Totals: 402 CPU checks and 107 Mesen checks, with no failures in these final
runs. CPU logs are `build/rewards/*-final.log`; final Mesen logs are
`test_mesen-final-mesen.log`, `verify_menu-final-mesen.log`,
`verify_missile-final-mesen.log`, `verify_rewards-final-mesen.log`, and
`balrog-final-mesen.log` in that directory. Earlier failed diagnostic runs are
retained separately in the same directory; see [ACTIONS.md](ACTIONS.md).
Full-game completion and the broader Booster reachability audit are not claimed.


## Portrait continuation validation

The portrait build is `42722e0fe8d208b25eb1556e5f8ab95f20a1afe3`.
Sprite-bank, reward and weapon CPU suites pass (77, 28 and 131 checks).
The real boss-clear Mesen fixture passes all eight checks, including loaded CHR,
visible OAM scanline limits, palette, earned upgrade, autosave and reset/CONTINUE.
The captured screen was visually inspected at
`build/shots/rewards_boss_clear.png`. All-stage Mesen regression passed 17
checks; Balrog/Marine rendering, transport and entry passed 11. Total for this
continuation: 236 CPU and 36 Mesen checks, all passed. Logs use the
`build/rewards/portrait-` prefix. No damage or reward-behaviour changes were made in this continuation.
