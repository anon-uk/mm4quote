"""Mesen section test. Pass the same DDII ZIP used for into_the_turf.py."""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesen
from into_the_turf import mission

pages, patterns, palette = mission(sys.argv[1])
fields = (0x22, 0x348, 0x330, 0x378, 0x30, 0x2B)
for name in ("into_the_turf", "into_the_turf_debug"):
    r = mesen.Run(f"build/{name}.nes", fresh_save=True, zero_ram=True).wait(840)
    for _ in range(3):
        r.tap("start", after=90)
    r.tap("right").tap("start", after=60).until(48, 10).until(48, 0).wait(20)
    r.chr("bg", 0, 4095).chr("nt", 0, 1023, "nesNametableRam")
    for step in range(9):
        if step in (0, 4, 8):
            r.read(str(step), *fields).snap(str(step))
        r.hold(18, "right", "a").hold(32, "right")
    r.hold(32, "up").read("climb", *fields).press("up").until(0x30, 0, what="ladder exit").wait(10).read("landing", *fields)
    r.hold(48, "up").read("upperBack", *fields)
    r.tap("start", after=60).tap("start", after=60).chr("resume", 0, 4095).snap("upper")
    r.hold(320, "down").read("return", *fields)
    z = r.go(timeout=120)
    assert not z.code and not z.timeout, (z.timeout, z.stderr[-400:])
    z.save_grid(f"build/{name}.png", cols=2)
    d = z.reads
    for index, step in enumerate(("0", "4", "8")):
        assert d[step][:2] == [0, index] and d[step][3:] == [148, 0, 32], d
    assert d["climb"][4] == 3 and d["climb"][3] < 148, d
    assert d["landing"] == [0, 3, 200, 180, 0, 129], d
    assert d["upperBack"] == [0, 3, 200, 156, 0, 129], d
    # Continuing to hold Down after dismount walks to the front of the street.
    assert d["return"] == [0, 2, 200, 180, 0, 32], d
    for label in ("bg", "resume"):
        actual = bytes(z.chr[label])
        assert actual == patterns, (label, sum(a != b for a,b in zip(actual, patterns)))
    nt = bytes(z.chr["nt"])
    # Both engines prefetch the next page into the masked left column.
    # Compare all 24 rows including that column to the original Mesen capture
    # (Japanese DDII, nametable $2800, first Williams wave).
    assert sha256(nt[:768]).hexdigest() == "0ab5127ba54b04e0b701dca00950cd7e46e122d4a3a2b306bd7a7d157a9b71b9", "opening tile rows"
    assert nt[960:1008] == pages[0][1][:48], "opening attributes"
    print("PASS", name, "original graphics, jump route, ladder round trip, pause restore")
