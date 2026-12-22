"""Straight Ahead for MM4's sound driver, arranged from the user's MIDI (sequenced by King
Meteor; 13 parts, 160 BPM) -> build/audio/straight_ahead.nsf. Not in the game (user, 2026-12-22:
NSF and MP3 only for now); the encoded song is in MM4's format, so it can be added later.
The MIDI plays a 48-bar song (72 s) twice and fades; the arrangement loops those 48 bars.
Second version (user, 2026-12-22: the first "sounds too flat"):
  pulse 1   the lead. Intro: guitar chords strummed as fast arpeggios, chugging in bars 9-16.
            Verse: chord stabs, dotted-eighth echoes in the gaps, the intro riff answering in bars
            20/28. Chorus: the melody an octave up (the MIDI's is under its own riff), the MIDI's
            bends as real slides, vibrato and a new duty once a long note has settled
  pulse 2   brass riff; the rest of each verse chord; 16th arpeggios of the harmony in the gaps
            (louder in the second half); a third under the melody in the second half of the chorus
  triangle  bass an octave up; every kick and snare starts with a two-step pitch drop; toms in
            the fills; 16th-note octaves in the chorus
  noise     two-part snare, accented and ghosted hats, crash per section, a fill every 8 bars
Not in the MIDI: the chugs, answers, gap arpeggios, thirds, ghost hats, fills, some crashes.
    STRAIGHT_AHEAD_MID=song.mid python3 -I tools/straight_ahead.py
"""
import os, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import music
from strike_the_earth import encode_channel

OUT = Path("build/audio/straight_ahead.nsf")
BASE, ROOM = 0xC000, 0x1FF0
TRACK, HEADER = 0x00, 0x8D09                 # the header slot the NSF uses
STEPS, T = 48 * 16, 6                        # sixteenths; driver ticks per sixteenth
TEMPO = 0x0111                               # 24 ticks per 22.5 frames = 160 BPM
GTR, BRASS, CHARANG, SAW, BASS, DRUMS = 3, 5, 7, 12, 1, 10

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

def pulse(i, v, d, g=0xF0, slide=0): return (8, i, 7, v, 0x18, d << 6, 6, g, 0x0D, slide)
# name + "~" = tied into the next event (no new attack): vibrato, swells and duty changes in a note
PULSE = {"strum": pulse(0x11, 13, 2), "ghold": pulse(0x11, 12, 2), "gvib": pulse(0x0C, 14, 1), "chug": pulse(0x11, 11, 1, 0xC0),
         "stab": pulse(0x11, 14, 1), "cha": pulse(0x11, 14, 1), "chavib": pulse(0x0C, 15, 2),
         "echo1": pulse(0x11, 8, 1), "echo2": pulse(0x11, 5, 1), "answer": pulse(0x11, 11, 0, 0xD0), "answer-low": pulse(0x11, 7, 0, 0xD0),
         "scoop": pulse(0x11, 13, 2), "slide": pulse(0x11, 15, 2, 0xF0, 40), "saw": pulse(0x11, 15, 2), "sawvib": pulse(0x0C, 15, 1), "sawwide": pulse(0x22, 15, 1),
         "riff": pulse(0x11, 11, 1, 0xE0), "riff-low": pulse(0x11, 7, 1, 0xE0), "riffc": pulse(0x11, 9, 1, 0xE0), "riffc-low": pulse(0x11, 5, 1, 0xE0),
         "comp": pulse(0x11, 10, 1), "fillA": pulse(0x11, 6, 0, 0xD0), "fillB": pulse(0x11, 8, 0, 0xD0), "arp": pulse(0x11, 8, 1, 0xC0),
         "harm": pulse(0x11, 11, 2), "harmvib": pulse(0x0C, 12, 1)}
TRI = {"bass": (6, 0xE0), "drum": (6, 0xE0)}
# drum instruments whose release reaches silence (others hiss on between hits): $07 6 frames, $1A 9, $03 22, $09 11, $17 5
NOISE = {k: (8, i, 7, v, 6, 0x50) for k, i, v in (("kick", 0x17, 14), ("snap", 0x1A, 15), ("snare", 0x1A, 13), ("crash", 0x03, 12),
         ("open", 0x09, 7), ("openc", 0x09, 10), ("hat", 0x17, 6), ("ghost", 0x17, 3),
         ("fill0", 0x1A, 9), ("fill1", 0x1A, 11), ("fill2", 0x1A, 13), ("fill3", 0x1A, 15))}
DRUM = {57: ("crash", 13), 49: ("crash", 12), 55: ("crash", 14), 38: ("snare", 10), 36: ("kick", 2), 46: ("open", 13),
        51: ("open", 14), 53: ("open", 14), 42: ("hat", 15), 44: ("hat", 15)}      # driver pitch = 16 - noise period
RANK = ("crash", "snare", "kick", "open", "hat")
INTRO2, VERSE, VERSE2, CHORUS, CHORUS2 = 128, 256, 384, 512, 640
FILLS = {15, 23, 31, 39, 47}                            # bars (from 0) whose last beat is a fill
SCALE = {1, 3, 5, 6, 8, 10, 11}                         # E flat minor / G flat major

def third_below(k):
    """a third under k in the scale; G and D natural (E flat and B flat chords) take the chord's note"""
    if k % 12 in (7, 2): return k - 4
    return [n for n in range(k - 1, k - 6, -1) if n % 12 in SCALE][1]

def arrange(N, B):
    gtr, brass, cha, saw = (chords(N[i]) for i in (GTR, BRASS, CHARANG, SAW))
    root = {int(s): k for s, l, k in N[BASS] if s < STEPS}
    def harmony(j):                                     # chord tones (low to high) around MIDI 63-75
        r = min(root[j // 4 * 4], root[j // 4 * 4 + 2]) % 12
        return {3: (63, 66, 70, 75), 1: (61, 65, 68, 73), 11: (63, 66, 71, 75), 2: (62, 65, 70, 74)}[r]
    def held(out, s, l, k, st, vib, after=4):
        """a note that starts straight and opens into vibrato (never joined on a bar line)"""
        if l <= after: out.append((s * T, l * T, k, st)); return
        if (s + after) % 16 == 0: after += 1
        out += [(s * T, after * T, k, st + "~"), ((s + after) * T, (l - after) * T, k, vib)]
    p1 = []; free1 = [True] * STEPS
    def busy(s, l):
        for j in range(s, min(STEPS, s + l)): free1[j] = False
    def strum(s, c, st, n=3): p1.extend((s * T + 2 * i, 2, c[i % len(c)], st) for i in range(n))
    # intro: the MIDI's guitar chords (their top three notes)
    for s, l, c in gtr:
        if s >= VERSE: break
        hold = min(l, 16 - s % 16) if s >= INTRO2 and s % 32 < 16 else l
        strum(s, c[-3:], "strum", 6); held(p1, s + 2, hold - 2, c[-1], "ghold", "gvib", 3); busy(s, hold)
        if hold < l:                                    # bars 10/12/14/16: chug 3+3+2+3+3+2
            for j in (0, 3, 6, 8, 11, 14): strum(s + hold + j, c[-3:], "chug"); busy(s + hold + j, 1)
    # verse: the top line, struck as chords
    for i, (s, l, c) in enumerate(cha):
        if i + 1 < len(cha): l = min(l, cha[i + 1][0] - s)
        busy(s, l)
        if len(c) > 1 and l == 1: p1.extend([(s * T, 2, c[-2], "stab"), (s * T + 2, 4, c[-1], "stab")])
        elif len(c) > 1 and l >= 6:
            strum(s, c[-3:], "stab"); held(p1, s + 1, l - 1, c[-1], "cha", "chavib", 2)
        else: p1.append((s * T, l * T, c[-1], "cha"))
        for d, st in ((3, "echo1"), (6, "echo2")):      # dotted-eighth echoes where the lead is silent
            e = s + l - 1 + d; nxt = cha[i + 1][0] if i + 1 < len(cha) else CHORUS
            if e < nxt: p1.append((e * T, T, c[-1], st))
    riff = {s % 32: c for s, l, c in brass if s < 32 and l == 1}
    for bar in (19, 27):
        p1 = [e for e in p1 if not bar * 16 * T <= e[0] < (bar + 1) * 16 * T]
        for j in range(0, 16, 2):
            c = riff[16 + j]; p1 += [((bar * 16 + j) * T, T, c[-1], "answer"), ((bar * 16 + j + 1) * T, T, c[0], "answer-low")]
    # chorus: the melody an octave up
    scoops = {round(t) for t, v in B[GTR] if v == -8192}
    for s, l, c in saw:
        k = c[-1] + 12; l = min(l, STEPS - s); vib = "sawwide" if s >= CHORUS2 else "sawvib"
        if s in scoops and l >= 6:                      # the MIDI bends up two semitones into it
            p1 += [(s * T, 3, k - 2, "scoop"), (s * T + 3, 4 * T - 3, k, "slide~")]
            p1.append(((s + 4) * T, (l - 4) * T, k, vib))
        else: held(p1, s, l, k, "saw", vib, 3)
    p1.sort()
    # pulse 2
    p2 = []; used = [False] * STEPS
    def put(s, l, k, st):
        if not any(used[s:s + l]):
            p2.append((s * T, l * T, k, st))
            for j in range(s, s + l): used[j] = True
    for s, l, c in cha:
        if len(c) > 1:
            low = c[-3:-1] if len(c) > 2 else [c[0], c[0]]
            n = min(l, 4)
            if not any(used[s:s + n]):
                p2.extend((s * T + 3 * i, 3, low[i % 2], "comp") for i in range(2 * n))
                for j in range(s, s + n): used[j] = True
    for s, l, c in brass:
        if l == 1:
            r = "riffc" if s >= CHORUS else "riff"
            put(s, 1, c[-1], r); put(s + 1, 1, c[0], r + "-low")
    for s, l, c in saw:                                 # chorus 2: a third under the melody
        if s >= CHORUS2:
            a = max(s, s // 16 * 16 + 8); n = s + l - a
            if n > 0:
                k = third_below(c[-1] + 12)
                if n >= 6: put(a, 3, k, "harm~"); put(a + 3, n - 3, k, "harmvib")
                else: put(a, n, k, "harm")
    for j in range(VERSE, STEPS):                       # arpeggios wherever pulse 2 is free
        h = harmony(j)
        put(j, 1, h[(3, 2, 1, 2)[j % 4]] if j < CHORUS else h[(0, 1, 2, 3)[j % 4]],
            "fillA" if j < VERSE2 else "fillB" if j < CHORUS else "arp")
    p2.sort()
    # drums per sixteenth
    hits = {}
    for s, l, k in N[DRUMS]:
        if s < STEPS:
            h = DRUM[k]
            if int(s) not in hits or RANK.index(h[0]) < RANK.index(hits[int(s)][0]): hits[int(s)] = h
    kicks = {int(s) for s, l, k in N[DRUMS] if k == 36 and s < STEPS}
    snares = {int(s) for s, l, k in N[DRUMS] if k == 38 and s < STEPS}
    for s in (0, INTRO2, VERSE, VERSE2, CHORUS, CHORUS2): hits[s] = ("crash", 13)
    fills = {b * 16 + 12 + i: i for b in FILLS for i in range(4)}
    # triangle: bass, with each drum's pitch drop at its start
    tri = []
    for s, l, k in N[BASS]:
        if s >= STEPS: continue
        s = int(s); k += 12
        pieces = [(s, 1), (s + 1, 1)] if s in fills or s >= CHORUS and s % 4 == 2 else [(s, 2)]
        for q, n in pieces:
            if q in fills: d = [(69, 62), (65, 58), (62, 53), (57, 50)][fills[q]]
            else: d = (67, 57) if q in snares else (60, 48) if q in kicks else ()
            tri += [(q * T + 2 * i, 2, m, "drum") for i, m in enumerate(d)]
            tri.append((q * T + 2 * len(d), n * T - 2 * len(d), k, "bass"))
    noise = []; ring = 0
    for s in range(STEPS):
        if s in fills: noise.append((s * T, T, 10 + fills[s] % 2, f"fill{fills[s]}")); continue
        st, p = hits.get(s, ("ghost", 15))
        if s < ring and st in ("open", "hat", "ghost"): continue    # a crash rings over the next hats
        if st == "crash":
            ring = s + 4; noise.append((s * T, 4 * T, p, st))
        elif st == "snare": noise += [(s * T, 2, 13, "snap"), (s * T + 2, 4, p, st)]
        else: noise.append((s * T, T, p, "openc" if st == "open" and s >= CHORUS else st))
    noise = [(t, min(n, noise[i + 1][0] - t) if i + 1 < len(noise) else n, p, st) for i, (t, n, p, st) in enumerate(noise)]
    return dict(p1=p1, p2=p2, tri=tri, noise=noise)

class Channel(music.Channel):
    """adds ties between events (style name ending in ~) and lengths of 2, 4, 8 and 16 ticks (triplets)"""
    def __init__(self, kind): super().__init__(kind); self.tied = False
    def note(self, pitch, ticks):
        parts = music.split_ticks(ticks) if ticks % 3 == 0 else [({2: 1, 4: 2, 8: 3, 16: 4}[ticks], None)]
        on = bool(pitch) and str(self.style).endswith("~")
        for i, (code, dot) in enumerate(parts):
            want = on or bool(pitch) and i < len(parts) - 1
            if want != self.tied: self.cmd(1); self.tied = want
            if dot is None: self.cmd(0, code << 5 | pitch, 0)
            else:
                if dot: self.cmd(2)
                self.cmd(code << 5 | pitch)

def encode(parts):
    styles = {**PULSE, **TRI, **NOISE}; styles.update({k + "~": v for k, v in PULSE.items()})
    music.DIFF_STYLES = True; old = music.Channel; music.Channel = Channel; blob = []; starts = []
    for name, kind in (("p1", "pulse"), ("p2", "pulse"), ("tri", "tri"), ("noise", "noise")):
        ev = parts[name]
        assert all(a[0] + a[1] <= b[0] for a, b in zip(ev, ev[1:])), name
        assert not any(e[3].endswith("~") and (e[0] + e[1]) % (16 * T) == 0 for e in ev), "tie on a bar line"
        setup = [4, 0] + ([5, TEMPO >> 8, TEMPO & 255, 10, 0] if name == "p1" else [8, 0] if name == "tri" else [])
        raw, loop = encode_channel(kind, setup, ev, styles, intro=0, loop=STEPS)
        start = BASE + len(blob); starts.append(start); skip = False
        for x in list(raw) + [0x16, ("J", loop), 0]:
            if skip: skip = False
            elif isinstance(x, tuple): blob += [(start + x[1]) >> 8, (start + x[1]) & 255]; skip = True
            else: blob.append(x)
        print(f"Straight Ahead {name}: {len(ev)} notes, {BASE + len(blob) - start} bytes")
    music.DIFF_STYLES = False; music.Channel = old
    assert len(blob) <= ROOM, len(blob)
    return blob, starts

def nsf(blob, starts):
    """Standalone NSF: MM4's sound driver (vanilla banks $1E/$1F at $8000-$BFFF), its song reader
    patched to read $C000+ straight from memory, and the song at BASE."""
    rom = Path("build/vanilla.nes").read_bytes()[16:]
    img = bytearray(rom[0x1E * 8192:0x20 * 8192] + bytes(0x2000))
    def put(a, b): img[a - 0x8000:a - 0x8000 + len(b)] = bytes(b)
    put(0x8047, [0x85, 0xC2, 0xB1, 0xC1, 0x60])              # STA $C2 / LDA ($C1),y / RTS
    put(HEADER, [0] + [b for a in starts for b in (a >> 8, a & 255)])
    put(BASE, blob)
    init = BASE + len(blob)
    put(init, [0xA9, 0x0F, 0x8D, 0x15, 0x40, 0xA9, TRACK, 0x4C, 0x03, 0x80])
    text = lambda t: t.encode().ljust(32, b"\0")
    head = b"NESM\x1a\x01\x01\x01" + struct.pack("<HHH", 0x8000, init, 0x8000) + text("Straight Ahead (NES)") + \
        text("MIDI: King Meteor") + text("Mega Man Zero 4, Capcom") + struct.pack("<H", 16639) + bytes(8) + \
        struct.pack("<H", 19997) + bytes(6)
    assert len(head) == 128
    return head + bytes(img[:init + 10 - 0x8000])

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    blob, starts = encode(arrange(*midi_notes(os.environ["STRAIGHT_AHEAD_MID"])))
    OUT.write_bytes(nsf(blob, starts)); print(OUT, OUT.stat().st_size, "bytes; song", len(blob))

if __name__ == "__main__": main()
