"""Section fixtures for Wire targeting. Test stage-local species fields, including
non-map children. Freeze actors at the hook rather than testing each AI's motion.
Mad Forest uses a real encounter because the bridge owns its actors.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

# Type, map index ($FF for a child), species, HP, expected shield HP.
# Zero means damage only. None means a hostile shot.
cases = {
    "skull": [
        (0x40, 0, 7, 3, 3), (0x42, 3, 0x21, 6, 0),
        (0x40, 9, 0x34, 127, 1), (0x49, 8, 0x37, 3, 3),
        (0x40, 20, 6, 12, 12), (0x49, 25, 0x49, 1, 1),
        (0x52, 34, 0x73, 5, 5), (0x40, 255, 0x75, 1, 1),
        (0x40, 255, 0x2D, 1, None)],
    "pharaoh": [(0x4A, index, i, hp, hp) for i, (index, hp) in
                enumerate([(21, 1), (0, 2), (1, 2), (22, 2), (26, 4), (16, 3)])],
    "drill": [(0x7A, 0, 0, 16, 1), (0x7A, 4, 1, 2, 2),
              (0x7A, 6, 2, 2, 2), (0x7B, 10, 0, 2, 2)],
    "toad": [(0x7A, 1, 0, 5, 5), (0x7B, 2, 1, 4, 4),
             (0x7B, 18, 2, 4, 4), (0x7A, 0, 3, 4, 4),
             (0x7A, 29, 4, 50, 0), (0x7A, 20, 5, 100, 11),
             (0x7A, 30, 7, 10, 10), (0x7B, 255, 6, 1, None)],
}


def roster(stage):
    r = Run(fresh_save=True, zero_ram=True).start_stage(stage)
    r.write(0xA0, 5).write(0xB5, 156)
    for i, (kind, index, species, hp, expected) in enumerate(cases[stage]):
        r.write(0x317, 0).wait(2)
        r.write(0x330, 128).write(0x378, 100).write(0x30, 1)
        r.write(0x3F0, 0).write(0x3D8, 0).write(0x3C, 80)
        for base, value in [(0x300, kind), (0x330, 148), (0x348, 0), (0x378, 100),
                            (0x408, 0x81 if stage == "skull" and index == 20 else 0xC1), (0x438, index), (0x450, hp),
                            (0x528, 0x90), (0x588, 0x13), (0x5A0, 0xDC), (0x5B8, 0)]:
            r.write(base+23, value)
        r.write({"toad": 0x7E68, "pharaoh": 0x480}.get(stage, 0x510)+23, species)
        r.hold(7, "right", "b").read(str(i), 0x7FC0, 0x467, 0x41F, 0x7FC5, 0x7FDA)
    z = r.go(timeout=120)
    assert not z.timeout and not z.code, z.stderr[-500:]
    for i, (_, _, _, hp, expected) in enumerate(cases[stage]):
        row = z.reads[str(i)]
        if expected is None:
            assert row == [3, 3, 0, 23, 3], (stage, i, row)
        elif expected:
            assert row == [3, expected, 0, 23, expected], (stage, i, row)
        else:
            assert row[:2] == [0, hp-3], (stage, i, row)
    print("PASS", stage, len(cases[stage]), "Wire targets")


def forest():
    r = Run(fresh_save=True, zero_ram=True).start_stage("dive")
    r.write(0xA0, 5).write(0xB5, 156)
    for _ in range(28):
        r.write(0x3C, 90).hold(8, "right")
    r.read("before", 0x7D71, 0x7B7C, 0x467)
    r.hold(11, "right", "b").hold(16, "up")
    r.read("held", 0x7FC0, 0x7FDA, 0x7D83, 0x41F, 0x7939, 0x791D, 0x347, 0x38F, 0xFC)
    r.hold(4, "b", "right").read("burst", 0x7FC0, 0x7D83, 0x7D71, 0x7A4F, 0x317)
    z = r.go(timeout=120)
    assert not z.timeout and not z.code, z.stderr[-500:]
    assert z.reads["before"] == [23, 4, 64], z.reads
    h = z.reads["held"]
    assert h[:4] == [3, 1, 1, 0] and h[4:6] == [h[6]-h[8], h[7]], z.reads
    assert z.reads["burst"] == [5, 0, 0, 0, 0], z.reads
    print("PASS Mad Forest native enemy, proxy, shield HP and throw")


if __name__ == "__main__":
    for name in sys.argv[1:] or [*cases, "dive"]:
        forest() if name == "dive" else roster(name)
