"""The data centre's theme, the stage select's and the boss introduction's on the built ROM, through MM4's own driver on the 6502
interpreter: the pieces and bass streams are in place, every channel plays the events tools/datacenter_music.py and
tools/mmu_music.py wrote (first pass, and the loop again), the jingle ends, and every other track writes what it wrote before.
    python3 -I tools/test_mmu_music.py [--baseline rom_without_these_songs.nes [part/of]]"""
import contextlib, io, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import cpu6502, dmc_bass, mmu_music as Q, voices
ROM = "build/mm4quote.nes"; fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail != "" else ""), flush=True); fails += not ok
def player(rom, track, stage):
    c = cpu6502.CPU((0x1E, 0x1F), open(rom, "rb").read()[16:]); c.ram[0x22] = stage; c.a = track; c.call(0x8003, limit=5000000); return c
def frames(c, n):
    out = []
    for _ in range(n): c.apu.clear(); c.call(0x8000, limit=2000000); out.append([w[1:] for w in c.apu])
    return out
def songs():
    seen = []; old = voices.encode
    def spy(label, parts, *a, **k): seen.append((parts, a[3], a[4])); return old(label, parts, *a, **k)      # tempo, intro
    voices.encode = spy
    with contextlib.redirect_stdout(io.StringIO()): S = Q.songs()
    voices.encode = old; return [(s, *p) for s, p in zip(S, seen)]
def music():
    data = open(ROM, "rb").read()[16:]; T = songs(); line = b"".join(s[2] for s, *_ in T); got = b""
    for bank, a, at, n in Q.place(len(line)): got += data[bank * 8192 + (a & 0x1FFF):][:n]
    check("the pieces in the ROM are the generator's", got == line, len(line))
    for i, (s, parts, tempo, _) in enumerate(T):
        name, track, _, starts, bass, end, loop = s; f = 256 / tempo; loops = name != "START"; total = int((end + (end - loop) * .5 if loops else end) * f) + 40
        c = player(ROM, track, 4); check(f"{name}: its track selects it", (c.rd(0x60B3), c.rd(0x60EA) | c.rd(0x60EB) << 8) == (13, Q.HEADERS + 9 * i))
        regs = [0] * 0x18; state = []; log = frames(c, total)
        for w in log:
            for a, v in w: regs[a - 0x4000] = v
            state.append(list(regs))
        for ch, lo in (("p1", 2), ("p2", 6), ("tri", 10)):
            miss = []; n = 0
            for p in range(2 if loops else 1):
                for t, l, k, st in parts[ch]:
                    t += p * (end - loop)
                    if p and t < end or t * f >= total - 30 or l < 6 or k in (None, 28): continue      # (28: the far end of a slide)
                    n += 1; want = voices.per(k + 12 * (ch == "tri")) - 1
                    if not any(abs((state[q][lo] | (state[q][lo + 1] & 7) << 8) - want) <= .02 * want + 1 and state[q][lo - 2] & (15 if lo < 10 else 127) for q in range(int(t * f), min(total, int((t + l) * f) + 4))): miss.append((t // Q.STEP, k, st))
            check(f"{name} {ch}: its notes sound, in time", len(miss) <= .03 * n and n > 5, f"{n - len(miss)} of {n} {miss[:5]}")
        noise = {q for q, w in enumerate(log) if any(a == 0x400F for a, v in w)}; hit = sorted({t for t, l, k, st in parts["noise"] if k is not None and l >= 3 and t * f < total - 30}); ok = sum(any(int(t * f) - 1 <= q <= int(t * f) + 4 for q in noise) for t in hit)
        check(f"{name}: the drums", ok >= .97 * len(hit), f"{ok} of {len(hit)}")
        kick = [q for q, w in enumerate(log) if any(a == 0x4012 for a, v in w)]; want = [t * f for t, _, _ in bass if t * f < total - 30]
        check(f"{name}: the bass drum samples", all(any(abs(q - t) < 5 for q in kick) for t in want), f"{len(kick)} heard, {len(want)} in the first pass")
        if not loops: check("START ends by itself", not any(state[-1][x] & 15 for x in (0, 4)) and not log[-1])
def baseline(old, part, of):
    cases = [(t, s) for t, s in ((0, 0), (1, 1), (3, 2), (5, 6), (8, 8), (9, 12), (0x16, 14), (0x16, 15), (0x11, 3), (0x11, 8), (0x45, 14), (0x45, 15), (0x44, 0), (0x13, 0))]
    cases += [(t, 0) for t in range(0x47) if t not in (0, 1, 2, 3, 5, 8, 9, 0x0F, 0x10, 0x11, 0x13, 0x16, 0x44, 0x45)]; cases = cases[part::of]; bad = []
    for t, s in cases:
        try: a = frames(player(old, t, s), 500)
        except Exception: continue
        if frames(player(ROM, t, s), 500) != a: bad.append((hex(t), s))
    check(f"{len(cases)} other tracks write what they wrote before", not bad, str(bad))
if "--baseline" in sys.argv:
    i = sys.argv.index("--baseline"); part, of = map(int, (sys.argv + ["0/1"])[i + 2].split("/")) if len(sys.argv) > i + 2 else (0, 1); baseline(sys.argv[i + 1], part, of)
else: music()
print("all passed" if not fails else f"{fails} FAILED"); sys.exit(bool(fails))
