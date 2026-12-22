"""Register songs on the interpreter: what the ROM writes to the sound chip is the song's stream, frame by frame, over the
intro and two passes of the loop. python3 -I tools/test_register_song.py; with STRIKE_NSF set, also against the NSF itself:
the lead (outside the bars it lends to the pad), arpeggio and drums must be the original's registers."""
import os, sys
sys.path.insert(0, "tools")
import register_song as R, strike_nsf as S, dmc_bass
ROM = os.environ.get("ROM", "build/mm4quote.nes"); rom = open(ROM, "rb").read()[16:]; bad = 0
def check(ok, what):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", what, flush=True)
row = rom[0x1E * 8192:][:16384]; i = row.find(bytes((S.HEADER & 255, S.HEADER >> 8)), 0x1080); at = {n: row[i + 2 + 3 * k:i + 5 + 3 * k] for k, n in enumerate(R.NAMES)}
N = S.END + (S.LOOP if '--quick' not in sys.argv else 300); W = dict(p1=3, p2=3, tri=3, noise=2, bass=1)
want = {n: R.decode(rom[b * 8192:(b + 1) * 8192], 0xA000, N, W[n], start=lo | hi << 8) for n, (b, lo, hi) in at.items()}
import cpu6502
c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = 2; c.a = 3; c.call(0x8003, limit=5000000); r = [0] * 24; got = []; most = tot = 0; bassat = []
for g in range(N):
    n = len(c.apu); s0 = c.steps; c.call(0x8000, limit=2000000); most = max(most, c.steps - s0); tot += c.steps - s0
    for _, a, v in c.apu[n:]: r[a - 0x4000] = v
    got.append(list(r)); bassat.append((r[0x15] >> 4 & 1, r[0x10] & 15, r[0x12], r[0x13]))
IX = dict(p1=(0, 2, 3), p2=(4, 6, 7), noise=(12, 14))
for n, ix in IX.items():
    d = [g for g in range(N) if tuple(got[g][i] for i in ix) != want[n][g]]; check(not d, f"{n}: {N} frames as in the stream" + (f"; first difference {d[0]}: {[got[d[0]][i] for i in ix]} for {want[n][d[0]]}" if d else ""))
d = [g for g in range(N) if (got[g][8], got[g][10], got[g][11] & 7) != want["tri"][g]]; check(not d, f"triangle: {N} frames as in the stream" + (f"; first {d[0]}" if d else ""))
d = [g for g in range(N) if bassat[g][0] != (want["bass"][g][0] > 0)]; check(not d, "bass sounds exactly where it should" + (f"; first {d[0]}" if d else ""))
print(f"     instructions a frame: mean {tot / N:.0f}, most {most}")
def regs(k):
    n = len(c.apu); c.call(0x8000, limit=2000000)
    for _, a, v in c.apu[n:]: r[a - 0x4000] = v
    return list(r)
def cmd(a, y=0):
    n = len(c.apu); c.a, c.y = a, y; c.call(0x8003, limit=5000000)
    for _, a, v in c.apu[n:]: r[a - 0x4000] = v
def quiet(x): return x[8] in (0, 0x80) and not (x[0] & 15 or x[4] & 15 or x[12] & 15 or x[0x15] & 16)
f = N
def follow(k, what):
    """k more frames of the stream, from where it stood"""
    global f; ok = True
    for _ in range(k):
        x = regs(0); g = f if f < N else S.START + (f - S.START) % S.LOOP; f += 1
        ok &= (x[0], x[2], x[3]) == want["p1"][g] and (x[4], x[6], x[7]) == want["p2"][g] and (x[8], x[10], x[11] & 7) == want["tri"][g] and (x[12], x[14]) == want["noise"][g] and (x[0x15] >> 4 & 1) == (want["bass"][g][0] > 0)
    check(ok, what)
cmd(0xF3); q = [regs(0) for _ in range(60)]; check(all(quiet(x) for x in q), "pause: silent, the bass too"); cmd(0xF4); follow(300, "unpause: goes on where it stopped, every channel written again")
cmd(0xF6, 0x40); lv = [regs(0) for _ in range(260)]; v = [max(x[0] & 15 for x in lv[i:i + 20]) for i in range(0, 260, 20)]
check(all(b <= a + 1 for a, b in zip(v, v[1:])) and v[-1] == 0 and quiet(lv[-1]), f"fade out: pulse 1's volume {v}, silent at the end")
cmd(0xF6, 0); f += 260; follow(200, "volume back: the song as in the stream")
cmd(0xF1); follow(10, "sound effects stopped: the song goes on"); cmd(0xF2); q = [regs(0) for _ in range(30)]; check(all(quiet(x) for x in q), "stop: silent")
cmd(3); f = 0; follow(700, "started again: from the top"); cmd(0x11); c.ram[0x22] = 2; q = [regs(0) for _ in range(300)]; check(c.sram[0x1000] == 0 and any(x[0x15] & 16 for x in q) and any(x[0] & 15 for x in q), "the boss's song after it: the driver plays, with its own bass")
cmd(3); f = 0; follow(300, "and back")
cmd(0xF5, 0x40); lv = [regs(0)[0] & 15 for _ in range(120)]; full = [want["p1"][f + i][0] & 15 for i in range(120)]; f += 120
check(all(a <= b for a, b in zip(lv, full)) and sum(lv[:15]) < sum(full[:15]) / 2 and lv[-40:] == full[-40:], f"fade in: from {sum(lv[:15])} of {sum(full[:15])} in the first 15 frames to the song's own volume")
follow(100, "and the song as in the stream after it")
if os.environ.get("STRIKE_NSF"):
    ch = S.arrange(*S.load(os.environ["STRIKE_NSF"])); E = S.END; fr, st = S.load(os.environ["STRIKE_NSF"]); q = [0] * 24; src = []
    for apu, _ in fr[:E]:
        for a, v in apu: q[a - 0x4000] = v
        src.append(list(q))
    def same(vol, lo, hi, g): x, y = src[g], got[g]; return x[vol] & 15 == y[vol] & 15 and (not x[vol] & 15 or (x[vol] >> 6, x[lo], x[hi] & 7) == (y[vol] >> 6, y[lo], y[hi] & 7))
    a = sum(same(0, 2, 3, g) for g in range(E)); b = sum(same(0, 2, 3, g) for g in range(E) if src[g][0] & 15 > 2); n = sum(src[g][0] & 15 > 2 for g in range(E))
    check(b == n, f"lead: {b} of the {n} frames in which it is heard are the NSF's own (all frames: {a} of {E})")
    a = sum(same(4, 6, 7, g) for g in range(E)); check(a == E, f"arpeggio: {a} of {E} frames are the NSF's own")
    a = sum((src[g][12] & 15, src[g][14] if src[g][12] & 15 else 0) == (got[g][12] & 15, got[g][14] if src[g][12] & 15 else 0) for g in range(E)); check(a == E, f"drums: {a} of {E} frames are the NSF's own")
print("all passed" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
