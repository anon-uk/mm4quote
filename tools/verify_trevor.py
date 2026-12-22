"""Mesen: Trevor Belmont's fight (stage 6, hack/trevor.asm). Claude, 2026-12-19, after the
review of 6804a90 (Trevor wrote his facing into $0390, the Y screen: MM4 deleted him as
soon as Mega Man passed him, with the boss bar still full).
Fixture: goto_boss('dive') (checkpoint 2, walk into the arena, bar full); Mega Man's HP is
held full ($B0 written every step) so the run is about Trevor, not survival.
1. fight: 900 frames of Mega Man walking back and forth, firing the buster, moved to the
   right wall at sample 30 and the left at 60 (Trevor keeps his distance and leaps away).
   Trevor (type TR_TYPE) stays in his slot with Y screen 0, faces Mega Man ($0528 bit 6)
   while walking, and loses HP to the buster.
2. defeat: Trevor's HP held at 1 under buster shots: the clear sets $A9 bit 6 and gives
   Vampire Killer ($B7 = $9C).
3. retry: after Trevor's whip expires, his body contact takes Mega Man's last HP.
   A death particle reuses the whip's slot, then Mega Man respawns at checkpoint 2.
    python3 -I tools/verify_trevor.py
"""
import re, sys
sys.path.insert(0, "tools")
from mesen import Run

TR = int(re.search(r"define TR_TYPE\s+\$([0-9A-Fa-f]+)", open("hack/trevor.asm").read())[1], 16)
SLOT = 23
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {info}" if info else ""))
    if not ok: fails.append(name)

# 1. fight
r = Run(fresh_save=True).goto_boss("dive")
N = 90
for i in range(N):
    way = "left" if (i // 15) % 2 == 0 else "right"
    if i in (30, 60):                  # his AI keeps its distance (Trevor_Decide): put Mega
        r.write(0x330, 0xD8 if i == 30 else 0x28)   # Man at a wall, so sides change
    r.hold(4, way, "b").hold(6, way).write(0xB0, 0x9C)
    r.read(f"f{i}", 0x300 + SLOT, 0x390 + SLOT, 0x528 + SLOT, 0x330 + SLOT, 0x330, 0x480 + SLOT, 0xBF)
    if i % 15 == 0: r.snap(f"f{i}")
z = r.go(timeout=400)
if z.timeout: sys.exit(f"timed out: {z.timeout}")
f = [z.reads.get(f"f{i}") for i in range(N)]
check("Trevor stays in the fight (type, Y screen 0) through every pass",
      all(x and x[0] == TR and x[1] == 0 for x in f),
      sorted({(x[0], x[1]) for x in f if x}))
crossings = sum(1 for a, b in zip(f, f[1:]) if a and b and (a[3] - a[4]) * (b[3] - b[4]) < 0)
check("Mega Man passes him (side changes)", crossings >= 2, crossings)
walk = [x for x in f if x and x[5] == 0 and abs(x[3] - x[4]) > 24]
facing = [((x[2] & 0x40) != 0) == (x[4] > x[3]) for x in walk]
check("faces Mega Man while walking ($0528 bit 6)", walk and sum(facing) >= 0.8 * len(facing),
      f"{sum(facing)}/{len(facing)}")
hp = [x[6] & 0x1F for x in f if x]
check("the buster hurts him", hp and min(hp) < hp[0], f"bar {hp[0]} -> {min(hp) if hp else None}")
z.save_grid("build/shots/verify_trevor_fight.png", cols=6)

# 2. defeat
r = Run(fresh_save=True).goto_boss("dive")
r.write(0x450 + SLOT, 1)
for i in range(40):
    r.hold(2, "b").wait(8).write(0xB0, 0x9C).write(0x450 + SLOT, 1)
r.read("hit", 0x300 + SLOT, 0x450 + SLOT, 0xA9, 0xB7)
for k in range(6):                     # the weapon get comes ~1000 frames after the kill
    r.wait(500).read(f"e{k}", 0xA9, 0xB7, 0x22).snap(f"e{k}")
r.read("end", 0xA9, 0xB7, 0x22)
z = r.go(timeout=400)
if z.timeout: sys.exit(f"timed out: {z.timeout}")
end = z.reads.get("end")
check("defeat: Dive Man's beaten bit ($A9 bit 6) set", end and end[0] & 0x40, (z.reads.get("hit"), end))
check("defeat: Vampire Killer owned ($B7 = $9C)", end and end[1] == 0x9C, end)
z.save_grid("build/shots/verify_trevor_defeat.png", cols=3)

# 3. Make Trevor release his whip out of range, then let his body contact kill
# Mega Man. The actual MM4 death routine allocates the first particle in the
# just-freed whip slot, so an uncleared AI pointer makes the retry hang.
ATTACK_SLOT = 22
r = Run(fresh_save=True, zero_ram=True).goto_boss("dive").wait(5)
r.write(0x330, 0x28).write(0x330 + SLOT, 0xC0).write(0x528 + SLOT, 0x90)
r.write(0x480 + SLOT, 1).write(0x468 + SLOT, 1)
r.until(0x300 + ATTACK_SLOT, 0x69, 60, "Trevor spawns his whip")
r.until(0x300 + ATTACK_SLOT, 0, 60, "whip expires").read("expired", 0x5A0 + ATTACK_SLOT)
r.write(0xB0, 0x81).write(0x3C, 0)
r.write(0x330, 0x98).write(0x330 + SLOT, 0x98).write(0x378 + SLOT, 0xB0)
r.write(0x480 + SLOT, 0).write(0x468 + SLOT, 90)
r.until(0x30, 7, 120, "Trevor kills Mega Man").read("particle", 0x300 + ATTACK_SLOT)
r.until(0x30, 10, 800, "checkpoint teleport starts")
r.until(0x30, 0, 500, "Mega Man lands at checkpoint 2")
r.read("retry", 0x22, 0x1F, 0xA1, 0xB0, 0x2B, 0x330)
r.hold(12, "right").read("moving", 0x330)
z = r.go(timeout=150)
retry, moving = z.reads.get("retry", []), z.reads.get("moving", [])
check("expired whip clears its AI pointer", z.reads.get("expired") == [0], z.reads.get("expired"))
check("death particle reuses the whip's slot", z.reads.get("particle") == [0x2E], z.reads.get("particle"))
check("Mega Man respawns and can move after the fatal hit",
      z.code == 0 and len(retry) == 6 and retry[:4] == [6, 2, 1, 0x9C] and
      retry[4] & 15 == 9 and moving and moving[0] > retry[5], z.timeout or (retry, moving))

print("all passed" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
