# Sprite workflow: from a source sheet to a proven sprite in the ROM

This guide is for someone who does not know the project. It covers the enemies and bosses of the Doctor stages
(stages 12 to 15), which use the current method: layered sprites, source-matched colours and tile pages.

Run every command from the repository root. Numbers with `$` are hexadecimal. "Stage N" means the value of `$22`.

Contents:

1. NES limits
2. CHR layout and tile numbers
3. Metasprite format and object RAM
4. Workflow, step by step
5. Tile pages for big bosses (`hack/boss_pages.asm`)
6. Verification
7. Pitfalls
8. Worked example
9. Files, commands, memory map

---

## 1. NES limits

| Limit | Value | Consequence |
|---|---|---|
| Sprite size | 8x8 pixels (the game does not use 8x16) | A 48x48 picture needs at least 36 sprites if it is solid. |
| Sprites per frame | 64 | Entry 0 is reserved (the draw starts with `$97` = 4). Mega Man, shots and energy bars use the same list. |
| Sprites per scanline | 8 | The PPU drops the ones later in OAM. Six 8 px columns leave two for Mega Man. |
| Colours per sprite | 3 and clear | Value 0 of a tile is transparent. |
| Sprite palettes | 4 | See below. |

Sprite palettes:

| Palette (attribute bits 0-1) | Contents | Who uses it |
|---|---|---|
| 0 | Mega Man's body colours | Mega Man. The converters never use it. |
| 1 | `0F 30 37` (black, white, cream) in every stage | Mega Man's face, the player's energy bar. Enemies may use it. |
| 2 | 3 colours, set per stage or per boss arena | Enemies. **The boss energy bar is also drawn with palette 2.** |
| 3 | 3 colours, set per stage or per boss arena | Enemies. |

So an enemy has at most nine colours: black, white, cream and two groups of three that you choose.
The groups are shared by everything that uses that stage's set at the same time.

---

## 2. CHR layout and tile numbers

The ROM has 32 KB of CHR-RAM (NES 2.0 header, set by `tools/expand.py`). The hack counts it in 1 KB **units** 0-31.
The MMC3 mapper shows eight of them to the PPU. You write the register number to `$8000` and the unit to `$8001`.
`$F2` must hold the last value written to `$8000`, because interrupts restore it.

| MMC3 register | Size | PPU address | Tiles | Normal unit |
|---|---|---|---|---|
| R0 | 2 KB | `$0000` | background | 0 (units 0-1) |
| R1 | 2 KB | `$0800` | background | 2 (units 2-3) |
| R2 | 1 KB | `$1000` | sprite `$00-$3F` | 4 |
| R3 | 1 KB | `$1400` | sprite `$40-$7F` | 5 |
| R4 | 1 KB | `$1800` | sprite `$80-$BF` | 6 |
| R5 | 1 KB | `$1C00` | sprite `$C0-$FF` | 7 |

Sprites use pattern table `$1000`. A tile is 16 bytes: 8 bytes of bit 0, then 8 bytes of bit 1, leftmost pixel in
bit 7 (`encode()` in `tools/misery_stage.py`).

### Who uses the extra units

| Units | User | When | Register |
|---|---|---|---|
| 8-15 | Grasstown rain (four 2 KB copies) | stage 1 | R0 |
| 8-11 | Plains sky set | stage 2 | R0/R1 |
| 8-23 | Balcony sky (eight 2 KB phases) | stage 14, screens 15-22 | R0 |
| 8-23 | Boss tile pages | the paged boss's arena | R5 |
| 24-30 | Mega Man's charged-shot copies (`hack/shot_tiles.asm`) | loaded at reset, all stages | R3 |
| 31 | I found no user | | |

Boss pages overwrite the Balcony sky units. That works because the Doctor's arena comes after the sky screens,
and `Balcony_Load` fills the units again when the stage reloads.

The shot copies were once in units 16-22 and the Balcony sky overwrote them. Check this table before you claim a unit.

### Sprite tile numbers

| Tiles | Contents |
|---|---|
| `$00-$7F` | Mega Man |
| `$80-$9F` | Items, energy bars, weapon graphics |
| `$A0-$FF` | **The enemy set: 96 tiles.** Loaded per stage, replaced on entering a boss arena. |
| `$A0-$BF` (paged boss) | 32 fixed tiles: effects, projectiles and tiles that several pages share |
| `$C0-$FF` (paged boss) | 64 tiles: the page for the boss's current animation |

Reserved:

| Tile | Where | Why |
|---|---|---|
| `$F6-$FE` | stage 14 stage set | The Balcony's sun (`Balcony_Sun` in `hack/grasstown_fx.asm`). Stage 14 has 86 enemy tiles. |
| `$BF` | Doctor arena | A clear tile (`NULL`). MM4 deletes an object that shows sprite 0, so "invisible" is a sprite of one clear tile. |

State of the sets when this was written:

| Stage | Set | Tiles used / limit |
|---|---|---|
| 12 | Egg Corridor enemies; Twin Dragons arena | up to 96 / 96 each |
| 13 | Last Cave enemies | 47 / 96 |
| 13 | Red Ogre arena | 32 fixed (13 used) + pages of 34, 33, 34, 39 |
| 14 | Balcony enemies | 86 / 86 (full) |
| 15 | Sanctuary enemies | 96 / 96 (full) |

A set is loaded by a record: 8 bytes (palettes 2 and 3, each `0F c c c`), then loads of 4 bytes
`bank, count, source page, PPU page`, then `$FF`. **The unit of `count` differs:** in the stage records in bank `$28`
it is 256-byte pages (6 = 96 tiles). In the arena records in bank `$29` it is tiles (32, 96).

---

## 3. Metasprite format and object RAM

### 3.1 The tables

An object's type selects a **sprite bank**: the byte at `$DFFA + type` (banks `$3E`/`$3F`, copied to `$7E`/`$7F` in
the final ROM). The renderer maps that bank at `$A000-$BFFF` and the bank before it at `$8000-$9FFF`.

| Table | Index | Contents |
|---|---|---|
| `$BE00` low, `$BF00` high | animation number (`$0558,x`) | pointer to an animation |
| `$B800` low, `$BA00` high | sprite number | pointer to a sprite (tile list) |
| `$B900` low, `$BB00` high | sprite number | second page of sprites, used if bit 7 of the animation's first byte is set (the converters do not use it) |
| `$BC00` low, `$BD00` high | offset set number | pointer to an offset list |

```
animation:    [ steps-1 ] [ delay ] [ sprite number of step 0 ] [ step 1 ] ...
sprite:       [ count-1 ] [ offset set ] [ tile, attribute ] x count
offset list:  [ y, x ] x count            (signed bytes, from the object's position)
```

Rules that follow from the code (`$3E:DB3A-$DEE2`):

- A step lasts **delay + 1** frames.
- **Animation number 0 draws nothing.** Do not use it (it also froze Mario's hurt blink once).
- **Sprite number 0 deletes the object.**
- The offset set used is `offset set + flip`, where flip is bit 6 of `$0528`. `SpriteBank.sprite` writes
  `offset set = 2 * sprite number`, so **sprite numbers must be `$01-$7F`**.
- The unflipped set is for bit 6 = 0. MM4's art faces left, so convert the **left-facing** source frames.
- Flipped: `x' = -8 - x` and attribute bit 6 is toggled. The picture mirrors about the object's column.
- A list is drawn in order. **Earlier entries are in front.**
- A sprite that leaves the screen is skipped by itself; the rest of the metasprite is still drawn.
- While `$05B8,x` (hit flash) is positive, the object is hidden on 4 of every 8 frames.

### 3.2 Who writes the tables

`tools/boss_pages.py`, class `SpriteBank(emit, bank, pools)`:

- `pools` are `[start, end]` free ranges in that bank for lists. Identical data is stored once.
- `sprite(sid, parts, ids, far=False)`: `parts` comes from the converter, `ids` maps a tile to its tile number.
  It writes the sprite, both offset lists and the table entries.
- `animation(number, delay, sids)`.
- `left()`: free bytes. The build prints it.
- `far=True` puts the lists in the bank **before** the sprite bank. Only the paged boss may use far data: for other
  objects the renderer skips the bank switch if `$A000` already holds the right bank, so `$8000` may hold anything.
  Far pools are pools with addresses below `$A000`.

Sprite banks of the Doctor stages:

| Bank | Object types | Pools (written by) | Numbers in use |
|---|---|---|---|
| `$5D` | `$7A`, `$7B` | `tools/doctor_stages.py` | animations `$60-$6F`, `$80-$9D`; sprites `$33-$49`, `$4A-$4F`, `$65-$7F` |
| `$53` | `$A6` (Twin Dragons, Red Ogre), `$DF` | `tools/doctor_stages.py` | animations `$70-$7E`; sprites `$50-$63` |
| `$57` | `$BB`, `$BC`, `$C0` (Doctor) and others | `tools/doctor_boss.py` | animations `$50-$6F` |
| `$4A` (far: `$49`) | `$C4` (Ballos), `$07` (whip) | `tools/ballos_sprites.py` | animations `$11-$24`; sprites `$10-$2B` |

Other generators write into these banks too. Bank `$5D` also serves Grasstown and Plains
(`tools/grasstown_enemies.py`, `tools/shovel_stage_enemies.py`). In bank `$5D`, animation numbers must be below
`$A0`: the space of the higher table entries is a data pool.

### 3.3 Object slots and RAM

There are 24 slots, x = 0..23. Slot 0 is Mega Man. Arena bosses use slot `$17` (23).

| RAM (+x) | Meaning |
|---|---|
| `$0300` | object type, 0 = empty |
| `$0330`, `$0348` | X position and X screen |
| `$0378`, `$0390` | Y position and Y screen (a positive `$0390` gets the object deleted) |
| `$0408` | collision flags and shape |
| `$0450` | HP |
| `$0468`, `$0480`, `$0498`, `$04B0`, `$04C8`, `$04E0`, `$04F8`, `$0510` | free for the object's AI (each AI documents its own use) |
| `$0528` | bit 7 on screen (set by the draw code), bit 6 flip, bit 5 behind background, bit 4 world coordinates (scrolls), bit 3 keep while less than 48 px off screen, bit 2 hidden (not drawn, not animated) |
| `$0540`, `$0570` | animation step and frame counter |
| `$0558` | animation number |
| `$0588`, `$05A0` | AI routine pointer |
| `$05B8` | hit flash counter |

Set an animation with `JSR $F446` (A = number, X = slot). It stores `$0558` and clears `$0540` and `$0570`.

---

## 4. Workflow

### Step 0: set up

```sh
tools/setup.sh          # xkas, the patched cynes, and on Linux Mesen 2 (tools/mesen/)
```

The converters need Python 3 with numpy and Pillow.

### Step 1: find the frames and anchors

Source art is not yours to add to the repository. The Doctor stages read Cave Story sheets from
`CSE2/game_english/data` (`Npc/*.pbm`, `Stage/*.pbm`, `Caret.pbm`), which is already in the repository.
Other sheets (Mega Man, Shovel Knight, SMB3, Castlevania III) come from files that the user provides through
environment variables. They are never committed, and neither are ROMs.

**Read the original game's code, not only the sheet.** In CSE2 each enemy is a function `ActNpcNNN` in
`CSE2/src/Npc*.cpp` (bosses also in `Boss*.cpp`). Rectangles are `{left, top, right, bottom}`.

```cpp
RECT rect_left[4] = { {32,32,48,48}, ... };     // x=32, y=32, 16x16
if (npc->ani_no > 2) npc->ani_no = 0;           // so only frames 0-2 are ever shown
```

The second line is from `ActNpc242`: the fourth rectangle exists but is never shown. The code also tells you which
frames are damage flashes (not poses), which parts are drawn separately, and the offsets between parts.
Ballos had wrong crops and used damage flashes as "open eyes" until the code was read.

The **anchor** is the pixel of the picture that sits at the object's position. Horizontally it is always `w//2`.
Vertically you give `anchor`; the default is `h//2`. To place feet on a floor: the feet land `h - anchor` pixels
below the object's Y. In CSE2 the matching value is the NPC's view offset (I did not verify where CSE2 sets it
for each NPC). If the NES object's position differs from the source's, choose the anchor to fit the NES AI.

Pure black `(0,0,0)` is the colour key: it is transparent. Near-black such as `(0,0,16)` is drawn.

If two parts move together and are always shown together (a head on a body), **compose them into one picture
before converting** (see `twin_dragons` in `tools/egg_corridor.py`). Converted separately, their sprites overlap
and a scanline gets more than 8.

### Step 2: choose the colours

List the source shades and how much each is used:

```sh
python3 -B -c "
from PIL import Image; from collections import Counter
im = Image.open('CSE2/game_english/data/Npc/NpcRed.pbm').convert('RGB').crop((32,32,96,48))
for (r,g,b),n in Counter(im.getdata()).most_common(): print(f'{r:02x}{g:02x}{b:02x}', n)
"
```

Then define the palettes in `tools/source_palette.py`:

```python
OGRE = layered((0x06,0x16,0x26),(0x0C,0x1C,0x00),'16=e22900 06=881d10 0C=002d31 1C=296f5a 0F=000010 30=fffbe6 37=94908c')
#              palette 2        palette 3        pins: NES colour=source shades
```

`layered(two, three, pins, clear=True)` makes a `Colours` object (`tools/layered_sprites.py`).

How a source shade gets its colour (`Colours.shade`):

1. The **goal** is the pinned NES colour, or else the nearest of the nine available colours.
2. Distance is measured in **CIELAB** (squared), with **Mesen's** palette (`MESEN` in `tools/nes_palette.py`).
3. For each of the three palettes, the pixel gets the slot closest to the goal. With `clear=True`, black `$0F` may
   also become transparent. Note: errors are measured against the goal, not against the source shade.

Why nearest-colour matching is not enough:

- It decides each shade alone. Two shades of one surface can land on unrelated hues, and shading disappears.
- Plain RGB distance turned khaki metal grey and navy rock bright blue. CIELAB is closer to sight but still picks
  grey for dull tints.
- The NES has few dark and dull colours. You decide which NES colour stands for which material. That is a **pin**.

Method: pick the 2 or 3 main materials, give each a ramp of NES colours, pin every large shade, run step 4,
look, adjust. Choose NES colours by how they look in Mesen's palette, not in another palette.

`clear`:

- `clear=True` (default): for black or dark backdrops. A source near-black can be left transparent.
- `clear=False`: for a light backdrop (the Balcony is grey). Black is then drawn, with palette 1's `0F`.
  Also pass `backdrop=0` to `Pose` so that the tile merging weighs holes against the real backdrop.

The palettes must also be in the ROM. The generators emit `sum(COLOURS.nes, [])` (8 bytes) into the set record.
**Some palettes are copied by hand into assembly** (`Ballos_P2Pal`, `Ballos_P4Pal` in `hack/ballos.asm`). If you
change `BALLOS_P2` or `BALLOS_P4`, change those bytes too. `tools/test_boss_pages.py` searches the ROM for the bytes
`0F 16 22 00 0F`, so update it as well.

A boss that changes palette in a fight writes `$0618-$061F`, copies to `$0638-$063F` and sets `$18` = `$FF`.

Background tiles use a different class (`Palette` / `BACKGROUND`); it is not covered here.

### Step 3: convert

```python
from layered_sprites import convert, convert_all
parts, error, most_on_a_line = convert(rgb, COLOURS, cost=9000, anchor=17)
list_of_parts = convert_all([rgb1, rgb2], COLOURS, new=3000, cost=6000)    # poses share tiles
```

`parts` is `[(tile (64 bytes of 0-3), attribute, y, x), ...]`, front first.

What happens:

1. **Base layer.** The picture is cut into 8 px strips, tried both as rows and as columns, at every grid origin,
   each strip with its own shift. Each 8x8 cell takes one palette. The cheapest layout wins.
2. **Overlays.** A second sprite in front of the base gives a cell more than 3 colours. Sprites are added where they
   correct the most error, as long as each gains at least `cost` and no scanline passes `row`.

| Parameter | Default | Meaning | Values used here | Tuning |
|---|---|---|---|---|
| `cost` | 9000 | What one more sprite must gain (summed squared CIELAB error). Black against white on one pixel is 10000. | 2500 blades; 5000-6000 small enemies; 9000-11000 bosses | Lower: more colours, more sprites. Raise when too many sprites. |
| `row` | 8 | Most sprites on a line **after overlays** | 7 for Ballos phase 1 | It does not limit the base layer. Check the third result. |
| `most` | 99 | Most overlay sprites | 0 or 1 for Ballos's small objects | 0 = single layer. |
| `low` | `(0,8)` | `(n, r)`: in the lowest `n` lines of the picture, at most `r` sprites a line | `(24,7)` Doctor, `(24,6)` Ballos | Where Mega Man stands beside a big boss. |
| `anchor` | `h//2` | See step 1 | 16, 17, 21, 32 | |
| `new` | 0 (`convert_all`: 3000) | Extra price for a cell whose tile no other pose has | 500-3000 | Raise when the tile set overflows; grids then line up. |
| `passes` | 2 (`convert_all`) | Rounds in which each pose sees the others' tiles | 2, or 3 for Twins | |

Tiles that are mirror images count as one (`canonical`).

### Step 4: audit every pose

Look at the source and the result side by side, enlarged, **pose by pose**. Numbers alone miss a lost eye.
Before building, render a converted pose like this (it writes into `build/`, which git ignores):

```python
# audit.py -- run: python3 -B audit.py
import sys; sys.path.insert(0,'tools')
import numpy as np
from PIL import Image
import doctor_actors
from ballos_sprites import render
tiles, poses = doctor_actors.actor_sprites(13)
art = [rgb for _,_,frames in doctor_actors.actor_art(13) for rgb,anchor in frames]
rows = []
for rgb, pose in zip(art, poses):
    src = np.zeros((64,64,3),'u8'); h,w = rgb.shape[:2]
    anchor = pose.oy - pose.M                     # pose.oy, pose.ox hold the anchor plus a margin of 12
    src[32-anchor:32-anchor+h, 32-w//2:32-w//2+w] = rgb
    rows.append(np.concatenate([src, render(pose)],1))
Image.fromarray(np.concatenate(rows)).resize((128*6, 64*6*len(rows)),0).save('build/audit.png')
print(len(tiles),'tiles', [len(p.parts) for p in poses])
```

`render` shows clear pixels as black. After building, `tools/test_boss_pages.py --png` draws the same comparison
from the ROM itself (section 6).

Check for: eyes and mouths present; outlines unbroken; no stray pixels; both poses of a cycle the same colours;
the feet at the same height in every step (no jitter).

### Step 5: fit the tile limit

`reduce_tiles(poses, limit, keep=())` works on `Pose` objects:

```python
poses = [Pose(rgb, parts, COLOURS, anchor) for ...]
reduce_tiles(poses, 96)
```

- `Pose` keeps the source picture, so a change of a tile is priced by what the player would see. Holes and pixels
  outside the picture cost extra.
- It repeatedly replaces one tile by another tile (in any flip) or by nothing, cheapest first, until at most
  `limit` tiles remain besides `keep`. Then it removes sprites that are completely hidden.
- Palettes of sprites do not change.
- **Weight:** a pose with few solid pixels has its prices multiplied by `800 / pixels` (between 1 and 5).
  Without this, small enemies lost all their detail to save big bosses' tiles.

If a merged pose looks wrong: lower `cost` (fewer unique overlays may do the opposite, so compare), raise `new`,
convert poses that look alike in one `convert_all` call, or move poses to another page.

### Step 6: emit into the ROM

The generator `tools/doctor_stages.py` (run by `build.sh`) calls all of it and writes `hack/gen/doctor_stages.asm`
and `hack/gen/boss_pages.asm`. **Never edit files in `hack/gen/` by hand.** `emit(bank, address, bytes)` adds data.

For a set of small enemies (`tools/doctor_actors.py`):

1. `ANIMATIONS[stage]`: `(animation number, sheet, x, y, w, h, frames, delay, anchor)`. Frames are side by side
   at `x + w*i`. The sheet `'Red'` means `Npc/NpcRed.pbm`; `'rock'` is `Stage/PrtHell.pbm`.
2. `ACTORS[stage]` in `source_palette.py`: the palettes.
3. `LIMIT[stage]`, `SETS[stage]`: tile limit and `(bank, page)` of the CHR source.
4. `ids` in `build_actors`: the sprite numbers. **All 38 are used.** To add a picture you must add a number
   (section 8).

Tile number = `$A0` + the tile's place in the list.

### Step 7: hook up the code

| What | Where |
|---|---|
| Animation number on the object | The AI: `LDA #$88 / JSR $F446` |
| Sprite bank of a new type | `org $DFFA+type` in bank `$3E`/`$3F`, one byte |
| Stage set load | Stage record in bank `$28` (written by `doctor_stages.py`) |
| Arena set load | Overlay record in bank `$29`: palettes, `bank, tiles, page, $1A, $FF` |
| Tile pages | `JSR $7106` (section 5) |
| New object type | Use one that no stage and no shared code creates |

MM4 also reloads graphics on room changes and after menus. If a native overlay overwrites your tiles, disable it
(the Skull Man overlays were disabled for this reason).

### Step 8: build

```sh
mkdir -p build
(./build.sh && python3 -I tools/debug_rom.py && python3 -I tools/debug_rom.py --with-wire) > build/build.log 2>&1
tail -5 build/build.log
```

About 40 s. Outputs: `build/mm4quote.nes`, `mm4quote_debug.nes` (all weapons), `mm4quote_wire.nes`.
The log prints the tile counts, sprites per pose and `bytes left` of each sprite bank. Read them.

### Packing data into free ROM

The ROM is almost full.

- Ranges already claimed: `FREE` in `tools/boss_pages.py` and the pools given to every `SpriteBank`.
- **A run of zeros or `$FF` is not proof that a range is free.** It may be padding inside another generator's table.
  Check which generator writes that bank (`grep -rn "bank \$XX" hack tools`) and that no pointer leads there.
- Data of a stock song that nothing plays any more is a good source.
- Add `warnpc` after hand-written code, and test by reading the data back from the built ROM.
- When several people work at once, keep a claims list and write your range there before you use it.

---

## 5. Tile pages for big bosses (`hack/boss_pages.asm`)

A big boss needs more than 96 tiles over all its poses, but one pose needs far less. So `$A0-$BF` stay loaded, and
`$C0-$FF` switch with the boss's **animation number**. All pages are copied to CHR-RAM once when the fight starts.
Switching is one bank register write.

Only one paged boss can be active at a time. Current bosses:

| Name | Type | Units | Sprite bank | Caller |
|---|---|---|---|---|
| `OGRE` | `$A6` | 8-11 | `$53` | `hack/red_ogre.asm` |
| `DOCTOR1` | `$BC` | 8-9 | `$57` | `hack/doctor_boss.asm` |
| `DOCTOR2` | `$C0` | 10-13 | `$57` | `hack/doctor_boss.asm` |
| `BALLOS1` | `$C4` | 8-13 | `$4A` | `hack/ballos.asm` |
| `BALLOS2` | `$C4` | 14-15 | `$4A` | `hack/ballos.asm` |

### Code and variables

The source is in bank `$4B` at `$BB20`. `Shot_Reset` copies 512 bytes of it to PRG-RAM `$7100-$72FF` at reset,
and the code runs there. So jumps and data references inside it are written as `$7100 + label - Page_Ram`.

| Address | Entry |
|---|---|
| `$7100` | `Page_Nmi` |
| `$7103` | `Page_Order`, hooked at `$3E:DB41` |
| `$7106` | `Page_Load` |

| RAM | Name | Meaning |
|---|---|---|
| `$72F8` | `PG_SLOT` | the boss's slot |
| `$72F9` | `PG_TYPE` | its object type; `$FF` = none |
| `$72FA` | `PG_STAGE` | `$22` at load (the pause menu changes `$22`) |
| `$72FB` | `PG_CUR` | unit mapped in R5 now |
| `$72FC` | `PG_I` | place in `Page_Data`; object being drawn |
| `$72FD` | `PG_NEW` | scratch: type while loading, counter while drawing |
| `$72FE` | `PG_TABLE` | this boss's offset in `Page_Units` |
| `$72FF` | `PG_NEXT` | object to draw first |

The code and `Page_Units` must end below `$72F8` (`warnpc $BD18`). 23 bytes were free when this was written.

### Data

`Page_Units` (64 bytes, in the RAM code): the unit for each animation. The index is
`table + (animation & 31)`. The default is 7 (the normal unit).

| Constant in `boss_pages.py` | Offset | Indexes really used |
|---|---|---|
| `DOCTOR` | 0 | 0-31 (animations `$50-$6F`) |
| `OGRE` | 16 | 37-46 (`$75-$7E`) |
| `BALLOS` | 32 | 32-36 and 49-63 (`$11-$24`) |

The Ogre's entries lie in a gap of Ballos's. Check for collisions before you add a boss.

`Page_Data` at `$4B:BE00` (read through `$8000`), one record per boss or form:

```
type, table offset, fixed tiles (bank, address low, address high - $20),
then for each page: unit, bank, address low, address high - $20
0
```

`PAGES_<NAME>` is the record's offset. **The whole of `Page_Data` must stay within 256 bytes** (about 100 used).

`tools/boss_pages.py`, class `Pages`:

- `store(tiles)` puts CHR into the smallest `FREE` hole that fits.
- `load(name, type, fixed, pages, unit, table, animations)`: `fixed` is a list of 32 tiles, or `(bank, low, high)`
  of tiles already in the ROM. `animations` is one list of animation numbers per page.
- `write()` writes `hack/gen/boss_pages.asm`. All `load` calls must come before it.

### `paged()`: splitting the tiles

```python
fixed, pages = paged([[poses of page 0], [poses of page 1]], [poses of the effects], room=32, page=64)
```

It reduces the effects to `room` tiles, moves tiles used by several pages into the fixed set while there is room,
then reduces each group to 64 other tiles. **All poses of one animation must be in one group.**
Pad `fixed` to 32 entries with blank tiles.

Rule: only the boss itself may use page tiles. The page follows the boss's animation, so projectiles, effects and
helpers must use fixed tiles.

### `Page_Load`

Call it from the boss's own init code: `LDA #{PAGES_NAME} / JSR $7106`, X = the boss's slot.
It keeps X and destroys A, Y and `$00-$02`. It turns the screen off, copies 32 tiles to `$1A00` and 64 tiles per page
to `$1C00` with that unit in R5 and hides all sprites (the old ones have lost their tiles): it fills the OAM buffer with
`$F8` and sends it to the PPU itself (`$4014`), because the next NMI skips that if the main loop is still busy. Then it
does **not** call MM4's `Screen_On`: that writes `$2001` at once, and the rest of that picture would show the old
sprites. It clears the screen-off flag (`DEC $EA`, `$FE` = `$18`), so the next NMI turns the screen on together with
the new sprites and the scroll. Call it at a moment where a short blank is acceptable. I did not measure its length.

It always copies 64 tiles for a page. If a page's data starts near the end of its bank, the tiles after `$9FFF`
come from another bank and are junk. That is harmless because no sprite uses them, but a check must compare only the
page's own tiles.

### What the NMI does

`Page_Nmi` is called from `Shot_Nmi`, which skips it while the screen is off or while a task is still running
(a slow frame: the sprites on screen are the old ones, so the page must not change).

- Stage changed, or the boss's slot is empty: map unit 7.
- The slot holds a different type: keep the current page (the boss is changing into its next form and the old
  sprites are still shown). `DoctorStart` sets `PG_TYPE` to the new type for this reason.
- Otherwise: map `Page_Units[PG_TABLE + (animation & 31)]`.

The screen-off handler (`Shot_Off`) sets R5 back to unit 7 so that loaders write there.

### Draw order

While a paged boss is in its slot, `Page_Order` replaces MM4's order (energy bars, slots 0-23, alternating with the
reverse):

| Frame | Order |
|---|---|
| even `$95` | Mega Man, boss, other objects, energy bars |
| odd `$95` | boss, Mega Man, energy bars, other objects |

- Mega Man and the boss take turns at being first, so they share the loss on a crowded line.
- Because they are drawn first, they are never the ones lost when more than 64 sprites are wanted.
- Empty slots are skipped.
- The other objects start with the one that did not fit last time. One that does not fit is removed **entirely**,
  not shown in part, and goes first next frame.
- For the boss, `Page_Order` clears `$F6` first so that both of its sprite banks are really mapped (far data).

It does not solve 8 sprites per line. I did not measure the CPU cost.

### Adding another paged boss

1. Convert the poses (steps 1-5). Group them: poses of one animation together; effects apart.
2. `paged()`, then pad `fixed` to 32.
3. `SpriteBank` for the bank of the object's type. Sprite lists: `bank.sprite(sid, parts, numbers(fixed, page))`.
   For effects use `numbers(fixed)`.
4. In `tools/boss_pages.py` add an offset constant whose indexes do not collide (or enlarge `Page_Units` and mind
   the `$72F8` limit). Add ROM to `FREE` if needed.
5. Call `pages.load(...)` in the build order in `tools/doctor_stages.py`, before `pages.write()`.
6. Write an arena overlay record in bank `$29` with the palettes and the 32 fixed tiles (the Ogre, Doctor form 1
   and Ballos phase 1 do this and pass the same data to `Page_Load`).
7. In the AI init: `Page_Load`, then `Obj_SetAnim`.
8. Add the boss to `tools/test_boss_pages.py` and `tools/verify_boss_sprites.py` (`BANK`, `ANIMATIONS`, a film
   function).

---

### Later additions (2026-12-23)
- Page set `ENDING` (tiles `$05:$AC00`, unit 7): the Doctor in the scene after Ballos has MM4's own tiles, not the last boss's page.
- `load()` takes a tuple (bank, first, last address) as a page: tiles that are already in the ROM are not stored twice.
- `python3 -I tools/verify_boss_sprites.py twins` prints the sprites of each frame: the two dragons take turns in front (`PG_SLOT`).
- Recolouring a stage's actors also moves the colours under fixed sprites that share the palettes. The Balcony moon
  (`Balcony_Sun`, `hack/grasstown_fx.asm`) went grey on grey that way; `tools/doctor_actors.py` now asserts its cream.

## 6. Verification

**Emulator rule (the user's decision):** cynes (`tools/emu.py`) and the CPU interpreter are for exploring only.
Anything that decides pass or fail, or that comes before sending a ROM, runs in **Mesen** (`tools/mesen.py`).
If the two disagree, Mesen is right. Check oddities on `build/vanilla.nes` (`VANILLA=1 ./build.sh`) before you call
them bugs.

### 6.1 `tools/test_boss_pages.py` (no emulator, about 1 s)

```sh
python3 -I tools/test_boss_pages.py [rom] [--png build/poses.png]
```

It reads sprite tables, tiles, pages and palettes **from the ROM**, draws every listed pose in both facings, and
compares with the source picture. It fails if: the mean CIELAB distance over the picture's pixels is 42 or more;
too many pixels lie outside the picture (more than 12% of its size + 4); or a single pose puts more than 8 sprites
on a line. It prints the worst error and line count per group. `--png` writes source | ROM of every pose.

| It proves | It does not prove |
|---|---|
| Table pointers, offset lists and flips are right | That the renderer or NMI shows them |
| Page data is in the ROM where `Page_Data` says | That the right page is mapped in the game |
| No tile or list was overwritten by another generator | That the palettes are loaded in the game |
| One pose alone stays within 8 sprites per line | Anything about several objects together |
| | Poses that it does not list (it skips some, e.g. the Egg Corridor countdown, the fire ball, the Doctor's effects) |

The error limit is loose. It catches broken data, not ugly art. Look at the `--png` output.

### 6.2 `tools/verify_boss_sprites.py` (Mesen)

```sh
python3 -I tools/verify_boss_sprites.py ballos        # or doctor, ogre, twins; none = all
```

Needs `build/mm4quote_wire.nes`. It plays to each fight and films frames, also after a visit to the pause menu.
For paged bosses, in every frame: the object type is right; `$A0-$BF` are the boss's tiles; `$C0-$FF` are one of
its pages; a complete pose found in the PPU's sprite list belongs to the mapped page; and each phase shows the boss
in at least two frames of three (it may be hidden while it flashes). It writes
`build/doctor-sections/sprites_<boss>.png`. **Look at those pictures.** The `twins` run has no assertions beyond
finishing without a timeout; it only films.

It does not prove full fights, the endings, palette correctness, or how much flicker a player sees.

How it reaches a fight:

- It patches a checkpoint record in banks 62 and 126: offset `$923` (Ballos, `[19,1]`), `$913` (Ogre, `[19,3]`),
  `$90B` (Twins, `[18,0]`). The record for stage `s`, checkpoint `c` is at `$C8A7 + 8*s + 4*c`.
- It writes `$1F` = 1 (checkpoint), writes `$3C` (Mega Man's invulnerability timer), and walks by button presses.
- In a debug ROM, stage select's centre portrait takes: A = stage 12, Select+A = 13, B+A = 14, Select+B+A = 15.

### 6.3 Filming an animation and counting sprites per line

Save as `film.py` outside the repository's tracked folders and run `python3 -I film.py` from the root.
This example films the Red Ogre. (I checked its calls against the code but did not run it.)

```python
import sys; sys.path.insert(0,'tools')
from tempfile import TemporaryDirectory
from verify_boss_sprites import Film

with TemporaryDirectory() as folder:
    f = Film(folder,'mine',('select','a'),(0x913,[19,3]))
    r = f.run.write(0x2D,0).hold(460,'right').wait(210)
    for i in range(24):                                  # every frame
        r.write(0x3C,250).wait(1).snap(f'{i}').read(f'{i}',0x0558+0x17).chr(f'oam{i}',0,255,'nesSpriteRam')
    res = r.go(timeout=110)
    assert not res.timeout, res.timeout
    res.save_grid('build/film.png', cols=6)
    for i in range(24):
        oam, lines = res.chr[f'oam{i}'], [0]*240
        for k in range(0,256,4):
            if oam[k] < 0xEF:                            # a sprite shows on lines Y+1 .. Y+8
                for line in range(oam[k]+1, min(oam[k]+9,240)): lines[line] += 1
        print(i, hex(res.reads[f'{i}'][0]), 'sprites', sum(b < 0xEF for b in oam[::4]), 'worst line', max(lines))
```

`Run` queues steps and then runs them in one go. Useful steps: `hold`, `wait`, `tap`, `press` + `until`, `write`,
`read`, `snap`, `chr(label, start, end, memtype)` (`nesPpuMemory`, `nesSpriteRam`, `nesPaletteRam`, `nesChrRam`),
`log_writes`.

Do not run two Mesen jobs at once: they share the settings file, the save folder and the X display `:97`.
If several people share a machine, wrap each command in one lock file with `flock`, and keep a command under about
a minute.

### 6.4 The pause menu

Always pause and resume during your check (`Film.pause`, or `tap('start', after=70)` twice). The menu changes `$22`
and reloads graphics. Compare the CHR bytes of your tiles before and after. Also test death and respawn.

### 6.5 Older tests

| Command | Kind | What |
|---|---|---|
| `python3 tools/test_egg_corridor.py` | CPU | stage 12 data and enemies |
| `python3 tools/test_doctor_behavior.py` | CPU | Doctor stage AI |
| `python3 tools/test_doctor_sprites.py` | CPU | the **old** converter only (`tools/doctor_sprites.py`) |
| `python3 tools/test_doctor_fortress.py` | Mesen | stages 13-15 sections, Ogre, Doctor |
| `python3 tools/test_egg_pause.py` | Mesen | pause and resume, Twin Dragons |
| `python3 tools/verify_ballos.py` | Mesen | Ballos |
| `python3 tools/verify_doctor_crystal.py` | Mesen | the Doctor's crystal |
| `tools/check.sh` | build | the vanilla build is still identical to MM4 |

These need plain `python3` (with `-I` they cannot import their neighbours).
`python3 tools/test_ballos_sprites.py` (CPU, about 40 s) converts Ballos again and checks the tile pages (32 fixed, 64 a
page), that every pose's tiles are in one page, and at most 8 sprites a line.

`tools/doctor_sprites.py` (`sprite_choices`, `pack_poses`, `fit_tiles`) is the older one-layer method. Nothing but
its own test imports it. Do not use it for new work. Mega Man uses a third method (`tools/megaman_sheet.py`):
a hand-made layout file, checked pixel for pixel against the user's sheet.

---

## 7. Pitfalls

| Symptom or trap | Cause | Cure |
|---|---|---|
| Colours turn grey or blue | Nearest-colour or RGB matching | CIELAB with Mesen's palette, and pins per shade |
| Tiles or tables become garbage after an unrelated change | A "free" hole was padding of another generator | Check every writer of the bank; claim ranges |
| Junk tiles after a page | Page data crosses `$A000`; `Page_Load` copies 64 tiles anyway | Harmless if unused; compare only the page's tiles |
| A value is wrong after a routine | `PLA` overwrote a value still needed in A (and changed the flags) | Pull first, then load; or keep the value in X, Y or zero page |
| A boss flickers in bands | Head and body converted separately: over 8 sprites a line | Compose one picture, then convert; use `low` and `row` |
| `row=7` but 8 or more sprites on a line | `row` and `low` limit only overlays | Check `convert`'s third result; make the picture narrower |
| Small enemies lose their faces | Tile merging favoured big pictures | `Pose` weight (keep it); convert them with their own `cost` |
| Art is right facing left, scrambled facing right | Only one offset list written | Write both sets, `2*sid` and `2*sid+1` (`SpriteBank.sprite` does). Effects placed by hand need flipped offsets too |
| Object vanishes on spawn | It shows sprite 0, or an animation number that its new sprite bank does not define | Define every number the AI and spawner use; use a clear tile to hide |
| Hurt blink never ends | Animation number 0 | Never use 0 |
| Wrong tiles only in one pose | Its animation number is missing from `pages.load`'s lists | List it; poses of one animation on one page |
| A projectile changes shape when the boss changes pose | It uses page tiles | Put it in the fixed set |
| Sprites garbled after pause or a room change | A native reload overwrote the tiles or left R0 on another unit | Test pause and respawn; disable the native overlay |
| Charged shot garbled on one stage | Two users of one CHR-RAM unit | See the unit table |
| Object flies off, or counters change by themselves | RAM clash. `$60E7-$60F4` belong to the wire and the bass engine; `$60F5-$60F8` to the bosses | Search `hack/` for an address before using it |
| Shots are blocked by a decoration | It shares a type with hostile objects (the Red Crystal is type `$BB`) | Check the shared damage guard |
| Code jumps to `$0000` | **xkas assembles an undefined label, or a `define` used before it is made, as 0, silently** | Check new tables and pointers in the built ROM; include `define`s first |
| `ASL A` does the wrong thing | xkas assembles it as `ASL $0A` | Write `ASL` or `LSR` alone |
| Other xkas traps | `warnpc X` fails when code reaches X (an exact fit needs X+1); `#$5D+4` does not parse; long-branch errors give no line | Use a `define`; add `warnpc` guards |
| numpy import fails with a strange error | Your scratch script is named `dis.py` (or another module name) and shadows Python's | Rename it (`disasm.py`) |

---

## 8. Worked example: a fifth pose for the Last Cave bat (stage 13)

The bat (`ActNpc242`, AI type 6 in `hack/doctor_actors.asm`) plays animation `$88`: four pictures of 16x16 from
`Npc/NpcRed.pbm` at `x = 32 + 16*i, y = 32`, delay 2. We add a fifth step. The sheet has no fifth picture in that
row, so for this example we take the right-facing first frame at `(32,48)`. It is easy to see in game. Use your own
rectangle for real work.

**1. Add the picture** in `actor_art` (`tools/doctor_actors.py`). A rectangle next to the others only needs a larger
frame count in `ANIMATIONS`. This one is elsewhere, so replace the `out.append(...)` line with:

```python
        frames = [(sheet[y:y+h,x+w*i:x+w*(i+1)],anchor or h//2) for i in range(count)]
        if key == 0x88:                                     # fifth step, not beside the other four
            frames.append((sheet[48:64,32:48],anchor or h//2))
        out.append((key,delay,frames))
```

**2. Add a sprite number.** `build_actors` has exactly 38 numbers for 38 pictures. Without a new one the build stops
with `StopIteration`. `$50` is free in bank `$5D` (its table entries `$B850/$BA50` and offset sets `$A0/$A1` are
zero in the ROM):

```python
    ids = iter([*range(0x4A,0x50),*range(0x65,0x80),*range(0x33,0x38),0x50])
```

Check a new number the same way before you use it.

**3. Nothing else.** The palettes are `ACTORS[13]` already. The animation, sprite, offsets and tiles are written by
the existing loop. The AI already sets `$88`. `test_boss_pages.py` walks `actor_art`, so it checks the new step.

**4. Audit** with the script of step 4. Measured with steps 1 and 2 applied in memory:

| | tiles | pictures | sprites of the new pose | bytes left for lists in bank `$5D` |
|---|---|---|---|---|
| before | 47 / 96 | 14 | | 1197 |
| after | 47 / 96 | 15 | 4 (it adds no tile) | 1170 |

Sprites of all poses: `[4,4,4,7,8,9,1,1,2,2,4,5,4,5,4]`.

**5. Build and test:**

```sh
(./build.sh && python3 -I tools/debug_rom.py && python3 -I tools/debug_rom.py --with-wire) > build/build.log 2>&1
grep "Doctor 13\|bytes left" build/build.log
python3 -I tools/test_boss_pages.py build/mm4quote.nes --png build/poses.png
python3 -I tools/verify_boss_sprites.py ogre        # stage 13's arena still works
```

**6. See it in Mesen.** Start stage 13 with `mm4quote_wire.nes` (Select+A on the centre portrait), reach a bat and
film it with the loop of 6.3, reading `$0558,x` for its slot. Check that the fifth step appears, both facings are
right, and the pause menu leaves it intact.

I ran steps 1, 2 and the conversion in memory, without writing files. I did not build this change or run it in Mesen.

---

## 9. Reference

### Files

| File | Role |
|---|---|
| `tools/layered_sprites.py` | converter, `Colours`, `Pose`, `reduce_tiles`, `paged` |
| `tools/boss_pages.py` | `Pages`, `SpriteBank`, `numbers`, `FREE` |
| `tools/source_palette.py` | palettes and pins |
| `tools/nes_palette.py` | NES colours, Mesen's palette, CIELAB |
| `tools/doctor_stages.py` | build entry for stages 12-15 and their sprite banks |
| `tools/doctor_actors.py` | small enemies of stages 13-15 |
| `tools/egg_corridor.py` | stage 12 enemies and Twin Dragons |
| `tools/doctor_boss.py` | Doctor art |
| `tools/ballos_sprites.py` | Ballos art and animations |
| `tools/doctor_fortress.py` | Red Ogre art (`ogre_art`, `ogre_sprites`, `red_ogre`) |
| `tools/test_boss_pages.py`, `tools/verify_boss_sprites.py` | checks |
| `tools/mesen.py` | Mesen driver |
| `hack/boss_pages.asm` | paging, NMI, draw order |
| `hack/shot_tiles.asm` | RAM copy at reset, shot copies, NMI entry |
| `hack/grasstown_fx.asm` | rain and Balcony sky units, sun |
| `hack/gen/` | generated; do not edit |

### Commands

| Command | Time |
|---|---|
| Build (all three ROMs) | about 40 s |
| `test_boss_pages.py` | about 1 s |
| Converting one stage's enemies | 1-4 s |
| Converting one boss | 1-3 s |
| `verify_boss_sprites.py <boss>` | not measured; `go()` stops at 110 s |
| 6502 disassembly | any tool; bank `b` is at file offset `16 + b*$2000` |

### Memory map (sprite related)

| Place | Contents |
|---|---|
| `$0200-$02FF` | OAM buffer |
| `$0300-$05CF` | object arrays (3.3) |
| `$0600-$061F`, `$0620-$063F` | palettes now, and the copy they are restored from; `$18` = upload |
| `$22`, `$95`, `$97` | stage, frame counter, next free OAM byte |
| `$F2`, `$F5`, `$F6` | last `$8000` select, PRG bank at `$8000`, at `$A000` |
| `$EA` | nonzero: screen off |
| `$6D00-$6FFF` | MM4's sprite loop, OAM clear and energy bars, unrolled (`hack/draw_fast.asm`); objects with a special case go on in MM4's loop at `$DDC3` |
| `$7100-$72F7`, `$72F8-$72FF` | paging code and variables |
| `$7300-$74A1` | shot-copy code and tables |
| `$7F00-$7FFF` | split IRQ, NMI and Wire hooks, rain variables |
| `$3E:DB3A` | object draw; `$DB41` hooked to `$7103` |
| `$3E:DB72` | draw one object (called through `$7FDB`) |
| `$3E:DC67` | sprite bank by type, then animation and OAM build |
| `$4B:BB20`, `$4B:BE00` | paging code source, `Page_Data` |
| `$4F:B9F8` | the Doctor's second-form palettes |
