# Mesen verification of the Spur (weapon 11, hack/spur.asm), equipped with Down+A:
# tiles and colour, Lv1's Polar Star shot, charging by holding B, the laser per charge
# level, its speed, its trail sprites, nothing fired while it is out, and damage on a
# boss (head and trail). Cave Story's exact numbers are in tools/test_weapons.py.
#   python3 -I tools/verify_spur.py          (~2 min)
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

ROM = open("build/mm4quote.nes", "rb").read()[16:]
PAGE = ROM[0x48 * 0x2000 + 0x100 * 10: 0x48 * 0x2000 + 0x100 * 11]   # spur1 ($8A)
QLV, QEXP = 0x6005, 0x6006
HEADS, TAILS, BOX = range(0xBB, 0xC1), range(0xAD, 0xB7), 0xB7
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def switch6(r):                                   # Down+A x6: Polar Star -> 4 -> 5 -> 6 -> 7 -> 10 -> Spur
    for _ in range(6):
        r.hold(4, "down").hold(2, "down", "a").hold(2, "down").wait(20)
    return r

def objs(r, label):
    return r.read(label, *[0x300 + s for s in range(24)], *[0x558 + s for s in range(24)], *[0x528 + s for s in range(24)],
                  *[0x330 + s for s in range(24)], *[0x348 + s for s in range(24)], *[0x318 + s for s in range(24)], QLV, QEXP, *[0x468 + s for s in range(24)], *[0x420 + s for s in range(24)])

def parse(v):
    return [dict(t=v[s], a=v[24 + s], f=v[48 + s], x=v[96 + s] << 8 | v[72 + s], fx=v[120 + s], age=v[146 + s], ended=v[170 + s]) for s in range(24)], v[144], v[145]

# charge levels (+2 EXP a Cave Story frame: Lv2 at 24 frames, Lv3 at 60, full at 180): let go after
# 10 (Lv1: nothing), 40 (Lv2 -> level 1), 100 (Lv3 -> level 2), 190 (full -> level 3) frames
WANT = {10: (0, 16), 40: (1, 26), 100: (2, 66), 190: (2, 200)}
for held, want in ((10, 0), (40, 1), (100, 2), (190, 3)):
    r = switch6(Run().start_stage("bright").wait(10))
    r.read("eq", 0xA0, 0x613).chr("page", 0x1900, 0x19FF)
    r.hold(held, "b")
    objs(r, "held")
    for f in range(44):
        r.wait(1)
        objs(r, f"t{f}")
        if f == 6 and want == 3:
            r.snap("full6")
        if f == 3 and held == 10:
            r.hold(2, "b")                        # a second press: another Polar Star shot
    res = r.go()
    if held == 10:
        eq = res.reads["eq"]
        check("Down+A x6 equips the Spur", eq[0] == 11, eq)
        check("its tile page", res.chr["page"] == PAGE)
        check("colour: the Polar Star's", eq[1] == 0x16, hex(eq[1]))
    o, lv, exp = parse(res.reads["held"])
    wl, we = WANT[held]
    check(f"held {held} frames: Lv{wl + 1}, ~{we} EXP", lv == wl and abs(exp - we) <= 4, (lv + 1, exp))
    rows = [parse(res.reads[f"t{f}"]) for f in range(44)]
    heads = [[s for s in range(1, 5) if o[s]["t"] == 2 and o[s]["a"] in HEADS] for o, _, _ in rows]
    if want == 0:
        shots = max(sum(1 for s in range(1, 5) if o[s]["t"] == 2 and o[s]["a"] == 0x48) for o, _, _ in rows)
        check("Lv1: a press fires the Polar Star's Lv3 shot, letting go no laser", shots >= 1 and not any(heads), (shots, heads[:3]))
        continue
    check(f"let go after {held} frames: one laser, level {want}", heads[0] and rows[0][0][heads[0][0]]["a"] == 0xBB + 2 * (want - 1),
          [hex(rows[0][0][s]["a"]) for s in heads[0]])
    check(f"... the level back to Lv1, 0 EXP", rows[0][1:] == (0, 0), rows[0][1:])
    if not heads[0]:
        continue
    s = heads[0][0]
    # Mesen samples video frames; the game may not update objects on each one.
    # Require the exact displacement for every AI tick, including zero displacement
    # only when the head's age also stays unchanged. This still catches a stalled
    # head whose AI runs, wrong speed, skipped updates, and backwards motion.
    # $0420 marks the end of flight; the stationary trail remains alive afterwards.
    flight = [o[s] for o, _, _ in rows if o[s]["t"] == 2 and o[s]["a"] in HEADS and not o[s]["ended"]]
    steps = [(b["age"] - a["age"], ((b["x"] << 8) | b["fx"]) - ((a["x"] << 8) | a["fx"]))
             for a, b in zip(flight, flight[1:]) if b["age"] >= 2]
    moving = sum(dt == 1 for dt, _ in steps)
    check(f"level {want}: 6.67 px per AI update (Cave Story 0x1000)",
          moving >= 8 and all(dt in (0, 1) and dx == dt * 0x06AB for dt, dx in steps), steps[:12])
    tails = max(sum(1 for k in range(8, 24) if o[k]["t"] == 2 and o[k]["a"] in TAILS and o[k]["f"] & 0x80) for o, _, _ in rows)
    check(f"level {want}: 3 trail sprites follow it", tails == 3, tails)
    check(f"level {want}: one laser at a time", max(len(h) for h in heads) == 1)
    if want == 3:
        res.save_grid("build/shots/spur_full.png", cols=1)

# a boss: the laser and its trail hurt it
r = Run().goto_boss("skull").write(0xA0, 11).wait(10)
r.read("hp0", 0xBF)
seen = []
for k in range(3):
    r.write(0x330, 0x60).hold(190, "b").wait(1)
    for f in range(70):
        r.write(0xB0, 0x9C).wait(1)
        if f % 2 == 0:
            objs(r, f"b{k}_{f}")
        if k == 0 and f in (4, 12, 24):
            r.snap(f"ring{f}")
r.read("hp1", 0xBF)
res = r.go()
if res.timeout:
    check("reached the boss", False, res.timeout)
else:
    hp0, hp1 = res.reads["hp0"][0] & 0x1F, res.reads["hp1"][0] & 0x1F
    check("full-charge lasers hurt the boss", hp1 < hp0, f"{hp0} -> {hp1}")
    boxes = sum(1 for k in range(3) for f in range(0, 70, 2)
                for o in [parse(res.reads[f"b{k}_{f}"])[0]] for s in range(1, 5) if o[s]["t"] == 2 and o[s]["a"] == BOX and o[s]["f"] & 0x80)
    check("the trail's hit boxes were put on the boss", boxes > 0, boxes)
    res.save_grid("build/shots/spur_ring.png", cols=3)

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
