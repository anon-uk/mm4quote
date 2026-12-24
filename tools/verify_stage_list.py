"""The debug ROM's stage list (hack/debug_stages.asm) in Mesen: Select on the stage select opens it; every one of the 15
stages is chosen with the controller, loads, and Select + Start brings the stage select back unchanged; clearing a castle
stage chosen from the list leads to the next one; Start alone still pauses.
    python3 -I tools/debug_rom.py && python3 -I tools/verify_stage_list.py [0 1 2 3]     (parts: 0-2 stages, 3 the rest)
Screenshots: build/shots/verify_stage_list_*.png
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run, ST_TELEPORT, ST_STAND
from PIL import Image, ImageChops

ROM = "build/mm4quote_debug.nes"
ORDER = (1, 2, 3, 6, 7, 4, 8, 9, 10, 11, 12, 13, 14, 15, 0)     # tools/debug_rom.py LIST
fails = []
def check(name, ok, info=""):
    print("PASS" if ok else "FAIL", name, "" if ok else info)
    if not ok: fails.append(name)

def begin(): return Run(ROM, fresh_save=True).wait(840).tap("start", after=90).tap("start", after=90).wait(120)
def lands(r, what, limit=900): return r.until(0x30, ST_TELEPORT, limit=limit, what=what + ": teleport").until(0x30, ST_STAND, limit=900, what=what + ": landing").wait(30)
def choose(r, i):
    r.tap("select", after=20)
    for _ in range(i if i <= 8 else len(ORDER) - i): r.tap("down" if i <= 8 else "up", after=8)
    return r.snap(f"list_{i}").tap("a" if i % 2 else "start", after=1)

def stages(part):
    mine = range(len(ORDER))[part::3]
    r = begin().snap("select")
    for i in mine:
        lands(choose(r, i), f"stage {ORDER[i]}")
        r.read(f"in{i}", 0x22, 0xAA, 0x1F).snap(f"stage_{ORDER[i]}")
        r.hold(8, "select").hold(4, "select", "start").wait(260).read(f"out{i}", 0xA9, 0x1F).snap(f"after_{ORDER[i]}")
    res = r.go(timeout=110)
    check(f"part {part} ran to its end", not (res.timeout or res.code), (res.timeout, res.code))
    shots = dict(res.shots)
    def screen(label): return shots[label].convert("RGB").crop((0, 24, 256, 240))      # (below PRESS START, which blinks)
    def frame_free(im):                                                                 # the cursor frame blinks
        im = im.copy(); im.paste((0, 0, 0), (96, 56, 168, 128)); return im
    for i in mine:
        s = ORDER[i]
        if f"in{i}" not in res.reads or f"after_{s}" not in shots: check(f"stage {s}", False, "not reached"); continue
        got = res.reads[f"in{i}"]
        check(f"stage {s}: chosen from the list, at its start", got[0] == s and got[2] == (2 if s == 4 else 0) and (s < 8 or got[1] == (1 << s - 8) - 1), got)
        same = ImageChops.difference(frame_free(screen("select")), frame_free(screen(f"after_{s}"))).getbbox() is None
        check(f"stage {s}: Select + Start leads back to the same stage select", same)
    os.makedirs("build/shots", exist_ok=True)
    res.save_grid(f"build/shots/verify_stage_list_{part}.png", cols=6)

def rest():
    r = lands(choose(begin(), ORDER.index(12)), "Doctor 1")
    r.hold(6, "start").wait(40).snap("paused").read("bank", 0x45).hold(6, "start").wait(60).read("play", 0x22, 0x30).snap("on")
    r.write(0x133, 1).write(0x134, 0).write(0x30, 8).until(0x22, 13, limit=3000, what="Doctor 1 cleared: Doctor 2 loads")
    lands(r, "Doctor 2", 1500).read("next", 0x22, 0xAA).snap("next")
    r.hold(8, "select").hold(4, "select", "start").wait(260).tap("select").snap("list").tap("b", after=200).snap("back").tap("start", after=1)
    lands(r, "the centre portrait still works").read("centre", 0x22)
    res = r.go(timeout=110)
    check("the rest ran to its end", not (res.timeout or res.code), (res.timeout, res.code))
    check("Start alone pauses and goes on", res.reads.get("play") == [12, 0], res.reads.get("play"))
    check("Doctor 1 cleared leads to Doctor 2", res.reads.get("next") == [13, 0x1F], res.reads.get("next"))
    check("B leads back; Start on the centre portrait starts Cossack 1", res.reads.get("centre") == [8], res.reads.get("centre"))
    os.makedirs("build/shots", exist_ok=True)
    res.save_grid("build/shots/verify_stage_list_3.png", cols=4)

for p in [int(a) for a in sys.argv[1:]] or range(4): stages(p) if p < 3 else rest()
print("stage list:", f"{len(fails)} FAILED" if fails else "OK")
sys.exit(1 if fails else 0)
