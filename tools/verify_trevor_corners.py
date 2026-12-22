"""Mesen: Trevor opens a path out of either corner in both fight phases.

Starts from the boss checkpoint. Each fixture positions Mega Man and Trevor once.
Only the fixtures that begin with the actors already overlapping use invulnerability.
The boss runs freely while Mega Man waits and walks out by controller input.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run


BOSS = 23
CASES = (
    ("left approach, first phase", 0x2C, 0x60, 31, 5, False, "right"),
    ("right approach, second phase", 0xD4, 0xA0, 10, 5, False, "left"),
    ("left windup at whip range", 0x36, 0x71, 10, 1, False, "right"),
    ("right windup at whip range", 0xCA, 0x8F, 31, 1, False, "left"),
    ("Trevor behind Mega Man on the left", 0x2C, 0x24, 10, 1, True, "right"),
    ("Trevor behind Mega Man on the right", 0xD4, 0xDC, 31, 1, True, "left"),
)


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else "build/mm4quote.nes"
    run = Run(rom, fresh_save=True, zero_ram=True).goto_boss("dive").wait(5)
    for i, (_, player_x, boss_x, hp, state, overlap, inward) in enumerate(CASES):
        # Remove projectiles left by the preceding fixture.
        for slot in range(8, BOSS):
            run.write(0x300 + slot, 0).write(0x5A0 + slot, 0)
        run.write(0x330, player_x).write(0x378, 0xB4).write(0x30, 0)
        run.write(0x03A8, 0).write(0x03C0, 0).write(0xB0, 0x9C).write(0x3C, 0x7F if overlap else 0)
        run.write(0x330 + BOSS, boss_x).write(0x378 + BOSS, 0xB0)
        run.write(0x450 + BOSS, hp).write(0x480 + BOSS, state)
        run.write(0x468 + BOSS, 1 if state == 1 else 30)
        run.write(0x528 + BOSS, 0xD0 if player_x > boss_x else 0x90)
        run.write(0x03A8 + BOSS, 0).write(0x03C0 + BOSS, 1 if player_x > boss_x else 0xFF)
        run.write(0x558 + BOSS, 0x13 if state == 1 else 0x11)
        run.write(0x540 + BOSS, 0).write(0x570 + BOSS, 0)
        run.wait(1).read(f"hop{i}", 0x480 + BOSS, 0x04E0 + BOSS)
        run.wait(33).read(f"apex{i}", *range(0x308, 0x317))
        run.wait(23).read(f"land{i}", 0x330 + BOSS, 0x378 + BOSS, 0x480 + BOSS)
        run.hold(20, inward).read(f"exit{i}", 0x330, 0xB0)
    result = run.go(timeout=150)
    passed = result.code == 0
    for i, (name, player_x, _, _, _, _, inward) in enumerate(CASES):
        hop = result.reads.get(f"hop{i}")
        apex = result.reads.get(f"apex{i}", [])
        land = result.reads.get(f"land{i}")
        exit_x, hp = result.reads.get(f"exit{i}", [player_x, 0])
        traveled = exit_x - player_x if inward == "right" else player_x - exit_x
        ok = hop == [4, 2] and len(apex) == 15 and 0x69 not in apex and land == [0x80, 0xB0, 0]
        ok &= traveled > 0 and 0x38 <= exit_x < 0xC8 and hp == 0x9C
        print(f"{'PASS' if ok else 'FAIL'} {name}: hop {hop}, landing {land}, exit {traveled}px")
        passed &= ok
    if result.timeout:
        print(f"TIMEOUT {result.timeout}")
    sys.exit(not passed)


if __name__ == "__main__":
    main()
