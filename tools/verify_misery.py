"""Mesen checks of Misery (hack/misery.asm, docs/BOSSES.md) in Toad Man's arena.
  cycle: the native intro, then hover -> charge -> aimed orb burst -> teleport, repeated;
         she stays in the arena, orbs spawn in bursts of 5 and fly toward Quote.
         Fixture: Quote's HP is held (it measures the cycle, not survival).
  clear: real Polar Star shots defeat her through MM4's own pipeline and the reward
         (Toad's slot: missile pack + capsule) is granted. Fixture: her HP is set to 1
         and Quote is kept under her (x copied each frame), shooting up.
    python3 -I tools/verify_misery.py [cycle] [clear]
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import mesen
from mesen import Run

fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True)
    fails += not ok

BOSS = 23
mesen.LUA_HEAD = mesen.LUA_HEAD.replace('elseif s[1] == "write" then', r'''
    elseif s[1] == "underBoss" then
      emu.write(0x330, rd(0x330+23), emu.memType.nesDebug)
      i = i + 1
    elseif s[1] == "write" then''')

def cycle():
    r = Run().goto_boss("toad")
    n = 1500
    for f in range(n):
        r.write(0xB0, 0x9C).wait(1)
        if f % 2 == 0:
            r.read(f"f{f}", 0x300 + BOSS, 0x480 + BOSS, 0x330 + BOSS, 0x378 + BOSS,
                   *[0x300 + k for k in range(1, 23)])
        if f in (300, 330, 420, 600): r.snap(f"misery{f}")
    res = r.go()
    check("cycle script completed", res.code == 0 and not res.timeout, res.timeout)
    rows = [res.reads.get(f"f{f}", []) for f in range(0, n, 2)]
    rows = [v for v in rows if len(v) == 26]
    check("Misery (type $8D) stays alive", rows and all(v[0] == 0x8D for v in rows))
    states = {v[1] for v in rows}
    check("hover, charge, burst and teleport states all run", set(range(7)) <= states, sorted(states))
    check("she stays inside the arena", all(16 <= v[2] <= 240 and 40 <= v[3] <= 200 for v in rows),
          (min(v[2] for v in rows), max(v[2] for v in rows), min(v[3] for v in rows), max(v[3] for v in rows)))
    orbs = max(sum(1 for t in v[4:] if t == 0x8B) for v in rows)
    sparks = max(sum(1 for t in v[4:] if t == 0x8C) for v in rows)
    check("bursts of 5 aimed orbs", orbs == 5, orbs)
    check("teleport sparkles", sparks >= 2, sparks)
    res.save_grid("build/shots/misery_cycle.png", cols=2)

def clear():
    r = Run().goto_boss("toad").wait(30)
    r.write(0x450 + BOSS, 1)
    for f in range(900):
        r.write(0xB0, 0x9C)
        r.steps.append('{"underBoss"}')
        r.hold(1, "up", "b") if f % 10 < 2 else r.hold(1, "up")
    r.until(0xA9, 0x73, limit=2400, what="Misery clear").wait(520)
    r.read("reward", 0xA9, 0x6072, 0x6075).snap("misery-reward")
    res = r.go()
    check("clear script completed", res.code == 0 and not res.timeout, res.timeout)
    check("Misery's clear grants Toad's slot rewards (capsule +4, missiles 15)",
          res.reads.get("reward") == [0x73, 4, 15], res.reads.get("reward"))
    res.save_grid("build/shots/misery_clear.png", cols=1)

CASES = {"cycle": cycle, "clear": clear}
for name in (sys.argv[1:] or CASES):
    CASES[name]()
print("all passed" if not fails else f"{fails} FAILED", flush=True)
sys.exit(bool(fails))
