"""Mesen controls and weapon activation checks for the Into the Turf preview."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesen

rom = "build/into_the_turf_debug.nes"


def enter():
    r = mesen.Run(rom, fresh_save=True, zero_ram=True).wait(840)
    for _ in range(3):
        r.tap("start", after=90)
    return r.tap("right").tap("start", after=60).until(48, 10).until(48, 0).wait(20)


def run(r):
    z = r.go(timeout=100)
    assert not z.code and not z.timeout, (z.timeout, z.stderr[-300:])
    return z.reads


fields = (0x330, 0x378, 0x30, 0x528, 0x301, 0x331, 0x379)
r = enter()
r.wait(1).hold(14, "up").read("walk", *fields).hold(14, "up").read("back", *fields)
r.hold(4, "b").read("right", *fields).wait(5).read("right2", *fields)
r.hold(16, "down").hold(20, "down").hold(15, "down").read("front", *fields)
r.hold(4, "left", "b").read("left", *fields).wait(5).read("left2", *fields)
r.hold(12, "a").read("jump", *fields).wait(50).read("land", *fields)
r.hold(16, "up", "right").read("diagonal", *fields)
r.hold(13, "down", "a").read("slide", *fields).wait(32).read("stand", *fields)
d = run(r)
assert d["walk"][:3] == [128, 134, 0] and d["back"][:3] == [128, 132, 0], d
assert d["front"][:3] == [128, 180, 0], d
for label, sign in (("right", 1), ("left", -1)):
    x, y, state, flags, shot, sx, sy = d[label]
    assert state == 0 and bool(flags & 64) == (sign > 0), d
    assert shot == 2 and sy == y - 1 and (sx - x)*sign > 0, d
    assert (d[label+"2"][5] - sx)*sign > 0, d
assert d["jump"][2] == 1 and d["jump"][1] < 150 and d["land"][1:3] == [180, 0], d
assert d["diagonal"][0] > 128 and d["diagonal"][1] in (168, 169), d
assert d["slide"][2] == 2 and d["stand"][1:3] == d["diagonal"][1:3], d
print("PASS depth limits, facing, muzzle, diagonal, jump and slide")

# Direct slot fixtures isolate firing from the menu and include the Wire pickup.
r = enter()
for w in (7, 9, 0, 13, 11, 4, 5, 1, 2, 3, 6):
    r.write(0xA0, w).write(0xB0+w, 156).write(0x330, 118).write(0x348, 0).write(0x7FC0, 0)
    for i in range(1, 8):
        for base in (0x300, 0x5A0, 0x5B8, 0x408):
            r.write(base+i, 0)
    r.wait(6).hold(6, "up" if w % 2 else "down").hold(5, "b").wait(4)
    r.read(str(w), 0x30, 0x7FC0, 0x301, 0x302, 0x303, 0x304).wait(55)
d = run(r)
for slot, index, value in [(0, 2, 2), (4, 2, 15), (5, 1, 1), (6, 1, 8),
                           (7, 3, 7), (9, 0, 1), (11, 4, 12), (13, 4, 14)]:
    assert d[str(slot)][index] == value, d
assert all(d[str(slot)][5] == 4 for slot in (1, 2, 3)), d
print("PASS Buster, Rush calls, special weapon activation and utility slots")

r = mesen.Run(rom, fresh_save=True, zero_ram=True).start_stage("pharaoh").wait(20)
r.read("entry", *fields).hold(24, "down").read("down", *fields).hold(24, "up").read("up", *fields)
d = run(r)
assert d["down"][:3] == d["up"][:3] == d["entry"][:3], d
print("PASS Mario stage retains normal controls")
