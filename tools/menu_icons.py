"""Pause-menu icons of the new boss weapons (user, 2026-12-18: "give the appropriate
icons"). Writes hack/gen/menu_icons.asm (bank $78 data, uploaded by Menu_Names in
hack/weapons_mm.asm while the menu is open) and build/shots/menu_icons.png (preview).

MM4 draws an owned weapon's icon twice: grey BG tiles (BG palette 0) and, while the cursor
is on it, four sprites over them in one of the menu's fixed sprite palettes. Each icon is
16x16; colour indices 1-3 of its sprite palette; the grey BG copy maps them by brightness.
  Misery (slot 4, BLACK WIND):   a ring of small orbs, like her shield    sprite palette 3
  Shovel Knight (9, SHOVEL DROP): a shovel                               sprite palette 1
  Mario (11, FIRE FLOWER):       a fire flower                           sprite palette 0
  The AI agents (8, PROMPT):     a terminal window                       sprite palette 3
  Doc Robot (13, DOC ROULETTE):  a roulette wheel (a random weapon)      sprite palette 2
Tiles: BG = MM4's icon tiles of the same slot; sprites = Toad's / Drill's own, Mario and Doc
take the removed Ring Boomerang's and Dust Crusher's (MM4 mirrors one tile for Pharaoh and
Skull, which these icons can't use).
    python3 -I tools/menu_icons.py
"""
import math, os

OUT = "hack/gen/menu_icons.asm"
PREVIEW = "build/shots/menu_icons.png"
# the menu's palettes ($3C:9AE3), NES colour numbers of indices 1-3
SP_PAL = {0: (0x30, 0x18, 0x16), 1: (0x30, 0x20, 0x21), 2: (0x30, 0x37, 0x18), 3: (0x2C, 0x11, 0x29)}
BG_PAL = (0x30, 0x10, 0x00)


def ring():
    g = [["."] * 16 for _ in range(16)]
    for k in range(6):
        a = math.pi / 2 + k * math.pi / 3
        cx, cy = 7.5 + 4.6 * math.cos(a), 7.5 - 4.6 * math.sin(a)
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - cy)
                if d < 1.6:
                    g[y][x] = "1" if (x < cx and y < cy and d > 0.6) else "2"
                elif d < 2.3 and g[y][x] == ".":
                    g[y][x] = "3"
    return ["".join(r) for r in g]


def wheel():
    g = [["."] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            d = math.hypot(dx, dy)
            if d < 1.8:
                g[y][x] = "3"
            elif d < 6.2:
                g[y][x] = "1" if int((math.atan2(dy, dx) + math.pi) / (math.pi / 4)) % 2 else "2"
            elif d < 7.6:
                g[y][x] = "3"
    return ["".join(r) for r in g]


SHOVEL = ["................",
          "...........333..",
          "...........3.3..",
          "...........333..",
          "..........1.....",
          ".........1......",
          "........1.......",
          ".......1........",
          "....3331........",
          "...313333.......",
          "..3133333.......",
          ".31333333.......",
          ".3133333........",
          ".333333.........",
          "..333...........",
          "................"]
FLOWER = ["................",
          "....33333333....",
          "..331111111133..",
          ".33113333331133.",
          ".31133333333113.",
          ".33113333331133.",
          "..331111111133..",
          "....33333333....",
          ".......22.......",
          ".22....22....22.",
          ".222...22...222.",
          "..222..22..222..",
          "...2222222222...",
          "....22222222....",
          "......2222......",
          "................"]

WHIP = ["................",
        ".....2222.......",
        "...22111122.....",
        "..2112222112....",
        "..212....212....",
        "..212....212....",
        "...222..212.....",
        "......2212......",
        ".....2112.......",
        "....212233......",
        "...212.3133.....",
        "..212..3313.....",
        ".332....33......",
        "313.............",
        "33..............",
        "................"]

PROMPT = [".22222222222222.",
          "2222222222222222",
          "2121212222222222",
          "2222222222222222",
          "2..............2",
          "2..............2",
          "2..33..........2",
          "2...33.........2",
          "2....33........2",
          "2.....33.......2",
          "2....33........2",
          "2...33.........2",
          "2..33..11111...2",
          "2......11111...2",
          "2..............2",
          ".22222222222222."]

# slot: (name, grid, sprite palette, sprite tiles TL, BG tiles TL / BL, grey map of 1-3)
ICONS = [
    (4, "misery", ring(), 3, 0x04, (0x2A, 0x3A), {"1": 1, "2": 3, "3": 2}),
    (7, "trevor", WHIP, 2, 0x0C, (0x54, 0x64), {"1": 1, "2": 2, "3": 3}),
    (9, "shovel", SHOVEL, 1, 0x06, (0x4C, 0x5C), {"1": 1, "2": 1, "3": 2}),
    (11, "mario", FLOWER, 0, 0x08, (0x4A, 0x5A), {"1": 1, "2": 3, "3": 2}),
    (13, "doc", wheel(), 2, 0x0A, (0x52, 0x62), {"1": 1, "2": 2, "3": 3}),
    # last: its data lies apart (PromptIcon_Data). Sprite tiles of the mirrored icons that are gone (Bright, Pharaoh, Skull)
    (8, "prompt", PROMPT, 3, 0x02, (0x48, 0x58), {"1": 1, "2": 2, "3": 1}),
]


def tile(grid, tx, ty, cmap=None):
    p0, p1 = [], []
    for r in range(8):
        a = b = 0
        for c in range(8):
            ch = grid[ty * 8 + r][tx * 8 + c]
            v = 0 if ch == "." else (cmap[ch] if cmap else int(ch))
            a |= (v & 1) << (7 - c)
            b |= (v >> 1) << (7 - c)
        p0.append(a); p1.append(b)
    return p0 + p1


def main():
    L = ["; generated by tools/menu_icons.py - do not edit", "",
         "; 16 chunks of two tiles (32 bytes): PPU address, then the patterns",
         "MenuIcon_Data:"]
    for slot, name, g, pal, sp, (bg_t, bg_b), cmap in ICONS:
        assert len(g) == 16 and all(len(r) == 16 for r in g), name
        if name == "prompt":
            L += ["MenuIcon_End:", "org $BF30                       ; after bank $78's pointer tables", "PromptIcon_Data:"]
        for ty, bgid, spid in ((0, bg_t, sp), (1, bg_b, sp + 0x10)):
            for addr, cm in ((bgid * 16, cmap), (0x1000 + spid * 16, None)):
                data = tile(g, 0, ty, cm) + tile(g, 1, ty, cm)
                L.append(f"  db ${addr >> 8:02X}, ${addr & 255:02X}   ; {name} {'BG' if cm else 'sprite'} row {ty}")
                for i in range(0, 32, 16):
                    L.append("  db " + ", ".join(f"${v:02X}" for v in data[i:i + 16]))
    L += ["  warnpc $BFB9", "org MenuIcon_End"]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(L) + "\n")
    print("wrote", OUT)
    try:
        from PIL import Image
        import sys
        sys.path.insert(0, os.path.dirname(__file__))
        from nes_palette import NES as NP
    except Exception:
        NP = None
    if NP is None:
        return
    im = Image.new("RGB", (len(ICONS) * 40, 2 * 20), NP[0x0F])
    for i, (slot, name, g, pal, sp, bgt, cmap) in enumerate(ICONS):
        for y in range(16):
            for x in range(16):
                ch = g[y][x]
                if ch != ".":
                    im.putpixel((i * 40 + 2 + x, 2 + y), NP[SP_PAL[pal][int(ch) - 1]])
                    im.putpixel((i * 40 + 2 + x, 22 + y), NP[BG_PAL[cmap[ch] - 1]])
    os.makedirs(os.path.dirname(PREVIEW), exist_ok=True)
    im.resize((im.width * 6, im.height * 6), Image.NEAREST).save(PREVIEW)
    print("preview", PREVIEW)


if __name__ == "__main__":
    main()
