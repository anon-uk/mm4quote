# Mega Man's sprites

The player is stock Mega Man drawn with the user's sprite sheet (user, 2026-12-22: "actually use these";
"be sure sprites render correctly and there is no bugs or out of sequence sprites"; "make sure buster shots
are leveled with his buster, same for other weapons"). The sheet is the user's own file and is never
committed. The repository holds what is made from it.

| File | What it is |
|---|---|
| `tools/megaman_sheet.py` | sheet -> tiles, sprite lists, animations. Run by `build.sh` |
| `tools/megaman_layout.txt` | which 8x8 pieces make up each frame: coordinates and masks only |
| `hack/gen/megaman_gfx.asm` | the generated tiles and tables |
| `hack/shot_level.asm` | puts shots at the height of the new arm |
| `tools/verify_megaman_sprites.py` | the checks (Mesen) |

## Regenerating

    MEGAMAN_SHEET=/path/to/sheet.png ./build.sh      # or only: MEGAMAN_SHEET=... python3 -I tools/megaman_sheet.py

The sheet has to be the 380x264 PNG with a transparent background. `build/vanilla.nes` is needed too
(`VANILLA=1 ./build.sh`): Rush Marine keeps MM4's Mega Man with the new helmet drawn into it. Without
`MEGAMAN_SHEET` the committed `hack/gen/megaman_gfx.asm` is used.

## How a pose is made

- `BOX`: the frame's rectangle in the sheet. All frames face right there.
- `POSE`: MM4 sprite id -> (frame, frame whose face it uses, left edge, top edge). The edges are relative to the
  player's position `$0330/$0378`. Heads sit where MM4's heads sit, and standing and walking feet are on the
  floor line, 12 px below the position.
- The five sheet colours take two sprite palettes. Black, cyan and blue are the body (palette 0, the one weapons
  recolour); black, white and skin are the face (palette 1). One 8x8 face sprite lies over the body. Its place is
  measured in every frame, so it moves with the head of that frame.
- MM4's tile data faces left. The generator stores tiles mirrored and writes one offset set for each direction, so
  left is the exact mirror image of right around the player's position.
- The generator puts every pose together again from its output and stops if one pixel differs from the sheet.

## Where it is

- Bank `$00` (loaded to sprite tiles `$00-$8F` on every stage): only the slots in `SLOTS`, which nothing but the
  replaced poses uses, the face `$00` (Rush Marine shares it) and the sweat drops `$7A-$7C`. Explosions, bubbles,
  the hit burst, the items and the energy bars keep their slots.
- Bank `$0D`, `$AAA0-$B7FF` (filler in MM4): sprite and offset lists, and the standing animation. The tables at
  `$B800-$BFFF` point there. Sprite ids stay MM4's; `$A8` (eyes half shut) is new.
- Banks `$0B` and `$37`: the teleport beam for cutscenes and other users of its tiles. Banks `$06`/`$02`: the
  ending's Mega Man without his helmet.
- Wire's and Balloon's poses `$5B-$5E` are aliases of standing, jumping and shooting in the air.

## Animations: equal lengths

An animation is `count - 1, duration - 1, sprite ids` (tables `$BE00/$BF00`). The game keeps its place in
`$0540` (frame) and `$0570` (tick).

**The game changes pose without starting the animation again.** Firing adds `$33` to `$0558`: 1 for shooting, 2 for
throwing. `$0540` and `$0570` stay as they are. So animations that replace each other must have the same number of
frames and the same duration. If the new list is shorter, the frame number is already past its end: the game shows
whatever bytes follow, never finds the last frame, and Mega Man stands still in that animation. These belong together:

| Animations | Pose |
|---|---|
| `$01`, `$02` (and `$00`) | standing, shooting |
| `$04`, `$05` | walking, shooting |
| `$07`, `$08`, `$09` | in the air, shooting, throwing |
| `$0A`, `$0B` and `$14`, `$15` | ladder, shooting; its top end |
| `$0D`, `$0E`, `$0F` | first step, shooting, throwing |

`$03`, `$09` and `$0C` (throwing) start from their first frame, but when they end only the tick is kept. Their frames
must not last longer than those of `$01`, `$07` and `$0A`: a tick past the end of a frame counts on to 127 before the
animation moves again, about two seconds.

The `lists` case of the check fails when one of these rules is broken.

## Shots

`hack/shot_level.asm` adds a height by player state (ground, air, slide, ladder, Rush Marine) to what MM4 uses for
every weapon that fires through `Weapon_FireBuster`.

<!-- SHOT SPRITES: to be filled in with the pellet, half charge and full charge from the sheet
     (sprite ids, tile slots, palettes, animations $18/$20-$23) once they are in megaman_sheet.py. -->

## Checks

    python3 -I tools/verify_megaman_sprites.py                    # all of it in Mesen, about 1 minute
    python3 -I tools/verify_megaman_sprites.py lists walk         # by name; `lists` needs no emulator
    python3 -I tools/verify_megaman_sprites.py --keep log.pkl     # keep the logged frames
    python3 -I tools/verify_megaman_sprites.py --from log.pkl     # check a kept log again, without Mesen

Set `MEGAMAN_SHEET` to compare with the sheet itself; without it the pieces are compared with
`megaman_layout.txt` and the tiles with the ROM. A name that does not exist prints the list of cases. The cases are
played with the pad in Cossack 2's first room, facing right and left:

- teleporting in and out, standing with the blink, walking, jumping, sliding, ladder and ladder top, hurt, throwing;
- shooting in each of them, at every part of the standing animation, and with half and full charge;
- each boss weapon (`misery-`, `whip-`, `shovel-`, `mario-`, `doc-`) standing, walking, jumping and on the ladder.

Every frame is checked:

- the frame number is inside the animation's list, follows its order and does not stop, and the first step leads on
  to walking;
- all sprites of that frame are in the sprite table, together and in his place, and none are left from another pose;
- tiles, lists and flips put together are the sheet's frame, pixel for pixel, so the face cannot be off the head;
- Mesen's picture shows those pixels, in the same colour for the same palette entry everywhere;
- a new shot is level with the end of the arm he is showing (1.5 px for the buster, 2 px for weapons) and at its end.
  Shields around him have no height to check.

Set by writing to memory, not by playing: his place in the room, the weapon and its energy, the hit, the end of
the stage, and the throwing poses, which no weapon but Mario's uses now.

The hardware shows eight sprites on a line. MM4 itself loses parts of Mega Man for 11 frames while a full charge
leaves the buster, so `charge` allows that many; anywhere else it is a failure.
