"""Native held attacks against stationary targets in three opening rooms."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run


def check(stage, kind, mode, hp, target_x, target_y, projectile, damage):
    r = Run(fresh_save=True, zero_ram=True).start_stage(stage)
    r.write(0xA0, 5).write(0xB5, 156).write(0x3C, 160)
    for slot, x in [(23, 96), (16, target_x)]:
        # Stay still until Wire takes control. $DC13 is a fixed-bank RTS.
        for base, value in [(0x300, kind), (0x330, x), (0x348, 0), (0x378, 100),
                            (0x408, 0xC1), (0x438, 1), (0x450, hp), (0x528, 0x90),
                            (0x588, 0x13), (0x5A0, 0xDC), (0x480, mode), (0x4C8, 28),
                            (0x510, 2), (0x5B8, 0)]:
            r.write(base + slot, value)
    if stage == "toad":
        r.write(0x7E7F, 5).write(0x7E1F, 0).write(0x7E78, 0)
    r.write(0x388, target_y).write(0x460, 9)
    for i in range(45):
        r.write(0x330, 64).write(0x378, 100).write(0x3F0, 0).write(0x30, 1)
        r.hold(2, *(["right", "b"] if i < 4 else []))
        r.read(str(i), 0x7FC0, 0x7FD0, 0x7FD1, 0x56F, 0x460)
    z = r.go(timeout=120)
    assert not z.code and not z.timeout, z.stderr[-400:]
    rows = list(z.reads.values())
    if projectile:
        assert any(slot and kind == projectile for _, slot, kind, _, _ in rows), rows
    else:
        assert all(not row[1] for row in rows if row[0] == 3) and any(row[3] == 0x24 for row in rows)
    assert rows[-1][0] == 3 and rows[-1][-1] == 9 - damage, rows[-1]
    print("PASS", stage, "native attack and damage")


check("drill", 0x7A, 0, 2, 112, 108, None, 2)
check("pharaoh", 0x4A, 4, 4, 148, 70, 0x4B, 3)
check("toad", 0x7A, 1, 100, 148, 108, 0x7B, 2)
