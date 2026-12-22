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

SKY, WHITE, SHADE, FERN, DEEP, GREY, GRASS, CLAY, OCHRE, TAN = 0x21, 0x30, 0x31, 0x1A, 0x0B, 0x00, 0x29, 0x17, 0x27, 0x37
# colour 1 is the sky in every outdoor palette but the ground's, so a cloud, a tree or a stone can end inside a cell
PAL = {"out":  [(SKY, WHITE, SHADE), (SKY, FERN, DEEP), (GRASS, CLAY, OCHRE), (SKY, TAN, GREY)],
       "cave": [(0x31, 0x21, 0x11), (0x37, 0x17, 0x07), (0x10, 0x37, 0x00), (0x13, 0x03, 0x02)]}
AIR, FOLIAGE, EARTH, STONE = range(4)                   # outdoor palettes
CWATER, CROCK, CSTONE, CDEEP = range(4)                 # cave palettes
W = 256
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

def art(s, w=16):
    rows = [r.strip() for r in s.strip().split("\n")]
    assert all(len(r) == w for r in rows), [(i, len(r)) for i, r in enumerate(rows) if len(r) != w]
    return np.array([[0 if c == "." else int(c) for c in r] for r in rows], np.uint8)

def noise(x, y, k=0):                                   # a fixed scatter, the same on every machine
    n = (x * 374761393 + y * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = ((n ^ n >> 13) * 1274126177) & 0xFFFFFFFF
    return ((n ^ n >> 16) & 0xFFFF) / 65536

# ---------------------------------------------------------------- ground: grass over layered clay
# Light comes from the upper right everywhere. Layer lines cross every cell border at heights 3 and 11, so any two
# soil cells join; between the borders they wander. Near the surface they are ochre, further down black and calm.
def seam(q, y, waves, c, gaps=(), below=0):
    """a layer line at height y across q; waves = (height, half waves over the width), 0 at both ends; gaps: columns left out"""
    w = q.shape[1]
    for x in range(w):
        t = x / (w - 1); Y = round(y + sum(a * math.sin(math.pi * n * t) for a, n in waves))
        if x not in gaps: q[Y, x] = c
        for i in range(1, below + 1):
            if BAYER[(Y + i) % 4][x % 4] / 16 < .55 - .2 * i and Y + i < q.shape[0]: q[Y + i, x] = 0

def pebble(q, x, y, s):
    """a buried stone, lit on its upper right"""
    shape = {1: ["33", "23"], 2: [".333.", "33333", "23333", "02223", ".000."], 3: ["..333..", ".33333.", "2333333", "2333333", "0233332", ".02222.", "..000.."],
             4: ["...3333...", ".33333333.", "3333333333", "2333333333", "2333323333", "0233333332", ".02222222.", "..000000.."]}[s]
    for j, r in enumerate(shape):
        for i, c in enumerate(r):
            if c != "." and 0 <= y + j < q.shape[0] and 0 <= x + i < q.shape[1]: q[y + j, x + i] = int(c)

def root(q, pts):
    """a root: a dark line with a lit upper side"""
    dots = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1); dots += [(round(x0 + (x1 - x0) * t / n), round(y0 + (y1 - y0) * t / n)) for t in range(n + 1)]
    for x, y in dots: q[y - 1, x] = 3
    for x, y in dots: q[y, x] = 0

def soil(k):
    """single cells: 0 plain, 1 a stone, 2 small stones, 3 a root"""
    q = np.full((16, 16), 2, np.uint8); W3 = [[(1.4, 1)], [(-1.4, 2)], [(1.6, 2)], [(-1.2, 1)]][k]; W11 = [[(-1.2, 2)], [(1.4, 1)], [(-1.4, 1)], [(1.2, 2)]][k]
    seam(q, 3, W3, 3, [(5, 6, 12), (3, 4, 11), (8, 9), (6, 13)][k]); seam(q, 11, W11, 3, [(3, 9, 10), (6, 7), (2, 12, 13), (4, 5, 11)][k])
    if k == 0: q[7, 9:11] = 3; q[14, 4] = 3
    if k == 1: pebble(q, 5, 5, 3)
    if k == 2: pebble(q, 9, 6, 2); pebble(q, 3, 7, 1); q[14, 7] = 3
    if k == 3: root(q, [(3, 6), (6, 8), (9, 7), (12, 9)]); root(q, [(8, 8), (8, 9)])
    return q

def soil_group(k):
    """32 x 32: a: a boulder and a long root; b: a nest of stones and a lens of sand"""
    q = np.full((32, 32), 2, np.uint8)
    if k == 0:
        seam(q, 3, [(2, 1), (1, 3)], 3, (7, 8, 21, 22, 23)); seam(q, 11, [(-2.4, 2)], 3, (10, 11, 25)); seam(q, 19, [(2.6, 1)], 3, (5, 6, 18, 28)); seam(q, 27, [(1.6, 3)], 3, (13, 14, 15, 27))
        pebble(q, 5, 12, 4); pebble(q, 24, 22, 2); pebble(q, 20, 7, 1); root(q, [(17, 13), (20, 16), (24, 15), (28, 17)]); root(q, [(22, 16), (22, 18)]); q[24, 9:11] = 3; q[7, 12] = 3
    else:
        seam(q, 3, [(-1.5, 2)], 3, (14, 15, 26)); seam(q, 11, [(2.4, 1), (1, 4)], 3, (4, 20, 21)); seam(q, 19, [(-2.6, 1)], 3, (8, 9, 23)); seam(q, 27, [(-1.8, 2)], 3, (3, 17, 18, 29))
        pebble(q, 20, 19, 3); pebble(q, 14, 22, 2); pebble(q, 8, 5, 2); pebble(q, 27, 6, 1)
        for x in range(5, 13):
            if x % 3: q[24, x] = 3
        q[23, 7:11] = 3; q[15, 25:27] = 3
    return q

def deep():
    """32 x 32: no more light lines, only a few long, thin shadows: darker and calmer than the soil above"""
    q = np.full((32, 32), 2, np.uint8)
    for pts in ([(-1, 11), (5, 12), (10, 11), (14, 9), (19, 10)], [(17, 3), (22, 2), (27, 4), (30, 4)], [(9, 21), (15, 20), (21, 22), (26, 21)], [(1, 28), (6, 27), (11, 28)], [(24, 29), (29, 28), (32, 28)]):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for x in range(x0, x1): q[round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)), x % 32] = 0
    for x, y in ((12, 10), (13, 10), (23, 23), (24, 23), (25, 22), (4, 13), (28, 5), (29, 5)): q[y, x] = 0          # the lines' thick places
    for x, y in ((6, 4), (27, 14), (3, 20), (18, 27)): q[y, x] = q[y, x + 1] = 3; q[y + 1, x] = 0                  # small stones
    return q

SIDE = [2, 1, 1, 1, 2, 2, 1, 1, 2, 2, 2, 1, 1, 1, 2, 2]  # how far the soil's side stands in from the cell's edge
def side(q, right=False):
    """a side: a dark line following SIDE and a rim, lit on the right, in shade on the left; outside it the cell is dark"""
    q = q.copy(); f = (lambda x: 15 - x) if right else (lambda x: x)
    for y in range(16):
        d = SIDE[y]
        for i in range(d): q[y, f(i)] = 0
        if right: q[y, f(d)] = 3; q[y, f(d + 1)] = 3 if y % 7 < 4 else 2
        else: q[y, f(d)] = 2; q[y, f(d + 1)] = 0 if (y + d) % 3 == 0 else 2
    return q

def under(q):
    q = q.copy(); depth = [3, 3, 2, 1, 1, 2, 2, 3, 3, 2, 1, 1, 1, 2, 3, 3]
    for x in range(16):
        for y in range(16 - depth[x], 16): q[y, x] = 0
        q[15 - depth[x], x] = 2; q[14 - depth[x], x] = 2
    return q

# the turf: a lit top line, blades hanging to uneven lengths with soil between their tips, one clean shadow under them.
# Every variant is 6 deep at both borders.
TURFS = [[6, 7, 7, 6, 5, 5, 6, 8, 9, 8, 7, 5, 4, 5, 6, 6], [6, 5, 4, 5, 6, 7, 7, 6, 5, 6, 8, 9, 9, 8, 7, 6], [6, 8, 9, 8, 6, 5, 4, 4, 5, 6, 7, 7, 5, 6, 7, 6]]
def turf(q, k=0):
    q = q.copy()
    for x in range(16):
        n = TURFS[k][x] - (x % 3 == 1)
        q[:n, x] = 1; q[n, x] = 0
        if q[n + 1, x] == 0: q[n + 1, x] = 2
    q[0] = 3
    for a, b in ([(2, 6), (10, 13)], [(0, 3), (7, 11)], [(4, 8), (13, 15)])[k]: q[1, a:b] = 3
    for x, y in ([(8, 4), (9, 3)], [(12, 5), (13, 4), (4, 2)], [(2, 5), (3, 4), (10, 3)])[k]: q[y, x] = 3     # a lit blade or leaf
    return q

def cap_end(q, right=False):
    """the turf's rounded end: a clump turning down the side"""
    q = q.copy(); f = (lambda x: 15 - x) if right else (lambda x: x)
    IN = [2, 1, 0, 0, 0, 0, 0, 1, 1, 2, 2]; LOW = [7, 9, 10, 9, 7]
    for y in range(11):
        for i in range(5):
            if i < IN[y]: q[y, f(i)] = 0
            elif y < LOW[i]: q[y, f(i)] = 3 if y == 0 or right and i == IN[y] and y < 6 else 1
            elif y == LOW[i]: q[y, f(i)] = 0
    return q

def tuck(q, right=False):
    """soil beside lower ground: the neighbour's turf runs a little way into the wall"""
    q = q.copy(); f = (lambda x: 15 - x) if right else (lambda x: x)
    for i, n in enumerate((6, 6, 5, 4)):
        t = int(i == 3)
        q[t, f(i)] = 0; q[t + 1:n, f(i)] = 1; q[n, f(i)] = 0
    q[2:4, f(4)] = 0
    return q

def ledge(left, right):
    """a floating turf ledge, one cell high"""
    q = under(turf(soil(0), 1 if left == right else 0))
    if left: q = side_low(cap_end(q), False)
    if right: q = side_low(cap_end(q, True), True)
    return q

def side_low(q, right):
    f = (lambda x: 15 - x) if right else (lambda x: x)
    for y in range(9, 16):
        d = SIDE[y] if y < 13 else SIDE[y] + (y - 12) * 2 - 1
        for i in range(min(16, d)): q[y, f(i)] = 0
        if d < 15 and q[y, f(d)]: q[y, f(d)] = 3 if right else 2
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
    ....0.......0...
    ...020.....020..
    ...020.....020..
    ..03220...03220.
    ..03220...03220.
    ..03220...03220.
    .0332220.0332220
    .0332220.0332220
    .0332220.0332220
    0332222003322220
    0333222003332220
    0333222003332220
    0000000000000000
    3222222232222222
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
    """two courses a cell. Blocks are lit on the right and top, worn at the corners. 0 plain, 1 cracked, 2 pocked, 3 small stones"""
    q = np.full((16, 16), 2, np.uint8); J = [((5,), (13,)), ((5,), (13,)), ((12,), (4,)), ((3, 11), (7,))][k]
    for c, y0 in enumerate((0, 8)):
        q[y0 + 7] = 0; q[y0 + 6] = 3
        for x in J[c]:
            q[y0:y0 + 7, x] = 0; q[y0 + 1:y0 + 6, (x + 1) % 16] = 3; q[y0 + 5, (x + 2) % 16] = 3
            q[y0, (x + 1) % 16] = 0; q[y0 + 6, x - 1] = 0                           # worn corners
    if k == 1:
        for x, y in ((12, 8), (12, 9), (13, 10), (12, 11), (11, 12), (11, 13)): q[y, x] = 0
        for x, y in ((13, 9), (14, 10), (13, 11), (12, 12)): q[y, x] = 3
    if k == 2:
        for x, y in ((5, 2), (6, 2), (5, 3), (9, 11), (10, 11), (8, 12)): q[y, x] = 3
    if k == 0:
        for x, y in ((10, 3), (11, 3), (3, 11)): q[y, x] = 3
    return q

def ruin_top(k=0):
    """the coping: a clean edge to stand on, lit along the top"""
    q = ruin_wall((0, 2)[k]); q[0] = 0; q[1:4] = 2; q[4] = 3; q[5] = 0; q[6] = 3; x = (10, 4)[k]
    q[1:5, x] = 0; q[2:4, x + 1] = 3
    if k: q[1, 11:13] = 0; q[2, 12] = 3                                             # a chip
    return q

def pillar(kind):
    q = np.zeros((16, 16), np.uint8)
    for y in range(16): q[y, 1:15] = [3, 3, 3, 2, 0, 3, 2, 2, 2, 0, 3, 2, 2, 2]
    if kind == "mid": q[9, 2:5] = 0; q[10, 3:5] = 3; q[4, 11] = 3                   # a crack
    if kind == "top": q[0:5, :] = 2; q[0, :] = 0; q[4, :] = 3; q[5, :] = 0; q[1:5, 0] = 0; q[1:5, 15] = 0; q[6, 1:15] = 3
    if kind == "base": q[10, :] = 0; q[11:15, :] = 2; q[14, :] = 3; q[15, :] = 0; q[10:16, 0] = 0; q[10:16, 15] = 0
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

LEAFSHAPE = [".22.", "3222", "3322", ".33."]
def ivy(kind="wall"):
    """ivy (palette FOLIAGE). wall: thick leaves, a little dark between them. Hanging, with colour 1 round it: hang: a dense mat
    rooted in the stone above, its strands ending in the cell; long: the same, going on into the next; end: the strands' tips"""
    q = np.full((16, 16), 0 if kind == "wall" else 1, np.uint8)
    def leaf(x, y):
        for j, r in enumerate(LEAFSHAPE):
            for i, c in enumerate(r):
                if c != "." and (kind == "wall" or 0 <= y + j < 16): q[(y + j) % 16, (x + i) % 16] = int(c)
    if kind == "wall":
        for x, y in [(0, 0), (5, 1), (10, 0), (13, 3), (3, 4), (8, 4), (0, 7), (5, 8), (11, 7), (14, 10), (2, 11), (8, 11), (5, 13), (12, 13)]: leaf(x, y); q[(y + 4) % 16, (x + 1) % 16] = 0
        return q
    STRANDS = ((1, 13), (6, 8), (11, 15))               # x, length
    for x, n in STRANDS:
        first, last = (0, n) if kind == "hang" else (0, 16) if kind == "long" else (-2, {1: 9, 6: -9, 11: 13}[x])
        if kind == "long" and x == 6: last = n
        q[max(0, first):max(0, last), x + 1] = 0        # the stem
        for t in range(first, last - 3, 4): leaf(x + (-1 if t // 4 % 2 else 1), t)
    if kind != "end":
        q[:4] = 0
        for x in range(0, 16, 4): leaf(x, 0); leaf(x + 2, 2)
        q[0] = 0                                        # the stone's shadow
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

def stream(k=0):
    """the outdoor pool: a bright surface line, then dark water that sinks into black, with a few blue ripples"""
    q = np.zeros((16, 16), np.uint8)
    for y in range(16):
        for x in range(16):
            if (x + y) % 2 == 0 and (k == 0 and (y < 10 or y % 2) or k == 1 and y in (1, 3, 7) and x % 4): q[y, x] = 1
    if k == 0: q[0] = 2; q[1] = 3; q[2] = 1; q[2, 3:6] = q[2, 10:13] = 3; q[6, 2:8] = 1; q[7, 4:7] = 3; q[11, 9:15] = 1; q[3] = np.where(np.arange(16) % 2, 1, 0)
    else: q[3, 8:13] = 1; q[10, 1:6] = 1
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

def fringe(k):
    """blades standing up behind the ground's edge: compose() puts them in the air cell above turf"""
    q = np.ones((16, 16), np.uint8)
    for x, h, lean in ([(1, 3, 1), (3, 5, 0), (5, 2, 0), (9, 3, -1), (11, 4, 1), (14, 2, 0)], [(0, 2, 0), (4, 3, 1), (6, 4, -1), (8, 2, 0), (12, 5, 0), (14, 3, 1)])[k]:
        for i in range(h): q[15 - i, x + (lean if i > h // 2 else 0)] = 2
    return q

MUSHROOM = art("""
    1111111111111111
    1111111111111111
    1111111111111111
    1111111111111111
    1111111111111111
    1111111111111111
    1110000001111111
    1102222220111111
    1022322223011111
    1022222322011111
    0000000000000111
    1111022010022001
    1111022002223220
    1111022000000000
    1131022030220113
    3333022333223333""")

# ---------------------------------------------------------------- the cave: slabs of slate-brown clay, lit from above
SEEDS = [(3, 4, 1), (15, 2, 0), (26, 6, 1), (8, 13, 0), (21, 14, 1), (1, 21, 0), (14, 23, 1), (28, 22, 0), (7, 30, 0), (21, 30, 1)]
def _slabs():
    """32 x 32, seamless: big worn slabs. Thin dark joints, a short lit edge under some of them, one crack"""
    q = np.full((32, 32), 3, np.uint8); wrap = lambda d: min(abs(d), 32 - abs(d))
    own = [[min(range(len(SEEDS)), key=lambda i: math.hypot(wrap(x - SEEDS[i][0]) * .62, wrap(y - SEEDS[i][1]))) for x in range(32)] for y in range(32)]
    for y in range(32):
        for x in range(32):
            if own[y][x] != own[(y + 1) % 32][x] or own[y][x] != own[y][(x + 1) % 32]: q[y, x] = 0
    for y, x in [(y, x) for y in range(32) for x in range(32) if q[y, x] and not q[y - 1, x] and SEEDS[own[y][x]][2] and x >= SEEDS[own[y][x]][0]]: q[y, x] = 2
    for x, y in ((14, 21), (15, 22), (15, 23), (16, 24)): q[y, x] = 0
    return q
SLABS = _slabs()
def rock_inner(k): return SLABS[k // 2 * 16:k // 2 * 16 + 16, k % 2 * 16:k % 2 * 16 + 16].copy()      # k = 2 * (row % 2) + column % 2

def rock_floor(k=0):
    """the ground: a clean lit edge, worn clay under it, then the slabs"""
    q = rock_inner(k); q[0] = 1; q[1] = 2
    for x in range(16):
        n = ([5, 5, 4, 3, 3, 4, 5, 6, 6, 5, 4, 4, 5, 5, 4, 5], [5, 4, 4, 5, 6, 6, 5, 4, 3, 3, 4, 5, 6, 5, 5, 5])[k % 2][x]
        q[2:n, x] = 2; q[n, x] = 0; q[n + 1, x] = 3
    for x in ((3, 4, 10, 11, 12), (2, 7, 8, 13))[k % 2]: q[1, x] = 1
    for x in ((6, 13), (4, 10, 11))[k % 2]: q[3, x] = 3
    return q

def rock_ceiling(k=0):
    q = rock_inner(k); d = ([2, 3, 4, 3, 2, 1, 1, 2, 3, 5, 6, 5, 3, 2, 1, 1], [2, 2, 1, 1, 2, 4, 5, 4, 3, 2, 1, 2, 3, 3, 2, 1])[k % 2]
    for x in range(16): q[15 - d[x]:, x] = 0; q[14 - d[x], x] = 2; q[12 - d[x]:14 - d[x], x] = 3
    return q

def rock_side(q, right=False):
    """a wall's face: a clean rim, bright on the right (towards the light), clay on the left"""
    q = q.copy(); f = (lambda x: 15 - x) if right else (lambda x: x)
    for y in range(16):
        d = [1, 1, 2, 2, 1, 0, 0, 1, 1, 2, 2, 2, 1, 1, 0, 1][y]
        for i in range(d): q[y, f(i)] = 0
        q[y, f(d)] = (1 if y % 8 < 5 else 2) if right else 2; q[y, f(d + 1)] = 2 if right or y % 5 < 2 else 3; q[y, f(d + 2)] = 3
    return q

def rock_corner(q, right, bottom=False):
    q = rock_side(q, right); f = (lambda x: 15 - x) if right else (lambda x: x)
    if not bottom:
        for y, n in enumerate((3, 2, 1, 0)):
            for i in range(n): q[y, f(i)] = 0
        for y in range(1, 4): q[y, f(3 - y)] = 1; q[y, f(4 - y)] = 2
        q[0, f(3)] = 1
    else:
        for y in range(9, 16):
            n = max(0, (y - 10) * 2 - 1)
            for i in range(n): q[y, f(i)] = 0
            if 0 < n < 15 and q[y, f(n)]: q[y, f(n)] = 2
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

CLUMPS = [(-.55, .3, .5), (.55, .3, .5), (-.32, -.25, .52), (.36, -.2, .54), (0, -.6, .42), (-.05, .2, .56)]
def oak(cv, x0, foot, r):
    """a broadleaf of the mid layer: clumps of leaves, lit from above right, dark in the folds"""
    cy = foot - r * 1.9
    for y in range(int(cy), foot):                      # trunk
        w = 3 + (foot - y < 5) + (foot - y < 2)
        for x in range(-w, w): cv.put(x0 + x, y, FOLIAGE, 3 if w - 3 < x < w - 1 else 0)
    for bx, by, br in CLUMPS:
        X, Y, R = x0 + bx * r, cy + by * r, br * r
        for y in range(int(Y - R) - 2, int(Y + R) + 3):
            for x in range(int(X - R) - 2, int(X + R) + 3):
                a = math.atan2(y - Y, x - X); d = math.hypot(x - X, y - Y) / R; edge = 1 + .09 * abs(math.sin(a * 4.5 + bx * 7))
                if d > edge: continue
                light = (x - X) / R * .5 - (y - Y) / R * .8 + .16 * math.sin(x * 1.3 + y * .9) * math.cos(y * 1.1 - x * .4)
                cv.put(x, y, FOLIAGE, 0 if light < -.5 else 2 if light > .34 else 3)

def fir(cv, x0, foot, h, w):
    """a tall slender conifer: boughs in short, sagging tiers, each tier's tips curling up"""
    top = foot - h; n = max(4, h // 11); skirt = h - 9
    for y in range(foot - 12, foot):
        for x in range(-2, 2): cv.put(x0 + x, y, FOLIAGE, 0)
    for k in range(n - 1, -1, -1):                      # from the lowest tier up, so each hangs over the next
        t0, t1 = top + skirt * k / n - (3 if k else 0), top + skirt * (k + 1) / n + 3; hw = w * ((k + 1) / n) ** .8 + 1
        for x in range(-round(hw), round(hw) + 1):
            u = abs(x) / hw; sag = 5 * math.sin(math.pi * min(1, u * .95)) - 5 * u ** 3
            a = t0 + (t1 - t0) * .8 * u ** .8; b = t1 - 3 + sag * .6 + (x % 3 == 0) * 1.5
            for y in range(round(a), max(round(b), round(a) + 1)):
                c = 0 if y >= b - 2 or x < -hw * .45 and (x + y) % 3 == 0 else 2 if x > -hw * .2 and y < a + 2.5 + (x % 3) * .7 else 3
                cv.put(x0 + x, y, FOLIAGE, c)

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

MEADOW = 144                                            # landmarks stand above this row; from here down every cell is FOLIAGE
FIELD0 = 160                                            # from here down it is the forest floor, the same in every backdrop
# the far tree line, 64 px long: (centre, top, half width, kind): f = spire, r = round crown
FAR = [(7, 101, 12, "r"), (22, 90, 8, "f"), (36, 99, 12, "r"), (50, 95, 7, "f")]
def far_top(x):
    y = 116.
    for cx, top, hw, kind in FAR:
        d = abs((x - cx + 32) % 64 - 32)
        if kind == "r":
            if d <= hw: y = min(y, top + 16 - 16 * math.sqrt(1 - (d / hw) ** 2) + 1.3 * abs(math.sin(x % 64 * .7)))
        else: y = min(y, top + d * 30 / hw - (d % 4) * 1.6)
    return round(y)

def bushes(cv):
    for x in range(W):                                  # bushes at the wood's foot
        top = min(150 - m * math.sqrt(max(0, 1 - (((x - c + 32) % 64 - 32) / w) ** 2)) for c, w, m in ((6, 13, 5), (25, 11, 3), (42, 12, 6), (57, 9, 2)))
        for y in range(144, FIELD0):
            X = x % 64; d = y - top - .8 * (X % 3 == 0)
            cv.put(x, y, FOLIAGE, 3 if d < 0 else 2 if d < 1.6 and X % 7 else 3 if d < 7 + 3 * noise(X // 2, 0) else 0)

def floor(cv):
    """the canvas with the forest floor under it -> img, pal; floor.lost: cells that needed two palettes"""
    q, p, lost = cv.cells()
    for y in range(FIELD0, 256):
        for x in range(W): q[y, x] = FIELD[min(y - FIELD0, 48 + y % 16), x % 64]
    p[FIELD0 // 16:] = FOLIAGE
    floor.lost = lost
    return q, p

TRUNKS = [(4, 5), (17, 3), (31, 6), (46, 4), (58, 3)]
GAPS = [(24, 4), (52, 3)]                               # daylight between the far trunks
def backdrop(landmark="trees", frame=0):
    """landmark: 'trees' (forest edge), 'mill' (over the treetops), 'stones' (in a glade) or 'plain' (the far wood only).
    All share the edges, clouds and forest floor, so a room can mix them. 'arena' is the boss room's, frame 0-2."""
    if landmark in ("arena", "grove"): return arena(frame if landmark == "arena" else None)
    cv = Canvas()
    cloud(cv, 44, 56, [(-34, 9), (-16, 19), (6, 25), (28, 14)])
    cloud(cv, 200, 30, [(-14, 8), (2, 16), (20, 9)])
    cloud(cv, 224, 78, [(-14, 8), (2, 16), (20, 9)])         # the same shape again saves patterns
    glade = (96, 192) if landmark == "stones" else (0, 0); mill = (112, 192) if landmark == "mill" else (0, 0)
    for x in range(W):                                  # the far wood: one deep green, trunks and daylight under it
        top = far_top(x)
        if mill[0] <= x < mill[1]: top = max(top, 96)
        if mill[0] and 132 <= x < 156: top = 96
        if glade[0] <= x < glade[1]: continue
        d = min(abs(x - glade[0] + 1), abs(x - glade[1])) if glade[1] else 99      # the glade's edge is a crown's side
        if d < 12: top = max(top, round(118 - 14 * math.sqrt(1 - ((12 - d) / 12.5) ** 2)))
        for y in range(top, FIELD0):
            c = 3
            for tx, w in TRUNKS:
                if 0 <= (x - tx) % 64 < w and y > 112 + tx % 5 * 2: c = 0
            for gx, w in GAPS:
                if c == 3 and 0 <= (x - gx) % 64 < w and 122 + (x - gx) % 64 % 3 < y < 142 - (x + gx) % 4: c = 1
            if not (d < 5 - (y - 128) / 4 and y > 126): cv.put(x, y, FOLIAGE, c)
    if landmark == "mill":
        windmill(cv, 144, 96)
        for x in range(128, 160):                       # black leaf tips stand up in front of its foot
            for i in range(round(1.5 + 2.2 * abs(math.sin(x * .45)))):
                if cv.p[95 - i, x] == STONE: cv.put(x, 95 - i, STONE, 0)
    # the mid layer's trees stand whole periods of the far wood apart, so equal trees share their patterns
    for t in {"trees": [(oak, 30, 154, 24), (fir, 74, 154, 88, 18), (fir, 138, 154, 88, 18), (oak, 222, 154, 24)], "plain": []}.get(landmark, [(oak, 30, 154, 24), (fir, 74, 154, 88, 18), (oak, 222, 154, 24)]): t[0](cv, *t[1:])
    bushes(cv)
    if landmark == "stones":
        trilithon(cv, 152, MEADOW)
        for x, w, h, lean in ((105, 14, 38, 1), (123, 10, 22, -1), (184, 11, 27, -1)): standing_stone(cv, x, MEADOW, w, h, lean)
    return floor(cv)

# ---------------------------------------------------------------- the boss arena: a big windmill whose sails turn
HUB, SAIL, STEPS = (128, 60), 48, 3                     # sail length; 3 steps of 30 degrees: four equal sails repeat every 90
def _sail(x, y, a):
    """the colour of the sails turned by a degrees at a point relative to the hub, or None: a spar and a cloth on a lattice"""
    for k in range(4):
        r = math.radians(a + 90 * k); t = x * math.cos(r) + y * math.sin(r); w = -x * math.sin(r) + y * math.cos(r)
        if not 0 <= t < SAIL - .5: continue
        if abs(w) < 2: return 0 if abs(w) >= 1.2 and t > 5 or t > SAIL - 2 else 2
        if 13 < t and 0 < w < 13:
            if w > 11.6 or t < 14.6 or t > SAIL - 2: return 0
            u = (t - 14.6) % 8
            return 0 if u > 6.8 else 3 if w < 3.6 or 7 < w < 8 else 2
    return None

def big_mill(cv, turn):
    """foot hidden behind the treetops at y = 112; sails turned by turn degrees, in front of the tower"""
    X, Y = HUB
    for y in range(58, 112):                            # the tower: tapered, lit from the right, rough courses
        hw = 17 + (y - 58) * .19
        for x in range(round(X - hw), round(X + hw) + 1):
            u = (x - X + hw) / (2 * hw); row = (y - 58) // 9; joint = (x - X + row % 2 * 9) % 18 == 0 and (row * 5 + (x - X) // 18) % 3 == 0
            c = 3 if u < .5 or u < .62 and (x + y) % 2 == 0 else 2      # mostly in shade, so that the pale sails stand out
            if (y - 58) % 9 == 8 and (x // 5 + row * 3) % 4 == 0 or joint and (y - 58) % 9 > 3: c = 3 if u > .62 else 0
            cv.put(x, y, STONE, 0 if x in (round(X - hw), round(X + hw)) else c)
    for y in range(36, 60):                             # the cap: a rounded wooden hood
        t = (y - 36) / 24; hw = 21 * math.sin(math.pi / 2 * min(1, t * 1.25 + .1)) ** .7
        for x in range(round(X - hw), round(X + hw) + 1):
            edge = x in (round(X - hw), round(X + hw)) or y in (36, 59); u = (x - X + hw) / (2 * hw + .01)
            cv.put(x, y, STONE, 0 if edge or (y - 36) % 6 == 5 and (x + y // 6 * 5) % 11 > 2 else 2 if u > .74 and y > 38 else 3)
    for y in range(92, 98):                             # a gallery round the tower
        for x in range(X - 32, X + 33): cv.put(x, y, STONE, 0 if y in (92, 97) or abs(x - X) == 32 or (x - X) % 8 == 0 else 2 if x > X - 12 else 3)
    for x0 in range(X - 32, X + 33, 8):                 # its rail
        for y in range(84, 92): cv.put(x0, y, STONE, 0)
    for x in range(X - 32, X + 33): cv.put(x, 84, STONE, 0)
    for y in range(74, 84):                             # a window
        for x in range(-4, 5):
            if y > 75 or abs(x) < 3: cv.put(X + x, y, STONE, 0 if abs(x) < 4 and y < 83 else 2)
    for y in range(Y - SAIL, Y + SAIL):
        for x in range(X - SAIL, X + SAIL):
            c = _sail(x + .5 - X, y + .5 - Y, turn)
            if c is not None: cv.put(x, y, STONE, c)
    for y in range(-5, 5):                              # the hub
        for x in range(-5, 5):
            d = math.hypot(x + .5, y + .5)
            if d < 5: cv.put(X + x, Y + y, STONE, 0 if d > 3.8 or d < 1 else 2 if x > -2 else 3)

def arena(frame=0):
    """frame None: the same wood and clouds without the mill, for the screens before the arena; almost every pattern is shared"""
    cv = Canvas(); X0, X1 = HUB[0] - SAIL, HUB[0] + SAIL
    if frame is None: X0 = X1 = -99
    cloud(cv, 40, 46, [(-14, 8), (2, 16), (20, 9)]); cloud(cv, 200, 30, [(-14, 8), (2, 16), (20, 9)])
    for x in range(W):                                  # the wood: dark, calm, without daylight between the trunks
        top = max(far_top(x), 96); d = 99 if frame is None else X0 - 1 - x if x < X0 else x - X1 if x >= X1 else -1
        if d < 0: top = 112
        elif d < 14: top = max(top, round(112 - math.sqrt(max(0, 196 - (14 - d) ** 2))))
        for y in range(top, FIELD0): cv.put(x, y, FOLIAGE, 0 if y > 116 + x % 64 // 9 and any(0 <= (x - tx) % 64 < w for tx, w in TRUNKS) else 3)
    if frame is not None: big_mill(cv, 30 * (frame % STEPS))
    for x in range(X0, X1):                             # leaf tips in front of its foot
        for i in range(round(2 + 5 * abs(math.sin(x * math.pi / 16)) + 1.5 * abs(math.sin(x * .9)))):
            cv.put(x, 111 - i, STONE, 0)
    for t in ((30, 154, 24), (222, 154, 24)): oak(cv, *t)
    bushes(cv); img, pal = floor(cv)
    if frame is None: return img, pal
    pal[:7, X0 // 16:X1 // 16] = STONE                  # cells that a sail leaves empty in one frame keep the same palette
    return img, pal

def fern(q, x0, y0, size, c, period=64):
    """fronds arching from one root, leaflets on both sides"""
    for s in (-1, 1):
        for k, a in enumerate((78, 52, 28)):
            n = size * (1, 1, .8)[k]
            for t in range(int(n)):
                u = t / n; x = x0 + s * (math.cos(math.radians(a)) * t + u * u * size * .35); y = y0 - math.sin(math.radians(a)) * t + u * u * size * .55
                L = round((1 - u) * 2.6) if t % 2 else 0
                for d in range(-L, L + 1):
                    Y = round(y + abs(d) * .7 + d * .3 * s)
                    if 0 <= Y < q.shape[0]: q[Y, round(x + d * .55) % period] = c

def _field():
    """64 x 64: the forest floor: trunks coming down through ferns of all sizes, over dark green undergrowth"""
    q = np.zeros((64, 64), np.uint8)
    for x in range(64):                                 # undergrowth: low mounds of the darkest green, open black between
        top = 30 + 9 * math.sin(2 * math.pi * x / 64 + .6) + 4 * math.sin(6 * math.pi * x / 64)
        for y in range(round(top), 48):
            if y < top + 5 + 3 * math.sin(x * .8) or (x * 5 + y * 3) % 7 == 0: q[y, x] = 3
    for x0, w, y1 in ((17, 7, 44), (37, 4, 32), (51, 6, 38)):                      # trunks, dim, with darker bark on the left
        for y in range(y1):
            flare = max(0, 3 - (y1 - y) // 2)
            q[y, [(x) % 64 for x in range(x0 - flare - 2, x0 + w + flare + 2)]] = 0
            for x in range(x0 - flare, x0 + w + flare): q[y, x % 64] = 0 if x < x0 + w * .45 and (x + y // 3) % 3 or (x * 7 + y // 4 * 5) % 11 == 0 else 3
    for x, y, n in ((6, 24, 17), (30, 40, 19), (47, 47, 12), (60, 45, 16)): fern(q, x, y, n, 3)
    for x, y, n in ((27, 21, 8), (10, 46, 13), (43, 36, 11), (57, 30, 7), (32, 47, 8)): fern(q, x, y, n, 2)
    q[48:] = 0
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
def _sets():
    o, s = {}, soil
    def add(n, p, q): o[n] = (p, q)
    quarter = lambda q, k: q[k // 2 * 16:k // 2 * 16 + 16, k % 2 * 16:k % 2 * 16 + 16]                  # k = 2 * (row % 2) + column % 2
    for k in range(4): add(f"soil_{k}", EARTH, s(k))
    for n, g in (("soil_a", soil_group(0)), ("soil_b", soil_group(1))):
        for k in range(4): add(n + str(k), EARTH, quarter(g, k))
    for k in range(4): add(f"deep_{k}", EARTH, quarter(deep(), k))
    add("soil_left", EARTH, side(s(0))); add("soil_right", EARTH, side(s(2), True)); add("soil_column", EARTH, side(side(s(0)), True))
    add("deep_left", EARTH, side(o["deep_0"][1])); add("deep_right", EARTH, side(o["deep_1"][1], True))
    add("soil_inner_left", EARTH, tuck(s(0))); add("soil_inner_right", EARTH, tuck(s(0), True)); add("soil_inner_both", EARTH, tuck(tuck(s(0)), True))
    add("soil_bottom", EARTH, under(s(0))); add("soil_bottom_left", EARTH, side_low(under(side(s(0))), False)); add("soil_bottom_right", EARTH, side_low(under(side(s(2), True)), True))
    add("soil_bottom_single", EARTH, side_low(side_low(under(side(side(s(0)), True)), False), True))
    add("grass_mid", EARTH, turf(s(0))); add("grass_mid_b", EARTH, turf(s(2), 1)); add("grass_mid_c", EARTH, turf(s(3), 2))
    add("grass_left", EARTH, cap_end(turf(side(s(0))))); add("grass_right", EARTH, cap_end(turf(side(s(2), True)), True))
    add("grass_single", EARTH, cap_end(cap_end(turf(side(side(s(0)), True))), True))
    add("ledge_left", EARTH, ledge(1, 0)); add("ledge_mid", EARTH, ledge(0, 0)); add("ledge_right", EARTH, ledge(0, 1)); add("ledge_single", EARTH, ledge(1, 1))
    add("ladder", EARTH, LADDER); add("ladder_top", EARTH, LADDER_TOP)
    sky = lambda q: np.where(q == 0, 1, q).astype(np.uint8)
    add("plank", EARTH, log()); add("plank_b", EARTH, log("", 1)); add("plank_left", EARTH, log("left")); add("plank_right", EARTH, log("right"))
    add("ladder_sky", EARTH, pegs()); add("ladder_sky_top", EARTH, pegs(True))
    add("spikes", STONE, SPIKES); add("spikes_down", STONE, SPIKES[::-1])
    for k in range(4): add(f"ruin_wall_{k}", STONE, ruin_wall(k))
    add("ruin_top", STONE, ruin_top()); add("ruin_top_b", STONE, ruin_top(1))
    for k in ("top", "mid", "base"): add(f"ruin_pillar_{k}", STONE, pillar(k))
    add("ruin_arch_left", STONE, arch()); add("ruin_arch_right", STONE, arch(True)); add("ruin_window", STONE, np.where(window() == 1, 0, window()).astype(np.uint8))
    for k in ("left", "right"): add(f"ruin_arch_{k}_dark", STONE, np.where(o[f"ruin_arch_{k}"][1] == 1, 0, o[f"ruin_arch_{k}"][1]).astype(np.uint8))
    add("ivy", FOLIAGE, ivy()); add("ivy_hang", FOLIAGE, ivy("hang")); add("ivy_long", FOLIAGE, ivy("long")); add("ivy_end", FOLIAGE, ivy("end")); add("pit_0", EARTH, pit(0)); add("pit_1", EARTH, pit(1)); add("pit", EARTH, np.zeros((16, 16), np.uint8))
    add("water_top", AIR, stream(0)); add("water", AIR, stream(1)); add("foam", AIR, foam()); add("reeds", FOLIAGE, REEDS); add("tuft", FOLIAGE, TUFT); add("fringe_0", FOLIAGE, fringe(0)); add("fringe_1", FOLIAGE, fringe(1)); add("mushroom", FOLIAGE, MUSHROOM)
    for k in range(4): add(f"waterfall_{k}", AIR, flow(2 * k))
    add("gate", EARTH, GATE)
    c = {}
    def cadd(n, p, q): c[n] = (p, q)
    dark = lambda q: np.where(q == 1, 0, q).astype(np.uint8)
    for k in range(4):                                  # the slabs run on from cell to cell
        cadd(f"rock_{k}", CROCK, rock_inner(k)); cadd(f"rock_floor_{k}", CROCK, rock_floor(k)); cadd(f"rock_ceiling_{k}", CROCK, rock_ceiling(k))
        cadd(f"rock_left_{k}", CROCK, rock_side(rock_inner(k))); cadd(f"rock_right_{k}", CROCK, rock_side(rock_inner(k), True))
    for n in ("ceiling", "left", "right"): c[f"rock_{n}"] = c[f"rock_{n}_0"]
    cadd("rock_floor_left", CROCK, rock_corner(rock_floor(0), False)); cadd("rock_floor_right", CROCK, rock_corner(rock_floor(1), True))
    cadd("rock_ceiling_left", CROCK, rock_corner(rock_ceiling(), False, True)); cadd("rock_ceiling_right", CROCK, rock_corner(rock_ceiling(1), True, True))
    cadd("rock_column", CROCK, rock_side(rock_side(rock_inner(0)), True)); cadd("rock_floor_single", CROCK, rock_corner(rock_corner(rock_floor(0), False), True))
    cadd("rock_ledge", CROCK, slab(0, 0)); cadd("rock_ledge_left", CROCK, slab(1, 0)); cadd("rock_ledge_right", CROCK, slab(0, 1)); cadd("rock_ledge_single", CROCK, slab(1, 1))
    cadd("plank", CROCK, wood(PLANK)); cadd("ladder", CROCK, wood(LADDER)); cadd("ladder_top", CROCK, wood(LADDER_TOP))
    cadd("spikes", CSTONE, SPIKES); cadd("spikes_down", CSTONE, SPIKES[::-1])
    for n in ("ruin_wall_0", "ruin_wall_1", "ruin_wall_2", "ruin_wall_3", "ruin_top", "ruin_top_b", "ruin_pillar_top", "ruin_pillar_mid", "ruin_pillar_base", "ruin_arch_left", "ruin_arch_right", "ruin_window"): cadd(n, CSTONE, dark(o[n][1]))
    cadd("water_top", CWATER, pool(0)); cadd("water", CWATER, pool(1)); cadd("foam", CWATER, foam())
    for k in range(4): cadd(f"waterfall_{k}", CWATER, flow(2 * k))
    cadd("crystal", CWATER, PEBBLES); cadd("pebbles", CWATER, PEBBLES); cadd("gate", CROCK, wood(GATE))
    return {"out": o, "cave": c}

def wood(q):                                            # the earth palette's wood in the cave's clay palette
    return np.choose(q, [0, 1, 2, 1]).astype(np.uint8)

def log(end="", k=0):
    """a fallen log: fills its cell, so it looks the same in front of anything. Bark all the way up, with only thin moss on
    it, so it is not taken for ground. Its ends show the rings"""
    q = np.full((16, 16), 2, np.uint8); q[0] = q[15] = 0; q[14, ::3] = 0; q[13, 5:11] = 3; q[1] = 3; q[2] = 3; q[3, ::2] = 3
    for a, b, d in (((0, 3, 2), (6, 11, 3), (13, 16, 2)), ((0, 4, 2), (9, 12, 3), (14, 16, 2)))[k]: q[1:d, a:b] = 1; q[d, a + 1:b - 1] = 1 if d < 3 else 2
    for x0, x1, y in ((1, 7, 8), (10, 15, 7), (4, 12, 11), (0, 2, 11)): q[y, x0:x1] = 3
    for x0, x1, y in ((8, 12, 9), (0, 4, 10), (13, 16, 10), (3, 9, 5)): q[y, x0:x1] = 0
    if k:                                               # a knot, and shelf fungus on the bark
        q[5:13, 1:10] = 2; q[6, 4:7] = q[11, 4:7] = 3; q[7, [3, 7]] = q[10, [3, 7]] = 3; q[8:10, 2] = q[8:10, 8] = 3; q[8, 4:6] = q[9, 5:7] = 0
        q[8, 11:15] = 3; q[9, 10:16] = 3; q[10, 11:15] = 0; q[11, 12:15] = 2
    if end:
        for y in range(16):
            for x in range(8):
                d = math.hypot((x - 4) * 1.75, y - 7.5); v = 0 if d > 7.4 else 3 if d > 5.6 or 2 < d < 3.7 else 2
                if x < 5 or v: q[y, x] = v
    return q[:, ::-1] if end == "right" else q

def pegs(top=False):
    """a tree trunk with rungs pegged to it"""
    q = np.full((16, 16), 2, np.uint8); q[:, 0] = q[:, 15] = 0
    for x, y0, y1 in ((3, 0, 5), (6, 8, 13), (10, 1, 6), (12, 9, 15), (4, 13, 16)): q[y0:y1, x] = 0
    for y in (3, 11): q[y:y + 2, 2:14] = 3; q[y + 2, 2:14] = 0; q[y - 1, 2:14] = 0; q[y:y + 2, 1] = q[y:y + 2, 14] = 0
    if top: q[0] = 0; q[1:4] = 3; q[2, 3:13] = 2; q[4] = 0; q[5:9] = 2; q[1:9, 0] = q[1:9, 15] = 0
    return q

def slab(left, right):
    q = rock_floor(0); q[6:, :] = 0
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
'p' a drop (found by itself when it is walled in)  'W' water  'F' waterfall  'D' gate  ',' tuft or crystal  'r' reeds  'm' mushrooms  'I' ivy  'P' pillar  '(' ')' arch  'O' window"""
OPEN = {"fringe_0", "fringe_1", "tuft", "mushroom", "reeds", "ivy_hang", "ivy_long", "ivy_end"}      # colour 1 is see-through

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

def soil_name(g, r, c, x0):
    """an inner soil cell's variant: by its depth below the surface, then by position; whole 2 x 2 blocks may take a group"""
    solid = lambda r, c: g[min(max(r, 0), 15)][min(max(c, 0), 15)] in "#RD"
    def depth(r, c):
        d = 0
        while r - d - 1 >= 0 and solid(r - d - 1, c): d += 1
        return d + 9 * (r == d)                         # solid to the top of the screen: deep
    low = lambda r, c: min(depth(r, x) for x in (c - 1, c, c + 1))
    inner = lambda r, c: all(solid(y, x) for y in (r - 1, r, r + 1) for x in (c - 1, c, c + 1))
    d = low(r, c); k = r % 2 * 2 + c % 2; R, C = r // 2 * 2, c // 2 * 2; v = noise(C // 2 + 8 * x0, R, 1)
    if d >= 3 and (low(r, c - 1) >= 3 or low(r, c + 1) >= 3): return f"deep_{k}"
    if v < .7 and all(inner(y, x) and low(y, x) < 3 for y in (R, R + 1) for x in (C, C + 1)): return f"soil_{'a' if v < .35 else 'b'}{k}"
    return f"soil_{int(noise(c + 16 * x0, r) * 4)}"

def compose(rows, tset="out", landmark="trees", x0=0, frame=0):
    """rows: 16 strings of 16 cells (15 are enough). Beyond the screen's edge the terrain goes on. x0: screen number, varies the soil"""
    g = [list(r) for r in rows]; g += [list(g[-1])] * (16 - len(g)); T = TILES[tset]
    img, pal = (backdrop(landmark, frame) if tset == "out" else cave_backdrop()); img = img.copy(); pal = pal.copy()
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
                    if u: n = "soil_bottom" + end if not d else {"": soil_name(g, r, c, x0), "_left": "soil_left", "_right": "soil_right", "_single": "soil_column"}[end]
                    elif d: n = {"": ("grass_mid", "grass_mid_b", "grass_mid_c")[int(v * 3)]}.get(end, "grass" + end)
                    else: n = "ledge" + (end or "_mid")
                    if u and d and r:
                        a, b = (0 <= x < 16 and at(r, x) == "#" and at(r - 1, x) not in "#RD^WHv" for x in (c - 1, c + 1))       # lower ground beside: its turf runs in
                        if not end and (a or b): n = "soil_inner_" + ("both" if a and b else "left" if a else "right")
                        elif n in ("soil_left", "soil_right") and all(at(r - i, c) in "#RD" for i in range(1, 4)): n = n.replace("soil", "deep")
                else:
                    k = r % 2 * 2 + c % 2
                    if u: n = {"": f"rock_{k}", "_left": f"rock_left_{k}", "_right": f"rock_right_{k}", "_single": "rock_column"}[end] if d else {"_single": "rock_ceiling", "": f"rock_ceiling_{k}"}.get(end, "rock_ceiling" + end)
                    elif d: n = f"rock_floor_{k}" if not end else "rock_floor" + end
                    else: n = "rock_ledge" + end
            elif ch == "R": n = ("ruin_top" if v < .7 else "ruin_top_b") if at(r - 1, c) not in "ROD()#I" else f"ruin_wall_{0 if v < .4 else 1 if v < .5 else 2 if v < .85 else 3}"
            elif ch == "H":
                top = at(r - 1, c) != "H" and r; inside = at(r, c - 1) in "#R" or at(r, c + 1) in "#R" or tset == "cave"
                n = ("ladder" if inside else "ladder_sky") + ("_top" if top else "")
            elif ch == "P": n = "ruin_pillar_" + ("top" if at(r - 1, c) != "P" else "base" if at(r + 1, c) != "P" else "mid")
            elif ch == "I": n = "ruin_wall_0" if tset == "cave" else "ivy" if "R" in (at(r, c - 1), at(r, c + 1), at(r + 1, c)) else "ivy_end" if at(r - 1, c) == "I" else "ivy_long" if at(r + 1, c) == "I" else "ivy_hang"
            elif ch == "W": n = "water" if at(r - 1, c) == "W" else "water_top"
            elif ch == "=": n = "plank" + ("" if tset == "cave" else ("_b" if v < .35 else "") if at(r, c - 1) == at(r, c + 1) == "=" else "_left" if at(r, c + 1) == "=" else "_right" if at(r, c - 1) == "=" else "")
            else: n = {"m": "mushroom" if tset == "out" else "crystal", "^": "spikes", "v": "spikes_down", "F": "waterfall_0", "D": "gate", ",": "tuft" if tset == "out" else "crystal", "r": "reeds" if tset == "out" else "crystal", "(": "ruin_arch_left", ")": "ruin_arch_right", "O": "ruin_window"}.get(ch)
            if tset == "out" and ch in "()" and pal[r, c] == FOLIAGE: n += "_dark"
            if ch == "W" and at(r - 1, c) == "F": n = "foam"
            if n is None and tset == "out" and hole[r][c]: n = {1: "pit_0", 2: "pit_1"}.get(hole[r][c], "pit")
            if n is None and ch == "." and tset == "out" and r < 15 and at(r + 1, c) == "#" and c % 2 and pal[r, c] == FOLIAGE: n = f"fringe_{c // 2 % 2}"
            if not n: continue
            sl = (slice(r * 16, r * 16 + 16), slice(c * 16, c * 16 + 16))
            if tset == "out" and n in OPEN and pal[r, c] in (AIR, FOLIAGE):     # what is behind shows through colour 1
                q = T[n][1]
                if pal[r, c] == FOLIAGE: img[sl] = np.where(q == 1, img[sl], q); continue
            pal[r, c], img[sl] = T[n]
    return img, pal

# ---------------------------------------------------------------- counts, checks and pictures
def patterns(img, rows=(0, 16)):
    return {img[y:y + 8, x:x + 8].tobytes() for y in range(rows[0] * 16, rows[1] * 16, 8) for x in range(0, W, 8)}

def pack_arena(frames, others=(), split=None):
    """frames: compose(..., "arena", frame=0..2) images; others: images that share the sets, such as the corridor's.
    -> dict: split; ids, other_ids: 32 x 32 pattern numbers (rows above split and the split row itself: sky set, below: ground set);
    sky: three lists of 256 patterns (bytes, 64 a pattern) that differ only in $00-$7F; ground: 256 patterns.
    The split row's patterns have the same number, from $81 up, in both sets; 0 is blank."""
    cut = lambda q: [[q[y:y + 8, x:x + 8].tobytes() for x in range(0, W, 8)] for y in range(0, 256, 8)]; F = [cut(q) for q in frames]; O = [cut(q) for q in others]; blank = bytes(64)
    move = {tuple(f[y][x] for f in F) for y in range(32) for x in range(32)}; move = sorted(t for t in move if len(set(t)) > 1)
    low = max(y for y in range(32) for x in range(32) if len({f[y][x] for f in F}) > 1) // 2 + 1; still = [F[0]] + O; used = lambda a, b: {k for f in still for r in f[a:b] for k in r} - {blank}
    def fit(k):
        both = used(2 * k, 2 * k + 2); sky = {q for f in O for r in f[:2 * k] for q in r} | {F[0][y][x] for y in range(2 * k) for x in range(32) if len({f[y][x] for f in F}) == 1}
        return both, sky - both - {blank}, used(2 * k + 2, 32) - both
    if split is None: split = min(range(low, 13), key=lambda k: max(len(fit(k)[0]) + 1 + len(fit(k)[1]), len(fit(k)[0]) + 1 + len(fit(k)[2])))
    both, sky, ground = (sorted(v) for v in fit(split)); assert split >= low and len(move) < 128, (split, low, len(move))
    room_up = 127 - len(both); assert room_up >= 0 and len(sky) <= room_up + 127 - len(move) and len(both) + len(ground) <= 255, ("sky", len(move), len(both), len(sky), "ground", len(ground))
    S = [[blank] * 256 for _ in F]; G = [blank] * 256; sid, gid = {blank: 0}, {blank: 0}; mid = {}
    for i, t in enumerate(move): mid[t] = i + 1
    for i, q in enumerate(both): sid[q] = gid[q] = 129 + i
    free = list(range(129 + len(both), 256)) + list(range(1 + len(move), 128))
    for i, q in zip(free, sky): sid[q] = i
    for i, q in zip(list(range(1, 129)) + list(range(129 + len(both), 256)), ground): gid[q] = i
    for t, i in mid.items():
        for f, q in enumerate(t): S[f][i] = q
    for q, i in sid.items():
        for f in S: f[i] = q
    for q, i in gid.items(): G[i] = q
    name = lambda f, y, x: sid[f[y][x]] if y < 2 * split + 2 else gid[f[y][x]]
    ids = np.array([[mid.get(tuple(f[y][x] for f in F)) or name(F[0], y, x) for x in range(32)] for y in range(32)], np.uint8)
    out = dict(split=split, ids=ids, other_ids=[np.array([[name(f, y, x) for x in range(32)] for y in range(32)], np.uint8) for f in O], sky=S, ground=G,
               count=dict(moving=len(move), split_row=len(both), sky=len(sky), ground=len(ground)))
    for f, chr_, src in [(ids, S[k], F[k]) for k in range(len(F))] + [(i, S[k], o) for i, o in zip(out["other_ids"], O) for k in range(len(F))]:           # read it back
        assert all((G if y >= 2 * split + 2 else chr_)[f[y, x]] == src[y][x] for y in range(32) for x in range(32))
    return out

NES = None
def rgb(img, pal, tset):
    global NES
    if NES is None:
        import importlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); NES = importlib.import_module("plains2chr").NES
    col = np.array([[NES[0x0F], *[NES[c] for c in p]] for p in PAL[tset]], np.uint8)
    return col[np.repeat(np.repeat(pal, 16, 0), 16, 1), img]

def tile_patterns(tset): return {q[y:y + 8, x:x + 8].tobytes() for _, q in TILES[tset].values() for y in (0, 8) for x in (0, 8)}

def room(screens):
    """(patterns in the sky set, in the ground set, split row) of the best split for a room of compose() images; both must be <= 256"""
    f = lambda a: len(set().union(*(patterns(i, a) for i in screens))); return min(((f((0, r + 1)), f((r, 16)), r) for r in range(5, 13)), key=lambda t: max(t[:2]))

def report():
    for t in ("out", "cave"): print(f"{t}: {len(TILES[t])} metatiles, {len(tile_patterns(t))} patterns with every tile used")
    B = {k: backdrop(k)[0] for k in ("trees", "mill", "stones", "plain")}
    for k in B: print(f"scenery {k}: whole {len(patterns(B[k]))}, rows 0-8 {len(patterns(B[k], (0, 9)))}, rows 9-15 {len(patterns(B[k], (9, 16)))}")
    use = {n: q for n, (p, q) in TILES["out"].items() if not n.startswith("ruin")}; ground = {q[y:y + 8, x:x + 8].tobytes() for q in use.values() for y in (0, 8) for x in (0, 8)}
    for a, b in (("trees", "mill"), ("trees", "stones"), ("mill", "stones"), ("plain", "mill")):
        for r in (7, 8, 9):
            k = [set().union(*(patterns(B[l], q) for l in (a, b))) for q in ((0, r + 1), (r, 16))]
            print(f"a room with {a} + {b}, split at row {r}: sky set {len(k[0])}, ground set with every tile but the ruin's {len(k[1] | ground)}, with those too {len(k[1] | tile_patterns('out'))}")
    print("cave set, scenery plus every cave tile:", len(patterns(cave_backdrop()[0]) | tile_patterns("cave")))

def check():
    for t, S in TILES.items():
        for n, (p, q) in S.items(): assert q.shape == (16, 16) and q.max() < 4 and 0 <= p < 4, (t, n)
    for n, k in (("grass_mid", 0), ("grass_mid_b", 1), ("grass_mid_c", 2), ("grass_left", 0), ("grass_right", 0), ("grass_single", 0), ("ledge_mid", 1)):      # no black inside the grass
        q = TILES["out"][n][1]
        for x in range(5, 11): assert (q[:TURFS[k][x] - 1, x] != 0).all(), (n, x)
    for n in ("0", "1", "2", "3", "a0", "a1", "a2", "a3", "b0", "b1", "b2", "b3"):                          # layer lines meet at the cell borders
        q = TILES["out"]["soil_" + n][1]
        if n in "0123" or n[1] in "02": assert q[3, 0] == 3 and q[11, 0] == 3, n
        if n in "0123" or n[1] in "13": assert q[3, 15] == 3 and q[11, 15] == 3, n
    for k in ("plain", "trees", "mill", "stones"):
        b, pb = backdrop("plain"); a, pa = backdrop(k)
        assert not floor.lost, (k, floor.lost)     # no cell needed two palettes
        assert (a[:, [0, 255]] == b[:, [0, 255]]).all(), k; assert (pa[10:] == pb[10:]).all() and (a[160:] == b[160:]).all()

if __name__ == "__main__":
    if "-n" not in sys.argv: check()
    report()
    if len(sys.argv) > 1:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import meadow_pictures; meadow_pictures.main(sys.argv[1])
