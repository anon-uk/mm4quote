# Mesen verification of the Missile Launcher (weapon 6, hack/missile.asm), equipped with
# Down+A: tiles and colour per level, ammo, the forward flight's speed-up, the Lv3 volley,
# explosions with smoke that hurt a boss, and the menu's ammo count. Cave Story's exact
# numbers (speeds, lifetimes, explosion frames, smoke counts, pickups) are in
# tools/test_weapons.py (CPU-level).
#   python3 -I tools/verify_missile.py          (~2 min)
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
ROM = open("build/mm4quote.nes", "rb").read()[16:]
PAGE = {k: ROM[0x48 * 0x2000 + 0x100 * k: 0x48 * 0x2000 + 0x100 * (k + 1)] for k in (3, 4)}   # missile1, missile2
AMMO, LV6 = 0x6008, 0x6036
MISSILE, BOOM, SMOKE = range(0x59, 0x61), (0x68, 0x69), range(0x64, 0x6A)
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def switch3(r):                                   # Down+A x3: Polar Star -> Snake -> Fireball -> Missile
    for _ in range(3):
        r.hold(4, "down").hold(2, "down", "a").hold(2, "down").wait(20)
    return r

def track(r, frames, label="t"):
    for f in range(frames):
        r.wait(1).read(f"{label}{f}", *[a + s for s in range(1, 5) for a in (0x300, 0x558, 0x318, 0x330, 0x348, 0x378)])
    return r

def slots(row):
    return [dict(zip(("type", "anim", "sub", "x", "xh", "y"), row[6 * k: 6 * k + 6])) for k in range(4)]

for lv in (0, 1, 2):
    r = switch3(Run().start_stage("bright").write(LV6, lv).wait(10))
    r.read("eq", 0xA0, 0x613, AMMO).chr("page", 0x1900, 0x19FF)
    r.hold(1, "b")
    track(r, 30)
    r.snap(f"lv{lv + 1}")
    res = r.go()
    eq = res.reads["eq"]
    check(f"Lv{lv + 1}: Down+A x3 equips the Missile Launcher, full ammo", eq[0] == 6 and eq[2] == 10, eq)
    check(f"Lv{lv + 1}: its tile page", res.chr["page"] == PAGE[4 if lv == 1 else 3])
    check(f"Lv{lv + 1}: colour", eq[1] == (0x2A, 0x11, 0x11)[lv], hex(eq[1]))
    rows = [slots(res.reads[f"t{f}"]) for f in range(30)]
    live = [k for k in range(4) if rows[0][k]["type"] == 2 and rows[0][k]["anim"] in MISSILE]
    check(f"Lv{lv + 1}: B fires {3 if lv == 2 else 1}", len(live) == (3 if lv == 2 else 1), live)
    if lv < 2 and live:
        k = live[0]
        xs = [rows[f][k]["xh"] * 65536 + rows[f][k]["x"] * 256 + rows[f][k]["sub"] for f in range(30) if rows[f][k]["type"]]
        dv = [b - a for a, b in zip(xs, xs[1:])]          # per-frame steps (8.8 px)
        n0 = dv[0] // 0x2C
        want = [min((n0 + n) * 0x2C, 0x042B) for n in range(len(dv))]
        check(f"Lv{lv + 1}: speeds up $2C/256 px/f^2 to $042B (Cave Story 0x80/512, 0xA00 at 50 fps), straight",
              dv[0] % 0x2C == 0 and dv == want and len({rows[f][k]["y"] for f in range(len(xs))}) == 1, f"{dv[:4]}...{dv[-2:]}")
        check(f"Lv{lv + 1}: anim right (thin $5B / fat $5F)", rows[0][k]["anim"] == (0x5B, 0x5F)[lv], hex(rows[0][k]["anim"]))

# ammo: 10 shots, then a click and nothing
r = switch3(Run().start_stage("bright").write(LV6, 0).wait(10))
for k in range(11):
    r.hold(2, "b").wait(70).read(f"a{k}", AMMO)
r.hold(2, "b").wait(2).read("empty", *[0x300 + s for s in range(1, 5)])
res = r.go()
check("10 missiles, then none", [res.reads[f"a{k}"][0] for k in range(11)] == list(range(9, -1, -1)) + [0] and not any(res.reads["empty"]),
      [res.reads[f"a{k}"][0] for k in range(11)])

# a boss: the explosion (with smoke) takes HP off
for stage in ("pharaoh", "toad"):   # four bosses: kept ones
    r = Run().goto_boss(stage).write(0xA0, 6).write(LV6, 1).write(0x6005, 1).write(0x6007, 6).wait(10)
    r.read("hp0", 0xBF)
    seen = []
    for k in range(3):
        r.hold(2, "b")
        for f in range(90):
            r.write(0xB0, 0x9C).wait(1)
            if f % 2 == 0:
                r.read(f"s{k}_{f}", 0xBF, *[a + s for s in range(1, 24) for a in (0x300,)], *[0x558 + s for s in range(1, 24)])
                seen.append(f"s{k}_{f}")
            if k == 0 and f in (30, 40, 50):
                r.snap(f"{stage}{f}")
    res = r.go()
    if res.timeout:
        check(f"{stage}: reached the boss", False, res.timeout); continue
    booms = smoke = 0
    for key in seen:
        v = res.reads[key]
        types, anims = v[1:24], v[24:47]
        booms += any(types[s] == 2 and anims[s] in BOOM for s in range(4))
        smoke = max(smoke, sum(1 for s in range(7, 23) if types[s] == 2 and anims[s] in SMOKE))
    hp1 = res.reads[seen[-1]][0] & 0x1F
    check(f"{stage}: missiles explode, with smoke", booms > 0 and smoke > 0, f"{booms} explosion frames, up to {smoke} puffs")
    check(f"{stage}: explosions hurt the boss", hp1 < (res.reads["hp0"][0] & 0x1F), f"{res.reads['hp0'][0] & 0x1F} -> {hp1}")
    res.save_grid(f"build/shots/missile_{stage}.png", cols=3)

# the menu shows the ammo: Missile Launcher is ARMS entry 3; ammo at row 8, column 13
r = switch3(Run().start_stage("bright").write(LV6, 0).wait(10)).hold(2, "b").wait(80)
r.tap("start", after=60).snap("menu").chr("nt", 0x400 + 8 * 32 + 13, 0x400 + 8 * 32 + 19, "nesNametableRam")   # $2800 = the 2nd 1 KB
res = r.go()
dig = ROM[0x47 * 0x2000 + (SYM["Menu_Digits"] & 0x1FFF):][:10]
blank = ROM[0x47 * 0x2000 + (SYM["Menu_Blank"] & 0x1FFF)]
slash = ROM[0x47 * 0x2000 + (SYM["Menu_Slash"] & 0x1FFF)]
check("menu: the Missile Launcher shows '  9/10 '", list(res.chr["nt"]) == [blank, blank, dig[9], slash, dig[1], dig[0], blank], list(res.chr["nt"]))
res.save_grid("build/shots/missile_menu.png", cols=1)

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
