"""Enemy and pickup plan for stage 2: checks every position against the live layout, writes plan.json and enemy_plan.png.
    python3 -I -B plan_enemies.py"""
import sys, json, hashlib
H = "/tmp/claude-0/s/615752995502/scratchpad/h_plains/tools"; OUT = "/tmp/claude-0/s/615752995502/scratchpad/"
sys.path.insert(0, H); sys.dont_write_bytecode = True
import plains_layout as PL
IDS = dict(beeto=0x8A, blorb=0x8B, divedrake=0x8C, boneclang=0x8E)
ENEMIES = [(1, 12, 12, "beeto"), (3, 6, 8, "divedrake:across"), (4, 10, 9, "blorb"), (5, 12, 8, "boneclang"), (8, 14, 12, "blorb"),
           (10, 3, 12, "boneclang"), (11, 10, 7, "blorb"), (11, 10, 12, "boneclang"), (15, 10, 6, "divedrake:updown"), (15, 11, 12, "beeto"),
           (17, 5, 12, "boneclang"), (18, 2, 5, "divedrake:follow"), (18, 5, 12, "beeto")]
PICKUPS = [(4, 13, 10, 0x7A), (5, 6, 12, 0x5A), (9, 14, 4, 0x5B), (15, 1, 12, 0x5B), (15, 4, 4, 0x56), (17, 9, 6, 0x5A), (18, 1, 9, 0x7C),
           (20, 5, 12, 0x5A), (20, 8, 12, 0x7A)]
ITEM = {0x5A: "large health +10", 0x5B: "small health +2", 0x7A: "large weapon energy +10", 0x7B: "small weapon energy +2", 0x7C: "1-up", 0x56: "E-tank"}
# where Mega Man arrives without choosing the moment: (screen, column, floor row, what)
ARRIVE = [(0, 8, 11, "stage start"), (4, 12, 5, "ladder down"), (5, 7, 4, "blind drop"), (6, 2, 12, "blind drop"), (10, 12, 12, "ladder up"), (11, 3, 12, "ladder up"),
          (12, 11, 12, "ladder up, checkpoint"), (15, 0, 12, "room entry"), (17, 13, 12, "ladder up"), (17, 2, 6, "inner ladder"), (18, 12, 12, "ladder up"), (20, 14, 12, "boss gate"), (21, 1, 12, "boss checkpoint")]
FREE = ".,rFWPI()"; PEAK = dict(beeto=4, blorb=3, boneclang=6, divedrake=5)   # most sprites on one scanline, any frame, from the ROM
BOX = dict(beeto=(16, 19), blorb=(16, 19), boneclang=(24, 24), divedrake=(24, 18))   # largest contact half width / height
g = PL.SCREENS; bad = []; notes = []
def ok(c, t):
    if not c: bad.append(t)
def cell(s, r, c): return "^" if 0 <= c < 16 and r > 14 else g[s][r][c] if 0 <= c < 16 and r >= 0 else "#"
solid = lambda ch: ch in "#R=ODE"
def reach(s, c, r, tall, hop=True):
    """all (column, floor row) a ground enemy can get to on its own screen: walks both ways, falls, hops up one cell"""
    seen, todo, out = set(), [(c, r)], set()
    while todo:
        k, f = todo.pop()
        if (k, f) in seen: continue
        seen.add((k, f))
        for d in (-1, 1):
            n = k + d
            if not 0 <= n < 16: out.add("side"); continue
            for up in (0, 1)[:1 + hop]:
                if all(not solid(cell(s, f - 1 - up - a, n)) for a in range(1 + tall)) and (not up or solid(cell(s, f - 1, n))):
                    q = f - up
                    while q < 15 and not solid(g[s][q][n]) and not (g[s][q][n] == "H"): q += 1
                    if q >= 15: out.add("falls out")
                    else: todo.append((n, q))
                    break
    return seen, out
info = {}
for e in ENEMIES:
    s, c, r, who = e; name, _, habit = who.partition(":"); room = PL.room_of(s); cave = PL.tileset(room) == "cave"
    ok(name == "blorb" or (name == "boneclang") == cave, f"{e}: not in this room's sprite set")
    x = c * 16 + 8
    if habit:
        y = r * 16 + 8; X = {"across": 40, "updown": 0, "follow": 0}[habit]; Y = {"across": 6, "updown": 24, "follow": 6}[habit]
        for yy in range(y - Y - 8, y + Y + 8, 8):
            for xx in range(x - X - 8, x + X + 9, 8): ok(not solid(cell(s, yy // 16, xx // 16)), f"{e}: flight path in a wall at {xx},{yy}")
        zone = (x - X - 24, y - Y - 18, x + X + 24, y + Y + 18); cells = set()
    else:
        cells, out = reach(s, c, r, name == "boneclang", name != "beeto"); y = r * 16 - (16 if name == "boneclang" else 8); zone = None
        sp = [q for q in cells if g[s][q[1] - 1][q[0]] == "^"]
        if out or sp: notes.append(f"{e}: can leave its ground: {sorted(out)} spikes {sp}")
        lad = [a for a in ARRIVE if a[0] == s and (a[1], a[2]) in cells and "up" in a[3] or a[0] == s and a[3] == "inner ladder" and (a[1], a[2]) in cells]
        if lad: notes.append(f"{e}: can walk to {[a[3] + ' col ' + str(a[1]) for a in lad]}")
    for a in ARRIVE:
        d = (a[0] * 256 + a[1] * 16) - (s * 256 + c * 16)
        if PL.room_of(a[0]) != room: continue
        if a[0] == s and abs(a[2] * 16 - 12 - y) < 48: ok(abs(d) >= 80, f"{e}: only {abs(d)} px from {a[3]}")
        if a[3] == "boss gate": ok(abs(d) >= 256, f"{e}: near the boss gate")
    haz = [k for k in range(16) for q in range(15) if g[s][q][k] in "^v"] ; info[e] = (zone, cells, haz)
    ground = [k for k in range(c - 2, c + 3) if 0 <= k < 16 and not habit and not any(solid(g[s][q][k]) for q in range(r - 1, 15))]
    ok(not ground, f"{e}: pit within two cells at {ground}")
    ok(not [q for q in range(max(0, r - 3), min(15, r + 1)) for k in range(max(0, c - 2), min(16, c + 3)) if g[s][q][k] in "^v"], f"{e}: spikes within two cells")
for s, c, r, i in PICKUPS: ok(g[s][r - 1][c] in FREE and g[s][r][c] in "#R=", f"pickup {(s, c, r)}")
for a in ENEMIES:                                      # active together: any 256 px window of a room
    x0 = a[0] * 256 + a[1] * 16; n = [b for b in ENEMIES if PL.room_of(b[0]) == PL.room_of(a[0]) and (b[0] == a[0] if PL.ROOMS[PL.room_of(a[0])][2] & 0x20 == 0 else 0 <= b[0] * 256 + b[1] * 16 - x0 < 256)]
    ok(len(n) <= 3, f"{a}: {len(n)} at once"); ok(sum(sorted((PEAK[b[3].split(':')[0]] for b in n), reverse=True)[:3]) <= 14, "sprites")
old = PL.PICKUPS, PL.ENEMIES; PL.PICKUPS, PL.ENEMIES = PICKUPS, ENEMIES
rec = PL.spawns(IDS)                                   # PLAINS' own asserts
json.dump(dict(layout_sha1=hashlib.sha1(open(H + "/plains_layout.py", "rb").read()).hexdigest(), terrain_sha1=hashlib.sha1("".join(map("".join, g)).encode()).hexdigest(),
    format="ENEMIES (screen, column, floor row, name[:habit]; divedrake: row it flies at); PICKUPS (screen, column, floor row, map id); records (screen, X, Y, map id) as spawns() returns them, boss entrance included",
    ENEMIES=ENEMIES, PICKUPS=PICKUPS, records=rec), open(OUT + "enemy_plan/plan.json", "w"), indent=1)
print("records", len(rec)); print("FAIL" if bad else "all position checks pass", *bad, sep="\n  "); print("notes", *notes, sep="\n  ")

# ---- picture: PLAINS' map drawer (without its own dots), then ours, at 3 screens' larger scale
from PIL import Image, ImageDraw, ImageFont
c = 26; m = 26; T = 34; F = lambda n: ImageFont.load_default(n)
rows = [list(range(0, 4)), list(range(4, 8)), list(range(8, 12)), list(range(12, 16)), list(range(16, 20)), list(range(20, 23))]
W, HH = 4 * (16 * c + m) + m, 80 + 6 * (15 * c + T + 8); im = Image.new("RGB", (W, HH), (34, 36, 44)); d = ImageDraw.Draw(im, "RGBA")
AIR = dict(meadow=(126, 188, 232), hill=(126, 188, 232), ruin=(126, 188, 232), rampart=(150, 178, 214)); COL = dict(beeto=(226, 60, 40), blorb=(40, 190, 60), boneclang=(250, 244, 214), divedrake=(230, 70, 210))
SOL = dict(meadow=(150, 98, 48), hill=(150, 98, 48), ruin=(150, 98, 48), rampart=(132, 128, 138), cave=(96, 74, 62), water=(78, 82, 98), tower=(132, 128, 138))
def tag(x, y, t, col=(255, 255, 255)):
    w = d.textlength(t, font=F(14)); x = max(4, min(x, W - w - 8)); d.rectangle((x - 3, y - 1, x + w + 3, y + 17), fill=(0, 0, 0, 215)); d.text((x, y), t, fill=col, font=F(14))
SHORT = {0x5A: "LARGE HEALTH", 0x5B: "small health", 0x7A: "WEAPON ENERGY", 0x7C: "1-UP", 0x56: "E-TANK"}; ord_ = {e: i + 1 for i, e in enumerate(ENEMIES)}
for j, line in enumerate(rows):
    for i, s in enumerate(line):
        X, Y = m + i * (16 * c + m), 80 + j * (15 * c + T + 8) + T - 8; look = PL.ROOMS[PL.room_of(s)][3]; k16 = c / 16
        for r in range(15):
            for k in range(16):
                ch = g[s][r][k]; q = (X + k * c, Y + r * c, X + k * c + c - 1, Y + r * c + c - 1); a = AIR.get(look, (26, 24, 36))
                d.rectangle(q, fill={"#": SOL[look], "=": (206, 160, 84), "W": (30, 70, 140), "R": (150, 146, 156), "O": (110, 106, 118), "D": (230, 180, 40), "F": (60, 90, 140) if look in ("cave", "water") else (150, 146, 156), "E": (150, 146, 156)}.get(ch, a))
                if ch == "v" and look == "water": d.rectangle(q, fill=(30, 70, 140))
                if ch == "H":
                    for z in (4, c - 6): d.line((q[0] + z, q[1], q[0] + z, q[3]), fill=(250, 220, 90), width=3)
                    d.line((q[0] + 4, q[1] + 12, q[2] - 4, q[1] + 12), fill=(250, 220, 90), width=3)
                if ch in "^v": p, b = (q[3], q[1]) if ch == "^" else (q[1], q[3]); d.polygon([(q[0], p), (q[2], p), ((q[0] + q[2]) // 2, b)], fill=(255, 255, 255))
        cp = {12: "  CHECKPOINT", 21: "  BOSS CHECKPOINT"}.get(s, ""); wd = {1: "  wind >", 2: "  wind <", 3: "  wind < >"}.get(PL.WIND.get(s), "")
        d.text((X, Y - 21), f"screen {s}  {look}{wd}{cp}", fill=(255, 236, 150), font=F(16))
        for e in [e for e in ENEMIES if e[0] == s]:
            n, _, h = e[3].partition(":"); col = COL[n]; zone, cells, _ = info[e]; x = X + (e[1] * 16 + 8) * k16
            y = Y + ((e[2] * 16 + 8) if h else e[2] * 16 - (16 if n == "boneclang" else 8)) * k16
            if h == "follow": d.line((x, y, X + 14.5 * c, y), fill=col, width=3); d.line((x + 90, y, x + 170, Y + 11 * c), fill=col, width=3); d.polygon([(X + 15 * c, y), (X + 14.4 * c, y - 8), (X + 14.4 * c, y + 8)], fill=col)
            elif h: z = [v * k16 for v in zone]; d.rectangle((X + z[0], Y + z[1], X + z[2], Y + z[3]), fill=(*col, 60), outline=(*col, 255), width=2)
            else:
                for q in cells: d.rectangle((X + q[0] * c, Y + q[1] * c - 6, X + q[0] * c + c - 1, Y + q[1] * c - 1), fill=(*col, 210))
            R = 15 if n == "boneclang" else 12; d.ellipse((x - R, y - R, x + R, y + R), fill=col, outline=(0, 0, 0), width=2)
            t = str(ord_[e]); d.text((x - d.textlength(t, font=F(15)) / 2, y - 10), t, fill=(0, 0, 0), font=F(15))
            tag(min(x - 40, X + 16 * c - 150), y - (52 if n == "beeto" and s in (15, 18) else 38), f"{t} {n.capitalize()}{' ' + h if h else ''}", col)
        for p in [p for p in PICKUPS if p[0] == s]:
            x, y = X + (p[1] * 16 + 8) * k16, Y + (p[2] * 16 - 8) * k16; d.rectangle((x - 9, y - 9, x + 9, y + 9), fill=(255, 220, 40), outline=(0, 0, 0), width=2); d.text((x - 5, y - 10), "+", fill=(0, 0, 0), font=F(16))
            tag(max(X, min(x - 40, X + 16 * c - 130)), y + 14, SHORT[p[3]], (255, 230, 90))
d.text((m, 8), "Stage 2: enemy and pickup plan (screens in play order)", fill=(255, 255, 255), font=F(26))
d.text((m, 44), "Numbered dot = spawn.  Coloured strip on the ground = everywhere that enemy can walk, fall or hop.  Tinted box = flight path plus contact reach.  Yellow square = pickup.  Real transitions between rows: 3>4>5>6 down, 9>10>11>12 up, 16>17>18 up.", fill=(220, 220, 220), font=F(15))
im.save(OUT + "out/plains/enemy_plan.png"); print(im.size, "previous", len(old[1]), len(old[0]))
