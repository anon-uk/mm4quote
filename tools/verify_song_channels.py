"""Mesen: On to Grasstown (Toad's stage) and Eyes of Flame (track $11 in a fortress stage) sound there exactly as on the 6502
interpreter, where test_music.py and test_grasstown_music.py check every note: pulse 1, pulse 2, triangle and the bass
on the fifth channel, frame by frame. Mega Man stands still with full HP; sound effects may borrow a channel for a moment.
    python3 -I tools/verify_song_channels.py [grasstown] [eyes]      (Mesen, ~1 min each)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import heard
from mesen import Run

ROM = "build/mm4quote.nes"; fails = 0
def check(name, ok, info=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info != "" else ""), flush=True); fails += not ok

def states(writes):
    """registers at the end of each frame"""
    r = [0] * 24; out = []; i = 0
    for f in range(writes[0][0], writes[-1][0] + 1):
        while i < len(writes) and writes[i][0] <= f: r[writes[i][1] - 0x4000] = writes[i][2]; i += 1
        out.append(list(r))
    return out

def voice(r, q):
    """what channel q sounds: (period, volume), the triangle's period, or the bass sample and its rate"""
    if q == 3: return (r[0x12], r[0x10] & 15) if r[0x15] & 16 else None
    p = r[4 * q + 2] | (r[4 * q + 3] & 7) << 8
    if q == 2: return p if r[8] & 127 else None
    return (p, r[4 * q] & 15) if r[4 * q] & 15 else None

def compare(name, got, ref, seconds):
    """each second of the reference is looked for near where the one before was found (a slow frame may delay the song)"""
    W = 60; n = seconds; ok = [0] * 4; sound = [0] * 4; at = None; late = []
    for w in range(1, n):
        a = ref[w * W:w * W + W]; best = None
        for o in range(0, len(got) - (n + 2) * W) if at is None else range(at - 2, at + 7):
            g = got[o + w * W:o + w * W + W]
            if len(g) < W: continue
            s = sum(voice(x, 0) == voice(y, 0) for x, y in zip(a, g)) + sum(voice(x, 2) == voice(y, 2) for x, y in zip(a, g)) + sum(voice(x, 3) == voice(y, 3) for x, y in zip(a, g))
            if best is None or s > best[0]: best = (s, o)
        if best is None: break
        if at is not None and best[1] != at: late.append((w, best[1] - at))
        at = best[1]
        for x, y in zip(a, got[at + w * W:at + w * W + W]):
            for q in range(4):
                if voice(x, q): sound[q] += 1; ok[q] += voice(x, q) == voice(y, q)
    pc = [100 * a / max(1, b) for a, b in zip(ok, sound)]
    for q, ch in enumerate(("pulse 1", "pulse 2", "triangle", "bass on the fifth channel")):
        check(f"{name}: {ch} as on the interpreter", pc[q] > (85 if q == 1 else 93) and sound[q] > 60, f"{pc[q]:.1f}% of {sound[q]} sounding frames")
    print("  slow frames:", late[:8])

def song(name, track, stage, seconds, sram=None):
    r = Run(fresh_save=True).log_writes(0x4000, 0x4017)
    if stage < 8: r.start_stage("toad")
    else:
        r.start_stage("toad", stage=stage)
        for x in range(8): r.write(0xDC + x, track)
    for _ in range(seconds * 60 // 60 + 3): r.wait(60).write(0xB0, 0x9C)
    r.read("bass", 0x60EA, 0x60EB, 0x22); z = r.go(timeout=300)
    if z.timeout: check(f"{name}: stage reached", False, z.timeout); return
    b = z.reads["bass"]; check(f"{name}: the bass player has this song's header", b[2] == stage and b[0] | b[1] << 8 == {1: 0x9073, 0x11: 0xBB85}[track], [hex(x) for x in b])
    got = states([w for w in z.writes if w[1] < 0x4018]); keep = (seconds + 14) * 60
    compare(name, got[-keep:], heard.frames(ROM, track, seconds * 60 + 60, stage, sram)[1], seconds)

want = sys.argv[1:] or ["grasstown", "eyes"]
if "grasstown" in want: song("On to Grasstown", 1, 1, 80)
if "eyes" in want: song("Eyes of Flame", 0x11, 8, 55, bytes(0x100) + open(ROM, "rb").read()[16 + 0x42 * 8192:][:0x1F00])
print("all passed" if not fails else f"{fails} FAILED"); sys.exit(bool(fails))
