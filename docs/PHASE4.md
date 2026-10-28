# Phase 4: Polar Star and aiming

Source: `hack/polarstar.asm`, plus bullet graphics in `tools/quote2chr.py`. Tests: `python3 tools/test_polarstar.py` (32 checks, all pass) runs the real ROM bytes, including MM4's own spawn, move and delete routines.

## Behaviour
| | Polar Star | Mega Buster (was) |
|---|---|---|
| Fire | B press only, no charge | press, hold to charge |
| Shots on screen | 2 | 3 |
| Speed | 6.67 px/f | 4.2 px/f |
| Range | Lv1 60 px, Lv2 86 px, Lv3 120 px (10/14/19 frames) | until off screen |
| Aim | **Up+B up** (standing, walking, jumping), **Down+B down** (in the air only). Ladders and Rush fire forward. | forward |
| Damage | MM4's buster damage ×1 / ×2 / ×4 for Lv1/2/3 | ×1 (charge up to more) |
| Sound | MM4's buster sound, Lv3 uses the full-charge sound | |
| Look | Cave Story's bullets per level and direction (`Bullet.pbm`) | pellet |

Holding Up or Down (in the air) also shows Quote's aim-up / aim-down poses, as in Cave Story. MM4's own animation is saved and put back when you let go.

The level lives in RAM `$05D2` (0-2). It stays at Lv1 until Phase 5's EXP sets it.

## How it hooks in
| Where | What |
|---|---|
| `$3C8CCC` `Weapon_FireBuster` | jumps to `Quote_FireTramp`, which maps bank `$27` and calls `Quote_Fire`. Other weapons that fall back to the buster get the Polar Star too. |
| bank `$27` `$B7C0-$B8C8` | `Quote_Fire`, `Quote_ShotAI`, tables (~1.8 KB still free in this bank) |
| object type 2 (shot) | AI pointer → `Quote_ShotAI` in bank `$27`. Types 2 and 3 (deflected) draw from Quote's sprite bank `$2D` (anims `$44-$49`). |
| `$3A82EF` | the old charged-shot pierce check became `Quote_ShotDamage`, called where `Obj_UpdateAll` reads the damage table |
| `$3C8D42` `Quote_AimPose` | runs at the end of every ground/air frame |

## Tuning notes / known gaps 🔍
- **Bosses take ×4 at Lv3** (the plan suggested ×3). MM4 bosses have 28 HP and the buster does 1, so Lv3 kills one in 7 hits. Changing this costs a few bytes for a boss check. Decide after playtesting.
- **Hit box** is MM4's pellet box for every level and direction. Cave Story's Lv2/Lv3 boxes are wider.
- **Deflected shots** ("dink") still use MM4's bounce, which flips the horizontal direction and sends the shot up. A vertical shot that bounces flies off diagonally.
- Untested in an emulator. Check:
  1. Fire forward, up (standing, walking, jumping), and down while jumping, at walls and at enemies above and below you.
  2. That boss fights register hits from above and below.
  3. Shield enemies that deflect.
  4. Breakable blocks.
  5. Firing while on Rush Jet/Marine.
