"""Hero's End on the built ROM (tools/heros_end.py): storage, the track slot, the length against MM4's jingle, every melody
note of the excerpt heard in the driver's own output, and the other songs unchanged.
python3 -I tools/test_heros_end.py [rom built before this change, for the comparison of the other songs]"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
import heard, heros_end as H, music, apu_render

ROM = "build/mm4quote.nes"
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail != "" else ""), flush=True)
    fails += not ok

org, blob, header = H.build()
rom = Path(ROM).read_bytes()[16:]
vanilla = Path("build/vanilla.nes").read_bytes()[16:]
def bank(r, b, a, n): o = b * 8192 + (a & 0x1FFF); return r[o:o + n]

check("song data is in its bank", bank(rom, H.BANK, H.AT, len(blob)) == blob, len(blob))
check("header and track $44's table entry", bank(rom, 0x1E, H.HEADER, 9) == bytes(header)
      and bank(rom, 0x1E, 0x8A43 + 2 * H.TRACK, 2) == bytes([H.HEADER >> 8, H.HEADER & 255]))
check("track $44 is an empty slot in MM4", bank(vanilla, 0x1E, 0x8A43 + 2 * H.TRACK, 2) == bytes(2))
check("the Doctor map asks for track $44", bank(rom, 0x39, 0x842D, 5) == bytes([0xA9, H.TRACK, 0x20, 0xBC, 0xF6]),
      bank(rom, 0x39, 0x842D, 5).hex())
p = vanilla[0x1E * 8192 + 0xA43 + 2 * 0x3B:][:2]; a = p[0] << 8 | p[1]
size = 0xD2BA - a                                      # up to track $3C
check("MM4's jingle (track $3B) keeps its table entry and data", bank(rom, 0x1E, 0x8A43 + 2 * 0x3B, 2) == p
      and bank(rom, 0x1D, a, size) == bank(vanilla, 0x1D, a, size), hex(a))


def play(path, track, frames=700, stage=0x12):
    """-> (frames until the driver has ended the song, sounding pitches per frame, the CPU's song mode)"""
    os.environ["ROM"] = path
    import importlib, cpu6502
    importlib.reload(cpu6502)
    c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = stage
    c.a = track; c.call(0x8003, limit=5000000)
    for f in range(frames):
        c.call(0x8000, limit=2000000)
        if not (c.ram[0x753] | c.ram[0x757]): return f, c.sram[0xB3]
    return None, c.sram[0xB3]


old, _ = play(ROM, 0x3B)
new, mode = play(ROM, H.TRACK)
check("$60B3 = 7 while it is set up", mode == 7, mode)
check("as long as MM4's jingle, within 3 frames, and it ends", new is not None and abs(new - old) <= 3, f"new {new}, old {old} frames")
F = 8                                                  # frames a sixteenth
frames, regs = heard.frames(ROM, H.TRACK, new + 8, 0x12)
mel = H.melody(org)
src = [k + 24 for a, b, at in H.CUT for s, l, k, v in music.org_notes(org["tracks"][1]) if a <= s < b]
check("the excerpt keeps every melody note of its source steps", [k for s, l, k in mel] == src, len(src))
missed = []
for s, l, k in mel:
    w = [f[0] for f in frames[s * F + 1:(s + l) * F + 1]]
    if sum(m is not None and abs(m - k) < .45 for m in w) < .6 * len(w): missed.append((s, l, k))
check("every melody note sounds on pulse 1 in its place", not missed, missed)
P = {name: [(t / 6, n / 6, k) for t, n, k, st in ev] for name, ev in H.arrangement(org).items() if name != "noise"}
lost = heard.heard(ROM, H.TRACK, 0x12, P, F, 1, show=4, out=frames)
check("accompaniment heard (90% or more of its notes)", len(lost) <= .1 * sum(map(len, P.values())), len(lost))
off = max((abs(m - round(m)), x, q) for x, f in enumerate(frames) for q, m in enumerate(f[:3]) if m is not None)
check("in tune (vibrato included) within 40 cents", off[0] < .4, off)
hits = sum(a[14] != b[14] or a[12] & 15 > b[12] & 15 for a, b in zip(regs[1:], regs))
check("the noise channel plays", hits > 8, hits)
last = max(x for x, r in enumerate(regs) if r[0] & 15 or r[4] & 15 or r[8] & 127 or r[12] & 15)
check("silent when it has ended", last <= new, last)

if len(sys.argv) > 1:
    # every other track MM4 can play: the same register writes as before this change
    def writes(path, t, stage):
        try: return [[x[1:] for x in f] for f in apu_render.run_driver(t, 240, path, stage=stage)]
        except Exception as e: return type(e).__name__
    n = rom[0x1E * 8192 + 0xA40]
    bad = [(hex(t), s) for t in range(n) for s in ((0,) if t not in (8, 9, 0x11, 0x16) else (0, 8, 12, 15))
           if t != H.TRACK and writes(sys.argv[1], t, s) != writes(ROM, t, s)]
    check(f"all other tracks ({n - 1}) play as before", not bad, bad[:5])
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(bool(fails))
