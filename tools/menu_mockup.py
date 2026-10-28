# Mockup of the Cave Story-style weapon menu (Phase 6), at NES resolution with
# NES palette colours, from art the ROM would really contain: Cave Story's
# window frame / cursor / titles / Polar Star icon (TextBox.pbm, ArmsImage.pbm),
# MM4's own font, Quote's sprite, and placeholder icons for MM4's weapons.
#   python3 tools/menu_mockup.py [selected slot 0-8] [out.png]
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
WEAPONS = [("POLAR STAR", None, 0x30), ("RAIN FLUSH", "RF", 0x2C), ("PHARAOH SHOT", "PS", 0x28), ("RING BOOMERANG", "RB", 0x27),
           ("DUST CRUSHER", "DC", 0x10), ("DIVE MISSILE", "DM", 0x21), ("DRILL BOMB", "DB", 0x16), ("SKULL BARRIER", "SB", 0x30),
           ("FLASH STOPPER", "FS", 0x24)]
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
sel = int(sys.argv[1]) if len(sys.argv) > 1 else 0
IX, IY, STEP = 22, 30, 24
for i, (name, label, colour) in enumerate(WEAPONS):
    x = IX + i * STEP
    if label is None:
        blit(arms, 32, 0, 16, 16, x, IY, {4: NES[0x17], 0xB: LINE, 2: NES[0x18], 3: NES[0x18], 5: WHITE, 6: WHITE, 7: NES[0x16]})
    else:
        placeholder_icon(label, colour, x, IY)
# cursor: Cave Story's rounded light-blue box around the selected icon
cx, cy = IX + sel * STEP - 4, IY - 4
for i in range(2, 22):
    px(cx + i, cy, NES[0x31]); px(cx + i, cy + 23, NES[0x31]); px(cx, cy + i, NES[0x31]); px(cx + 23, cy + i, NES[0x31])
for (dx, dy) in ((1, 1), (22, 1), (1, 22), (22, 22)): px(cx + dx, cy + dy, NES[0x31])

# selected weapon: name, Lv + EXP bar (Polar Star) or energy (boss weapons)
name = WEAPONS[sel][0]
text(name, 22, 58)
if sel == 0:
    blit(tb, 80, 80, 16, 8, 22, 70)                   # "Lv"
    text("2", 38, 70)
    bx, by = 52, 70                                   # Cave Story EXP box, 40 px, 13/20 filled
    blit(tb, 0, 72, 40, 8, bx, by)
    blit(tb, 0, 80, int(40 * 13 / 20), 8, bx, by)
    text("--/--", 104, 70)                            # Cave Story shows no ammo for the Polar Star
else:
    colour = NES[WEAPONS[sel][2]]
    for i in range(48):                                # energy bar in the weapon's colour, 17/28
        for r in range(6):
            px(22 + i, 71 + r, colour if i < 48 * 17 // 28 and 0 < r < 5 else (WHITE if r in (0, 5) else SHADOW))
    text("17/28", 76, 70)

# ITEM title and item grid (Cave Story: 6 per row, 32 px apart)
blit(tb, 80, 56, 64, 8, 20, 92)
ITEMS = [("E", "E TANK", "3"), ("W", "W TANK", "1"), ("RC", "RUSH COIL", ""), ("RM", "RUSH MARINE", ""),
         ("RJ", "RUSH JET", ""), ("WI", "WIRE", ""), ("BA", "BALLOON", "")]
for i, (lab, nm, cnt) in enumerate(ITEMS):
    x, y = 22 + (i % 6) * 32, 104 + (i // 6) * 24
    placeholder_icon(lab, 0x30 if lab in ("E", "W") else 0x16 if lab.startswith("R") else 0x21, x, y)
    if cnt: text(cnt, x + 18, y + 8)

# description line + lives (Quote's head from his sprite tiles)
for x in range(16, 240): px(x, 176, LINE)
text("POLAR STAR LV2 EXP 13/20" if sel == 0 else name + "  17/28", 22, 186)
text("REST", 22, 206)
quote = Bmp(CS + "MyChar.pbm")           # lives icon: Quote's head (his stand frame, top half)
QCOL = {1: WHITE, 2: NES[0x38], 3: SHADOW, 4: NES[0x16], 5: NES[0x29], 6: NES[0x29], 7: SHADOW}
for r in range(10):
    for c in range(16):
        v = quote.px(c, r)
        if v: px(54 + c, 202 + r, QCOL.get(v, SHADOW))
text("2", 74, 206)

S = 3
raw = b"".join(b"\0" + b"".join(bytes(c) * S for c in row) for row in img for _ in range(S))
ch = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
out = sys.argv[2] if len(sys.argv) > 2 else "docs/menu_mockup.png"
open(out, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W * S, H * S, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))
print("wrote", out)
