# End-to-end checks on the emulator (tools/emu.py): boot both ROMs into a stage and
# drive Mega Man with the pad. Screenshots go to build/shots/test_game*.png.
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from emu import Game, STAGES

fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

# vanilla MM4 must still play (also catches emulator problems, not just hack ones)
v = Game("build/vanilla.nes").start_stage("bright")
check("vanilla: Mega Man lands in Bright Man's stage", v.hp() == 28, f"HP {v.hp()}")
v.snap("vanilla")

for s in STAGES:
    try:
        ok = Game().start_stage(s).hp() == 28
    except RuntimeError:
        ok = False
    check(f"{s} stage: Mega Man beams in and lands", ok)

g = Game().start_stage("bright")      # flat floor, no enemies at the start
g.snap("landed")
check("Mega Man lands with full HP", g.hp() == 28, f"HP {g.hp()}")

g.hold(3, "b")
check("B fires a buster shot", g.shots_alive() >= 1, f"{g.shots_alive()} shots")
g.snap("fire")
g.wait(30)

steps, x = [], g.x()
for _ in range(30):
    g.hold(1, "right")
    steps.append(g.x() - x); x = g.x()
check("Mega Man walks at MM4's speed (about 1.375 px/frame)", 30 <= sum(steps) <= 44, f"{sum(steps)} px in 30 frames")
g.snap("walk")

y0 = g.y()
g.hold(12, "a")
check("jump rises", g.y() < y0, f"y {y0} -> {g.y()}")
g.snap("jump")

print("screenshots:", g.save_grid("build/shots/test_game.png"), v.save_grid("build/shots/test_game_vanilla.png"))
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
