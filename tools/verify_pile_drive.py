"""Shovel Knight's weapon (slot 9, hack/weapons_mm.asm PD_Fire) in Mesen 2 (user,
2026-12-18): B is charged (the buster's charge sound and flash) and the pile drive launches
on release, from the ground or in the air; the longer the charge, the higher and further
Mega Man goes (levels: tap / 50 frames / full); he is invulnerable from launch to landing
(MM4's invincibility timer $3C held at 1, no blink), and an enemy moved onto him then does
no damage (control: the same enemy hurts him when he is not pile-driving); landing throws the dirt (slots 1-3, type 9).

The run is planned in cynes (tools/emu.py: the enemy's slot is found there), then replayed
in Mesen with the same inputs and RAM writes; Mesen's readings decide pass/fail.
Fixtures (RAM writes, not play): the weapon is given full and refilled before each launch;
Mega Man is put back at the same spot before each launch; an enemy is moved onto him
mid-flight.
    python3 -I tools/verify_pile_drive.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from emu import Game
from mesen import Run

ops, cyn = [], {}
g = Game().start_stage("pharaoh")


def hold(n, *b):
    ops.append(("hold", n, b)); g.hold(n, *b)


def write(a, v):
    ops.append(("write", a, v)); g.ram[a] = v


def read(label, *addrs):
    ops.append(("read", label, addrs)); cyn[label] = [g.ram[a] for a in addrs]


T92 = (g.ram[0x92] + 4) & 0xFF                      # same MM4 frame in both emulators
ops.append(("until", 0x92, T92))
while g.ram[0x92] != T92:
    g.hold(1)
write(0xB9, 0x9C)                                   # fixture: Shovel Knight's weapon, full
hold(6, "start"); hold(40); hold(6, "down"); hold(8); hold(6, "start"); hold(60)
read("weapon", 0xA0)
X0 = (g.ram[0x330], g.ram[0x348], g.ram[0x378])


def launch(label, charge, air=False, enemy=None, frames=90, wait=60):
    write(0xB9, 0x9C)
    for f, v in zip((0x330, 0x348, 0x378), X0):
        write(f, v)
    hold(wait)
    for sl in (0x301, 0x302, 0x303):                # fixture: the last landing's dirt gone
        write(sl, 0)
    if air:
        hold(6, "a")
        if charge:
            hold(charge, "b", "a")
    elif charge:
        hold(charge, "b")
    if not charge:
        hold(2, "b")
    read(f"{label}_rel", 0x6034, 0x30)               # charge count reset, state
    for i in range(frames):
        hold(1)
        read(f"{label}{i}", 0x330, 0x348, 0x378, 0x6030, 0x3C, 0xB0, 0x5B8, 0x30, 0x301, 0x302, 0x303)
        if enemy is not None and i in (6, 8, 10):
            for fld in (0x330, 0x348, 0x378):
                write(fld + enemy, g.ram[fld])
        if i == 8:
            ops.append(("snap", label))


launch("tap", 0)
launch("half", 60)
launch("full", 110)
launch("air", 0, air=True)
n = 0                                               # an enemy for the contact test
while not [s for s in range(8, 23) if g.ram[0x300 + s] and g.ram[0x408 + s] & 0x80 and g.ram[0x528 + s] & 0x80]:
    hold(1, "right"); n += 1
    assert n < 900, "no enemy found"
E = [s for s in range(8, 23) if g.ram[0x300 + s] and g.ram[0x408 + s] & 0x80 and g.ram[0x528 + s] & 0x80][0]
X0 = (g.ram[0x330], g.ram[0x348], g.ram[0x378])
read("enemy", 0x300 + E, 0x408 + E)
read("ctl_before", 0xB0, 0x6030, 0x3C)              # control: standing, the enemy hurts
for _ in range(3):
    for fld in (0x330, 0x348, 0x378):
        write(fld + E, g.ram[fld])
    hold(1)
read("ctl_after", 0xB0, 0x30, 0x300 + E)
for _ in range(150):                                # his hurt invincibility over; fixture: the
    write(0x378 + E, 16)                            # enemy held at the top of the screen
    hold(1)
write(0xB0, 0x9C)                                   # fixture: full health
read("pre_hit", 0x3C, 0x300 + E, 0x30)
launch("hit", 0, enemy=E, frames=30, wait=1)

r = Run(fresh_save=True)
r.start_stage("pharaoh")
for op in ops:
    if op[0] == "hold": r.hold(op[1], *op[2])
    elif op[0] == "write": r.write(op[1], op[2])
    elif op[0] == "read": r.read(op[1], *op[2])
    elif op[0] == "until": r.until(op[1], op[2], 20, "frame counter sync")
    else: r.snap(op[1])
res = r.go(timeout=900)
if res.timeout or res.code:
    sys.exit(f"FAIL: Mesen run ended early ({res.timeout or res.code})")
res.save_grid("build/shots/verify_pile_drive.png", cols=5)
m = res.reads
fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok: fails.append(name)


diff = [k for k in cyn if cyn[k] != m.get(k)]
print("cynes/Mesen readings differ (Mesen decides):", diff[:6] if diff else "none")
check("weapon selected", m["weapon"] == [9], f"$A0 {m['weapon']}")


def flight(label, frames=90):
    rows = [m[f"{label}{i}"] for i in range(frames)]
    on = [i for i, r_ in enumerate(rows) if r_[3]]
    if not on:
        return None
    x = lambda r_: r_[1] * 256 + r_[0]
    end = on[-1]
    y0 = rows[0][2]
    peak = min(r_[2] for r_ in rows[:end + 1])
    return dict(rise=y0 - peak, dist=abs(x(rows[end]) - x(rows[0])), frames=len(on),
                landed=end + 1 < frames and rows[end + 1][3] == 0, inv=all(rows[i][4] >= 1 for i in on),
                blink=any(rows[i][6] for i in on),
                dirt=any(9 in r_[8:11] for r_ in rows[end + 1:end + 8]))


fl = {k: flight(k) for k in ("tap", "half", "full", "air")}
for k, v in fl.items():
    check(f"{k}: launched and landed", v is not None and v["landed"], str(v))
if all(fl[k] for k in ("tap", "half", "full")):
    t, h, f = fl["tap"], fl["half"], fl["full"]
    check("longer charge: higher", t["rise"] < h["rise"] < f["rise"], f"rise {t['rise']} / {h['rise']} / {f['rise']} px")
    check("longer charge: further", t["dist"] < h["dist"] < f["dist"], f"distance {t['dist']} / {h['dist']} / {f['dist']} px")
c = [m[f"{k}_rel"][0] for k in ("tap", "half", "full")]      # (read the frame before release)
check("charge counts: tap < 50 <= half < 92 <= full", c[0] < 50 <= c[1] < 92 <= c[2], f"DOC_CH {c}")
check("in the air: launched while airborne", m["air_rel"][1] != 0 and fl["air"] is not None, f"state {m['air_rel']}")
check("invulnerable in flight ($3C >= 1), no blink",
      all(v and v["inv"] and not v["blink"] for v in fl.values()), str({k: (v["inv"], v["blink"]) if v else None for k, v in fl.items()}))
check("landing throws dirt (type 9)", all(v and v["dirt"] for v in fl.values()), str({k: v["dirt"] if v else None for k, v in fl.items()}))
hit = [m[f"hit{i}"] for i in range(30)]
hp = [r_[5] & 0x1F for r_ in hit]
check("enemy moved onto him mid-flight: no damage", m["enemy"][1] & 0x80 and len(set(hp[:20])) == 1 and hit[10][3] == 1
      and hit[10][7] != 6, f"enemy slot {E} type ${m['enemy'][0]:02X}; HP {hp[:20]}; state {[r_[7] for r_ in hit[:20]]}")
b, a = m["ctl_before"], m["ctl_after"]
check("control: the same enemy hurts him when not pile-driving", b[1] == 0 and b[2] == 0 and a[0] & 0x1F < b[0] & 0x1F,
      f"HP {b[0] & 0x1F} -> {a[0] & 0x1F}, state {a[1]}; before the flight: $3C, enemy, state {m['pre_hit']}")
print("screenshot: build/shots/verify_pile_drive.png")
sys.exit(1 if fails else 0)
