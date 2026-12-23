"""Cave Story's "Last Battle" (CSE2 LastBtl3.org: MUS_LAST_BATTLE, the song of the second half of Ballos's fight) for MM4's
sound driver, five channels: Ballos's theme (stage 15; hack/last_battle.asm chooses it). -> hack/gen/last_battle.asm
    python3 -I tools/last_battle.py
79 ms a sixteenth (190 BPM): 16 sixteenths of intro (drums alone), then the source's loop of 736. The source has exactly three
melodic parts (tracks 2, 3, 4) over a bass (1, and 5 an octave above it), so every one of their notes has a channel:
  samples   track 1, the bass as written; an octave hop before each new phrase
  pulse 1   the lead: bars 1-8 the fading sparkle (4), 9-20 the riff (3), 21-24 the top line (4), 25-38 the tune (2),
            39-46 the riff (3)
  pulse 2   the second part: 1-8 the stabs (3), 9-20 the running line (4), 21-24 (2), 25-38 the sixteenth arpeggio (4) with
            its loud and soft notes, 39-46 the long high notes (4)
  triangle  the third: 1-20 the low pad and answers (2), an octave up where it doubles the bass; 21-38 (3); 39-46 (2).
            In its rests, kicks and snares as pitch drops, and toms in the fills
  noise     kick, snare, hats, cymbals; two at once share the sixteenth; ghost notes, fills and crashes at the phrase ends
Not in the source: the echoes in the pulses' rests (the same channel's line three sixteenths later, soft and thin), the drum
thumps and toms, ghost notes, fills, crashes, the riser through the intro, vibrato, the duty changes and section levels, the
octave hops of the bass. Not in this: track 5 (track 1 an octave up)."""
import os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
import dmc_bass, music, straight_ahead, voices

ORG = "CSE2/assets/resources/ORG/LastBtl3.org"
OUT = Path("hack/gen/last_battle.asm")
HEADER, DATA = 0xAB07, 0xABA0                           # bank $1F: header and hack/last_battle.asm's code, then song data
BASE = 0xC000 | DATA & 255                              # the song's addresses as MM4's driver sees them
BASS_AT = (0x54, 0xB310)
# (bank, address in the $A000-$BFFF window, bytes) the song is spread over: old stock data (tracks $08, $09 and $16) and
# free ends of expansion banks
ROOM = ((0x1F, DATA, 0xB150 - DATA), (0x1D, 0xA819, 1308), (0x55, 0xB300, 1281), (0x52, 0xBCC0, 832), (0x65, 0xA62B, 773),
        (0x66, 0xA65F, 721), (0x67, 0xA637, 761), (0x69, 0xA62F, 769), (0x6B, 0xA673, 701), (0x6C, 0xA638, 760), (0x6D, 0xA638, 760))
STEP, END = 6, 752                                      # ticks a sixteenth; sixteenths in the source
NOISE = straight_ahead.NOISE
STYLES = {"th": (6, 0xE0, 0x0C, 0)}                     # a drum on the triangle
BAR = lambda b: b * 16
PHRASES = (BAR(1), BAR(9), BAR(17), BAR(25), BAR(33), BAR(39))

def parts(org):
    """-> {track: [(start, length, MIDI key, volume)]}, cut at the loop's end and at the track's next note"""
    out = {}
    for i in (1, 2, 3, 4, 8, 9, 10, 11):
        n = [x for x in music.org_notes(org["tracks"][i]) if x[0] < END]
        out[i] = [(s, min(l, (n[j + 1][0] if j + 1 < len(n) else END) - s), k + (24 if i < 8 else 0), v) for j, (s, l, k, v) in enumerate(n)]
    return out

# (first bar, pulse 1's track, pulse 2's, triangle's)
PLAN = ((0, 4, 3, 2), (9, 3, 4, 2), (21, 4, 2, 3), (25, 2, 4, 3), (39, 3, 4, 2))

def plan(bar):
    return [p for p in PLAN if p[0] <= bar][-1][1:]

def bass(org):
    """track 1, cut a little short so the line drives; before each phrase its last note hops an octave halfway"""
    N = parts(org)[1]; out = []
    for s, l, k, v in N:
        t, n = s * STEP, l * STEP
        if s + l in PHRASES[1:] + (END,) and l >= 2 and k + 12 in dmc_bass.TUNED:
            out += [(t, n // 2, k), (t + n // 2, n - n // 2, k + 12)]
        else: out.append((t, n - (2 if l <= 2 else 3), k))
    return out

def arrangement(org):
    """-> {channel: [(tick, ticks, key, style)]}"""
    N = parts(org); V = voices.Voices()
    owner = lambda ch, s: plan(s // 16)[ch]
    def play(ch, name, idx):
        for s, l, k, v in N[idx]:
            if plan(s // 16)[("p1", "p2", "tri").index(name)] != idx: continue
            bar, t, n = s // 16, s * STEP, l * STEP
            accent = 1 if s % 16 == 0 else 0
            if name == "tri":
                w = k + 12 if k < 48 else k             # the low pad would only double the bass
                V.put("tri", t, n - (3 if l <= 2 else 0), w, "ts" if l <= 2 else "t"); continue
            if bar < 9 and idx == 4:                    # the sparkle: the source's own fade
                V.put(name, t, n - 3, k, "p1" if v > 150 else "g1", 14 if v > 150 else 10 if v > 100 else 8 if v > 50 else 6)
            elif bar < 9:                               # the stabs
                V.put(name, t, n - 3, k, "p2", 11 + accent)
            elif 25 <= bar < 39 and idx == 4:           # sixteenths: loud and soft as written
                V.put(name, t, n - (0 if v > 150 else 3), k, f"p{1 if bar < 33 else 2}" if v > 150 else "g0", (12 if s % 4 == 0 else 10) if v > 150 else 7)
            elif name == "p1":                          # the lead
                base = 14 if bar < 25 else 15
                if l >= 3:
                    if s in PHRASES or bar >= 25 and l >= 6:     # bent up into the note
                        V.put(name, t, 3, k - 2, "g1", base - 2); V.sing(name, t + 3, n - 3, k, base, (2, 1))
                    else: V.sing(name, t, n, k, base, (2, 1) if bar < 39 else (1, 2))
                else: V.put(name, t, n - (0 if l == 1 else 3), k, f"p{2 if bar < 25 or bar >= 39 else 1}", base - (0 if s % 4 == 0 else 2))
            elif bar >= 39 and l >= 8:                  # the long high notes: they swell, then sing
                V.put(name, t, 12, k, "g0", 6, tie=True); V.put(name, t + 12, 12, k, "g1", 8, tie=True); V.put(name, t + 24, n - 24, k, "l1", 11)
            elif idx == 4:                              # the running line, under the riff
                if l >= 3: V.sing(name, t, n, k, 12, (1, 1))
                else: V.put(name, t, n - (0 if l == 1 else 3), k, "p1", 12 if s % 4 == 0 else 10)
            else:                                       # track 2 as the second voice
                if l >= 3: V.sing(name, t, n, k, 12, (2, 2))
                else: V.put(name, t, n - (0 if l == 1 else 3), k, "p2", 11 + accent)
    for ch, name in enumerate(("p1", "p2", "tri")):
        for idx in (2, 3, 4): play(ch, name, idx)
    # echoes: in a pulse's rests, what it played three sixteenths ago
    for name in ("p1", "p2"):
        ev = sorted(V.ev[name]); busy = [False] * (END * STEP + 24)
        for t, n, k, st in ev:
            for i in range(t, t + n): busy[i] = True
        own = [(s, l, k) for s, l, k, v in (x for idx in (2, 3, 4) for x in N[idx] if plan(x[0] // 16)[0 if name == "p1" else 1] == idx)]
        for s, l, k in sorted(own):
            a = (s + 3) * STEP; b = a + min(l, 3) * STEP
            if b > END * STEP or (s + 3) // 16 in (0,): continue
            while a < b and any(busy[a:a + 3]): a += 3
            e = a
            while e < b and not any(busy[e:e + 3]): e += 3
            if e - a < 6: continue
            V.put(name, a, e - a, k, "g0", 5 if name == "p1" else 4)
            for i in range(a, e): busy[i] = True
    # drums
    src = {i: {s: k for s, l, k, v in N[i]} for i in (8, 9, 10, 11)}
    root = {}
    for s, l, k, v in N[1]:
        for j in range(s, s + l): root[j] = 36 + k % 12
    fills = {BAR(b) - 4 for b in (9, 17, 25, 33, 39, 47)}          # the last beat of a phrase
    hits = {}; kicks, snares, toms = set(), set(), {}
    for s in range(END):
        h = hits.setdefault(s, []); p = s % 16
        if s in PHRASES: h.append((-1, 13, "crash", 1 if s in (BAR(9), BAR(25)) else -1))
        if s < 16:                                      # the intro: the source's drums, a riser under them
            if s >= 8: h.append((0, 10, f"fill{(s - 8) // 2}", -3 + (s - 8) // 2))
        if any(f <= s < f + 4 for f in fills):
            i = s % 4
            if i >= 2: toms[s] = (i - 2)
            h.append((1, 9 + i, f"fill{i}", 0))
        if s in src[8]: h.append((0, 2, "kick", 0)); kicks.add(s)
        if s in src[9]: h.append((1, 10, "snare", 0 if p in (4, 12) else -3)); snares.add(s)
        elif s >= BAR(9) and p in (3, 11) and s not in src[8] and s // 16 % 2: h.append((3, 11, "ghost", 0))
        if s in src[11]: h.append((2, 13, "open", -1))
        elif s in src[10]: h.append((2, 15, "hat", 2 if p % 4 == 0 else -1))
        elif BAR(25) <= s < BAR(39) and p % 4 == 2: h.append((4, 15, "hat", -3))
    # triangle: drum thumps and toms where it has no note
    busy = [False] * (END * STEP + 24)
    for t, n, k, st in V.ev["tri"]:
        for i in range(t, t + n): busy[i] = True
    for s in range(END):
        t = s * STEP
        if s in toms:
            m = root.get(s, 36) + (19, 12, 7, 0)[2 * toms[s]]
            ms = (m, root.get(s, 36) + (12, 0)[toms[s]])
        elif s in snares and s >= BAR(1): ms = (root.get(s, 36) + 24, root.get(s, 36) + 12)
        elif s in kicks and s >= BAR(1): ms = (root.get(s, 36) + 12, root.get(s, 36))
        else: continue
        if any(busy[t:t + 7]): continue                 # never over a note of the source
        V.put("tri", t, 3, ms[0], "th"); V.put("tri", t + 3, 3, ms[1], "th")
    out = dict(V.parts(END * STEP), noise=voices.drums(hits, END, STEP))
    # the driver reads one note a frame: anything under 3 ticks would make its channel late
    for ch, e in out.items():
        assert all(x[1] >= 3 for x in e), (ch, [x for x in e if x[1] < 3][:5])
        assert all(b[0] - a[0] - a[1] not in (1, 2) for a, b in zip(e, e[1:])), (ch, [(a, b) for a, b in zip(e, e[1:]) if b[0] - a[0] - a[1] in (1, 2)][:3])
    return out

def tempo(org): return round(STEP * 256 / (org["wait"] * 60.0988 / 1000))

def build():
    org = music.read_org(ORG); ls = org["loop"][0]
    assert org["loop"] == (16, END)
    straight_ahead.Channel.TRIPLETS = (4, 8, 16)
    blob, starts = voices.encode("Last Battle", arrangement(org), NOISE, BASE, 0x4000, tempo(org), ls, END - ls, 192, STEP, STYLES)
    return org, bytes(blob), starts

def place(size):
    """-> [(bank, address, offset in the song, bytes)]. A piece's addresses differ from the song's by whole pages (the reader
    changes the high byte only), so it starts at the next byte whose low byte is the song's"""
    free = list(ROOM); out = []; at = 0
    skip = lambda r: (BASE + at - r[1]) & 255
    while at < size:
        assert free, f"Last Battle: {size - at} bytes too many"
        r = max(free, key=lambda r: (r[2] - skip(r), -skip(r))) if out else free[0]; free.remove(r)
        n = min(size - at, r[2] - skip(r)); assert n > 0
        out.append((r[0], r[1] + skip(r), at, n)); at += n
    return out

def emit(org, blob, starts):
    L = ["; generated from CSE2's LastBtl3.org by tools/last_battle.py - do not edit"]
    db = lambda raw: L.extend("  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]) for i in range(0, len(raw), 16))
    L += ["bank $1F", f"org ${HEADER:04X}", "Final_Header:"]; db([0] + [b for a in starts for b in (a >> 8, a & 255)])
    pieces = place(len(blob)); ends = [BASE + at + n for _, _, at, n in pieces]
    L += [f"org ${HEADER + 9:04X}", "Final_EndLo:"]; db([e & 255 for e in ends]); L.append("Final_EndHi:"); db([e >> 8 for e in ends])
    L.append("Final_Bank:"); db([p[0] for p in pieces])
    L.append("Final_Delta:"); db([((a - BASE - at) >> 8) & 255 for _, a, at, _ in pieces])
    L.append("Final_Code:")
    L += ["incsrc ../hack/last_battle.asm", f"  warnpc ${DATA + 1:04X}"]
    for bank, a, at, n in pieces:
        L += [f"bank ${bank:02X}", f"org ${a:04X}"]; db(blob[at:at + n])
        print(f"  {n} bytes at ${bank:02X}:${a:04X}-${a + n - 1:04X}")
    L += dmc_bass.emit("BALLOS", HEADER, *BASS_AT, bass(org), END * STEP, org["loop"][0] * STEP)
    OUT.write_text("\n".join(L) + "\n")

def main():
    org, blob, starts = build(); emit(org, blob, starts)
    print(f"{OUT}: song {len(blob)} bytes, tempo {tempo(org):04X}")

if __name__ == "__main__": main()
