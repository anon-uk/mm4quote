# Mesen verification of the Snake (weapon 4, weapons.asm), equipped with Down+A:
# speeds, zigzag, lifetimes, on-screen limit, tiles and colour per level.
#   python3 -I tools/verify_snake.py          (~1 min)
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

ROM = open("build/mm4quote.nes", "rb").read()[16:]
PAGE = {1: ROM[0x48 * 0x2000 + 0x200: 0x48 * 0x2000 + 0x300], 2: ROM[0x48 * 0x2000 + 0x100: 0x48 * 0x2000 + 0x200]}
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def equip(level):
    r = Run().start_stage("bright").write(0x6034, level).wait(10)
    return r.hold(4, "down").hold(2, "down", "a").hold(2, "down").wait(20)   # Down+A: Polar Star -> Snake

def track(r, frames):
    for f in range(frames):
        r.wait(1).read(f"t{f}", 0x301, 0x319, 0x331, 0x349, 0x361, 0x379, 0x559, 0x481, 0xFC)
    return r

def pos(row): return row[3] * 256 + row[2] + row[1] / 256, row[5] + row[4] / 256

for lv in (0, 1, 2):
    r = equip(lv).read("eq", 0xA0, 0x613).chr("page", 0x1900, 0x19FF)
    r.hold(1, "b")
    res = track(r, 50).go()
    eq = res.reads["eq"]
    rows = [res.reads[f"t{f}"] for f in range(50)]
    alive = [f for f in range(50) if rows[f][0] == 2]
    pts = [pos(rows[f]) for f in alive]
    check(f"Lv{lv + 1}: Down+A equips the Snake", eq[0] == 4, eq)
    check(f"Lv{lv + 1}: its tile page", res.chr["page"] == PAGE[1 if lv == 0 else 2])
    check(f"Lv{lv + 1}: colour", eq[1] == (0x2A if lv == 0 else 0x21), hex(eq[1]))
    life = len(alive) + 1                          # + the spawn frame, before the first read
    want = (24, 28, 36)[lv]
    last = rows[alive[-1]]
    screen_x = (pos(last)[0] - last[8]) % 256          # MM4 deletes objects that leave the screen
    left_screen = screen_x > 232 and last[7] > 1
    check(f"Lv{lv + 1}: lives {want} frames (or until it leaves the screen)", abs(life - want) <= 1 or left_screen,
          f"{life} frames, last at screen x {screen_x:.0f} with {last[7]} to go")
    dx = [b[0] - a[0] for a, b in zip(pts, pts[1:])]
    if lv == 0:
        check("Lv1: straight at 2.5 px/frame", all(abs(d - 2.5) < 0.01 for d in dx[1:]) and len({p[1] for p in pts}) == 1,
              f"dx {dx[:4]}, y {sorted({p[1] for p in pts})}")
        check("Lv1: anim right ($57)", rows[alive[0]][6] == 0x57, hex(rows[alive[0]][6]))
    else:
        ys = [p[1] for p in pts]
        swing = max(ys) - min(ys)
        check(f"Lv{lv + 1}: zigzags about 10 px (Cave Story 2 px/f x 5)", 8 <= swing <= 12, f"{swing:.2f} px")
        check(f"Lv{lv + 1}: speeds up along its way", dx[-1] > dx[2] + 2, f"dx {dx[2]:.2f} -> {dx[-1]:.2f}")
        check(f"Lv{lv + 1}: anim ($58)", rows[alive[0]][6] == 0x58, hex(rows[alive[0]][6]))

# up to 4 on screen; Up+B goes up
r = equip(0)
for k in range(8):
    r.hold(2, "b").wait(1).read(f"n{k}", 0x301, 0x302, 0x303, 0x304)
r.wait(40).hold(1, "up", "b")
res = track(r, 10).go()
most = max(sum(1 for v in res.reads[f"n{k}"] if v) for k in range(8))
check("at most 4 on screen", most == 4, most)
up = [pos(res.reads[f"t{f}"]) for f in range(10) if res.reads[f"t{f}"][0] == 2]
check("Up+B flies straight up", len(up) > 3 and up[-1][1] < up[0][1] - 10 and up[-1][0] == up[0][0], up[:3])

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
