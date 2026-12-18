"""Mesen checks of Doc Robot's native MM4 patterns (hack/docrobot.asm scheduler, bank $5F).
Fixture: in the boss room, once the bar is full, the scheduler is held on one pattern
($60B6 = pattern every frame; $60B4 = 1 once: change pattern, so it starts at its hub and
repeats it); Quote's HP is held and he fires every 24
frames and jumps every 96 (as tools/trace_bosses.py does on vanilla, so reactive patterns
respond). Per pattern: it starts at its hub, its native projectiles appear, Doc Robot stays
visible (OAM sprites near him) and inside the arena. Screenshots: build/docrobot/patterns/.
    python3 -I tools/verify_docrobot_patterns.py [pattern ...]
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import mesen

NAMES = ["bright", "toad", "drill", "pharaoh", "ring", "dust", "dive", "skull"]
# projectile types each native pattern spawns (vanilla traces; reused types remapped,
# tools/docrobot_post.py TYPE_MAP)
# (Toad's Rain Flush is no object; Drill's debris comes from his burrow)
EXPECT = {"bright": {0x8F}, "toad": set(), "drill": {0x82, 0xCC}, "pharaoh": {0x86},
          "ring": {0x17}, "dust": {0x47, 0x55}, "dive": {0x6F}, "skull": {0x72, 0x81}}
FRAMES = 1500
PAIR_FRAMES = 2400                       # pair mode: room for native turns and MM3 move turns
# paired weapons (python3 -I tools/verify_docrobot_patterns.py pair [pattern ...]): fixture HP 15
# (below half of 31), each pattern also fires its MM3 weapon (type $CF, hack/docrobot_mm3.asm;
# kinds: tools/docrobot_mm3weapons.py), seen as an object of type $CF with that kind ($04F8)
PARTNER_TYPE = {n: {0xCF} for n in NAMES}
ANIMS = {0: {0x76}, 1: {0x77, 0x78}, 2: {0x79, 0x7A}, 3: {0x7B}, 4: {0x7C, 0x7D}, 5: {0x7E}, 6: {0x7F}, 7: {0x80}}
KIND = {"drill": 0, "dive": 1, "ring": 2, "pharaoh": 3, "toad": 4, "dust": 5, "bright": 6, "skull": 7}
PAIR = "pair" in sys.argv
if PAIR: FRAMES = PAIR_FRAMES
# MM3 move turns (state 4, hack/docrobot_mm3.asm): most weapons alive at once in the volley,
# and how Doc Robot must move: (min rise above the floor y 180, min x travel)
VOLLEY = {"drill": 2, "dive": 3, "ring": 3, "pharaoh": 3, "toad": 2, "dust": 8, "bright": 2, "skull": 2}
MOVE = {"drill": (40, 0), "dive": (60, 0), "ring": (0, 60), "pharaoh": (0, 60), "toad": (40, 0),
        "dust": (30, 0), "bright": (30, 40), "skull": (60, 0)}
BOSS = 23
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True)
    fails += not ok

def run(k):
    name = NAMES[k]
    r = mesen.Run().goto_boss("skull")
    r.write(0x60B6, k).write(0x60B4, 1).write(0x60BB, 0)
    if PAIR:                                       # once the pattern runs (the intro waits for a full bar)
        r.until(0x60B4, 2, limit=400, what="pattern start").write(0x450 + BOSS, 15).write(0xBF, 15)
        r.write(0x60B6, k).write(0x60B4, 1).write(0x60BB, 0)    # (the first pick is random: start k again)
    for f in range(FRAMES):
        r.write(0xB0, 0x9C).write(0x60B6, k)
        if PAIR: r.write(0x450 + BOSS, 15)          # (and no E-tank: HP held above 5)
        btn = (["b"] if f % 24 < 2 else []) + (["a"] if f % 96 < 18 else [])
        r.hold(1, *btn) if btn else r.wait(1)
        if f % 4 == 0:
            r.read(f"s{f}", 0x60B4, 0x60B6, 0x60B7, 0x60B8, 0x558 + BOSS, 0x330 + BOSS, 0x378 + BOSS,
                   0x300 + BOSS, *[0x300 + s for s in range(1, 23)], *[0x558 + s for s in range(1, 23)],
                   *[0x4F8 + s for s in range(1, 23)], 0x5B8 + BOSS)
            r.read(f"o{f}", *range(0x200, 0x300))
        if f % 4 == 1:
            r.read(f"q{f - 1}", *range(0x200, 0x300))     # the next frame: MM4's hit flash skips every other
        if f % 75 == 0: r.snap(f"p{f}")
    res = r.go(timeout=600)
    rows = [(f, res.reads.get(f"s{f}"), res.reads.get(f"o{f}"), res.reads.get(f"q{f}")) for f in range(0, FRAMES, 4)]
    rows = [(f, s, (o, q)) for f, s, o, q in rows if s and o and q]
    native = [s for f, s, o in rows if s[0] == 2 and s[1] == k]
    check(f"{name}: the pattern runs (state 2, pattern {k})", len(native) > 50, len(native))
    seen = set()
    for f, s, o in rows:
        seen |= {t for t in s[8:30] if t}
    exp = EXPECT[name]
    if PAIR:
        kinds = {s[52 + i] for f, s, o in rows for i in range(22) if s[8 + i] == 0xCF}
        check(f"{name}: paired with its MM3 weapon (kind {KIND[name]}) at half HP",
              bool(PARTNER_TYPE[name] & seen) and kinds == {KIND[name]}, (sorted(hex(t) for t in seen), kinds))
        turn = [(f, s) for f, s, o in rows if s[0] == 4]
        check(f"{name}: MM3 move turns run (state 4) and end", len(turn) > 20 and rows[-1][1][0] != 4 or
              any(a[1][0] == 4 and b[1][0] != 4 for a, b in zip(rows, rows[1:])), len(turn))
        # volley: weapons spawned within one MM3 turn (new $CF objects between samples)
        best = cur = 0
        for (f0, a, _), (f1, b, _) in zip(rows, rows[1:]):
            if b[0] != 4: cur = 0; continue
            cur += sum(1 for i in range(22) if b[8 + i] == 0xCF and (a[8 + i] != 0xCF or b[52 + i] != a[52 + i]))
            best = max(best, cur)
        check(f"{name}: an MM3 turn fires its volley (>= {VOLLEY[name]} weapons)", best >= VOLLEY[name], best)
        rise = 180 - min([s[6] for f, s in turn] or [180]); xs = [s[5] for f, s in turn] or [0]
        need = MOVE[name]
        check(f"{name}: Doc Robot moves as the MM3 boss (rise >= {need[0]}, travel >= {need[1]})",
              rise >= need[0] and max(xs) - min(xs) >= need[1], (rise, max(xs) - min(xs)))
        anims = {s[30 + i] for f, s, o in rows for i in range(22) if s[8 + i] == 0xCF}
        check(f"{name}: the MM3 weapon shows only its own animations", anims <= ANIMS[KIND[name]], sorted(hex(a) for a in anims))
        last = max(f for f, s, o in rows)
        moving = len({tuple(s[4:7]) + tuple(s[8:30]) + tuple(s[30:52]) for f, s, o in rows if f > last - 400})
        check(f"{name}: the fight keeps running to the end (objects still change)", moving > 3, moving)
    check(f"{name}: its native projectiles appear", bool(exp & seen) or not exp, sorted(hex(t) for t in seen))
    hidden = 0; hid_at = []
    for f, s, o in rows:
        if s[7] != 0x71: continue
        if s[74]: continue                                # MM4's hit blink ($05B8): drawn every other frame by design
        if name == "drill" and s[6] >= 190: continue      # underground in his burrow: drawn blank on purpose
        bx, by = s[5], s[6]
        near = lambda oam: sum(1 for i in range(0, 256, 4) if oam[i] < 0xEF and abs(oam[i + 3] + 4 - bx) < 24 and -40 < oam[i] - by < 16)
        if max(near(o[0]), near(o[1])) < 6: hidden += 1; hid_at.append((f, s[0], hex(s[4])))
    check(f"{name}: Doc Robot drawn throughout, outside MM4's hit blink (>= 6 sprites near him on one of two frames)", hidden == 0, f"{hidden} samples hidden: (frame, state, anim) {hid_at[:6]}")
    xs = [s[5] for f, s, o in rows]; ys = [s[6] for f, s, o in rows]
    floor = 208 if name == "drill" else 200          # Drill Man waits under the floor (y 208)
    check(f"{name}: inside the arena", min(xs) >= 16 and max(xs) <= 240 and min(ys) >= 24 and max(ys) <= floor,
          (min(xs), max(xs), min(ys), max(ys)))
    os.makedirs("build/docrobot/patterns", exist_ok=True)
    res.save_grid(f"build/docrobot/patterns/{name}.png", cols=4)
    json.dump([(f, s) for f, s, o in rows], open(f"build/docrobot/patterns/{name}.json", "w"))

for n in ([a for a in sys.argv[1:] if a != "pair"] or NAMES):
    run(NAMES.index(n))
print("all passed" if not fails else f"{fails} FAILED", flush=True)
sys.exit(bool(fails))
