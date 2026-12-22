"""Mad Forest (CV3) through MM4's real sound driver (tools/apu_render.py's 6502 run):
storage and header, then every CV3 note (tools/mad_forest_music.py's reading of the
bytecode) against the pitch the driver plays at the note's middle, the two pulses' volume
frame by frame against CV3's (tools/mad_forest_music.py pulse_frames), the tempo, the loop,
the drums and the sample kick. The source checks need CV3_DIR (the disassembly is not committed).
    CV3_DIR=... python3 -I tools/test_mad_forest_music.py"""
import os, sys, math, re
sys.path.insert(0, os.path.dirname(__file__))
import mad_forest_music as M, dmc_bass, heard
from apu_render import run_driver, notes

fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail != "" else ""), flush=True)
    fails += not ok

rom = open("build/mm4quote.nes", "rb").read()[16:]
gen = open(M.OUT).read()
blob = bytes(int(x, 16) for line in re.findall(r"^  db (.*)$", gen.split("MadForest_Song:")[1].split("bank $")[0], re.M)
             for x in re.findall(r"\$([0-9A-F]{2})", line))
at = M.DATA_BANK * 8192 + M.DATA_ORG - 0xA000
check("song data in bank $74 as generated", blob and rom[at:at + len(blob)] == blob, len(blob))
at = 0x1E * 8192 + 0x0AD1
check("its two instruments are in MM4's empty slots", all(rom[at + 8 * i:at + 8 * i + 8] == bytes(v) for i, v in M.INSTRUMENTS.values()))
h = M.HEADER - 0x8000 + 0x1E * 8192
hdr = rom[h:h + 9]
starts = [hdr[1 + 2 * i] << 8 | hdr[2 + 2 * i] for i in range(4)]
check("track $05 header points at the four channels ($C200+)", hdr[0] == 0 and all(M.SONG_ADDR <= s < M.SONG_ADDR + len(blob) for s in starts),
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

_, regs = heard.frames("build/mm4quote.nes", 0x05, int(2 * total * fstep / 7) + 60, 6)
kick = [i for i, r in enumerate(regs) if r[0x15] & 16 and r[0x13] == 11 and r[0x10] == 15 and (not i or not regs[i - 1][0x15] & 16)]
check("the kick plays on the sample channel, once a hit (no loop flag)", len(kick) >= 180 and not any(r[0x15] & 16 and r[0x10] & 64 for r in regs), len(kick))

cv3 = os.environ.get("CV3_DIR")
if not cv3 or not os.path.exists(os.path.join(cv3, "bank_8A.asm")):
    print("SKIP source comparison: set CV3_DIR")
else:
    mem = M.load(cv3)
    for k, ch in enumerate((0, 1, 2)):
        ev = M.interpret(mem, ch, total)
        nn = [(t, d, m) for t, d, m, a in ev if isinstance(m, int)]
        for lap in (0, 1):                                  # first pass and after the loop jump
            hit = sum(midi(k, (t + lap * total + d * (.25 if ch == 2 else .5)) * fstep / 7 + (ch == 2)) == m for t, d, m in nn)
            check(f"channel {k} pass {lap + 1}: CV3 notes at CV3 pitches", hit >= 0.97 * len(nn), f"{hit}/{len(nn)}")
    # the kick: every DPCM $71 of CV3's, on time
    drums = [t for t, d, m, a in M.interpret(mem, 5, total) if m == ("drum", 11)]
    late = [min((abs(k - 1 - t * fstep / 7) for k in kick), default=99) for t in drums]
    check("every CV3 kick within 2 frames", drums and max(late) <= 2, f"{len(drums)}, worst {max(late, default=0):.1f}")
    # the triangle's lengths: CV3's linear counter, (value + 1) x (length in sixteenths) quarter frames
    e = []
    for t, d, m, a in M.interpret(mem, 2, total):
        if isinstance(m, int) and (a[0][1] + 1) * d / 28 < d - 1:
            e.append(sum(regs[round((t + i) * fstep / 7) + 1][8] & 127 > 0 for i in range(d)) - (a[0][1] + 1) * d / 28)
    check("triangle: note lengths of CV3's linear counter", e and abs(sum(e) / len(e)) < .5 and max(map(abs, e)) <= 2, f"{len(e)} notes, mean {sum(e) / len(e):+.2f} frames, worst {max(map(abs, e)):.1f}")
    # volumes: CV3's frame by frame times GAIN (its release and echo included)
    env = M.raw(cv3, "bank_98.asm")
    for ch in (0, 1):
        fr, n = M.pulse_frames(mem, env, ch, total); k = fstep / 7
        e = [(regs[round((t + i) * k) + 1][4 * ch] & 15) - min(15, fr[t + i][1] * M.GAIN) for t, d, m in n for i in range(d)]
        near = sum(abs(x) <= 2 for x in e) / len(e)
        check(f"channel {ch}: CV3's volume envelope", near >= .85 and abs(sum(e) / len(e)) < .5, f"{100 * near:.0f}% of frames within 2 of 15, mean {sum(e) / len(e):+.2f}")
    # CV3's whole song (all channels) loops after 2688 frames
    for ch in (0, 1, 2, 5):
        ev = M.interpret(mem, ch, 2 * total)
        a = [(t, m) for t, d, m, _ in ev if t < total]
        b = [(t - total, m) for t, d, m, _ in ev if total <= t < 2 * total]
        check(f"CV3 channel {ch} repeats after 2688 frames", a == b and a, len(a))
print("all passed" if not fails else f"{fails} FAILED", flush=True)
sys.exit(bool(fails))
