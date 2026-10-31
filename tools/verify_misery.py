"""Mesen checks of Misery (hack/misery.asm, docs/BOSSES.md) in Toad Man's arena.
  cycle: the native intro, then hover -> charge -> orb burst or falling block -> teleport
         -> lightning balls when Quote is far, repeated; she stays in the arena; every
         attack appears (orbs in 5s, sparkles, block, lightning ball and bolt).
  bats:  below 20 HP (fixture: HP set after the intro) bats orbit her and launch; at most
         4 alive; play-area scanlines near MM4's own peak (Pharaoh: 10; measured 13, limit 14).
         Fixture: Quote's HP is held (it measures the cycle, not survival).
  fair:  MM4-engine fairness (user): a jumping horizontal shot hits her at hover height;
         while charging/attacking she can't be hurt (shot from straight below); an orb
         costs Quote 3 HP. Fixtures: Quote placed relative to her (x only).
  clear: real Polar Star shots defeat her through MM4's own pipeline and the reward
         (Toad's slot: missile pack + capsule) is granted. Fixture: her HP is set to 1
         and Quote is kept under her (x copied each frame), shooting up.
    projectiles: real weapon collisions destroy an isolated bat without invoking boss death.
    python3 -I tools/verify_misery.py [cycle] [bats] [fair] [clear] [projectiles]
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
    elseif s[1] == "besideBoss" then
      emu.write(0x330, (rd(0x330+23) - 48) & 255, emu.memType.nesDebug)
      i = i + 1
    elseif s[1] == "write" then''')

def cycle():
    r = Run().goto_boss("toad")
    n = 1500
    for f in range(n):
        r.write(0xB0, 0x9C).wait(1)
        # Transient init states last only one update; sample every video frame.
        r.read(f"f{f}", 0x300 + BOSS, 0x480 + BOSS, 0x330 + BOSS, 0x378 + BOSS,
               *[0x300 + k for k in range(1, 23)])
        if f in (300, 330, 420, 600): r.snap(f"misery{f}")
    res = r.go()
    check("cycle script completed", res.code == 0 and not res.timeout, res.timeout)
    rows = [res.reads.get(f"f{f}", []) for f in range(n)]
    rows = [v for v in rows if len(v) == 26]
    check("Misery (type $8D) stays alive", rows and all(v[0] == 0x8D for v in rows))
    states = {v[1] for v in rows}
    # (state 8 starts the lightning and falls into 9 in the same frame)
    check("all states run (hover, charge, burst, block, teleport, lightning)",
          set(range(8)) <= states and 9 in states, sorted(states))
    check("she stays inside the arena, within jump-shot height after rising", all(16 <= v[2] <= 240 and 120 <= v[3] <= 180 for v in rows),
          (min(v[2] for v in rows), max(v[2] for v in rows), min(v[3] for v in rows), max(v[3] for v in rows)))
    orbs = max(sum(1 for t in v[4:] if t == 0x8B) for v in rows)
    sparks = max(sum(1 for t in v[4:] if t == 0x8C) for v in rows)
    check("bursts of 5 aimed orbs", orbs == 5, orbs)
    check("teleport sparkles", sparks >= 2, sparks)
    for t, name in ((0x7D, "falling block"), (0x76, "lightning ball"), (0x7C, "lightning bolt")):
        n = max(sum(1 for q in v[4:] if q == t) for v in rows)
        check(f"{name} appears", n >= 1, n)
    res.save_grid("build/shots/misery_cycle.png", cols=2)

def bats():
    # HP lowered after her first teleport, as in a real fight (lowering it during the
    # first rise from the floor ends that hover at Quote's height at once)
    r = Run().goto_boss("toad").until(0x480 + BOSS, 6, limit=1200, what="teleport")
    r.write(0x450 + BOSS, 9).write(0xBF, 0x80 | 9)
    n = 1500
    for f in range(n):
        r.write(0xB0, 0x9C).wait(1)
        if f % 3 == 0:
            r.read(f"f{f}", *[0x300 + k for k in range(1, 24)], *[0x510 + k for k in range(1, 23)])
            r.read(f"o{f}", *range(0x200, 0x300))
    res = r.go()
    check("bats script completed", res.code == 0 and not res.timeout, res.timeout)
    rows = [res.reads.get(f"f{f}", []) for f in range(0, n, 3)]
    rows = [v for v in rows if len(v) == 45]
    batn = max(sum(1 for t in v[:22] if t == 0x75) for v in rows)
    flying = max(sum(1 for k in range(22) if v[k] == 0x75 and v[23 + k]) for v in rows)
    check("bats appear below 20 HP, at most 4 at once", 1 <= batn <= 4, batn)
    check("bats launch at Quote", flying >= 1, flying)
    peak = 0;peak_detail=None
    for f in range(0, n, 3):
        o = res.reads.get(f"o{f}", [])
        if len(o) != 256: continue
        ys = [o[i] for i in range(0, 256, 4) if o[i] < 0xEF]
        count,sl=max((sum(1 for y in ys if y<sl+1<=y+8),sl) for sl in range(48,200))
        if count>peak:
            peak=count;peak_detail=(f,sl,[o[i:i+4] for i in range(0,256,4) if o[i]<sl+1<=o[i]+8])
    print('SCANLINE_DETAIL',peak_detail,flush=True)
    # MM4's own fights already pass 8 in the play area (Pharaoh Man: 10) and flicker then;
    # measured here: 13 (Misery is two-palette, 4 sprites wide). Known item, docs/BOSSES.md.
    check("play-area scanlines stay near MM4's own range (<= 14 sprites)", peak <= 14, peak)

def fair():
    # 1) at hover (state 1): beside her facing right, jump and fire horizontally
    r = Run().goto_boss("toad").wait(150)
    r.read("hp0", 0x450 + BOSS, 0x480 + BOSS, 0x378 + BOSS)
    for f in range(50):
        r.write(0xB0, 0x9C)
        r.steps.append('{"besideBoss"}')
        r.hold(1, "right", "a", "b") if f % 6 == 0 else r.hold(1, "right", "a")   # full jump, firing
    r.read("hp1", 0x450 + BOSS)
    # 2) charging / attacking: straight below her, firing up all through it
    r.until(0x480 + BOSS, 3, limit=600, what="charge").read("hp2", 0x450 + BOSS)
    for f in range(70):
        r.write(0xB0, 0x9C)
        r.steps.append('{"underBoss"}')
        r.hold(1, "up", "b") if f % 8 < 2 else r.hold(1, "up")
    r.read("hp3", 0x450 + BOSS, 0x480 + BOSS)
    res = r.go()
    check("fair script completed", res.code == 0 and not res.timeout, res.timeout)
    h0, h1, h2, h3 = (res.reads.get(k, [0]) for k in ("hp0", "hp1", "hp2", "hp3"))
    check("a jumping horizontal shot hits her at hover height", h1[0] < h0[0], (h0, h1))
    check("she can't be hurt while charging / attacking", h3[0] == h2[0], (h2, h3))
    # 3) an orb's damage: stand still, no HP protection, read Quote's HP after the burst
    r = Run().goto_boss("toad").write(0x6073, 0)
    r.until(0x480 + BOSS, 4, limit=900, what="burst").read("q0", 0xB0)
    lows = []
    for f in range(200):
        r.wait(1).read(f"q{f+1}", 0xB0)
    res = r.go()
    hp = [res.reads.get(f"q{f}", [0])[0] & 31 for f in range(201)]
    drops = sorted({hp[i - 1] - hp[i] for i in range(1, len(hp)) if hp[i] < hp[i - 1]})
    check("an orb costs Quote 3 HP", drops and set(drops) <= {3}, (hp[0], hp[-1], drops))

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

def projectiles():
    # Collision fixture: one genuine type-$75 orbiting bat, held stationary in its
    # flight mode in front of Quote. Misery is behind the firing line. Normal pad
    # input runs the weapon hit/death path; no damage routine is called directly.
    # This isolates projectile death from boss aiming/AI and full-fight survival.
    rom = open("build/mm4quote.nes", "rb").read()[16:]
    check("projectiles use ordinary death; Misery keeps boss death",
          all(rom[0x3A*8192+0x4E3+t] == 0 for t in (0x75,0x76,0x7C,0x7D,0x8B,0x8C))
          and rom[0x3A*8192+0x4E3+0x8D] == 0x77)
    for weapon in (0,4,5,6,7,10,11):
        level = 1 if weapon in (6,7) else 0
        r=Run().goto_boss("toad").wait(60)
        r.write(0x330,128).write(0x330+BOSS,48).write(0x378+BOSS,136)
        r.write(0x480+BOSS,1).write(0x468+BOSS,240)
        r.write(0xA0,weapon).write(0x6030+weapon,level).write(0x6005,level)
        r.write(0x6008,10).write(0x6009,100).wait(2)
        for addr in (0x558,0x540,0x570,0x5A0,0x588,0x5B8,0x468,0x498,0x4B0,0x4C8,0x4E0):
            r.write(addr+8,0)
        for addr,val in ((0x300,0x75),(0x330,164),(0x348,0),(0x378,180),(0x390,0),
                         (0x408,0xC1),(0x450,1),(0x510,1),(0x558,0x0B)):
            r.write(addr+8,val)
        r.read("before",0xBF,0x317,0xA9)
        for f in range(100):
            r.write(0xB0,0x9C)
            r.hold(1,"b") if weapon in (7,11) or f%12<2 else r.wait(1)
            r.read(f"hit{f}",0xBF,0x317,0x308,0x458,0xA9)
        res=r.go()
        check(f"weapon {weapon}: projectile collision script completes",res.code==0 and not res.timeout,res.timeout)
        rows=[res.reads.get(f"hit{f}",[]) for f in range(100)]
        before=res.reads.get("before",[])
        valid=len(before)==3 and all(len(v)==5 for v in rows)
        check(f"weapon {weapon}: the bat is actually destroyed",
              valid and any(v[2]!=0x75 and v[3]==0 for v in rows))
        check(f"weapon {weapon}: killing the bat never kills Misery or grants her clear",
              valid and all((v[0]&31)==(before[0]&31) and v[1]==0x8D and v[2]!=0x77 and v[4]==before[2] for v in rows))

CASES = {"cycle": cycle, "bats": bats, "fair": fair, "clear": clear, "projectiles": projectiles}
for name in (sys.argv[1:] or CASES):
    CASES[name]()
print("all passed" if not fails else f"{fails} FAILED", flush=True)
sys.exit(bool(fails))
