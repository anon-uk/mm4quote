# Eyes of Flame end to end on the built ROM: the title copies it to battery RAM,
# MM4's own driver plays track $11 from there, and every note of the .org is heard (song_checks.py).
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU
import eyes_of_flame as E, song_checks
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

b = E.dmc_bass.stream(E.bass(org), org["loop"][1] * E.STEP, org["loop"][0] * E.STEP, E.BASS_AT[1])
check("bass stream is in its bank", rom[E.BASS_AT[0] * 0x2000 + (E.BASS_AT[1] & 0x1FFF):][:len(b)] == b)
check("the song keeps to its pages", len(blob) <= E.PAGES * 256, len(blob))
# t4, the chord's bottom note (a fifth under the top one), only sounds where a channel can hold it: taking turns with another
# note on the triangle every 3 ticks it bubbled (2026-12-22), and passed for the echo's Bs; elsewhere the bass has the note an octave down
# stage 8, a fortress stage: Robot Masters have the MMZ3 boss theme
SECTIONS = (("intro", 0, 128), ("verse", 128, 256), ("high", 256, 384), ("melody", 384, 512), ("last", 512, 640))
song_checks.run(check, E, "build/mm4quote.nes", 8, E.STEP * 256 / E.TEMPO, SECTIONS,
                {None: .9, **{(z, "t4"): .6 for z in ("verse", "high", "last")}, ("last", "t7"): .85}, bytes(c.sram))
print(f"\n{'all passed' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
