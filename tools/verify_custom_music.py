"""Mesen: the songs with a sample part (MMZ3 boss theme, Straight Ahead, Last Cave, Mad Forest's kick) as the game plays them.
Every APU write is logged while Mega Man stands in the stage or fights the boss (HP held full), and must be what MM4's
driver plays for the track on the 6502 interpreter (tools/test_custom_music.py checks that against the source MIDIs):
the sample channel's notes (rate, address, length) in order and on time, each from its resting level, and the triangle.
    python3 -I tools/verify_custom_music.py [ahead cave hell mmz3 madf]"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import dmc_bass
from mesen import Run
from apu_render import run_driver

ROM = "build/mm4quote.nes"
CASES = {   # name: (track, stage, how to get there, $60B3, frames there, sample notes at least)
    "ahead": (0x08, 8, lambda r: r.start_stage("bright", stage=8), 4, 1000, 60),
    "cave": (0x09, 12, lambda r: r.start_stage("bright", stage=12), 5, 1000, 30),
    "hell": (0x16, 15, lambda r: r.start_stage("bright", stage=15), 8, 1000, 30),
    "mmz3": (0x11, 3, lambda r: r.goto_boss("pharaoh"), 6, 700, 20),
    "madf": (0x05, 6, lambda r: r.start_stage("dive"), 7, 1000, 25)}
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail != "" else ""), flush=True)
    fails += not ok

def samples(w):
    """[(frame, rate, address, length, level)] of each started sample, from writes (frame, register, value). (After a sound
    effect the driver writes $4015 with the sample's bit still on: that restarts nothing.)"""
    r = {}; out = []; on = True
    for f, a, v in w:
        r[a] = v
        if a != 0x4015: continue
        was, on = on, v & 16
        if on and not was: out.append((f, r.get(0x4010), r.get(0x4012), r.get(0x4013), r.get(0x4011)))
    return out
def triangle(w):
    r = {}; out = []
    for f, a, v in w:
        if a in (0x400A, 0x400B):
            r[a] = v; p = r.get(0x400A, 0) | (r.get(0x400B, 0) & 7) << 8
            if not out or out[-1] != p: out.append(p)
    return out
def find(got, want): return [i for i in range(len(want) - len(got) + 1) if want[i:i + len(got)] == got]

for case in sys.argv[1:] or CASES:
    track, stage, there, song, stand, least = CASES[case]
    r = there(Run(fresh_save=True).log_writes(0x4000, 0x4017))
    for _ in range(stand // 50): r.wait(50).write(0xB0, 0x9C)
    z = r.read("mode", 0x60B3, 0x22).go(timeout=300)
    if z.timeout: check(f"{case}: reached", False, z.timeout); continue
    check(f"{case}: the song is read from its bank", z.reads["mode"] == [song, stage], z.reads["mode"])
    last = max(f for f, _, _ in z.writes); w = [x for x in z.writes if x[0] > last - stand + 60]
    ref = [(i, a, v) for i, fr in enumerate(run_driver(track, 7000, ROM, stage=stage)) for _, a, v in fr]
    got, want = samples(w), samples(ref)
    drift = {i: max(d) - min(d) for i in find([x[1:4] for x in got], [x[1:4] for x in want]) for d in [[a[0] - b[0] for a, b in zip(got, want[i:])]]}
    at = min(drift, key=drift.get, default=None)
    check(f"{case}: Mesen's sample notes are the driver's, in order", len(got) >= least and at is not None, f"{len(got)} notes, from note {at}")
    check(f"{case}: every sample starts from level {dmc_bass.LEVEL}", got and all(x[4] == dmc_bass.LEVEL for x in got), sorted({x[4] for x in got}))
    if at is not None: check(f"{case}: on time (no frames lost to lag)", drift[at] <= 2, f"drift {drift[at]} frames over {got[-1][0] - got[0][0]}")
    if case in ("ahead", "cave"):               # (sound effects use the triangle in the fight; Mad Forest: tools/verify_mad_forest_music.py)
        t = triangle(w); check(f"{case}: the triangle's notes are the driver's, in order", len(t) >= 20 and find(t, triangle(ref)), f"{len(t)} changes")
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
