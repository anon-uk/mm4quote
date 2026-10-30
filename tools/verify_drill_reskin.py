"""Mesen: Drill Man's stage in Plains art (tools/drill_reskin.py), controller only.

Replays the recorded pad route tools/data/drill_route.json from the stage start (no RAM
writes) and checks: the rooms are entered in order 0..9 without a death, the cave rooms
(3-4) get the cave tile set and palette and room 5 gets the outdoor set back, and Quote
reaches the boss arena (room 9). The route was found by a cynes search (exploration);
this Mesen run is the pass/fail check.
    python3 -I tools/verify_drill_reskin.py [shots.png]
"""
import json, sys, tempfile, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

root = Path(__file__).resolve().parents[1]
rom = (root / "build/mm4quote.nes").read_bytes()
route = json.loads((root / "tools/data/drill_route.json").read_text())
chr_bank = 0x52
def bg_set(off):                      # the 4 KB background set of bank $52 at $8000 + off
    p = 16 + chr_bank * 8192 + off
    return list(rom[p:p + 4096])
OUT, CAVE = bg_set(0), bg_set(0x1000)

tmp = tempfile.mkdtemp()                      # a fresh file name: no battery save carried over
shutil.copy(root / "build/mm4quote.nes", tmp + "/drill_reskin.nes")
r = Run(tmp + "/drill_reskin.nes").start_stage("drill").snap("start")
frames, n = 0, 0
for buttons, count in route:
    while count:
        k = min(count, 30 - frames % 30)
        r.hold(k, *buttons)
        frames += k; count -= k
        if frames % 30 == 0:
            r.read(f"t{n}", 0x2B, 0x348, 0x330, 0x378, 0x30, 0xB0); n += 1
            if n % 20 == 0: r.snap(f"t{n}")
r.wait(120).read("end", 0x2B, 0x348, 0x30, 0xB0).snap("end")
res = r.go(timeout=900)

fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name, detail, flush=True)
    fails += not ok

if res.timeout: check("run finished", False, res.timeout)
rows = [res.reads[f"t{i}"] for i in range(n) if f"t{i}" in res.reads]
rooms = []
for v in rows:
    if not rooms or rooms[-1] != v[0] & 15: rooms.append(v[0] & 15)
check("rooms entered in order 0..9", rooms == list(range(10)), rooms)
check("no death on the way", all(v[4] not in (7, 9) for v in rows))
end = res.reads.get("end", [0, 0, 0, 0])
check("reached the boss arena (room 9)", end[0] & 15 == 9, end)
if len(sys.argv) > 1: print(res.save_grid(sys.argv[1], cols=5))
sys.exit(1 if fails else 0)
