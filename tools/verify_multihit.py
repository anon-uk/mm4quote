# Mesen verification of Cave Story bullet life (Quote_ShotHit): a Polar Star shot
# given 3 hits ($0450,y) keeps flying after it first hits the boss, and one left at
# MM4's default (0) vanishes on the hit.   python3 -I tools/verify_multihit.py
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def run(life, frames=600):
    """Fire every 40 frames; returns per frame (boss HP, shot types in slots 1-3)."""
    r = Run().goto_boss("pharaoh").write(0x6005, 2).write(0x6030, 2)
    for f in range(frames):
        r.write(0xB0, 0x9C).write(0x6005, 2)
        if f % 40 == 1:
            for s in (1, 2, 3):
                r.write(0x450 + s, life)
        r.hold(1, "b") if f % 40 == 0 else r.wait(1)
        r.read(f"f{f}", 0xBF, 0x301, 0x302, 0x303, 0x451, 0x452, 0x453)
    res = r.go()
    return [res.reads[f"f{f}"] for f in range(frames)], res.timeout

for life, survives in ((3, True), (0, False)):
    rows, err = run(life)
    hits = [i for i in range(1, len(rows)) if rows[i][0] < rows[i - 1][0]]
    if err or not hits:
        check(f"life {life}: boss gets hit", False, err or "no hit"); continue
    t = hits[0]
    shots = lambda i: sum(1 for v in rows[i][1:4] if v)
    check(f"life {life}: shot {'flies on after' if survives else 'vanishes on'} its first hit",
          (shots(t) >= 1) == survives, f"shots {shots(t - 1)} -> {shots(t)}, lives {rows[t][4:]}")
    if survives:
        drop = rows[t - 1][0] - rows[t][0]
        check("life 3: still one hit's damage through the boss's invulnerability", drop == 4, drop)

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
