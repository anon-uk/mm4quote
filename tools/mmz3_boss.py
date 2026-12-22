"""Mega Man Zero 3 boss theme for MM4's sound driver, arranged from the user's MIDI (sequenced by
Jordan Davenport; 150 BPM, 7/8 with 8/8 and 4/4 bars) -> build/audio/mmz3_boss.nsf. NSF and MP3
only, not in the game (user, 2026-12-22: "now this one", after tools/last_cave.py).
Sixteenths 0-72 are the intro; 72-618 loop (the MIDI plays them twice, identically).
  pulse 1   the guitar's fifth; where the second guitar plays, its stabs (two notes alternating every
            2 ticks), dropping back to the fifth; 246-310 the top of the chords, 310-366 the bass riff;
            366-502 the lead with every pitch bend of the MIDI (octave warble on short notes, rises of
            12 and 6 semitones, dips of 6 and 1)
  pulse 2   the guitar's root, and its fifth where the second guitar covers that; 246-310 the bottom of
            the chords, 310-502 both notes alternating
  triangle  the bass at its written pitch (41-124 Hz); 246-502 the first half of longer notes an octave up
            (no guitar doubles them there); kicks and loud snares as pitch drops
  noise     kick, soft kicks, ride and snare at their MIDI velocities, 32nd-note snare rolls
Version 2 (user: "Make it sound more like the midi but keep your own creative decisions") set the
levels and registers against a FluidR3 render of the MIDI.
Not in the MIDI: pulses on the bass line at 14-72 and 310-366, octaves and noise under the
opening orchestra hits, crashes at 72, 246, 366 and 502, vibrato on the longest notes, tone
changes, the swell of the chords, the build's crescendo, echoes in the riff's stops.
    MMZ3_BOSS_MID=song.mid python3 -I tools/mmz3_boss.py
"""
import math, os, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import straight_ahead as SA
from straight_ahead import pulse, T

OUT = Path("build/audio/mmz3_boss.nsf")
INTRO, LOOP = 72, 546
STEPS = INTRO + LOOP
TEMPO = 0x0100                                          # one tick a frame: 24 a quarter = 150 BPM
BASS, HITS, GTR, STAB, LEAD, RIDE, SNARE, KICK, SOFT = 1, 2, 3, 4, 6, 7, 8, 9, 10
MID, MID2, SOLO, KEYUP = 246, 310, 366, 502

def midi_notes(path):
    """-> {track: [(start, length, key, velocity)]}, {track: [(time, bend in semitones)]}, in sixteenths"""
    d = Path(path).read_bytes(); n, div = struct.unpack(">HH", d[10:14]); p = 14; S = div / 4; N = {}; B = {}
    for i in range(n):
        end = p + 8 + struct.unpack(">I", d[p + 4:p + 8])[0]; p += 8; t = st = 0; on = {}; N[i] = []; B[i] = []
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
            elif h in (8, 9) and on.get(a): s, q = on[a].pop(0); N[i].append((s / S, (t - s) / S, a, q))
            elif h == 14: B[i].append((t / S, ((a | v << 7) - 8192) / 8192 * 24))   # the MIDI sets a range of 24
        N[i].sort(); p = end
    return N, B

PULSE = {"bite": pulse(0x3A, 14, 2), "root": pulse(0x3A, 13, 1), "rootv": pulse(0x29, 13, 1), "fifth": pulse(0x3A, 13, 0), "fifthv": pulse(0x29, 13, 0),
         "stab": pulse(0x3A, 14, 0), "echo": pulse(0x00, 5, 1), "hit": pulse(0x1A, 15, 2), "growl": pulse(0x1A, 14, 2, 0xD0), "mute": pulse(0x1A, 11, 0, 0xC0),
         **{f"pad{d}": pulse(0x3A, 11, d) for d in (0, 1, 2)}, "chord": pulse(0x3A, 13, 1), "chordhi": pulse(0x3A, 12, 0), "warble": pulse(0x3A, 15, 1),
         "rise": pulse(0x3A, 15, 1, 0xF0, 92), "lead": pulse(0x3A, 15, 1), "leadv": pulse(0x29, 15, 2)}
TRI = {"bass": (6, 0xD0), "pop": (6, 0xF0), "drum": (6, 0xE0)}
NOISE = {k: (8, i, 7, v, 6, 0x50) for k, i, v in (("kick", 0x17, 15), ("snap", 0x1A, 15), ("snare", 0x1A, 13), ("soft", 0x17, 7),
         ("ride", 0x09, 7), ("crash", 0x03, 13))}
per = lambda k: 1789773 / (16 * 440 * 2 ** ((k - 69) / 12))

def level(s):
    for end, v in ((14, 0), (28, -4), (42, -3), (56, -2), (72, 0), (114, -1), (130, 0), (246, 0), (278, -3), (310, -2), (342, -1), (358, 0), (366, 1), (502, 0), (560, 1)):
        if s < end: return v
    return 0

def arrange(N, B):
    N = {i: [n for n in v if n[0] < STEPS] for i, v in N.items()}; P = [[], []]
    def put(q, t, n, k, st, off=0, heard=None, tie=False):
        """heard: a pitch reached by detuning the note written as k"""
        P[q].append((round(t), n, k, f"{st}^{off}" + (f"@{heard}@{max(-127, min(127, (math.floor if heard >= k + 12 else round)(per(heard) - per(k))))}" if heard is not None else "") + ("~" if tie else "")))
    def two(q, t, n, keys, st, off, tie=False):
        """two notes alternating every 2 ticks inside one tied note -> the note written; off may depend on the tick"""
        root = min(range(min(keys), max(keys) + 1), key=lambda m: max(abs(per(k) - per(m)) for k in keys))
        assert n % 2 == 0 and max(abs(per(k) - per(root)) for k in keys) < 130, keys   # detune reaches 127; at most 5 cents short
        for i in range(n // 2): put(q, t + 2 * i, 2, root, st, off(2 * i) if callable(off) else off, keys[i % 2], tie or i < n // 2 - 1)
        return root
    pairs = lambda i: {s: (l, k, k2) for (s, l, k, _), (s2, l2, k2, _) in zip(N[i][::2], N[i][1::2]) if s == s2}
    gtr, stab = pairs(GTR), pairs(STAB)
    # opening hits: the MIDI's line, an octave below on pulse 2
    run = [(0, 2), (2, 2), (4, 2), (6, 6)] + [(6 * s, 12) for s in (2, 5, 7, 10)]
    for (t, n), (s, l, k, v) in zip(run, N[HITS]): put(0, t, n, k, "hit"); put(1, t, n, k - 12, "hit")
    bass = [(int(s), min(math.ceil(l), int(nx[0] - s)), k ) for (s, l, k, v), nx in zip(N[BASS], N[BASS][1:] + [(STEPS,)])]
    for s, l, k in bass:
        if s < INTRO: 
            put(1, s * T, l * T, k + 12, "growl", level(s))
            if s >= 42: put(0, s * T, l * T, k + 24, "mute", level(s))
        elif MID2 <= s < SOLO: put(0, s * T, min(l, SOLO - s) * T, k + 12, "growl", level(s))
    def held(q, s, l, k, st, f):
        """bright attack, then the plain tone, vibrato from the third sixteenth"""
        n = round(max(1, l) * T); a = 3
        put(q, s * T, a, k, "bite", f if q else f - 1, tie=True)
        if l >= 3: put(q, s * T + a, 12 - a, k, st, f, tie=True); put(q, s * T + 12, n - 12, k, st + "v", f)
        else: put(q, s * T + a, n - a, k, st, f)
    for s, (l, lo, hi) in sorted(gtr.items()):
        f = level(s)
        if MID <= s < KEYUP:                            # chords swell, thin tone to full over the four bars
            d = (0, 1, 2, 1)[int(s - MID) // 16 % 4]
            if s < MID2:                                # one note a channel, each quarter louder
                for q, k in ((1, lo), (0, hi)):
                    for i in range(4): put(q, s * T + 24 * i, 24, k, "chord" if q else "chordhi", f - 1 + i, tie=i < 3)
            else: two(1, s * T, round(l * T), (lo, hi), f"pad{d}", lambda t: f - 2 + min(3, t // 24) if s < SOLO else 1 if t < 12 or t > 84 else 0)
            continue
        inside = [x for x in stab if s <= x < s + l]
        if inside and stab[inside[0]][1] != hi or len(inside) > 1:   # the stabs cover the fifth: it follows the root here
            cut = T // 2 if l <= 1 else round(l * T) - T
            put(1, s * T, cut, lo, "bite", f); put(1, s * T + cut, round(l * T) - cut, hi, "root", f)
        else: held(1, s, l, lo, "root", f)
        if not inside: held(0, s, l, hi, "fifth", f); continue
        assert inside[0] == s
        for x, nx in zip(inside, inside[1:] + [s + l]):
            sl, a, b = stab[x]; n = 8 if sl > 1 else 6; rest = round((nx - x) * T) - n
            root = two(0, x * T, n, (a, b), "stab", f, tie=rest > 0 and a == hi)
            if rest > 0: put(0, x * T + n, rest, root if a == hi else hi, "fifth", f, hi if a == hi else None)
    for x, (sl, a, b) in stab.items():                  # stabs in the first guitar's gaps
        if not any(s <= x < s + l for s, (l, _, _) in gtr.items()): two(0, x * T, 6, (a, b), "stab", level(x))
    # the lead: notes of one or two sixteenths warble an octave up and down, long ones follow the bends
    def bend(t): return ([0] + [b for a, b in B[LEAD] if a <= t + .001])[-1]
    for s, l, k, v in N[LEAD]:
        if l <= 2:
            for i in range(3 * int(l)): put(0, s * T + 2 * i, 2, k, "warble", 0, (k + 12, k, k - 12)[i % 3], i < 3 * l - 1)
            continue
        marks = [(j, bend(s + j)) for j in range(int(l)) if bend(s + j) < -5 and (j == 0 or bend(s + j) < bend(s + j - .1) - 3)
                 or bend(s + j) > -.5 and -1.5 < bend(s + j + .25) < -.9]
        t0 = s * T; pos = 0; cells = []
        if marks and marks[0][0] == 0 and marks[0][1] < -5:
            up = 12 if marks[0][1] < -11 else 6; marks.pop(0)
            cells += [(0, 2, k - up, "lead", None), (2, up + 4, k, "rise", None)]; pos = up + 6
        for j, b in marks + [(int(l), 0)]:
            t = j * T
            if t - pos > 18: cells += [(pos, 6, k, "lead", None), (pos + 6, t - pos - 6, k, "leadv", None)]
            elif t > pos: cells.append((pos, t - pos, k, "lead", None))
            if j < l and b > -5: cells.append((t, 3, k, "lead", k - 1)); pos = t + 3; continue
            if j < l: cells += [(t + 2 * i, 2, k, "lead", h) for i, h in enumerate((k - 6, k - 4, k - 2))]; pos = t + 6
        for i, (t, n, m, st, h) in enumerate(cells): put(0, t0 + t, n, m, st, 0, h, i < len(cells) - 1)
    # echoes of the last stab in the stops
    for q in (0,):
        ev = sorted(P[q])
        for a, b in zip(ev, ev[1:] + [(STEPS * T, 0, 0, "")]):
            t = a[0] + a[1]
            if INTRO * T <= t < STEPS * T and b[0] - t >= 18:
                k = int(a[3].split("@")[1]) if "@" in a[3] else a[2]
                put(q, t + 6, 6, k, "echo", 1); put(q, t + 12, 6, k, "echo", -1)
    # triangle: the bass, cut by the drums' pitch drops
    drop = {}
    for s, l, k, v in N[KICK]: drop[s] = (57, 45, 38)
    for s, l, k, v in N[SNARE]:
        if v >= 85 and s % 1 == 0: drop[s] = (62,)
    for s, l, k, v in N[HITS]:
        if s >= 2: drop[s] = (k - 12, k - 24, k - 24, k - 24, k - 24)
    note = {}
    for s, l, k in bass:
        for j in range(s, s + l): note[j] = (k, s)
    tri = []; s = 0
    while s < STEPS:
        d = drop.get(s, ()); own = note.get(s); e = s + max(1, math.ceil(len(d) / 3))
        while own and e < STEPS and e not in drop and note.get(e) == own: e += 1
        if own and e == s + 1: d = d[:2]                # leave a short bass note audible
        tri += [(s * T + 2 * i, 2, m, "drum") for i, m in enumerate(d)]
        t, n = s * T + 2 * len(d), (e - s) * T - 2 * len(d)
        if own and n > 0:                               # written pitch; where no guitar doubles it, the first half an octave up
            if MID <= s < KEYUP and n >= 6: h = (n + 2) // 4 * 2; tri.append((t, h, own[0] + 12, "pop")); t += h; n -= h
            tri.append((t, n, own[0], "bass"))
        s = e
    # noise
    noise = []; at = {i: {s: v for s, l, k, v in N[i]} for i in (RIDE, SNARE, KICK, SOFT)}
    def hit(t, n, p, st, vol): noise.append((round(t), n, p, f"{st}^{max(2, min(15, round(vol))) - NOISE[st][3]}"))
    ring = 0
    for h in range(2 * STEPS):
        s = h / 2; t = s * T; f = min(0, level(s) + 1); sn = at[SNARE].get(s, 0); roll = s % 1 or s + .5 in at[SNARE]
        if s in (0, INTRO, MID, SOLO, KEYUP): hit(t, 4 * T, 13, "crash", 13); ring = s + 4
        elif s in (2, 5, 7, 10): hit(t, 3, 13, "snap", 13); hit(t + 3, 9, 11, "snare", 11)
        elif sn and roll: hit(t, 3, 11, "snare", 14 * sn / 100)
        elif sn: hit(t, 2, 13, "snap", 15 * sn / 100); hit(t + 2, 4 if s + 1 in at[SNARE] else 10, 10, "snare", 13 * sn / 100)
        elif s % 1 or s < ring and s not in at[KICK]: continue
        elif s in at[KICK]: hit(t, 3, 2, "kick", 15); hit(t + 3, 9, 14, "ride", 7 + f)
        elif s in at[SOFT]: hit(t, 6, 5, "soft", 3 + 7 * at[SOFT][s] / 52 + f)
        elif s in at[RIDE]: hit(t, 12, 14, "ride", 7 + f)
    noise = [(t, min(n, noise[i + 1][0] - t) if i + 1 < len(noise) else min(n, STEPS * T - t), p, st) for i, (t, n, p, st) in enumerate(noise)]
    return dict(p1=sorted(P[0]), p2=sorted(P[1]), tri=tri, noise=noise)

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    blob, starts = SA.encode(arrange(*midi_notes(os.environ["MMZ3_BOSS_MID"])), PULSE, TRI, NOISE, TEMPO, INTRO, LOOP, "MMZ3 boss", bar=12, span=64)
    OUT.write_bytes(SA.nsf(blob, starts, "Boss Theme (NES)", "MIDI: Jordan Davenport", "Mega Man Zero 3, Capcom"))
    print(OUT, OUT.stat().st_size, "bytes; song", len(blob))

if __name__ == "__main__": main()
