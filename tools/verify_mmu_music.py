"""Mesen: the stage select, the AI agents' introduction and the data centre play their own songs (tools/mmu_music.py), by controller
from the title: each song's triangle and pulse notes are the driver's (tools/test_mmu_music.py checks those against the scores), in
order and in time; the theme past its loop, then through a pause and with the buster firing. About a minute.
    python3 -I tools/verify_mmu_music.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import cpu6502, mmu_music as Q
from mesen import Run
fails = 0
def check(name, ok, info=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f": {info}" if info != "" else ""), flush=True); fails += not ok
def changes(writes, lo):
    """[(frame, period)] of one channel, whenever a frame ends with another period"""
    reg = {}; out = []; now = None
    def end():
        p = reg.get(lo, 0) | (reg.get(lo + 1, 0) & 7) << 8
        if not out or out[-1][1] != p: out.append((now, p))
    for f, a, v in writes:
        if now is not None and f != now: end()
        now = f
        if a in (lo, lo + 1): reg[a] = v
    if now is not None: end()
    return out
def driver(track, n):
    c = cpu6502.CPU((0x1E, 0x1F), open("build/mm4quote.nes", "rb").read()[16:]); c.ram[0x22] = 4; c.a = track; c.call(0x8003, limit=5000000); out = []
    for f in range(n): c.apu.clear(); c.call(0x8000, limit=2000000); out += [(f, a, v) for _, a, v in c.apu]
    return out
r = Run(fresh_save=True).log_writes(0x4000, 0x4017).log_writes(0x60EA, 0x60EB).wait(60 * 14).tap("start", after=90).tap("start", after=1500).read("select", 0x60B3)
r.tap("up").tap("left").tap("start", after=200).read("intro", 0x60B3, 0x22).until(0x30, 0x0A, what="teleport").until(0x30, 0, what="landing").wait(300).read("stage", 0x60B3, 0x22, 0x60E9)
for _ in range(48): r.write(0xB0, 0x9C).wait(100)
r.read("looped", 0x60B3, 0x60E9).tap("start", after=120).tap("start", after=150)
for _ in range(20): r.write(0xB0, 0x9C).hold(3, "b").wait(27)
z = r.read("end", 0x60B3, 0x60E9, 0x30).go(timeout=110)
if z.timeout: sys.exit(f"timed out: {z.timeout}")
R = z.reads; check("the song reader is on these songs", R["select"] == [13] and R["intro"] == [13, 4] and R["stage"] == [13, 4, 1] and R["looped"] == [13, 1] and R["end"] == [13, 1, 0], R)
start = [(f, v) for f, a, v in z.writes if a == 0x60EA]; apu = [w for w in z.writes if w[1] < 0x5000]; last = apu[-1][0]
print("songs set up at", [(f, hex(v)) for f, v in start])
for i, (name, track, n) in enumerate((("stage theme", 0x02, 4900), ("stage select", 0x10, 1450), ("introduction", 0x0F, 440))):
    at = [f for f, v in start if v == (Q.HEADERS + 9 * i & 255)]
    if not at: check(f"{name}: starts", False); continue
    nxt = min([f for f, _ in start if f > at[-1]] + [last]); n = min(n, nxt - at[-1] - 5); seg = [w for w in apu if at[-1] <= w[0] < at[-1] + n]; ref = driver(track, n)
    for ch, lo in (("triangle", 0x400A), ("pulse 1", 0x4002), ("pulse 2", 0x4006)):
        a, b = changes(ref, lo), changes(seg, lo); b = [(f - at[-1], p) for f, p in b]; j = 0; lag = []
        for f, p in a:                                  # in order; a sound effect may hide a few
            k = next((k for k in range(j, len(b)) if b[k][1] == p and abs(b[k][0] - f) <= 12), None)
            if k is not None: lag.append(b[k][0] - f); j = k + 1
        ok = len(lag) >= (.9 if n > 1000 else .8) * len(a); check(f"{name}, {ch}: the driver's notes, in time", ok and max(lag) - min(lag) <= 6, f"{len(lag)} of {len(a)} in {n} frames, {min(lag, default=0)} to {max(lag, default=0)} frames apart")
print("PASS" if not fails else f"{fails} FAILED"); sys.exit(bool(fails))
