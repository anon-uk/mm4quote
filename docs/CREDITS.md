# The credits roll

User, 2026-12-23: "can you make the credits be exactly how cave story's credits roll?"

What was taken from Cave Story is the way its credits move: black screen, white names rolling up the right half at 25 pixels
a second (half a pixel a frame at 50 fps), a character left of each name, a picture on the left half that slides in and out
sideways, then a list without a picture. What it shows is this game's: its stages, bosses, enemies and names. None of Cave
Story's illustrations, text or cast is in it.

Order of the ending: castle, train ride with MM4's staff names (as before), **this roll**, stars with PRESENTED BY CAPCOM (as
before). The roll replaces MM4's roll call of the robot masters and the list of names over the stars; the people named in both
are in it. The Way Back Home plays through (docs/MUSIC.md).

## Files
| | |
|---|---|
| `tools/credits_roll.py` | what is shown (`roll()`: one line per name, character, picture, pause), and the data. Last step of `build.sh`, on the finished ROM |
| `hack/credits_roll.asm` | the engine |
| `hack/gen/credits_art.json` | which tiles the characters and pictures are made of: hashes, places, colours. No art |
| `tools/verify_credits_roll.py [0/1]` | Mesen, about 80 s a part: every sampled frame against a picture drawn from `roll()`, all pixels; and that all picture data is written between the frames |
| `tools/verify_way_back_home.py` | Mesen, about 2 min: the whole ending as it is played, song and last scene |

## Changing it
- Text, order, pauses: `roll()`. `T(text, rows until the next entry, column, character)`. A row is 8 pixels, about a third
  of a second. Text beside a picture starts at column 19, or 22 next to a character (`R`, `N`), and ends at column 31: 13 or 10 letters, A-Z and space.
- `python3 -I tools/credits_roll.py build/mm4quote.nes -v` shows the space left. The tool stops when a rule is broken: two
  characters on the screen that need different colours in one palette, more than 8 sprites side by side, more than 128 tiles in
  a picture (Plains needs over 200 in every view tried, so Shovel Knight has none), a picture asked for while the last one moves.
- A new character: `credits_art.json`, `cast`: `[y, x, hash, flip bits, colours]` per sprite, the first in front. A new
  picture: `tiles` (hash + palette number), `cells` (16 x 30 numbers of tiles), `palettes`. They were read from Mesen's
  tile memory, sprite list and palette while the stage ran. The hash is `digest()` of the 16 bytes of the tile; a tile has to
  be somewhere in the ROM as plain bytes.

## How the engine works
- **Text at one pixel a step, pictures standing still.** The screen does not scroll. The font lies in the tile memory in eight
  heights (units 8-23): glyph `g` shifted up by `p` pixels as tile `$80+g`, and the part of the row below that shows as `$C0+g`.
  One MMC3 register picks the height. Every 8 pixels the other nametable, written meanwhile, is shown with the text a row higher.
- **Slides** scroll sideways 24 pixels a frame. Text has to stay where it is, so it is written again 3 columns further each
  frame. That is too much for the time between two frames: the last writes happen while the bottom 33 lines are kept black.
- Pictures: units 24-25. Each has 16 colours and up to 128 tiles, loaded a few at a time while the one before is shown.
- Code: `$53:$B290` main, `$5D:$B355` pictures, `$46:$BE9A` setup, `$41:$B653` copied to `$7900`, `$5A:$B6B0` copied to `$7A20`.
  State `$7890-$7CFF`, write lists `$7500-$7860`, text `$0300-$04FF` (objects are not used here). The raster hook at `$7300` is
  borrowed and put back. Battery save data is not touched (`$6000-$74FF` and `$7CD0-$7FFF` compared before and after).
- Data: holes between other code (`ROOM` in the tool). The tool stops if one is no longer empty. `tools/boss_pages.py`
  `CREDITS` keeps the sprite and tile pools out of the engine.

## Traps
- `$F0` is the ride's split. MM4 cleared it in the code this replaces; without that the scene after the roll was white down
  to line 97. A test that skips the ride does not show it: look at the real ending too.
- `$A000` = 0 (two nametables) is set by the ride; the engine sets it itself.
- Bank 0 holds art, so a list of tiles ends with `$FF`, not 0.
- `$50:$A22F-$A500` is empty in the normal ROM but is the debug ROM's stage list.
