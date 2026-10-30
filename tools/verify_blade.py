# Mesen verification of the Blade (weapon 10, hack/blade.asm), equipped with Down+A:
# tiles and colour per level, one blade at a time, the throw from behind Quote and its
# speed, Lv1/2 lifetimes, Lv3's slashes, and damage on a boss. Cave Story's exact numbers
# are in tools/test_weapons.py (CPU-level).
#   python3 -I tools/verify_blade.py          (~2 min)
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

ROM = open("build/mm4quote.nes", "rb").read()[16:]
PAGE = {k: ROM[0x48 * 0x2000 + 0x100 * k: 0x48 * 0x2000 + 0x100 * (k + 1)] for k in (7, 8, 9)}   # blade1-3
LV10 = 0x603A
BLADES, EDGES = range(0xA3, 0xA6), (0xA6, 0xA7)
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def switch5(r):                                   # Down+A x5: Polar Star -> 4 -> 5 -> 6 -> 7 -> Blade
    for _ in range(5):
        r.hold(4, "down").hold(2, "down", "a").hold(2, "down").wait(20)
    return r

def objs(r, label):
    return r.read(label, *[0x300 + s for s in range(1, 5)], *[0x558 + s for s in range(1, 5)],
                  *[0x330 + s for s in range(1, 5)], *[0x318 + s for s in range(1, 5)], *[0x378 + s for s in range(1, 5)], 0x330, 0x378)

for lv in (0, 1):
    r = switch5(Run().start_stage("bright").write(LV10, lv).wait(10))
    r.read("eq", 0xA0, 0x613).chr("page", 0x1900, 0x19FF)
    r.hold(2, "b")
    for f in range(40):
        if f in (3, 4):
            r.hold(1, "b")                            # a second throw while the first flies: nothing
        else:
            r.wait(1)
        objs(r, f"t{f}")
    r.snap(f"lv{lv + 1}")
    res = r.go()
    eq = res.reads["eq"]
    check(f"Lv{lv + 1}: Down+A x5 equips the Blade", eq[0] == 10, eq)
    check(f"Lv{lv + 1}: its tile page", res.chr["page"] == PAGE[7 + lv])
    check(f"Lv{lv + 1}: colour", eq[1] == 0x11, hex(eq[1]))
    rows = [res.reads[f"t{f}"] for f in range(40)]
    live = [[i for i in range(4) if row[i] == 2 and row[4 + i] in BLADES] for row in rows]
    check(f"Lv{lv + 1}: one blade at a time", max(len(l) for l in live) == 1, max(len(l) for l in live))
    k = live[0][0]
    alive = [f for f in range(40) if rows[f][k] == 2 and rows[f][4 + k] in BLADES]
    xs = [rows[f][8 + k] * 256 + rows[f][12 + k] for f in alive]
    dv = [b - a for a, b in zip(xs, xs[1:])]
    check(f"Lv{lv + 1}: 3.33 px/f (Cave Story 0x800)", set(dv[1:]) == {0x0355}, (dv, [(rows[f][8 + k], rows[f][12 + k], rows[f][4 + k]) for f in alive]))
    want = (36, 22)[lv]
    check(f"Lv{lv + 1}: {want} frames (or until it leaves the screen)", abs(len(alive) + 1 - want) <= 1 or rows[alive[-1]][8 + k] > 0xE8,
          f"{len(alive) + 1} frames, last x {rows[alive[-1]][8 + k]}")
    check(f"Lv{lv + 1}: thrown from behind Quote", rows[0][8 + k] < rows[0][20] + 2, (rows[0][8 + k], rows[0][20]))
    res.save_grid(f"build/shots/blade_lv{lv + 1}.png", cols=1)

# Lv3 and the bosses: blades hurt them; Lv3 drops slashes and stops on its first hit
for stage, lv in (("skull", 0), ("skull", 1), ("skull", 2)):   # four bosses: Skull Man stays in range
    r = Run().goto_boss(stage).write(0xA0, 10).write(LV10, lv).write(0x6005, lv).write(0x6007, 10).wait(10)
    r.read("hp0", 0xBF).chr("page", 0x1900, 0x19FF)
    for k in range(3):
        if lv == 2:
            r.write(0x330, 0x98)                     # within the King's blade's ~96 px (Cave Story's range)
        r.hold(2, "b")
        for f in range(50):
            r.write(0xB0, 0x9C).write(0x6005, lv).wait(1)      # (hits would also drain the level)
            if f % 2 == 0:
                objs(r, f"s{k}_{f}")
            if k == 0 and f in (10, 20, 30):
                r.snap(f"{stage}{f}")
    r.read("hp1", 0xBF)
    res = r.go()
    if res.timeout:
        check(f"{stage}: reached the boss", False, res.timeout); continue
    hp0, hp1 = res.reads["hp0"][0] & 0x1F, res.reads["hp1"][0] & 0x1F
    check(f"{stage}: Lv{lv + 1} blades hurt the boss", hp1 < hp0, f"{hp0} -> {hp1}")
    if lv == 2:
        check("Lv3: its tile page", res.chr["page"] == PAGE[9])
        slashes = max(sum(1 for i in range(4) if v[i] == 2 and v[4 + i] in EDGES) for v in (res.reads[f"s{k}_{f}"] for k in range(3) for f in range(0, 50, 2)))
        check("Lv3: slashes come off the King's blade", slashes >= 1, slashes)
    res.save_grid(f"build/shots/blade_{stage}.png", cols=3)

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
