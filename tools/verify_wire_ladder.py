"""One-tap Wire casts into Wily 1's opening ladder, including a grazing hit."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

r = Run(fresh_save=True, zero_ram=True).start_stage("skull", stage=12)
r.write(0xA0, 5).write(0xB5, 156).write(0x60E7, 0)
# The bottom rung ends at y=111. A horizontal center line at 114
# misses it, but the top edge of the open claw reaches it.
for name, y, direction in (("edge", 114, ("left",)), ("diagonal", 126, ("left", "up"))):
    r.write(0x330, 100).write(0x378, y).write(0x30, 1)
    r.write(0x3D8, 0).write(0x3F0, 0)
    r.hold(1, "b", *direction).wait(30)
    r.read(name, 0x30, 0x330, 0x378, 0x7FC0, 0xB5)
    r.hold(10, "up").read(name + "_up", 0x30, 0x378)
    r.hold(6, "down").read(name + "_down", 0x30, 0x378)

z = r.go(timeout=120)
assert not z.timeout and not z.code, z.stderr[-500:]
d = z.reads
assert d["edge"] == [3, 56, 104, 0, 156], d
assert d["diagonal"] == [3, 56, 88, 0, 156], d
for name in ("edge", "diagonal"):
    up, down = d[name + "_up"], d[name + "_down"]
    assert up[0] == down[0] == 3 and up[1] < down[1] < d[name][2], d
print("PASS edge and diagonal ladder catches, automatic mount, climb and energy")
