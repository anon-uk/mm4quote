# Mesen verification of Balrog (Rush Jet's slot, $A0 2) in Dr. Cossack stage 2: the ITEM
# menu offers him (in every stage since 2026-10-29), B calls him, he flies as MM4's Rush Jet with
# Cave Story's frames (page balrog1, anim $24) in palette E, and Quote rides him.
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
check("Cossack 2: the ITEM row offers Balrog ($A0 2)", 2 in got9, got9)
res.save_grid("build/shots/balrog_menu.png", cols=1)
got, _ = items(0)
check("Bright Man's stage: Balrog too (always available, user 2026-10-29)", 2 in got, got)

# pick him in the menu, call him with B, then hop on and ride
k = got9.index(2) + 1 if 2 in got9 else 1
r = Run().start_stage("bright", stage=9).wait(10).tap("start", after=60).tap("down", after=12)
for _ in range(k):
    r.tap("right", after=12)
r.tap("start", after=120).read("eq", 0xA0).wait(10)
r.hold(2, "b")
for f in range(90):
    r.wait(1).read(f"r{f}", 0x300 + RUSH, 0x558 + RUSH, 0x30, 0x378, 0x378 + RUSH)
r.chr("page", 0x1900, 0x19FF).chr("pal", 0x10, 0x1F, "nesPaletteRam")
r.read("artFrame", 0x544).read("artOam", *range(0x200, 0x300)).snap("called")
r.hold(12, "a").hold(1)
for f in range(60):
    r.hold(1, "right").read(f"ride{f}", 0x330 + RUSH, 0x348 + RUSH, 0x558 + RUSH, 0x378, 0x378 + RUSH)
    if f in (20, 50):
        r.snap(f"ride{f}")
res = r.go()
rows = [res.reads.get(f"r{f}") for f in range(90)]
jet = [f for f, v in enumerate(rows) if v and v[0] and v[1] == 0x24]
check("B calls him: Rush Jet's anim $24 (Balrog's frames) in slot 4", bool(jet), rows[-1])
check("his tiles: the balrog1 page", res.chr.get("page") == PAGE)
pal = res.chr.get("pal", b"")
check("palette E: black, white, orange", bytes(pal[1:4]) == bytes([0x0F, 0x30, 0x27]), pal.hex())
xs = [v[1] << 8 | v[0] for v in (res.reads.get(f"ride{f}") for f in range(60)) if v and v[2] == 0x24]
check("Balrog's native Jet AI flies forward", len(xs) > 30 and xs[-1] != xs[0], (len(xs), xs[:1], xs[-1:]))
def spritebyte(a):
    return ROM[(0x40 if a < 0xA000 else 0x41) * 8192 + (a & 8191)]
ap = spritebyte(0xBE24) | spritebyte(0xBF24) << 8
frame = res.reads.get("artFrame", [0])[0] % ((spritebyte(ap) & 127) + 1)
sid = spritebyte(ap + 2 + frame)
lo, hi = (0xB900, 0xBB00) if spritebyte(ap) & 128 else (0xB800, 0xBA00)
sp = spritebyte(lo + sid) | spritebyte(hi + sid) << 8
pieces = spritebyte(sp) + 1
oam = res.reads.get("artOam", [])
check("Balrog actually renders the full custom metasprite", pieces > 9 and sum(0x90 <= t <= 0x9F for t in oam[1::4]) == pieces,
      (pieces, [hex(t) for t in oam[1::4] if 0x90 <= t <= 0x9F]))
res.save_grid("build/shots/balrog_ride.png", cols=3)

# Isolate passenger transport from Cossack's first room's low ceiling. Forced
# equip here is fixture setup only; the menu restriction above remains tested.
# Board with a short forward jump, then release the pad: both positions must
# advance together, not merely the vehicle. No physics/state writes are used.
r = Run().start_stage("bright").write(0xA0, 2).write(0xB2, 0x9C).wait(10)
r.hold(2, "b").wait(90).hold(12, "right", "a").wait(35)
for f in range(60):
    r.wait(1).read(f"carry{f}", 0x330, 0x348, 0x378, 0x30, 0x334, 0x34C, 0x37C, 0x55C, 0x304)
carried = r.go()
carry = [carried.reads.get(f"carry{f}", []) for f in range(60)]
valid = all(len(v) == 9 and v[3] == 0 and v[7:9] == [0x24,4] and v[6] - v[2] == 14 for v in carry)
if valid:
    px = [v[0] | v[1] << 8 for v in carry]
    bx = [v[4] | v[5] << 8 for v in carry]
    valid = px[-1] > px[0] + 32 and max(abs((p-b)-(px[0]-bx[0])) for p,b in zip(px,bx)) <= 1
check("native Jet carries Quote for 60 frames with no pad input", valid, carry[0] if carry else [])

# The native Rush identities must stay distinct: slot 3 is Marine, not Jet.
# Use Dive Man's underwater checkpoint and equip him through the real menu.
r = Run().start_stage("dive", checkpoint=1).write(0xB3, 0x9C).wait(10)
r.tap("start", after=60).tap("down", after=12).tap("right", after=12).tap("start", after=120)
r.hold(2, "b").wait(90).read("marine", 0xA0, 0xB3, 0x44, 0x30, 0x304, 0x55C, 0x558).snap("marine")
r.hold(40, "right").read("marineMove", 0x30, 0x330, 0x348, 0x558).snap("marine-move")
marine = r.go()
mv = marine.reads.get("marine", [])
check("underwater ITEM equips native Rush Marine in slot 3", mv and mv[0] == 3, mv)
check("Rush Marine materialises underwater with native anim $26", len(mv) == 7 and mv[4:6] == [4, 0x26], mv)
boarded = marine.reads.get("marineMove", [])
check("walking into Marine enters native riding state", len(boarded) == 4 and boarded[0] == 4 and boarded[3] == 0x27, boarded)
marine.save_grid("build/shots/rush_marine.png", cols=2)
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
