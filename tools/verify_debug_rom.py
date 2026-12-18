"""Debug ROM (tools/debug_rom.py) in Mesen 2: a new game starts with every weapon owned and
full ($B1-$BD = $9C) except the cut bosses' slots 7, 8, $0A, $0C (cleared by the stage
select), the normal ROM with Rush Coil only, and the debug ROM's weapon menu
opens (screenshot build/shots/verify_debug_rom.png).
    python3 -I tools/debug_rom.py && python3 -I tools/verify_debug_rom.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

fails = []
for rom, want in (("build/mm4quote.nes", [0x9C] + [0] * 12),
                  ("build/mm4quote_debug.nes",
                   [0 if 0xB1 + i in (0xB7, 0xB8, 0xBA, 0xBC) else 0x9C for i in range(13)])):
    r = Run(rom, fresh_save=True).start_stage("pharaoh")
    r.read("energy", *range(0xB1, 0xBE)).snap("stage")
    r.hold(6, "start").wait(40).snap("menu")
    res = r.go()
    got = res.reads.get("energy")
    ok = not (res.timeout or res.code) and got == want
    print(("PASS " if ok else "FAIL ") + f"{rom}: $B1-$BD {got}")
    if not ok: fails.append(rom)
    if "debug" in rom:
        res.save_grid("build/shots/verify_debug_rom.png", cols=2)
print("screenshot: build/shots/verify_debug_rom.png")
sys.exit(1 if fails else 0)
