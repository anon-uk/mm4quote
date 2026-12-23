"""Straight Ahead for MM4's sound driver, arranged from the user's MIDI (sequenced by King
Meteor; 13 parts, 160 BPM) -> hack/gen/straight_ahead.asm: track $08, stages 8-11.
The MIDI plays a 48-bar song (72 s) twice and fades; the arrangement loops those 48 bars.
Fifth version (user, 2026-12-22: "mix v2 and v3 fully", "not layered", after a fourth that went
from version 3 to version 2 inside each section): one arrangement, each part from one version all
the way through. Lead and rhythm are version 2's, chords and backing version 3's.
Sixth (user, 2026-12-22: "fix all the custom tracks", "allow the fifth channel from now on for all tracks"): the same
arrangement with the bass on the sample channel; the triangle plays the chord notes that used to share pulse 2.
  pulse 1   (v2) guitar chords with a slide into each long one, then its top note sung with vibrato
            (bars 2, 6) or a 3+3+2+3+3+2 chug; the verse's
            top line with dotted-eighth echoes and the brass riff answering in bars 20/28; the
            chorus melody an octave up, with the MIDI's bends as slides, and vibrato
  pulse 2   (v3) only the MIDI's parts: the brass's upper note, then both notes of its echo (the MIDI's
            echoes are one sixteenth late at about a third of the level); the second note of each charang
            chord, then the low brass drone; in the chorus the brass, then the root of the electric
            bass's chords alternating with the melody's echo (up an octave with the melody)
  triangle  the brass's lower note, the lowest note of each charang chord, the fifth of the electric bass's
            chords; a thump in the key under kicks and snares (not under the chorus's brass), toms in the fills
  samples   (v2) bass an octave up (31-78 Hz as written), 16th notes in the chorus, short in the verse
  noise     (v2) two-part snare, ghosted hats, a crash per section, a fill every 8 bars; on a kick
            step the hat or ride bell follows the kick (v3)
Dynamics (user: "It shouldn't sound flat"; before, all sections were within 0.4 dB): dynamics()
sets the level (strong intro, verse pulled back, full chorus) with a crescendo into each, accents the brass 3+3+2
style and eases passing notes; long chorus notes swell and change duty; the bass is staccato in
the verse. Two-note chords alternate every 3 ticks inside one tied note.
Not in the MIDI: the chugs, answers, dotted echoes, 16th notes in the bass, fills, ghost hats, some crashes.
    STRAIGHT_AHEAD_MID=song.mid python3 -I tools/straight_ahead.py
"""
import os, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import music, dmc_bass
from strike_the_earth import encode_channel

OUT = Path("hack/gen/straight_ahead.asm")
BASE, ROOM = 0xC000, 0x3F00
HEADER, PAGES = 0x9B70, [(0x56, 0xB000), (0x58, 0xB000), (0x5B, 0xB000), (0x79, 0xB000)]     # hack/music_ste.asm Fortress_Banks/Pages
BASS_AT = (0x49, 0xAFF6)
STEPS, T = 48 * 16, 6                        # sixteenths; driver ticks per sixteenth
TEMPO = 0x0111                               # 24 ticks per 22.5 frames = 160 BPM
GTR, BRASS, CHARANG, SAW, BASS, EBASS, DRUMS = 3, 5, 7, 12, 1, 11, 10

def midi_notes(path):
    """-> {track: [(start, length, key)]}, {track: [(time, bend)]} in sixteenths"""
    d = Path(path).read_bytes(); assert d[:4] == b"MThd"
    n, div = struct.unpack(">HH", d[10:14]); p = 14; S = div / 4; N = {}; B = {}
    for i in range(n):
        end = p + 8 + struct.unpack(">I", d[p + 4:p + 8])[0]; p += 8; t = st = 0; on = {}; N[i] = []; B[i] = []
        def var():
            nonlocal p; v = 0
            while True:
                b = d[p]; p += 1; v = v << 7 | b & 127
                if b < 128: return v
        while p < end:
            t += var(); b = d[p]
            if b >= 0xF0:
                p += 2 if b == 0xFF else 1; k = var(); p += k; continue
            if b & 128: st = b; p += 1
            a = d[p]; two = st >> 4 not in (12, 13); v = d[p + 1] if two else 0; p += 1 + two
            if st >> 4 == 9 and v: on.setdefault(a, []).append(t)
            elif st >> 4 in (8, 9) and on.get(a): s = on[a].pop(0); N[i].append((s / S, (t - s) / S, a))
            elif st >> 4 == 14: B[i].append((t / S, (a | v << 7) - 8192))
        N[i].sort(); p = end
    return N, B

def chords(notes):
    """[(start, length, [keys low..high])] of the 48 bars"""
    d = {}
    for s, l, k in notes:
        if s < STEPS: d.setdefault(int(s), {})[k] = int(l)
    return [(s, max(c.values()), sorted(c)) for s, c in sorted(d.items())]

def pulse(i, v, d, g=0xF0, slide=0): return (8, i, 7, v, 0x18, d << 6, 6, g, 0x0D, slide, 0x0C, 0)
# name + "~" = tied into the next event (no new attack): vibrato, swells and duty changes in a note
PULSE = {"gtr": pulse(0x3A, 15, 2), "gtr2": pulse(0x3A, 13, 2), "gtr3": pulse(0x3A, 12, 2), "cha": pulse(0x1A, 15, 1), "chavib": pulse(0x0C, 15, 1), "echo1": pulse(0x00, 6, 1), "echo2": pulse(0x00, 3, 1),
         "scoop": pulse(0x3A, 13, 1), "slide": pulse(0x3A, 15, 1, 0xF0, 40), "saw": pulse(0x1A, 15, 1), "sawlong": pulse(0x3A, 15, 1), "sawvib": pulse(0x29, 13, 2), "swell": pulse(0x29, 15, 1), "tail": pulse(0x29, 12, 2),
         "brass": pulse(0x1A, 12, 1), "brecho": pulse(0x00, 4, 1),
         # the intro: the riff opens up from a thin to a full duty; the guitar slides into its chords and sings
         "brass0": pulse(0x1A, 14, 0), "brass1": pulse(0x1A, 14, 1), "brass2": pulse(0x1A, 14, 2),
         "gscoop": pulse(0x3A, 14, 2), "gslide": pulse(0x3A, 15, 2, 0xF0, 40), "gvib": pulse(0x29, 12, 2), "gswell": pulse(0x29, 15, 1),
         "comp": pulse(0x1A, 13, 2), "comp2": pulse(0x1A, 11, 2), "comp3": pulse(0x1A, 9, 2),
         "drone": pulse(0x00, 6, 1), "ebass": pulse(0x1A, 11, 2), "sawecho": pulse(0x00, 6, 1),
         # version 2's extras
         "chug": pulse(0x1A, 15, 1, 0xC0), "answer": pulse(0x1A, 12, 0), "answer-echo": pulse(0x00, 5, 0),}
TRI = {"voice": (6, 0xF0), "drum": (6, 0xE0)}
# drum instruments whose release reaches silence (others hiss on between hits): $07 6 frames, $1A 9, $03 22, $09 11, $17 5
NOISE = {k: (8, i, 7, v, 6, 0x50) for k, i, v in (("kick", 0x17, 15), ("snap", 0x1A, 15), ("snare", 0x1A, 13), ("crash", 0x03, 12),
         ("open", 0x09, 8), ("hat", 0x17, 7), ("bell", 0x09, 9), ("openc", 0x09, 10), ("ghost", 0x17, 4),
         ("fill0", 0x1A, 9), ("fill1", 0x1A, 11), ("fill2", 0x1A, 13), ("fill3", 0x1A, 15))}
DRUM = {57: ("crash", 13), 49: ("crash", 12), 55: ("crash", 14), 38: ("snare", 10), 36: ("kick", 2), 46: ("open", 13),
        51: ("open", 14), 53: ("open", 14), 42: ("hat", 15), 44: ("hat", 15)}      # driver pitch = 16 - noise period
INTRO2, VERSE, VERSE2, CHORUS, CHORUS2 = 128, 256, 384, 512, 640
FILLS = {7, 15, 23, 31, 39, 47}                                    # bars (from 0) whose last beat is a fill

def thump(k, snare, long):
    """a drum's pitch drop in the key: octaves of the bass note k; one pitch before a note, two in a rest"""
    r = 40 + (k - 40) % 12
    return ((r + 24, r + 12) if snare else (r + 12, r)) if long else (r + 12,) if snare else (r,)

def arrange(N, B):
    gtr, brass, cha, saw, ebs = (chords(N[i]) for i in (GTR, BRASS, CHARANG, SAW, EBASS))
    def cycle(out, t, n, keys, st):
        """two notes of a chord alternating every 3 ticks inside one tied note: the driver keeps the
        pitch of a tied note, so the detune command ($0C) moves it, and nothing is struck again.
        A long chord decays by volume steps (st, st2, st3); a new attack on each bar line."""
        per = lambda k: 1789773 / (16 * 440 * 2 ** ((k - 69) / 12))
        base = min(range(min(keys), max(keys) + 1), key=lambda m: max(abs(per(k) - per(m)) for k in keys))
        for i in range(n // 3):
            q = 3 * i // (4 * T); k = keys[i % len(keys)]; d = round(per(k) - per(base)); assert abs(d) < 128, keys
            last = i == n // 3 - 1 or (t + 3 * i + 3) % (16 * T) == 0
            v = st + ("" if not q or st not in ("gtr", "comp") else "2" if q == 1 else "3")
            out.append((t + 3 * i, 3, base, f"{v}@{k}@{d}" + ("" if last else "~")))
    def held(out, s, l, k, st, vib, after=3):
        """a note that starts straight and opens into vibrato (never joined on a bar line)"""
        if l <= after: out.append((s * T, l * T, k, st)); return
        if (s + after) % 16 == 0: after += 1
        out += [(s * T, after * T, k, st + "~"), ((s + after) * T, (l - after) * T, k, vib)]
    voice = []                                          # the triangle's notes: (step, steps, key)
    p1 = []; p2 = []; use1 = [False] * STEPS; use2 = [False] * STEPS
    def take(use, s, l):
        for j in range(s, min(STEPS, s + l)): use[j] = True
    def fill(out, use, s, l, k, st):
        """k on the free sixteenths of s..s+l, joined within a bar"""
        j = s; end = min(s + l, STEPS)
        while j < end:
            if use[j]: j += 1; continue
            e = j + 1
            while e < end and not use[e] and e % 16: e += 1
            out.append((j * T, (e - j) * T, k, st)); take(use, j, e - j); j = e
    # intro: guitar chords, top note first; their low E flat is the bass's
    for s, l, c in gtr:
        if s >= VERSE: break
        two = [c[-1], c[-2]]; take(use1, s, l); bar = s - s % 16 + 16
        if l < 16: cycle(p1, s * T, l * T, two, "gtr"); continue
        # a long chord: slide into it, let it ring to the bar line, then sing its top note or chug
        p1 += [(s * T, 3, c[-1] - 2, "gscoop"), (s * T + 3, 2 * T - 3, c[-1], "gslide")]
        ring = min(bar, s + 6) if s >= INTRO2 else bar
        if ring > s + 2: cycle(p1, (s + 2) * T, (ring - s - 2) * T, two, "gtr")
        for j in range(ring, bar, 2): cycle(p1, j * T, T, two, "chug")
        if bar // 16 in (1, 5):
            p1 += [(bar * T, 6 * T, c[-1], "gvib~"), ((bar + 6) * T, 6 * T, c[-1], "gswell~"), ((bar + 12) * T, 4 * T, c[-1], "gvib")]
        else:
            for j in (0, 3, 6, 8, 11, 14): cycle(p1, (bar + j) * T, T, two, "chug")
    # verse: top line on pulse 1; the next two notes of the chord on pulse 2 (the triangle has its E flats)
    for i, (s, l, c) in enumerate(cha):
        if i + 1 < len(cha): l = min(l, cha[i + 1][0] - s)
        held(p1, s, l, c[-1], "cha", "chavib"); take(use1, s, l)
        if len(c) > 1:
            n = max(l, 4) if len(c) == 3 and c[-1] == 63 and s % 16 == 0 else l
            cycle(p2, s * T, n * T, [c[-2], c[-3]] if len(c) > 3 else [c[-2]], "comp"); take(use2, s, n)
            if len(c) > 2: voice.append((s, n, c[0]))
    # brass: riff (two notes), its echo; the verse's low drone and its echo
    for s, l, c in brass:
        if l == 1:
            voice.append((s, 1, c[0])); cycle(p2, s * T, T, [c[-1]], f"brass{(0, 1, 2, 1, 0, 1, 2, 2)[s // 32]}" if s < VERSE else "brass"); cycle(p2, (s + 1) * T, T, [c[-1], c[0]], "brecho"); take(use2, s, 2)
    riff = {s: c for s, l, c in brass if 16 <= s < 32}
    for bar in (19, 27):                                # the riff answers where the lead rests
        for s, c in riff.items():
            e = bar * 16 + s - 16
            cycle(p1, e * T, T, [c[-1], c[0]], "answer"); cycle(p1, (e + 1) * T, T, [c[-1], c[0]], "answer-echo"); take(use1, e, 2)
    for s, l, c in cha:                                 # dotted-eighth echoes where the lead is silent
        for d, st in ((3, "echo1"), (6, "echo2")):
            e = s + l - 1 + d
            if e < CHORUS and not any(use1[s + l:e + 1]): p1.append((e * T, T, c[-1], st))
    for s, l, c in brass:
        if l > 1: fill(p2, use2, s, l, c[-1], "drone")
    # chorus melody
    scoops = {round(t) for t, v in B[GTR] if v == -8192}; tune = {}
    for s, l, c in saw:
        k = c[-1] + 12; l = min(l, STEPS - s)
        for j in range(s, s + l): tune[j + 1] = k
        at0 = 0
        if s in scoops and l >= 6:                      # the MIDI bends up two semitones into it
            p1 += [(s * T, 3, k - 2, "scoop"), (s * T + 3, 4 * T - 3, k, "slide~")]; at0 = 4
        # long notes: straight, then vibrato, a swell, a tail (joins never on a bar line)
        marks = [(at0, "sawvib" if at0 else "sawlong" if l > 3 else "saw")] + [(m, st) for m, st in ((3, "sawvib"), (6, "swell"), (l - 2, "tail"))
                 if m > at0 and m < l - 1 and (m != l - 2 or l >= 10)]
        marks = sorted({m + ((s + m) % 16 == 0): st for m, st in marks}.items()) if not (s % 16 == 0 and at0 == 0) else marks
        for (m, st), e in zip(marks, [m for m, _ in marks[1:]] + [l]):
            p1.append(((s + m) * T, (e - m) * T, k, st + ("~" if e < l else "")))
    riffs = {v[0] for v in voice}
    for s, l, c in ebs:                                 # where the brass rests: the bass chord's root and the melody's echo; the triangle has its fifth
        voice += [(s + 1, 1, c[0])] if s in riffs else [(s, 2, c[0])]
        if not use2[s]: fill(p2, use2, s, 1, c[-1], "ebass")
        if not use2[s + 1]: fill(p2, use2, s + 1, 1, tune[s + 1], "sawecho")
    p1.sort(); p2.sort()
    # drums per sixteenth
    at = {}
    for s, l, k in N[DRUMS]:
        if s < STEPS: at.setdefault(int(s), set()).add(k)
    for s in (0, INTRO2, VERSE, VERSE2, CHORUS, CHORUS2): at[s].add(57)
    fills = {b * 16 + 12 + i: i for b in FILLS for i in range(4)}
    # samples: the bass; triangle: its notes, the drums' thumps before them or in its rests
    bass = []; root = {}
    for s, l, k in N[BASS]:
        if s >= STEPS: continue
        s = int(s); root[s] = root[s + 1] = k
        for q, n in [(s, 1), (s + 1, 1)] if s in fills or (s >= CHORUS or 192 <= s < VERSE) and s % 4 == 2 else [(s, int(l))]:
            bass.append((q * T, n * T if s >= CHORUS or s < VERSE or n == 1 else 10 if s % 4 == 0 else 8, k + 12))
    tri = []; voice.sort(); held = {s: (l, k) for s, l, k in voice}; start = 0
    for s in range(STEPS):
        ks = at.get(s, ()); drum = 38 in ks or 36 in ks; t = max(start, s * T); hit = 0
        if s in fills:
            tri += [(s * T + 2 * i, 2, m, "drum") for i, m in enumerate([(69, 62), (65, 58), (62, 53), (57, 50)][fills[s]])]; start = s * T + 4; continue
        if s in held:
            l, k = held[s]; end = next(((x) * T for x in range(s + 1, s + l + 2) if x in held or x in fills), (s + l + 1) * T)
            if drum and not (s >= CHORUS and s + 1 in held): tri.append((t, 2, thump(root[s], 38 in ks, 0)[0], "drum")); hit = 2
            n = min(l * T, end - t - hit); tri.append((t + hit, n, k, "voice")); start = t + hit + n
        elif drum and s * T >= start: tri += [(s * T + 2 * i, 2, m, "drum") for i, m in enumerate(thump(root[s], 38 in ks, 1))]
    noise = []; ring = 0
    for s in range(STEPS): at.setdefault(s, set())
    for s, ks in sorted(at.items()):
        if s in fills: noise.append((s * T, T, 10 + fills[s] % 2, f"fill{fills[s]}")); continue
        crash = [DRUM[k] for k in ks if DRUM[k][0] == "crash"]
        if crash: noise.append((s * T, 4 * T, crash[0][1], "crash")); ring = s + 3; continue
        if 38 in ks: noise += [(s * T, 2, 13, "snap"), (s * T + 2, 4, 10, "snare")]
        elif 36 in ks: noise += [(s * T, 3, 2, "kick"), (s * T + 3, 3, 15, "bell" if 53 in ks else "hat")]
        elif s < ring: continue                         # a crash rings over the next hats
        elif 46 in ks: noise.append((s * T, T, 14 if 51 in ks else 13, "openc" if s >= CHORUS else "open"))
        else: noise.append((s * T, T, 15, "hat" if ks else "ghost"))
    noise = [(t, min(n, noise[i + 1][0] - t) if i + 1 < len(noise) else n, p, st) for i, (t, n, p, st) in enumerate(noise)]
    return dict(p1=dynamics(p1), p2=dynamics(p2), tri=tri, noise=dynamics(noise), bass=bass)

def dynamics(ev):
    """volume offsets written into the style names: name^offset[@heard note@detune][~]"""
    out = []
    for t, n, k, st in ev:
        s = t // T; name = st.rstrip("~").split("@")[0]
        d = (0, -1, -1, 0, -1, -1, 0, 0)[s // 32] if s < VERSE else -2 if s < CHORUS else 0
        for end, up in ((INTRO2, 1), (VERSE, 1), (VERSE2, 1), (CHORUS, 3), (STEPS, 0)):
            if end - 16 <= s < end: d = min(1, d + up * (s % 16 // 4 + 1) // 4)     # crescendo over the last bar
        if name.startswith("brass") or name == "answer": d += 2 if s % 16 in (0, 6, 12) else -1
        if name == "saw" and n <= 2 * T: d -= 1 + (s % 4 != 0)
        if name in ("brecho", "drone", "sawecho", "echo1", "echo2", "answer-echo", "ghost"): d = -(-d // 3) if d > 0 else -(-d // 3)
        if name == "chug" and s % 16 not in (0, 6, 14): d -= 2
        if name.startswith("fill"): d = min(0, d + 2)
        out.append((t, n, k, st.replace(name, f"{name}^{d}", 1)))
    return out

class Channel(music.Channel):
    """adds ties between events (style name ending in ~) and lengths of 2, 4, 8 and 16 ticks (triplets)"""
    TRIPLETS = (2, 4, 8, 16)                            # which is tried first; a piece shorter than a frame makes its channel late
    def __init__(self, kind): super().__init__(kind); self.tied = False
    def note(self, pitch, ticks):
        parts = []
        if ticks % 3:                                   # one triplet length, the rest in ordinary ones
            t = next(t for t in ((ticks,) if ticks in (2, 4, 8, 16) else self.TRIPLETS) if t <= ticks and (ticks - t) % 3 == 0)
            parts = [({2: 1, 4: 2, 8: 3, 16: 4}[t], None)]; ticks -= t
        parts += music.split_ticks(ticks)
        on = bool(pitch) and str(self.style).endswith("~")
        for i, (code, dot) in enumerate(parts):
            want = on or bool(pitch) and i < len(parts) - 1
            if want != self.tied: self.cmd(1); self.tied = want
            if dot is None: self.cmd(0, code << 5 | pitch, 0)
            else:
                if dot: self.cmd(2)
                self.cmd(code << 5 | pitch)

def style(styles, st):
    """name[^volume offset][@heard note@detune][~] -> the driver commands"""
    n = st.rstrip("~").split("@"); name, _, dv = n[0].partition("^"); v = list(styles[name])
    if dv: i = v.index(7, 2); v[i + 1] = max(2, min(15, v[i + 1] + int(dv)))
    return tuple(v[:-1]) + (int(n[2]) & 255,) if len(n) > 1 else tuple(v)

def encode(parts, pulse_=None, tri_=None, noise_=None, tempo=TEMPO, intro=0, loop_=STEPS, label="Straight Ahead", **kw):
    """-> (song bytes, channel starts); also used by tools/last_cave.py with its own styles"""
    styles = {**(pulse_ or PULSE), **(tri_ or TRI), **(noise_ or NOISE)}
    for st in {e[3] for n in ("p1", "p2", "tri", "noise") for e in parts[n]}: styles[st] = style(styles, st)
    music.DIFF_STYLES = True; old = music.Channel; music.Channel = Channel; blob = []; starts = []
    for name, kind in (("p1", "pulse"), ("p2", "pulse"), ("tri", "tri"), ("noise", "noise")):
        ev = parts[name]
        assert all(a[0] + a[1] <= b[0] for a, b in zip(ev, ev[1:])), name
        assert not any(e[3].endswith("~") and e[0] + e[1] in (intro * T, (intro + loop_) * T) for e in ev), "tie at a loop point"
        setup = [4, 0] + ([5, tempo >> 8, tempo & 255, 10, 0] if name == "p1" else [8, 0] if name == "tri" else [])
        raw, loop = encode_channel(kind, setup, ev, styles, intro=intro, loop=loop_, **kw)
        start = BASE + len(blob); starts.append(start); skip = False
        for x in list(raw) + [0x16, ("J", loop), 0]:
            if skip: skip = False
            elif isinstance(x, tuple): blob += [(start + x[1]) >> 8, (start + x[1]) & 255]; skip = True
            else: blob.append(x)
        print(f"{label} {name}: {len(ev)} notes, {BASE + len(blob) - start} bytes")
    music.DIFF_STYLES = False; music.Channel = old
    assert len(blob) <= ROOM, len(blob)
    return blob, starts

def rom(path, name, blob, starts, header, pages, bass_at, bass, end, loop, note):
    """The song as asm for the ROM: channel starts at `header` in bank $1E, the song in 4 KB pages of `pages` ($C000 up, read by
    hack/music_ste.asm's Fortress_Read), its bass line for hack/dmc_bass.asm at bass_at = (bank, address)."""
    L = [f"; {note} - do not edit"]
    def db(raw): L.extend("  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]) for i in range(0, len(raw), 16))
    L += ["bank $1E", f"org ${header:04X}"]; db([0] + [b for a in starts for b in (a >> 8, a & 255)])
    assert len(blob) <= 0x1000 * len(pages), len(blob)
    for i in range(0, len(blob), 0x1000): bank, page = pages[i >> 12]; L += [f"bank ${bank:02X}", f"org ${page:04X}"]; db(blob[i:i + 0x1000])
    L += dmc_bass.emit(name, header, *bass_at, bass, end, loop)
    Path(path).write_text("\n".join(L) + "\n"); print(path, len(blob), "bytes")

def main():
    if not os.environ.get("STRAIGHT_AHEAD_MID"): print("Straight Ahead: retaining generated data (set STRAIGHT_AHEAD_MID)"); return
    ev = arrange(*midi_notes(os.environ["STRAIGHT_AHEAD_MID"])); blob, starts = encode(ev)
    rom(OUT, "AHEAD", blob, starts, HEADER, PAGES, BASS_AT, ev["bass"], STEPS * T, 0, "generated from the untracked MIDI by tools/straight_ahead.py (STRAIGHT_AHEAD_MID)")

if __name__ == "__main__": main()
