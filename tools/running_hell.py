"""Cave Story's "Running Hell" (CSE2 Hell.org, MUS_RUNNING_HELL) for MM4's sound driver, five channels. Sanctuary uses build() via sanctuary_music.py. Standalone export writes
an NSF, and a listening copy of the ROM in which it replaces Straight Ahead (track $08).
    python3 -I tools/running_hell.py out.nsf out.nes          (needs a built build/mm4quote.nes)
90 ms a sixteenth (167 BPM); 128 sixteenths of intro, then a loop of 768. Every part of the source has a channel of its own:
  samples   tracks 1 and 5, the bass (5 is 1 again, slightly detuned)
  pulse 1   track 3: the runs, the lead; its quiet echo notes in the source at 256-383
  pulse 2   track 2: the riff, the off-beat stabs, the upper melody from 592, the fall at the end
  triangle  track 4: the riff's upper part, the alternating notes, the broken chords from 512; before it enters, the riff
  noise     kick, snare, hats; two at once share the sixteenth
Version 2 (user on 1: "Sounds too rigid", "Add your own creative spin"). Every note of the source is still there. Not in it:
  feel      off-beat sixteenths 2 of 12 ticks late; accents and swells; notes bent up into place, drops at phrase ends, vibrato
  rhythm    a muted gallop between the riff's notes, octave hops in the bass, ghost notes, fills, crashes, kicks and snares as pitch
            drops on the triangle; half time at 384-447, then a snare build
  notes     the riff an octave up in the intro; an echo of the lead at 706-747; a solo of eight bars at 768-895 over the chords from
            512, in thirds from its fifth bar, ending on E major to lead back"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
import cpu6502, dmc_bass, music, straight_ahead, voices
from straight_ahead import pulse

ORG = "CSE2/assets/resources/ORG/Hell.org"
from straight_ahead import BASE as ADDRESS, ROOM, HEADER, PAGES, BASS_AT      # Straight Ahead's places
TRACK, STAGE = 0x08, 8
STEP, SWING = 12, 2                                     # ticks a sixteenth; the off-beat ones come 2 ticks late (58:42)
SOLO, END = 768, 896                                    # after the source's last bar: eight new bars
NOISE = {k: (8, i, 7, v, 6, 0x50) for k, i, v in (("kick", 0x17, 15), ("snare", 0x1A, 14), ("hat", 0x17, 7), ("open", 0x09, 10), ("crash", 0x03, 13), ("rise", 0x03, 10))}
STYLES = {**{f"c{d}": pulse(0x1A, 15, d, 0x90) for d in range(4)},                      # muted, short
          **{f"b{d}": pulse(0x0C, 15, d, 0xF0, 70) for d in range(4)}, "th": (6, 0xE0, 0x0C, 0)}    # bent up into the note; drum on the triangle
CHORDS = ((0, 41), (16, 43), (32, 40), (48, 45), (56, 43))                              # F G Em Am G, as from 512; the last time E for G
TUNE = ((0, 3, 81), (3, 3, 84), (6, 2, 81), (8, 3, 77), (11, 1, 79), (12, 4, 81), (16, 3, 83), (19, 3, 86), (22, 2, 83), (24, 3, 79), (27, 1, 81), (28, 4, 83),
        (32, 6, 88), (38, 2, 86), (40, 3, 83), (43, 3, 79), (46, 2, 76), (48, 3, 81), (51, 3, 83), (54, 2, 84), (56, 3, 86), (59, 3, 83), (62, 2, 79),
        *((64 + i, 1, k) for i, k in enumerate((84, 83, 81, 77, 81, 77, 72, 77))), (72, 3, 84), (75, 1, 86), (76, 4, 88),
        *((80 + i, 1, k) for i, k in enumerate((86, 83, 79, 83, 86, 83, 79, 74))), (88, 3, 91), (91, 1, 89), (92, 4, 86),
        (96, 2, 88), *((98 + i, 1, k) for i, k in enumerate((83, 79, 76, 79, 83, 88))), (104, 4, 91), (108, 4, 88), (112, 6, 93), (118, 2, 91),
        *((120 + i, 1, k) for i, k in enumerate((92, 88, 83, 80, 83, 80, 76, 74))))
at = lambda s: s * STEP + (SWING if s % 2 else 0)

def parts(org):
    end = org["loop"][1]
    return {i: [(s, min(l, end - s), k + (24 if i < 8 else 0), v) for s, l, k, v in music.org_notes(org["tracks"][i]) if s < end] for i in (1, 2, 3, 4, 8, 9, 10, 11)}

half = lambda s: 384 <= s < 448                         # the drop: half time

def bass(org):
    """the source's note on each beat, some held longer; an octave hop with the riff's off-beats; the solo's roots"""
    N = [(s, k) for s, l, k, v in parts(org)[1]] + [(SOLO + c + s, 40 if c + s >= 120 else k) for c in (0, 64) for i, (a, k) in enumerate(CHORDS) for s in range(a, (CHORDS + ((64, 0),))[i + 1][0], 4)]
    out = []
    for (s, k), (nx, _) in zip(N, N[1:] + [(END, 0)]):
        p = s % 16; hop = s >= 64 and p in (4, 12) and nx - s == 4 and not half(s)
        n = nx - s if half(s) else 2 if hop or nx - s < 4 else 3
        out.append((at(s), at(s + n) - at(s) - (0 if half(s) else 3 if p in (4, 12) else 0), k))
        if hop: out.append((at(s + 2), 10, k + 12))
        if s % 64 == 60 and s > 64 and not half(s): out.append((at(s + 3), 10, k + 7 if k + 7 in dmc_bass.TUNED else k))
    return out

def arrangement(org):
    """-> {channel: [(tick, ticks, key, style)]}"""
    N = parts(org); V = voices.Voices()
    def sing(ch, s, l, k, v, duty=(2, 1), bend=0, fall=False):
        """a note with a performer: bent up from `bend` semitones below, brighter at its start, vibrato, a drop at the end"""
        t, e = at(s), at(s + l); q = t; long = l > 2; a, b = duty; i = "l" if k <= 79 or l >= 8 else "h"
        if bend: V.put(ch, t, 4, k - bend, f"b{a}", v - 1, tie=True); V.put(ch, t + 4, 8 if long else e - t - 4, k, f"b{a}", v, tie=long); q = t + 12 if long else e
        elif long: V.put(ch, t, 12, k, f"{i}{a}", v, tie=True); q = t + 12
        stop = e - 8 if fall else e
        if q < stop: V.put(ch, q, stop - q, k, f"{i}{b if long else a}", v, tie=fall)
        if fall: V.put(ch, e - 8, 4, k - 1, f"g{b}", v - 4, tie=True); V.put(ch, e - 4, 4, k - 3, f"g{b}", v - 7)
    def hit(ch, s, l, k, st, v, short=0): V.put(ch, at(s), at(s + l) - at(s) - short, k, st, v)
    # the riff (track 2), with its accents, a push into every second bar, and a muted gallop between its notes
    riff = [n for n in N[2] if n[0] < 516]; taken = {s + i for s, l, k, v in N[2] for i in range(l)}; key = {}
    for s, l, k, v in riff:
        for i in range(8): key[s + i] = k
        p = s % 16; v = 15 if p == 0 else 13 if p in (6, 14) else 12; d = 0 if s < 32 else 1
        if l > 2: sing("p2", s, l, k, v, (d + 1, d), 2 if s % 32 == 16 and s >= 32 else 0)
        else: hit("p2", s, l, k, f"p{d + (p == 14)}", v, 0 if p == 14 or l > 1 else 3)
        if 32 <= s < 128:                               # an octave up, opening
            g = (s - 32) // 32; w = 7 + (s - 32) // 14 + (p == 0)
            sing("p1", s, l, k + 12, w, (g, g), 2 if p == 6 else 0) if l > 1 else hit("p1", s, l, k + 12, f"p{g}", w)
    for s in range(32, 512):
        if s % 8 in (0, 1, 4, 5) and s % 16 >= 8 and s not in taken and s in key and not half(s): hit("p2", s, 1, key[s], "c1", 6 + s % 2 * 2, 3)
    # track 3: runs shaped by their height and the 3-3-2 beat, the lead sung
    lead = N[3]
    for i, (s, l, k, v) in enumerate(lead):
        nx = lead[i + 1][0] if i + 1 < len(lead) else END; p = s % 16
        if s < 246 or 384 <= s < 512:
            swell = (0, 0, 1, 2)[s % 64 // 16]; w = 12 + swell + (p in (0, 6, 12)); d = 2 if s % 64 < 32 else 1
            if k >= 60 and p in (6, 14): sing("p1", s, l, k, min(15, w + 1), (d, d), 2)
            else: hit("p1", s, l, k, f"h{d}", min(15, w), 0 if p % 4 else 4)
        elif 254 <= s < 384 and l == 1:
            if v >= 190: hit("p1", s, l, k, f"p{1 if s < 320 else 2}", 15 if p in (0, 6, 12) else 13)
            else: hit("p1", s, l, k, "g0", 7 if v < 100 else 10)
        else:
            w = 15 if v >= 190 else 12 if v >= 140 else 10
            sing("p1", s, l, k, w, (2, 1) if s < 704 else (1, 1), 2 if l >= 6 or s in (256, 528, 560, 640) else 1 if l == 4 and p % 8 == 4 else 0, l >= 6 and nx - s >= 6 and s < 700)
    for s, l, k, v in N[2]:
        if 516 <= s < 592: hit("p2", s, l, k, "p0" if s % 4 else "p1", 10 if s % 4 else 13, 6 if s % 4 else 0)
        elif 592 <= s < 748: sing("p2", s, l, k, 14, (2, 2), 2 if s % 16 == 0 or s == 652 else 0, l >= 16)
        elif s >= 748: hit("p2", s, l, k, "p1" if s < 752 else "h2", 8 + (s - 748) // 2)
    for s, l, k, v in lead:
        if 704 <= s < 745: hit("p2", s + 2, l, k + 12, "g0", 7, 4)
    # the solo: alone over the stabs, then with a second voice below it
    scale = [n for n in range(48, 100) if n % 12 in (0, 2, 4, 5, 7, 9, 11)]
    for s, l, k in TUNE:
        x = SOLO + s; sing("p1", x, l, k, 15 if l > 1 or s % 4 == 0 else 13, (2, 1), 2 if l >= 3 and s % 8 == 0 else 1 if l == 3 and s % 8 == 3 else 0, l == 6 or s in (12, 28, 92, 108)) if l > 1 else hit("p1", x, l, k, "h2", 15 if s % 4 == 0 else 13)
        low = (88, 83, 80, 76, 80, 76, 71, 68)[s - 120] if s >= 120 else scale[scale.index(k) - 2]     # thirds; the last chord is E major
        if s >= 64: (sing("p2", x, l, low, 11, (1, 1)) if l > 1 else hit("p2", x, l, low, "h1", 10))
    for s, l, k, v in N[2]:
        if 516 <= s < 576: hit("p2", SOLO + s - 512, l, k, "p0" if s % 4 else "p1", 9 if s % 4 else 12, 6)
    # triangle: track 4; before it the riff; the kicks and snares as pitch drops
    tri = {s: (l, k) for s, l, k, v in N[4]}
    for a, b in ((0, 192), (384, 448)): tri.update({s: (l, k) for s, l, k, v in N[2] if a <= s < b})
    for i in range(128): tri.update({SOLO + i: (2, ((64, 56, 59) * 3)[(i - 120) // 2 % 3] if i >= 120 else tri[640 + i % 64][1])} if i % 2 == 0 else {})
    hits = {}; src = {t: {s: v for s, l, k, v in N[t]} for t in (8, 9, 10, 11)}
    for t in src: src[t].update({s + 128: v for s, v in src[t].items() if SOLO - 128 <= s < SOLO})
    keys = {s: k for s, l, k, v in N[11]}; vol = lambda v: 0 if v >= 190 else -2 if v >= 140 else -4
    fill = lambda s: s % 64 >= 56 and s >= 128 and not half(s); kicks, snares = set(), set()
    for s in range(END):
        h = hits.setdefault(s, []); p = s % 16; crash = s in (64, 128, 256, 384, 448, 512, 576, 640, 704, SOLO, SOLO + 64)
        if crash: h.append((-1, 3, "crash", 0))
        if half(s):
            if p in (0, 10) or s >= 440 and p == 14: h.append((0, 2, "kick", 0)); kicks.add(s)
            if p == 8: h.append((0, 9, "snare", 0)); snares.add(s)
            elif s >= 432 and s % 2: h.append((2, 10, "snare", -9 + (s - 432) // 3))
            elif p % 4 == 2 or p in (4, 12): h.append((3, 15, "hat", -1 if p % 4 else 1))
            continue
        if s in src[8]: h.append((0, 2, "kick", 0)); kicks.add(s)
        if s in src[9]: h.append((1, 9 + (p in (6, 14)), "snare", vol(src[9][s]) - (p in (6, 14)))); snares.add(s)
        elif fill(s) and s % 2 and s % 128 >= 120: h.append((1, 8 + (s % 8) // 2, "snare", -6 + s % 8 // 2 * 2))
        elif s >= 64 and p in (3, 9) and s not in kicks: h.append((2, 11, "snare", -9))                 # ghost notes
        if s in src[11]: h.append((2, 14, "open", 0 if p % 8 else -2) if keys.get(s, 33) >= 33 else (3, 3 + (keys[s] - 11) // 2, "rise", 0))
        elif s in src[10]: h.append((3, 15, "hat", 1 if p % 8 == 0 else -1))
        elif s >= 128 and s % 2 and (p in (5, 7, 13) or s >= 512): h.append((4, 15, "hat", -3 - (p % 4 == 1)))     # swung
    edge = sorted(tri)
    for s in sorted(set(tri) | kicks | snares):
        l, k = tri.get(s, (0, 0)); free = not any(s - i in tri and tri[s - i][0] > i for i in range(1, 6))
        drum = (s in kicks or s in snares) and (l >= 2 or not l and free) and s >= 64; t, e = at(s), at(s + l)
        if drum:
            r = 40 + (key.get(s, 45) - 40) % 12
            for i, m in enumerate((r + 24, r + 12) if s in snares else (r + 12, r)): V.put("tri", t + 4 * i, 4 + 2 * i, m, "th")
            t += 8 if not l else 4
            if l: V.ev["tri"].pop()
        if l and t < e: V.put("tri", t, e - t, k, "ts" if l < 3 else "t")
    drums = []
    on = [s for s in sorted(hits) if hits[s]]
    for s, nx in zip(on, on[1:] + [END]):
        h = sorted(hits[s])[:2]; n = at(nx) - at(s)
        for i, (_, k, st, v) in enumerate(h): m = (6 if i + 1 < len(h) else n - 6 * i); drums.append((at(s) + 6 * i, m, k, f"{st}^{v}"))
    out = dict(V.parts(END * STEP), noise=drums)
    # 2.2 ticks pass in a frame and the driver reads one note a frame: anything shorter would make its channel late
    for ch, e in out.items(): assert all(x[1] >= 3 for x in e) and all(b[0] - a[0] - a[1] not in (1, 2) for a, b in zip(e, e[1:])), (ch, [(a, b) for a, b in zip(e, e[1:]) if b[0] - a[0] - a[1] in (1, 2)][:3])
    return out

def tempo(org): return round(STEP * 256 / (org["wait"] * 60.0988 / 1000))

def build():
    org = music.read_org(ORG); ls = org["loop"][0]
    straight_ahead.Channel.TRIPLETS = (4, 8, 16)
    blob, starts = voices.encode("Running Hell", arrangement(org), NOISE, ADDRESS, ROOM, tempo(org), ls, END - ls, 192, STEP, STYLES)
    return org, bytes(blob), starts

def rom(src):
    """-> the built ROM with this song in Straight Ahead's place"""
    org, blob, starts = build(); d = bytearray(Path(src).read_bytes()); at = lambda bank, a: 16 + bank * 0x2000 + (a & 0x1FFF)
    line = dmc_bass.stream(bass(org), END * STEP, org["loop"][0] * STEP, BASS_AT[1])
    old = Path("hack/gen/straight_ahead.asm").read_text().split(f"org ${BASS_AT[1]:04X}")[1].count("$"); assert len(line) <= old, (len(line), old)
    pages = [(at(*w), blob[4096 * i:4096 * i + 4096]) for i, w in enumerate(PAGES)]
    for p, b in (*pages, (at(0x1E, HEADER), bytes([0] + [x for a in starts for x in (a >> 8, a & 255)])), (at(*BASS_AT), line)): d[p:p + len(b)] = b
    print(f"song {len(blob)} bytes, bass {len(line)} bytes, tempo {tempo(org)}"); return org, bytes(d)

def nsf(org, path):
    """the driver's own register writes, frame by frame, with the samples: intro, two passes, then the second pass for ever"""
    os.environ["ROM"] = path; import importlib; importlib.reload(cpu6502)
    c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = STAGE; c.a = TRACK; c.call(0x8003, limit=5000000); step = STEP * 256 / tempo(org); ls, le = org["loop"][0], END
    back, end = round(le * step), round((2 * le - ls) * step); log = []; first = [x[1:] for x in c.apu]; del c.apu[:]
    for f in range(end): c.call(0x8000, limit=2000000); log.append((first if not f else []) + [x[1:] for x in c.apu]); del c.apu[:]
    out = bytearray(); loop = 0
    for f, w in enumerate(log):
        if f == back: loop = len(out)
        w = [(a, v) for a, v in w if 0x4000 <= a <= 0x4015 and a != 0x4014]; assert len(w) < 128
        out.append(len(w))
        for a, v in w: out += bytes((a & 255, v))
    out.append(0xFF)
    # pages: 0 code ($8000), 1 the ROM's $E000-$EFFF with the samples, from 2 the log, read through $A000 (one page at a time)
    lp, lo = 2 + (loop >> 12), 0xA000 + (loop & 0xFFF)
    # zero page: 0/1 pointer, 2 page, 3 count
    code = bytearray(); lab = {}; fix = []
    def b(*x): code.extend(x)
    def br(op, l): code.extend((op, 0)); fix.append((len(code) - 1, l))
    def jsr(op, l): code.extend((op, 0, 0)); fix.append((len(code) - 2, l, 1))
    lab["init"] = 0
    b(0xA9, 0, 0x85, 0, 0xA9, 0xA0, 0x85, 1, 0xA9, 2, 0x85, 2, 0x8D, 0xFA, 0x5F, 0xA9, 0x0F, 0x8D, 0x15, 0x40, 0x60)
    lab["play"] = len(code); jsr(0x20, "get"); b(0xC9, 0xFF); br(0xD0, "go")
    b(0xA9, lo & 255, 0x85, 0, 0xA9, lo >> 8, 0x85, 1, 0xA9, lp, 0x85, 2, 0x8D, 0xFA, 0x5F); jsr(0x20, "get")
    lab["go"] = len(code); b(0x85, 3)
    lab["next"] = len(code); b(0xA5, 3); br(0xF0, "done"); b(0xC6, 3); jsr(0x20, "get"); b(0xAA); jsr(0x20, "get"); b(0x9D, 0x00, 0x40); jsr(0x4C, "next")
    lab["done"] = len(code); b(0x60)
    lab["get"] = len(code); b(0x8A, 0x48, 0xA0, 0, 0xB1, 0, 0xA8, 0xE6, 0); br(0xD0, "ok"); b(0xE6, 1, 0xA5, 1, 0xC9, 0xB0); br(0xD0, "ok")
    b(0xA9, 0xA0, 0x85, 1, 0xE6, 2, 0xA5, 2, 0x8D, 0xFA, 0x5F); lab["ok"] = len(code); b(0x68, 0xAA, 0x98, 0x60)
    for p, l, *a in fix:
        if a: code[p:p + 2] = (0x8000 + lab[l]).to_bytes(2, "little")
        else: d = lab[l] - p - 1; assert -128 <= d < 128; code[p] = d & 255
    R = Path(path).read_bytes()[16:]; fixed = R[-0x2000:][:0x1000]                    # $E000-$EFFF of the last bank
    assert len(out) <= (256 - 2) * 4096
    data = bytes(code).ljust(4096, b"\0") + fixed + bytes(out); t = lambda s: s.encode().ljust(32, b"\0")
    h = b"NESM\x1a\x01\x01\x01" + (0x8000).to_bytes(2, "little") + (0x8000).to_bytes(2, "little") + (0x8000 + lab["play"]).to_bytes(2, "little")
    h += t("Running Hell") + t("Cave Story, NES arrangement") + t("2004 Studio Pixel") + (16639).to_bytes(2, "little") + bytes((0, 0, 2, 0, 0, 0, 1, 0)) + (0).to_bytes(2, "little") + bytes(6)
    assert len(h) == 128; print(f"NSF: {len(data) + 128} bytes, {end} frames, back to frame {back}"); return h + data

if __name__ == "__main__":
    org, d = rom("build/mm4quote.nes"); Path(sys.argv[2]).write_bytes(d); Path(sys.argv[1]).write_bytes(nsf(org, sys.argv[2]))
