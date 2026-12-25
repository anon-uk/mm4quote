# Battery save

The current Mega Man build saves from `hack/core.asm`. Stage selection stores weapon
energy and the number of Vampire Killer cracks already used toward the next energy
unit. The save flag at `$6010` uses bit 0 for presence and bits 1–2 for the crack
count. An existing Mega Man save with flag 1 loads with a fresh energy unit.

Wire stores the successful use count (0–3) in `$60E7` and saves it at `$60E8`. The fourth
successful use deducts one whole unit from `$B5`. The tether and carried actor
use transient `$7FC0-$7FDA`. The renderer trampoline at `$7FDB-$7FEF` is
installed on reset. Neither is restored by Continue.

The rest of this page describes the earlier Quote build.

Source: `hack/save.asm`, relocated bodies in `hack/rewards.asm`, `Quote_Reset` in `hack/exp.asm`, header flag in `tools/expand.py`. Tests: `python3 -I tools/test_save.py` and `python3 -I tools/test_rewards.py`.

## How it plays
- **Quote's level and EXP live in battery save RAM**, so they carry over between stages, deaths, game overs and resets.
- **The game saves automatically every time you pick a stage on the stage select screen**, which happens after every boss and weapon get. A save holds lives, E-tanks, bosses beaten, fortress progress, every weapon and item with its energy, and Quote's level and EXP.
- **Title screen: PRESS START / PASS WORD / CONTINUE.** The CONTINUE line was added to the title map (`docs/title_continue.png`) and the cursor got a third position.
  - **PRESS START:** a new game at Lv1. The old save stays until the new game saves over it.
  - **PASS WORD:** works as in MM4, with Quote at Lv1.
  - **CONTINUE:** loads the saved game and goes to stage select. With no save, it starts a new game.

Mesen writes the save to its own save folder (a `.sav` next to its other data). Deleting that file gives a fresh start.

## Memory map ($6000-$7FFF, battery-backed PRG-RAM)
| Address | |
|---|---|
| `$6000` | `$C4` once initialised (first boot clears everything) |
| `$6005` / `$6006` | live Polar Star level / EXP |
| `$6010` | 1 = a saved game exists |
| `$6011-$6026` | saved game: `$A1` lives, `$A2` E-tanks, `$A9` bosses beaten, `$AA` fortress progress, `$B0-$BF` weapons/items/energy, level, EXP |
| `$6030-$604F` | live per-weapon level and EXP tables |
| `$6050-$606F` | saved per-weapon level and EXP tables |
| `$6070-$6077` | live boss upgrades, reserve HP, missile maximum and stars |
| `$6080-$6082` | reward save version, current reserve and stars |
| `$6090-$60A5` | live weapon / HUD / Booster / menu state (not saved): Bubbler `$6090-$6092`, Blade gate `$6093`, menu `$6094`, `$609F`, Spur `$6095-$6096`, `$60A0-$60A5`, HUD slide and life trail `$6097-$609B`, Booster `$609C-$609E` |
| `$6100-$6CFF` | **the boss theme (Eyes of Flame)**, copied here at the title; MM4's driver plays it from this copy. Nothing else may use it (`tools/test_music.py` checks the defines, `tools/verify_bossmusic.py` the bytes in play) |
| `$6D00-$6FFF` | the unrolled sprite and energy bar loops (`hack/draw_fast.asm`), copied here at RESET. Nothing else may use it |
| `$7600-$78CF` | the stage tiles the pause menu borrows, kept while it is open |

Phase 9 rewards derive permanent ownership/capacities from the saved boss mask.
Old saves and passwords therefore gain the upgrades corresponding to their
cleared bosses. CONTINUE restores reserve/star counts with capacity clamps;
new-game selection clears live upgrades without deleting the previous save.
Save/title bodies now run in bank `$49` behind their original `$27` entry points.
See [PHASE9.md](PHASE9.md) for the reward mapping and full memory layout.

## Hooks
| Where | What |
|---|---|
| RESET `$3FFE02` | `Quote_Reset`: enables MMC3 PRG-RAM (`$A001 = $80`), initialises it on first boot |
| title `$39808C` | `Quote_Title`: new game / password / continue |
| stage select `$3980E9` | `Quote_Save` |
| fixed bank `$3EDEF4` | `Quote_FarCall`, now shared by every stub that calls into bank `$27` (HUD, crystals, EXP loss, save, title). This freed the fixed-bank space the reset hook needed. |

## Why level/EXP used to reset between stages
They lived in RAM `$05D2/$05D8`, which no MM4 code references directly. The clear is most likely an indexed store whose range runs past an object table, and I couldn't pin it down statically. Save RAM is never touched by MM4, so the question no longer matters.

## Title map edit
The title is screen 2 of "stage" `$11` (bank `$31`). Four unused metatiles (`$02-$05`) hold the letter pairs CO/NT/IN/UE from the title font, and the bottom row of blocks `$5D-$5F` (used only by the title) points at them. That's 16 bytes changed in bank `$31`. The cursor wrap point at `$398068` moved from `$B7` to `$C7`.
