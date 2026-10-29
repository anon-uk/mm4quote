# Phase 11: the Cave Story weapon menu's screen as real NES data (docs/PHASE11.md):
# background tiles (all 256: MM4 reloads them when the menu closes), the static
# nametable + attributes, the 4 background palettes, and where the changing parts go.
# Writes hack/gen/menu_gfx.asm (bank $47) and a preview drawn from that same data only.
#   python3 -I tools/menu2chr.py [preview.png]
import os, sys, struct, zlib
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
from pbm import Bmp

CS = "CSE2/game_english/data/"
OUT_ASM = "hack/gen/menu_gfx.asm"
MENU_BANK = 0x47
rom = open("build/vanilla.nes", "rb").read()[16:]

# --- NES colours (2C02, approximate) ---
NES = [(84,84,84),(0,30,116),(8,16,144),(48,0,136),(68,0,100),(92,0,48),(84,4,0),(60,24,0),(32,42,0),(8,58,0),(0,64,0),(0,60,0),(0,50,60),(0,0,0),(0,0,0),(0,0,0),
       (152,150,152),(8,76,196),(48,50,236),(92,30,228),(136,20,176),(160,20,100),(152,34,32),(120,60,0),(84,90,0),(40,114,0),(8,124,0),(0,118,40),(0,102,120),(0,0,0),(0,0,0),(0,0,0),
       (236,238,236),(76,154,236),(120,124,236),(176,98,236),(228,84,236),(236,88,180),(236,106,100),(212,136,32),(160,170,0),(116,196,0),(76,208,32),(56,204,108),(56,180,204),(60,60,60),(0,0,0),(0,0,0),
       (236,238,236),(168,204,236),(188,188,236),(212,178,236),(236,174,236),(236,174,212),(236,180,176),(228,196,144),(204,210,120),(180,222,120),(168,226,144),(152,226,180),(160,214,228),(160,162,160),(0,0,0),(0,0,0)]
BG = 0x01                                   # universal background: Cave Story's navy
PALS = [(0x0F, 0x12, 0x38),                 # 0 frame: black, blue beads, yellow line
        (0x0F, 0x30, 0x38),                 # 1 text: shadow, white, yellow (EXP, titles)
        (0x1A, 0x0F, 0x30),                 # 2 icons: green frame, black, white
        (0x1A, 0x0F, 0x27)]                 # 3 icons: green frame, black, orange

# --- tiles ---
tiles, tile_id = [], {}
def tile(rows):
    """rows: 8x8 of colour indices 0-3 -> tile number (deduplicated)"""
    rows = tuple(tuple(r) for r in rows)
    if rows not in tile_id:
        tile_id[rows] = len(tiles)
        tiles.append(rows)
    return tile_id[rows]
BLANK = tile([[0] * 8] * 8)
SOLID1 = tile([[1] * 8] * 8)                # outside the window: black (palette 0)

def near(rgb, choices):
    return min(choices, key=lambda c: sum((a - b) ** 2 for a, b in zip(NES[c], rgb)))

nt = [[BLANK] * 32 for _ in range(30)]
attr = [[1] * 16 for _ in range(15)]        # palette per 16x16 area (default: text)
def put_image(px, col, row, pal):
    """px: {(x, y): colour index 1-3}, drawn from tile (col, row)"""
    w = max(x for x, _ in px) + 1 if px else 8
    h = max(y for _, y in px) + 1 if px else 8
    for ty in range((h + 7) // 8):
        for tx in range((w + 7) // 8):
            nt[row + ty][col + tx] = tile([[px.get((tx * 8 + x, ty * 8 + y), 0) for x in range(8)] for y in range(8)])
    for ty in range(row // 2, (row + (h + 7) // 8 + 1) // 2):
        for tx in range(col // 2, (col + (w + 7) // 8 + 1) // 2):
            attr[ty][tx] = pal

def cs_image(b, sx, sy, w, h, pal):
    """Cave Story art -> colour indices of NES palette `pal` (nearest colour)"""
    choices = PALS[pal]
    out = {}
    for y in range(h):
        for x in range(w):
            v = b.px(sx + x, sy + y)
            if v:
                c = near(b.pal[v], (BG,) + choices)
                if c != BG:
                    out[(x, y)] = 1 + choices.index(c)
    return out

def best_pal(b, sx, sy, w, h, pals=(2, 3)):
    def err(p):
        choices = (BG,) + PALS[p]
        return sum(min(sum((a - c) ** 2 for a, c in zip(NES[k], b.pal[b.px(sx + x, sy + y)])) for k in choices)
                   for y in range(h) for x in range(w) if b.px(sx + x, sy + y))
    return min(pals, key=err)

# window frame: Cave Story's blue beads on black around a yellow line, navy inside
for r in range(30):
    for c in range(32):
        if r in (0, 29) or c in (0, 31):
            nt[r][c] = SOLID1
for y in (0, 14):
    attr[y] = [0] * 16
for a in attr:
    a[0] = a[15] = 0
def bead_edge(vertical, flip):
    """8x8: beads (colour 2) on black (1) in the outer 5 px, the yellow line (3), then navy"""
    rows = []
    for y in range(8):
        row = []
        for x in range(8):
            u, v = (y, x) if vertical else (x, y)          # u along the edge, v across it
            v = 7 - v if flip else v
            if v < 5:
                d = abs((u % 7) - 3)
                row.append(2 if d + abs(v - 2) <= 2 else 1)
            elif v == 5:
                row.append(3)
            else:
                row.append(0)
        rows.append(row)
    return rows
TOP, BOT = tile(bead_edge(False, False)), tile(bead_edge(False, True))
LEFT, RIGHT = tile(bead_edge(True, False)), tile(bead_edge(True, True))
def corner(fx, fy):
    rows = []
    for y in range(8):
        row = []
        for x in range(8):
            xx, yy = (7 - x if fx else x), (7 - y if fy else y)
            if xx < 5 or yy < 5:
                row.append(1 if (xx < 5 and yy < 5) or (xx + yy) % 3 else 2)
            elif xx == 5 or yy == 5:
                row.append(3)
            else:
                row.append(0)
        rows.append(row)
    return rows
for c in range(2, 30):
    nt[1][c], nt[28][c] = TOP, BOT
for r in range(2, 28):
    nt[r][1], nt[r][30] = LEFT, RIGHT
nt[1][1], nt[1][30], nt[28][1], nt[28][30] = tile(corner(0, 0)), tile(corner(1, 0)), tile(corner(0, 1)), tile(corner(1, 1))
for r in (1, 28):
    for c in range(16):
        attr[r // 2][c] = 0
for r in range(15):
    attr[r][0] = attr[r][15] = 0

# --- font: MM4's title font (bank $14), white with a black shadow (palette 1) ---
FONT = {**{str(d): d for d in range(1, 10)}, "0": 0x18, **{c: 0x0A + i for i, c in enumerate("ABCDEF")},
        **{c: 0x10 + i for i, c in enumerate("GHIJKLMNOPQRSTUV")}, **{c: 0x20 + i for i, c in enumerate("WXYZ")},
        "-": 0x26, ".": 0x25, "/": 0x29}
font = {}
for ch, t in FONT.items():
    d = rom[0x14 * 0x2000 + t * 16: 0x14 * 0x2000 + t * 16 + 16]
    rows = [[(((d[y] >> (7 - x)) & 1) | (((d[y + 8] >> (7 - x)) & 1) << 1)) for x in range(8)] for y in range(8)]
    font[ch] = tile([[{0: 0, 1: 1, 2: 2, 3: 2}[v] for v in r] for r in rows])
font[" "] = BLANK
def text(s, col, row):
    for i, ch in enumerate(s):
        nt[row][col + i] = font[ch]

tb = Bmp(CS + "TextBox.pbm")
arms = Bmp(CS + "ArmsImage.pbm")
items = Bmp(CS + "ItemImage.pbm")

# titles (Cave Story's own art)
put_image(cs_image(tb, 80, 48, 64, 8, 1), 2, 3, 1)       # --ARMS--
put_image(cs_image(tb, 80, 56, 64, 8, 1), 2, 11, 1)      # --ITEM--

# weapon row: 9 icons, 3 tiles apart (every icon gets attribute areas of its own)
# the ARMS row, in Cave Story's order: (ArmsImage cell, name, $A0 slot; hack/weapons.asm)
ARMS = [(2, "POLAR STAR", 0), (1, "SNAKE", 4), (3, "FIREBALL", 5), (5, "MISSILE LAUNCHER", 6),
        (7, "BUBBLER", 7), (9, "BLADE", 10), (13, "SPUR", 11)]
WEAPONS = [a[0] for a in ARMS]
ARMS_COL = [2 + 3 * i for i in range(len(ARMS))]
ARMS_ROW = 4
WARM = {3}                                                # Fireball: the orange palette
for i, cell in enumerate(WEAPONS):
    p = 3 if cell in WARM else best_pal(arms, cell * 16, 0, 16, 16)
    put_image(cs_image(arms, cell * 16, 0, 16, 16, p), ARMS_COL[i], ARMS_ROW, p)

# Lv / EXP box (row 8): "Lv" art, a digit, a 5-tile box filled 0-40 px
LV_ROW, LV_COL, EXP_COL, AMMO_COL = 8, 2, 6, 13
put_image(cs_image(tb, 80, 80, 16, 8, 1), LV_COL, LV_ROW, 1)
box = cs_image(tb, 0, 72, 40, 8, 1)
fill = cs_image(tb, 0, 80, 40, 8, 1)
EXP_TILES = []                                            # [k][f]: tile k of the box with f px filled
for k in range(5):
    EXP_TILES.append([tile([[ (fill if k * 8 + x < k * 8 + f else box).get((k * 8 + x, y), 0) for x in range(8)] for y in range(8)])
                      for f in range(9)])

# item grid: 6 per row, 5 tiles apart, rows 12 and 16
# (icon: ItemImage cell or a 2-letter placeholder, name, $A0 it equips or None = the E-tank)
# MM4's own items for now; Cave Story's (Booster 2.0 23, Air Tank 21, Arms Barrier 19,
# Whimsical Star 38) join as they're built.
# Rush Coil / Rush Jet: replaced by the Booster 2.0 (booster.asm, passive; user 2026-10-29)
# Balrog takes Rush Jet's slot ($A0 2), always available (user, 2026-10-29; menu.asm Menu_ItemOwned).
# His icon for the 16x16 item box (Cave Story has none; user's pick "A"): his flying frame
# (NpcGuest.pbm, ActNpc356) at half size, each 2x2 block black if it has 2+ outline pixels,
# else its commonest colour (palette E in the text palette: 1 black, 2 white, 3 yellow)
def balrog_icon():
    b = Bmp(CS + "Npc/NpcGuest.pbm")
    cm = {97: 1, 98: 1, 99: 2, 100: 2, 101: 2, 102: 3, 103: 3}
    rows = [["."] * 16 for _ in range(16)]
    for y in range(12):
        for x in range(16):
            v = [cm.get(b.px(244 + 2 * x + dx, 128 + 2 * y + dy), 0) for dy in (0, 1) for dx in (0, 1)]
            nz = [k for k in v if k]
            if len(nz) >= 2:
                rows[y + 2][x] = str(1 if v.count(1) >= 2 else max(set(nz), key=nz.count))
    return ["".join(r) for r in rows]
BALROG_ICON = balrog_icon()
# Health refill terminal, ActNpc017's first 16x16 frame in NpcSym.pbm.
def terminal_icon():
    b = Bmp(CS + "Npc/NpcSym.pbm")
    px = cs_image(b, 288, 0, 16, 16, 1)
    for y in range(4, 12):                  # its screen without the heart: the E-tank count
        for x in range(3, 12):              # goes there (a sprite, menu.asm Menu_Frame)
            px[x, y] = 3
    return ["".join(str(px[x, y]) if (x, y) in px else "." for x in range(16)) for y in range(16)]

def passive_icon(cell):
    sx, sy = (cell % 8) * 32, (cell // 8) * 16
    px = cs_image(items, sx, sy, 32, 16, 1)
    xs, ys = [x for x, y in px], [y for x, y in px]
    left, top = min(xs), min(ys)
    w, h = max(xs) - left + 1, max(ys) - top + 1
    scale = min(1, 16 / w, 16 / h)
    dw, dh = max(1, round(w * scale)), max(1, round(h * scale))
    out = {(x + (16 - dw) // 2, y + (16 - dh) // 2): px.get((left + x * w // dw, top + y * h // dh), 0)
           for y in range(dh) for x in range(dw)}
    return ["".join(str(out.get((x, y), 0)) if out.get((x, y), 0) else "." for x in range(16)) for y in range(16)]

ITEMS = [(terminal_icon(), "E TANK", None), ("RM", "RUSH MARINE", 3), (BALROG_ICON, "BALROG", 2), ("WI", "WIRE", 12), ("BA", "BALLOON", 13),
         (passive_icon(19), "ARMS BARRIER", 0x80), (passive_icon(38), "WHIMSICAL STAR", 0x81),
         (passive_icon(23), "BOOSTER 2.0", 0x82), (passive_icon(21), "AIR TANK", 0x83)]   # always owned (booster.asm; Air Tank: PLAN)
ITEM_POS = [(2 + 5 * (i % 6), 12 + 4 * (i // 6)) for i in range(len(ITEMS))]
COUNT_COL = 2                                             # tank counts (2 cells): right of the icon, in an attribute area of their own
def placeholder(label):
    """16x16 icon frame (green) on black with a 2-letter label (white), palette 2"""
    px = {}
    for i in range(16):
        for j in range(16):
            px[(i, j)] = 1 if i in (0, 15) or j in (0, 15) else 2
    for k, ch in enumerate(label):
        t = tiles[font[ch]]
        for y in range(8):
            for x in range(8):
                if t[y][x] == 2:
                    px[(k * 7 + 1 + x, 4 + y)] = 3
    return px
for (lab, *_), (c, r) in zip(ITEMS, ITEM_POS):
    if isinstance(lab, list):           # 16x16 pixel art, text palette
        put_image({(x, y): int(ch) for y, row in enumerate(lab) for x, ch in enumerate(row) if ch != "."}, c, r, 1)
    elif isinstance(lab, int):
        sx, sy = (lab % 8) * 32, (lab // 8) * 16
        p = best_pal(items, sx, sy, 32, 16)
        put_image(cs_image(items, sx, sy, 32, 16, p), c, r, p)
    else:
        put_image(placeholder(lab), c, r, 2)

# the tank count's own attribute area: the text palette (white digits), not the frame's
for (lab, _, w), (c, r) in zip(ITEMS, ITEM_POS):
    if w is None:
        for k in range(2):
            assert (c + COUNT_COL + k) // 2 == (c + COUNT_COL) // 2 != c // 2, "count shares an attribute area"
        attr[(r + 1) // 2][(c + COUNT_COL) // 2] = 1

# divider and the bottom lines
for c in range(2, 30):
    nt[21][c] = tile([[3 if y == 3 else 0 for x in range(8)] for y in range(8)])
DESC_ROW, REST_ROW = 23, 25
text("REST", 2, REST_ROW)
quote = Bmp(CS + "MyChar.pbm")                            # Quote's head (his stand frame), palette 1
QC = {1: 2, 2: 3, 3: 1, 4: 3, 5: 2, 6: 2, 7: 1}
put_image({(x, y): QC.get(quote.px(x, y), 1) for y in range(10) for x in range(16) if quote.px(x, y)}, 7, REST_ROW, 1)

assert len(tiles) <= 256, f"menu needs {len(tiles)} tiles"

# MM4 menu cursor slot that equips each entry ($3C9B71: slot -> $A0, $FF = the E-tank)
NAMES = [a[1] for a in ARMS]
SLOT9B71 = list(rom[0x3C * 0x2000 + 0x1B71: 0x3C * 0x2000 + 0x1B81])
ARMS_SLOT = [SLOT9B71.index(a[2]) for a in ARMS]
ITEM_SLOT = [0 if it[2] is not None and it[2] >= 0x80 else SLOT9B71.index(0xFF if it[2] is None else it[2]) for it in ITEMS]
NAME_ROW, NAME_LEN, DESC_LEN = 7, 18, 28

def emit():
    enc = lambda st, n: [font.get(ch, BLANK) for ch in st.ljust(n)[:n]]
    L = ["; generated by tools/menu2chr.py - do not edit", "", f"bank ${MENU_BANK:02X}", "org $8000"]
    def db(name, data):
        L.append(f"{name}:")
        for i in range(0, len(data), 16):
            L.append("  db " + ", ".join(f"${b:02X}" for b in data[i:i + 16]))
    db("Menu_Names", sum((enc(n, NAME_LEN) for n in NAMES), []))
    db("Menu_NameLen", [len(n) for n in NAMES])
    db("Menu_ItemNames", sum((enc(it[1], NAME_LEN) for it in ITEMS), []))
    db("Menu_ItemNameLen", [len(it[1]) for it in ITEMS])
    db("Menu_Digits", [font[str(d)] for d in range(10)])
    db("Menu_LvText", enc(" LV", 3))
    db("Menu_ExpText", enc(" EXP ", 5))
    db("Menu_Slash", [font["/"]])
    db("Menu_Dash", [font["-"]])
    db("Menu_Blank", [BLANK])
    db("Menu_ExpTiles", sum(EXP_TILES, []))
    db("Menu_ArmsSlot", ARMS_SLOT)
    db("Menu_ArmsWeapon", [a[2] for a in ARMS])
    db("Menu_ArmsCol", ARMS_COL)
    db("Menu_ItemWeapon", [it[2] if it[2] is not None else 0xFF for it in ITEMS])
    db("Menu_ItemSlot", ITEM_SLOT)
    db("Menu_ItemCol", [c for c, _ in ITEM_POS])
    db("Menu_ItemRow", [r for _, r in ITEM_POS])
    db("Menu_Palette", [BG, *PALS[0], BG, *PALS[1], BG, *PALS[2], BG, *PALS[3],
                        BG, 0x0F, 0x31, 0x30, BG, 0x0F, 0x30, 0x31, BG, 0x0F, 0x30, 0x16, BG, 0x0F, 0x30, 0x16])
    L += [f"define MENU_ITEMS {len(ITEMS)}", f"define MENU_ARMS {len(ARMS)}", f"define MENU_ARMS_ROW {ARMS_ROW}", f"define MENU_NAME_ROW {NAME_ROW}",
          f"define MENU_LV_ROW {LV_ROW}", f"define MENU_LV_COL {LV_COL + 2}", f"define MENU_EXP_COL {EXP_COL}",
          f"define MENU_AMMO_COL {AMMO_COL}", f"define MENU_DESC_ROW {DESC_ROW}", f"define MENU_REST_ROW {REST_ROW}",
          f"define MENU_COUNT_COL {COUNT_COL}", f"define MENU_ETANK_X {ITEM_POS[0][0] * 8 + 3}", f"define MENU_ETANK_Y {ITEM_POS[0][1] * 8 + 4 - 1}", f"define MENU_NAME_LEN {NAME_LEN}", f"define MENU_DESC_LEN {DESC_LEN}",
          f"define MENU_TILES {len(tiles)}"]
    L += ["", "; background tiles $00+ (all of the pattern table's left half while the menu shows)", "org $9000", "Menu_Tiles:"]
    for t in tiles:
        lo = bytes(sum(((t[y][x] & 1) << (7 - x)) for x in range(8)) for y in range(8))
        hi = bytes(sum(((t[y][x] >> 1) << (7 - x)) for x in range(8)) for y in range(8))
        L.append("  db " + ", ".join(f"${b:02X}" for b in lo + hi))
    L += ["  warnpc $9A00", "org $9A00", "Menu_Screen:                    ; nametable (960) + attributes (64)"]
    at = []
    for ay in range(8):
        for ax in range(8):
            v = 0
            for k, (dy, dx) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
                r, c = ay * 2 + dy, ax * 2 + dx
                v |= (attr[r][c] if r < 15 else 0) << (2 * k)
            at.append(v)
    data = [b for row in nt for b in row] + at
    for i in range(0, len(data), 16):
        L.append("  db " + ", ".join(f"${b:02X}" for b in data[i:i + 16]))
    # cursor: Cave Story's light-blue rounded box, 3 sprite tiles (corner, top edge, side edge)
    L += ["", "Menu_CursorTiles:"]
    corner = [[1 if (x == 0 and y >= 2) or (y == 0 and x >= 2) or (x == 1 and y == 1) else 0 for x in range(8)] for y in range(8)]
    hedge = [[1 if y == 0 else 0 for x in range(8)] for y in range(8)]
    vedge = [[1 if x == 0 else 0 for x in range(8)] for y in range(8)]
    for t in (corner, hedge, vedge):                    # colour 2 (palette: light blue / white, blinking)
        hi = bytes(sum(((t[y][x] & 1) << (7 - x)) for x in range(8)) for y in range(8))
        L.append("  db " + ", ".join(f"${b:02X}" for b in bytes(8) + hi))
    L.append("Menu_DataEnd:")
    # Contact handler runs in expansion bank $49; keep the original MM4 damage
    # values available there without remapping the caller's $8000 code bank.
    L += ["bank $49", "org $9E00"]
    contact_damage = list(rom[0x3A * 0x2000 + 0x413: 0x3A * 0x2000 + 0x513])
    contact_damage[0x7F] = 4       # Shovel Knight tip, native body remains 8
    db("Reward_ContactDamage", contact_damage)
    os.makedirs(os.path.dirname(OUT_ASM), exist_ok=True)
    open(OUT_ASM, "w").write("\r\n".join(L) + "\r\n")

# --- the changing parts, drawn by menu.asm ---
def render(state):
    """state: sel, names, lv, exp (0-40 px), ammo text, desc, rest -> 256x240 RGB rows"""
    n = [row[:] for row in nt]
    name = state["name"].ljust(18)
    for i, ch in enumerate(name): n[7][2 + i] = font[ch]
    n[LV_ROW][LV_COL + 2] = font[str(state["lv"])]
    for k in range(5):
        n[LV_ROW][EXP_COL + k] = EXP_TILES[k][max(0, min(8, state["exp"] - 8 * k))]
    for i, ch in enumerate(state["ammo"].rjust(5)): n[LV_ROW][AMMO_COL + i] = font[ch]
    for i, ch in enumerate(state["desc"].ljust(28)[:28]): n[DESC_ROW][2 + i] = font.get(ch, BLANK)
    n[REST_ROW][10] = font[str(state["rest"])]
    for (c, r), cnt in state.get("counts", {}).items(): n[r][c] = font[cnt]
    img = [[NES[BG]] * 256 for _ in range(240)]
    for r in range(30):
        for c in range(32):
            p = PALS[attr[r // 2][c // 2]]
            for y in range(8):
                for x in range(8):
                    v = tiles[n[r][c]][y][x]
                    if v: img[r * 8 + y][c * 8 + x] = NES[p[v - 1]]
    # cursor (sprites): Cave Story's light blue box around the selected icon
    cx, cy = ARMS_COL[state["sel"]] * 8 - 4, ARMS_ROW * 8 - 4
    if state.get("cursor", True):
        for i in range(2, 22):
            for (x, y) in ((cx + i, cy), (cx + i, cy + 23), (cx, cy + i), (cx + 23, cy + i)):
                img[y][x] = NES[0x31]
    return img

def png(img, path, S=3):
    raw = b"".join(b"\0" + b"".join(bytes(c) * S for c in row) for row in img for _ in range(S))
    ch = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", 256 * S, 240 * S, 8, 2, 0, 0, 0))
                           + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "docs/menu_tiles_preview.png"
    state = dict(sel=2, name="FIREBALL", lv=1, exp=16, ammo="--/--", desc="FIREBALL LV1 EXP 4/10", rest=2,
                 counts={(c + 3, r + 1): n for (c, r), n in zip(ITEM_POS, "31")})
    png(render(state), out)
    emit()
    print(f"{len(tiles)} background tiles; preview {out}; {OUT_ASM}")
