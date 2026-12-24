"""Mesen: The Way Back Home is the ending theme. The train ride with the staff's names starts it, and it
goes on without a break to the fade at the end of the credits, as the driver alone plays it on the 6502 interpreter.
    python3 -I tools/verify_way_back_home.py      (needs build/mm4quote.nes)
The ending is entered by the player state the last boss's scene sets ($30 = $13)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import cpu6502, way_back_home as W
from mesen import Run
from verify_last_battle import compare, state

ROM = "build/mm4quote.nes"; bad = 0
def check(what, ok, detail=""):
    global bad
    print("PASS" if ok else "FAIL", what, detail); bad += not ok

def reference(n):
    c = cpu6502.CPU(banks=(0x1E, 0x1F), rom=Path(ROM).read_bytes()[16:]); c.a = W.TRACK; c.call(0x8003, limit=5000000)
    out = []; regs = {}
    for _ in range(n):
        c.apu.clear(); c.call(0x8000, limit=2000000)
        for _, a, v in c.apu: regs[a] = v
        out.append(state(regs))
    return out

r = Run(ROM, fresh_save=True).start_stage("pharaoh").wait(30)
r.log_writes(0xCF, 0xCF).log_writes(0xDC, 0xE3).log_writes(0x4000, 0x4017).write(0x133, 1).write(0x134, 0).write(0x30, 0x13)
for i in range(N := 34): r.wait(600).read(f"s{i:02}", 0x22, 0x60B3, 0x60EA, 0x60EB, 0x30).snap(f"{i}")
res = r.go(timeout=240); assert not res.timeout and len(res.shots) == N, (res.timeout, len(res.shots))      # takes 90-115 s
res.save_grid("build/shots/way_back_home.png", 8)
import numpy as np
from nes_palette import MESEN
last = [np.array(res.shots[i][1]) for i in range(N - 3, N)]
back = [float((s == np.array(MESEN)[0x0F]).all(2)[:90].mean()) for s in last]           # above PRESENTED BY; below: verify_ai_thanks
check("the scene after the roll is stars on black, above the text", min(back) > .97, [round(b, 3) for b in back])
asked = [(f, v) for f, a, v in res.writes if 0xDC <= a <= 0xE3 and v in (0x0B, 0x13, 0xF6, 0xF0)]
starts = [f for f, v in asked if v == W.TRACK]
check("the ending asks for the song once, never for MM4's $0B", len(starts) == 1 and not any(v == 0x0B for _, v in asked), asked)
stop = [f for f, v in asked if v in (0xF6, 0xF0) and f > starts[0]]
check("nothing fades or stops it before the end of the credits", len(stop) == 2 and stop[1] > stop[0] > starts[0] + 9000, [f - starts[0] for f in stop])
n = stop[0] - starts[0]
shares, used, *_ = compare(res, starts[0], stop[0], reference(n + 40))
check(f"{n / 60.1:.0f} s without a break as the driver plays it, each channel", min(shares) >= .97, [round(x, 3) for x in shares])
sys.exit(bad > 0)
