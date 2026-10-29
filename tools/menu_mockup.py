# Mockup of the Cave Story-style weapon menu (Phase 11), at NES resolution with
# NES palette colours, from art the ROM would really contain: Cave Story's
# window frame / cursor / titles / weapon and item icons (TextBox.pbm,
# ArmsImage.pbm, ItemImage.pbm), MM4's own font, Quote's sprite, and placeholder
# icons for MM4's own items (tanks, Rush Marine, Wire, Balloon).
#   python3 tools/menu_mockup.py [selected slot 0-8] [out.png]
#   from menu_mockup import render; render(sel, cursor_on=True) -> 256x240 rows of RGB
import os, sys, struct, zlib
sys.path.insert(0, os.path.dirname(__file__))
from pbm import Bmp

CS = "CSE2/game_english/data/"
rom = open("build/mm4quote.nes", "rb").read()[16:]

# NES palette (2C02, approximate)
NES = {0x0F: (0, 0, 0), 0x01: (0, 30, 116), 0x02: (8, 16, 144), 0x11: (0, 112, 236), 0x12: (32, 56, 236),
       0x21: (60, 188, 252), 0x31: (168, 228, 252), 0x30: (255, 254, 255), 0x10: (188, 188, 188),
       0x28: (248, 216, 0), 0x27: (252, 152, 56), 0x17: (200, 76, 12), 0x16: (181, 49, 32),
       0x29: (128, 208, 16), 0x2C: (0, 232, 216), 0x38: (248, 216, 120), 0x36: (255, 183, 160), 0x26: (247, 135, 87),
       0x14: (148, 0, 132), 0x24: (247, 120, 248), 0x00: (116, 116, 116), 0x07: (64, 44, 0), 0x18: (136, 112, 0)}
NAVY, FRAME, LINE, WHITE, SHADOW = NES[0x01], NES[0x12], NES[0x28], NES[0x30], NES[0x0F]

W, H = 256, 240
img = None
# full 2C02 palette (approximate), for quantising Cave Story's icons
NES_FULL = [(84,84,84),(0,30,116),(8,16,144),(48,0,136),(68,0,100),(92,0,48),(84,4,0),(60,24,0),(32,42,0),(8,58,0),(0,64,0),(0,60,0),(0,50,60),(0,0,0),(0,0,0),(0,0,0),
            (152,150,152),(8,76,196),(48,50,236),(92,30,228),(136,20,176),(160,20,100),(152,34,32),(120,60,0),(84,90,0),(40,114,0),(8,124,0),(0,118,40),(0,102,120),(0,0,0),(0,0,0),(0,0,0),
            (236,238,236),(76,154,236),(120,124,236),(176,98,236),(228,84,236),(236,88,180),(236,106,100),(212,136,32),(160,170,0),(116,196,0),(76,208,32),(56,204,108),(56,180,204),(60,60,60),(0,0,0),(0,0,0),
            (236,238,236),(168,204,236),(188,188,236),(212,178,236),(236,174,236),(236,174,212),(236,180,176),(228,196,144),(204,210,120),(180,222,120),(168,226,144),(152,226,180),(160,214,228),(160,162,160),(0,0,0),(0,0,0)]
def nes_icon(b, sx, sy, w, h, colours=3):
    """Cave Story icon -> {(x, y): rgb}, nearest NES colours, at most `colours` (one sprite palette)"""
    near = lambda c: min(NES_FULL, key=lambda n: sum((a - b_) ** 2 for a, b_ in zip(n, c)))
    pts = {(x, y): near(b.pal[b.px(sx + x, sy + y)]) for y in range(h) for x in range(w) if b.px(sx + x, sy + y)}
    from collections import Counter
    keep = [c for c, _ in Counter(pts.values()).most_common(colours)]
    snap = lambda c: min(keep, key=lambda n: sum((a - b_) ** 2 for a, b_ in zip(n, c)))
    return {p: snap(c) for p, c in pts.items()}
def render(sel=0, cursor_on=True):
    global img
    img = [[NES[0x0F]] * W for _ in range(H)]
    def px(x, y, c):
        if 0 <= x < W and 0 <= y < H and c is not None: img[y][x] = c
    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1): px(x, y, c)

    # --- MM4 font (title font, bank $14) ---
    FONT = {**{str(d): d for d in range(1, 10)}, "0": 0x18, **{c: 0x0A + i for i, c in enumerate("ABCDEF")},
            **{c: 0x10 + i for i, c in enumerate("GHIJKLMNOPQRSTUV")}, **{c: 0x20 + i for i, c in enumerate("WXYZ")},
            "-": 0x26, ".": 0x25, "/": 0x29}
    def mm_char(ch, x, y, fg=WHITE, sh=SHADOW):
        if ch == " ": return
        t = FONT.get(ch)
        if t is None: return
        d = rom[0x14 * 0x2000 + t * 16: 0x14 * 0x2000 + t * 16 + 16]
        for r in range(8):
            for c in range(8):
                v = ((d[r] >> (7 - c)) & 1) | (((d[r + 8] >> (7 - c)) & 1) << 1)
                if v: px(x + c, y + r, fg if v >= 2 else sh)
    def text(s, x, y, fg=WHITE):
        for i, ch in enumerate(s): mm_char(ch, x + 8 * i, y, fg)

    # --- Cave Story art ---
    tb = Bmp(CS + "TextBox.pbm")
    arms = Bmp(CS + "ArmsImage.pbm")
    CSMAP = {6: WHITE, 9: SHADOW, 5: NES[0x31], 0xB: LINE, 4: NES[0x17], 2: NES[0x01], 3: NES[0x12], 7: NES[0x16], 1: SHADOW}
    def blit(b, sx, sy, w, h, x, y, cmap=CSMAP):
        for r in range(h):
            for c in range(w):
                v = b.px(sx + c, sy + r)
                if v: px(x + c, y + r, cmap.get(v))

    # window: Cave Story's bead frame + yellow inner line on navy
    X0, Y0, X1, Y1 = 8, 12, 248, 228
    rect(X0, Y0, X1, Y1, NAVY)
    for x in range(X0, X1):
        for r in range(3):
            if (x - X0) % 7 in (3 - r, 4 + r - 1, 3 + r) or ((x - X0) % 7 >= 3 - r and (x - X0) % 7 <= 3 + r):
                px(x, Y0 - 3 + r, FRAME); px(x, Y1 + 2 - r, FRAME)
    for y in range(Y0, Y1):
        for r in range(3):
            if (y - Y0) % 7 >= 3 - r and (y - Y0) % 7 <= 3 + r:
                px(X0 - 3 + r, y, FRAME); px(X1 + 2 - r, y, FRAME)
    for x in range(X0, X1): px(x, Y0, LINE); px(x, Y1 - 1, LINE)
    for y in range(Y0, Y1): px(X0, y, LINE); px(X1 - 1, y, LINE)

    # ARMS title (Cave Story) and weapon row
    blit(tb, 80, 48, 64, 8, 20, 18)
    # Cave Story arsenal: (name, ArmsImage icon, level, EXP, EXP for next level, ammo or None)
    WEAPONS = [("POLAR STAR", 2, 2, 13, 20, None), ("SNAKE", 1, 1, 12, 30, None), ("FIREBALL", 3, 1, 4, 10, None),
               ("MISSILE LAUNCHER", 5, 1, 2, 10, (5, 5)), ("BUBBLER", 7, 1, 0, 10, None), ("BLADE", 9, 1, 0, 30, None),
               ("SUPER MISSILE", 10, 1, 0, 30, (5, 5)), ("NEMESIS", 12, 1, 0, 1, None), ("SPUR", 13, 1, 0, 40, None)]
    ICON = {4: NES[0x17], 0xB: LINE, 2: NES[0x18], 3: NES[0x18], 5: WHITE, 6: WHITE, 7: NES[0x16], 8: NES[0x16],
            9: SHADOW, 1: SHADOW, 10: NES[0x29], 12: NES[0x21], 13: NES[0x12], 14: NES[0x27], 15: NES[0x00]}
    IX, IY, STEP = 22, 30, 24
    for i, w in enumerate(WEAPONS):
        for (x, y), c in nes_icon(arms, w[1] * 16, 0, 16, 16).items():
            px(IX + i * STEP + x, IY + y, c)
    # cursor: Cave Story's rounded light-blue box around the selected icon
    cx, cy = IX + sel * STEP - 4, IY - 4
    for i in (range(2, 22) if cursor_on else ()):
        px(cx + i, cy, NES[0x31]); px(cx + i, cy + 23, NES[0x31]); px(cx, cy + i, NES[0x31]); px(cx + 23, cy + i, NES[0x31])
    for (dx, dy) in (((1, 1), (22, 1), (1, 22), (22, 22)) if cursor_on else ()): px(cx + dx, cy + dy, NES[0x31])

    # selected weapon: name, Lv + EXP bar, ammo (Cave Story shows --/-- for unlimited)
    name, _, lv, exp, need, ammo = WEAPONS[sel]
    text(name, 22, 58)
    blit(tb, 80, 80, 16, 8, 22, 70)                   # "Lv"
    text(str(lv), 38, 70)
    bx, by = 52, 70                                   # Cave Story EXP box, 40 px
    blit(tb, 0, 72, 40, 8, bx, by)
    blit(tb, 0, 80, int(40 * exp / need), 8, bx, by)
    text("--/--" if ammo is None else f"{ammo[0]}/{ammo[1]}", 104, 70)

    # ITEM title and item grid (Cave Story: 6 per row, 32 px apart)
    blit(tb, 80, 56, 64, 8, 20, 92)
    TINY = {"R": ["22.", "2.2", "22.", "2.2", "2.2"], "F": ["222", "2..", "22.", "2..", "2.."], "P": ["222", "2.2", "222", "2..", "2.."],
            "S": [".22", "2..", ".2.", "..2", "22."], "B": ["22.", "2.2", "22.", "2.2", "22."], "D": ["22.", "2.2", "2.2", "2.2", "22."],
            "C": [".22", "2..", "2..", "2..", ".22"], "M": ["2.2", "222", "222", "2.2", "2.2"], "E": ["222", "2..", "22.", "2..", "222"],
            "W": ["2.2", "2.2", "222", "222", "2.2"], "J": ["..2", "..2", "..2", "2.2", ".2."], "I": ["222", ".2.", ".2.", ".2.", "222"],
            "A": [".2.", "2.2", "222", "2.2", "2.2"], "L": ["2..", "2..", "2..", "2..", "222"], "O": ["222", "2.2", "2.2", "2.2", "222"],
            "N": ["22.", "2.2", "2.2", "2.2", "2.2"], "T": ["222", ".2.", ".2.", ".2.", ".2."], "U": ["2.2", "2.2", "2.2", "2.2", "222"],
            "K": ["2.2", "2.2", "22.", "2.2", "2.2"]}
    def placeholder_icon(label, colour, x, y):
        """16x16 Cave Story-style icon frame with a 2-letter label in the weapon's colour"""
        c = NES[colour]
        for i in range(1, 15):
            px(x + i, y + 1, NES[0x17]); px(x + i, y + 14, LINE); px(x + 1, y + i, NES[0x17]); px(x + 14, y + i, LINE)
        rect(x + 2, y + 2, x + 14, y + 14, NES[0x0F])
        for k, ch in enumerate(label):
            for r, row in enumerate(TINY[ch]):
                for cc, v in enumerate(row):
                    if v == "2": px(x + 3 + 5 * k + cc, y + 5 + r, c)

    # MM4's tanks and tools (placeholders) + Cave Story items from the boss rewards (ItemImage.pbm, 32x16)
    items = Bmp(CS + "ItemImage.pbm")
    ITEMS = [("E", "E TANK", "3"), ("W", "W TANK", "1"), (23, "BOOSTER 2.0", ""), ("RM", "RUSH MARINE", ""),
             ("WI", "WIRE", ""), ("BA", "BALLOON", ""), (21, "AIR TANK", ""), (19, "ARMS BARRIER", ""), (38, "WHIMSICAL STAR", "")]
    ITEMCOL = {**ICON, 2: NES[0x29], 3: NES[0x29], 4: NES[0x00], 6: WHITE, 7: NES[0x16], 8: NES[0x16], 11: LINE}
    for i, (lab, nm, cnt) in enumerate(ITEMS):
        x, y = 22 + (i % 6) * 36, 104 + (i // 6) * 24
        if isinstance(lab, int):
            for (dx, dy), c in nes_icon(items, (lab % 8) * 32, (lab // 8) * 16, 32, 16).items():
                px(x - 8 + dx, y + dy, c)
        else:
            placeholder_icon(lab, 0x30 if lab in ("E", "W") else 0x16 if lab.startswith("R") else 0x21, x, y)
        if cnt: text(cnt, x + 18, y + 8)

    # description line + lives (Quote's head from his sprite tiles)
    for x in range(16, 240): px(x, 176, LINE)
    text(f"{name} LV{lv} EXP {exp}/{need}"[:28], 22, 186)
    text("REST", 22, 206)
    quote = Bmp(CS + "MyChar.pbm")           # lives icon: Quote's head (his stand frame, top half)
    QCOL = {1: WHITE, 2: NES[0x38], 3: SHADOW, 4: NES[0x16], 5: NES[0x29], 6: NES[0x29], 7: SHADOW}
    for r in range(10):
        for c in range(16):
            v = quote.px(c, r)
            if v: px(54 + c, 202 + r, QCOL.get(v, SHADOW))
    text("2", 74, 206)

    return img

if __name__ == "__main__":
    render(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    S = 3
    raw = b"".join(b"\0" + b"".join(bytes(c) * S for c in row) for row in img for _ in range(S))
    ch = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
    out = sys.argv[2] if len(sys.argv) > 2 else "docs/menu_mockup.png"
    open(out, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W * S, H * S, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))
    print("wrote", out)
