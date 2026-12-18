"""Static reachability of Doc Robot's four stages (tools/doc_mm3_stages.py: MM3's Doc Robot stages
in MM4 stages 0, 4, 5, 7) on the built ROM's own collision: in each stage, from the spawn and
from the far side of each door, Quote can reach the next door (the last leads to the arena). An approximation of Quote's movement, generous only where noted:
  - Quote is 2 cells tall; he stands on solid ground or a ladder top, or holds a ladder;
  - walking left/right; falling straight down; climbing ladders up and down;
  - a jump rises up to 3 cells and then moves up to 4 cells sideways at any height (in water 8 and 8:
    Quote's Cave Story water jump rose 142 px in Mesen; the sideways reach there is an estimate)
    it reached, if every cell on that path is open (no diagonal corner cutting); a ladder can be
    grabbed in the air (MM4);
  - a running jump follows Quote's measured arc (Mesen, held A and right from flat floor: 1.375 px
    a frame sideways, 49 px up, back at floor height after 83 frames, 114 px on); below its
    starting height it keeps falling at 3 px a frame rising to 5 (an assumption: Mesen showed 2-3
    px a frame at the end of the measured arc). Letting go anywhere on the arc drops him straight
    down. Only the column of his centre is checked (his 16 px width is not);
  - Booster 2.0 (passive from the start; this hack's Rush Coil/Jet) from points of a jump: see
    boost() (--no-booster: without it);
  - in water he swims in any direction (a new jump press works mid-water: Mesen, held presses
    carried him from the pool floor to its surface);
  - spikes ($30) and the bottom of a room are deadly; the stage's screens are laid out by its
    room table (MM4's rules), so vertical room changes connect to the screen above/below.
It proves the terrain is not closed off (a shutter, a slide-only gap, a missing ledge), not that
a jump is easy. Mesen checks the doors and the chain: tools/verify_doc_joins.py.
    python3 -I tools/test_doc_reach.py [needle gemini spark shadow]
"""
import json, os, sys
from collections import deque

B = 8192
ROM = open("build/mm4quote.nes", "rb").read()
STAGES = json.load(open("hack/gen/docrobot_stages.json"))

def collision(rom, bank, screen):
    """MM4 stage format: screen -> 16 x 16 collision ($A400 & $F0)"""
    d = rom[16 + bank * B:16 + (bank + 1) * B]
    sid = d[0x1500 + screen]
    g = [[0] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            blk = d[0x900 + sid * 64 + (y // 2) * 8 + x // 2]
            m = d[0x500 + blk * 4 + (y % 2) * 2 + x % 2]
            g[y][x] = d[0x400 + m] & 0xF0
    return g

def layout(rooms):
    """global screen -> (x, y) in screens (MM4: $80 enter up, $40 enter down, else right;
    later screens: $20 right, $40 down, else up)"""
    pos, x, y, s = {}, 0, 0, 0
    for f, _, n in rooms:
        for k in range(n):
            if s > 0:
                if k == 0:
                    if f & 0x40: y += 1
                    elif f & 0x80: y -= 1
                    else: x += 1
                elif f & 0x20: x += 1
                elif f & 0x40: y += 1
                else: y -= 1
            pos[s] = (x, y); s += 1
    return pos

class World:
    def __init__(self, info):
        self.pos = pos = layout(info["rooms"])
        self.X0 = min(p[0] for p in pos.values()); self.Y0 = min(p[1] for p in pos.values())
        self.W = (max(p[0] for p in pos.values()) - self.X0 + 1) * 16
        self.H = (max(p[1] for p in pos.values()) - self.Y0 + 1) * 16
        self.grid = [[None] * self.W for _ in range(self.H)]
        for s, (sx, sy) in pos.items():
            g = collision(ROM, info["bank"], s)
            for y in range(16):
                for x in range(16):
                    self.grid[(sy - self.Y0) * 16 + y][(sx - self.X0) * 16 + x] = g[y][x]
    def cell(self, screen, x, y):
        sx, sy = self.pos[screen]
        return ((sy - self.Y0) * 16 + y, (sx - self.X0) * 16 + x)
def at(y, x): return WD.grid[y][x] if 0 <= y < WD.H and 0 <= x < WD.W else None
def open_(y, x): return at(y, x) in (0x00, 0x20, 0x40, 0x60)
def body(y, x): return open_(y, x) and open_(y - 1, x) and at(y, x) != 0x30 and at(y - 1, x) != 0x30
def ground(y, x): return at(y + 1, x) in (0x10, 0x40) or at(y, x) == 0x20 or at(y - 1, x) == 0x20
def water(y, x): return at(y, x) == 0x60

_Y = [177, 177, 175, 173, 171, 170, 168, 166, 164, 162, 161, 159, 157, 156, 154, 153, 151, 150, 149, 147,
      146, 145, 144, 142, 141, 140, 139, 138, 137, 137, 136, 135, 134, 133, 133, 132, 132, 131, 131, 130,
      130, 129, 129, 129, 129, 128, 128, 128, 128, 128, 128, 128, 128, 129, 129, 130, 130, 131, 132, 133,
      134, 136, 137, 138, 140, 142, 143, 145, 147, 149, 151, 154, 156, 159, 161, 164, 166, 169, 171, 174,
      176, 179]                                        # Mesen: Quote's y each frame of a held jump
ARC, _h, _v = [], 0.0, 3.0
for f, yy in enumerate([180, 179] + _Y):
    ARC.append((1.375 * f, 180 - yy))
for f in range(len(ARC), len(ARC) + 60):
    _h -= _v; _v = min(5.0, _v + 0.1); ARC.append((1.375 * f, _h))

LAND = {}
def land(y, x, hold=True):
    key = (y, x, hold)
    if key not in LAND: LAND[key] = _land(y, x, hold)
    return LAND[key]

def _land(y, x, hold=True):
    """fall from (y, x) -> the standing cells he can steer to (empty: death); hold: grab a
    ladder on the way. Air control: one cell sideways for every two fallen (Mesen: 1.375 px a
    frame sideways against 3-5 px a frame of fall)."""
    out, seen, todo = [], set(), [(y, x, 0)]
    while todo:
        y, x, k = todo.pop()
        if (y, x, k) in seen: continue
        seen.add((y, x, k))
        if not body(y, x): continue
        if (ground(y, x) if hold else at(y + 1, x) in (0x10, 0x40)) or water(y, x):
            out.append((y, x)); continue
        if k >= 2:
            for dx in (-1, 1):
                if body(y, x + dx): todo.append((y + 1, x + dx, 0))
        if at(y + 1, x) == 0x30 or at(y + 1, x) is None: continue
        todo.append((y + 1, x, min(k + 1, 2)))
    return out

BOOST_CELLS = 9                                          # 60 frames of fuel at 2.5 px a frame: 150 px
def boost(cy, cx):
    """Booster 2.0 (hack/booster.asm, passive from the start: MM4's Rush Coil/Jet in this hack)
    from an air cell: up to 9 cells up, then sideways with the fuel left; or sideways; or down.
    Straight lines at 2.5 px a frame; the glide after the fuel runs out is not counted."""
    if (cy, cx) in BOOSTED: return []
    BOOSTED.add((cy, cx))
    out = []
    def path(cells):
        for c in cells:
            if not body(*c) and at(*c) != 0x20: return
            if at(*c) == 0x20 or at(c[0] - 1, c[1]) == 0x20: out.append(c)
            out.extend(land(*c))
    for k in range(0, BOOST_CELLS + 1):
        if k and not (body(cy - k, cx) or at(cy - k, cx) == 0x20): break
        if k: out.extend(land(cy - k, cx)); out += [(cy - k, cx)] if at(cy - k, cx) == 0x20 else []
        for d in (-1, 1):
            path([(cy - k, cx + d * m) for m in range(1, BOOST_CELLS - k + 1)])
    path([(cy + m, cx) for m in range(1, BOOST_CELLS + 1)])
    return out

def reach(start):
    seen, q = set(), deque()
    for s0 in land(*start): seen.add(s0); q.append(s0)
    while q:
        y, x = q.popleft()
        nxt = []
        for dx in (-1, 1):                                   # walk (or step off a ledge)
            if body(y, x + dx): nxt.extend(land(y, x + dx))
        if at(y, x) == 0x20 or at(y - 1, x) == 0x20:        # let go of a ladder (MM4: jump)
            nxt.extend(land(y + 1, x, hold=False))
        if at(y, x) == 0x20 or at(y + 1, x) == 0x40:        # ladders
            for dy in (-1, 1):
                if body(y + dy, x) or at(y + dy, x) == 0x20: nxt.extend([(y + dy, x)] if at(y + dy, x) == 0x20 else land(y + dy, x))
        h = 8 if water(y, x) else 3                          # jump (water: Mesen, Quote rose 142 px)
        reach_x = 8 if water(y, x) else 4
        for up in range(1, h + 1):
            if not body(y - up, x) and at(y - up, x) != 0x20: break
            if at(y - up, x) == 0x20 or at(y - up - 1, x) == 0x20: nxt.append((y - up, x))   # grab a ladder in the air
            if BOOSTER and not water(y, x): nxt.extend(boost(y - up, x))
            for dx in (-1, 1):
                for k in range(1, reach_x + 1):
                    if not body(y - up, x + dx * k): break
                    if at(y - up, x + dx * k) == 0x20: nxt.append((y - up, x + dx * k))
                    nxt.extend(land(y - up, x + dx * k))
            nxt.extend(land(y - up, x))
        if not water(y, x):                                  # running jumps on Quote's arc
            for dx in (-1, 1):
                px0, py0 = x * 16 + 8, y * 16 + 15
                for f, (ox, h) in enumerate(ARC[1:]):
                    cy, cx = int(py0 - h) // 16, int(px0 + dx * ox) // 16
                    if not body(cy, cx): break
                    if BOOSTER and f % 4 == 0: nxt.extend(boost(cy, cx))
                    if at(cy, cx) == 0x20: nxt.append((cy, cx))
                    nxt.extend(land(cy, cx))
        if water(y, x) or water(y - 1, x):                  # swimming: re-jumping in water (Mesen)
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if body(y + dy, x + dx): nxt.append((y + dy, x + dx))
        for c in nxt:
            if c and c not in seen: seen.add(c); q.append(c)
    return seen

def draw(path, seen, goal):
    from PIL import Image
    os.makedirs(os.path.dirname(path), exist_ok=True)
    col = {0x00: (0, 0, 0), 0x10: (120, 120, 120), 0x20: (0, 160, 0), 0x40: (0, 220, 0), 0x30: (200, 0, 0), 0x60: (0, 0, 140), None: (40, 0, 40)}
    im = Image.new("RGB", (WD.W, WD.H))
    for y in range(WD.H):
        for x in range(WD.W):
            im.putpixel((x, y), (255, 255, 0) if (y, x) in seen else (255, 0, 255) if (y, x) in goal else col.get(WD.grid[y][x], (90, 60, 0)))
    im.resize((WD.W * 4, WD.H * 4), Image.NEAREST).save(path)

BOOSTER = "--no-booster" not in sys.argv
fails = []
for name in [a for a in sys.argv[1:] if not a.startswith('-')] or STAGES:
    info = STAGES[name]
    WD = World(info)
    LAND.clear(); BOOSTED = set()
    doors = info["doors"]
    spawn = next(WD.cell(0, 8, y) for y in range(1, 15) if body(*WD.cell(0, 8, y)))   # Quote drops in at x 128
    starts = [("spawn", spawn)] + [(f"after door {k}", WD.cell(d["inn"], 3, d["rows"][-1])) for k, d in enumerate(doors)]
    for k, (label, st) in enumerate(starts[:-1]):
        d = doors[k]
        goal = {WD.cell(d["out"], 14, y) for y in d["rows"]} | {WD.cell(d["out"], 13, y) for y in d["rows"]}
        seen = reach(st)
        ok = bool(seen & goal)
        print("PASS" if ok else "FAIL", f"{name}: {label}: door {k} (screen {d['out']}, rows {d['rows']}) reachable ({len(seen)} standing cells)")
        if not ok:
            fails.append((name, label))
            if os.environ.get("REACH_DEBUG"):
                draw(f"build/docrobot/reach_{name}_{k}.png", seen, goal)
                far = max(seen, key=lambda c: (c[1], -c[0]))
                inv = {v: k for k, v in WD.pos.items()}
                sx, sy = far[1] // 16 + WD.X0, far[0] // 16 + WD.Y0
                print("   furthest right standing cell: screen", inv.get((sx, sy)), "col", far[1] % 16, "row", far[0] % 16)
    seen = reach(starts[-1][1])
    print("PASS" if seen else "FAIL", f"{name}: the arena: Quote lands")
    if not seen: fails.append((name, "arena"))
sys.exit(1 if fails else 0)
