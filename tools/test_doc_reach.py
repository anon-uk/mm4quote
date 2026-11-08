"""Static reachability of Doc Robot's stage (tools/doc_mm3_stage.py) on the built ROM's own
collision: from the stage's spawn, and from the far side of each door, Quote can reach the next
door. An approximation of Quote's movement, generous only where noted:
  - Quote is 2 cells tall; he stands on solid ground or a ladder top, or holds a ladder;
  - walking left/right; falling straight down; climbing ladders up and down;
  - a jump rises up to 3 cells and then moves up to 4 cells sideways at any height (in water 8 and 8:
    Quote's Cave Story water jump rose 142 px in Mesen; the sideways reach there is an estimate)
    it reached, if every cell on that path is open (no diagonal corner cutting); a ladder can be
    grabbed in the air (MM4);
  - in water he swims in any direction (a new jump press works mid-water: Mesen, held presses
    carried him from the pool floor to its surface);
  - spikes ($30) and the bottom of a room are deadly; the stage's screens are laid out by its
    room table (MM4's rules), so vertical room changes connect to the screen above/below.
It proves the terrain is not closed off (a shutter, a slide-only gap, a missing ledge), not that
a jump is easy. Mesen checks the doors themselves: tools/verify_doc_joins.py.
    python3 -I tools/test_doc_reach.py
"""
import json, os, sys
from collections import deque
sys.path.insert(0, os.path.dirname(__file__))
from verify_doc_joins import collision

ROM = open("build/mm4quote.nes", "rb").read()
STAGE = json.load(open("hack/gen/docrobot_stage.json"))
FLAGS = STAGE.get("flags")
rooms = STAGE["rooms"]

def layout():
    """global screen -> (x, y) in screens (MM4: $80 enter up, $40 enter down, else right;
    later screens: $20 right, $40 down, else up)"""
    pos, x, y, s = {}, 0, 0, 0
    for r, (_, scr) in enumerate(rooms):
        f = FLAGS[r]
        for k in range(len(scr)):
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

pos = layout()
X0 = min(p[0] for p in pos.values()); Y0 = min(p[1] for p in pos.values())
W = (max(p[0] for p in pos.values()) - X0 + 1) * 16; H = (max(p[1] for p in pos.values()) - Y0 + 1) * 16
grid = [[None] * W for _ in range(H)]
for s, (sx, sy) in pos.items():
    g = collision(ROM, s)
    for y in range(16):
        for x in range(16):
            grid[(sy - Y0) * 16 + y][(sx - X0) * 16 + x] = g[y][x]
def at(y, x): return grid[y][x] if 0 <= y < H and 0 <= x < W else None
def open_(y, x): return at(y, x) in (0x00, 0x20, 0x40, 0x60)
def body(y, x): return open_(y, x) and open_(y - 1, x) and at(y, x) != 0x30 and at(y - 1, x) != 0x30
def ground(y, x): return at(y + 1, x) in (0x10, 0x40) or at(y, x) == 0x20 or at(y - 1, x) == 0x20
def water(y, x): return at(y, x) == 0x60

def land(y, x):
    """fall from (y, x) -> standing cell or None (death)"""
    while True:
        if not body(y, x): return None
        if ground(y, x) or water(y, x): return (y, x)
        if at(y + 1, x) == 0x30 or at(y + 1, x) is None: return None
        y += 1

def reach(start):
    seen, q = set(), deque()
    s0 = land(*start)
    if s0: seen.add(s0); q.append(s0)
    while q:
        y, x = q.popleft()
        nxt = []
        for dx in (-1, 1):                                   # walk (or step off a ledge)
            if body(y, x + dx): nxt.append(land(y, x + dx))
        if at(y, x) == 0x20 or at(y + 1, x) == 0x40:        # ladders
            for dy in (-1, 1):
                if body(y + dy, x) or at(y + dy, x) == 0x20: nxt.append((y + dy, x) if at(y + dy, x) == 0x20 else land(y + dy, x))
        h = 8 if water(y, x) else 3                          # jump (water: Mesen, Quote rose 142 px)
        reach_x = 8 if water(y, x) else 4
        for up in range(1, h + 1):
            if not body(y - up, x) and at(y - up, x) != 0x20: break
            if at(y - up, x) == 0x20 or at(y - up - 1, x) == 0x20: nxt.append((y - up, x))   # grab a ladder in the air
            for dx in (-1, 1):
                for k in range(1, reach_x + 1):
                    if not body(y - up, x + dx * k): break
                    if at(y - up, x + dx * k) == 0x20: nxt.append((y - up, x + dx * k))
                    nxt.append(land(y - up, x + dx * k))
            nxt.append(land(y - up, x))
        if water(y, x) or water(y - 1, x):                  # swimming: re-jumping in water (Mesen)
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if body(y + dy, x + dx): nxt.append((y + dy, x + dx))
        for c in nxt:
            if c and c not in seen: seen.add(c); q.append(c)
    return seen

def cell(screen, x, y):
    sx, sy = pos[screen]
    return ((sy - Y0) * 16 + y, (sx - X0) * 16 + x)

fails = []
starts = [("spawn", cell(0, 8, 2))] + [(f"after door {k}", cell(d["inn"], 3, d["rows"][-1])) for k, d in enumerate(STAGE["doors"])]
for k, (label, st) in enumerate(starts[:-1]):
    d = STAGE["doors"][k]
    goal = {cell(d["out"], 14, y) for y in d["rows"]} | {cell(d["out"], 13, y) for y in d["rows"]}
    seen = reach(st)
    ok = bool(seen & goal)
    print("PASS" if ok else "FAIL", f"{label}: door {k} (screen {d['out']}, rows {d['rows']}) reachable ({len(seen)} standing cells)")
    if not ok:
        fails.append(label)
        if os.environ.get("REACH_DEBUG"):
            far = max(seen, key=lambda c: (c[1], -c[0]))
            inv = {v: k for k, v in pos.items()}
            sx, sy = far[1] // 16 + X0, far[0] // 16 + Y0
            print("   furthest right standing cell: screen", inv.get((sx, sy)), "col", far[1] % 16, "row", far[0] % 16)
seen = reach(starts[-1][1])
print("PASS" if seen else "FAIL", "the arena: Quote lands")
sys.exit(1 if fails else 0)
