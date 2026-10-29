# Mesen verification of Balrog (Rush Jet's slot, $A0 3) in Dr. Cossack stage 2: the ITEM
# menu offers him there and nowhere else, B calls him, he flies as MM4's Rush Jet with
# Cave Story's frames (page balrog1, anim $26) in palette E, and Quote rides him.
#   python3 -I tools/verify_balrog.py          (~2 min)
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

ROM = open("build/mm4quote.nes", "rb").read()[16:]
PAGE = ROM[0x48 * 0x2000 + 0x100 * 11: 0x48 * 0x2000 + 0x100 * 12]   # balrog1 ($8B)
RUSH = 4                                                            # MM4's Rush: object slot 4
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def items(stage):
    """step through the ITEM row (right from the E-tank) -> $A0 after each pick"""
    r = Run().start_stage("bright", stage=stage).wait(10)
    for k in range(1, 5):
        r.tap("start", after=60).tap("down", after=12)
        for _ in range(k):
            r.tap("right", after=12)
        if k == 1:
            r.snap(f"items{stage}")
        r.tap("start", after=120).read(f"eq{k}", 0xA0)
    res = r.go()
    return [res.reads.get(f"eq{k}", [None])[0] for k in range(1, 5)], res

got9, res = items(9)
check("Cossack 2: the ITEM row offers Balrog ($A0 3)", 3 in got9, got9)
res.save_grid("build/shots/balrog_menu.png", cols=1)
got, _ = items(0)
check("Bright Man's stage: no Balrog", 3 not in got, got)

# pick him in the menu, call him with B, then hop on and ride
k = got9.index(3) + 1 if 3 in got9 else 1
r = Run().start_stage("bright", stage=9).wait(10).tap("start", after=60).tap("down", after=12)
for _ in range(k):
    r.tap("right", after=12)
r.tap("start", after=120).read("eq", 0xA0).wait(10)
r.hold(2, "b")
for f in range(90):
    r.wait(1).read(f"r{f}", 0x300 + RUSH, 0x558 + RUSH, 0x30, 0x378, 0x378 + RUSH)
r.chr("page", 0x1900, 0x19FF).chr("pal", 0x10, 0x1F, "nesPaletteRam").snap("called")
r.hold(12, "a").hold(1)
for f in range(60):
    r.hold(1, "right").read(f"ride{f}", 0x330 + RUSH, 0x348 + RUSH, 0x558 + RUSH, 0x378, 0x378 + RUSH)
    if f in (20, 50):
        r.snap(f"ride{f}")
res = r.go()
rows = [res.reads.get(f"r{f}") for f in range(90)]
jet = [f for f, v in enumerate(rows) if v and v[0] and v[1] == 0x26]
check("B calls him: Rush Jet's anim $26 (Balrog's frames) in slot 4", bool(jet), rows[-1])
check("his tiles: the balrog1 page", res.chr.get("page") == PAGE)
pal = res.chr.get("pal", b"")
check("palette E: black, white, orange", bytes(pal[1:4]) == bytes([0x0F, 0x30, 0x27]), pal.hex())
xs = [v[1] << 8 | v[0] for v in (res.reads.get(f"ride{f}") for f in range(60)) if v and v[2] == 0x26]
check("Quote rides: Balrog flies on", len(xs) > 30 and xs[-1] != xs[0], (len(xs), xs[:1], xs[-1:]))
res.save_grid("build/shots/balrog_ride.png", cols=3)
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
