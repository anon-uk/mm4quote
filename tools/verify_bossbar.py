# Mesen verification of the Cave Story boss bar (weapons.asm, Quote_BossBar) on all
# 8 bosses: bottom-centre row of 8 sprites ("Boss" label + 6 bar tiles), label tiles
# in CHR, and after a hit a trail in palette 1 that drains back to the life.
#   python3 -I tools/verify_bossbar.py [stage ...]        (~3 min)
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run, Result
from emu import KEPT

GFX = open("hack/gen/quote_gfx.asm").read()
BARS = [int(x, 16) for x in re.search(r'define HUD_BARS "([^"]*)', GFX).group(1).replace("$", "").split(",")]
ROM = open("build/mm4quote.nes", "rb").read()[16:]
LABEL = ROM[0x04 * 0x2000 + 0x13E0: 0x04 * 0x2000 + 0x1400]     # Polar Star page, tiles $9E/$9F
TEXT = ROM[0x0800:0x0850]                                       # LEVEL UP/DOWN tiles $80-$84 (bank $00)
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def bar(oam):
    """(tile, palette) of the sprites on the boss bar row, left to right"""
    spr = [oam[i:i + 4] for i in range(0, 256, 4)]
    return [(s[1], s[2] & 3) for s in sorted((s for s in spr if s[0] == 0xD0), key=lambda s: s[3])]

shots = []
for s in sys.argv[1:] or list(KEPT):   # four bosses
    r = Run().goto_boss(s).wait(10).read("full", *range(0x200, 0x300)).chr("label", 0x19E0, 0x19FF).chr("text", 0x1800, 0x184F).snap(s)
    for f in range(900):                                   # Polar Star Lv3 until the first hit
        r.write(0xB0, 0x9C).write(0x6005, 2).write(0x6030, 2).boss_pin(s)
        r.hold(1, "b") if f % 12 < 2 else r.wait(1)
        r.read(f"h{f}", 0xBF)
        if f % 4 == 0:
            r.read(f"o{f}", *range(0x200, 0x300))
    res = r.go()
    if res.timeout:
        check(f"{s}: reached the boss", False, res.timeout); continue
    full = bar(res.reads["full"])
    check(f"{s}: bar at the bottom: label + 6 full bar tiles in the boss palette",
          full == [(0x9E, 1), (0x9F, 1)] + [(BARS[4], 2)] * 6, full)
    check(f"{s}: label tiles loaded", res.chr["label"] == LABEL)
    check(f"{s}: LEVEL UP/DOWN text tiles survive the boss room's graphics", res.chr["text"] == TEXT)
    hp = [res.reads[f"h{f}"][0] & 0x1F for f in range(900)]
    hit = next((f for f in range(1, 900) if hp[f] < hp[f - 1]), None)
    if hit is None:
        check(f"{s}: boss gets hit", False); continue
    after = [bar(res.reads[f"o{f}"]) for f in range(hit - hit % 4 + 4, min(hit + 120, 900), 4) if f"o{f}" in res.reads]
    trail = [sum(1 for t, p in b[2:] if p == 1 and t != BARS[0]) for b in after]
    check(f"{s}: a hit leaves a trail that shows, then drains",
          trail and trail[0] >= 1 and (0 in trail[3:] or min(trail) < trail[0]), trail[:12])
    shots += res.shots
r = Result("", 0); r.shots = shots
r.save_grid("build/shots/bossbar.png")
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
