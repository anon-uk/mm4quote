"""Last Cave (Cave Story) for MM4's sound driver, arranged from the user's MIDI (sequenced by
Vaporeon; 129 BPM) -> build/audio/last_cave.nsf. NSF and MP3 only, not in the game (user,
2026-12-22: "Now do the same for this midi", after tools/straight_ahead.py).
The MIDI is an 8-bar intro and a 40-bar song played twice (the passes are identical); here the
40 bars loop. The MIDI's volume changes (CC7) become volume steps inside the notes.
  pulse 1   intro: the square bass line; bars 9-40: the melody, with slides into phrase starts and
            leaps and vibrato on long notes; where it rests, the square bass (9-24) or the
            counter-melody (25-40); bars 41-48: the counter-melody
  pulse 2   the sawtooth 16ths throughout; in bars 25-40 the counter-melody's attacks between them.
            The counter-melody is two parts an octave apart: they alternate every 3 ticks
  triangle  the bass at its written pitch; kicks, loud snares and the synth toms as pitch drops
  noise     every drum step at its MIDI velocity (ghost snares included), the reverse cymbal as a
            rise under bars 7-8
Not in the MIDI: the slides, vibrato, duty changes, section levels, crashes on bars 9 and 41.
    LAST_CAVE_MID=song.mid python3 -I tools/last_cave.py
"""
import os, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import straight_ahead as SA
from straight_ahead import pulse, T

OUT = Path("build/audio/last_cave.nsf")
INTRO, LOOP = 8 * 16, 40 * 16
STEPS = INTRO + LOOP
TEMPO, TRACK = 0x00DC, SA.TRACK                         # 24 ticks per 27.9 frames = 129 BPM
SQUARE, BASS, SAW, LEAD, CTR_LOW, CTR, KICK, SNARE, HAT, OPEN, REVERSE, TOM = 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13
A, A2, B, C = 128, 256, 384, 640                        # bars 9, 17, 25, 41

def midi_notes(path):
    """-> {track: [(start, length, key, velocity)]} in sixteenths, {track: [(time, CC7)]}"""
    d = Path(path).read_bytes(); n, div = struct.unpack(">HH", d[10:14]); p = 14; S = div / 4; N = {}; V = {}
    for i in range(n):
        end = p + 8 + struct.unpack(">I", d[p + 4:p + 8])[0]; p += 8; t = st = 0; on = {}; N[i] = []; V[i] = []
        def var():
            nonlocal p; v = 0
            while True:
                b = d[p]; p += 1; v = v << 7 | b & 127
                if b < 128: return v
        while p < end:
            t += var(); b = d[p]
            if b >= 0xF0: p += 2 if b == 0xFF else 1; k = var(); p += k; continue
            if b & 128: st = b; p += 1
            a = d[p]; h = st >> 4; two = h not in (12, 13); v = d[p + 1] if two else 0; p += 1 + two
            if h == 9 and v: on.setdefault(a, []).append((t, v))
            elif h in (8, 9) and on.get(a): s, q = on[a].pop(0); N[i].append((round(s / S), max(1, round((t - s) / S)), a, q))
            elif h == 11 and a == 7: V[i].append((t / S, v))
        N[i].sort(); p = end
    return N, V

PULSE = {"lead": pulse(0x3A, 15, 1), "leadv": pulse(0x29, 15, 2), "scoop": pulse(0x3A, 13, 1), "slide": pulse(0x3A, 15, 1, 0xF0, 48),
         "pick": pulse(0x1A, 15, 1, 0xE0), "sq": pulse(0x1A, 14, 2), "sqlow": pulse(0x1A, 11, 2),
         "ctr": pulse(0x3A, 11, 1), "ctrs": pulse(0x00, 6, 1), "ctrc": pulse(0x3A, 14, 1),
         **{f"saw{d}": pulse(0x1A, 13, d, 0xE0) for d in (0, 1, 2)}}
TRI = {"bass": (6, 0xD0), "bass3": (6, 0xB0), "drum": (6, 0xE0)}
NOISE = {k: (8, i, 7, v, 6, 0x50) for k, i, v in (("kick", 0x17, 15), ("snap", 0x1A, 15), ("snare", 0x1A, 13), ("ghost", 0x1A, 13),
         ("hat", 0x17, 9), ("open", 0x09, 12), ("crash", 0x03, 13), ("rise", 0x3A, 10))}

def level(s):
    """offset for the backing and drums: builds through the intro, and in each section"""
    b = s // 16 + 1
    return -5 if b < 3 else -4 if b < 5 else -3 if b < 7 else -1 if b < 8 else 0 if b < 9 else -2 if b < 17 else \
        -1 if b < 24 else 1 if b == 24 else 0 if b < 41 else -3 if b < 43 else -2 if b < 45 else -1 if b < 47 else b - 47 + (s % 16) // 8

def arrange(N, V):
    N = {i: [n for n in v if n[0] < STEPS] for i, v in N.items()}
    def cc(i, s): return ([127] + [v for t, v in V[i] if t <= s + .01])[-1] / 127
    use = [[False] * STEPS, [False] * STEPS]; P = [[], []]
    base = lambda st: PULSE[st][3]
    def name(st, off): return f"{st}^{off}" if off else st
    def shaped(q, i, s, l, k, st, late=None, off=0, start=0):
        """one note whose volume follows the MIDI's CC7, in tied pieces; style `late` after two sixteenths"""
        cells = []
        for j in range(start, l):
            n = late if late and j >= 2 and l >= 4 else st
            cells.append(name(n, max(3, round((base(n) + off) * cc(i, s + j))) - base(n)))
        j = 0
        while j < len(cells):
            e = j
            while e < len(cells) and cells[e] == cells[j]: e += 1
            P[q].append(((s + start + j) * T, (e - j) * T, k, cells[j] + ("~" if e < len(cells) else ""))); j = e
        for j in range(s, s + l): use[q][j] = True
    def octave(q, s, l, keys, st, vols):
        """two notes alternating every 3 ticks inside one tied note, moved by detune (see straight_ahead)"""
        per = lambda k: 1789773 / (16 * 440 * 2 ** ((k - 69) / 12))
        root = min(range(min(keys), max(keys) + 1), key=lambda m: max(abs(per(k) - per(m)) for k in keys))
        if max(abs(per(k) - per(root)) for k in keys) > 127: keys = keys[:1] * 2; root = keys[0]   # out of reach: top note only
        for i in range(2 * l):
            k = keys[i % 2]; d = round(per(k) - per(root))
            P[q].append((s * T + 3 * i, 3, root, f"{name(st, vols[i // 2] - base(st))}@{k}@{d}" + ("" if i == 2 * l - 1 else "~")))
        for j in range(s, s + l): use[q][j] = True
    free = lambda q, s, l: not any(use[q][s:s + l])
    # melody
    prev = None
    for s, l, k, v in N[LEAD]:
        leap = prev is not None and k - prev >= 12 or s % 32 == 0 and l >= 6
        if l == 1: shaped(0, LEAD, s, l, k, "pick")
        elif leap:
            P[0] += [(s * T, 3, k - 2, "scoop"), (s * T + 3, 2 * T - 3, k, "slide" + ("~" if l > 2 else ""))]
            shaped(0, LEAD, s, l, k, "lead", "leadv", start=2)
        else: shaped(0, LEAD, s, l, k, "lead", "leadv")
        prev = k
    # square bass, counter-melody on pulse 1
    for s, l, k, v in N[SQUARE]:
        if s < B and free(0, s, l): shaped(0, SQUARE, s, l, k, "sq" if s < INTRO - 4 else "sqlow", off=level(s))
    low = {s: k for s, l, k, v in N[CTR_LOW]}; mine = set()
    for s, l, k, v in N[CTR]:
        if free(0, s, l):
            st = "ctrc" if s >= C else "ctr"; octave(0, s, l, (k, low[s]), st, [max(3, round((base(st) + (min(1, level(s)) if s >= C else 0)) * cc(CTR, s + j))) for j in range(l)])
        else: mine.add(s)
    # pulse 2: counter-melody attacks, then the sawtooth, then what still rings of the counter-melody
    for s, l, k, v in N[CTR]:
        if s in mine: octave(1, s, 1, (k, low[s]), "ctr", [base("ctr")])
    for s, l, k, v in N[SAW]:
        d = (0, 0, 1, 1, 2, 2, 1, 1)[s // 16] if s < INTRO else 1 if s < B else 0 if s < C else 2
        if free(1, s, 1): shaped(1, SAW, s, min(l, 2) if free(1, s, l) else 1, k, f"saw{d}", off=level(s) + (1 if s % 4 == 0 else -1 if s % 2 else 0))
    for s, l, k, v in N[CTR]:
        for j in range(s + 1, s + l):
            if s in mine and free(1, j, 1): P[1].append((j * T, T, k, "ctrs")); use[1][j] = True
    # triangle: bass cut by the drums' pitch drops
    drop = {}
    for s, l, k, v in N[SNARE]:
        if v >= 92: drop[s] = (62,)
    for s, l, k, v in N[KICK]:
        if v >= 75: drop[s] = (57, 47)
    for s, l, k, v in N[TOM]: drop[s] = (k - 5, k - 10, k - 15)
    bass = {}
    for s, l, k, v in N[BASS]:
        for j in range(s, s + l): bass[j] = (k, j == s, l)
    tri = []; s = 0
    while s < STEPS:
        d = drop.get(s, ()); k, _, l = bass[s]
        tri += [(s * T + 2 * i, 2, m, "drum") for i, m in enumerate(d)]
        e = s + 1
        while e < STEPS and e not in drop and not bass[e][1] and e % 16: e += 1
        if (e - s) * T > 2 * len(d): tri.append((s * T + 2 * len(d), (e - s) * T - 2 * len(d), k, "bass3" if l == 3 and e - s > 1 else "bass"))
        s = e
    # noise
    at = {}
    for i in (KICK, SNARE, HAT, OPEN):
        for s, l, k, v in N[i]: at.setdefault(s, {})[i] = v
    noise = []; ring = 0
    rise = {s + j for s, l, k, v in N[REVERSE] if s < INTRO for j in range(4)}
    def hit(t, n, p, st, vol): noise.append((t, n, p, name(st, max(2, min(15, round(vol))) - NOISE[st][3])))
    for s in range(STEPS):
        h = at.get(s, {}); t = s * T; f = level(s); sn = h.get(SNARE, 0); hat = h.get(HAT, 0); hv = 9 * hat / 108 + f
        if s in (A, B, C): hit(t, 4 * T, 13, "crash", 13); ring = s + 4; continue
        if sn >= 92: hit(t, 2, 13, "snap", 15 + min(0, f)); hit(t + 2, 4, 10, "snare", 13 + min(0, f)); continue
        if h.get(KICK, 0) >= 75 or KICK in h and s >= ring:
            two = hat or OPEN in h
            hit(t, 3 if two else T, 2, "kick", 15 * h[KICK] / 92 + min(0, f))
            if two: hit(t + 3, 3, 13 if OPEN in h else 15, "open" if OPEN in h else "hat", 12 if OPEN in h else hv)
        elif sn >= 75: hit(t, T, 10, "ghost", 11 + f)
        elif s < ring: continue
        elif sn:
            hit(t, 3 if hat else T, 10, "ghost", 13 * sn / 92 + f)
            if hat: hit(t + 3, 3, 15, "hat", hv)
        elif hat: hit(t, T, 15, "hat", hv)
        elif s in rise: hit(t, T, 9 + (s - 104) // 5, "rise", 10 * cc(REVERSE, s))
    noise = [(t, min(n, noise[i + 1][0] - t) if i + 1 < len(noise) else n, p, st) for i, (t, n, p, st) in enumerate(noise)]
    return dict(p1=sorted(P[0]), p2=sorted(P[1]), tri=tri, noise=noise)

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    blob, starts = SA.encode(arrange(*midi_notes(os.environ["LAST_CAVE_MID"])), PULSE, TRI, NOISE, TEMPO, INTRO, LOOP, "Last Cave")
    OUT.write_bytes(SA.nsf(blob, starts, "Last Cave (NES)", "MIDI: Vaporeon", "Cave Story, Studio Pixel"))
    print(OUT, OUT.stat().st_size, "bytes; song", len(blob))

if __name__ == "__main__": main()
