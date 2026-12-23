"""Mega Man Zero 3 boss theme for MM4's sound driver, arranged from the user's MIDI (sequenced by
Jordan Davenport; 150 BPM, 7/8 with 8/8 and 4/4 bars) -> hack/gen/music_mmz3_boss.asm: track $11 on stages 0-7.
Sixteenths 0-72 are the intro; 72-618 loop (the MIDI plays them twice, identically).
  pulse 1   the guitar's fifth; where the second guitar plays, its stabs (struck from the lower note up to
            the higher), dropping back to the fifth; 246-310 the top of the chords, 310-366 the bass riff;
            366-502 the lead with every pitch bend of the MIDI (octave warble on short notes, rises of
            12 and 6 semitones, dips of 6 and 1)
  pulse 2   the guitar's root; 246-310 the bottom of the chords, 310-502 both notes alternating
  triangle  where the second guitar plays, its lower note and the first guitar's fifth, after a two-tick thump in the key on
            kicks and snares; elsewhere the bass an octave up, with kicks and snares as pitch drops
  samples   the bass at its written pitch (41-124 Hz)
  noise     kick, soft kicks, ride and snare at their MIDI velocities, 32nd-note snare rolls; hats
Version 3 (user on 2: "It sounds flat"; 2 followed "more like the midi but keep your own creative
decisions"): notes attack and decay, chords are struck again with every bass note, the build, breakdown
and solo rise, and the lead is in tune (the driver's own high notes are up to 20 cents flat).
Version 4 (user, 2026-12-22: "fix all the custom tracks", "allow the fifth channel from now on for all tracks"): the same
arrangement with the bass on the sample channel; before, drums cut the bass and the riff's five notes shared three channels.
Not in the MIDI: pulses on the bass line at 14-72 and 310-366, octaves and noise under the
opening orchestra hits, crashes at section starts, hats, vibrato, the push up into the riff's off-key
notes, tone and level changes, echoes in the riff's stops.
    MMZ3_BOSS_MID=song.mid python3 -I tools/mmz3_boss.py
"""
import math, os, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import straight_ahead as SA
from straight_ahead import pulse, thump, T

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

PULSE = {"g0": pulse(0x3A, 15, 0), "g1": pulse(0x3A, 15, 1), "g2": pulse(0x3A, 15, 2), "scoop": pulse(0x3A, 13, 2), "bend": pulse(0x3A, 15, 2, 0xF0, 60),
         "v1": pulse(0x29, 15, 1), "echo": pulse(0x00, 5, 1), "hit": pulse(0x1A, 15, 2),
         **{f"b{d}": pulse(0x1A, 15, d, 0xD0) for d in (0, 1, 2)}, "rise": pulse(0x3A, 15, 0, 0xF0, 92)}
TRI = {"bass": (6, 0xB0), "gtr": (6, 0xF0), "drum": (6, 0xE0)}
NOISE = {k: (8, i, 7, v, 6, 0x50) for k, i, v in (("kick", 0x17, 15), ("snap", 0x1A, 15), ("snare", 0x1A, 14), ("soft", 0x17, 8),
         ("ride", 0x09, 9), ("hat", 0x17, 7), ("open", 0x09, 11), ("crash", 0x03, 14))}
per = lambda k: 1789773 / (16 * 440 * 2 ** ((k - 69) / 12))
LOWEST = (1523, 1438, 1357, 1281, 1209, 1141, 1077, 1016, 960, 906, 855, 807)     # the driver's periods for 38-49
reg = lambda k: LOWEST[(k - 38) % 12] >> (k - 38) // 12         # ... halved per octave, rounded down: up to 20 cents flat high up
ramp = lambda s, a, b, x, y: x + (y - x) * min(1, max(0, (s - a) / (b - a)))

def top(s):
    """peak volume of the backing: the build, the breakdown and the solo rise to what follows"""
    return ramp(s, 14, 70, 10, 15) if s < INTRO else 13 if s < 114 else 14 if s < 130 else 15 if s < MID else ramp(s, MID, SOLO - 8, 8, 15) if s < SOLO \
        else ramp(s, SOLO + 96, KEYUP, 11, 14) if s < KEYUP else 15

def arrange(N, B):
    N = {i: [n for n in v if n[0] < STEPS] for i, v in N.items()}; P = [[], []]
    def put(q, t, n, k, st, vol=15, heard=None, tie=False, d=None):
        """heard: a pitch reached by detuning the note written as k (d: by exactly that much)"""
        if heard is not None and d is None: d = max(-127, min(127, round(per(heard) - 1 - reg(k)) if k > 70 else round(per(heard) - per(k))))
        P[q].append((round(t), n, k, f"{st}^{max(2, min(15, round(vol))) - PULSE[st][3]}" + (f"@{heard}@{d}" if heard is not None else "") + ("~" if tie else "")))
    def shape(q, t, n, k, v, duty=(2, 1, 1), floor=7, heard=None, end=False, vib=False):
        """a plucked note: bright attack, then a step quieter every 3 ticks (6 after the first 12), vibrato from tick 12"""
        t = round(t); i = 0
        while i < n:
            m = min(3 if i < 12 else 6, n - i)
            if n - i - m == 1: m += 1 if m in (2, 3) else -1
            u = v - (0, 1, 2, 3)[i // 3] if i < 12 else v - 4 - (i - 12) // 6
            put(q, t + i, m, k, "v1" if vib and i >= 12 else f"g{duty[0 if i < 3 else 1 if i < 12 else 2]}", max(floor, u), heard, tie=end or i + m < n); i += m
    def two(q, t, n, keys, duty, vol, tie=False):
        """two notes alternating every 2 ticks inside one tied note -> the note written; vol(tick)"""
        root = min(range(min(keys), max(keys) + 1), key=lambda m: max(abs(per(k) - per(m)) for k in keys))
        assert n % 2 == 0 and max(abs(per(k) - per(root)) for k in keys) < 130, keys   # detune reaches 127; at most 5 cents short
        for i in range(n // 2): put(q, t + 2 * i, 2, root, f"g{duty}", vol(2 * i), keys[i % 2], tie or i < n // 2 - 1)
        return root
    def stabbed(t, n, a, b, vol, tie=False):
        """a stab on pulse 1: its lower note for two ticks, then the higher (the triangle has the lower one) -> the note written"""
        root = min(range(a, b + 1), key=lambda m: max(abs(per(k) - per(m)) for k in (a, b)))
        for i in range(n // 2): put(0, t + 2 * i, 2, root, "g1", vol(2 * i), b if i else a, tie or i < n // 2 - 1)
        return root
    third = []                                          # the triangle under the stabs: (tick, ticks, key)
    pairs = lambda i: {s: (l, k, k2) for (s, l, k, _), (s2, l2, k2, _) in zip(N[i][::2], N[i][1::2]) if s == s2}
    gtr, stab = pairs(GTR), pairs(STAB)
    # opening hits: the MIDI's line, an octave below on pulse 2
    run = [(0, 2), (2, 2), (4, 2), (6, 6)] + [(6 * s, 12) for s in (2, 5, 7, 10)]
    for (t, n), (s, l, k, v) in zip(run, N[HITS]): put(0, t, n, k, "hit"); put(1, t, n, k - 12, "hit")
    bass = [(int(s), min(math.ceil(l), int(nx[0] - s)), k) for (s, l, k, v), nx in zip(N[BASS], N[BASS][1:] + [(STEPS,)])]
    onsets = sorted(s for s, l, k in bass)
    for s, l, k in bass:
        if s < INTRO:                                   # the build: louder, brighter, then a second octave
            put(1, s * T, l * T, k + 12, f"b{0 if s < 28 else 1 if s < 56 else 2}", top(s))
            if s >= 28: put(0, s * T, l * T, k + 24, f"b{0 if s < 56 else 1}", top(s) - 3)
        elif MID2 <= s < SOLO: shape(0, s * T, min(l, SOLO - s) * T, k + 12, top(s), (2, 2, 1), 6, vib=l > 2)
    def beat(s0, s1, v):
        """volume(tick) for a chord from s0: struck again, louder, with every bass note, then fading"""
        on = [x for x in onsets if s0 <= x < s1] or [s0]
        def f(t):
            j = t - max([(x - s0) * T for x in on if (x - s0) * T <= t] or [0])
            return v - min(6, j // 3) if j < 21 else v - 6 + min(2, (j - 18) // 6)
        return f
    def guitar(q, s, l, k, v, vib=True, **kw):
        n = round(max(1, l) * T); d = (2, 1, 1) if q else (1, 0, 0)
        if l == 3 and k % 12 in (10, 5) and q:           # the riff's off-key note is pushed up into place
            put(q, s * T, 2, k - 2, "scoop", v - 1, tie=True); put(q, s * T + 2, 4, k, "bend", v, tie=True); shape(q, s * T + 6, n - 6, k, v - 1, (1, 1, 1), vib=vib)
        else: shape(q, s * T, n, k, v, d, vib=vib and l >= 3)
    for s, (l, lo, hi) in sorted(gtr.items()):
        if MID <= s < KEYUP:
            f = beat(int(s), int(s + l), top(s)); d = (0, 1, 2, 1)[int(s - MID) // 16 % 4]
            if s < MID2:                                # one note a channel
                for q, k, dq in ((1, lo, 1), (0, hi, d)):
                    for i in range(0, 96, 3): put(q, s * T + i, 3, k, f"g{dq}", f(i) + ramp(i, 0, 96, 0, 1.4), tie=i < 93)
            else: two(1, s * T, round(l * T), (lo, hi), d, lambda t: f(t) + ramp(t, 0, 96, 0, 1))
            continue
        v = top(s) - (0 if l >= 2 else 1 if s + 1 in gtr else 0)
        inside = [x for x in stab if s <= x < s + l]
        guitar(1, s, l, lo, v)
        if not inside: guitar(0, s, l, hi, v - 1); continue
        assert inside[0] == s
        for x, nx in zip(inside, inside[1:] + [s + l]):
            sl, a, b = stab[x]; n = 8 if sl > 1 else 6; rest = round((nx - x) * T) - n
            root = stabbed(x * T, n, a, b, lambda t: 15 - t // 4, tie=rest > 0 and a == hi); third.append((x * T, n, a))
            if rest > 0: third.append((x * T + n, rest, hi))
            if rest > 0: shape(0, x * T + n, rest, root if a == hi else hi, 11, (0, 0, 0), 6, hi if a == hi else None)
    for x, (sl, a, b) in stab.items():                  # stabs in the first guitar's gaps
        if not any(s <= x < s + l for s, (l, _, _) in gtr.items()): stabbed(x * T, 6, a, b, lambda t: 15 - t // 3); third.append((x * T, 6, a))
    # the lead: notes of one or two sixteenths warble an octave up and down, long ones follow the bends
    def bend(t): return ([0] + [b for a, b in B[LEAD] if a <= t + .001])[-1]
    strikes = {s for s, l, k, v in N[LEAD]}
    for s, l, k, v in N[LEAD]:
        if l <= 2:
            for i in range(3 * int(l)): put(0, s * T + 2 * i, 2, k, "g1", 15 - (i >= 3), (k + 12, k, k - 12)[i % 3], i < 3 * l - 1)
            continue
        marks = [(j, bend(s + j)) for j in range(int(l)) if bend(s + j) < -5 and (j == 0 or bend(s + j) < bend(s + j - .1) - 3)
                 or bend(s + j) > -.5 and -1.5 < bend(s + j + .25) < -.9]
        t0 = s * T; pos = 0; cells = []; err = 0        # cells: tick, length, note, style, volume, heard, detune
        def hold(a, b):
            """in tune: detune picks the period around a vibrato that widens to 35 cents, the rounding error carried on"""
            nonlocal err
            i = a
            while i < b:
                m = 2 if b - i != 3 else 3
                want = per(k + min(.35, .1 + (i - a) / 60) * math.sin(2 * math.pi * (i - a) / 10)) - 1 - reg(k); d = round(want + err); err += want - d
                last = max(x for x in [0] + [j * T for j, _ in marks] if x <= i)
                cells.append((i, m, k, "g1" if i - last < 30 else "g2", 15 - min(4, (i - last) // 8), k, d)); i += m
        if marks and marks[0][0] == 0 and marks[0][1] < -5:
            up = 12 if marks[0][1] < -11 else 6; marks.pop(0)
            cells += [(0, 2, k - up, "g0", 15, None, None), (2, up + 4, k, "rise", 15, None, None)]; pos = up + 6
        for j, b in marks + [(int(l), 0)]:
            t = j * T
            if t > pos: hold(pos, t)
            if j < l and b > -5: cells.append((t, 3, k, "g1", 15, k - 1, None)); pos = t + 3; continue
            if j < l: cells += [(t + 2 * i, 2, k, "g0", 15, h, None) for i, h in enumerate((k - 6, k - 4, k - 2))]; pos = t + 6
        for i, (t, n, m, st, v2, h, d) in enumerate(cells): put(0, t0 + t, n, m, st, v2, h, i < len(cells) - 1, d)
    # echoes of the last note in the riff's stops
    for q in (0, 1):
        ev = sorted(P[q])
        for a, b in zip(ev, ev[1:] + [(STEPS * T, 0, 0, "")]):
            t = a[0] + a[1]
            if INTRO * T <= t < STEPS * T and b[0] - t >= 18:
                k = int(a[3].split("@")[1]) if "@" in a[3] else a[2]
                for i, v in enumerate((8, 6, 4) if q else (7, 5, 3)):
                    if t + 6 * i + 9 <= b[0]: put(q, t + 6 * i + 3, 6, k, "echo", v)
    # triangle: the stabs' lower note and the guitar's fifth, else the bass an octave up, cut by the drums' pitch drops
    drop = {}
    for s, l, k, v in N[KICK]: drop[s] = (57, 45, 38)
    for s, l, k, v in N[SNARE]:
        if s % 1 == 0: drop[s] = (64, 57) if v >= 85 else (66 - int(s) % 4 * 4,)
    for s, l, k, v in N[HITS]:
        if s >= 2: drop[s] = (k - 12, k - 24, k - 24, k - 24, k - 24)
    note = {}
    for s, l, k in bass:
        for j in range(s, s + l): note[j] = (k, s)
    third = sorted((round(t), round(n), k) for t, n, k in third); busy = {j for t, n, k in third for j in range(t // T, -(-(t + n) // T))}
    tri = []; s = 0; kicks = {n[0] for n in N[KICK]}
    for i, (t, n, k) in enumerate(third):
        if i and third[i - 1][2] == k and third[i - 1][0] + third[i - 1][1] == t and t // T not in drop: tri[-1] = (tri[-1][0], tri[-1][1] + n, k, "gtr"); continue
        if t % T == 0 and t // T in drop: tri.append((t, 2, thump(note.get(t // T, (k,))[0], t // T not in kicks, 0)[0], "drum")); t += 2; n -= 2
        tri.append((t, n, k, "gtr"))
    while s < STEPS:
        if s in busy: s += 1; continue
        d = drop.get(s, ()); own = note.get(s); e = s + max(1, math.ceil(len(d) / 3))
        while own and e < STEPS and e not in drop and e not in busy and note.get(e) == own: e += 1
        if own and e == s + 1: d = d[:2]                # leave a short bass note audible
        tri += [(s * T + 2 * i, 2, m, "drum") for i, m in enumerate(d)]
        t, n = s * T + 2 * len(d), (e - s) * T - 2 * len(d)
        if own and n > 0: tri.append((t, n, own[0] + 12, "bass"))
        s = e
    tri.sort()
    low = [(s * T, l * T - (2 if l > 1 else 0), k) for s, l, k in bass]      # samples
    # noise: the MIDI's drums; from 114 hats on the sixteenths between them, accented with the bass
    noise = []; at = {i: {s: v for s, l, k, v in N[i]} for i in (RIDE, SNARE, KICK, SOFT)}
    def hit(t, n, p, st, vol): noise.append((round(t), n, p, f"{st}^{max(2, min(15, round(vol))) - NOISE[st][3]}"))
    ring = 0; crash = (0, INTRO, 130, 188, MID, MID2, SOLO, 438, KEYUP, 560)
    for h in range(2 * STEPS):
        s = h / 2; t = s * T; f = min(0, round(top(s) - 15) // 2) if s >= 14 else 0; sn = at[SNARE].get(s, 0); roll = s % 1 or s + .5 in at[SNARE]
        hat = (8 if s in onsets else 5) + f
        if s in crash: hit(t, 2, 2, "kick", 15); hit(t + 2, 4 * T - 2, 13, "crash", 14); ring = s + 4
        elif s in (2, 5, 7, 10): hit(t, 3, 13, "snap", 14); hit(t + 3, 9, 11, "snare", 12)
        elif sn and roll: hit(t, 3, 11 + (s % 2 >= 1), "snare", 15 * sn / 100)
        elif sn: hit(t, 2, 13, "snap", 15 * sn / 100); hit(t + 2, 4 if s + 1 in at[SNARE] else 10, 10, "snare", 14 * sn / 100)
        elif s % 1 or s < ring and s not in at[KICK]: continue
        elif s in at[KICK]: hit(t, 3, 2, "kick", 15); hit(t + 3, 3, 14, "ride", 8 + f)
        elif s in at[SOFT]: hit(t, 3 if s >= 114 else 6, 5, "soft", 4 + 6 * at[SOFT][s] / 52 + f); s >= 114 and hit(t + 3, 3, 15, "hat", hat)
        elif s in at[RIDE]: hit(t, 6, 14, "ride", 9 + f)
        elif s >= INTRO and s + 1 not in at[SNARE] and (s + 1 in at[KICK] or s in gtr and s >= KEYUP): hit(t, 6, 13, "open", 10 + f)
        elif s >= INTRO and not s < 130 and not MID <= s < MID2: hit(t, 6, 15, "hat", hat)
    noise.sort(); noise = [(t, min(n, noise[i + 1][0] - t) if i + 1 < len(noise) else min(n, STEPS * T - t), p, st) for i, (t, n, p, st) in enumerate(noise)]
    return dict(p1=sorted(P[0]), p2=sorted(P[1]), tri=tri, noise=noise, bass=low)

PAGES = [(0x4C, 0xB1), (0x43, 0xA0), (0x43, 0xB0), (0x48, 0xB6)]      # song $C100/$D000/$E000/$F000 -> (bank, window page)
ROM_BASE, ROM_HEADER, ROM_OUT = 0xC100, 0x9B8C, Path("hack/gen/music_mmz3_boss.asm")
BASS_AT = (0x4D, 0xB600)

def rom_data(events):
    """The song as the ROM's boss theme: hack/music_ste.asm's Fortress_Read ($60B3 = 6) reads it page by page."""
    old = SA.BASE; SA.BASE = ROM_BASE
    blob, starts = SA.encode(events, PULSE, TRI, NOISE, TEMPO, INTRO, LOOP, "MMZ3 boss (ROM)", bar=12, span=64); SA.BASE = old
    L = ["; generated from the untracked MIDI by tools/mmz3_boss.py (MMZ3_BOSS_MID) - do not edit",
         f"define MMZ3_HEADER_HI ${ROM_HEADER >> 8:02X}", f"define MMZ3_HEADER_LO ${ROM_HEADER & 255:02X}"]
    def db(raw): L.extend("  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]) for i in range(0, len(raw), 16))
    L += ["bank $1E", f"org ${ROM_HEADER:04X}"]; db([0] + [b for a in starts for b in (a >> 8, a & 255)])
    room = (0xF00, 0x1000, 0x1000, 0xA00); at = 0
    for (bank, page), n in zip(PAGES, room):
        L += [f"bank ${bank:02X}", f"org ${page:02X}00"]; db(blob[at:at + n]); at += n
    assert at >= len(blob), len(blob)
    L += SA.dmc_bass.emit("MMZ3", ROM_HEADER, *BASS_AT, events["bass"], STEPS * T, INTRO * T)
    ROM_OUT.write_text("\n".join(L) + "\n"); print(ROM_OUT, len(blob), "bytes")

def main():
    if not os.environ.get("MMZ3_BOSS_MID"): print("MMZ3 boss theme: retaining generated data (set MMZ3_BOSS_MID)"); return
    rom_data(arrange(*midi_notes(os.environ["MMZ3_BOSS_MID"])))

if __name__ == "__main__": main()
