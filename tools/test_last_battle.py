"""Last Battle on the built ROM, through MM4's own driver on the 6502 interpreter: the fight's track asks for it on stage
15 only, every note of CSE2's LastBtl3.org is played, through the intro and two passes of the loop, the drums and the bass
are there, and every other track writes what it wrote before (--baseline <rom built without this song>).
    python3 -I tools/test_last_battle.py [--baseline old.nes]"""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
import cpu6502, dmc_bass, last_battle as L
from mmz3_boss import per

ROM = "build/mm4quote.nes"
TRACK, STAGE = 0x45, 15
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True)
    fails += not ok

def player(rom, track, stage):
    os.environ["ROM"] = rom
    import importlib; importlib.reload(cpu6502)
    c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = stage; c.a = track; c.call(0x8003, limit=5000000)
    return c

def frames(c, n):
    out = []
    for _ in range(n):
        c.apu.clear(); c.call(0x8000, limit=2000000); out.append([w[1:] for w in c.apu])
    return out

org, blob, starts = L.build()
data = Path(ROM).read_bytes()[16:]
got = bytearray(len(blob))
for bank, a, at, n in L.place(len(blob)): got[at:at + n] = data[bank * 8192 + (a & 0x1FFF):][:n]
check("the song's pieces in the ROM are the generator's", bytes(got) == blob, f"{len(blob)} bytes")
line = dmc_bass.stream(L.bass(org), L.END * L.STEP, org["loop"][0] * L.STEP, L.BASS_AT[1])
check("the bass stream is in its bank", data[L.BASS_AT[0] * 8192 + (L.BASS_AT[1] & 0x1FFF):][:len(line)] == line, f"{len(line)} bytes")

c = player(ROM, TRACK, STAGE)
check("stage 15's boss track selects it", c.rd(0x60B3) == 12 and c.rd(0x60EA) | c.rd(0x60EB) << 8 == L.HEADER)
for track, stage, want in ((0x45, 14, 0), (0x11, 15, 0), (0x16, 15, 8), (0x11, 3, 6)):
    check(f"track ${track:02X} on stage {stage} keeps its own song", player(ROM, track, stage).rd(0x60B3) == want)

ls, le = org["loop"]; tempo = L.tempo(org); fstep = L.STEP * 256 / tempo
check("tempo within one percent of the source", abs(fstep - org["wait"] * 60.0988 / 1000) < .01 * fstep, f"{fstep:.3f} frames a sixteenth")
total = round((le + 2 * (le - ls)) * fstep)
c = player(ROM, TRACK, STAGE)
regs = [0] * 0x18; states, writes = [], []
for w in frames(c, total):
    for a, v in w: regs[a - 0x4000] = v
    states.append(list(regs)); writes.append(w)

def sounding(f, ch):
    r = states[f]
    if ch == 2: return (r[0xA] | (r[0xB] & 7) << 8), r[8] & 0x7F
    return (r[2 + 4 * ch] | (r[3 + 4 * ch] & 7) << 8), r[4 * ch] & 15

N = L.parts(org)
def steps(a):
    """the source's notes from sixteenth a to the loop's end, for one pass"""
    return [(s, l, k, i) for i in (2, 3, 4) for s, l, k, v in N[i] if s >= a]
for label, offset, a in (("first pass", 0, 0), ("second pass", le - ls, ls), ("third pass", 2 * (le - ls), ls)):
    missing = []; count = 0; lags = []
    for s, l, k, idx in steps(a):
        ch = L.plan(s // 16).index(idx)
        sounding_key = k + 12 if ch == 2 and k < 48 else k
        want = per(sounding_key + 12 * (ch == 2)) - 1
        first = int((s + offset) * fstep); last = min(total, int((s + l + offset) * fstep) + 3)
        count += 1
        at = next((f for f in range(first, last) for p, v in (sounding(f, ch),) if p and v and abs(1200 * math.log2((p + 1) / (want + 1))) < 35), None)
        if at is None: missing.append((s, l, k, idx, ch))
        else: lags.append(at - first)
    check(f"{label}: every note of the three melodic parts is played", not missing, f"{count - len(missing)}/{count} {missing[:6]}")
    late = sum(x > 5 for x in lags)
    check(f"{label}: the notes start on time", late <= .02 * len(lags), f"{late} of {len(lags)} more than 5 frames late, worst {max(lags)}")

noise = [f for f, w in enumerate(writes) if any(a == 0x400F for a, v in w)]
hits = sorted({s for i in (8, 9, 10) for s, l, k, v in N[i] if s >= 0})
heard = sum(any(int(s * fstep) - 1 <= f <= int(s * fstep) + 4 for f in noise) for s in hits)
check("the drum steps strike the noise channel", heard >= .99 * len(hits), f"{heard}/{len(hits)}")
starts_ = [(f, v) for f, w in enumerate(writes) for a, v in w if a == 0x4012]
bass = L.bass(org)
for label, offset, a in (("first pass", 0, 0), ("second pass", L.END - ls, ls)):
    want = [(t // L.STEP + offset, t, k) for t, n, k in bass if t >= a * L.STEP]
    first = offset * fstep + (a * fstep); got_ = [(f, v) for f, v in starts_ if a * fstep + offset * fstep - 2 <= f < (L.END + offset) * fstep - 2]
    ok = len(got_) == len(want) and all(abs(f - (t / L.STEP + offset) * fstep) < 5 for (f, v), (_, t, k) in zip(got_, want))
    check(f"{label}: every bass note, on time", ok, f"{len(got_)}/{len(want)}")

if "--baseline" in sys.argv:
    old = sys.argv[sys.argv.index("--baseline") + 1]
    cases = [(t, s) for t, s in ((0, 0), (1, 1), (3, 2), (5, 6), (8, 8), (9, 12), (0x16, 14), (0x16, 15), (0x11, 3), (0x11, 8), (0x45, 14))] + [(t, 0) for t in range(0x47) if t not in (0, 1, 3, 5, 8, 9, 0x11, 0x16, 0x45)]
    bad = []
    for t, s in cases:
        try: a = frames(player(old, t, s), 600)
        except Exception: continue
        if frames(player(ROM, t, s), 600) != a: bad.append((hex(t), s))
    check(f"{len(cases)} other tracks write what they wrote before", not bad, str(bad))
print("all passed" if not fails else f"{fails} FAILED", flush=True)
sys.exit(bool(fails))
