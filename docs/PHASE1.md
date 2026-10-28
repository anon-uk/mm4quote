# Phase 1: map of the MM4 player code

Everything here was read from the disassembly. Names marked ✅ are applied in the `.asm` through `docs/labels.txt` (`python3 tools/labels.py`), and the ROM still rebuilds byte-identical (`tools/check.sh`). Items marked 🔍 still need a look in Mesen.

## Tools added
| Tool | What it does |
|---|---|
| `tools/check.sh` | Rebuild and confirm the ROM is still identical to MM4 (U). Run it after every relabel. |
| `tools/labels.py` | Apply `docs/labels.txt`: renames `code_XXXXXX` and inserts `@ADDR` labels with comments. |
| `tools/lst.py A B` | Compact listing of an address range, e.g. `python3 tools/lst.py 3C8130 3C82C8`. |
| `tools/romread.py bank addr n` | Hex bytes from the built ROM. |
| `tools/chr2png.py bank addr n out.png` | Dump CHR tiles to PNG. |
| `tools/slide_audit.py` | Scan every stage for 1-tile-high passages (output in `docs/slide_audit.txt`). |
| `tools/src/mm4-pristine/` | Untouched disassembly, for diffing. |

## Banks
| Bank | Role |
|---|---|
| `$00` (`$8000`) | Mega Man's sprite tiles (`docs/chr_bank00_8000.png`) |
| `$0C/$0D` | Player sprite bank: animation table `$BE00`/`$BF00` (types 0-3 use bank `$0D` per `$3EDFFA`) |
| `$20+n` | Stage `n` map data (`$A400` attrs, `$A500` blocks, `$A900` screens, `$B500` screen list) **and** weapon `n`'s damage table at `$B700` (indexed by enemy type) |
| `$39` | Stage select / password screens |
| `$3A` | Object update loop, shot/contact collision, damage |
| `$3B` | More object AI, including the explosion / item drop |
| `$3C` | Player engine and pause menu (`$9600`) |
| `$3E/$3F` | Fixed: NMI, terrain probes, object physics, HUD, bank switching |

## RAM
Object arrays have 24 slots (`$18` stride). Slot 0 is the player, slots 1-3 are buster shots, 4 is used by special weapons, and 5+ are other objects.

| Address | Meaning |
|---|---|
| `$0300,x` | object type (0 = empty) |
| `$0318`/`$0330`/`$0348` | X sub / pixel / screen |
| `$0360`/`$0378`/`$0390` | Y sub / pixel / screen |
| `$03A8`/`$03C0` | X speed sub / whole, **an unsigned magnitude** |
| `$03D8`/`$03F0` | Y speed sub / whole, **signed, positive = up** |
| `$0408,x` | per-object flags (bit 6 = can't be hurt, bit 7 = hurts player) |
| `$0420,x` | direction: bit 0 right, bit 1 left, bit 2 down, bit 3 up |
| `$0450,x` | enemy HP |
| `$0528,x` | sprite flags (bit 6 = face right, bit 7 = visible, bit 2 = …) |
| `$0540`/`$0558`/`$0570` | anim frame / anim id / frame timer |
| `$05B8,x` | hit flash / invulnerability timer |
| `$0130-$0132` | the 3 HUD bar slots (bit 7 = shown, low bits = index into `$B0`) |
| `$0611-13`, `$0631-33` | player sprite palette (working copy and mirror) |

| Zero page | Meaning |
|---|---|
| `$14` / `$16` | buttons pressed this frame / held (`$80` A, `$40` B, `$20` Select, `$10` Start, `$08` Up, `$04` Down, `$02` Left, `$01` Right) |
| `$22` | stage id (map bank = `$20 + $22`) |
| `$30` | player state |
| `$31` | facing (1 right, 2 left) |
| `$32`/`$33` | shoot-pose timer / shoot-pose anim offset |
| `$34` | slide timer |
| `$35`/`$36` | charge counter / charge flash step |
| `$37`/`$38` | saved walk speed (sub/whole) |
| `$99` | gravity: `$40` normal, `$15` underwater |
| `$A0` | current weapon (0 = buster … 13) |
| `$A1`/`$A2` | lives / E-tanks (max 9) |
| `$B0+n` | HP (`n`=0) and weapon energy (bit 7 = owned, low 5 bits = 0-28). Boss HP = `$BF` |
| `$F5`/`$F6` | banks mapped at `$8000`/`$A000` (apply with `Bank_Apply`) |

## Player states (`$30`)
The jump table is at `$3C80FA` (lo) / `$3C810E` (hi).

| # | Handler | Meaning |
|---|---|---|
| 0 | `$8130` ✅ | ground: walk, jump (A), slide (Down+A), ladder down |
| 1 | `$82C8` ✅ | air, and the shared "fall/land" step that the ground state also calls |
| 2 | `$8353` ✅ | slide |
| 3 | `$8420` ✅ | ladder |
| 4 | `$84AD` | 🔍 set from bank `$3A` (`$3A8B4F`), probably Rush/platform riding |
| 5 | `$858D` | 🔍 |
| 6 | `$85DD` | hurt (set in `Player_TouchEnemy`, anim `$11`) |
| 7 | `$865C` | dead (`Player_Die`) |
| 8-19 | | 🔍 teleport, boss intro (9, set at `$3FFDC7`), Wire, Balloon, Rush Marine/Jet, cutscenes. Watch `$30` in Mesen while doing each one. |

## Movement numbers (MM4)
| | value |
|---|---|
| Walk / ladder | `$01.4C` (1.30 px/f) |
| Jump | y-speed `$05.00`, cut to 0 when A is released while rising |
| Gravity | `$99` per frame (`$40` = 0.25 px/f²; underwater `$15`), max fall `$F9.00` (7 px/f) |
| Slide | `$02.80` for `$1A` frames |
| Buster shot | `$04.33`, max 3 on screen |

## Terrain probes (hitbox for walls/floors)
`Terrain_ProbeVertical` takes a probe set in Y from the tables at `$3ED69E`/`$3ED6DE`. Each set is `count-1, dy, dx0, dx…` (the dx values step from the previous point).

| Set | Data | Use |
|---|---|---|
| 0 | `02 0C F9 07 07` | feet: dy +12, x −7, 0, +7 |
| 1 | `01 F7 F9 0E` | head: dy −9, x −7, +7 |
| 3 | `02 F2 F2 0E 0E` | ceiling check before standing up from a slide |
| 4 | | slide body (shorter) |

The horizontal sets are at `$3ED808`/`$3ED848` (`count-1, dx, dy…`). Set 0 is `02 08 F8 08 0B`: walls at ±8 px, checked at y −8, 0, +11.
Mega Man's terrain box is about **16×21**. Quote's will be **10×16**: sides ±5, head −7 (not −8, so he has 1 px of slack in 16 px tunnels), feet +8.
Collision attribute = `$A400[metatile] & $F0`: bit `$10` = solid, `$30` = spikes (sets `$3D`), `$40` = ladder, `$60` = water, `$80`/`$A0`/`$C0` = surface types used by `Player_SurfaceEffects`.

## Weapons and damage
- `Player_FireWeapon` dispatches on `$A0` through `$3C91EB`/`$3C91F9` (14 entries: buster, 8 boss weapons, Rush ×3, Wire, Balloon).
- `Weapon_FireBuster`: a shot spawns only if one of slots 1-3 is free. The shot type comes from the charge level (`$18` pellet, `$21` mid charge, `$3D` full). The player gets a `$10`-frame shoot pose.
- Damage: `Obj_UpdateAll` maps bank `$20+$A0` and reads `$B700[enemy type]`. A value of 0 makes the shot bounce off (SFX `$2B`). The bounce code at `$3A8183` reverses the shot's X direction and sends it up and away at `$04/$04`. **Phase 4 must extend this for vertical shots.**
- Charged shots (anims `$20`/`$23`/`$49`) pierce when enemy HP ≥ 3× damage (`$3A82FE`). This goes away with the charge shot.
- Ammo cost per weapon: `$3FFD8E`.
- Contact damage to the player: `$3A8413[enemy type]`.

## Item drops
When HP reaches 0, `Enemy_TakeDamage` turns the enemy into its death object `$3A84E3[type]`, or into the generic explosion `$9D`. On frame 4, `Explosion_DropRoll` (`$3BBB6C`) rolls a random number 0-49 against the thresholds at `$3BBC8D`, then becomes the chosen pickup or deletes itself. Pickup effects start at `$3BBBF1`: lives `$A1`, E-tanks `$A2`, and health/energy refills through `$B0,x`. **Phase 5's EXP crystal spawns here, before the roll.**

## HUD
`HUD_DrawBar` draws one vertical bar as 7 sprites (Y `$48` up to `$10`), using tiles `$80` + fill 0-4 and the X/attribute tables at `$3EDF59`/`$3EDF5C` (X = `$18`, `$10`, `$28`). `$0130-$0132` choose what each bar shows. This is the routine Phase 5b replaces.

## Pause menu, password, Select
- `Pause_CheckStart` (`$3EC70D`): Start → maps bank `$3C`, plays SFX `$30`, calls `Pause_Menu` (`$3C9600`). It's blocked while sliding (state 2) or in state ≥ 5.
- The password screen is in bank `$39` (`$3998B1` draws the dot grid from `$B4-$BD` = owned weapons/items). It only encodes items, so **EXP can't be saved there**. EXP resets to Lv1 on password load, as the plan allows.
- **Select is never read during gameplay**, only for cursor moves on the title and menu screens (`$398055`, `$398EAB`). Cave Story-style quick weapon switching on Select is possible.

## Slide-passage audit
`tools/slide_audit.py` decodes every stage's collision map and finds **64 passages exactly one tile (16 px) high and at least 2 tiles long** (`docs/slide_audit.txt`). Spot-renders confirm real tunnels, e.g. stage `$04` screens `$15`→`$16` share a 1-tile tunnel along row 11.

**Result:** Quote is 16 px tall, the same as a tunnel, so every one of these is walkable as long as his head probe sits at −7 (1 px of slack). **The slide can be removed safely.** Phase 3 has to test the tightest ones in Mesen (stage `$04` screens `$15-$16`, stage `$0B` screen `$0E`, stage `$0D` screen `$01`).
Limits: the scan works one screen at a time, so tunnels across a screen edge show up as two halves ("touches screen edge"). Stage numbers aren't matched to boss names yet 🔍.

## Still to do in Mesen 🔍
1. Name states 4-5 and 8-19: watch `$30` while riding Rush, using Wire and Balloon, teleporting, and in boss intros and cutscenes.
2. Match stage ids `$22` to stage names.
3. Find the CHR upload that copies bank `$00` into sprite pattern memory, and how many sprite tiles each stage leaves free (CHR budget for Quote, the HUD font and icons).
4. Find the per-weapon player palette table (the charge flash reads `$3C929E`; weapon colours are probably next to it).
