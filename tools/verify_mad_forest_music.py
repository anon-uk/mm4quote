"""Mesen: the Castlevania stage (stage 6) plays Mad Forest (tools/mad_forest_music.py).
Mega Man enters the stage and stands ~48 s (HP held full); every APU write is logged. Checks:
1. the song reader is in Mad Forest mode ($60B3 = 7);
2. the triangle and pulse 1 notes Mesen plays are, in order, the ones MM4's driver
   plays for track $05 on the 6502 interpreter (tools/test_mad_forest_music.py checks
   those against CV3's own bytecode), and the song runs past its 2688-frame loop.
    python3 -I tools/verify_mad_forest_music.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run
from apu_render import run_driver

fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {info}" if info != "" else ""))
    if not ok: fails.append(name)

def periods(writes, lo_reg):
    """note changes on one channel: [(frame, period)] from its period low/high writes"""
    reg = {}; out = []
    for f, a, v in writes:
        if a in (lo_reg, lo_reg + 1):
            reg[a] = v
            p = reg.get(lo_reg, 0) | (reg.get(lo_reg + 1, 0) & 7) << 8
            if not out or out[-1][1] != p: out.append((f, p))
    return out

def changes(seq):
    out = []
    for f, p in seq:
        if not out or out[-1] != p: out.append(p)
    return out

STAND = 2900                                   # past the loop point (2688 frames)
r = Run(fresh_save=True).log_writes(0x4000, 0x4017).start_stage("dive")
for _ in range(STAND // 100): r.wait(100).write(0xB0, 0x9C)
r.read("mode", 0x60B3, 0x22)
z = r.go(timeout=400)
if z.timeout: sys.exit(f"timed out: {z.timeout}")
mode = z.reads.get("mode")
check("stage 6, song reader in Mad Forest mode ($60B3 = 7)", mode and mode[0] == 7 and mode[1] == 6, mode)
last = max(f for f, _, _ in z.writes)
song = [w for w in z.writes if w[0] > last - STAND + 60]          # while Mega Man stands in the stage

ref = [[(i, a, v) for _, a, v in w] for i, w in enumerate(run_driver(0x05, 2 * 2700, "build/mm4quote.nes", stage=6))]
ref = [x for w in ref for x in w]
for name, reg in (("triangle", 0x400A), ("pulse 1", 0x4002)):
    got, want = changes(periods(song, reg)), changes(periods(ref, reg))
    n = min(len(got), 200)
    seg = got[-n:]
    at = next((i for i in range(len(want) - n + 1) if want[i:i + n] == seg), None)
    check(f"{name}: Mesen's last {n} notes are the driver's track $05 notes in order", n >= 60 and at is not None,
          f"{len(got)} notes, found at {at}")
check("the song plays past its loop point (2688 frames)", STAND > 2700 and len(changes(periods(song, 0x400A))) > 150,
      len(changes(periods(song, 0x400A))))
print("FAIL" if fails else "PASS", f"({len(fails)} failed)" if fails else "")
sys.exit(1 if fails else 0)
