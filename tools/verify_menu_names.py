"""Pause menu names of the four new weapons (hack/weapons_mm.asm Menu_Names), in Mesen 2:
BLACK WIND / SHOVEL DROP / FIRE FLOWER / D.SPIN (the weapon get screen's names; user,
2026-12-18) replace TOAD / DRILL / PHARAOH / SKULL when owned and stay blank when not; the
menu font's missing Y, C, F, V, W are uploaded over BG tiles $1B, $54, $55, $64, $65 (the
last four are Dive's icon: a cut weapon, never owned) and are back after the menu closes.
Icons (tools/menu_icons.py, hack/gen/menu_icons.asm): the 16 two-tile chunks are in pattern
memory while the menu is open and the stage's tiles are back after it closes; the grey BG
icon is on the map; each weapon, when selected, is drawn with its own four sprite tiles and
palette (cursor moved with the D-pad; the selected icon's sprites are read from OAM $0200).
Fixture: weapons given by RAM writes ($B0+slot = $9C).
    python3 -I tools/verify_menu_names.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

FONT = {"A": 0x0D, "B": 0x42, "D": 0x34, "E": 0x46, "G": 0x0B, "H": 0x0C, "I": 0x0A, "K": 0x7F,
        "M": 0x39, "N": 0x37, "O": 0x70, "P": 0x36, "R": 0x47, "S": 0x44, "T": 0x45, "U": 0x43,
        ".": 0x1C, "Y": 0x1B, " ": 0x00, "L": 0x35, "C": 0x74, "F": 0x75, "V": 0x76, "W": 0x77}
NAMES = {4: ("BLACK WIND", 10, 7), 7: ("V.KILLER", 6, 21), 8: ("PROMPT", 16, 7), 9: ("SHOVEL DROP", 12, 7), 11: ("FIRE FLOWER", 14, 7), 13: ("D.SPIN", 8, 21)}
Y_TILE = [0x00, 0x66, 0x66, 0x3C, 0x18, 0x18, 0x18, 0x00] + [0] * 8
GLYPHS = {0x740: [0x00, 0x3C, 0x66, 0x60, 0x60, 0x66, 0x3C, 0x00], 0x750: [0x00, 0x7E, 0x60, 0x78, 0x60, 0x60, 0x60, 0x00],
          0x760: [0x00, 0x66, 0x66, 0x66, 0x66, 0x3C, 0x18, 0x00], 0x770: [0x00, 0xC6, 0xC6, 0xD6, 0xD6, 0xFE, 0x6C, 0x00]}
fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok: fails.append(name)


def text(nt, row, col):
    inv = {v: k for k, v in FONT.items()}
    w = 11 if col < 16 else 9                        # left names fit 11, right ones 9 (border)
    return "".join(inv.get(b, "?") for b in nt[row * 32 + col:row * 32 + col + w]).rstrip()


for owned, label in (([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13], "all"), ([4], "misery")):
    r = Run(fresh_save=True).start_stage("pharaoh")
    for s in range(1, 14):
        r.write(0xB0 + s, 0x9C if s in owned else 0)
    r.wait(10).chr("before", 0x1B0, 0x1BF)
    for a in GLYPHS: r.chr(f"before{a:X}", a, a + 15)
    r.hold(6, "start").wait(60).snap(label).chr("nt", 0x400, 0x7BF, "nesNametableRam").chr("y", 0x1B0, 0x1BF)
    for a in GLYPHS: r.chr(f"g{a:X}", a, a + 15)
    r.hold(6, "start").wait(90).chr("after", 0x1B0, 0x1BF)
    for a in GLYPHS: r.chr(f"after{a:X}", a, a + 15)
    res = r.go(timeout=300)
    if res.timeout or res.code:
        check(label, False, f"Mesen run ended early ({res.timeout or res.code})"); continue
    res.save_grid(f"build/shots/verify_menu_names_{label}.png", cols=1)
    nt = res.chr["nt"]
    for slot, (name, row, col) in NAMES.items():
        want = name if slot in owned else ""
        got = text(nt, row, col)
        check(f"{label}: slot {slot}", got == want, f"'{got}' (want '{want}')")
    check(f"{label}: Y uploaded", list(res.chr["y"]) == Y_TILE, bytes(res.chr["y"]).hex())
    check(f"{label}: tile $1B restored", res.chr["after"] == res.chr["before"], bytes(res.chr["after"]).hex())
    bad = [f"${a // 16:02X}" for a, g in GLYPHS.items() if list(res.chr[f"g{a:X}"]) != g + [0] * 8]
    check(f"{label}: C F V W uploaded", not bad, "tiles $74 $75 $76 $77" if not bad else "wrong: " + " ".join(bad))
    bad = [f"${a // 16:02X}" for a in GLYPHS if res.chr[f"after{a:X}"] != res.chr[f"before{a:X}"]]
    check(f"{label}: their tiles restored", not bad, "after closing" if not bad else "not: " + " ".join(bad))

# --- icons ---
chunks, cur = [], None
for line in open("hack/gen/menu_icons.asm"):
    line = line.split(";")[0].strip()
    if not line.startswith("db"): continue
    b = [int(x.strip().lstrip("$"), 16) for x in line[2:].split(",") if x.strip()]
    if len(b) == 2: cur = [b[0] << 8 | b[1], []]; chunks.append(cur)
    else: cur[1] += b
assert len(chunks) == 24 and all(len(c[1]) == 32 for c in chunks), "menu_icons.asm layout"
BG_ICON = {4: (10, 4, 0x2A), 7: (6, 18, 0x54), 8: (16, 4, 0x48), 9: (12, 4, 0x4C), 11: (14, 4, 0x4A), 13: (8, 18, 0x52)}
SPRITE = {4: (0x04, 3), 7: (0x0C, 2), 8: (0x02, 3), 9: (0x06, 1), 11: (0x08, 0), 13: (0x0A, 2)}   # top-left tile, palette
r = Run(fresh_save=True).start_stage("pharaoh")
for sl in range(1, 14):
    r.write(0xB0 + sl, 0 if sl in (10, 12) else 0x9C)   # what a debug ROM owns
r.wait(10)
for i, (a, _) in enumerate(chunks):
    r.chr(f"b{i}", a, a + 31)
r.hold(6, "start").wait(60)
for i, (a, _) in enumerate(chunks):
    r.chr(f"m{i}", a, a + 31)
r.chr("nt", 0x400, 0x7BF, "nesNametableRam")
moves = ["down", "down", "down", "down", "up", "up", "up", "up", "right"] + ["up"] * 7
r.chr("oam0", 0x200, 0x2FF, "nesInternalRam").snap("buster")
for k, d in enumerate(moves):
    r.tap(d, after=20).chr(f"oam{k + 1}", 0x200, 0x2FF, "nesInternalRam").snap(f"{k + 1}-{d}")
r.hold(6, "start").wait(90)
for i, (a, _) in enumerate(chunks):
    r.chr(f"a{i}", a, a + 31)
res = r.go(timeout=300)
if res.timeout or res.code:
    check("icons", False, f"Mesen run ended early ({res.timeout or res.code})")
else:
    res.save_grid("build/shots/verify_menu_icons.png", cols=5)
    bad = [f"${a:04X}" for i, (a, d) in enumerate(chunks) if list(res.chr[f"m{i}"]) != d]
    check("icons: patterns uploaded", not bad, "all 24 chunks" if not bad else " ".join(bad))
    bad = [f"${a:04X}" for i, (a, _) in enumerate(chunks) if res.chr[f"a{i}"] != res.chr[f"b{i}"]]
    check("icons: stage tiles restored", not bad, "all 24 chunks" if not bad else " ".join(bad))
    nt = res.chr["nt"]
    for sl, (row, col, t) in BG_ICON.items():
        got = [nt[row * 32 + col], nt[row * 32 + col + 1], nt[(row + 1) * 32 + col], nt[(row + 1) * 32 + col + 1]]
        check(f"icons: slot {sl} BG", got == [t, t + 1, t + 0x10, t + 0x11], " ".join(f"{x:02X}" for x in got))
    oams = [list(res.chr[f"oam{k}"]) for k in range(len(moves) + 1)]
    for sl, (t, pal) in SPRITE.items():
        want = {t, t + 1, t + 0x10, t + 0x11}
        hit = [k for k, o in enumerate(oams)
               if want <= {o[j + 1] for j in range(0, 256, 4) if o[j + 1] in want and o[j + 2] & 3 == pal and o[j] < 0xEF}]
        check(f"icons: slot {sl} selected sprite", bool(hit), f"tiles {sorted(want)} pal {pal} in OAM after moves {hit}")

# The menu's PPU uploads must leave MM4's saved stage palette alone (user, 2026-12-18:
# "opening the pause screen ... causes color corruption", "same in all other stages":
# a 90-byte $0780 queue ran over $07A0, where the stage palette waits during the menu).
for stage in ("toad", "drill", "pharaoh", "skull", "bright"):
    r = Run().start_stage(stage).wait(40)
    r.read("pal0", *range(0x600, 0x620)).hold(6, "start").wait(80).hold(6, "start").wait(120)
    r.read("pal1", *range(0x600, 0x620)).snap(stage)
    res = r.go(timeout=300)
    a, b = res.reads.get("pal0"), res.reads.get("pal1")
    check(f"palette restored after the menu: {stage}", not res.timeout and not res.code and a and a == b,
          f"{a} -> {b}" if a != b else "32 bytes equal")
print("screenshots: build/shots/verify_menu_names_{all,misery}.png, verify_menu_icons.png")
sys.exit(1 if fails else 0)
