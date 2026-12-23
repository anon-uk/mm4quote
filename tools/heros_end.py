"""Cave Story's "Hero's End" (CSE2 Requiem.org) for the Doctor stage map (stages 12-15), for MM4's sound driver.
-> hack/gen/heros_end.asm: track $44 (an empty slot of MM4's song table).

MM4 plays track $3B on that map, a one-shot of 384 frames; the map waits on its own timers, not on the music. The new song is a
one-shot of the same 384 frames: 48 sixteenths of 8 frames (112 BPM; the original is 140 ms a sixteenth, 107 BPM).
It is the first sentence of the theme, cut where it turns: the pickup and bars 1-2 of the melody (org steps 12-47, ending on the
dominant), then the melody's own C-B-A close (org steps 64-75) over A minor. Every melody note of those steps is played.
  pulse 1   the melody, swelling to the high E; vibrato on the long notes
  pulse 2   the original's broken chords (tracks 3-4), softly; at the end it climbs the A minor chord and holds the fifth
  triangle  the bass root held under each bar, struck like a timpani where a bar begins
  noise     the original's kick and snare places, very soft; a short roll into the last chord
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
import music
from straight_ahead import pulse, Channel

ORG = "CSE2/assets/resources/ORG/Requiem.org"
OUT = Path("hack/gen/heros_end.asm")
TRACK = 0x44
BANK, AT = 0x51, 0xA500             # the song's data, and the address the driver reads it at
ADDRESS, ROOM = 0xF000, 768         # Fortress_Read: $60B3 = 7, page $F (hack/music_ste.asm)
HEADER, STUB = 0x9AD0, 0x9AD9       # bank $1E, the free end of track $03's old data ($9AD0-$9AFF)
STEP = 6                            # driver ticks a sixteenth
TEMPO = 0x00C0                      # 0.75 ticks a frame: 8 frames a sixteenth
STEPS = 48
# the excerpt: (first org step, end, where it starts in the new song)
CUT = ((12, 48, 0), (64, 76, 36))

# level of each melody note, in order (the phrase rises to the high E and settles)
LEVELS = (12, 14, 13, 13, 14, 15, 15, 15, 13, 13, 15)
STYLES = {
    **{f"m{v}{d}": pulse(0x0C, v, d) for v in range(8, 16) for d in range(3)},       # melody: struck, gentle vibrato and a tail
    "arp": pulse(0x1A, 10, 1, 0xD0), "arp2": pulse(0x1A, 9, 1, 0xD0), "hold": pulse(0x0C, 10, 1),
    "bass": (6, 0xFF, 0x0C, 0), "timp": (6, 0xFF, 0x0C, 0),
    **{f"k{v}": (8, 0x12, 7, v, 6, 0xF0) for v in (8, 9)},
    **{f"s{v}": (8, 0x01, 7, v, 6, 0xF0) for v in (3, 4, 5, 6, 7)},
    "crash": (8, 0x03, 7, 7, 6, 0xF0)}


def melody(org):
    """the source's melody (track 1) in the excerpt: [(step, steps, midi)]"""
    N = music.org_notes(org["tracks"][1])
    return [(at + s - a, min(l, b - s), k + 24) for a, b, at in CUT for s, l, k, v in N if a <= s < b]


def arrangement(org):
    """-> {channel: [(tick, ticks, midi or noise pitch, style)]}"""
    p1 = []
    for (s, l, k), v in zip(melody(org), LEVELS, strict=True):
        if l >= 8:                                       # a long note opens bright and then rounds off
            p1.append((s * STEP, 12, k, f"m{v}2")); p1.append((s * STEP + 12, l * STEP - 12, k, f"m{v - 1}1"))
        else:
            p1.append((s * STEP, l * STEP, k, f"m{v}2" if l > 2 else f"m{v}1"))
    # pulse 2: bars 1 and 2 as written in tracks 3-4 (eighths); the close climbs A minor and holds its fifth
    T = music.org_notes(org["tracks"][3])
    p2 = [((s - 12) * STEP, l * STEP, k + 24, "arp" if s % 8 == 0 else "arp2") for s, l, k, v in T if 16 <= s < 48]
    p2 += [((36 + 2 * i) * STEP, 2 * STEP, k, "arp") for i, k in enumerate((45, 52, 57, 60))]
    p2.append((44 * STEP, 4 * STEP, 64, "hold"))
    # triangle: the lowest note of each bar held (A, G sharp, A), struck twice as it begins (a falling fourth: a timpani)
    tri = []
    for s, l, root in ((4, 16, 33), (20, 16, 32), (36, 12, 33)):
        t = s * STEP
        tri += [(t, 3, root + 19, "timp"), (t + 3, 3, root + 12, "timp"), (t + 6, l * STEP - 6, root, "bass")]
    # noise: kick where the source's track 8 has it, a brush where its track 9 has one; then the roll and a soft crash
    hits = {}
    for track, pitch, style in ((8, 2, "k8"), (9, 9, "s5")):
        for s, l, k, v in music.org_notes(org["tracks"][track]):
            if 16 <= s < 46: hits[s - 12] = (pitch, style)
    for i, s in enumerate((33, 34, 35)): hits[s] = (5, f"s{3 + i}")
    hits[36] = (8, "crash")
    at = sorted(hits)
    noise = [(s * STEP, (min(n, s + (6 if s == 36 else 2)) - s) * STEP, *hits[s]) for s, n in zip(at, at[1:] + [STEPS])]
    return dict(p1=p1, p2=sorted(p2), tri=tri, noise=noise)


def build():
    org = music.read_org(ORG)
    parts = arrangement(org)
    music.DIFF_STYLES = True
    blob, starts = [], []
    for name, ev in parts.items():
        kind = name if name in ("tri", "noise") else "pulse"
        assert all(a[0] + a[1] <= b[0] for a, b in zip(ev, ev[1:])) and ev[-1][0] + ev[-1][1] <= STEPS * STEP, name
        ch = Channel(kind); ch.style = None
        ch.cmd(4, 0, *([5, TEMPO >> 8, TEMPO & 255, 10, 0] if name == "p1" else [8, 0] if name == "tri" else []))
        music.encode_events(ch, ev, 0, STEPS * STEP, STYLES)
        assert all(isinstance(x, int) for x in ch.b), name
        starts.append(ADDRESS + len(blob))
        blob += ch.b + [0x17]                            # end: a one-shot
        print(f"Hero's End {name}: {len(ev)} notes, {len(ch.b) + 1} bytes")
    music.DIFF_STYLES = False
    assert len(blob) <= ROOM, len(blob)
    header = [0] + [b for a in starts for b in (a >> 8, a & 255)]
    return org, bytes(blob), header


def emit():
    org, blob, header = build()
    def db(raw): return ["  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]) for i in range(0, len(raw), 16)]
    L = ["; generated by tools/heros_end.py from CSE2's Requiem.org (Hero's End) - do not edit",
         f"; The Doctor stage map's jingle: track ${TRACK:02X}, {len(blob)} bytes read as ${ADDRESS:04X}+ ($60B3 = 7).",
         "bank $1E", f"org ${0x8A43 + 2 * TRACK:04X}", f"  db ${HEADER >> 8:02X},${HEADER & 255:02X}   ; song table",
         f"org ${HEADER:04X}", *db(header),
         f"org ${STUB:04X}",
         "Hero_Init:                      ; Running_Init, then: this song's data is in Mad Forest's table row",
         "  JSR Running_Init",
         "  LDA $C1", f"  CMP #${HEADER & 255:02X}", "  BNE +",
         "  LDA $C2", f"  CMP #${HEADER >> 8:02X}", "  BNE +",
         "  LDA #7", "  STA $60B3",
         "+", "  LDA #0", "  RTS", "  warnpc $9B01",
         f"bank ${BANK:02X}", f"org ${AT:04X}", *db(blob),
         "bank $39", "org $842D                       ; the Doctor map's song request (MM4: LDA #$3B)",
         f"  LDA #${TRACK:02X}"]
    OUT.write_text("\n".join(L) + "\n")
    print(OUT, len(blob), "bytes")


if __name__ == "__main__":
    emit()
