"""The weapon-get screen and the password / "Stage select, Continue" menu: the user's two Mega Man Unlimited recordings ("Get A Weapon", "Menu";
2026-12-26, not committed), written down from their spectra for MM4's sound driver. tools/mmu_music.py puts them in the ROM.
  GET   178 BPM, 16 bars that loop (the recording plays them twice): MM4's track $14      MENU  112 BPM, 4 bars, then a loop of 20: track $0D
Both are chip music without a drum kit: GET has a light kick on 1 and 3 and closed hats, MENU an open hat at the end of each bar and drops of the triangle.
Notation as in tools/datacenter_music.py; A/B = two notes in one sixteenth, T = a drop. Levels were measured: MENU's notes fall to 0.4 after a sixteenth."""
import datacenter_music as D, straight_ahead, voices
STEP = 6
def tempo(bpm): return round(bpm * 24 / 60 / 60.0988 * 256)

G = "G2*3 . G2*3 . G2*3 . "; F = "F2*3 . F2*3 . F2*3 . "; DS = "D#2*3 . D#2*3 . D#2*3 . "
GET = dict(tempo=tempo(178.02), bars=16, intro=0,
 lead=["D4*2 G4*6 A4*2 F4*6", "F4*8 f4*4 A3*2 A3*2", "A#3*2 A4*4 A#4*2 A4*2 G4*6", "G4*2 G4*10 G3*4", "A3*2 A#3*6 D4*4 G4*4", "G4*4 A#3*8 C4*4", "F4*2 C4*6 A#3*2 A#3*2 A3*4",
       "A3*2 A3*2 A3*2 A3*2 A3*2 A3*2 D4*4", "D4*2 G4*4 F4*2 G4*2 D4*4 D4*2", "D4*2 D4*4 C4*2 A#3*2 C4*6", "A3*4 A#3*2 A3*2 G3*2 D3*2 D3*4", "D3*2 D3*2 C3*2 D3*2 F3*4 A4*4",
       "A#4*2 G4*4 A#3*2 D4*2 A#3*2 C4*2 A#3*2", "F4*2 D4*2 A#3*2 C4*2 F4*2 C4*2 A#4*2 A4*2", "G4*2 F4*2 C4*8 D5*2 C5*2", "A#4*2 A4*2 G4*4 F4*4 D4*2 D4*2"],
 second=["A#4*2 A4*2 G4*2 D5*4 A#4*4 A#4*2", ".*2 C5*4 A#4*2 A#4*4 A4*2 F4*2", "A#4*2 C5*4 D5*4 C5*2 A#4*4", "A#4*6 C5*4 D5*2 A4*4", "A#4*2 A4*6 G4*4 A#4*4", "A#4*4 G4*4 A4*2 A#4*4 A4*2",
         "G4*2 A4*4 F4*2 C5*2 A4*2 F5*2 C5*2", "G5*2 C5*2 A5*2 C5*2 A#5*2 C5*2 A#4*2 A4*2", "A#4*2 A4*2 G4*2 D5*4 A#4*4 A4*2", "A4*2 C5*4 A#4*4 A4*4 F4*2", "F#4*2 G4*4 D5*2 G4*2 A#4*4 A4*2",
         "A4*2 G4*4 F4*4 D4*2 C4*4", "D4*2 D#4*10 F4*4", "F4*4 G4*8 F4*4", "C5*2 A#4*2 A4*2 A3*6 F5*2 D#5*2", "D5*2 C5*2 A#4*2 D4*2 C5*2 A4*4 A4*2"],
 bass=[G + "G3*3 .", G + "F2*3 .", F + "F3*3 .", F + "D#2*3 .", DS + "D#3*3 .", DS + "F2*3 .", F + "F3*3 .", "F2*3 . F2*2 A3*2 F#2*3 . G2*3 .", G + "G3*3 .", G + "F2*3 .", F + "F3*3 .", F + "D#2*3 .",
       DS + "D#3*3 .", DS + "F2*3 .", F + "F3*3 .", "F2*3 . F2*3 . F#2*3 . G2*3 ."],
 drums=["k.h. h.h. k.h. h.h."] * 15 + ["k.h. h.h. k.h. h.hh"])

RX = "F#3/E3 G#2 D#4 B2 G#2 D#4 B2 G#2 D#4 B2 G#2 D#4 G#2 F#3 D#4 G#3"; RY = "F#3/E3 F2 D#4 B2 F2 D#4 B2 F#2 D#4 B2 F#2 D#4 G2 D#3 D#4 G#3"
PX, PY = "g#2*15 f2", "f2*7 f#2*5 g2*3 g#2"                     # small letters: the soft voice under the triangle
FILL = "F#3/E3 F2 D#4 B2 F2 D#4 B2 F#2 D4/C4 A#3/G#3 G3/F3 G3/F3 E3/D#3 E3/D#3 F3 G#3"
L1 = ["A#4 G#4*2 B4*2 G#4 C#5*2 G#4 D#5*2 F#5*2 G5*2 G#5", "G5/F#5 G#3*2 B3 G#3*2 B3*2 G#3*2 G#3 D#4*2 D4*2 D#5", "F#5 D#5*2 D#5*2 D5 D#5*2 D5*2 C#5 B4*2 F#4*2 G#4"]
C1, C2 = "G#2*3 D#3*2 G#3 A#3*2 A#2*3 D#3*2 A#3 B3*2", ".*6 F#4*2 .*6 G#4*2"
B1, B2 = "G#3 D#3 B2 G#2*2 T A#2*2 A#3 F#3 D#3 A#2*2 T B2*2", "B3 G#3 D#3 B2*2 T A#2*2 A#3 F#3 D#3 A3 A#3 D#3 E3 G#2"
MENU = dict(tempo=tempo(112), bars=24, intro=4,
 lead=[".*16"] * 4 + L1 + ["G4/F#4 G#3*2 B3 G#3*2 D#4*2 D4*2 C#4 F#3*2 G3*2 G#4"] + L1 + ["G#4 F#4 D#4 D4 C#4 B3 G#3 B3 C#4*2 D#4*2 F#3*3 G#3"]
      + [C1, "B2*3 D#3 B2 B3 A#3*2 A#2*3 D#3 C#3 B2 A#2 G#3", C1, "B2*3 D#3 B2 B3 A#3*2 .*7 g#2"] + [".*16"] * 8,
 second=[PX, PY, PX, PY, PX, ". G#2*2 B2 G#2*2 B2*2 G#2*2 G#2 D#3*2 D3*2 g#2", PX, ". G#2*2 B2 G#2*2 D#3*2 D3*2 C#3 F#2*2 G2*2 g#2", PX, ". G#2*2 B2 G#2*2 B2*2 G#2*2 G#2 D#3*2 D3*2 g#2", PX,
         ". F#3 D#3 D3 C#3 B2 G#2 B2 C#3*2 D#3*2 F#2*3 .", C2, ".*6 F#4*2 .*8", C2, ".*6 G4*2 .*8"] + [PX, PY] * 4,
 bass=[RX, RY, RX, FILL, RX, RY, RX, RY, RX, RY, RX, "G3 F#3 D#3 D3 C#3 B2 G#2 B2 C#3*2 D#3*2 F#2*3 G#2", B1, B2, B1, "B3 G#3 D#3 B2*2 T A#2 . D#2 G#2 . G3 C#3 B2 A#2 G#3"] + [RX, RY, RX, RY, RX, RY, RX, FILL],
 drums=[".... .... .... ...o"] * 24)
THIN = range(8, 11)                                     # MENU: its melody comes again in the thin tone

# "Tyrant", the Doctor's theme (Cave Story's Dr.org, 93.75 BPM, 16 bars that loop): the scene after Dr. Cossack, track $07, from when he appears (user, 2026-12-26).
# One deep voice over drums: here the triangle has it at its own pitch, pulse 1 an octave above and pulse 2 softly two. The loop starts three bars in, so that
# the voice comes after one bar of drums and not after four
TY = ["B2*2 G#2*2 B2*2 C#3*2 D3*4 C#3*2 B2*2", ".*2 B2*2 G#2*2 G#2*2 F#2*4 G#2*4"]
TYRANT = dict(tempo=tempo(93.75), bars=16, intro=0, lead=[".*16"] + TY + ["B2*2 G#2*2 B2*2 C#3*2 D3*8", ".*16"] + TY + ["B2*2 G#2*2 B2*2 C#3*2 G#3*8"] + [".*16"] * 8,
 drums=["k.h.o.h. S.h.o.h.", "k.h.o.h. S.h.o.k."] * 8)
TYRANT["second"] = [" ".join(t if t[0] == "." else t.replace("3", "4").replace("2*", "3*", 1) for t in r.split()) for r in TYRANT["lead"]]; TYRANT["bass"] = TYRANT["lead"]

def line(rows):
    out = []
    for bar, text in enumerate(rows):
        s = 0
        for tok in text.split():
            n, _, l = tok.partition("*"); l = int(l or 1)
            if n != ".": out.append((bar * 16 + s, l, n))
            s += l
        assert s == 16, (bar, s, text)
    return out
key = lambda n: D.key(n[0].upper() + n[1:])

def build(song, base, name, unit=48):
    """-> (song bytes, channel starts, bass drums, ticks, loop tick)"""
    menu = song is MENU; song = {**song, "tyrant": song is TYRANT}; V = voices.Voices()
    if not song["intro"]:                               # the channels' settings come before an intro only: the first bar is one, and comes again at the end
        song = {**{k: v + v[:1] if isinstance(v, list) else v for k, v in song.items()}, "bars": song["bars"] + 1, "intro": 1}
    end = song["bars"] * 16
    for ch, rows in (("p1", song["lead"]), ("p2", song["second"])):
        for s, l, k in line(rows):
            t, n, soft = s * STEP, l * STEP, k[0].islower()
            if menu:
                if soft: V.put(ch, t, n, key(k), "g1", 5); continue
                duty = 0 if s // 16 in THIN and ch == "p1" else 2 if s // 16 in range(4, 7) and "4" in k + "5" and key(k.split("/")[0]) > 60 else 1; v = 14 if ch == "p1" else 10
                if "/" in k: a, b = k.split("/"); V.put(ch, t, 3, key(a), f"g{duty}", v - 2, tie=True); V.put(ch, t + 3, 3, key(b), f"g{duty}", v - 4); continue
                V.put(ch, t, 3, key(k), f"g{duty}", v, tie=True); V.put(ch, t + 3, 3, key(k), f"g{duty}", v - 2, tie=l > 1)
                if l > 1: V.put(ch, t + 6, n - 6, key(k), f"g{duty}", round(v * .45))
            elif song["tyrant"]: V.put(ch, t, n, key(k), "l2" if ch == "p1" else "l0", 13 if ch == "p1" else 7)
            elif ch == "p2": V.put(ch, t, n, key(k), "g0", 8)
            elif soft: V.put(ch, t, n, key(k), "g1", 5)
            elif l < 4: V.put(ch, t, n, key(k), "g1", 11)
            else: V.put(ch, t, 9, key(k), "g1", 11, tie=True); V.put(ch, t + 9, n - 9, key(k), "l1", 11)
    for s, l, k in line(song["bass"]):
        t, n = s * STEP, l * STEP
        if k == "T": D.fall(V.put, "tri", t, n, 420, 22.0, "t", tempo=song["tempo"])
        elif "/" in k: a, b = k.split("/"); V.put("tri", t, 3, key(a), "t", tie=True); V.put("tri", t + 3, 3, key(b), "t")
        elif song["tyrant"]: V.put("tri", t, n, key(k) - 12, "t")
        else: V.put("tri", t, n if menu else n - 3 * (l == 3), key(k), "t")
    hits, bass = D.drum_hits(song["drums"], end); hits = {s: [(r, p, st, max(2, round(v * (1 if song["tyrant"] else .55 if menu else .45)))) for r, p, st, v in h] for s, h in hits.items()}
    parts = dict(V.parts(end * STEP), noise=voices.drums(hits, end, STEP)); straight_ahead.Channel.TRIPLETS = (4, 8, 16)
    blob, starts = voices.encode(name, parts, straight_ahead.NOISE, base, 0x4000, song["tempo"], song["intro"] * 16, end - song["intro"] * 16, unit, STEP, D.STYLES)
    return bytes(blob), starts, bass, end * STEP, song["intro"] * 16 * STEP
