"""The data centre's theme (stage 4): the user's Yokuman stage recording (Mega Man Unlimited, "Deathtrap Mirage"; 2026-12-24, not
committed) written down from its spectrum for MM4's sound driver. The score is below, so the build needs no source.
tools/mmu_music.py puts it in the ROM, with its stage select and stage start.
162 BPM (a sixteenth is 92.6 ms); 4 bars of intro, then a loop of 48: A (4-19), B (20-35), C (36-51). The recording is itself chip
music with the same voices, so each has its own channel:
  pulse 1   the lead                pulse 2   the thin line behind it (12.5% duty) or the lead's second voice; the yoku block's
                                     appearing (BLOCKS), a square that slides up from A3 (user: "a yoku block appearing")
  triangle  the bass, and the tom drops of part B      noise  the drums      samples  the bass drum
Score: a bar is sixteen sixteenths; NOTE*n lasts n of them (1 without *), "." is a rest, "/" slides up into the next note.
Drums: k bass drum, S snare, g ghost snare, h hat, o open, C crash, r roll (louder and louder)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import dmc_bass, straight_ahead, voices

STEP, INTRO, END, TEMPO = 6, 4 * 16, 52 * 16, 0x0114
# slides are the driver's own ($0D v), straight lines in the period as in the recording: v / 2 timer steps a frame from C3 to B3 (timer
# 452-904), half of that in each octave above
STYLES = {"t": (6, 0xF0, 0x0D, 0, 0x0C, 0), "th": (6, 0xE0, 0x0D, 0, 0x0C, 0), **{f"t{n}": (6, 0xF0, 0x0D, n, 0x0C, 0) for n in range(128)},
          **{f"b{d}{n}": straight_ahead.pulse(0x3A, 15, d, 0xF0, n) for d in (0, 1, 2) for n in range(128)}}
TOM = {"T": (120, 18.0), "t": (155, 27.6), "m": (185, 14.2)}  # the toms: the timer at the start, steps a frame

LEAD = {
 0: "D5 D4 D6 G#5 A4 C6 A5 G4 F6 D5 F5 A5 D6 A4 F6 G5", 1: "D5 D4 D6 C6 F#5 G#4 D5 E4 F6 D5 F5 A5 F6 A4 A6 F5",
 2: 0, 3: ".*12 D6 v*2 .",
 4: "C#4 D4 A3*2 / A4 G#4*10", 5: "E4 F4 D4*2 / C5 B4*6 A4*2 G4*2", 6: "A4*2 D4*10 .*4", 7: ".*16",
 8: "F4*6 E4 F4 G4*2 A4*3 A#4 A4*2", 9: "A4*2 G4*4 F4*4 G4*4 F4*2", 10: "A4*2 D4*8 .*6", 11: ". D3*3 . E3 C3 D3 D3*2 F3*2 .*4",
 12: "E4 F4 D4*2 / C5 B4*10", 13: "G4 G#4 F4*2 / D#5 D5*8 E5*2", 14: "F5*2 D6*10 .*4", 15: ".*12 F5 E5 D5 C5",
 16: "D5*6 C5 D5 F5*8", 17: "G5*6 F5 G5 G#5 A5 G5*2 F5*2 E5*2", 18: "E5*10 F5*2 E5*2 D5*2", 19: "D5*12 D6 D5 G5 F5",
 20: "D4*4 F4*2 E4*4 F4*2 G4*2 G#4 A4", 21: "A4*2 G4*2 D4*2 F#4 G4*3 F4*2 C4*2 C#4*2", 22: 20, 23: "A4*2 C5*4 B4*4 A#4*4 A4*2",
 24: 20, 25: 21, 26: 20, 27: "A4*2 C5*4 E5*2 F5*2 E5*2 D5*2 C5*2",
 28: "D5*4 F5*2 E5*4 F5*2 G5*2 G#5 A5", 29: "A5*2 G5*2 D5*2 F#5 G5*3 F5*2 C5*2 C#5*2", 30: 28, 31: "A5*2 C6*4 B5*4 A#5*4 A5*2",
 32: 28, 33: 29, 34: 28, 35: "A5*2 C6*4 D6*2 F6 E6 D6 C6 A5 G5 F5 E5",
 36: "A#4*4 D5*2 C5*4 D5*2 E5*3 F5", 37: "F5*2 E5*2 F5*2 F#5 G5*3 A5*4 C6*2", 38: "D6*2 D6*8 .*6", 39: ".*16",
 40: 36, 41: "F5*2 E5*2 D5*2 B4 C5*3 A4*2 E5*2 C5*2", 42: "D5*10 .*6", 43: "D5 C5 A4 G#4 G4 F4 D4 F4 G4 D4 G#4 D4 G4 F4 C4 D4",
 44: 36, 45: 37, 46: 38, 47: "C4*2 D4*6 E4 F4*6 E4", 48: 36, 49: 41, 50: 42, 51: "A4*2 G4*2 A3*2 D#4*4 D4*2 G3*2 G#3*2"}
# the sound of a yoku block appearing (user, 2026-12-24), played in rhythm on pulse 2: a square that slides from A3 up to B3, or on
# to C4 in the shortest and the longest. {bar: "first sixteenth*length ..."}; it goes before the second voice
BLOCKS = {3: "0*4 4*4 8*4", **{b: "12*4" for b in (7, 11, 15, 21, 29)}, 23: "12*1 13*1 14*1 15*1", 25: "12*2 14*1 15*1", 27: "10*2 12*4", 31: "12*2 14*2",
          32: "0*8 8*8", 33: "0*8 8*2 10*2 12*2 14*2", 34: "0*4 4*4 8*4 12*4", 35: "0*4 4*4",
          **{b: "2*2 4*2 6*4 10*2 12*2 14*2" for b in (38, 42, 46, 50)}, **{b: "0*2 2*2 4*2 6*4 10*2 12*2 14*2" for b in (39, 43, 47)}}
SLIDE = {1: (60, 90), 2: (59, 13), 4: (59, 6), 8: (60, 5)}      # length: where it ends, the driver's slide
SECOND = {
 0: "D6 C6 A5 G#5 D6 C6 A5 G#5 D6 C6 A5 G#5 .*4", 1: ".*16", 2: "D6 C6 A5 G#5 D6 C6 A5 G#5 .*8", 3: "D3*4 D4*2 D3*2 D3 E3*3 F3 G3 A3 C4",
 4: ". D4*3 C4*3 D4 . D4 C4*2 . C4 A3 C4", 5: ". D4*3 C4*3 D4 . D4 F4 A3 . A3 . C4", 6: "C4 . D3*2 . F3 D3 F#3 G3*2 F3*2 C3*2 C#3*2", 7: ". A4 D4*2 . E4 D4 F4 F4*2 G4*2 F4*2 E4*2",
 8: ". D4*3 C4*3 D4 . D4 C4*2 . C4 A3 C4", 9: ". F4*3 E4*3 F4 . G4 A4*2 . C5 A4*2", 10: "C#5 D5*3 C5*3 D5 . D5 F5 A4 E5 A4 D5 C5", 11: "C#5 D5*3 D#5 E5 C5 D5 D5*2 F5*2 D#5 E5 D#5*2",
 12: "C#4 D4 A3*2 / A4 G#4*10", 13: "E4 F4 D4*2 / C5 B4*8 C5*2", 14: "D5*2 A4*10 .*4", 15: "F4*2 E4*2 .*2 E4*2 F4*2 .*2 A3 A#3 A#3 B3",
 16: "F4*6 E4 F4 A4*8", 17: "C5*7 D5*2 F5 E5*2 D5*2 C5*2", 18: "C5*10 D5*2 C5*2 A4*2", 19: "D3*6 C3 D3*3 D4*2 A3*4",
 20: "A3*2 D4 D3 D4*2 C4*2 G#3 D3 D4 D3 C4 D3 A3 D3", 21: "G#3 D3 D4 D3 C4 D3 A3 D3 G#3 A3 D4 A3 A3*2 A#3*2", 22: 20, 23: "G#3 D3 D4 D3 C4 D3 A3 D3 G#3 A3 D4 A3 A#3*2 F3*2",
 24: 20, 25: 21, 26: 20, 27: 23,
 28: "A4*2 D4 D3 D5*2 C5*2 G#3 D3 D4 D3 C4 D3 A3 D3", 29: 21, 30: 28, 31: 23, 32: 28, 33: 21, 34: 28, 35: "G#3 D3 D4 D3 C4 D3 A3 D3 . . F6 E6 D6 C6 A5 G5",
 36: "F4*4 A#4*2 A4*4 A#4*2 C5*2 C#5 D5", 37: "D5*2 C5*2 D5*2 D#5 E5*3 F5*4 E5*2", 38: "D5*10 .*6", 39: ". D4*2 D3 . D3 D4*2 E4 F4 . F4 . F4*2 E4",
 40: 36, 41: "D5*2 C5*2 A#4*2 G#4 A4*3 F4*2 C5*2 G4*2", 42: "A4*10 .*6", 43: ". . D5 C5 A4 G#4 G4 F4 D4 F4 G4 D4 G#4 D4 G4 F4",
 44: 36, 45: 37, 46: 38, 47: "C5*2 D5*6 E5 F5*6 E5", 48: 36, 49: 41, 50: 42, 51: "D4*2 C4*2 D3*2 G#3*4 G3*2 C3*2 C#3*2"}
A = "D3*2 F3*2 D4*2 D3*2 D3*2 F3*2 D4*2 F3*2"; A2 = "D3*2 F3*2 D4*2 D3*2 D3*2 E3*2 F3*2 G3*2"; LOW = "D2*2 D3*2 D2*2 C3*2 D2*2 A2*2 G#2*2 G2*2"; UP = "D2*2 D3*2 D2*2 C3*2 D2*2 D3*2 C3*2 F3*2"
C1, C2, C3, C4 = ("A#2*2 A#3*2 D2*2 A#2*2 F3*2 A#2*4 C3*2", "C4*2 C3*2 D2*2 A2*2 A3*2 A2*2 C3*2 A2*2", "D2*2 F2*2 D2*2 A2*4 G2*2 F2*2 G2*2", "D3*2 C3*2 D2*2 G#2*4 G2*2 C2*2 C#2*2")
B = "D3*2 t*2 D2*2 D4*2 m*2 D2*6"
BASS = {0: "D3*4 .*2 D4*4 .*2 F3*2 A3*2", 1: "F4*4 .*2 C3*4 .*2 C#3*4", 2: "D3*2 .*2 D4*2 F3*4 D3*2 C3*2 D3*2", 3: "G#3*4 G3*4 F3*4 D3*2 D3 D#3",
 4: A, 5: A2, 6: "A3*4 D4*2 D3*2 .*2 A3*2 D4*2 C4*2", 7: "A3*4 D4*2 D3*2 .*2 D3*2 C3*2 D4*2", 8: A, 9: A2, 10: 6, 11: 7,
 12: "D3*2 E3*2 F3*2 D3 G3*3 F3*2 C3*2 C#3*2", 13: "D3*2 E3*2 F3*2 D3 G3*3 G#3*2 G3*2 F3*2", 14: "D3*2 E3*2 F3*2 D3 G3*3 F3*2 D3*2 C3*2", 15: "D3*2 C3*2 A2*2 G#2*4 G2*2 F2*2 E2*2",
 16: "A#2*12 A#3*2 A#2*2", 17: "C3*12 C4*2 C3*2", 18: "C#3*10 A2*2 G2*2 A2*2", 19: "D3*2 D2*2 D3*2 D2*2 D3*2 T . T*4",
 **{b: B for b in (20, 22, 24, 26, 28, 30, 32, 34)}, 21: LOW, 25: LOW, 29: LOW, 33: LOW, 23: UP, 27: UP, 31: UP, 35: "D2*2 D3*2 D2*2 A#3*2 T*4 T*4",
 **{36 + 4 * i + j: x for i in range(4) for j, x in enumerate((C1, C2, C3, C4))}, 51: "D3*2 C3*2 D2*2 G#2*4 G2*2 C2*2 C#2*2"}
G, ROLL, B1, B2 = "khkh Shkk hgkh Shkh", "khkh Shkk hgkh rrrr", "C.S. .ho. khkh Shkh", "hhkh Shkh hhkh rrrr"
C = "khoo Shho kooo Shho"
DRUMS = {0: "C.h. h.h. h.h. h.h.", 1: "h.h. h.h. h.h. h.h.", 2: "khkh hhkh Shhh khkh", 3: "rrrr rrrr rrrr SSSS", **{b: G for b in (*range(4, 19), 36, 37, 40, 41, 44, 45, 48, 49)},
 7: "khkh Shhk hkkh oorr", 11: "khkh Shhk hkkh oorr", 6: "khkh Shhk hkkh Shhh", 10: "khkh Shhk hkkh Shhh", 14: "khkh Shhk hkkh Shhh", 15: ROLL, 16: "Chhh Shkh khhh Shkh", 17: "khhh Shkh ohkh Shhh", 18: "khkk Shkk khhh Shkh",
 19: "khkk Shkk kkkk rrrr", **{b: B1 for b in (20, 22, 24, 26, 28, 30)}, 21: B2, 23: B2, 25: B2, 27: B2, 29: ROLL, 31: "khkh Shkk hSoo korr",
 32: "Cooo Shkk hooo Shkh", 33: "kooo Shkk hoko Soko", 34: "kChh kChh SChh SChh", 35: "kChh kChh S.g. rrrr", **{b: C for b in (38, 39, 42, 43, 46, 47, 50)}, 51: "k.k. k.k. rrrr rrrr"}

def key(n):
    i = 2 if n[1] == "#" else 1
    return {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[n[0]] + (i == 2) + 12 * (int(n[i:]) + 1)

def line(score):
    """-> [(sixteenth, length, key or one of / T t m v)]"""
    out = []
    for bar in range(END // 16):
        text = score[bar]; s = 0
        while isinstance(text, int): text = score[text]
        for tok in text.split():
            n, _, l = tok.partition("*"); l = int(l or 1)
            if n != ".": out.append((bar * 16 + s, l, n if n in "/Ttmv" else key(n)))
            s += l
        assert s == 16, (bar, s, text)
    return out

# held notes fall back every two sixteenths, like an echo: (bars, first sixteenth, volumes)
E4, E10 = (15, 6), (15, 6, 10, 5, 7)
ECHO = {"p1": {**{(b, s): E4 for b in (36, 40, 44, 48) for s in (0, 6)}, **{(b, s): E4 for b in (20, 22, 24, 26, 28, 30, 32, 34) for s in (0, 6)},
               **{(9, s): E4 for s in (2, 6, 10)}, (6, 2): E10, (10, 2): E10[:4], (14, 2): E10, (42, 0): E10, (50, 0): E10, (18, 0): (15, 11, 15, 11, 15),
               **{(b, 2): (6, 9, 5, 8) for b in (38, 46)}, **{(b, 12): (15, 11) for b in (36, 40, 44, 48)}},
        "p2": {**{(b, s): E4 for b in (36, 40, 44, 48) for s in (0, 6)}, (14, 2): E10}}

def blocks(bar): return [tuple(map(int, x.split("*"))) for x in BLOCKS[bar].split()]
BLOCK_VOL = 14

def drum_hits(rows, end, sections=()):
    """-> ({sixteenth: tools/voices.py hits}, [bass drum samples])"""
    hits = {}; bass = []
    for bar in range(end // 16):
        text = rows[bar]
        while isinstance(text, int): text = rows[text]
        text = text.replace(" ", ""); assert len(text) == 16, (bar, text)
        run = 0; total = text.count("r")
        for i, c in enumerate(text):
            s = bar * 16 + i; h = hits.setdefault(s, [])
            if i == 0 and bar in sections: h.append((-1, 13, "crash", 0))
            if c == "k": h.append((0, 2, "kick", 0)); bass.append((s * STEP, 5, dmc_bass.KICK))
            elif c == "S": h.append((0, 10, "snare", 0)); h.append((1, 12, "ghost", 2))
            elif c == "g": h.append((0, 11, "ghost", 1))
            elif c == "h": h.append((2, 15, "hat", -1 if i % 2 == 0 else -3))
            elif c == "o": h.append((2, 13, "open", 0 if i % 2 else -2))
            elif c == "C": h.append((0, 13, "crash", -1))
            elif c == "r": h.append((0, 10 + run % 2, "snare", -5 + 5 * run // max(1, total - 1))); run += 1
            if not h: del hits[s]
    return hits, bass

def fall(put, ch, t, n, at, step, style, vol=15, tempo=None, first=None):
    """a pitch that falls from timer value `at` by `step` a frame, in pieces of 3 ticks with the slide each needs"""
    f = 3 * 256 / (tempo or TEMPO); up = 12 * (ch == "tri"); key = min(range(28, 90), key=lambda k: abs(voices.per(k + up) - 1 - (first or at + step * f / 2)))
    put(ch, t, 3, key, style + "0", vol, tie=True); p = voices.per(key + up) - 1; v = 0; at += 1.5 * step   # (the slide starts late)
    for i in range(1, n // 3):
        want = (at + step * f * (i + 1) - p) / f; o = 0; q = p + want * f / 2
        while q < 452: q *= 2; o += 1
        x = round(want * 2 * 2 ** o); v = v if v and abs(x - v) < .12 * v else max(2, min(127, x)); p += v / 2 / 2 ** o * f
        put(ch, t + 3 * i, 3, 28, f"{style}{v}", vol, tie=i < n // 3 - 1)

def arrangement():
    """-> {channel: [(tick, ticks, key, style)]} for tools/voices.py. Tones and levels are the recording's, measured bar by bar"""
    V = voices.Voices(); put = V.put; lead = line(LEAD); busy = {x for s, l, k in lead for x in range(s, s + l)}
    def hold(ch, t, n, k, duty, vol):
        """a long note opens into a gentle vibrato after a beat, or has its echoes"""
        e = ECHO[ch].get(divmod(t // STEP, 16))
        if e:
            for i, x in enumerate(e):
                if i * 12 < n: put(ch, t + i * 12, min(12, n - i * 12), k, f"g{duty}", x, tie=(i + 1) * 12 < n)
            return
        if n < 36: put(ch, t, n, k, f"g{duty}", vol); return
        put(ch, t, 24, k, f"g{duty}", vol, tie=True); put(ch, t + 24, n - 24, k, f"l{duty}", vol)
    def scoop(ch, t, k, duty, vol):                     # a sixteenth that slides up into key k
        put(ch, t, 3, k - 6, f"b{duty}0", vol, tie=True); put(ch, t + 3, 3, k, f"b{duty}127", vol)     # (the note itself is struck: the slide ends below it)
    for i, (s, l, k) in enumerate(lead):
        t, n, bar = s * STEP, l * STEP, s // 16; duty = 1 if 20 <= bar < 28 or bar == 43 else 0 if bar in (11, 47) else 2
        vol = 10 if bar == 47 else 12 if bar == 51 else 15
        if bar in (38, 46): vol = 14
        if k == "/": scoop("p1", t, lead[i + 1][2], duty, vol)
        elif k == "v": fall(put, "p1", t, n, 100, 35, "b2", vol)     # a zap: falls from the note before
        elif i + 1 < len(lead) and lead[i + 1][2] == "v": put("p1", t, n, k, "b20", vol, tie=True)
        elif bar < 3: put("p1", t, n, k, "g2", 15)
        else: hold("p1", t, n - (3 if l % 2 == 0 and l < 10 and k != 86 else 0), k, duty, vol)
    second = line(SECOND)
    for i, (s, l, k) in enumerate(second):
        t, bar, q, ch = s * STEP, s // 16, s % 16, "p2"
        if bar in BLOCKS and k != "/":                  # the blocks have this channel: the line goes on in the lead's rests
            on = {x for a, m in blocks(bar) for x in range(a, a + m)}
            if q in on:
                if busy & set(range(s, s + l)): continue
                ch = "p1"
            else: l = next((x - q for x in range(q, q + l) if x in on), l)
        n = l * STEP; end = 0 if l % 2 else 3
        if k == "/": scoop(ch, t, second[i + 1][2], 2, 14)
        elif bar < 3: put(ch, t, n, k, "g1", 8 if bar == 0 else 12 if q < 4 else 6)
        elif bar in (12, 13, 14) or bar in (36, 37, 38, 40, 41, 42, 44, 45, 46, 48, 49, 50): hold(ch, t, n - (end if l < 10 else 0), k, 2, 14)
        elif 28 <= bar < 35: hold(ch, t, n - (end if l < 10 else 0), k, 1, 14)
        elif bar in (35, 43) and k > 60: put(ch, t, n, k, "g2", 7)      # the echo of the lead's runs
        elif bar == 51: put(ch, t, n - 3, k, "g2", 12)
        else: put(ch, t, n - (0 if l == 1 else 3), k, "g0", 15 if bar in (3, 11) else 14)
    for bar in BLOCKS:
        for a, m in blocks(bar):
            t, (k, v) = (bar * 16 + a) * STEP, SLIDE[m]; put("p2", t, 3, 57, "b20", BLOCK_VOL, tie=True); put("p2", t + 3, m * STEP - 3, k, f"b2{v}", BLOCK_VOL)
    for s, l, k in line(BASS):
        t, n = s * STEP, l * STEP
        if k in TOM: fall(put, "tri", t, n, *TOM[k], "t"); continue
        for j in range(0, l, 2) if l % 2 == 0 else (0,):    # eighths, each struck
            m = min(2, l - j) * STEP if l % 2 == 0 else n; put("tri", t + j * STEP, m, k, "t")
    hits, bass = drum_hits(DRUMS, END, (4, 20, 36))
    return dict(V.parts(END * STEP), noise=voices.drums(hits, END, STEP)), bass

def build(base=0xC000, unit=96):
    straight_ahead.Channel.TRIPLETS = (4, 8, 16); parts, bass = arrangement()
    for ch, e in parts.items(): assert all(x[1] >= 3 for x in e), (ch, [x for x in e if x[1] < 3][:5])
    blob, starts = voices.encode("Data centre", parts, straight_ahead.NOISE, base, 0x4000, TEMPO, INTRO, END - INTRO, unit, STEP, STYLES)
    return bytes(blob), starts, bass

if __name__ == "__main__":
    b, s, bass = build(); print(len(b), [hex(x) for x in s], len(bass), "bass drums")
