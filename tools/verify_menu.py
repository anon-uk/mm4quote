# Mesen verification of the Cave Story pause menu (menu.asm): every ARMS entry and
# every ITEM equips through MM4's own selection code, and Rush Coil / Marine / Jet
# ($A0 1-3, MM4's) still summon Rush.
#   python3 -I tools/verify_menu.py          (~1 min)
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

ARMS = [0, 4, 5, 6, 7, 10, 11]          # menu2chr.py ARMS: $A0 per entry
ITEMS = [3, 2, 12, 13]                  # after the E-tank: Rush Marine, Balrog (always, Jet's slot), Wire, Balloon
RUSH_SLOT = 0x304                       # MM4 summons Rush into object slot 4 ($3C8DD5)
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def stage():
    r = Run().start_stage("bright").wait(10)
    for w in ITEMS:
        r.write(0xB0 + w, 0x9C)          # Quote has every item
    return r

# the weapon tile page (sprite tiles $90-$9F, with the HUD icon in $9A-$9D) MM4's PPU should
# hold for weapon w at level lv (weapons.asm Quote_PageKey / PageBank / PageSrc)
ROM = open("build/mm4quote.nes", "rb").read()[16:]
SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
b27 = lambda a: ROM[0x27 * 0x2000 + (a & 0x1FFF)]
def page(w, lv):
    key = b27(SYM["Quote_PageKey"] + 3 * w + lv)
    bank, src = b27(SYM["Quote_PageBank"] + key), b27(SYM["Quote_PageSrc"] + key)
    if src >= 0xA0:
        bank, src = bank + 1, src - 0x20
    o = bank * 0x2000 + (src - 0x80) * 0x100
    return ROM[o: o + 0x100]

# ARMS: open, one step right, close: the cursor starts on the equipped weapon each time;
# after closing, the weapon's tiles and HUD icon are in place (Lv2, so not MM4's Lv1 set)
r = stage()
for w in ARMS:
    r.write(0x6030 + w, 1)
r.write(0x6005, 1)
for k in range(1, len(ARMS) + 1):
    r.tap("start", after=60).tap("right", after=12)
    if k == 1:
        r.snap("arms")
    r.tap("start", after=120).read(f"arm{k}", 0xA0, 0x6005).chr(f"page{k}", 0x1900, 0x19FF).snap(f"hud{k}")
res = r.go()
for k in range(1, len(ARMS) + 1):
    want = ARMS[k % len(ARMS)]
    got = res.reads.get(f"arm{k}")
    check(f"ARMS entry {k % len(ARMS)} equips weapon {want}", got and got[0] == want, got)
    if got:
        check(f"weapon {want} Lv{got[1] + 1}: after the menu its tile page and HUD icon are in place", res.chr[f"page{k}"] == page(want, got[1]))
res.save_grid("build/shots/menu_hud.png", cols=4)

# ITEMs: down to the E-tank, right to the item; Rush is called with B
for i, w in enumerate(ITEMS):
    r = stage().tap("start", after=60).tap("down", after=12)
    for _ in range(i + 1):
        r.tap("right", after=12)
    if i == 0:
        r.snap("items")
    r.tap("start", after=120).read("eq", 0xA0).hold(2, "b").wait(40).read("rush", RUSH_SLOT)
    res = r.go()
    check(f"ITEM {i + 1} equips weapon {w}", res.reads.get("eq") == [w], res.reads.get("eq"))
    if w <= 3:
        check(f"weapon {w}: B calls Rush (object slot 4)", res.reads.get("rush", [0])[0] != 0, res.reads.get("rush"))
    if res.shots:
        res.save_grid(f"build/shots/menu_item{i + 1}.png")

# closing the menu gives the stage back as it was: every tile, the backdrop colour
# (the menu borrows background tiles $80-$9F and sprite tiles $F0-$F2; its text must not
# overrun MM4's PPU queue into the palette kept at $07B0)
for w in (0, 6):
    r = stage().write(0xA0, w).wait(30).chr("palA", 0, 31, "nesPaletteRam").chr("chrA", 0, 0x1FFF)
    r.tap("start", after=80).tap("down", after=10).tap("right", after=10).tap("up", after=10)
    r.tap("start", after=150).chr("palB", 0, 31, "nesPaletteRam").chr("chrB", 0, 0x1FFF).snap(f"after{w}")
    res = r.go()
    ca, cb = res.chr["chrA"], res.chr["chrB"]
    changed = [t for t in range(512) if ca[16 * t: 16 * t + 16] != cb[16 * t: 16 * t + 16] and not 0x190 <= t < 0x1A0]
    check(f"weapon {w}: after the menu every stage tile is back", not changed, [hex(t) for t in changed[:8]])
    check(f"weapon {w}: after the menu the backdrop and sprite palettes are back",
          res.chr["palA"][0] == res.chr["palB"][0] and res.chr["palA"][16:] == res.chr["palB"][16:], (res.chr["palA"].hex(), res.chr["palB"].hex()))

# the vertically scrolling stages (Dr. Cossack 2, Dr. Wily 1: vertical mirroring) show the
# menu too, and closing it gives the stage back (menu.asm finds the nametable, QMNT)
def diff(a, b, box):
    a, b = a.crop(box), b.crop(box)
    pa, pb = a.load(), b.load()
    return sum(1 for y in range(a.size[1]) for x in range(a.size[0]) if pa[x, y] != pb[x, y]) / (a.size[0] * a.size[1])
menus = {}
for st in (None, 9, 12):
    r = Run().start_stage("bright", stage=st).wait(20).snap("before")
    r.tap("start", after=80).snap("menu").tap("start", after=150).snap("after")
    res = r.go()
    shots = dict(res.shots)
    if "after" not in shots:
        check(f"stage {st}: menu opened and closed", False, res.timeout); continue
    menus[st] = shots["menu"]
    res.save_grid(f"build/shots/menu_stage{st}.png", cols=3)
    check(f"stage {st}: after the menu the stage looks as before", diff(shots["before"], shots["after"], (0, 56, 256, 240)) < 0.05,
          round(diff(shots["before"], shots["after"], (0, 56, 256, 240)), 3))
for st in (9, 12):
    if st in menus and None in menus:
        d = diff(menus[None], menus[st], (0, 0, 256, 100))
        check(f"stage {st}: the menu is drawn (its top as in Bright Man's)", d < 0.01, round(d, 3))

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
