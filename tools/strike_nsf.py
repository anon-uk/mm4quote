"""Strike the Earth! (Shovel Knight, Plains of Passage) from the user's Shovel Knight NSF, track 4, for hack/register_song.asm.
User, 2026-12-22: "strike the earth should be in here"; five NES channels only ("Skip doing the FM voice stuff for extra compatability").
The NSF has eight voices: the 2A03's four and three of the VRC6. Not notes but the chip's own registers are kept, frame by frame:
  pulse 1   the lead, exactly as in the NSF; where it is all but silent for eight frames or more, another note of the pad
  pulse 2   the arpeggio, exactly, and the same in its silences
  triangle  the bass line and the kicks, exactly
  noise     the drums, exactly
  samples   the pad: the VRC6's three voices always form one chord; one held note of it, soft or loud with the original's volume
            (tools/dmc_bass.py pad()). Never on the triangle, which has no volume: it was a bubbling arpeggio, then a loud pulsing.
The NSF is not committed: STRIKE_NSF=<file> regenerates hack/gen/music_ste.asm, else the committed file is kept."""
import math, os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import register_song as R, dmc_bass as D

OUT, TRACK, HEADER = Path("hack/gen/music_ste.asm"), 4, 0x977D
START, LOOP = 750, 5120                                 # measured: from frame 750 on every state returns 5120 frames later
END = START + LOOP
HEARD, SWITCH, REST = .35, 20, 8                       # worth of a note the pulses have; cost of changing voice; frames
WEIGHT = (1, 1.1, .45)                                  # loudness of a VRC6 voice at the same volume (the saw's is a quarter of its register)
SOFT, LOUD, FOLD, SHORT = 1.5, 7, .75, 4                # pad: volumes from which it sounds, is loud; worth of a note an octave off; frames
DUTY = 0x00                                             # the pad on a pulse: 12.5%, the nearest to the VRC6's 1/16
CPU = 1789773
AT = [(0x5E, 0xB000, 0x1000), (0x53, 0xA000, 0x1000), (0x61, 0xAA00, 0x1000), (0x54, 0xA600, 0xA00), (0x60, 0xA600, 0xA00), (0x60, 0xB600, 0xA00)]

def load(path):
    import nsf
    c = nsf.run(nsf.NSF(path), TRACK, END + 8); return c, nsf.channel_states(c)

def arrange(frames, st):
    """-> {channel: [state per frame]}: p1/p2/tri (three registers), noise (two), bass (note of tools/dmc_bass.py, 0 = rest)"""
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
    tri = []
    for x in regs: tri.append((0x81, x[10], x[11] & 7) if x[8] & 0x7F else (0x00, *(tri[-1][1:] if tri else (0, 0))))
    # the pad: the VRC6's three voices always change together, a chord at a time. One note of each is held on the samples: the one
    # missed most, that is loud and not in the pulses' notes, with some weight on staying with the same voice so that it sings one line
    V = ("v1", "v2", "saw"); K = [tuple(None if (k := pitch(st[g][n])) is None or st[g][n][1] < 1 else k for n in V) for g in range(END)]
    near = lambda a, b: a is b or a is not None and b is not None and abs(a - b) < .7
    chords = []; g = 0
    while g < END:
        a = g
        while g < END and all(near(x, y) for x, y in zip(K[g], K[a])): g += 1
        chords.append((a, g))
    P = list(D.pad()); loud = lambda g, i: st[g][V[i]][1] * WEIGHT[i] if K[g][i] is not None else 0
    def at(k):                                          # -> the pad's note for it, and what that is worth
        k = round(k); return (k, 1) if k in P else next(((k + o, FOLD) for o in (-12, 12) if k + o in P), (None, 0))
    stay = [[0] * 3 for _ in range(END)]                 # how long each voice keeps its note: a slide is not a note to hold
    for i in range(3):
        g = 0
        while g < END:
            a = g
            while g < END and near(K[g][i], K[a][i]): g += 1
            for x in range(a, g): stay[x][i] = g - a
    best = [(0, None)] * 3; back = []
    for a, b in chords:
        said = [x for g in range(a, b) for x in (pitch(st[g]["p1"]), pitch(st[g]["p2"])) if x is not None]; now = []; link = []
        for i in range(3):
            k = K[a][i]; gain = 0
            if k is not None:
                gain = sum(min(8, loud(g, i)) for g in range(a, b)) * at(k)[1]
                if sum(abs(x - k) < .5 for x in said) >= 3: gain *= HEARD
                if stay[a][i] < SHORT: gain -= SWITCH
            j = max(range(3), key=lambda j: best[j][0] - (0 if j == i else SWITCH)); now.append((best[j][0] - (0 if j == i else SWITCH) + gain, None)); link.append(j)
        best = now; back.append(link)
    i = max(range(3), key=lambda i: best[i][0]); hold = [None] * END; note = [0] * END; who = [0] * END
    for (a, b), link in zip(reversed(chords), reversed(back)):
        q = next((x for x in (i, 1, 0, 2) if K[a][x] is not None and at(K[a][x])[1] and stay[a][x] >= SHORT), None)
        if q is not None:
            n = D.PAD + 2 * P.index(at(K[a][q])[0])
            for g in range(a, b): hold[g] = K[g][q]; note[g] = n; who[g] = q
        i = link[i]
    # each note on its own: loud for SHORT frames at least where it starts loud, soft while the original is heard; nothing shorter than
    # SHORT frames (a shorter note or rest joins what came before it)
    struck = {g for g in range(1, END) if note[g] and note[g] == note[g - 1] and loud(g, who[g]) > loud(g - 1, who[g - 1]) + 1}
    out = []; g = 0
    while g < END:
        a = g; n = note[a]
        while g < END and note[g] == n and (g == a or g not in struck): g += 1
        l = g - a
        if l < SHORT and out: out += [out[-1]] * l; continue
        v = [loud(x, who[x]) if n else 0 for x in range(a, g)]; heard = sum(x >= SOFT for x in v)
        if not heard: out += [0] * l; continue
        up = sum(x >= LOUD for x in v); up = 0 if not up else min(l, max(SHORT, up)); up = l if l - up < SHORT else up
        end = max(up, max(i for i, x in enumerate(v) if x >= SOFT) + 1); end = l if l - end < SHORT else max(end, min(l, up + SHORT) if end > up else end)
        end = l if l - end < SHORT else end
        out += [n + 1] * up + [n] * (end - up) + [0] * (l - end)
    pad = out
    # the pulses' near-silences: the other notes of the chord
    for p, other in ((p1, None), (p2, p1)):
        g = 0
        while g < END:
            if p[g][0] & 15 > 2: g += 1; continue
            a = g
            while g < END and p[g][0] & 15 <= 2: g += 1
            if g - a < REST: continue
            x = a + 1
            while x < g - 1:
                have = [hold[x]] + ([69 + 12 * math.log2(CPU / 16 / ((other[x][1] | other[x][2] << 8) + 1) / 440)] if other and other[x][0] & 15 and (other[x][1] | other[x][2] << 8) > 7 else [])
                q = next((q for q in (1, 0, 2) if K[x][q] is not None and not any(near(K[x][q], h) for h in have)), None)
                if q is None: x += 1; continue
                b = x
                while b < g - 1 and near(K[b][q], K[x][q]): b += 1
                if b - x >= 4:
                    per = round(CPU / (16 * 440 * 2 ** ((K[x][q] - 69) / 12))) - 1
                    for z in range(x, b): p[z] = (DUTY | 0x30 | min(7, max(1, round(loud(z, q) * 1.3))), per & 255, per >> 8)
                x = max(b, x + 1)
    return dict(p1=p1, p2=p2, tri=tri, noise=noise, bass=[(b,) for b in pad])

def main():
    src = os.environ.get("STRIKE_NSF")
    if not src: print("Strike the Earth: retaining generated data (set STRIKE_NSF)"); return
    ch = arrange(*load(src)); L = ["; generated from the untracked NSF by tools/strike_nsf.py (STRIKE_NSF) - do not edit"]
    L += R.emit("STE", HEADER, ch, START, AT); OUT.write_text("\n".join(L) + "\n"); return ch

if __name__ == "__main__": main()
