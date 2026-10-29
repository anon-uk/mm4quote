# Checks in Mesen 2 (tools/mesen.py), the emulator the user plays on, and a
# cross-check that cynes (tools/emu.py) matches Mesen frame for frame on the same
# inputs, so the faster cynes tests can be trusted.
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run
from emu import Game, STAGES

fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

PLAYER = (0x330, 0x348, 0x378, 0x30, 0xB0)        # x, x screen, y, state, HP

for rom in ("build/vanilla.nes", "build/mm4quote.nes"):
    for s in STAGES:
        res = Run(rom).start_stage(s).read("p", *PLAYER).go()
        hp = res.reads.get("p", [0] * 5)[4] & 0x1F
        check(f"Mesen, {os.path.basename(rom)}, {s}: player lands", not res.timeout and hp == 28,
              res.timeout or f"HP {hp}")

# one scripted run, read every frame in both emulators
script = [(30, ("right",)), (12, ("right", "a")), (20, ("right",)), (3, ("b",)), (20, ())]
r = Run().start_stage("bright")
g = Game().start_stage("bright")
n = 0
for frames, pad in script:
    for _ in range(frames):
        r.hold(1, *pad).read(f"f{n}", *PLAYER)
        n += 1
r.snap("end")
res = r.go()
diff = None
n = 0
for frames, pad in script:
    for _ in range(frames):
        g.hold(1, *pad)
        ours = [g.ram[a] for a in PLAYER]
        if diff is None and ours != res.reads.get(f"f{n}"):
            diff = f"frame {n}: cynes {ours} vs Mesen {res.reads.get(f'f{n}')}"
        n += 1
check(f"cynes matches Mesen for {n} frames of walking, jumping and firing", diff is None, diff or "")

res.save_grid("build/shots/test_mesen.png")
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
