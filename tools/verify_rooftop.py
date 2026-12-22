"""Controller-only stage selection and collision checks for the rooftop study."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesen

for name in ("rooftop", "rooftop_debug"):
    r = mesen.Run(f"build/{name}.nes", fresh_save=True, zero_ram=True).wait(840)
    for _ in range(3):
        r.tap("start", after=90)
    r.tap("right").tap("start", after=60).until(48, 10).until(48, 0).wait(20)
    for i in range(12):
        r.read(str(i), 0x22, 0x348, 0x330, 0x378, 0x30, 0x2B)
        if i in (0, 2, 5, 8):
            r.snap(str(i))
        r.hold(18, "right", "a").hold(32, "right")
    z = r.go(timeout=100)
    assert not z.code and not z.timeout, (z.timeout, z.stderr[-300:])
    z.save_grid(f"build/{name}.png", cols=2)
    for step, page, height in [(0, 0, 180), (2, 1, 148), (5, 1, 164),
                               (6, 2, 132), (8, 2, 180), (11, 2, 180)]:
        stage, screen, x, y, status, room = z.reads[str(step)]
        assert (stage, screen, y, status, room) == (0, page, height, 0, 32), z.reads
    assert x == 240, z.reads
    print("PASS", name, "entry, stepped landings, scroll and end boundary")
