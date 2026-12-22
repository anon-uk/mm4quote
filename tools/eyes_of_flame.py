"""Cave Story's "Eyes of Flame" (CSE2 FireEye.org) for MM4's sound driver: the fortress boss theme (track $11) -> hack/gen/music.asm.

The song is stored in expanded bank $42 and copied to battery RAM at $6100 at RESET (hack/core.asm); MM4's driver reads it from
there. Only track $11's 9-byte header changes. 128 steps of intro, then a loop of 512. All nine parts are played (2026-12-22;
before, the triangle was busy with the bass, so the chords, the long line and the echo were mostly covered):
  samples   the bass on the fifth channel (tools/dmc_bass.py)
  pulse 1   chord top in the intro, the lead, the melody at 384-511; the echo and the second guitar in their rests
  pulse 2   chord bottom in the intro, chord top, the lead's echo between the chords
  triangle  the second guitar in the intro, then the long line (track 5), taking turns with the chord bottom
  noise     kick, snare, hats; two at once share the sixteenth
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import dmc_bass, music, voices

ORG = "CSE2/assets/resources/ORG/FireEye.org"
OUT = "hack/gen/music.asm"
SRAM_ADDR = 0x6100
PAGES = 21                           # the copy ends below $7600
DATA_BANK = 0x42                     # $8000 window
TRACK = 0x11                         # MM4 boss theme
HEADER = 0xBB85                      # track $11 header in bank $1F
BASS_AT = (0x5B, 0xA8ED)             # the bass stream: bank, address
STEP = 6                             # ticks per Organya step (a 16th note)
TEMPO = 0x0140                       # 4.8 frames per step
OCT = 12                             # the reference NES cover sits an octave above Organya key + 24
NOISE = {k: (8, i, 7, v, 6, 0xF0) for k, i, v in (("kick", 0x12, 15), ("snare", 0x01, 15), ("hat", 0x01, 8), ("open", 0x12, 9), ("crash", 0x03, 14))}
LINES = ((128, 384), (512, 640))     # lead and echo; between them (384-511) track 5 has the melody

def parts(org):
    """{track: [(step, length, key, volume)]}: tracks 1-7 at the keys they sound here"""
    end = org["loop"][1]
    return {i: [(s, min(l, end - s), k + (24 + OCT if i < 8 else 0), v) for s, l, k, v in music.org_notes(org["tracks"][i]) if s < end] for i in range(1, 12)}

def bass(org): return [(s * STEP, l * STEP, k) for s, l, k, v in parts(org)[1]]

def arrangement(org):
    """-> {channel: [(tick, ticks, key, style)]}"""
    N = parts(org); V = voices.Voices(); end = org["loop"][1]
    put = lambda ch, s, l, k, st, v=15: V.put(ch, s * STEP, l * STEP, k, st, v)
    sel = lambda t, a, b: [n for n in N[t] if a <= n[0] < b]
    over = lambda notes: {s + i: (k, s) for s, l, k, v in notes for i in range(l)}
    # intro: the chord on both pulses, the second guitar on the triangle
    for s, l, k, v in sel(3, 0, 128): put("p1", s, l, k, "p3", 13)
    for s, l, k, v in sel(4, 0, 128): put("p2", s, l, k, "p3", 13)
    for s, l, k, v in sel(2, 0, 128): put("tri", s, l, k, "ts")
    # 384-511: melody, chord top, chord bottom; the second guitar while the melody rests
    tune = sel(5, 384, 512); busy = over(tune)
    for s, l, k, v in tune: V.sing("p1", s * STEP, l * STEP, k, 15 if v > 180 else 12, (2, 1))
    for s, l, k, v in sel(2, 384, 512):
        if not any(s + i in busy for i in range(-2, l + 2)): put("p1", s, l, k, "p1", 11)
    for s, l, k, v in sel(3, 384, 512): put("p2", s, l, k, "p3", 12)
    for s, l, k, v in sel(4, 384, 512): put("tri", s, l, k, "t")
    for a, b in LINES:
        lead, echo, high, long = (sel(t, a, b) for t in (6, 7, 3, 5)); low = {s: k for s, l, k, v in sel(4, a, b)}
        for s, l, k, v in lead: V.sing("p1", s * STEP, l * STEP, k, 15 if v >= 160 else 12, (1, 1))
        L = over(lead); X = over(long); used = set(); chord = []
        hidden = lambda s, l: all(s + i in L and L[s + i][0] != L.get(s - 1, (0,))[0] for i in range(l))       # nothing of this echo sounds on pulse 1
        for s, l, k, v in high:
            if sum(hidden(e, m) for e, m, *_ in echo if s <= e < s + l) >= 2: V.turns("tri", s * STEP, l * STEP, (k, low[s])); chord += range(s, s + l)
            elif any(s <= x < s + l and m <= 2 for x, m, *_ in long): V.turns("p2", s * STEP, l * STEP, (k, low[s]), 12, "p3"); used |= set(range(s, s + l))
            else: put("p2", s, l, k, "p3", 12); used |= set(range(s, s + l)); chord += [] if X.get(s, (0,))[0] == low[s] else [(s, l)]
        # the echo: on pulse 1 where the lead rests, else on pulse 2 between the chords; a lead note still held is its own echo
        for s, l, k, v in echo:
            i = 0
            while i < l:
                t = s + i; ch = None if t < b and t in L and L[t][0] == k else "p1" if t < b and t not in L else "p2" if t < b and t not in used else None
                m = 1
                if ch:
                    while i + m < l and t + m < b and (t + m not in L if ch == "p1" else t + m not in used and t + m in L): m += 1
                    V.sing(ch, t * STEP, m * STEP, k, 9, (1, 1))
                i += m
        # the triangle: the long line, with the chord's bottom note taking turns
        both = {s: l for s, l in (c for c in chord if isinstance(c, tuple))}; gone = {c for c in chord if not isinstance(c, tuple)}
        for s, l, k, v in long:
            t = s; e = s + l
            while t < e:
                if t in gone: t += 1; continue
                c = next((c for c in both if c <= t < c + both[c]), None)
                stop = min([e] + [x for x in [*both, *gone] if x > t] + ([c + both[c]] if c is not None else []))
                if c is None: put("tri", t, stop - t, k, "t")
                else: V.turns("tri", t * STEP, (stop - t) * STEP, (low[c], k, low[c], low[c]) if both[c] < 3 else (low[c], k))
                t = stop
        for s in both:
            if s not in X: put("tri", s, both[s], low[s], "t")
    hits = {}
    for t, rank, pitch, style in ((8, 0, 2, "kick"), (9, 1, 9, "snare"), (11, 2, 14, "open"), (10, 3, 15, "hat")):
        for s, l, k, v in N[t]:
            st, p, r = ("crash", 8, -1) if t == 11 and k < 30 else (style, 5 if t == 9 and k < 20 else 11 if t == 9 and k > 35 else pitch, rank)
            hits.setdefault(s, []).append((r, p, st, 0 if v >= 190 else -2 if v >= 140 else -4))
    return dict(V.parts(end * STEP), noise=voices.drums(hits, end))

def build():
    org = music.read_org(ORG); ls, le = org["loop"]
    blob, starts = voices.encode("Eyes of Flame", arrangement(org), NOISE, SRAM_ADDR, PAGES * 256, TEMPO, ls, le - ls)
    return org, bytes(blob), starts

if __name__ == "__main__":
    org, blob, starts = build()
    L = ["; generated by tools/eyes_of_flame.py - do not edit", "",
         f"; Eyes of Flame (Cave Story), {len(blob)} bytes, copied to ${SRAM_ADDR:04X} at RESET (core.asm)",
         f"define MUSIC_PAGES {(len(blob) + 255) // 256}", f"define MUSIC_BANK ${DATA_BANK:02X}",
         f"define MUSIC_SRAM_LO ${SRAM_ADDR & 0xFF:02X}", f"define MUSIC_SRAM_HI ${SRAM_ADDR >> 8:02X}",
         f"bank ${DATA_BANK:02X}", "org $8000", "Quote_MusicData:"]
    for i in range(0, len(blob), 16):
        L.append("  db " + ", ".join(f"${b:02X}" for b in blob[i:i + 16]))
    L += ["", f"; track ${TRACK:02X} (boss theme) header: music, then the 4 channel pointers (big-endian)",
          "bank $1F", f"org ${HEADER:04X}", "  db $00, " + ", ".join(f"${a >> 8:02X}, ${a & 0xFF:02X}" for a in starts)]
    L += dmc_bass.emit("EYES", HEADER, *BASS_AT, bass(org), org["loop"][1] * STEP, org["loop"][0] * STEP)
    open(OUT, "w").write("\r\n".join(L) + "\r\n")
    print(f"Eyes of Flame: {len(blob)} bytes, channels at " + " ".join(f"${a:04X}" for a in starts))
