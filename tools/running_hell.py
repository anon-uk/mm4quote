"""Cave Story's "Running Hell" (CSE2 Hell.org, MUS_RUNNING_HELL) for MM4's sound driver, five channels. NOT in the game: this writes
an NSF, and a listening copy of the ROM in which it replaces On to Grasstown (track $01).
    python3 -I tools/running_hell.py out.nsf out.nes          (needs a built build/mm4quote.nes)
90 ms a sixteenth (167 BPM); 128 sixteenths of intro, then a loop of 640. Every part of the source has a channel of its own:
  samples   tracks 1 and 5, the bass (5 is 1 again, slightly detuned)
  pulse 1   track 3: the runs, the lead; its quiet echo notes in the source at 256-383
  pulse 2   track 2: the riff, the off-beat stabs, the upper melody from 592, the fall at the end
  triangle  track 4: the riff's upper part, the alternating notes, the broken chords from 512
  noise     kick, snare, hats; two at once share the sixteenth
Not in the source: before track 4 enters the triangle doubles the riff; pulse 1 plays the riff an octave up in the intro, growing;
an echo of the lead on pulse 2 at 706-747, where track 2 rests."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
import cpu6502, dmc_bass, music, voices

ORG = "CSE2/assets/resources/ORG/Hell.org"
BANK, ADDRESS, TRACK, HEADER, STAGE = 0x59, 0xF000, 0x01, 0x9073, 1   # On to Grasstown's places
BASS_AT = (0x5C, 0xB633)
STEP = 6
NOISE = {k: (8, i, 7, v, 6, 0xF0) for k, i, v in (("kick", 0x12, 15), ("snare", 0x01, 14), ("hat", 0x01, 7), ("open", 0x12, 9), ("rise", 0x03, 10))}

def parts(org):
    end = org["loop"][1]
    return {i: [(s, min(l, end - s), k + (24 if i < 8 else 0), v) for s, l, k, v in music.org_notes(org["tracks"][i]) if s < end] for i in (1, 2, 3, 4, 8, 9, 10, 11)}

def bass(org): return [(s * STEP, l * STEP, k) for s, l, k, v in parts(org)[1]]

def arrangement(org):
    """-> {channel: [(tick, ticks, key, style)]}"""
    N = parts(org); V = voices.Voices(); end = org["loop"][1]
    sel = lambda t, a, b: [n for n in N[t] if a <= n[0] < b]
    put = lambda ch, s, l, k, st, v=15: V.put(ch, s * STEP, l * STEP, k, st, v)
    # pulse 1
    for s, l, k, v in sel(2, 32, 128): put("p1", s, l, k + 12, "p1", 6 + (s - 32) // 16)
    for s, l, k, v in N[3]:
        vol = 15 if v >= 190 else 12 if v >= 140 else 8 if v < 100 else 10
        if s < 246 or 384 <= s < 524: put("p1", s, l, k, "h2" if s < 246 else "h1", vol)
        elif s < 384 and l == 1: put("p1", s, l, k, "p1" if v >= 190 else "g1", vol)
        else: V.sing("p1", s * STEP, l * STEP, k, vol, (2, 1) if s < 704 else (1, 1))
    # pulse 2
    for s, l, k, v in N[2]:
        if s < 516: put("p2", s, l, k, "p1", 13)
        elif s < 592: put("p2", s, l, k, "p0", 12)
        elif s < 748: V.sing("p2", s * STEP, l * STEP, k, 14, (2, 2))
        else: put("p2", s, l, k, "p1", 13 if v >= 190 else 11 if v > 140 else 8)
    for s, l, k, v in sel(3, 704, 745): put("p2", s + 2, l, k + 12, "g0", 7)
    # triangle
    for s, l, k, v in N[4]: put("tri", s, l, k, "ts")
    for a, b in ((0, 192), (384, 448)):
        for s, l, k, v in sel(2, a, b): put("tri", s, l, k, "ts")
    hits = {}
    for t, rank, pitch, style in ((8, 0, 2, "kick"), (9, 1, 9, "snare"), (11, 2, 14, "open"), (10, 3, 15, "hat")):
        for s, l, k, v in N[t]:
            x = (3, 3 + (k - 11) // 2, "rise") if t == 11 and k < 33 else (rank, pitch, style)
            hits.setdefault(s, []).append((*x, 0 if v >= 190 else -2 if v >= 140 else -4))
    return dict(V.parts(end * STEP), noise=voices.drums(hits, end))

def tempo(org): return round(STEP * 256 / (org["wait"] * 60.0988 / 1000))

def build():
    org = music.read_org(ORG); ls, le = org["loop"]
    blob, starts = voices.encode("Running Hell", arrangement(org), NOISE, ADDRESS, 4096, tempo(org), ls, le - ls)
    return org, bytes(blob), starts

def rom(src):
    """-> the built ROM with this song in On to Grasstown's place"""
    org, blob, starts = build(); d = bytearray(Path(src).read_bytes()); at = lambda bank, a: 16 + bank * 0x2000 + (a & 0x1FFF)
    line = dmc_bass.stream(bass(org), org["loop"][1] * STEP, org["loop"][0] * STEP, BASS_AT[1])
    old = Path("hack/gen/music_grasstown.asm").read_text().split("org $B633")[1].count("$"); assert len(line) <= old, (len(line), old)
    for p, b in ((at(BANK, 0x8000), blob), (at(0x1E, HEADER), bytes([0] + [x for a in starts for x in (a >> 8, a & 255)])), (at(*BASS_AT), line)): d[p:p + len(b)] = b
    print(f"song {len(blob)} bytes, bass {len(line)} bytes, tempo {tempo(org)}"); return org, bytes(d)

def nsf(org, path):
    """the driver's own register writes, frame by frame, with the samples: intro, two passes, then the second pass for ever"""
    os.environ["ROM"] = path; import importlib; importlib.reload(cpu6502)
    c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = STAGE; c.a = TRACK; c.call(0x8003, limit=5000000); step = STEP * 256 / tempo(org); ls, le = org["loop"]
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
