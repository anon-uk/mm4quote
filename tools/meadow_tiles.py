"""Original meadow tileset for stage 2 (Shovel Knight's stage): every pixel is drawn here, in code or as text.
No pixels, shapes or palettes are taken from assets/plains/, from the earlier Plains art or from any other game.
Names, palettes and rules: docs/MEADOW_TILES.md.

  TILES['out'|'cave'][name] -> (palette 0-3, 16x16 array of colour indices 0-3)
  PAL['out'|'cave']         -> four (colour 1, colour 2, colour 3); colour 0 is $0F everywhere, as in every MM4 palette
  backdrop(landmarks)       -> (img 256x256, pal 16x16) of the outdoor scenery, seamless sideways
  cave_backdrop()           -> the same for caves
  compose(rows, set, ...)   -> (img, pal) of a screen from its cells (see CELLS), picking edges by the neighbours
  water_phase(k)            -> the waterfall's four patterns in phase k of 8 (2 px each)

    python3 -I tools/meadow_tiles.py [picture directory]      prints the pattern counts, checks every rule
"""
import math, os, sys
import numpy as np

SKY, CREAM, HAZE, LIME, LEAF, GREY, GRASS, CLAY, OCHRE = 0x31, 0x37, 0x22, 0x39, 0x29, 0x00, 0x1A, 0x17, 0x27
# colour 1 is the sky in every outdoor palette but the ground's, so a cloud, a tree or a stone can end inside a cell
PAL = {"out":  [(SKY, CREAM, HAZE), (SKY, LIME, LEAF), (GRASS, CLAY, OCHRE), (SKY, CREAM, GREY)],
       "cave": [(0x31, 0x21, 0x11), (0x37, 0x17, 0x07), (0x10, 0x37, 0x00), (0x13, 0x03, 0x02)]}
AIR, FOLIAGE, EARTH, STONE = range(4)                   # outdoor palettes
CWATER, CROCK, CSTONE, CDEEP = range(4)                 # cave palettes
W = 256

def art(s, w=16):
    rows = [r.strip() for r in s.strip().split("\n")]
    assert all(len(r) == w for r in rows), [(i, len(r)) for i, r in enumerate(rows) if len(r) != w]
    return np.array([[0 if c == "." else int(c) for c in r] for r in rows], np.uint8)

def noise(x, y, k=0):                                   # a fixed scatter, the same on every machine
    n = (x * 374761393 + y * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = ((n ^ n >> 13) * 1274126177) & 0xFFFFFFFF
    return ((n ^ n >> 16) & 0xFFFF) / 65536

# ---------------------------------------------------------------- ground: grass over layered clay
# strata: ochre seams that wander a pixel or two; they meet at every tile border (heights 3 and 11 at x = 0 and 15)
def seams(q, a, b, dots=()):
    for x in range(16):
        q[a[x], x] = 3
        if b: q[b[x], x] = 3
    for x, y, s in dots: pebble(q, x, y, s)
    return q

def pebble(q, x, y, s):
    shape = {1: ["33", "33"], 2: [".33.", "3333", "3323", ".22."], 3: [".333..", "33333.", "333332", "333322", ".3222."]}[s]
    for j, r in enumerate(shape):
        for i, c in enumerate(r):
            if c != "." and 0 <= y + j < 16 and 0 <= x + i < 16: q[y + j, x + i] = int(c)
    for i in range(len(shape[0])):                      # its shadow
        y2 = y + len(shape)
        if y2 < 16 and x + i < 16 and s > 1 and 0 < i: q[y2, x + i] = 0

def root(q, pts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for t in range(n + 1): q[round(y0 + (y1 - y0) * t / n), round(x0 + (x1 - x0) * t / n)] = 0

def soil(k):
    q = np.full((16, 16), 2, np.uint8)
    A = [[3,3,3,3,4,4,4,4,4,4,4,4,3,3,3,3], [3,3,3,2,2,2,2,2,3,3,3,3,3,3,3,3], [3,3,3,3,3,3,4,4,5,5,5,4,4,4,3,3], [3,3,3,3,3,3,3,3,3,2,2,2,2,3,3,3]][k]
    B = [[11,11,11,11,11,10,10,10,10,10,10,11,11,11,11,11], [11,11,12,12,12,12,12,11,11,11,11,11,11,11,11,11],
         [11,11,11,11,11,11,11,11,11,12,12,12,12,12,11,11], [11,11,11,10,10,10,11,11,11,11,11,11,11,11,11,11]][k]
    seams(q, A, B)
    if k == 1: pebble(q, 5, 5, 3)
    if k == 2: pebble(q, 2, 13, 1); pebble(q, 11, 7, 1)
    if k == 3: root(q, [(9, 4), (8, 6), (9, 8), (7, 10)]); root(q, [(9, 8), (11, 9)]); pebble(q, 2, 6, 1)
    # breaks in the seams, off the borders
    for x in {0: (6, 7, 13), 1: (3, 12), 2: (4, 10, 11), 3: (5, 6, 12)}[k]: q[A[x], x] = 2
    for x in {0: (3, 9), 1: (8, 9), 2: (6, 13), 3: (2, 9, 10)}[k]: q[B[x], x] = 2
    return q

SIDE = [2, 1, 1, 1, 2, 2, 1, 1, 2, 2, 2, 1, 1, 1, 2, 2]  # how far the soil's side stands in from the cell's edge
def side(q, right=False):
    """a side: a dark line following SIDE, a lit rim (left) or a shaded one (right); outside it the cell is dark"""
    q = q.copy()
    for y in range(16):
        d = SIDE[y] - 1
        c = [0] * (d + 1) + ([3, 3] if not right else [2, 2])
        for i, v in enumerate(c): q[y, 15 - i if right else i] = v
        if right: q[y, 15 - d - 1] = 2
    return q

def under(q):
    q = q.copy(); depth = [3, 3, 2, 1, 1, 2, 2, 3, 3, 2, 1, 1, 1, 2, 3, 3]
    for x in range(16):
        for y in range(16 - depth[x], 16): q[y, x] = 0
        q[15 - depth[x], x] = 2; q[14 - depth[x], x] = 2
    return q

# the turf hangs in broad rounded lobes; one long, two short a tile. 1 = grass; the lobes' underside is a clay line
TURF = [6, 7, 7, 7, 6, 4, 5, 5, 5, 4, 6, 8, 8, 8, 7, 5]
def turf(q, tops=0):
    q = q.copy()
    for x in range(16):
        q[:TURF[x], x] = 1
        q[TURF[x], x] = 0                               # one clean shadow line under the lobe
        q[TURF[x] + 1, x] = 2
    for x, y in ((2, 3), (3, 4), (7, 2), (12, 4), (13, 5), (11, 3)): q[y, x] = 3 if False else 1
    q[0, :] = 3                                         # late sun along the top
    for x in (4, 5, 9, 14): q[1, x] = 3
    return q

def cap_end(q, right=False, end=False):
    """the turf's rounded end: a lobe turning down the side"""
    q = q.copy(); f = (lambda x: 15 - x) if right else (lambda x: x)
    for y in range(16):
        d = SIDE[y] - 1
        if y < 9: d = {0: 2, 1: 1}.get(y, 0)
        if y < 9:
            for i in range(d): q[y, f(i)] = 0
            q[y, f(d)] = 0 if y else 0
            for i in range(d + 1, 4 if y < 8 else 3): q[y, f(i)] = 1 if y else 3
        if y == 1: q[y, f(2)] = 3
    for i, y in ((1, 9), (2, 9), (3, 8)): q[y, f(i)] = 0
    return q

def ledge(left, right):
    """a floating turf ledge, one cell high"""
    q = under(turf(soil(1 if left == right else 0)))
    if left: q = side_low(cap_end(q), False)
    if right: q = side_low(cap_end(q, True), True)
    return q

def side_low(q, right):
    f = (lambda x: 15 - x) if right else (lambda x: x)
    for y in range(9, 16):
        d = SIDE[y] if y < 13 else SIDE[y] + (y - 12) * 2 - 1
        for i in range(min(16, d)): q[y, f(i)] = 0
        if d < 15 and q[y, f(d)]: q[y, f(d)] = 2 if right else 3
    return q

# ---------------------------------------------------------------- wood, spikes, gate
PLANK = art("""
    3333333333333333
    2222222222222222
    2223222222232222
    2222222222222222
    0000000000000000
    .220........022.
    .2220......0222.
    ..2220....0222..
    ...000....000...
    ................
    ................
    ................
    ................
    ................
    ................
    ................""")
LADDER = art("""
    .320........320.
    .320........320.
    .32333333333320.
    .32222222222220.
    .320........320.
    .320........320.
    .320........320.
    .320........320.
    .320........320.
    .320........320.
    .32333333333320.
    .32222222222220.
    .320........320.
    .320........320.
    .320........320.
    .320........320.""")
LADDER_TOP = art("""
    3333333333333333
    3222222222222223
    2222222222222222
    0000000000000000
    .320........320.
    .320........320.
    .320........320.
    .32333333333320.
    .32222222222220.
    .320........320.
    .320........320.
    .320........320.
    .320........320.
    .320........320.
    .32333333333320.
    .32222222222220.""")
# sharpened stakes in a stone trough: 2 cream, 3 grey, 0 outline (palette STONE / CSTONE)
SPIKES = art("""
    ...0.......0....
    ..020.....020...
    ..020.....020...
    ..0230....0230..
    .02230...02230..
    .02230...02230..
    .022330..022330.
    0222330.0222330.
    0222330.0222330.
    02223330222233.0
    22223330222233.0
    2222333.222233.0
    0000000000000000
    2222222322222223
    3333333033333330
    0000000000000000""")
GATE = art("""
    0333333003333330
    0322222003222220
    0322322003223220
    0322322003223220
    0322322003223220
    0322222003222220
    0322222003222220
    0322222003222220
    0322232003222320
    0322232003222320
    0322232003222320
    0322222003222220
    3333333333333333
    2222222222222222
    0000000000000000
    0322222003222220""")

# ---------------------------------------------------------------- the ruin: big limestone blocks (0 joints, 2 cream, 3 grey)
def ruin_wall(k=0):
    q = np.full((16, 16), 2, np.uint8)
    q[7, :] = 0; q[15, :] = 0
    for y0, x in ((0, 5), (8, 13)):
        q[y0:y0 + 7, x] = 0
        for y in range(y0, y0 + 7): q[y, (x - 1) % 16] = 3       # shaded right end
    for y in (6, 14): q[y, :][q[y, :] == 2] = 3
    for x, y in {0: ((9, 2), (10, 2), (2, 10), (3, 11)), 1: ((1, 3), (2, 3), (8, 11), (9, 11), (10, 12)), 2: ()}[k]: q[y, x] = 3
    if k == 1: q[1, 11] = q[2, 11] = q[3, 12] = q[4, 12] = 0     # a crack
    return q

def ruin_top():
    q = ruin_wall(0); q[0, :] = 0; q[1:4, :] = 2; q[4, :] = 3; q[5, :] = 0; q[6, :] = 3
    q[1:5, 10] = 0
    return q

def pillar(kind):
    q = np.ones((16, 16), np.uint8)
    for y in range(16):
        q[y, 2:14] = [0, 2, 2, 3, 2, 2, 2, 3, 2, 2, 3, 0]
    if kind == "top":
        q[:, :] = 1; q[0:5, :] = 2; q[0, :] = 0; q[4, :] = 3; q[5, :] = 0; q[1:5, 0] = 0; q[1:5, 15] = 0
        for y in range(6, 16): q[y, 2:14] = [0, 2, 2, 3, 2, 2, 2, 3, 2, 2, 3, 0]
        q[6, 2:14] = [0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0]
    if kind == "base":
        q[10, :] = 0; q[11:15, :] = 2; q[14, :] = 3; q[15, :] = 0; q[10:16, 0] = 0; q[10:16, 15] = 0
    return q

def arch(right=False):
    """the springing of an arch: stone above a quarter circle, open below"""
    q = ruin_wall(2)
    for y in range(16):
        for x in range(16):
            r = math.hypot(15.5 - x, 17 - y)
            if r < 11: q[y, x] = 1
            elif r < 12: q[y, x] = 0
            elif r < 15.5: q[y, x] = 2 if (math.atan2(17 - y, 15.5 - x) / (math.pi / 2) * 5) % 1 > .18 else 0
            elif r < 16.5: q[y, x] = 0
    return q[:, ::-1] if right else q

def window():
    q = ruin_wall(2)
    for y in range(16):
        for x in range(16):
            d = max(abs(x - 7.5) - 4, 0) if y >= 6 else math.hypot(x - 7.5, y - 6) - 4
            if y >= 14: continue
            if d <= 0: q[y, x] = 1
            elif d <= 1: q[y, x] = 0
            elif d <= 2: q[y, x] = 3
    q[14, 2:14] = 2
    return q

LEAFSHAPE = [".22.", "2223", "2233", ".33."]
def ivy(kind="wall"):
    """ivy (palette FOLIAGE). wall: thick leaves, a little dark between them; hang: strands with the sky (colour 1) round them"""
    q = np.full((16, 16), 0 if kind == "wall" else 1, np.uint8)
    P = [(0, 0), (5, 1), (10, 0), (13, 3), (3, 4), (8, 4), (0, 7), (5, 8), (11, 7), (14, 10), (2, 11), (8, 11), (5, 13), (12, 13)]
    if kind == "hang": P = [(0, 0), (4, 0), (8, 0), (12, 0), (2, 2), (10, 2), (0, 4), (6, 3), (11, 5), (13, 3), (1, 7), (12, 8), (6, 6), (0, 10), (13, 11)]
    for x, y in P:
        for j, r in enumerate(LEAFSHAPE):
            for i, c in enumerate(r):
                if c != "." and (kind == "wall" or y + j < 16): q[(y + j) % 16, (x + i) % 16] = int(c)
        if kind == "wall": q[(y + 4) % 16, (x + 1) % 16] = 0
    return q

def pit(k):
    """a drop: the far wall's soil sinking into the dark (0: its top cell, 1: the next)"""
    q = np.zeros((16, 16), np.uint8)
    for y in range(16):
        for x in range(16):
            if (y + 16 * k) / 26 < BAYER[y % 4][x % 4] / 16 + .04: q[y, x] = 2
    if k == 0: q[0] = 0; q[1] = 0
    return q

# ---------------------------------------------------------------- water
def flow(k=0):
    """falling water, 16 px long and seamless in both directions; phase k moves it down 2k px"""
    q = np.zeros((16, 16), np.uint8)
    LEN = [(0, 0, 9), (1, 3, 5), (2, 9, 8), (3, 12, 6), (4, 1, 10), (5, 6, 4), (6, 14, 7), (7, 2, 6), (8, 8, 9), (9, 11, 5), (10, 4, 9), (11, 0, 5), (12, 7, 8), (13, 13, 8), (14, 5, 6), (15, 10, 7)]
    q[:] = 3
    for x, y, n in LEN:
        for i in range(n): q[(y + i) % 16, x] = 1 if i < n - 2 else 1
        q[(y + n) % 16, x] = 2 if x % 3 == 0 else 1
    return np.roll(q, 2 * k, axis=0)

def water_phase(k): return flow(k)

def flow_edge(right=False):
    q = flow()
    for y in range(16):
        d = [1, 1, 2, 2, 2, 1, 1, 1, 2, 3, 3, 2, 2, 1, 1, 1][y]
        for i in range(d): q[y, 15 - i if right else i] = 1
    return q

def pool(k=0):
    q = np.full((16, 16), 3, np.uint8)
    if k == 0:                                          # surface: a bright rim, long ripples
        q[0, :] = 2; q[1, :] = 1; q[2, :] = [1, 1, 1, 3, 3, 3, 3, 1, 1, 1, 1, 3, 3, 3, 1, 1]
        q[5, 2:7] = 1; q[8, 9:15] = 1; q[12, 0:4] = 1; q[12, 13:] = 1
    else: q[4, 8:12] = 1; q[10, 1:5] = 1
    return q

def foam():
    """where the fall meets the pool"""
    q = pool(0); top = [2, 1, 0, 0, 1, 3, 2, 1, 0, 1, 2, 3, 1, 0, 0, 1]; low = [7, 8, 8, 9, 8, 6, 7, 8, 9, 9, 7, 5, 7, 9, 8, 8]
    for x in range(16):
        q[:top[x], x] = 3; q[top[x]:low[x], x] = 1; q[low[x], x] = 2
        if x % 5 == 2: q[top[x] + 3, x] = 3; q[top[x] + 4, x] = 2
    return q

REEDS = art("""
    1111111111111111
    1111111311111111
    1111113331111111
    1113113331111111
    1133313331113111
    1133313331133311
    1133311311133311
    1133311311133311
    1113111311133311
    1113131311113111
    1113331312113111
    1113231322113131
    1213231332123331
    1223231332223231
    2223233332232233
    2323233232232232""")

TUFT = art("""
    1111111111111111
    1111111111111111
    1111111111111111
    1111111111111111
    1111111111111111
    1111111111111111
    1111111111111111
    1111113111111111
    1111113111111111
    1131113311113111
    1133113311133111
    1113313313133111
    1312333313331131
    1332333233331331
    1333333233333311
    3333233332333333""")

# ---------------------------------------------------------------- the cave: slabs of slate-brown clay, lit from above
def rock():
    """inside: calm, a few slab joints"""
    return np.full((16, 16), 3, np.uint8)

def rock_inner(k):
    q = rock()
    for x in range(16):
        q[[4, 4, 4, 5, 5, 5, 5, 5, 4, 4, 3, 3, 3, 4, 4, 4][x], x] = 0
        q[[12, 12, 12, 12, 11, 11, 11, 12, 12, 13, 13, 13, 13, 12, 12, 12][x], x] = 0
    j = {0: (6, 11), 1: (12, 3)}[k]
    for y in range(6, 11): q[y, j[0]] = 0
    for y in (13, 14, 15, 0, 1, 2): q[y, j[1]] = 0
    return q

ROCKTOP = [2, 2, 1, 1, 1, 1, 2, 2, 2, 1, 1, 2, 2, 3, 3, 2]
def rock_floor(k=0):
    q = rock_inner(k); q[:7, :] = 3
    q[0, :] = 1; q[1, :] = 2
    for x in range(16):
        n = [5, 5, 4, 3, 3, 4, 5, 6, 6, 5, 4, 4, 5, 5, 4, 5][x] - k * (x % 5 == 2)
        q[2:n, x] = 2; q[n, x] = 0
    for x, y in ((3, 2), (4, 2), (10, 2), (11, 2), (7, 3), (13, 3)): q[y, x] = 1 if k == 0 else 2
    return q

def rock_ceiling():
    q = rock_inner(0); d = [2, 3, 4, 3, 2, 1, 1, 2, 3, 5, 6, 5, 3, 2, 1, 1]
    for x in range(16):
        q[15 - d[x]:, x] = 0; q[13 - d[x]:15 - d[x], x] = 2; q[12 - d[x], x] = 3
    return q

def rock_side(q, right=False):
    q = q.copy()
    for y in range(16):
        d = [1, 1, 2, 2, 1, 0, 0, 1, 1, 2, 2, 2, 1, 1, 0, 1][y]
        for i in range(d): q[y, 15 - i if right else i] = 0
        for i in range(d, d + 3): q[y, 15 - i if right else i] = (1 if i == d and y % 7 < 4 else 2) if not right else 2
        q[y, 15 - d - 3 if right else d + 3] = 0 if y % 8 == 4 else 3
    return q

def rock_corner(q, right, bottom=False):
    q = rock_side(q, right); f = (lambda x: 15 - x) if right else (lambda x: x)
    cut = [3, 2, 1, 0] if not bottom else []
    for y, n in enumerate(cut):
        for i in range(n): q[y, f(i)] = 0
    if not bottom:
        for y in range(1, 5): q[y, f(max(3 - y, 0) + 0)] = 1
        q[0, f(3)] = 1
    else:
        for y in range(9, 16):
            for i in range(max(0, (y - 10) * 2 - 1)): q[y, f(i)] = 0
    return q

def cave_deep(k):
    """old masonry half sunk in the dark: colour 3 blocks, joints black"""
    q = np.full((16, 16), 3, np.uint8); q[7, :] = 0; q[15, :] = 0; q[:7, 7] = 0; q[8:15, 15] = 0
    q[0, :][q[0, :] == 3] = 2; q[8, :][q[8, :] == 3] = 2
    if k: q = np.where(np.add.outer(np.arange(16), np.arange(16)) % 2 == 1, q, 0).astype(np.uint8)
    return q

# low, round river stones: nothing tall or pointed that would look like a hazard (its name stays "crystal", also "pebbles")
PEBBLES = art("""
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    .....2222.......
    ....221122......
    ...22111223.222.
    .22322222332112.
    2212322233322223
    2222333333322233""")

# ---------------------------------------------------------------- the outdoor scenery: a canvas of (palette, colour) pixels
class Canvas:
    def __init__(s, h=256):
        s.q = np.ones((h, W), np.uint8); s.p = np.full((h, W), 255, np.uint8)
    def put(s, x, y, pal, c):
        if 0 <= y < s.q.shape[0]: s.q[y, x % W] = c; s.p[y, x % W] = 255 if c == 1 and pal != EARTH else pal
    def cells(s):
        """one palette a cell: the strongest wins and the others' pixels become sky; -> img, pal, what was lost"""
        h = s.q.shape[0]; pal = np.zeros((h // 16, 16), np.uint8); lost = {}
        for r in range(h // 16):
            for c in range(16):
                sl = (slice(r * 16, r * 16 + 16), slice(c * 16, c * 16 + 16)); p = s.p[sl]; use = [int((p == k).sum()) for k in range(4)]
                best = int(np.argmax(use)); pal[r, c] = best
                bad = (p != best) & (p != 255)
                if bad.any(): lost[r, c] = use; s.q[sl][bad] = 1
        return s.q, pal, lost

def cloud(cv, x0, y0, bumps):
    """rounded heaps on a flat, shaded base"""
    X0 = min(x - r for x, r in bumps); X1 = max(x + r for x, r in bumps)
    for x in range(X0, X1 + 1):
        top = max((math.sqrt(max(0, r * r - (x - bx) ** 2)) * .8 for bx, r in bumps), default=0)
        for i in range(int(top)):
            y = y0 - i
            cv.put(x0 + x, y, AIR, 3 if i < min(top - 1, 2.6 + 1.2 * math.sin(x * .33)) else 2)
        # shade at the left foot of each heap (the sun is low on the right)
    for bx, r in bumps[1:]:
        for t in range(6, 16):
            a = math.radians(180 - t * 5); x = round(bx + (r - 2) * math.cos(a)); y = round((r - 2) * math.sin(a) * .8)
            if 3 < y: cv.put(x0 + x, y0 - y, AIR, 3)

def ridge(x, waves, base): return base + sum(a * math.sin(2 * math.pi * k * x / W + f) for a, k, f in waves)

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
def tree(cv, x0, foot, r, squash=.9):
    """a broadleaf: overlapping balls of leaves, lit from the right"""
    cy = foot - r * 1.55; balls = [(-.55, .25, .55), (.55, .22, .55), (0, -.35, .68), (-.3, .45, .5), (.35, .48, .5), (0, .1, .7)]
    for y in range(int(foot - r * .9), foot):           # trunk
        w = 2 + (foot - y < 4) + (foot - y < 2)
        for x in range(-w, w): cv.put(x0 + x, y, FOLIAGE, 3)
    for bx, by, br in balls:
        X, Y, R = x0 + bx * r, cy + by * r * squash, br * r
        for y in range(int(Y - R) - 1, int(Y + R) + 2):
            for x in range(int(X - R) - 1, int(X + R) + 2):
                d = math.hypot(x - X, (y - Y) / squash) / R
                bite = .06 * math.sin(math.atan2(y - Y, x - X) * 7 + bx * 9)
                if d > 1 + bite: continue
                light = (x - X) / R * .55 - (y - Y) / R * .75
                cv.put(x, y, FOLIAGE, 2 if light > .12 + BAYER[y % 4][x % 4] / 45 else 3)

def standing_stone(cv, x0, foot, w, h, lean=0):
    for i in range(h):
        t = i / h; hw = w / 2 * (1 - .28 * t ** 3 - (.5 * max(0, t - .86) / .14))
        cx = x0 + lean * t
        for x in range(round(cx - hw), round(cx + hw)):
            e = (x - (cx - hw)) / (2 * hw)
            c = 3 if e < .34 + .08 * math.sin(i * .7) else 2
            if x == round(cx - hw) or x == round(cx + hw) - 1 or i == h - 1: c = 0
            cv.put(x, foot - 1 - i, STONE, c)
    for i, x in ((h // 3, 1), (h // 3 + 1, 2), (h // 2, 0), (h // 2 + 3, 2)): cv.put(round(x0 + x), foot - 1 - i, STONE, 3)

def trilithon(cv, x0, foot):
    """two uprights and a lintel"""
    standing_stone(cv, x0 - 13, foot, 11, 38); standing_stone(cv, x0 + 13, foot, 11, 38)
    for y in range(foot - 47, foot - 36):
        for x in range(x0 - 23, x0 + 23):
            edge = y in (foot - 47, foot - 37) or x in (x0 - 23, x0 + 22)
            if (y == foot - 47 and x in (x0 - 23, x0 + 22)): continue
            cv.put(x, y, STONE, 0 if edge else 3 if y > foot - 41 else 2)

def windmill(cv, x0, foot, turn=20):
    """a white tower mill with a rounded cap and lattice sails"""
    H = 62
    for i in range(H):
        hw = 12 - 5 * i / H
        for x in range(round(x0 - hw), round(x0 + hw) + 1):
            e = (x - x0 + hw) / (2 * hw); c = 3 if e < .3 or (i % 16 == 15 and e < .75) else 2
            if x in (round(x0 - hw), round(x0 + hw)): c = 0
            cv.put(x, foot - 1 - i, STONE, c)
    for y in range(9):                                  # cap
        hw = math.sqrt(max(0, 81 - (y + .5) ** 2))
        for x in range(round(-hw), round(hw) + 1): cv.put(x0 + x, foot - H - 1 - y, STONE, 0 if abs(x) >= round(hw) or y == 0 else 3)
    for y in range(12):                                 # door
        for x in range(-3, 4):
            if y < 9 or abs(x) < 3 - (y - 9): cv.put(x0 + x, foot - 1 - y, STONE, 0)
    for y in range(4):
        for x in (-1, 0, 1): cv.put(x0 + x, foot - 34 - y, STONE, 0)
    hx, hy = x0, foot - H + 1
    for s in range(4):
        a = math.radians(turn + 90 * s); ux, uy = math.cos(a), math.sin(a); nx, ny = -uy, ux
        for t2 in range(0, 2 * 36):
            t = t2 / 2
            for w2 in range(-1, 15):
                w = w2 / 2
                if t < 9 and w > 0: continue
                x, y = round(hx + ux * t + nx * w), round(hy + uy * t + ny * w)
                bar = w2 <= 0 or w2 >= 13 or int(t - 9) % 6 == 0 or t > 35
                cv.put(x, y, STONE, 0 if bar else 2)
    for x, y in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)): cv.put(hx + x, hy + y, STONE, 2)

FOOT = 143                                              # the far downs end behind the near rise, which starts at this row
# (centre, half width, height, sharpness)
WIDE = [(112, 34, 20, 2), (150, 40, 36, 1.9), (180, 24, 14, 2)]
DOWNS = {"trees": WIDE, "plain": WIDE, "mill": [(97, 18, 13, 2.2), (218, 26, 17, 2.2)], "stones": [(96, 15, 11, 2.2)]}
def dome(x, cx, hw, h, k):
    t = abs(x - cx) / hw
    return 0 if t >= 1 else h * (1 - t ** k) ** 1.1 + (1.2 * math.sin(x * .37) if t < .8 else 0)

MEADOW = 144                                            # the near meadow's rows start here: cells below are all FOLIAGE
def backdrop(landmark="trees"):
    """landmark: 'trees', 'mill', 'stones' or 'plain'. All share the edges, clouds and meadow, so a room can mix them."""
    cv = Canvas()
    cloud(cv, 44, 56, [(-34, 9), (-16, 19), (8, 26), (32, 17), (50, 9)])
    cloud(cv, 168, 30, [(-22, 8), (-4, 16), (18, 11), (31, 8)])
    cloud(cv, 217, 78, [(-32, 8), (-14, 15), (8, 20), (28, 11)])
    for x in range(W):                                  # far downs in the gaps between trees and landmarks, so no cell needs two palettes
        h = max((dome(x, *d) for d in DOWNS[landmark]), default=0)
        for i in range(int(h)):
            y = FOOT - i; lit = i > h - 3 and dome(x + 2, *max(DOWNS[landmark], key=lambda d: dome(x, *d))) < h
            c = 2 if lit else 3
            cv.put(x, y, AIR, c)
    for x in range(W):                                  # the near rise
        top = MEADOW + max(0, 5 * math.sin(2 * math.pi * (x - 84) / W + math.pi) + 2.2 * math.sin(4 * math.pi * (x - 84) / W))
        for y in range(int(top), 256):
            c = 3 if y - top < 1 or (y - top < 5 and noise(x // 2, int(y - top), 3) < .25) else 2
            cv.put(x, y, FOLIAGE, c)
    if landmark != "plain":
        trees = {"trees": [(24, 152, 23), (56, 152, 15), (232, 152, 23)], "mill": [(24, 152, 23), (56, 152, 15)], "stones": [(24, 152, 23), (232, 152, 15)]}[landmark]
        for t in trees: tree(cv, *t)
        if landmark == "mill": windmill(cv, 152, MEADOW)
        if landmark == "stones":
            trilithon(cv, 168, MEADOW)
            for x, w, h, lean in ((121, 14, 38, 1), (139, 10, 22, -1), (200, 11, 27, -1)): standing_stone(cv, x, MEADOW, w, h, lean)
    q, p, lost = cv.cells()
    field = FIELD
    for y in range(FIELD0, 256):                    # the field
        for x in range(W): q[y, x] = field[y - FIELD0, x % 128]
    p[FIELD0 // 16:] = FOLIAGE
    backdrop.lost = lost
    return q, p

FIELD0 = 160
def _field():
    """128 x 96: soft folds in the land, a few grass strokes, small patches of pale blue flowers"""
    q = np.full((96, 128), 2, np.uint8)
    for y0, a, f, n, x0, x1 in ((12, 5, 0, 6, 0, 128), (46, 6, 2.4, 7, 16, 100)):
        for x in range(x0, x1):
            top = y0 + a * math.sin(2 * math.pi * x / 128 + f); fade = min(1, (x - x0) / 24, (x1 - x) / 24) if x1 - x0 < 128 else 1
            for i in range(n):
                if BAYER[int(top + i) % 4][x % 4] / 16 > (i + 1.5) / n + 1 - fade: q[int(top) + i, x] = 3
    for x, y in ((9, 32), (100, 30), (62, 72), (112, 60)):  # strokes
        for i, j in ((0, 0), (0, 1), (2, -1), (2, 0), (2, 1), (4, 1)): q[y + j, (x + i) % 128] = 3
    for x, y in ((36, 34), (41, 37), (33, 39), (82, 70), (88, 68), (86, 74)):        # flowers
        q[y, x] = q[y, x + 1] = q[y + 1, x] = q[y + 1, x + 1] = 1; q[y + 2, x] = 3; q[y + 3, x + 1] = 3
    return q
FIELD = _field()

def cave_backdrop():
    """darkness, with an old colonnade standing back in it"""
    q = np.zeros((256, W), np.uint8); p = np.full((16, 16), CDEEP, np.uint8)
    cx = 128
    for y in range(64, 200):
        for x in range(cx - 40, cx + 40):
            d = math.hypot(x - cx + .5, y - 112) if y < 112 else abs(x - cx + .5)
            if 28 <= d < 40:
                joint = (y % 16 == 15) if y >= 112 else (math.degrees(math.atan2(112 - y, x - cx + .5)) % 22.5 < 2.2)
                if joint or (y > 136 and (y - 136) / 56 > BAYER[y % 4][x % 4] / 16): continue
                if d < 30 or (x + y) % 2 == 0 and d < 39: q[y, x] = 2      # every other pixel: far off and dim
    return q, p

# ---------------------------------------------------------------- the named tiles
BEAM = {}                                               # with colour 4 for "pale blue, not see-through"
def _sets():
    o, s = {}, soil
    def add(n, p, q): o[n] = (p, q)
    for k in range(4): add(f"soil_{k}", EARTH, s(k))
    add("soil_left", EARTH, side(s(0))); add("soil_right", EARTH, side(s(2), True)); add("soil_column", EARTH, side(side(s(0)), True))
    add("soil_bottom", EARTH, under(s(0))); add("soil_bottom_left", EARTH, side_low(under(side(s(0))), False)); add("soil_bottom_right", EARTH, side_low(under(side(s(2), True)), True))
    add("soil_bottom_single", EARTH, side_low(side_low(under(side(side(s(0)), True)), False), True))
    add("grass_mid", EARTH, turf(s(0))); add("grass_mid_b", EARTH, turf(s(1)))
    add("grass_left", EARTH, cap_end(turf(side(s(0))))); add("grass_right", EARTH, cap_end(turf(side(s(2), True)), True))
    add("grass_single", EARTH, cap_end(cap_end(turf(side(side(s(0)), True))), True))
    add("ledge_left", EARTH, ledge(1, 0)); add("ledge_mid", EARTH, ledge(0, 0)); add("ledge_right", EARTH, ledge(0, 1)); add("ledge_single", EARTH, ledge(1, 1))
    add("ladder", EARTH, LADDER); add("ladder_top", EARTH, LADDER_TOP)
    sky = lambda q: np.where(q == 0, 1, q).astype(np.uint8)
    def beam(q):                                        # wood in front of the scenery: black and the shared pale blue only
        return np.where(q == 3, 4, np.where(q == 2, 0, 1)).astype(np.uint8)
    for n, q in (("plank", plank_sky()), ("ladder_sky", beam(LADDER)), ("ladder_sky_top", beam(LADDER_TOP))):
        BEAM[n] = q; add(n, STONE, np.where(q == 4, 1, q).astype(np.uint8))
    add("spikes", STONE, SPIKES); add("spikes_down", STONE, SPIKES[::-1])
    for k in range(3): add(f"ruin_wall_{k}", STONE, ruin_wall(k))
    add("ruin_top", STONE, ruin_top())
    for k in ("top", "mid", "base"): add(f"ruin_pillar_{k}", STONE, pillar(k))
    add("ruin_arch_left", STONE, arch()); add("ruin_arch_right", STONE, arch(True)); add("ruin_window", STONE, window())
    add("ivy", FOLIAGE, ivy()); add("ivy_hang", FOLIAGE, ivy("hang")); add("ivy_end", FOLIAGE, ivy("hang")); add("pit_0", EARTH, pit(0)); add("pit_1", EARTH, pit(1)); add("pit", EARTH, np.zeros((16, 16), np.uint8))
    add("water_top", AIR, pool(0)); add("water", AIR, pool(1)); add("foam", AIR, foam()); add("reeds", FOLIAGE, REEDS); add("tuft", FOLIAGE, TUFT)
    for k in range(4): add(f"waterfall_{k}", AIR, flow(2 * k))
    add("gate", EARTH, GATE)
    c = {}
    def cadd(n, p, q): c[n] = (p, q)
    dark = lambda q: np.where(q == 1, 0, q).astype(np.uint8)
    for k in range(2): cadd(f"rock_{k}", CROCK, rock_inner(k)); cadd(f"rock_floor_{k}", CROCK, rock_floor(k))
    cadd("rock_ceiling", CROCK, rock_ceiling()); cadd("rock_left", CROCK, rock_side(rock_inner(0))); cadd("rock_right", CROCK, rock_side(rock_inner(1), True))
    cadd("rock_floor_left", CROCK, rock_corner(rock_floor(0), False)); cadd("rock_floor_right", CROCK, rock_corner(rock_floor(1), True))
    cadd("rock_ceiling_left", CROCK, rock_corner(rock_ceiling(), False, True)); cadd("rock_ceiling_right", CROCK, rock_corner(rock_ceiling(), True, True))
    cadd("rock_column", CROCK, rock_side(rock_side(rock_inner(0)), True)); cadd("rock_floor_single", CROCK, rock_corner(rock_corner(rock_floor(0), False), True))
    cadd("rock_ledge", CROCK, slab(0, 0)); cadd("rock_ledge_left", CROCK, slab(1, 0)); cadd("rock_ledge_right", CROCK, slab(0, 1)); cadd("rock_ledge_single", CROCK, slab(1, 1))
    cadd("plank", CROCK, wood(PLANK)); cadd("ladder", CROCK, wood(LADDER)); cadd("ladder_top", CROCK, wood(LADDER_TOP))
    cadd("spikes", CSTONE, SPIKES); cadd("spikes_down", CSTONE, SPIKES[::-1])
    for n in ("ruin_wall_0", "ruin_wall_1", "ruin_wall_2", "ruin_top", "ruin_pillar_top", "ruin_pillar_mid", "ruin_pillar_base", "ruin_arch_left", "ruin_arch_right", "ruin_window"): cadd(n, CSTONE, dark(o[n][1]))
    cadd("water_top", CWATER, pool(0)); cadd("water", CWATER, pool(1)); cadd("foam", CWATER, foam())
    for k in range(4): cadd(f"waterfall_{k}", CWATER, flow(2 * k))
    cadd("crystal", CWATER, PEBBLES); cadd("pebbles", CWATER, PEBBLES); cadd("gate", CROCK, wood(GATE))
    return {"out": o, "cave": c}

def wood(q):                                            # the earth palette's wood in the cave's clay palette
    return np.choose(q, [0, 1, 2, 1]).astype(np.uint8)

def plank_sky():
    q = np.ones((16, 16), np.uint8)
    q[0] = 0; q[1] = 4; q[2:5] = 0; q[1, 7] = q[1, 15] = 0; q[3, 2:6] = q[3, 10:14] = 4
    for i in range(4): q[5 + i, 1 + i:4 + i] = 0; q[5 + i, 12 - i:15 - i] = 0
    return q

def slab(left, right):
    q = rock_floor(0); q[8:, :] = 0
    d = [10, 11, 11, 12, 12, 11, 10, 10, 11, 12, 13, 12, 11, 10, 10, 10]
    for x in range(16): q[6:d[x], x] = 3; q[d[x], x] = 0
    for f, on in ((lambda x: x, left), (lambda x: 15 - x, right)):
        if on:
            for y, n in enumerate([2, 1, 0, 0, 0, 0, 1, 1, 2, 3, 4, 5, 6]):
                for i in range(n): q[y, f(i)] = 0
                if y > 1: q[y, f(n)] = 2
    return q

TILES = _sets()

# ---------------------------------------------------------------- screens
CELLS = """'.' air  '#' solid (grass and clay, or rock)  'R' ruin wall  'H' ladder  '=' plank  '^' spikes  'v' spikes hanging
'p' a drop (found by itself when it is walled in)  'W' water  'F' waterfall  'D' gate  ',' tuft or crystal  'r' reeds  'I' ivy  'P' pillar  '(' ')' arch  'O' window"""
OPEN = {"plank", "ladder_sky", "ladder_sky_top", "tuft", "reeds", "ivy_hang"}      # colour 1 is see-through

def holes(g):
    """depth (1 = top) of every air cell in a drop: walled in on both sides, nothing but air or spikes down to the bottom.
    A drop that runs over the screen's edge has to be marked with p"""
    d = [[0] * 16 for _ in range(16)]; wall = lambda r, c: g[r][c] in "#R^"
    for r in range(8, 16):
        for c in range(16):
            if g[r][c] not in ".p": continue
            l = next((g[r][x] for x in range(c - 1, -1, -1) if g[r][x] not in ".p^"), ""); q = next((g[r][x] for x in range(c + 1, 16) if g[r][x] not in ".p^"), "")
            shut = l in ("#", "R") and q in ("#", "R")
            down = next((g[y][c] for y in range(r + 1, 16) if g[y][c] not in ".p"), "bottom")
            if g[r][c] == "p" or shut and down in ("bottom", "^"): d[r][c] = d[r - 1][c] + 1
    return d

def landmark_cells(landmark):
    """cells of the scenery that hold a windmill or standing stones: put nothing in them but solid ground or ruin wall from below"""
    p = backdrop(landmark)[1]; return {(r, c) for r in range(MEADOW // 16) for c in range(16) if p[r, c] == STONE}

def clashes(rows, landmark):
    """cells of a screen that would cut into its landmark"""
    g = [list(r) for r in rows]; return sorted((r, c) for r, c in landmark_cells(landmark) if g[r][c] != "." and not all(g[y][c] in "#R" for y in range(r, len(g))))

def compose(rows, tset="out", landmark="trees", x0=0):
    """rows: 16 strings of 16 cells (15 are enough). Beyond the screen's edge the terrain goes on. x0: screen number, varies the soil"""
    g = [list(r) for r in rows]; g += [list(g[-1])] * (16 - len(g)); T = TILES[tset]
    img, pal = (backdrop(landmark) if tset == "out" else cave_backdrop()); img = img.copy(); pal = pal.copy()
    at = lambda r, c: g[min(max(r, 0), 15)][min(max(c, 0), 15)]
    same = lambda r, c: at(r, c) in "#RD"; hole = holes(g)
    for r in range(16):
        for c in range(16):
            ch = g[r][c]; n = None; v = noise(c + 16 * x0, r)
            if ch == "#":
                u, d, l, q = same(r - 1, c) or at(r - 1, c) in "^W", same(r + 1, c) or at(r + 1, c) in "vH", same(r, c - 1), same(r, c + 1)
                if r and at(r - 1, c) == "H" and l and q: u = False
                end = {(1, 1): "", (0, 1): "_left", (1, 0): "_right", (0, 0): "_single"}[int(l), int(q)]
                if tset == "out":
                    if u: n = "soil_bottom" + end if not d else {"": f"soil_{int(v * 4)}", "_left": "soil_left", "_right": "soil_right", "_single": "soil_column"}[end]
                    elif d: n = {"": "grass_mid" if v < .6 else "grass_mid_b"}.get(end, "grass" + end)
                    else: n = "ledge" + (end or "_mid")
                else:
                    if u: n = {"": f"rock_{int(v * 2)}", "_left": "rock_left", "_right": "rock_right", "_single": "rock_column"}[end] if d else {"_single": "rock_ceiling"}.get(end, "rock_ceiling" + end)
                    elif d: n = f"rock_floor_{int(v * 2)}" if not end else "rock_floor" + end
                    else: n = "rock_ledge" + end
            elif ch == "R": n = "ruin_top" if at(r - 1, c) not in "ROD()#I" else f"ruin_wall_{0 if v < .45 else 1 if v < .7 else 2}"
            elif ch == "H":
                top = at(r - 1, c) != "H" and r; inside = at(r, c - 1) in "#R" or at(r, c + 1) in "#R" or tset == "cave"
                n = ("ladder" if inside else "ladder_sky") + ("_top" if top else "")
            elif ch == "P": n = "ruin_pillar_" + ("top" if at(r - 1, c) != "P" else "base" if at(r + 1, c) != "P" else "mid")
            elif ch == "I": n = "ruin_wall_0" if tset == "cave" else "ivy" if "R" in (at(r, c - 1), at(r, c + 1), at(r + 1, c)) else "ivy_hang"
            elif ch == "W": n = "water" if at(r - 1, c) == "W" else "water_top"
            else: n = {"=": "plank", "^": "spikes", "v": "spikes_down", "F": "waterfall_0", "D": "gate", ",": "tuft" if tset == "out" else "crystal", "r": "reeds" if tset == "out" else "crystal", "(": "ruin_arch_left", ")": "ruin_arch_right", "O": "ruin_window"}.get(ch)
            if ch == "W" and at(r - 1, c) == "F": n = "foam"
            if n is None and tset == "out" and hole[r][c]: n = {1: "pit_0", 2: "pit_1"}.get(hole[r][c], "pit")
            if not n: continue
            sl = (slice(r * 16, r * 16 + 16), slice(c * 16, c * 16 + 16))
            if tset == "out" and n in OPEN and pal[r, c] in (AIR, FOLIAGE):     # what is behind shows through colour 1
                q = BEAM.get(n, T[n][1])
                if n in BEAM or T[n][0] == pal[r, c]: img[sl] = np.where(q == 1, img[sl], np.where(q == 4, 1, q)); continue
            pal[r, c], img[sl] = T[n]
    return img, pal

# ---------------------------------------------------------------- counts, checks and pictures
def patterns(img, rows=(0, 16)):
    return {img[y:y + 8, x:x + 8].tobytes() for y in range(rows[0] * 16, rows[1] * 16, 8) for x in range(0, W, 8)}

NES = None
def rgb(img, pal, tset):
    global NES
    if NES is None:
        import importlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); NES = importlib.import_module("plains2chr").NES
    col = np.array([[NES[0x0F], *[NES[c] for c in p]] for p in PAL[tset]], np.uint8)
    return col[np.repeat(np.repeat(pal, 16, 0), 16, 1), img]

def tile_patterns(tset): return {q[y:y + 8, x:x + 8].tobytes() for _, q in TILES[tset].values() for y in (0, 8) for x in (0, 8)}

def report():
    for t in ("out", "cave"): print(f"{t}: {len(TILES[t])} metatiles, {len(tile_patterns(t))} patterns with every tile used")
    B = {k: backdrop(k)[0] for k in ("trees", "mill", "stones", "plain")}
    for k in B: print(f"scenery {k}: whole {len(patterns(B[k]))}, rows 0-8 {len(patterns(B[k], (0, 9)))}, rows 9-15 {len(patterns(B[k], (9, 16)))}")
    use = {n: q for n, (p, q) in TILES["out"].items() if not n.startswith("ruin")}; ground = {q[y:y + 8, x:x + 8].tobytes() for q in use.values() for y in (0, 8) for x in (0, 8)}
    for a, b in (("trees", "mill"), ("trees", "stones"), ("mill", "stones"), ("plain", "mill")):
        for r in (8, 9):
            k = [set().union(*(patterns(B[l], q) for l in (a, b))) for q in ((0, r + 1), (r, 16))]
            print(f"a room with {a} + {b}, split at row {r}: sky set {len(k[0])}, ground set with every tile but the ruin's {len(k[1] | ground)}, with those too {len(k[1] | tile_patterns('out'))}")
    print("cave set, scenery plus every cave tile:", len(patterns(cave_backdrop()[0]) | tile_patterns("cave")))

def check():
    for t, S in TILES.items():
        for n, (p, q) in S.items(): assert q.shape == (16, 16) and q.max() < 4 and 0 <= p < 4, (t, n)
    for n in ("grass_mid", "grass_mid_b", "grass_left", "grass_right", "grass_single", "ledge_mid"):       # no black inside the grass
        q = TILES["out"][n][1]
        for x in range(3, 13): assert (q[:TURF[x], x] != 0).all(), (n, x)
    for k in ("plain", "trees", "mill", "stones"):
        b, pb = backdrop("plain"); a, pa = backdrop(k)
        assert not backdrop.lost, (k, backdrop.lost)     # no cell needed two palettes
        assert (pa[10:] == pb[10:]).all() and (a[160:] == b[160:]).all()

if __name__ == "__main__":
    check(); report()
    if len(sys.argv) > 1:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import meadow_pictures; meadow_pictures.main(sys.argv[1])
