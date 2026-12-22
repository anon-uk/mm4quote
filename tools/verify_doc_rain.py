"""Compare the same Doc Robot Rain Flush with and without a late Buster hit."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

r = Run(fresh_save=True, zero_ram=True).goto_boss("skull")
r.write(0x60B6, 1).write(0x60B4, 1).write(0x60BB, 0)
r.until(0x60B4, 2, limit=400, what="first pattern")
fields = (0x60B7, 0x56F, 0x497, 0x13A, 0xB0, 0x60B5)
for name in ("hit", "idle"):
    r.write(0x60B6, 1).write(0x60B4, 1).write(0x60BB, 0)
    r.wait(2).until(0x60B4, 2, limit=200, what="Toad pattern")
    r.write(0x330, 130).write(0x47F, 4).write(0x5CF, 0).write(0x3C, 0).write(0xB0, 156)
    r.wait(7).read(name + "_dance", *fields)
    if name == "hit":
        # Shot reaches him after the native dance stops polling for weapons.
        r.wait(36).hold(2, "b").wait(6).read("late", 0x557)
        r.wait(22)
    else:
        r.wait(66)
    r.read(name, *fields)

z = r.go(timeout=120)
assert not z.timeout and not z.code, z.stderr[-500:]
d = z.reads
for name in ("hit", "idle"):
    assert d[name + "_dance"][:5] == [0xDA, 0x43, 0, 0, 156], d
assert d["late"] == [8], d
assert d["hit"] == [0x47, 0x41, 0, 0, 156, 1], d
assert d["idle"][:2] == [0xDA, 0x6E] and d["idle"][3] and d["idle"][4] == 152, d
print("PASS late Buster hit interrupts Rain Flush, uninterrupted rain still deals 4 HP")
