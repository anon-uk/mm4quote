"""Strike the Earth! (Shovel Knight, Plains of Passage) from the user's Shovel Knight NSF, track 4, for hack/register_song.asm.
User, 2026-12-22: "strike the earth should be in here"; five NES channels only ("Skip doing the FM voice stuff for extra compatability").
The NSF has eight voices: the 2A03's four and three of the VRC6. Not notes but the chip's own registers are kept, frame by frame:
  pulse 1   the lead, exactly as in the NSF; where it is all but silent for ten frames or more, another note of the pad
  pulse 2   the arpeggio, exactly
  noise     the drums, exactly
  triangle  the first frames of every kick, exactly; otherwise the pad: the VRC6's three voices always form one chord, one held note of it
  samples   the triangle's bass line (tools/dmc_bass.py's samples)
The NSF is not committed: STRIKE_NSF=<file> regenerates hack/gen/music_ste.asm, else the committed file is kept."""
import math, os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import register_song as R

OUT, TRACK, HEADER = Path("hack/gen/music_ste.asm"), 4, 0x977D
START, LOOP = 750, 5120                                 # measured: from frame 750 on every state returns 5120 frames later
END = START + LOOP
KICK = 5                                                # frames of a kick kept on the triangle
HEARD, SWITCH, REST = .35, 40, 10                       # worth of a note the pulses have; cost of changing voice; frames
DUTY = 0x40                                             # the pad on pulse 1: 25%
CPU = 1789773
AT = [(0x5E, 0xB000, 0x1000), (0x53, 0xA000, 0x1000), (0x61, 0xAA00, 0x1000), (0x54, 0xA600, 0xA00), (0x60, 0xA600, 0xA00), (0x60, 0xB600, 0xA00)]

def load(path):
    import nsf
    c = nsf.run(nsf.NSF(path), TRACK, END + 8); return c, nsf.channel_states(c)

def arrange(frames, st):
    """-> {channel: [state per frame]}: p1/p2/tri (three registers), noise (two), bass (MIDI note, 0 = rest)"""
    pitch = lambda s: 69 + 12 * math.log2(s[0] / 440) if s[0] and s[1] else None
    r = [0] * 24; regs = []
    for apu, _ in frames[:END]:
        for a, v in apu: r[a - 0x4000] = v
        regs.append(list(r))
    p1 = [(x[0], x[2], x[3] & 7) for x in regs]; p2 = [(x[4], x[6], x[7] & 7) for x in regs]
    # a silent pulse keeps its last period: fewer changes, same sound
    for q in (p1, p2):
        for g in range(1, END):
            if not q[g][0] & 15: q[g] = (0x30, q[g - 1][1], q[g - 1][2])
    noise = [(x[12] if x[12] & 15 else 0x30, x[14] if x[12] & 15 else 0) for x in regs]
    T = [pitch(s["tri"]) for s in st[:END]]; kick = [False] * END; g = 0
    while g < END:                                      # a kick: the triangle falls more than a semitone in a frame
        if T[g] is not None and g + 1 < END and T[g + 1] is not None and T[g] - T[g + 1] > 1:
            a = g
            while g + 1 < END and T[g + 1] is not None and T[g] - T[g + 1] > .3: g += 1
            for x in range(a, g + 1): kick[x] = True
        g += 1
    bass = [0 if kick[g] or T[g] is None else round(T[g]) for g in range(END)]
    # the pad: the VRC6's three voices always change together, a chord at a time. The triangle holds one note of each chord (never
    # an arpeggio: user, 2026-12-22, "sounds like a bubble machine is in the background"): the one missed most, that is loud and
    # not in the pulses' notes, with some weight on staying with the same voice so that it sings one line
    V = ("v1", "v2", "saw"); K = [tuple(None if (k := pitch(st[g][n])) is None or st[g][n][1] < 2 else k for n in V) for g in range(END)]
    near = lambda a, b: a is b or a is not None and b is not None and abs(a - b) < .5
    chords = []; g = 0
    while g < END:
        a = g
        while g < END and all(near(x, y) for x, y in zip(K[g], K[a])): g += 1
        chords.append((a, g))
    best = [(0, None)] * 3; back = []
    for a, b in chords:
        said = [x for g in range(a, b) for x in (pitch(st[g]["p1"]), pitch(st[g]["p2"])) if x is not None]; now = []; link = []
        for i, n in enumerate(V):
            k = K[a][i]; gain = 0
            if k is not None:
                gain = sum(min(8, st[g][n][1]) for g in range(a, b)) * ((1, 1.15, 1)[i])
                if sum(abs(x - k) < .5 for x in said) >= 3: gain *= HEARD
            j = max(range(3), key=lambda j: best[j][0] - (0 if j == i else SWITCH)); now.append((best[j][0] - (0 if j == i else SWITCH) + gain, None)); link.append(j)
        best = now; back.append(link)
    i = max(range(3), key=lambda i: best[i][0]); hold = [None] * END; voice = [None] * END
    for (a, b), link in zip(reversed(chords), reversed(back)):
        q = i if K[a][i] is not None else next((x for x in (1, 0, 2) if K[a][x] is not None), None)
        for g in range(a, b): voice[g] = q; hold[g] = None if q is None else K[g][q]
        i = link[i]
    g = 0
    while g < END:                                      # the lead's near-silences: another note of the chord
        if p1[g][0] & 15 > 2: g += 1; continue
        a = g
        while g < END and p1[g][0] & 15 <= 2: g += 1
        if g - a < REST: continue
        x = a + 1
        while x < g - 1:
            q = next((q for q in (1, 0, 2) if K[x][q] is not None and not near(K[x][q], hold[x])), None)
            if q is None: x += 1; continue
            b = x
            while b < g - 1 and near(K[b][q], K[x][q]): b += 1
            if b - x >= 5:
                per = round(CPU / (16 * 440 * 2 ** ((K[x][q] - 69) / 12))) - 1
                for z in range(x, b): p1[z] = (DUTY | 0x30 | min(7, max(2, st[z][V[q]][1])), per & 255, per >> 8)
            x = max(b, x + 1)
    tri = []; n = 0
    for g in range(END):
        n = n + 1 if kick[g] else 0
        if 0 < n <= KICK: x = regs[g]; tri.append((0x81, x[10], x[11] & 7)); continue
        if hold[g] is None: tri.append((0x00, tri[-1][1] if tri else 0, tri[-1][2] if tri else 0)); continue
        per = round(CPU / (32 * 440 * 2 ** ((hold[g] - 69) / 12))) - 1; tri.append((0x81, per & 255, per >> 8))
    return dict(p1=p1, p2=p2, tri=tri, noise=noise, bass=[(b,) for b in bass])

def main():
    src = os.environ.get("STRIKE_NSF")
    if not src: print("Strike the Earth: retaining generated data (set STRIKE_NSF)"); return
    ch = arrange(*load(src)); L = ["; generated from the untracked NSF by tools/strike_nsf.py (STRIKE_NSF) - do not edit"]
    L += R.emit("STE", HEADER, ch, START, AT); OUT.write_text("\n".join(L) + "\n"); return ch

if __name__ == "__main__": main()
