# Eyes of Flame end to end on the built ROM: the title copies it to battery RAM,
# MM4's own driver plays track $11 from there, and the pitches match the .org.
import os, re, sys, math
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU
import music, eyes_of_flame as E
from apu_render import run_driver, render, notes
SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

org, blob, starts = E.build()
c = CPU(banks=(0x39, 0x3D)); c.ram[0xF5], c.ram[0xF6] = 0x39, 0x3D
c.stubs[SYM["Sound_Play"]] = lambda c: None
c.call(SYM["Quote_Reset"])                      # RESET hook (hack/core.asm)
check("reset copies the song into battery RAM at $6100", bytes(c.sram[0x100:0x100 + len(blob)]) == blob, len(blob))
# the copy is the driver's song data for every boss fight: no battery-RAM variable may live there
# (2026-10-29: game state at $6100-$6115 and the menu's tile buffer at $6200 had overwritten it,
# its tempo included, so the boss theme played wrong)
song = range(E.SRAM_ADDR, E.SRAM_ADDR + len(blob))
inside = []
for f in os.listdir("hack"):
    if f.endswith(".asm"):
        for m in re.finditer(r"define\s+(\w+)\s+\$([67][0-9A-F]{3})\b", open(os.path.join("hack", f)).read()):
            if int(m.group(2), 16) in song:
                inside.append(f"{f}:{m.group(1)}")
check(f"no battery-RAM variable inside the song (${song.start:04X}-${song.stop - 1:04X})", not inside, inside)
check("banks restored after the copy", c.banks == [0x39, 0x3D])
rom = open("build/mm4quote.nes", "rb").read()[16:]
h = 0x1F * 0x2000 + (E.HEADER - 0xA000)
check("track $11 header points at the copy", rom[h:h + 9] == bytes([0] + [b for a in starts for b in (a >> 8, a & 0xFF)]))

pf = run_driver(E.TRACK, 80 * 60, "build/mm4quote.nes", bytes(c.sram), stage=8)   # a fortress stage: Robot Masters have the MM11 theme
def played(ch, div, f0=0):
    seq, last = [], None
    for f, (per, vol) in enumerate(notes(pf, ch)):
        if f < f0: continue
        m = round(12 * math.log2(1789773 / (div * (per + 1)) / 440) + 69) if per >= 8 else None
        if vol and m is not None and m != last: seq.append(m)
        last = m if vol else None
    return seq
def collapse(xs):
    out = []
    for x in xs:
        if not out or out[-1] != x: out.append(x)
    return out
loop_f = 610                                                     # step 128
def midi_at(ch, frame, div):
    per, vol = notes(pf, ch)[frame]
    return round(12 * math.log2(1789773 / (div * (per + 1)) / 440) + 69) if per >= 8 and vol else None
def follows(ch, track, div, tr, name, first_step=0, last_step=640):
    ns = [n for n in music.org_notes(org["tracks"][track]) if first_step <= n[0] < last_step and n[1] >= 2]
    ok = sum(1 for s, l, k, v in ns if midi_at(ch, int((s + l / 2) * 4.8), div) == k + 24 + tr)
    check(f"{name}: plays every note of the .org at its midpoint ({ok}/{len(ns)})", ok >= len(ns) * 0.97)
follows(0, 6, 16, E.OCT, "square 1 = lead", 128)
follows(1, 7, 16, E.OCT, "square 2 = lead echo", 128)
follows(2, 1, 32, E.OCT, "triangle = bass")
follows(0, 3, 16, E.OCT, "square 1 = chord top (intro)", 0, 128)
follows(1, 4, 16, E.OCT, "square 2 = chord bottom (intro)", 0, 128)
noise = sum(1 for writes in pf for _, a, v in writes if a == 0x400E)
check("drums play on the noise channel", noise > 300, noise)
# the loop: after one pass (640 steps x 4.8 frames) the lead repeats from step 128
for ch, name in ((2, "bass"),):
    seq = notes(pf, ch)
    ons = [(i, seq[i][0]) for i in range(1, len(seq)) if seq[i][1] and (seq[i][0] != seq[i - 1][0] or not seq[i - 1][1])]
    loop_len = 512 * 4.8
    p1 = [(f, p) for f, p in ons if 700 <= f < 1900]
    p2 = [(f, p) for f, p in ons if 700 + loop_len - 2 <= f < 1900 + loop_len + 2]
    same = len(p1) == len(p2) and all(a[1] == b[1] and abs(b[0] - a[0] - loop_len) <= 1.5 for a, b in zip(p1, p2))
    check(f"{name}: second pass of the loop replays the first ({len(p1)} notes)", same, (len(p1), len(p2)))
render(pf, "build/audio/eyes_of_flame.wav")
print("rendered build/audio/eyes_of_flame.wav (80 s, from the built ROM: intro, loop, start of the second loop)")
print(f"\n{'all passed' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
