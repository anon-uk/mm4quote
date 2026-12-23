"""Last Cave (Cave Story) for MM4's sound driver, arranged from the user's MIDI (sequenced by
Vaporeon; 129 BPM) -> hack/gen/last_cave.asm: track $09, stages 12-15.
Second version (user, 2026-12-22: "fix all the custom tracks", "allow the fifth channel from now on for all tracks"): the
same arrangement with the bass on the sample channel, so the drums no longer cut it, the sawtooth keeps pulse 2 to itself, and the
triangle plays the part that had no channel.
The MIDI is an 8-bar intro and a 40-bar song played twice (the passes are identical); here the
40 bars loop. The MIDI's volume changes (CC7) become volume steps inside the notes.
  pulse 1   intro: the square bass line; bars 9-40: the melody, with slides into phrase starts and
            leaps and vibrato on long notes; where it rests, the square bass (9-24) or the
            counter-melody (25-40); bars 41-48: the counter-melody
  pulse 2   the sawtooth 16ths throughout; in bars 25-40 the counter-melody rings softly between them
  triangle  bars 9-24: the square bass, an octave up; bars 25-48: the counter-melody's lower part (it is two parts
            an octave apart); kicks and loud snares as a thump in the key before its notes and in its rests, the synth toms
  samples   the bass at its written pitch
  noise     every drum step at its MIDI velocity (ghost snares included), the reverse cymbal as a
            rise under bars 7-8
Not in the MIDI: the slides, vibrato, duty changes, section levels, crashes on bars 9 and 41.
    LAST_CAVE_MID=song.mid python3 -I tools/last_cave.py
"""
import os, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import straight_ahead as SA
from straight_ahead import pulse, thump, T

OUT = Path("hack/gen/last_cave.asm")
HEADER, PAGES, BASS_AT = 0x9B80, [(0x40, 0xB000), (0x59, 0xB000), (0x74, 0xB000)], (0x48, 0xA600)    # hack/music_ste.asm Fortress_Banks/Pages
INTRO, LOOP = 8 * 16, 40 * 16
STEPS = INTRO + LOOP
TEMPO = 0x00DC                                          # 24 ticks per 27.9 frames = 129 BPM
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
TRI = {"bass": (6, 0xD0), "bass3": (6, 0xB0), "ctrlow": (6, 0xF0), "drum": (6, 0xE0)}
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
    def shaped(q, i, s, l, k, st, late=None, off=0, start=0, floor=3):
        """one note whose volume follows the MIDI's CC7, in tied pieces; style `late` after two sixteenths"""
        cells = []
        for j in range(start, l):
            n = late if late and j >= 2 and l >= 4 else st
            cells.append(name(n, max(floor, round((base(n) + off) * cc(i, s + j))) - base(n)))
        j = 0
        while j < len(cells):
            e = j
            while e < len(cells) and cells[e] == cells[j]: e += 1
            P[q].append(((s + start + j) * T, (e - j) * T, k, cells[j] + ("~" if e < len(cells) else ""))); j = e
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
    mine = set()
    for s, l, k, v in N[CTR]:
        if free(0, s, l): shaped(0, CTR, s, l, k, "ctrc" if s >= C else "ctr", off=min(1, level(s)) if s >= C else 0)
        else: mine.add(s)
    # pulse 2: the sawtooth, then the counter-melody between its notes (the triangle has all of it, an octave lower)
    for s, l, k, v in N[SAW]:
        d = (0, 0, 1, 1, 2, 2, 1, 1)[s // 16] if s < INTRO else 1 if s < B else 0 if s < C else 2
        if free(1, s, 1): shaped(1, SAW, s, min(l, 2) if free(1, s, l) else 1, k, f"saw{d}", off=level(s) + (1 if s % 4 == 0 else -1 if s % 2 else 0), floor=9)      # below 9 its short notes die away
    for s, l, k, v in N[CTR]:
        for j in range(s + 1, s + l):
            if s in mine and free(1, j, 1): P[1].append((j * T, T, k, "ctrs")); use[1][j] = True
    # samples: the bass; triangle: the square bass an octave up while the melody covers it, then the counter-melody's lower part
    bass = [(s * T, {1: 6, 2: 10, 3: 14}.get(l, l * T - 2), k) for s, l, k, v in N[BASS]]; root = {}
    for s, l, k, v in N[BASS]:
        for j in range(s, s + l): root[j] = k
    drop = {}
    for s, l, k, v in N[SNARE]:
        if v >= 92: drop[s] = 1
    for s, l, k, v in N[KICK]:
        if v >= 75: drop[s] = 0
    toms = {s: (k - 5, k - 10, k - 15) for s, l, k, v in N[TOM]}
    voice = [(s, l, k + 12, "bass3" if l == 3 else "bass") for s, l, k, v in N[SQUARE] if A <= s < B] + [(s, l, k, "ctrlow") for s, l, k, v in N[CTR_LOW]]
    tri = []; at = {v[0]: v for v in voice}; ring = 0
    for s in range(STEPS):
        t = s * T
        if s in toms: tri += [(t + 2 * i, 2, m, "drum") for i, m in enumerate(toms[s])]; ring = s + 1
        elif s in at:                                   # a drum on the same step comes first, for two ticks
            _, l, k, st = at[s]; e = s + 1; hit = 2 if s in drop else 0
            while e < s + l and e not in toms: e += 1
            if hit: tri.append((t, 2, thump(root[s], drop[s], 0)[0], "drum"))
            tri.append((t + hit, (e - s) * T - hit, k, st)); ring = e
        elif s in drop and s >= ring: tri += [(t + 2 * i, 2, m, "drum") for i, m in enumerate(thump(root[s], drop[s], 1))]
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
    return dict(p1=sorted(P[0]), p2=sorted(P[1]), tri=tri, noise=noise, bass=bass)

def main():
    if not os.environ.get("LAST_CAVE_MID"): print("Last Cave: retaining generated data (set LAST_CAVE_MID)"); return
    ev = arrange(*midi_notes(os.environ["LAST_CAVE_MID"])); blob, starts = SA.encode(ev, PULSE, TRI, NOISE, TEMPO, INTRO, LOOP, "Last Cave")
    assert len(blob) <= 0x2200, len(blob)               # Mad Forest follows at $74:$B200 (tools/mad_forest_music.py)
    SA.rom(OUT, "CAVE", blob, starts, HEADER, PAGES, BASS_AT, ev["bass"], STEPS * T, INTRO * T, "generated from the untracked MIDI by tools/last_cave.py (LAST_CAVE_MID)")

if __name__ == "__main__": main()
