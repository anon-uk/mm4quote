"""Mesen section checks for a native ladder and a Mad Forest stair transfer."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run


def native_ladder(rom):
    r = Run(rom, zero_ram=True, fresh_save=True).start_stage("skull", stage=12)
    # Place Mega Man just within reach of the ladder on Wily 1's opening screen.
    # Normal input must grab the ladder and climb it in both directions.
    r.write(0x330, 0x38).write(0x378, 0x68).write(0x30, 1)
    r.write(0x03D8, 0).write(0x03F0, 0)
    r.hold(4, "up").read("grab", 0x30, 0x378)
    r.hold(20, "up").read("up", 0x30, 0x378)
    r.hold(14, "down").read("down", 0x30, 0x378)
    z = r.go(timeout=120)
    return (z.code == 0 and z.reads == {"grab": [3, 100], "up": [3, 74], "down": [3, 92]},
            z.timeout or z.reads)


def forest_stairs(rom):
    r = Run(rom, zero_ram=True, fresh_save=True).start_stage("dive", checkpoint=1)
    r.press("right").until(0x330, 0xE0, 200, "reach the R3 stairs")
    for frame in range(274):
        # Protect HP while waiting on the floor and while climbing.
        r.write(0x3C, 0x10).write(0xB0, 0x9C)
        if frame < 24:
            r.wait(1)
        else:
            r.hold(1, "up")
        if frame == 24:
            r.read("mount", 0x2B, 0x30, 0x6041)
    r.read("arrive", 0x2B, 0x30, 0x6041)
    z = r.go(timeout=120)
    mount, arrive = z.reads.get("mount", []), z.reads.get("arrive", [])
    ok = (z.code == 0 and len(mount) == len(arrive) == 3 and
          mount[0] & 15 == 3 and mount[1:] == [3, 1] and
          arrive[0] & 15 == 4 and arrive[1:] == [0, 0])
    return ok, z.timeout or z.reads


if __name__ == "__main__":
    rom = sys.argv[1] if len(sys.argv) > 1 else "build/mm4quote.nes"
    passed = True
    for name, verify in (("Wily 1 ladder climbs both ways", native_ladder),
                         ("Mad Forest stairs transfer R3 to R4", forest_stairs)):
        ok, detail = verify(rom)
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}", flush=True)
        passed &= ok
    sys.exit(not passed)
