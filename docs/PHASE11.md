# Phase 11: Cave Story weapon menu (design, in progress)

Historical design notes below. The menu is implemented; Phase 9 adds the terminal
art and passive equipment entries. See `PHASE9.md` for current behaviour and tests.
Native Rush IDs are Jet=2 and Marine=3 (corrected from earlier reversed labels).

Target: `docs/menu_mockup.png` / `docs/menu_preview.gif` (approved look).

## MM4's pause menu (what we keep)
- `Pause_Menu` (`$3C9600`): saves the stage state, turns rendering off (`$3EC369`), loads graphics set `$14` (`$3EDA05`), draws the menu screen as "stage `$10`" (columns via `$3FE262`, `$1D` = `$40-$7F`), palette from `$3C9AE3` (32 bytes) and 11 sprites from `$3C9E51`, then each slot's name/energy (`$3C9885` per `$B0+y`, `$3C9A86` if not owned) and the E-tank/lives counts (`$3C98D0`); rendering back on (`$3EC373`).
- Loop: Start/A (`$14 & $90`) selects; otherwise `$3C9922` (cursor, `$0138`). Cursor 7 = E-tank (`$3C96E8`: refills `$B0` with sound `$29`), `$3C9B71` = cursor slot → weapon (`$FF` = empty), cursors 10-12 = Rush items (a short animation first).
- Exit (`$3C9720`/`$3C976F`): sound `$30`, rendering off, graphics sets `$15`, the stage's, and `$30+$A0`; the stage redrawn; palette from `$07B0` and the weapon's from `$3C9B04`; slots 1-4 deleted.
- Menu screen = nametable 1 (`$2400`), background tiles `$00-$7A` only. **Background tiles `$80-$FF` hold the stage's graphics during the menu and are reloaded on exit**: 128 tiles free for the new screen, uploaded while rendering is off.

## Plan
1. **Screen**: replace the "stage `$10`" drawing with our own nametable (RLE data in bank `$46`), written while rendering is off: Cave Story's bead frame and yellow line, ARMS / ITEM titles, the description line, REST + Quote's head.
2. **Tiles** (background `$80-$FF`): frame, titles, 9 weapon icons and the item icons (16×16 = 4 tiles each; 4 background palettes shared between them, icons quantised to the closest), Lv/EXP box. Text uses MM4's menu font (already in `$00-$7A`).
3. **Dynamic parts** through the PPU queue (`$0780`) while the menu is shown: the selected weapon's name, Lv digit, EXP bar and ammo; tank counts; lives.
4. **Cursor**: Cave Story's rounded box as 4 corner sprites (2 per scanline), blinking; ARMS row (9) and ITEM grid (6 per row) with Cave Story's movement (left/right in a row, up/down between rows).
5. **Selection**: ARMS → equip (`$A0`), as MM4's selection does; ITEM → E-tank / W-tank use, Rush Marine / Wire / Balloon equip (MM4's cursor values 7, 10-13 behind the scenes, so MM4's own code does the work).
6. **Tests**: Mesen screenshots compared with the mockup; every weapon and item selectable; tanks refill; enter/leave in a boss fight and on a ladder.
