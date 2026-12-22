# Mesen verification that the boss theme's copy in battery RAM ($6100-$7522, made at the
# title: tools/eyes_of_flame.py) stays intact through play: a boss fight with the menu,
# the Booster, weapon switching and firing. (2026-10-29: game state and the menu's tile
# buffer had been placed inside it, so the theme played wrong.)
# Also: the Robot Master fights (Mario's, Doc Robot's) play the MMZ3 boss theme
# (tools/mmz3_boss.py; $60B3 = 6 routes its song reads).
#   python3 -I tools/verify_bossmusic.py          (~2 min)
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run
import eyes_of_flame as E

org, blob, starts = E.build()
off = E.SRAM_ADDR - 0x6000
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

r = Run().goto_boss("pharaoh").chr("start", off, off + len(blob) - 1, "nesSaveRam")   # (Bright Man is cut)
r.read("theme", 0x60B3)                                      # 6: the MMZ3 boss theme plays (music_ste.asm)
r.tap("start", after=80).tap("right", after=12).tap("start", after=150)      # menu: equip the Snake
for _ in range(3):
    r.hold(12, "a").hold(1).hold(20, "a", "right").hold(30)                    # jump + boost
    r.write(0xB0, 0x9C).hold(2, "b").wait(20)                                  # fire
r.tap("start", after=80).tap("down", after=12).tap("start", after=150)        # menu again
r.chr("end", off, off + len(blob) - 1, "nesSaveRam")
res = r.go()
if res.timeout:
    check("reached the boss", False, res.timeout)
else:
    a, b = res.chr.get("start", b""), res.chr.get("end", b"")
    check("in the boss fight, the song's copy is intact", a == blob, sum(1 for x, y in zip(a, blob) if x != y))
    check("after the menu, the Booster and firing, still intact", b == blob,
          [hex(E.SRAM_ADDR + i) for i, (x, y) in enumerate(zip(b, blob)) if x != y][:8])
    check("Robot Master fight (Mario): the MMZ3 boss theme plays ($60B3 = 6)", res.reads.get("theme") == [6], res.reads.get("theme"))
# Doc Robot's fight (stage 7) has the same theme
d = Run().goto_boss("skull").wait(60).read("theme", 0x60B3).go()
check("Doc Robot's fight: the MMZ3 boss theme plays ($60B3 = 6)", not d.timeout and d.reads.get("theme") == [6], (d.timeout, d.reads.get("theme")))
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
