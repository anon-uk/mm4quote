"""Mesen: hold a diagonal ceiling grapple through two reversals in Shadow's opening."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

r = Run(fresh_save=True, zero_ram=True).start_stage("skull")
r.log_writes(0xDC, 0xE3)
r.write(0xA0, 5).write(0xB5, 156).write(0x330, 96).write(0x378, 84)
r.write(0x30, 1).write(0x3F0, 0).write(0x3D8, 0).write(0x3C, 150)
r.hold(2, "b", "right", "up")
for i in range(110):
    r.hold(1, *(["b"] if i < 100 else [])).read(
        str(i), 0x7FC0, 0x330, 0x378, 0x7FC2, 0x7FC4, 0x7FCB)
z = r.go(timeout=110)
assert not z.timeout and not z.code, z.stderr[-500:]
rows = [z.reads[str(i)] for i in range(110)]
held = rows[10:100]
assert all(row[0] == 2 and row[3:] == held[0][3:] for row in held), held
radii = [math.hypot(x-x0, y-y0) for _, x, y, x0, y0, length in held]
assert max(abs(radius-held[0][5]) for radius in radii) <= 3, (min(radii), max(radii))
assert max(row[1] for row in held[:45]) > 190 and min(row[1] for row in held[45:]) < 110
assert rows[100][0] == 6 and rows[109][1] > rows[100][1] > rows[99][1], rows[-11:]
cues = [v for _, _, v in z.writes if 0x4C <= v <= 0x53]
assert cues == [0x4C, 0x4D, 0x4F], cues
print(f"PASS arc {min(radii):.1f}-{max(radii):.1f}px, release momentum, cast/latch/release once")
