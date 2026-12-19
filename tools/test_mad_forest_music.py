"""Mad Forest (CV3) through MM4's real sound driver (tools/apu_render.py's 6502 run):
storage and header, then every CV3 note (tools/mad_forest_music.py's reading of the
bytecode) against the pitch the driver plays at the note's middle, the tempo, the loop
and the drums. The source checks need CV3_DIR (the disassembly is not committed).
    CV3_DIR=... python3 -I tools/test_mad_forest_music.py"""
import os, sys, math, re
sys.path.insert(0, os.path.dirname(__file__))
import mad_forest_music as M
from apu_render import run_driver, notes

fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail != "" else ""), flush=True)
    fails += not ok

rom = open("build/mm4quote.nes", "rb").read()[16:]
gen = open(M.OUT).read()
blob = bytes(int(x, 16) for line in re.findall(r"^  db (.*)$", gen.split("bank $1E")[0], re.M)
             for x in re.findall(r"\$([0-9A-F]{2})", line))
check("song data in bank $4B as generated", rom[M.DATA_BANK * 8192:M.DATA_BANK * 8192 + len(blob)] == blob, len(blob))
h = M.HEADER - 0x8000 + 0x1E * 8192
hdr = rom[h:h + 9]
starts = [hdr[1 + 2 * i] << 8 | hdr[2 + 2 * i] for i in range(4)]
check("track $05 header points at the four channels ($E000+)", hdr[0] == 0 and all(M.SONG_ADDR <= s < M.SONG_ADDR + len(blob) for s in starts),
      " ".join(f"${s:04X}" for s in starts))

total = M.LOOP_STEPS * M.FRAMES_PER_STEP
fstep = M.STEP * 256 / (M.TEMPO[0] << 8 | M.TEMPO[1])        # frames per sixteenth in MM4
check("tempo within 0.5% of CV3's 7 frames per sixteenth", abs(fstep - 7) < 0.035, round(fstep, 3))
pf = run_driver(0x05, int(2 * total * fstep / 7) + 60, "build/mm4quote.nes", stage=6)
chans = [notes(pf, k) for k in range(3)]
def midi(ch, frame):
    p, v = chans[ch][int(frame)]
    if p < 8 or not v: return None
    return round(69 + 12 * math.log2((1789773 / ((32 if ch == 2 else 16) * (p + 1))) / 440))
check("noise drums play", sum(a == 0x400E for w in pf for _, a, _ in w) > 300)

cv3 = os.environ.get("CV3_DIR")
if not cv3 or not os.path.exists(os.path.join(cv3, "bank_8A.asm")):
    print("SKIP source comparison: set CV3_DIR")
else:
    mem = M.load(cv3)
    for k, ch in enumerate((0, 1, 2)):
        ev = M.interpret(mem, ch, total)
        nn = [(t, d, m) for t, d, m, a in ev if isinstance(m, int)]
        for lap in (0, 1):                                  # first pass and after the loop jump
            hit = sum(midi(k, (t + lap * total + d / 2) * fstep / 7) == m for t, d, m in nn)
            check(f"channel {k} pass {lap + 1}: CV3 notes at CV3 pitches", hit >= 0.97 * len(nn), f"{hit}/{len(nn)}")
    # CV3's whole song (all channels) loops after 2688 frames
    for ch in (0, 1, 2, 5):
        ev = M.interpret(mem, ch, 2 * total)
        a = [(t, m) for t, d, m, _ in ev if t < total]
        b = [(t - total, m) for t, d, m, _ in ev if total <= t < 2 * total]
        check(f"CV3 channel {ch} repeats after 2688 frames", a == b and a, len(a))
print("all passed" if not fails else f"{fails} FAILED", flush=True)
sys.exit(bool(fails))
