"""Replay the second pyramid pit with a returning boomerang and live platforms."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesen

for rom in ("build/mm4quote.nes", "build/mm4quote_debug.nes"):
    r = mesen.Run(rom, fresh_save=True, zero_ram=True)
    r.start_stage("pharaoh", checkpoint=1).wait(40).read("entry", 0xA0, 0xB5, 0xA1, 0xB6)
    for _ in range(9):
        r.hold(40, "right").hold(20, "right", "a")
    r.read("pit", 0x348, *range(0x300, 0x318)).snap("platform")
    r.hold(120, "right").read("death", 0x30, 0x348)
    r.hold(720, "right").read("back", 0x30, 0x348, 0x330, 0xA1)
    r.hold(12, "right").read("move", 0x330)
    z = r.go(timeout=120)
    assert not z.code and not z.timeout, z.stderr[-400:]
    d = z.reads
    assert d["entry"][:2] == [0, 0], d
    if "debug" in rom:
        assert d["entry"][3] == 156, d
    assert d["pit"][0] == 20 and 0x12 in d["pit"][1:], d
    assert d["death"] == [7, 20], d
    assert d["back"][:2] == [0, 18] and d["back"][3] == d["entry"][2] - 1, d
    assert d["move"][0] > d["back"][2], d
    print("PASS", rom, "Wire locked, pyramid spike death, respawn and movement")
