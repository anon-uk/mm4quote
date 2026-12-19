"""Mesen: Trevor Belmont's boss AI is a spacing duel, not pursuit (Claude, 2026-12-19; user:
"trevor's ai needs to be fixed, he just keeps pursuing the player"). hack/trevor.asm
Trevor_Decide. Fixture: goto_boss('dive'), Mega Man's HP held full.
A. Mega Man stands still 900 frames (Trevor phase 1, HP held 31); B. Mega Man walks
back and forth through the arena 900 frames (phase 2, HP held 10); C. both pinned 96 px
apart 1200 frames (mid range, where he picks holy water; it counts once it burns too).
Checks over A and B (sub-weapons over all three):
1. he uses every move: whip (states 1-2), sub-weapon throw (3), jump (4), short walk (5),
   and all three sub-weapons (axe, cross, holy water: sub-object kinds 1-3);
2. he stands guard between moves (state 0 for at least 20% of the time);
3. no pursuit: while Mega Man stands still he is within 24 px of him under 15% of the time;
4. he backs off: walks away from Mega Man or leaps back at least once when crowded.
    python3 -I tools/verify_trevor_ai.py
"""
import re, sys
sys.path.insert(0, "tools")
from mesen import Run

SRC = open("hack/trevor.asm").read()
TR = int(re.search(r"define TR_TYPE\s+\$([0-9A-Fa-f]+)", SRC)[1], 16)
SUB = int(re.search(r"define TR_SUB_TYPE\s+\$([0-9A-Fa-f]+)", SRC)[1], 16)
SLOT = 23
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {info}" if info else ""))
    if not ok: fails.append(name)

r = Run(fresh_save=True).goto_boss("dive")
N1, N2, N3 = 450, 450, 600                  # samples, every 2 frames
for i in range(N1):
    r.wait(2).write(0xB0, 0x9C).write(0x450 + SLOT, 31)
    r.read(f"a{i}", 0x480 + SLOT, 0x330 + SLOT, 0x330, 0x3C0 + SLOT, *[0x300 + s for s in range(8, 23)], *[0x480 + s for s in range(8, 23)])
for i in range(N2):                         # crowd him: walk toward him while far, else stand
    r.write(0xB0, 0x9C).write(0x450 + SLOT, 10)          # phase 2 (HP < 16)
    r.hold(2, "right" if (i // 25) % 2 == 0 else "left")
    r.read(f"b{i}", 0x480 + SLOT, 0x330 + SLOT, 0x330, 0x3C0 + SLOT, *[0x300 + s for s in range(8, 23)], *[0x480 + s for s in range(8, 23)])
    if i % 75 == 0: r.snap(f"b{i}")
for i in range(N3):                         # mid range (64-120 px), where he picks holy water
    r.write(0xB0, 0x9C).write(0x450 + SLOT, 31).write(0x330, 0x60).write(0x330 + SLOT, 0xC0)
    r.wait(2)
    r.read(f"c{i}", 0x480 + SLOT, 0x330 + SLOT, 0x330, 0x3C0 + SLOT, *[0x300 + s for s in range(8, 23)], *[0x480 + s for s in range(8, 23)])
z = r.go(timeout=600)
if z.timeout: sys.exit(f"timed out: {z.timeout}")
A = [z.reads.get(f"a{i}") for i in range(N1)]
B = [z.reads.get(f"b{i}") for i in range(N2)]
C = [z.reads.get(f"c{i}") for i in range(N3)]
rows = [x for x in A + B if x]
states = [x[0] for x in rows]
subs = set()
for x in rows:
    types, kinds = x[4:19], x[19:34]
    subs |= {k for t, k in zip(types, kinds) if t == SUB}
for x in C:                                 # holy water burns as kind 4 once it lands
    if x: subs |= {min(k, 3) for t, k in zip(x[4:19], x[19:34]) if t == SUB}
seen = {s: states.count(s) for s in sorted(set(states))}
check("uses whip / throw / jump / walk (states 1, 3, 4, 5)", all(s in seen for s in (1, 3, 4, 5)), seen)
check("throws axe, cross and holy water (sub kinds 1-3)", {1, 2, 3} <= subs, sorted(subs))
check("stands guard between moves (state 0 >= 20%)", seen.get(0, 0) >= 0.2 * len(states), f"{seen.get(0, 0)}/{len(states)}")
still = [abs(x[1] - x[2]) for x in A if x]
close = sum(1 for d in still if d < 24)
check("no pursuit: within 24 px of a still Mega Man < 15% of the time", close < 0.15 * len(still), f"{close}/{len(still)}")
away = 0
for x in rows:
    if x[0] in (4, 5):
        v = x[3] if x[3] < 128 else x[3] - 256          # speed high byte
        toward = (x[2] > x[1]) == (v >= 0)
        if v != 0 and not toward and abs(x[1] - x[2]) < 64: away += 1
check("backs off when crowded (walks or leaps away)", away > 0, away)
z.save_grid("build/shots/verify_trevor_ai.png", cols=4)
print("FAIL" if fails else "PASS", f"({len(fails)} failed)" if fails else "")
sys.exit(1 if fails else 0)
