"""Section test for Wire in the empty Doc Shadow corridor, screen 14.
Use the real menu and terrain. Inject stationary actors so impact spacing,
remaining health and projectile timing are deterministic.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_doc_joins import mesen, patched

r = mesen.Run(patched(7, 14, 7), fresh_save=True, zero_ram=True)
r.start_stage("skull", checkpoint=1)
r.log_writes(0xDC, 0xE3)
state, uses, energy = 0x7FC0, 0x60E7, 0xB5


def actor(slot, x, hp, kind=0x40, flags=0xC1, index=2):
    # $DC13 is a fixed-bank RTS. Leave normal drawing and collision enabled.
    for base, value in [(0x300, kind), (0x330, x), (0x348, 14), (0x378, 180),
                        (0x408, flags), (0x438, index), (0x450, hp),
                        (0x528, 0x90), (0x558, 80), (0x588, 0x13), (0x5A0, 0xDC)]:
        r.write(base + slot, value)


def clear():
    for n in range(20, 24):
        r.write(0x300 + n, 0).write(0x5B8 + n, 0)
    r.write(0x330, 80).wait(2)


r.write(energy, 156).tap("start", after=55)
for direction in ("down", "down", "right"):
    r.tap(direction, after=16)
r.tap("start", after=55).read("select", 0xA0, energy)
r.hold(11, "up", "b").read("anchor", state, uses, energy)
r.hold(12, "up", "b").read("rise", 0x378)
r.wait(45).read("land", state, 0x378)
r.hold(13, "up", "right", "b").read("diagonal", state, energy, uses, 0x330)
r.wait(48).read("release", state, 0x330, 0x378)
clear()
r.hold(19, "right", "b").wait(4).read("miss", state, energy, uses)
clear()
actor(23, 120, 5)
r.wait(2).hold(7, "right", "b").wait(2).read("shield", state, energy, uses, 0x41F)
r.hold(4, "up", "left").wait(12).read("rotate", state, state+1, 0x378, 0x38F, uses)
r.hold(4, "right").wait(2)
actor(22, 160, 9)
actor(21, 176, 6)
r.hold(3, "b").wait(5).read("impact", state, 0x317, 0x466, 0x465)
r.wait(18)
clear()
actor(23, 120, 6, kind=0x42, index=3)  # massive Bikky
r.hold(8, "right", "b").wait(2).read("heavy", state, 0x467, energy, uses)
clear()
actor(23, 120, 5)
r.hold(7, "right", "b").wait(3)
for label in ("warn", "broken"):
    actor(20, 112, 0, 0x72, 0x8F, 255)
    r.wait(3).read(label, state, 0xB0, 0x467, 0x314, 0x7FD8)
r.wait(80)
clear()
actor(23, 148, 0, 0xC1, 1)
r.write(0x56F, 30).write(0x59F, 0x4A).write(0x5B7, 0xBC)  # native 1-up
r.hold(9, "right", "b").read("fetch", state, 0xA1)
r.wait(25).read("item", state, 0xA1, energy, uses)
clear()
r.write(energy, 129).write(uses, 3)
actor(23, 120, 4)
r.hold(8, "right", "b").wait(15).read("empty", state, energy, uses)
r.hold(1, "b").wait(11).read("bounce", state, 0x7FD6)
r.wait(30).hold(5, "b").read("spent", state, 0x317, energy)
z = r.go(timeout=120)
assert not z.timeout and not z.code, z.stderr[-500:]
d = z.reads
cues = [v for _, _, v in z.writes if 0x4C <= v <= 0x53]
assert set(cues) == set(range(0x4C, 0x54)), cues
for name, expected in {
    "select": [5, 156], "anchor": [2, 1, 156], "land": [0, 180],
    "miss": [0, 156, 2], "shield": [3, 156, 3, 0],
    "rotate": [3, 10, 180, 162, 3], "impact": [5, 0, 4, 3],
    "heavy": [0, 3, 155, 0], "warn": [3, 156, 1, 0, 1],
    "broken": [5, 152, 0, 0, 0], "fetch": [7, 2],
    "item": [0, 3, 155, 2], "empty": [3, 128, 0],
    "bounce": [4, 1], "spent": [0, 0, 128],
}.items():
    assert d[name] == expected, (name, d[name], expected)
assert 136 <= d["rise"][0] < 160, d["rise"]
assert d["diagonal"][:3] == [2, 156, 2], d["diagonal"]
assert d["release"][0::2] == [0, 180] and d["release"][1] > d["diagonal"][3], d
print("PASS menu, ceiling and diagonal movement, energy, shield, impact, splash, heavy, 1-up and bounce")

# Both sides of Shadow's starting platform have spikes. Stop one player
# half-width from the wall and stay there without continued D-pad input.
r = mesen.Run(fresh_save=True, zero_ram=True).start_stage("skull")
r.write(0xA0, 5).write(energy, 156)
for direction in ("right", "left"):
    r.write(0x330, 128).write(0x378, 180).write(0x30, 0).write(0x3F0, 0).write(0x3D8, 0)
    r.hold(2, direction, "b")
    for n in (35, 28):
        r.hold(n, "b").read(direction+str(n), state, 0x330, 0x378, 0xB0)
    r.wait(3).read(direction, state, energy, uses)
z = r.go(timeout=120)
assert not z.timeout and not z.code, z.stderr[-500:]
for direction, x in (("right", 216), ("left", 40)):
    for n in (35, 28):
        row = z.reads[direction+str(n)]
        assert row == [2, x, 180, 156], (direction, row)
    assert z.reads[direction][0] != 2, z.reads
assert z.reads["left"][1:] == [156, 2], z.reads
print("PASS both wall grabs, held position over spikes, release and two quarter-unit grabs")

# Let the midpoint encounter spawn normally and extend its opening rest.
r = mesen.Run(patched(7, 14, 7), fresh_save=True, zero_ram=True)
r.start_stage("skull", checkpoint=1).hold(310, "right").write(0x60DF, 200)
r.write(0xA0, 5).write(energy, 156).write(0x330, 140)
r.read("before", 0xF9, 0x317, 0x467, 0xBF)
r.hold(10, "right", "b").read("hit", 0x317, 0x467, 0xBF, state, uses)
z = r.go(timeout=120)
assert not z.timeout and not z.code, z.stderr[-500:]
assert z.reads["before"] == [15, 0x71, 31, 31], z.reads
assert z.reads["hit"] == [0x71, 28, 28, 0, 1], z.reads
print("PASS midpoint Doc Robot takes charged damage without being grabbed")
