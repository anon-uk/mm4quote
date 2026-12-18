"""Pause menu names of the four new bosses (hack/weapons_mm.asm Menu_Names), in Mesen 2:
MISERY / S.KNIGHT / MARIO / D.ROBOT replace TOAD / DRILL / PHARAOH / SKULL when owned and
stay blank when not; the menu font's missing Y is uploaded over BG tile $1B and that tile is
back to the stage's after the menu closes.
Fixture: weapons given by RAM writes ($B0+slot = $9C).
    python3 -I tools/verify_menu_names.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

FONT = {"A": 0x0D, "B": 0x42, "D": 0x34, "E": 0x46, "G": 0x0B, "H": 0x0C, "I": 0x0A, "K": 0x7F,
        "M": 0x39, "N": 0x37, "O": 0x70, "P": 0x36, "R": 0x47, "S": 0x44, "T": 0x45, "U": 0x43,
        ".": 0x1C, "Y": 0x1B, " ": 0x00}
NAMES = {4: ("MISERY", 10, 7), 9: ("S.KNIGHT", 12, 7), 11: ("MARIO", 14, 7), 13: ("D.ROBOT", 8, 21)}
Y_TILE = [0x00, 0x66, 0x66, 0x3C, 0x18, 0x18, 0x18, 0x00] + [0] * 8
fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok: fails.append(name)


def text(nt, row, col):
    inv = {v: k for k, v in FONT.items()}
    return "".join(inv.get(b, "?") for b in nt[row * 32 + col:row * 32 + col + 8]).rstrip()


for owned, label in (([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13], "all"), ([4], "misery")):
    r = Run(fresh_save=True).start_stage("pharaoh")
    for s in range(1, 14):
        r.write(0xB0 + s, 0x9C if s in owned else 0)
    r.wait(10).chr("before", 0x1B0, 0x1BF)
    r.hold(6, "start").wait(60).snap(label).chr("nt", 0x400, 0x7BF, "nesNametableRam").chr("y", 0x1B0, 0x1BF)
    r.hold(6, "start").wait(90).chr("after", 0x1B0, 0x1BF)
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
print("screenshots: build/shots/verify_menu_names_{all,misery}.png")
sys.exit(1 if fails else 0)
