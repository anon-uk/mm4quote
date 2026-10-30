# Mesen verification of the Bubbler (weapon 7, hack/bubbler.asm), equipped with Down+A:
# tiles and colour per level, ammo use and recharge, Lv1's slowing flight, Lv2's
# auto-fire, Lv3's bubbles turning into spines on release, damage on a boss, and the
# menu's "nnn/100". Cave Story's exact numbers are in tools/test_weapons.py (CPU-level).
#   python3 -I tools/verify_bubbler.py          (~2 min)
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
ROM = open("build/mm4quote.nes", "rb").read()[16:]
PAGE = {k: ROM[0x48 * 0x2000 + 0x100 * k: 0x48 * 0x2000 + 0x100 * (k + 1)] for k in (5, 6)}   # bubbler1, bubbler2
BAMMO, LV7 = 0x6009, 0x6037
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def switch4(r):                                   # Down+A x4: Polar Star -> Snake -> Fireball -> Missile -> Bubbler
    for _ in range(4):
        r.hold(4, "down").hold(2, "down", "a").hold(2, "down").wait(20)
    return r

def objs(r, label):
    return r.read(label, *[0x300 + s for s in range(1, 5)], *[0x558 + s for s in range(1, 5)],
                  *[0x330 + s for s in range(1, 5)], *[0x318 + s for s in range(1, 5)])

for lv in (0, 1, 2):
    r = switch4(Run().start_stage("bright").write(LV7, lv).wait(10))
    r.read("eq", 0xA0, 0x613, BAMMO).chr("page", 0x1900, 0x19FF)
    if lv == 0:
        r.hold(2, "b")
        for f in range(30):
            objs(r.wait(1), f"t{f}")
        r.wait(60)                                # (the first bubble is gone)
        # Cooldown counts game updates, not Mesen video frames. Release B until
        # it expires so each press is eligible even when the game slows down.
        for k in range(5):
            r.hold(2, "b").until(0x05FD, 0, limit=60, what="Bubbler fire cooldown").wait(2)
            objs(r, f"press{k + 1}").read(f"ammo{k + 1}", BAMMO)
        objs(r, "five").read("ammo5", BAMMO)
        r.wait(300).read("recharged", BAMMO)
    else:
        for f in range(60):
            objs(r.hold(1, "b"), f"t{f}")
        r.read("held", BAMMO).snap(f"lv{lv + 1} held")
        objs(r.wait(2), "rel")
        r.wait(6).snap(f"lv{lv + 1} released").wait(60).read("recharged", BAMMO)
    res = r.go()
    eq = res.reads["eq"]
    check(f"Lv{lv + 1}: Down+A x4 equips the Bubbler, full ammo", eq[0] == 7 and eq[2] == 100, eq)
    check(f"Lv{lv + 1}: its tile page", res.chr["page"] == PAGE[6 if lv == 2 else 5])
    check(f"Lv{lv + 1}: colour", eq[1] == (0x2A, 0x11, 0x2A)[lv], hex(eq[1]))
    if lv == 0:
        rows = [res.reads[f"t{f}"] for f in range(30)]
        k = next(i for i in range(4) if rows[0][i] == 2)
        xs = [rows[f][8 + k] * 256 + rows[f][12 + k] for f in range(30) if rows[f][k] == 2 and rows[f][4 + k] == 0x6A]
        dv = [b - a for a, b in zip(xs, xs[1:])]
        check("Lv1: 2.5 px/f, slowing $0F/256 a frame (Cave Story 0x600, 0x2A)",
              all(b - a == -0x0F for a, b in zip(dv, dv[1:])) and (0x0280 - dv[0]) % 0x0F == 0, dv[:4])
        five = res.reads["five"]
        counts = [sum(1 for i in range(4) if res.reads[f"press{k}"][i] == 2 and res.reads[f"press{k}"][4 + i] == 0x6A)
                  for k in range(1, 6)]
        check("Lv1: four eligible presses fill the slots; a fifth uses no ammo",
              counts == [1, 2, 3, 4, 4] and res.reads["ammo4"] == res.reads["ammo5"],
              (counts, res.reads["ammo4"], res.reads["ammo5"]))
        check("Lv1: 1 ammo each, recharging while B isn't pressed", res.reads["ammo5"][0] < 100 and res.reads["recharged"][0] > res.reads["ammo5"][0],
              (res.reads["ammo5"], res.reads["recharged"]))
    else:
        firsts = [f for f in range(60) if any(res.reads[f"t{f}"][i] == 2 and res.reads[f"t{f}"][4 + i] == 0x6A + lv for i in range(4))]
        check(f"Lv{lv + 1}: holding B auto-fires", len(firsts) > 40 and res.reads["held"][0] < 100, (len(firsts), res.reads["held"]))
        rel = res.reads["rel"]
        if lv == 2:
            check("Lv3: releasing B turns the bubbles into spines", any(rel[i] == 2 and rel[4 + i] == 0xA1 for i in range(4)), rel[:8])
        check(f"Lv{lv + 1}: ammo recharges once B is released", res.reads["recharged"][0] > res.reads["held"][0],
              (res.reads["held"], res.reads["recharged"]))
    res.save_grid(f"build/shots/bubbler_lv{lv + 1}.png", cols=2)

# A boss: bubbles take HP off. Pin Misery at shot height, as verify_damage.py
# does: this checks weapon damage, not her hovering AI or player aiming.
for stage in ("skull", "toad"):   # four bosses: kept ones
    r = Run().goto_boss(stage).write(0xA0, 7).write(LV7, 1).write(0x6005, 1).write(0x6007, 7).wait(10)
    r.read("hp0", 0xBF)
    for f in range(240):
        r.write(0xB0, 0x9C).boss_pin(stage).hold(1, "b")
    r.read("hp1", 0xBF).snap(stage)
    res = r.go()
    if res.timeout:
        check(f"{stage}: reached the boss", False, res.timeout); continue
    hp0, hp1 = res.reads["hp0"][0] & 0x1F, res.reads["hp1"][0] & 0x1F
    check(f"{stage}: Lv2 bubbles hurt the boss", hp1 < hp0, f"{hp0} -> {hp1}")

# menu: "nnn/100"
# (the recharge timer runs even while full, as Cave Story's: zeroed so the refill can't come at once)
r = switch4(Run().start_stage("bright").write(LV7, 0).wait(10)).write(0x6090, 0).hold(2, "b").wait(10)
r.tap("start", after=60).chr("nt", 0x400 + 8 * 32 + 13, 0x400 + 8 * 32 + 19, "nesNametableRam").snap("menu")
res = r.go()
dig = ROM[0x47 * 0x2000 + (SYM["Menu_Digits"] & 0x1FFF):][:10]
slash = ROM[0x47 * 0x2000 + (SYM["Menu_Slash"] & 0x1FFF)]
blank = ROM[0x47 * 0x2000 + (SYM["Menu_Blank"] & 0x1FFF)]
nt = list(res.chr["nt"])
check("menu: the Bubbler shows ' 99/100' or so", nt[0] == blank and nt[3] == slash and nt[4:] == [dig[1], dig[0], dig[0]], nt)
res.save_grid("build/shots/bubbler_menu.png", cols=1)

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
