"""Reference traces of MM4's own eight Robot Masters (vanilla ROM, Mesen), for Doc Robot's
native patterns (docs/DOCROBOT_NATIVE_AI_PLAN.md). Fixture: Mega Man's HP is held; he stays
at the arena's entry, firing every 24 frames and jumping every 96 (reactive bosses respond
to shots and jumps); nothing else is touched. Per frame: the boss slot's type,
AI pointer ($0588/$05A0), animation ($0558) and frame ($0540/$0570... as read), position and
facing; every live object's type/anim/x/y. Plus the sprite CHR and OAM at a few frames.
Writes build/bosstraces/<name>.json.
    python3 -I tools/trace_bosses.py [name ...]
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import mesen
from emu import STAGES

FRAMES = 1500
BOSS = 23
NAMES = ("bright", "toad", "drill", "pharaoh", "ring", "dust", "dive", "skull")
CUT_STAGE = {"bright": 0, "ring": 4, "dust": 5, "dive": 6}

def trace(name):
    r = mesen.Run("build/vanilla.nes")
    r.start_stage(name, checkpoint=2, stage=None)
    r.steps.append(f'{{"boss",{mesen.BOSS_WALK_LIMIT},"{name}: boss",28}}')
    slots = range(1, 24)
    for f in range(FRAMES):
        r.write(0xB0, 0x9C)
        btn = (["b"] if f % 24 < 2 else []) + (["a"] if f % 96 < 18 else [])
        r.hold(1, *btn) if btn else r.wait(1)
        r.read(f"b{f}", 0x300 + BOSS, 0x588 + BOSS, 0x5A0 + BOSS, 0x558 + BOSS, 0x540 + BOSS,
               0x330 + BOSS, 0x348 + BOSS, 0x378 + BOSS, 0x420 + BOSS, 0x408 + BOSS, 0xBF, 0x330, 0x378,
               # 13..: per-object fields $0468-$0510, timer $0570, flags $0528, speeds $0390-$03F0
               *[a + BOSS for a in range(0x468, 0x511, 0x18)], 0x570 + BOSS, 0x528 + BOSS,
               *[a + BOSS for a in range(0x390, 0x3F1, 0x18)], 0x360 + BOSS, 0x318 + BOSS)
        if f % 2 == 0:
            r.read(f"o{f}", *[0x300 + s for s in slots], *[0x558 + s for s in slots],
                   *[0x330 + s for s in slots], *[0x378 + s for s in slots])
        if f in (100, 400, 800, 1200):
            r.chr(f"chr{f}", 0x1000, 0x1FFF)
            r.read(f"oam{f}", *range(0x200, 0x300))
            r.snap(f"s{f}")
    res = r.go(timeout=900)
    out = dict(name=name, timeout=res.timeout, code=res.code, boss=[], objects={}, chr={}, oam={})
    for f in range(FRAMES):
        out["boss"].append(res.reads.get(f"b{f}"))
        if f % 2 == 0: out["objects"][f] = res.reads.get(f"o{f}")
    for f in (100, 400, 800, 1200):
        if f"chr{f}" in res.chr: out["chr"][f] = res.chr[f"chr{f}"].hex()
        out["oam"][f] = res.reads.get(f"oam{f}")
    os.makedirs("build/bosstraces", exist_ok=True)
    json.dump(out, open(f"build/bosstraces/{name}.json", "w"))
    res.save_grid(f"build/bosstraces/{name}.png", cols=4)
    types = sorted({t for v in out["objects"].values() if v for t in v[:22] if t})
    print(name, "timeout", res.timeout, "object types", [hex(t) for t in types], flush=True)

for n in (sys.argv[1:] or NAMES):
    trace(n)
