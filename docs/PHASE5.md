# Phase 5: EXP and HUD

## 5a: EXP crystals and Polar Star levels (done)
Source: `hack/exp.asm`, crystal graphics in `tools/quote2chr.py`. Tests: `python3 tools/test_exp.py` (23 checks, all pass).

### Behaviour
| | |
|---|---|
| EXP per enemy | its contact damage ÷ 2, at least 1 (so 1-4 for normal MM4 enemies). Bosses and enemies with a special death give none. |
| Drop | if MM4's item roll gives **no item**, the explosion turns into Cave Story's spinning EXP crystal. It pops up, bounces twice, blinks after ~7 s and vanishes at ~8.5 s. If an item drops, no crystal. |
| Collect | touch it (Quote's 10×16 box). Plays MM4's energy-tick sound. EXP always goes to the Polar Star, whichever weapon is equipped. |
| Levels | Cave Story's Polar Star table: **10 EXP → Lv2, 20 → Lv3**, the Lv3 bar holds 10 (MAX). Levelling up empties the bar and plays MM4's 1-up sound. |
| Losing EXP | when hurt **with the Polar Star equipped**: EXP − damage taken. Below 0 drops a level ("dink"), refilling from the lower level's bar. No loss on death or with boss weapons. |
| Persistence | RAM `$05D2` (level), `$05D8` (EXP). Kept across deaths and stages; resets when the console resets. Passwords can't hold it, so it resets to Lv1 on password load. |

### How it hooks in
| Where | What |
|---|---|
| `$3A838A` (enemy HP hit 0) | `Quote_DeathStub` stores the enemy's EXP in `$04F8,x` before MM4 deletes it |
| `$3BBB9B` (drop roll: no item) | `Quote_ToCrystal` turns the explosion into a crystal (type 2 + EXP set) |
| `Quote_ShotAI` | type-2 objects with EXP run `Quote_CrystalAI`. Crystals sit in enemy slots (5+), so they never count as Polar Star shots. |
| `$3A81EF` (Quote hurt, survived) | `Quote_HurtStub` takes the EXP, then plays MM4's hurt sound |
| `$3EDEE2-$3EDF5E` | **MM4's HUD bar code moved to bank `$27`** (byte-identical output, tested) behind a trampoline. The freed fixed-bank space holds the three stubs above. |

### Tuning knobs
EXP formula (`Quote_DeathStub`), level table `Quote_ExpNeed`, crystal lifetime/gravity/bounce (`Quote_CrystalAI`), EXP loss = damage ×1 (Cave Story uses ×2).

## 5b: Cave Story HUD and level-up feedback (done)
Source: `hack/hud.asm`, tiles in `tools/quote2chr.py`. Tests: `python3 tools/test_exp.py` (HUD and level-up checks included, all pass). Preview of the real sprite output: `docs/hud_preview.png`.

### Layout (sprites, top-left like Cave Story)
```
y $10  [gun] Lv 2          boss weapons: [gun] + energy number, in the weapon's colours
y $18  [=====EXP====]      boss weapons: energy bar, weapon colours
y $24  21                  HP
y $2C  [=====HP=====]
y $3C                      right side: boss HP bar (MM4's boss palette) while a boss bar is up
```
- Cave Story's digit font, "Lv" and EXP-bar style (`TextBox.pbm`). Bars are 3 tiles with 2 px steps.
- **At most 3 HUD sprites on any scanline**, the same as MM4's three vertical bars. The boss bar has its own row.
- Hidden whenever MM4 hides its own HP bar (`$0130` bit 7), e.g. in cutscenes.

### Level-up feedback (Cave Story)
| Event | Feedback |
|---|---|
| Level up | **"LEVEL UP!"** rises 24 px from Quote's head, blinks, gone after 96 frames (CS: 80 at 50 fps). MM4's 1-up sound. |
| Level down | **"LEVEL DOWN"**, same motion, plus MM4's "dink". |
| Collecting EXP | **"+N"** above Quote, adding up, for 36 frames. The EXP bar flashes meanwhile. |

### Tiles
The player graphics page ($00-$8F, loaded from bank `$00` on every stage) is now full:
- 51 tiles for Quote, his bullets and the crystal (which now spins in 3 frames)
- 17 for the HUD
- 8 for the caret text, in a 3×5 font, two letters per tile

The text uses 3 of the 71 freed slots plus MM4's old vertical-bar tiles `$80-$84`, which only the cutscene sprites (bank `$0B`) also used.

### Known gaps 🔍
- **Cutscenes and the weapon-get screen** draw Mega Man (banks `$0B`/`$0F`) from these same tiles, so they now show scrambled pieces. Converting those poses to Quote is a follow-up.
- Two gameplay enemy types (`$46`, `$4D`) draw from bank `$0B`. If they use any of these tiles, they'd show HUD/Quote pieces. Watch for it.
- Untested in an emulator.
