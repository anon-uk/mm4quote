"""Exercise the low-health Toad/Snake handoff without freezing player HP."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

r = Run(fresh_save=True, zero_ram=True).goto_boss("skull")
r.until(0x60B4, 2, limit=400, what="first pattern")
r.write(0x467, 15).write(0xBF, 15).write(0x60B6, 1).write(0x60B4, 1).write(0x60BB, 0)
r.wait(2).until(0x60B4, 2, limit=200, what="Toad pattern")
r.write(0x330, 130).write(0x47F, 4).write(0x3C, 0).wait(7)
fields = (0x60B4, 0x60C5, 0xB0, 0x347, 0x38F, *range(0x308, 0x317))
r.read("dance", 0x56F, 0x60C3, *fields)
r.hold(2, "b").wait(20).read("cancel", 0x56F, *fields)
# End this turn via the scheduler timeout. Leave an old hostile shot in
# the arena to verify the transition removes it before the next volley.
r.write(0x316, 0x72).write(0x59E, 0x13).write(0x5B6, 0xDC).write(0x60C0, 4)
r.wait(1).read("enter", *fields)
r.hold(24, "left").read("recover", 0x330, *fields)
r.wait(12).read("ready", *fields)
for i in range(52):
    r.wait(3).read(str(i), *fields)
z = r.go(timeout=160)
assert not z.timeout and not z.code, z.stderr[-500:]
d = z.reads
assert d["dance"][:3] == [0x43, 1, 2] and 0xCF not in d["dance"][7:], d["dance"]
assert d["cancel"][0] == 0x41 and 0xCF not in d["cancel"][6:], d["cancel"]
assert d["enter"][:3] == [4, 36, 156] and not any(d["enter"][5:]), d["enter"]
assert d["recover"][0] < 110 and d["recover"][1:4] == [4, 12, 156], d["recover"]
assert d["ready"][:3] == [4, 0, 156] and not any(d["ready"][5:]), d["ready"]
assert any(0xCF in d[str(i)][5:] for i in range(52))
assert any(d[str(i)][0] == 1 for i in range(52))
print("PASS interruptible solo dance, cleared shots, 36 mobile recovery ticks, Snake volley and exit")
