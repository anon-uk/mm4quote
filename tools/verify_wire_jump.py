"""Jump from both walls and a ceiling tether in Doc Shadow's opening room."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

r = Run(fresh_save=True, zero_ram=True).start_stage("skull")
r.write(0xA0, 5).write(0xB5, 156)
fields = (0x7FC0, 0x330, 0x378, 0x30, 0xB5, 0x60E7)
for side in ("right", "left", "up"):
    y = 100 if side == "up" else 180
    r.write(0x330, 128).write(0x378, y).write(0x30, int(side == "up"))
    r.write(0x3F0, 0).write(0x3D8, 0)
    r.hold(2, side, "b").hold(35, "b").read(side, *fields)
    # Release B simultaneously on the left, keep holding it otherwise.
    buttons = () if side == "left" else ("b",)
    r.hold(1, "a", *buttons).read(side + "_launch", *fields, 0x3F0)
    r.hold(6, *buttons).read(side + "_air", *fields)
    r.wait(2)

z = r.go(timeout=120)
assert not z.timeout and not z.code, z.stderr[-500:]
d = z.reads
for side in ("right", "left", "up"):
    before, launch, air = d[side], d[side + "_launch"], d[side + "_air"]
    assert before[0] == 2 and launch[0] == 6 and launch[-1] == 5, d
    assert air[3] == 1 and air[2] < before[2] - 15, d
    assert air[4:] == before[4:], d
assert d["right_air"][1] < d["right"][1] and d["left_air"][1] > d["left"][1], d
print("PASS wall kicks, ceiling jump, B held or released, no extra energy")
