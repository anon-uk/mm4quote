# Phase 3: Quote's movement

Source: `hack/movement.asm` (included by `hack/main.asm`). Tests: `python3 tools/test_movement.py` runs the real ROM bytes on a small 6502 interpreter (`tools/cpu6502.py`) with flat-floor stand-ins for MM4's collision routines. All 28 checks pass.

## Coordinate convention
Quote keeps MM4's: the player's y is 12 px above the floor. His 10×16 box is **x−5…x+4, y−4…y+11**, which matches the sprite from Phase 2. MM4's floor, ladder, door and screen-transition code is therefore untouched.

## What changed
| Behaviour | How |
|---|---|
| **Momentum** (accel / friction / top speed, separate in air and water) | `Quote_MoveX` runs every frame in states 0/1. Signed speed in `$05D0/$05D1`, then MM4's own `Obj_MoveHorizontal` does the move and wall collision. Speed is zeroed on a wall hit and in any other state (ladder, hurt, cutscene). |
| **Facing** follows the d-pad at once, even while still sliding the other way | `$31` and sprite flip bit set after the move |
| **Jump** `$02.15` (water `$01.0B`) | `Quote_Jump` replaces MM4's `$05.00` |
| **Gravity**: `$0B` while rising with A held, `$1C` otherwise; water tripled because MM4 only applies gravity every 3rd frame there | `Quote_Fall` sets `$99` around the player's `Obj_MoveVertical` and restores it for enemies |
| **No jump cut**: releasing A no longer stops the rise, the heavier gravity does it (Cave Story) | 8 bytes NOPed at `$3C8316` |
| **Max fall** 2.5 px/f (water 1.25) | clamp after the move |
| **Terrain box** 10×16 | feet/head use new probe sets `$3B/$3C` (those pointer slots were unused). Walls use a fixed-bank hook so only the player (X=0, sets 0/1) gets Quote's probes. |
| **Contact box** 10×16 | `Player_OverlapObj` calls `Quote_OverlapBox` from the old slide special case |
| **Slide removed** | Down+A is a normal jump |
| **Charge shot removed** | charge counter and flash skipped; the buster never starts a charge |

## Measured on the ROM bytes (test output)
| | Quote | Cave Story ×60/50 |
|---|---|---|
| ground top speed | `$0152`, at most one step over | `$0152` |
| frames to top speed | 11 | ~10 |
| frames to stop | 19 | ~17 |
| held jump height | **50 px** (Mega Man: 50) | 50 |
| tapped jump height | 19 px | ~20 |
| max fall | −2.5 px/f | −2.5 |

## Where the code lives (ROM space)
| Region | Was | Now |
|---|---|---|
| `$3C804D-$80CE` | charge counter + flash | `Quote_MoveX` |
| `$3C8156-$81D5` | `Player_StartSlide` | friction, jump, ground tail, physics tables |
| `$3C8353-$83C2` | slide state (`$83C3+` is still used elsewhere) | `Quote_Fall`, probe sets |
| `$3C8CD7-$8D2E` | buster charge release (dead once `$35` stays 0) | `Quote_ApplyX` |
| `$3FFFB3-$FFF9` | 71 unused bytes before the vectors | wall-probe hook, contact box |
| RAM `$05D0-$05D1` | unused | Quote's X speed |

## Known gaps 🔍
- Three other player states (`$3C878C`, `$87A7`, `$8C65`) still fall with MM4's head/feet probes, because they reuse that Y=0 to clear the shoot timers. Find out in Mesen what those states are.
- Knockback when hurt is still MM4's.
- Conveyors, ice and Dive Man's currents push through MM4's code, which writes its own speed. Check that they still feel right with momentum.
- **Untested in an emulator.** Check:
  1. Run, stop, turn, and jump with a tap and with A held.
  2. Walk into the 16 px tunnels from the slide audit (stage `$04` screens `$15-$16`, stage `$0B` screen `$0E`).
  3. Ladders on and off, water (Dive Man), getting hurt, Rush Coil/Jet, Wire, Balloon, conveyors.
