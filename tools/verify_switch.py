# Mesen verification of Down+A quick weapon switching (weapons.asm, Quote_QuickSwitch)
# through the arsenal (save.asm Quote_Arsenal: slots 6 and 7 left out):
# from the ground, Down+A goes to the next weapon without jumping, loads its palette,
# and its tiles reach PPU $1900 within a few frames; the weapon then fires.
#   python3 -I tools/verify_switch.py          (~30 s)
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
ROM = open("build/mm4quote.nes", "rb").read()[16:]

def page(w, v=0):
    bank = ROM[0x27 * 0x2000 + (SYM["Quote_PageBank"] & 0x1FFF) + 2 * w + v]
    src = ROM[0x27 * 0x2000 + (SYM["Quote_PageSrc"] & 0x1FFF) + 2 * w + v]
    o = bank * 0x2000 + (src - 0x80) * 0x100
    return ROM[o:o + 0x100]

fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

ARSENAL = [1, 2, 3, 4, 5, 8, 0]                          # Down+A order (6, 7 are not in the arsenal)
r = Run().start_stage("bright").wait(10)
for k in range(len(ARSENAL)):
    r.read(f"pre{k}", 0x378, 0xA0)
    r.hold(4, "down").hold(2, "down", "a").hold(2, "down")
    r.read(f"mid{k}", 0x378, 0xA0, 0x30, 0x611, 0x612, 0x613)
    r.wait(20).chr(f"chr{k}", 0x1900, 0x19FF).read(f"idle{k}", 0x301, 0x302, 0x303, 0x304, 0x305)
    r.hold(2, "b").wait(3).read(f"shot{k}", 0x301, 0x302, 0x303, 0x304, 0x305)
    r.wait(40)
r.snap("end")
res = r.go()

for k in range(len(ARSENAL)):
    pre, mid = res.reads[f"pre{k}"], res.reads[f"mid{k}"]
    want = ARSENAL[k]
    pal = list(ROM[0x3C * 0x2000 + 0x1B04 + 4 * want: 0x3C * 0x2000 + 0x1B04 + 4 * want + 3])
    if want == 2:
        pal[2] = 0x27                                     # the Fireball's Lv1 fire colour
    check(f"Down+A: weapon {pre[1]} -> {want}, no jump", mid[1] == want and mid[0] == pre[0] and mid[2] == 0,
          f"A0 {mid[1]}, y {pre[0]}->{mid[0]}, state {mid[2]}")
    check(f"weapon {want}: its palette", mid[3:6] == pal, [hex(v) for v in mid[3:6]])
    check(f"weapon {want}: its tiles at PPU $1900", res.chr[f"chr{k}"] == page(want))
    before, after = res.reads[f"idle{k}"], res.reads[f"shot{k}"]
    if want == 5:
        continue    # MM4's slot-5 weapon needs Up+B in the standing pose; Up is Quote's aim pose (docs/PHASE8.md)
    check(f"weapon {want}: fires after the switch", any(a and not b for a, b in zip(after[:4], before[:4])), f"{before} -> {after}")

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
