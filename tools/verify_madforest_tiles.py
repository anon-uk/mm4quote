"""Mesen: Mad Forest (stage 6) background tiles are CV3's (Claude, 2026-12-19).
The converter used to replace every tile of CV3's shared bank $40 with blank tile $00,
so the solid fills $3D/$3E (night sky, canopy, fog) and vines $3A-$3C drew as black squares.
For each start point (opening, checkpoints 1 and 2) the PPU's background pattern table
$0000-$0FFF must equal the stage CHR in bank $40, before and after a pause-menu cycle, and
the opening room's nametable must use fill tile $3D.
    python3 -I tools/verify_madforest_tiles.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesen import Run

ROM = "build/mm4quote.nes"
rom = open(ROM, "rb").read()
# bank $40 $A000-$AFFF in the 1 MB PRG (8 KB banks)
WANT = rom[16 + 0x40 * 8192:16 + 0x40 * 8192 + 0x1000]

fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {info}" if info else ""))
    if not ok: fails.append(name)

shots = []
for cp in (0, 1, 2):
    r = Run(fresh_save=True).start_stage("dive", checkpoint=cp)
    r.wait(30).snap(f"cp{cp}").chr("bg", 0, 0xFFF).chr("nt", 0, 0x7FF, "nesNametableRam")
    r.hold(6, "start").wait(90).hold(6, "start").wait(90).snap(f"cp{cp}menu").chr("bg2", 0, 0xFFF)
    z = r.go(timeout=300)
    if z.timeout: sys.exit(f"timed out: {z.timeout}")
    for k, when in (("bg", "on arrival"), ("bg2", "after the pause menu")):
        got = z.chr.get(k, b"")
        bad = [t for t in range(256) if got[t * 16:t * 16 + 16] != WANT[t * 16:t * 16 + 16]]
        check(f"checkpoint {cp}: BG tiles = stage CHR (bank $40) {when}", len(got) == 4096 and not bad,
              " ".join(f"{t:02X}" for t in bad[:16]))
    if cp == 0:
        nt = z.chr.get("nt", b"")
        check("opening draws CV3 solid fill $3D (night sky)", 0x3D in nt)
    shots += z.shots
from PIL import Image
os.makedirs("build/shots", exist_ok=True)
g = Image.new("RGB", (256 * 2, 240 * 3))
for i, (_, im) in enumerate(shots):
    g.paste(im, ((i % 2) * 256, (i // 2) * 240))
g.save("build/shots/verify_madforest_tiles.png")
print("screenshots: build/shots/verify_madforest_tiles.png")
print("FAIL" if fails else "PASS", f"({len(fails)} failed)" if fails else "")
sys.exit(1 if fails else 0)
