"""Misery's weapon (slot 4, hack/weapons_mm.asm) in Mesen 2: the ring shield, damage on
contact (2 a hit, spaced by the enemy's hit flash; no instant kills: user, 2026-12-18),
six bats fired one a press, each taking a ring off (anims $0C-$10 = 5..1 rings), the
sixth replacing the shield; the bat's hit and burst; a second run: the shield destroys
an enemy shot (type $34) it touches and stays (user, 2026-12-18).

The run is planned in cynes (tools/emu.py; enemy slots and positions are found there),
then replayed in Mesen with the same inputs and RAM writes (the two emulators run this
ROM frame for frame alike, tools/test_mesen.py), and Mesen's readings decide pass/fail.
Fixtures (RAM writes, not play): the weapon is given full; enemies are moved onto the
shield or a bat is moved onto an enemy; a test enemy's HP is set to 10; after each bat
press the bats in slots 2-3 are removed, so the next press has a free slot and the
hit/burst reading measures the sixth bat (slot 1) alone.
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


def sync92():
    """wait for the same MM4 frame counter in both emulators: closing the pause menu (which
    uploads the icons with rendering off) can leave Mesen a frame apart from cynes"""
    t = (g.ram[0x92] + 4) & 0xFF
    ops.append(("until", 0x92, t))
    while g.ram[0x92] != t:
        g.hold(1)


write(0xB4, 0x9C)                                   # fixture: Misery's weapon, full
hold(6, "start"); hold(40); hold(6, "down"); hold(8); hold(6, "start"); hold(60)
sync92()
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

write(0x300 + B, 0)                                 # fixture: the worn enemy removed (it sits on
hold(60)                                            # Mega Man: bats would hit it at once)
B2 = walk_to_enemy()                                # bats: six presses
write(0x450 + B2, 10)
for k in range(6):
    hold(2, "b"); hold(1)
    read(f"press{k}", 0x301, 0x559, 0x302, 0x303)
    if k == 0:
        ops.append(("snap", "bats"))
    if k < 5:
        write(0x302, 0); write(0x303, 0)            # fixture: free the bat slots
        hold(2)
for i in range(12):                                 # second one homes in a frame later is timing)
    if g.ram[0x301] == 0x0E or i < 6:               # held on for 6 frames even after cynes's hit:
        onto(1, B2)                                 # the hit can land a frame apart in the two
    hold(1)
    read(f"bat{i}", 0x450 + B2, 0x301, 0x304)
    if i == 1:
        ops.append(("snap", "burst"))
for i in range(14):
    hold(1)
read("burst_end", 0x304)

ops1, cyn1 = ops, cyn                               # second run: an enemy shot
ops, cyn = [], {}
g = Game().start_stage("pharaoh")
T92 = (g.ram[0x92] + 4) & 0xFF                      # sync on MM4's frame counter (enemy
ops.append(("until", 0x92, T92))                    # timing): Mesen's boot can run a frame
while g.ram[0x92] != T92:                           # apart from cynes's (power-on RAM)
    g.hold(1)
write(0xB4, 0x9C)
hold(6, "start"); hold(40); hold(6, "down"); hold(8); hold(6, "start"); hold(60)
hold(2, "b"); hold(4)
n = 0
while not [s for s in range(5, 24) if g.ram[0x300 + s] == 0x34]:
    write(0xB0, 0x9C); write(0xB4, 0x9C); hold(1, "right"); n += 1
    assert n < 900 and g.ram[0x301] == 0x0F, "no enemy shot found"
K = [s for s in range(5, 24) if g.ram[0x300 + s] == 0x34][0]
for _ in range(8):                                  # (Mesen may run a lag frame behind)
    write(0xB0, 0x9C); hold(1)
read("shot_before", 0x300 + K, 0x408 + K, 0x301, 0xB0)
onto(K, 0, -20); hold(2)
read("shot_after", 0x300 + K, 0x301, 0xB0)
ops.append(("snap", "shot"))
hold(30)
read("shot_later", 0x301, 0xB0)


def replay(ops, snaps):
    r = Run(fresh_save=True)
    r.start_stage("pharaoh")
    for op in ops:
        if op[0] == "hold": r.hold(op[1], *op[2])
        elif op[0] == "write": r.write(op[1], op[2])
        elif op[0] == "read": r.read(op[1], *op[2])
        elif op[0] == "until": r.until(op[1], op[2], 20, "frame counter sync")
        else: r.snap(op[1])
    res = r.go()
    if res.timeout or res.code:
        sys.exit(f"FAIL: Mesen run ended early ({res.timeout or res.code})")
    res.save_grid(snaps, cols=4)
    return res.reads


m2, cyn2 = replay(ops, "build/shots/verify_misery_weapon_shot.png"), cyn
m, cyn = replay(ops1, "build/shots/verify_misery_weapon.png"), cyn1
fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok: fails.append(name)


# the shield's hits on the held enemy land a frame apart in the two emulators (the
# hit-flash phase); Mesen decides, so those readings are left out of the cross-check
diff = [k for k in cyn if cyn[k] != m.get(k) and not k.startswith("big")]
for k in diff[:12]: print("  ", k, "cynes", cyn[k], "mesen", m.get(k))
check("cynes/Mesen agree", not diff, f"{len(cyn)} readings" + (f", differ: {diff[:4]}" if diff else ""))
check("weapon selected", m["weapon"] == [4], f"$A0 {m['weapon']}")
t, anim, en = m["shield"]
check("ring shield", t == 0x0F and anim == 0x01 and en & 0x7F == 26, f"type ${t:02X} anim ${anim:02X} energy {en & 0x7F}/28")
check("small enemy hurt, not deleted", m["small_before"][1] == 4 and m["small_after"][0] == m["small_before"][0]
      and m["small_after"][1] == 0x0F,
      f"HP {m['small_before'][1]}, type ${m['small_before'][0]:02X} -> ${m['small_after'][0]:02X}, shield ${m['small_after'][1]:02X}")
seq = [m[f"big{i}"][0] for i in range(24)]
drops = [(i, a - b) for i, (a, b) in enumerate(zip([10] + seq, seq)) if b < a]
gaps = [b[0] - a[0] for a, b in zip(drops, drops[1:])]
check("big enemy: 2 a hit, spaced by its hit flash", 2 <= len(drops) <= 4 and all(d == 2 for _, d in drops)
      and all(g_ >= 7 for g_ in gaps), f"HP over 24 frames {seq}")
pr = [m[f"press{k}"] for k in range(6)]
ok = all(pr[k][0] == 0x0F and pr[k][1] == 0x0C + k and 0x0E in pr[k][2:] for k in range(5)) and pr[5][0] == 0x0E
check("six bats, a ring each", ok, " ".join(f"[{v[0]:02X} {v[1]:02X} {v[2]:02X} {v[3]:02X}]" for v in pr))
bat = [m[f"bat{i}"] for i in range(12)]
hit = next((i for i, v in enumerate(bat) if v[0] < 10), None)
check("bat hit: 3 damage, burst", hit is not None and bat[hit][0] == 7 and bat[hit][1] == 0 and bat[hit][2] == 0x0E,
      f"first hit frame {hit}: {bat[hit] if hit is not None else bat[-1]}")
check("burst ends", m["burst_end"] == [0], f"slot 4 type {m['burst_end']}")
diff = [k for k in cyn2 if cyn2[k] != m2.get(k)]
for k in diff[:4]: print("  ", k, "cynes", cyn2[k], "mesen", m2.get(k))
check("enemy shot: cynes/Mesen agree", not diff, f"{len(cyn2)} readings" + (f", differ: {diff}" if diff else ""))
b, a, l = m2["shot_before"], m2["shot_after"], m2["shot_later"]
check("shield destroys an enemy shot", b[0] == 0x34 and b[2] == 0x0F and a[0] != 0x34 and a[1] == 0x0F,
      f"slot {K}: type ${b[0]:02X} (flags ${b[1]:02X}) -> ${a[0]:02X}; shield ${a[1]:02X}")
check("no damage, shield stays", a[2] == b[3] and l == [0x0F, b[3]], f"HP {b[3]} -> {a[2]} -> {l[1]}, shield ${l[0]:02X}")
print("screenshots: build/shots/verify_misery_weapon.png, build/shots/verify_misery_weapon_shot.png")
sys.exit(1 if fails else 0)
