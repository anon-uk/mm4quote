"""Misery's weapon (slot 4, hack/weapons_mm.asm) in Mesen 2: the ring shield, kills on
contact, the slow wear on a big enemy, the homing bats and their bursts.

The run is planned in cynes (tools/emu.py; enemy slots and positions are found there),
then replayed in Mesen with the same inputs and RAM writes (the two emulators run this
ROM frame for frame alike, tools/test_mesen.py), and Mesen's readings decide pass/fail.
Fixtures (RAM writes, not play): the weapon is given full; enemies are moved onto the
shield or a bat is moved onto an enemy; a test enemy's HP is set to 10.
    python3 -I tools/verify_misery_weapon.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from emu import Game
from mesen import Run

ops = []                      # replayed in Mesen: ("hold", n, buttons) / ("write", a, v) / ("read", label, addrs)
g = Game().start_stage("pharaoh")


def hold(n, *b):
    ops.append(("hold", n, b)); g.hold(n, *b)


def write(a, v):
    ops.append(("write", a, v)); g.ram[a] = v


def read(label, *addrs):
    ops.append(("read", label, addrs)); cyn[label] = [g.ram[a] for a in addrs]


cyn = {}
shootable = lambda: [s for s in range(8, 23) if g.ram[0x300 + s] and g.ram[0x408 + s] & 0x40 and g.ram[0x528 + s] & 0x80]


def walk_to_enemy():
    n = 0
    while not shootable():
        hold(1, "right"); n += 1
        assert n < 900, "no enemy found"
    return shootable()[0]


def onto(dst, src, dy=0):
    for f, a in ((0x330, 0), (0x348, 0), (0x378, dy)):
        write(f + dst, (g.ram[f + src] + a) & 255)


write(0xB4, 0x9C)                                   # fixture: Misery's weapon, full
hold(6, "start"); hold(40); hold(6, "down"); hold(8); hold(6, "start"); hold(60)
read("weapon", 0xA0)
hold(2, "b"); hold(4)
read("shield", 0x301, 0x559, 0xB4)
ops.append(("snap", "shield")); hold(6); ops.append(("snap", "shield6"))

S = walk_to_enemy()                                 # a small enemy (4 HP) onto the ring
read("small_before", 0x300 + S, 0x450 + S)
onto(S, 0, -20); hold(3)
read("small_after", 0x300 + S, 0x301)

B = walk_to_enemy()                                 # a 10-HP enemy held on the ring
write(0x450 + B, 10)
hps = []
for i in range(24):
    onto(B, 0, -20); hold(1)
    read(f"big{i}", 0x450 + B, 0x300 + B)

B2 = walk_to_enemy()                                # bats
write(0x450 + B2, 10)
hold(2, "b"); hold(1)
read("bats", 0x301, 0x302, 0x303)
ops.append(("snap", "bats"))
for i in range(12):
    if g.ram[0x301] == 0x0E:
        onto(1, B2)
    hold(1)
    read(f"bat{i}", 0x450 + B2, 0x301, 0x304)
    if i == 1:
        ops.append(("snap", "burst"))
for i in range(14):
    hold(1)
read("burst_end", 0x304)

r = Run(fresh_save=True)
r.start_stage("pharaoh")
for op in ops:
    if op[0] == "hold": r.hold(op[1], *op[2])
    elif op[0] == "write": r.write(op[1], op[2])
    elif op[0] == "read": r.read(op[1], *op[2])
    else: r.snap(op[1])
res = r.go()
if res.timeout or res.code:
    sys.exit(f"FAIL: Mesen run ended early ({res.timeout or res.code})")
res.save_grid("build/shots/verify_misery_weapon.png", cols=4)
m = res.reads
fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok: fails.append(name)


diff = [k for k in cyn if cyn[k] != m.get(k)]
for k in diff[:6]: print("  ", k, "cynes", cyn[k], "mesen", m.get(k))
check("cynes/Mesen agree", not diff, f"{len(cyn)} readings" + (f", differ: {diff[:4]}" if diff else ""))
check("weapon selected", m["weapon"] == [4], f"$A0 {m['weapon']}")
t, anim, en = m["shield"]
check("ring shield", t == 0x0F and anim == 0x01 and en & 0x7F == 26, f"type ${t:02X} anim ${anim:02X} energy {en & 0x7F}/28")
check("small enemy dies on touch", m["small_before"][1] == 4 and m["small_after"][0] == 0x9D and m["small_after"][1] == 0x0F,
      f"HP {m['small_before'][1]} -> type ${m['small_after'][0]:02X} (explosion $9D), shield ${m['small_after'][1]:02X}")
seq = [m[f"big{i}"][0] for i in range(24)]
hits = sum(1 for a, b in zip([10] + seq, seq) if b < a)
check("big enemy worn down slowly", seq[0] == 9 and 2 <= hits <= 4 and seq[-1] >= 6, f"HP over 24 frames {seq}")
check("three bats", m["bats"] == [0x0E] * 3, f"{[hex(v) for v in m['bats']]}")
bat = [m[f"bat{i}"] for i in range(12)]
hit = next((i for i, v in enumerate(bat) if v[0] < 10), None)
check("bat hit: 3 damage, burst", hit is not None and bat[hit][0] == 7 and bat[hit][1] == 0 and bat[hit][2] == 0x0E,
      f"first hit frame {hit}: {bat[hit] if hit is not None else bat[-1]}")
check("burst ends", m["burst_end"] == [0], f"slot 4 type {m['burst_end']}")
print("screenshots: build/shots/verify_misery_weapon.png")
sys.exit(1 if fails else 0)
