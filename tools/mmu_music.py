"""Stage select and stage start: the user's two Mega Man Unlimited recordings (2026-12-24, not committed) written down like
tools/datacenter_music.py's, which see for the notation; the score is below. Places all three songs in the ROM
(python3 -I tools/mmu_music.py -> hack/gen/mmu_music.asm; hack/mmu_music.asm reads them).
  SELECT  180 BPM, 16 bars that loop: MM4's track $10, the stage select screen
  (the weapon-get screen's and the menu's songs: tools/mmu_menus.py)
  START   167 BPM, 84 sixteenths, once (7.6 s, as long as the screen): MM4's track $0F, the boss's introduction
Pulse 1 the lead, pulse 2 the soft second voice, triangle bass and toms (T), noise drums, samples the bass drum."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import datacenter_music, dmc_bass, mmu_menus, straight_ahead, voices
STEP = 6
S1 = "D#5*2 C5*2 B4*2 A#4*2 G#4*2 F4*6"
SELECT = dict(tempo=0x0133, bars=16, lead=[
 "G#5*2 F5*4 G5 G#5 F5*4 G#5*2 D#5*2", S1, "D#5*3 D#5*3 D#5*2 C#5*8", "A#4*8 D#4*4 E4*4", 0, S1, "D#5*3 D#5*3 D#5*2 C#5*8", "A#4*6 D#4*6 C4*4",
 0, S1, "C#5*6 C#5*2 C#5*4 C5*4", "A#4*12 D#5*4", 0, S1, "C5*8 A#4*8", "G#4*6 G4*10"], second=[
 ". C5*15", "C5*2 F4*2 C5*12", "C#4*2 F4*2 G#4*2 C#5*2 C#6*2 G#5*2 F5*4", "C#5*2 G#4*2 C#5*2 G5*10", 0, 1, "C#4*2 F4*2 G#4*2 C#5*6 F5*4", "C#5*2 G#4*2 C#5*2 G5*10",
 0, 1, "C#4*2 F4*2 G#4*2 F4*6 F5*4", "C#5*2 G#4*2 C#5*2 G5*6 G5*4", 0, 1, "C#4*2 F4*2 G#4*2 D#5*6 C#5*4", "C5*2 A#4*4 A#4*10"], bass=[
 "F3*4 T*2 T*2 F3*2 F4*2 T*2 T*2", "B2 . F2*2 G2*2 G3*2 G#2*2 G#3*2 A#2*2 A#3*2", "A#2*2 A#3*3 . A#3*2 A#2*8", "C3*2 C4*3 . C4*2 C3*4 T*2 T*2",
 "F3*2 . F3 F4 . F4*2 F3*2 F4 . F4*2 F3*2", "F3*2 F2*2 G2*2 G3*2 G#2*2 G#3*2 A#2*2 A#3*2", "A#2*2 A#3*3 . A#3*2 A#2*3 . A#3*2 A#2*2", "C3*2 C4*3 . C4*2 C3*2 T*2 T*2 T*2",
 0, 1, 2, "C3*2 C4*3 . C4*2 C3*4 T*2 T*2", 4, 5, 6, "C3*2 C4*3 . C4*2 C3*2 T*2 T*2 T*2"], drums=[
 "khkh Shkh khkh Shkh", "hhkh Shhh khkS Shhh", "khhh Shhh khhh Shhh", "khhh Shkh khkh SgkS", 0, 1, 2, "khhh Shkh khkS rrrr", 0, 1, 2, 3, 0, 1, 2, "khhh Shkh khkS rrrr"])
START = dict(tempo=0x011D, bars=6, lead=[
 ".*4 D5*2 .*2 D5*2 C5*2 D5*2 C5*2", "D5*2 F5*4 F5*4 F#5 G5 F5*2 A4 B4", "C5 D5 E5*2 D5*3 . . . E5*2 .*4", "F5*3 . B4*2 G5*2 G5*2 G5*2 A5*2 . A5", "C6*2 . C6 D6*2 D5*6 F5*2 E5*2", "C5*2 D5*2 .*12"], second=[
 ".*5 A3 B3*2 C4 . D4*2 E4*2 G4*2", ". . A4*4 A4*2 A4 . D5*2 G5*4", "G5*3 .*3 E4*2 G4*2 B4*2 E4*2 G4*2", "C5*2 G4*2 .*2 E5*2 E5*2 E5*2 C5*2 . C5", "A4*2 . A4 D4*2 .*10", ". . D4*2 .*12"], bass=[
 "T T T T D3 . . D3 T*2 D3 . D3 . . D3", "T*2 D3 . D3 . A3*2 . . D4*2 F4*2 A3 B3", "C4 D4 E4 . D3*2 . D3 T D3 E3 . C3*2 . E3", "T F3*2 . E3 . G3*2 T*2 T*2 T*2 T*2", "T T T T T*2 D3*4 F3*2 G3*2 E4*2", "C4*2 D4*2 .*12"], drums=[
 "rrrr k..k S.k. k..k", "S.k. k.k. S.k. k.k.", "k.S. k..k S..k k..k", "k.k. k.k. rrrr rrrr", "S.S. rrk. ..k. S.k.", "S.C. .... .... ...."],
 # the second voice's tone where it isn't the lead's: (first, last sixteenth): duty, level
 tone={(0, 16): (0, 9), (18, 22): (0, 14), (24, 25): (0, 7), (32, 35): (1, 13)})
TOM = (122, 20.0)                                       # its toms: a straight fall from this timer value, steps a frame. The driver manages 16 there: starts at 134

def line(rows, key):
    out = []
    for bar, text in enumerate(rows):
        s = 0
        while isinstance(text, int): text = rows[text]
        for tok in text.split():
            n, _, l = tok.partition("*"); l = int(l or 1)
            if n != ".": out.append((bar * 16 + s, l, n if n == "T" else key(n)))
            s += l
        assert s == 16, (bar, s, text)
    return out

def build(song, key, base, name, hits, loop=True, unit=96):
    """-> (song bytes, channel starts, bass drums, ticks)"""
    # the first bar carries the channels' settings (the encoder writes them before an intro only): a looping song plays it again at its end
    song = {k: v + [0] if loop and isinstance(v, list) else v for k, v in song.items()}
    V = voices.Voices(); end = (song["bars"] + loop) * 16
    for ch, rows, duty, vol in (("p1", song["lead"], 1, 14), ("p2", song["second"], 2, 9 if loop else 11)):
        for s, l, k in line(rows, key):
            t, n = s * STEP, l * STEP
            if not loop:                                # the jingle: full to the end of each note, as recorded
                d, v = next((x for (a, b), x in song["tone"].items() if ch == "p2" and a <= s < b), (1, 15)); V.put(ch, t, n, k, f"G{d}", v); continue
            n -= 0 if l % 2 else 3
            if l < 6: V.put(ch, t, n, k, f"g{duty}", vol); continue
            V.put(ch, t, 18, k, f"g{duty}", vol, tie=True); V.put(ch, t + 18, n - 18, k, f"l{duty}", vol)
    toms = (66, 62, 59, 55); i = 0
    for s, l, k in line(song["bass"], key):
        t, n = s * STEP, l * STEP
        if k == "T" and not loop: datacenter_music.fall(V.put, "tri", t, n, *TOM, "t", tempo=song["tempo"], first=134)
        elif k == "T":
            for j in range(4): V.put("tri", t + 3 * j, 3, toms[(s // 2) % 2 * 2 + j // 2] - 2 * (j % 2), "th")
        else: V.put("tri", t, n, k, "t" if loop else "tf")
    drums, bass = hits(song["drums"], end)
    parts = dict(V.parts(end * STEP), noise=voices.drums(drums, end, STEP))
    straight_ahead.Channel.TRIPLETS = (4, 8, 16)
    blob, starts = voices.encode(name, parts, straight_ahead.NOISE, base, 0x4000, song["tempo"], 16, end - 16, unit, STEP, {**datacenter_music.STYLES, "th": (6, 0xE0, 0x0D, 0, 0x0C, 0), "tf": (6, 0xFF, 0x0D, 0, 0x0C, 0), **{f"G{d}": straight_ahead.pulse(0x3A, 15, d, 0xFF) for d in (0, 1, 2)}})
    if not loop:                                        # the jump back becomes the song's end
        for a in starts[1:] + [base + len(blob)]: blob[a - base - 3:a - base] = [0x17, 0x17, 0x17]
    return bytes(blob), starts, bass, end * STEP

OUT = "hack/gen/mmu_music.asm"
HEADERS = 0x93D9                                        # bank $1E, old data of track $02: headers, tables, hack/mmu_music.asm
# (bank, address in the $A000-$BFFF window, bytes): old data of MM4 songs no table points at any more, free places of expansion banks
ROOM = ((0x1F, 0xA3B1, 985), (0x1F, 0xA000, 936), (0x1D, 0xA489, 912), (0x1D, 0xA062, 867), (0x60, 0xADB8, 584), (0x48, 0xA80E, 498), (0x1F, 0xB9B0, 469),
        (0x59, 0xAE2F, 465), (0x1F, 0xBB8E, 303), (0x5E, 0xBEE5, 283), (0x48, 0xBAFA, 262), (0x88, 0xA000, 8192))
BASS_AT = ((0x7D, 0xBD80, 640), (0x89, 0xA000, 256))

def songs():
    """-> [(name, track, song bytes, channel starts, bass drums, end tick, loop tick)]"""
    D = datacenter_music; out = []; at = 0xC000
    for name, track, f in (("DATACENTRE", 0x02, lambda a: (*D.build(a, 48), D.END * D.STEP, D.INTRO * D.STEP)),
                           ("SELECT", 0x10, lambda a: (*build(SELECT, D.key, a, "Stage select", D.drum_hits, True, 48), 16 * STEP)),
                           ("START", 0x0F, lambda a: (*build(START, D.key, a, "Stage start", D.drum_hits, False, 48), 0)),
                           ("GET", 0x14, lambda a: mmu_menus.build(mmu_menus.GET, a, "Weapon get")), ("MENU", 0x0D, lambda a: mmu_menus.build(mmu_menus.MENU, a, "Menu")),
                           ("TYRANT", 0x07, lambda a: mmu_menus.build(mmu_menus.TYRANT, a, "Tyrant"))):
        out.append((name, track, *f(at))); at += len(out[-1][2])
    return out

def place(size):
    """-> [(bank, address, offset, bytes)]"""
    out, at = [], 0
    for bank, a, n in ROOM:
        n = min(n, size - at)
        if n: out.append((bank, a, at, n)); at += n
    assert at == size, f"{size - at} bytes too many"
    return out

def main():
    S = songs(); line = b"".join(s[2] for s in S); P = place(len(line))
    db = lambda raw: ["  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]) for i in range(0, len(raw), 16)]
    L = ["; generated by tools/mmu_music.py - do not edit", "bank $1E"]
    for i, s in enumerate(S): L += [f"org ${0x8A43 + 2 * s[1]:04X}"] + db([HEADERS + 9 * i >> 8, HEADERS + 9 * i & 255])
    L += [f"org ${HEADERS:04X}", "Mmu_Headers:"]
    for s in S: L += db([0] + [b for a in s[3] for b in (a >> 8, a & 255)])
    L.append("Mmu_HeadersEnd:")
    ends = [0xC000 + at + n for _, _, at, n in P]; add = [a - 0xC000 - at & 0xFFFF for _, a, at, _ in P]
    for name, v in (("EndLo", [e & 255 for e in ends]), ("EndHi", [e >> 8 for e in ends]), ("Bank", [p[0] for p in P]), ("AddLo", [x & 255 for x in add]), ("AddHi", [x >> 8 for x in add]),
                    ("Page", [next(i for i, e in enumerate(ends) if e > 0xC000 + q) for q in range(0, len(line), 256)])):
        L += [f"Mmu_{name}:"] + db(v)
    L += ["incsrc ../hack/mmu_music.asm", "  warnpc $95B9"]
    for bank, a, at, n in P: L += [f"bank ${bank:02X}", f"org ${a:04X}"] + db(line[at:at + n])
    room = {b: a for b, a, _ in BASS_AT}
    for i, s in enumerate(S):
        if not s[4]: continue                           # MENU has no bass drum
        bank = BASS_AT[s[0] in ("GET", "TYRANT")][0]; L += dmc_bass.emit(s[0], HEADERS + 9 * i, bank, room[bank], s[4], s[5], s[6]); room[bank] += len(dmc_bass.stream(s[4], s[5], s[6], room[bank]))
    for b, a, n in BASS_AT: assert room[b] <= a + n, (hex(b), hex(room[b]))
    open(OUT, "w").write("\n".join(L) + "\n"); print(f"{OUT}: {[len(s[2]) for s in S]} bytes in {len(P)} pieces, {sum(r[2] for r in ROOM) - len(line)} left")

if __name__ == "__main__": main()
