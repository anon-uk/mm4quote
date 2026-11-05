# Mesen verification of Phase 8 damage (no weaknesses): at each of the 8 bosses, fire
# and record how much the boss's HP drops per hit. Quote's HP and the weapon's level
# are re-applied every frame (getting hurt would otherwise drain EXP and drop the level).
#   python3 -I tools/verify_damage.py [stage ...]          (~8 min for all 8)
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run
from emu import KEPT

CS = {0: (1, 2, 4), 4: (4, 6, 8), 5: (2, 3, 3)}  # Polar Star, Snake, Fireball
CASES = [(0, 2), (4, 2), (5, 0)]                    # (weapon, level) on every boss
EXTRA = [(0, 0), (0, 1), (5, 2)]                    # ... and on the first boss only
FRAMES = 1500                               # bosses can dodge for a while
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def drops(stage, weapon, lv):
    r = Run().goto_boss(stage).write(0xA0, weapon)
    for f in range(FRAMES):
        r.write(0xB0, 0x9C).write(0x6005, lv).write(0x6030 + weapon, lv).boss_pin(stage)
        r.hold(1, "b") if f % 12 < 2 else r.wait(1)
        r.read(f"h{f}", 0xBF)
    res = r.go()
    if res.timeout:
        return None, res.timeout
    hp = [res.reads[f"h{f}"][0] & 0x1F for f in range(FRAMES)]
    return [a - b for a, b in zip(hp, hp[1:]) if b < a][:3], None

stages = sys.argv[1:] or list(KEPT)   # four bosses (the cut ones count as beaten)
for i, s in enumerate(stages):
    for w, lv in CASES + (EXTRA if i == 0 else []):
        d, err = drops(s, w, lv)
        want = CS[w][lv]
        if s == "skull":
            # Doc Robot's armour (hack/docrobot.asm Doc_HealGuard): each hit does half, rounded
            # down or up by the carried half point (exact order depends on multi-hit contacts)
            ok = bool(d) and all(x in (want // 2, (want + 1) // 2) for x in d[:-1]) and d[-1] <= (want + 1) // 2
            check(f"{s}: weapon {w} Lv{lv + 1} hits for half of {want} (Doc Robot's armour)", ok, err or d)
            continue
        # the last hit can be cut short by the boss running out of HP
        ok = bool(d) and all(x == want for x in d[:-1]) and d[-1] <= want
        check(f"{s}: weapon {w} Lv{lv + 1} hits for {want}", ok, err or d)

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
