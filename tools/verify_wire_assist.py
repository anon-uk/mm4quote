"""Wire projectile return and outward fire in the empty Doc Shadow corridor."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_doc_joins import mesen, patched

r = mesen.Run(patched(7, 14, 7), fresh_save=True, zero_ram=True)
r.start_stage("skull", checkpoint=1)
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
clear()
actor(23, 120, 0, 0x72, 0x8F, 2)
r.hold(8, "right", "b").wait(16).read("caught", state, 0x7FCB, 0x41F, 0x7FD0, 0xB0)
actor(22, 158, 9)
r.hold(2, "b").wait(7).read("return", state, 0x466, 0x317, 0xB0)
r.wait(20)
clear()
# Hammer Joe with his normal attack timer and a stationary target.
r.write(0x330, 70).log_writes(0xDC, 0xE3)
actor(23, 108, 6, 0x40, 0x81, 20)
r.write(0x527, 6).write(0x56F, 0x26).write(0x4AF, 0).write(0x557, 0).write(0x587, 0)
actor(21, 193, 9)
r.hold(7, "right", "b").wait(72).read("hammer", state, 0x7FD0, 0x316, 0x526, 0x41E)
r.wait(108).read("impact", 0x465, 0xB0)
clear()
r.write(0x527, 7).write(0x330, 128)
actor(23, 164, 5)
actor(22, 212, 9)
actor(21, 44, 9)
r.hold(7, "right", "b").wait(16).read("right", state, 0x53F, 0x7FD0, 0x347, 0x330)
r.wait(14).read("rightHit", 0x466, 0x465, 0xB0, 0x7FDA)
r.hold(3, "left").wait(30).read("left", state, 0x53F, 0x7FD0, 0x347, 0x330)
r.wait(15).read("leftHit", 0x466, 0x465, 0xB0, 0x7FDA, uses, energy)
z = r.go(timeout=120)
assert not z.timeout and not z.code, z.stderr[-500:]
d = z.reads
assert d["caught"] == [3, 1, 0, 0, 156], d
assert d["return"] == [5, 6, 0, 156], d
assert d["hammer"] == [3, 22, 64, 45, 0] and d["impact"] == [5, 156], d
assert all(v != 0x22 for _, _, v in z.writes)
for name, facing, speed in (("right", 64, 0), ("left", 0, 0)):
    mode, flags, dx, held, player = d[name]
    assert mode == 3 and flags & 64 == facing and dx == speed, d
    assert (held > player) == bool(facing), d
assert d["rightHit"] == [9, 9, 156, 5], d
assert d["leftHit"] == [9, 9, 156, 5, 3, 156], d
print("PASS hostile shot capture and return, native hammer, passive enemy both sides, HP and energy")
