"""Straight Ahead for MM4's sound driver, arranged from the user's MIDI (sequenced by King
Meteor; 13 parts, 160 BPM) -> build/audio/straight_ahead.nsf. Not in the game (user, 2026-12-22:
NSF and MP3 only for now); the encoded song is in MM4's format, so it can be added later.
The MIDI plays a 48-bar song (72 s) twice and fades; the arrangement loops those 48 bars:
  pulse 1   the lead: guitar (bars 1-16), charang/clav top line (17-32), saw/guitar line (33-48),
            with the MIDI's bend up into each phrase of the last section as a short grace note
  pulse 2   the brass riff (its two notes alternate in 16ths, where the MIDI has chord + echo),
            chord notes under the lead, the low brass drone, and the lead's echo in the gaps
  triangle  synth bass, an octave up (the MIDI's 31-78 Hz is below what the triangle and most
            speakers give)
  noise     kick, snare, hats, crash: one hit per 16th (crash > snare > kick > hats)
    STRAIGHT_AHEAD_MID=song.mid python3 -I tools/straight_ahead.py
"""
import os, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import music
from strike_the_earth import encode_channel

OUT = Path("build/audio/straight_ahead.nsf")
BASE, ROOM = 0xC000, 0x1000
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

LEAD = {"gtr": (8, 0x1A, 7, 11, 0x18, 0x80, 6, 0xF0), "cha": (8, 0x1A, 7, 14, 0x18, 0x40, 6, 0xF0),
        "saw": (8, 0x1A, 7, 15, 0x18, 0x80, 6, 0xF0)}
P2 = {"riff": (8, 0x11, 7, 11, 0x18, 0x40, 6, 0xE0), "riff-low": (8, 0x11, 7, 7, 0x18, 0x40, 6, 0xE0),
      "chord": (8, 0x1A, 7, 9, 0x18, 0x80, 6, 0xF0), "arp": (8, 0x11, 7, 8, 0x18, 0x40, 6, 0xE0),
      "drone": (8, 0x1A, 7, 6, 0x18, 0x80, 6, 0xF0), "echo": (8, 0x1A, 7, 5, 0x18, 0x80, 6, 0xF0)}
# drum instruments whose release reaches silence (others hiss on between hits): $07 6 frames, $1A 9, $03 22, $09 11, $17 5
NOISE = {"kick": (8, 0x07, 7, 15, 6, 0x20), "snare": (8, 0x1A, 7, 14, 6, 0x40), "crash": (8, 0x03, 7, 11, 6, 0x20),
         "open": (8, 0x09, 7, 8, 6, 0x20), "hat": (8, 0x17, 7, 6, 6, 0x20)}
DRUM = {57: ("crash", 13), 49: ("crash", 12), 55: ("crash", 14), 38: ("snare", 10), 36: ("kick", 2), 46: ("open", 13),
        51: ("open", 14), 53: ("open", 14), 42: ("hat", 15), 44: ("hat", 15)}      # driver pitch = 16 - noise period
RANK = ("crash", "snare", "kick", "open", "hat")

def arrange(N, B):
    gtr, brass, cha, saw = (chords(N[i]) for i in (GTR, BRASS, CHARANG, SAW))
    # pulse 1
    lead = [(s, l, c[-1], "gtr") for s, l, c in gtr if s < 256] + [(s, l, c[-1], "cha") for s, l, c in cha] + \
           [(s, l, c[-1], "saw") for s, l, c in saw]
    lead.sort()
    scoops = {round(t) for t, v in B[GTR] if v == -8192}
    p1 = []
    for i, (s, l, k, st) in enumerate(lead):
        if i + 1 < len(lead): l = min(l, lead[i + 1][0] - s)
        l = min(l, STEPS - s)
        if st == "saw" and s in scoops: p1 += [(s * T, 3, k - 1, st), (s * T + 3, l * T - 3, k, st)]
        else: p1.append((s * T, l * T, k, st))
    # pulse 2, one cell per sixteenth: (key, style, new note?)
    cell = [None] * STEPS
    def put(s, l, k, st, over=False):
        for j in range(s, min(s + l, STEPS)):
            if cell[j] is None or over: cell[j] = (k, st, j == s)
    for s, l, c in brass:
        if l == 1:
            put(s, 1, c[-1], "riff"); put(s + 1, 1, c[0], "riff-low")
    for s, l, c in cha:
        if len(c) >= 3 and l >= 8:
            for j in range(l): put(s + j, 1, c[-2 - j % 2], "arp")
        elif len(c) >= 2: put(s, max(l, 4 if s % 16 == 0 else l), c[-2], "chord")
    for s, l, k, st in lead:                                # echo: a sixteenth late, in the gaps
        if st != "gtr": put(s + 1, l if st == "saw" or l > 1 else 1, k, "echo")
    for s, l, c in brass:
        if l > 1:                                           # drone only where 4+ sixteenths are silent
            j = s
            while j < s + l:
                e = j
                while e < s + l and cell[e] is None: e += 1
                if e - j >= 4: put(j, e - j, c[-1], "drone")
                j = max(e, j + 1)
    p2 = []
    for j, c in enumerate(cell):
        if c is None: continue
        if p2 and not c[2] and p2[-1][2:] == c[:2] and p2[-1][0] + p2[-1][1] == j * T:
            p2[-1] = (p2[-1][0], p2[-1][1] + T) + c[:2]
        else: p2.append((j * T, T) + c[:2])
    tri = [(int(s) * T, int(l) * T, k + 12, "bass") for s, l, k in N[BASS] if s < STEPS]
    hits = {}
    for s, l, k in N[DRUMS]:
        if s < STEPS:
            h = DRUM[k]
            if int(s) not in hits or RANK.index(h[0]) < RANK.index(hits[int(s)][0]): hits[int(s)] = h
    noise = []; ring = 0
    for s in sorted(hits):
        st, p = hits[s]
        if s < ring and st in ("open", "hat"): continue     # a crash rings over the next hats
        n = 4 if st == "crash" else 1
        if st == "crash": ring = s + 4
        n = min([n, STEPS - s] + [q - s for q in hits if s < q < s + n and hits[q][0] not in ("open", "hat")])
        noise.append((s * T, n * T, p, st))
    return dict(p1=p1, p2=p2, tri=tri, noise=noise)

def encode(parts):
    styles = dict(LEAD, **P2); styles.update(NOISE); styles["bass"] = (6, 0xD0)
    music.DIFF_STYLES = True; blob = []; starts = []
    for name, kind in (("p1", "pulse"), ("p2", "pulse"), ("tri", "tri"), ("noise", "noise")):
        setup = [4, 0] + ([5, TEMPO >> 8, TEMPO & 255, 10, 0] if name == "p1" else [8, 0] if name == "tri" else [])
        raw, loop = encode_channel(kind, setup, parts[name], styles, intro=0, loop=STEPS)
        start = BASE + len(blob); starts.append(start); skip = False
        for x in list(raw) + [0x16, ("J", loop), 0]:
            if skip: skip = False
            elif isinstance(x, tuple): blob += [(start + x[1]) >> 8, (start + x[1]) & 255]; skip = True
            else: blob.append(x)
        print(f"Straight Ahead {name}: {len(parts[name])} notes, {BASE + len(blob) - start} bytes")
    music.DIFF_STYLES = False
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
