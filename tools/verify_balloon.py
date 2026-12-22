"""Exercise Balloon in Doc Shadow's opening room with real menu and terrain."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_doc_joins import mesen

r = mesen.Run("build/mm4quote.nes", fresh_save=True, zero_ram=True)
r.start_stage("skull", checkpoint=0)
state, seconds, frames, grace, drain = 0x7FC0, 0x7FC7, 0x7FC8, 0x7FCB, 0x7FDA
energy, hp = 0xB6, 0xB0


def actor(slot, x, y, flags=0x41, kind=0x40, index=2):
    # Stationary test targets, same RTS as verify_wire.
    for base, value in [(0x300, kind), (0x330, x), (0x348, 0), (0x378, y),
                        (0x408, flags), (0x438, index), (0x450, 15),
                        (0x528, 0x90), (0x558, 80), (0x588, 0x13), (0x5A0, 0xDC)]:
        r.write(base + slot, value)


r.write(energy, 156).tap("start", after=55)
for direction in ("down", "down", "right"):
    r.tap(direction, after=16)
r.tap("start", after=55).read("select", 0xA0, energy, hp)
r.hold(1, "b").wait(40).read("ride", state, seconds, frames, drain, 0x378)
actor(23, 128, 148, 0xC1)
actor(22, 128, 148, 0x8F, 0x72, 255)
r.write(0x3C, 0).wait(10).read("protected", state, hp, 0x30)
r.write(0x317, 0).write(0x316, 0)
r.hold(8, "a").read("off", state, seconds, frames, drain)
r.wait(22).read("paused", state, seconds, frames, drain)
r.wait(25).read("resume", state, seconds, frames, drain)
r.hold(1, "b").read("armed", state, grace)
r.wait(87).read("warning", state, grace)
for slot, x in [(23, 128), (22, 166), (21, 198)]:
    actor(slot, x, 184)
r.wait(6).read("blast", state, hp, 0x467, 0x466, 0x465)
for slot in range(21, 24):
    r.write(0x300 + slot, 0)
r.wait(65).read("clear", state, 0x378)
r.write(energy, 156).hold(1, "b").wait(120).read("cost", state, seconds, energy)
r.wait(360).read("auto", state, seconds, grace, energy)
r.hold(4, "a").wait(85).read("pending", state, grace)
r.wait(3).read("drop", state, grace)
r.wait(65).hold(2, "b").wait(30).hold(30, "down").read("floor", state, 0x378)
r.hold(32, "left").hold(35, "down").read("spikes", state, 0x330, 0x378, 0x30, hp)
z = r.go(timeout=150)
assert not z.code and not z.timeout
d = z.reads
assert d["select"] == [6, 156, 156], d
assert d["ride"] == [8, 8, 20, 80, 148], d
assert d["protected"] == [8, 156, 1], d
assert d["paused"] == d["off"] and d["off"][0] == 9, d
assert d["resume"][:2] == [8, 7] and d["resume"][3] < d["off"][3], d
assert d["armed"] == [8, 90] and d["warning"] == [8, 3], d
assert d["blast"] == [11, 156, 5, 9, 15], d
assert d["clear"] == [0, 180] and d["cost"] == [8, 6, 155], d
assert d["auto"] == [8, 0, 90, 152], d
assert d["pending"][1] == 1 and d["drop"] == [10, 0], d
assert d["floor"] == [8, 156] and d["spikes"][3] == 7, d
print("PASS Balloon ride, shield, remount, manual and timed bomb, damage, floor and spikes")
