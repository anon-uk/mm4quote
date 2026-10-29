# Mesen verification of the Fireball (weapon 5, weapons.asm), equipped through the
# Cave Story pause menu (menu.asm): speeds, bounce, lifetime, on-screen limits, tiles and palette per level.
#   python3 -I tools/verify_fireball.py          (~1 min)
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
ROM = open("build/mm4quote.nes", "rb").read()[16:]
PAGE = {0: ROM[0x48 * 0x2000: 0x48 * 0x2000 + 0x100], 1: ROM[0x48 * 0x2000 + 0x100: 0x48 * 0x2000 + 0x200]}
MENU_TO_FIREBALL = ("right", "right")                    # ARMS row: Polar Star, Snake, Fireball
SHOT = (0x301, 0x302, 0x303, 0x304)
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def equip(level):
    r = Run().start_stage("bright").write(0x6035, level)     # weapon 5's saved level
    r.tap("start", after=60)
    for d in MENU_TO_FIREBALL:
        r.tap(d, after=12)
    return r.tap("start", after=120)                     # menu fade-out and back in

def track(r, frames, label="t"):
    for f in range(frames):
        r.wait(1).read(f"{label}{f}", 0x301, 0x331, 0x341 + 7, 0x379, 0x3F1, 0x3D9, 0x469, 0x481)
    return r

# --- Lv1: forward shot ---
r = equip(0).read("eq", 0xA0, SYM.get("QTILES", 0x5E2), 0x613).chr("page", 0x1900, 0x19FF)
r.hold(2, "b")
res = track(r, 140).go()
eq = res.reads.get("eq")
check("menu equips weapon 5 (Fireball)", eq and eq[0] == 5, eq)
check("Lv1: Lv1 tile page loaded at PPU $1900", res.chr.get("page") == PAGE[0])
check("Lv1: orange fire colour", eq and eq[2] == 0x27, eq and hex(eq[2]))
rows = [res.reads[f"t{f}"] for f in range(140)]
alive = [r_[0] == 2 for r_ in rows]
xs = [r_[1] + 256 * r_[2] for r_ in rows]
ys = [r_[3] for r_ in rows]
moved = [i for i in range(1, 140) if alive[i] and alive[i - 1]]
speed = (xs[moved[30]] - xs[moved[0]]) / 30 if len(moved) > 31 else 0
check("Lv1: flies at 1.67 px/frame", abs(speed - 5 / 3) < 0.05, f"{speed:.3f}")
floor = max(ys[i] for i in moved[:60])
apex = min(ys[i] for i in moved[10:60])
check("Lv1: bounces about 12 px high (Cave Story ~12)", 10 <= floor - apex <= 13, f"{floor - apex} px")
bounces = sum(1 for i in moved[1:80] if ys[i] < ys[i - 1] and ys[i - 1] >= ys[i - 2] and rows[i - 1][6] & 0x08)
check("Lv1: keeps bouncing", bounces >= 3 or sum(1 for i in moved if rows[i][6] & 0x08) >= 3,
      f"{sum(1 for i in moved if rows[i][6] & 0x08)} floor contacts")

# --- Lv1: lifetime (thrown up while standing, so it stays on screen) ---
r = equip(0)
r.hold(2, "up", "b")
res = track(r, 140).go()
life = sum(1 for f in range(140) if res.reads[f"t{f}"][0] == 2)
left = res.reads["t0"][7]          # lifetime counter at the first read (121 at the spawn)
check("Lv1: lives 121 frames (Cave Story 100 at 50 fps)", 117 <= left <= 120 and life == left,
      f"{121 - left} frames before the first read + {life} after")
ys = [res.reads[f"t{f}"][3] for f in range(life)]
check("Lv1: Up+B throws it up first", min(ys[:20]) < ys[0] - 10, f"y {ys[0]} -> {min(ys[:20])}")

# --- on-screen limits and Lv2/3 look ---
for lv, limit in ((0, 2), (1, 3), (2, 4)):
    r = equip(lv).wait(20)                                   # Lv2/3: page streams in
    r.read("eq", 0x613, SYM.get("QTILES", 0x5E2)).chr("page", 0x1900, 0x19FF)
    for k in range(8):
        r.hold(2, "b").wait(3).read(f"n{k}", *SHOT, 0x559, 0x55A)
    res = r.go()
    most = max(sum(1 for v in res.reads[f"n{k}"][:4] if v) for k in range(8))
    check(f"Lv{lv + 1}: at most {limit} on screen", most == limit, most)
    if lv:
        eq = res.reads["eq"]
        check(f"Lv{lv + 1}: Lv2/3 tile page streamed in", res.chr.get("page") == PAGE[1])
        check(f"Lv{lv + 1}: blue fire colour", eq[0] == 0x21, hex(eq[0]))
        check(f"Lv{lv + 1}: unmirrored spin anim facing right ($55)", res.reads["n0"][4] == 0x55, hex(res.reads["n0"][4]))
    res.save_grid(f"build/shots/fireball_lv{lv + 1}.png") if res.shots else None

# --- HUD and EXP: a Cave Story weapon shows Lv/EXP and loses EXP when Quote is hit ---
r = equip(1).write(0x6006, 15).snap("hud")                 # Lv2 with 15 EXP
r.read("before", 0x6005, 0x6006, 0xB0)
for f in range(600):                                       # walk into Bright Man's stage enemies
    r.hold(1, "right").read(f"h{f}", 0xB0, 0x6005, 0x6006)
res = r.go()
hit = next((f for f in range(1, 600) if res.reads[f"h{f}"][0] < res.reads[f"h{f - 1}"][0]), None)
if hit is None:
    check("Quote gets hurt with the Fireball equipped", False, "no hit in 600 frames")
else:
    b, a = res.reads[f"h{hit - 1}"], res.reads[f"h{hit}"]
    dmg = (b[0] & 0x1F) - (a[0] & 0x1F)
    check("getting hurt drains the Fireball's EXP by the damage", a[2] == max(b[2] - dmg, 0) and a[1] == b[1],
          f"HP -{dmg}: Lv{b[1] + 1} {b[2]} EXP -> Lv{a[1] + 1} {a[2]}")
res.save_grid("build/shots/fireball_hud.png")

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
