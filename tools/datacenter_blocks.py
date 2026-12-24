"""The data centre's 16 x 16 background blocks, drawn here. Four places, each with its own walls, floor and things to stand on:
  bay   the loading dock at night: windows over the city, red containers, a hazard stripe along the edge of the floor
  hall  server aisles: glass cabinets, corridors between them, cable trays
  duct  the cooling plant: fans in housings, coolant pipes, gauges, riveted plates
  core  the machine room: circuit boards with running lights, glass columns
blocks(f): name -> (palette, picture) at picture f of the moving ones. Pixels 0-3 of the palettes in tools/datacenter_stage.py (AREAS):
0 steel, 1 what one climbs on (containers, racks, tanks), 2 the far wall, 3 power (contacts, cache blocks)."""
import numpy as np
FRAMES = 4
MOVES = ['spark0', 'spark1', 'hall.tray', 'rack', 'racktop', 'core.trace', 'core.col0', 'core.col1', 'duct.fan0', 'duct.fan1', 'duct.fan2', 'duct.fan3', 'duct.pipe0', 'duct.pipe1', 'duct.air', 'vent']      # in this order in CHR
PERIOD = {'bay': 5, 'hall': 7, 'duct': 1, 'core': 3, 'term': 10}                                                                   # frames a picture
def art(text, key='.-o#'): return np.array([[key.index(c) for c in r] for r in text.split()], 'u1')
z = lambda c=0, h=16, w=16: np.full((h, w), c, 'u1')
def quad(B, name, pal, t):
    for k in range(4): B[f'{name}{k}'] = (pal, t[k // 2 * 16:k // 2 * 16 + 16, k % 2 * 16:k % 2 * 16 + 16])

def steel(B):
    # ---- loading dock: a lip with a hazard stripe, concrete slabs with joints
    t = z(1); t[0] = 3; t[1] = 2; t[2] = 0
    for y in range(3, 8):
        for x in range(16): t[y, x] = 2 if (x + y) % 8 < 4 else 0
    t[8] = 0; t[9] = 2; t[15] = 0; t[12, 3] = t[12, 11] = 0; B['bay.floor'] = (0, t)
    s = z(1, 32, 32); s[31] = s[:, 31] = 0; s[0] = s[:, 0] = 2; s[0, 31] = s[31, 0] = 0
    for y, x in ((5, 6), (6, 20), (13, 25), (19, 9), (24, 17), (26, 4), (11, 13)): s[y, x:x + 2] = 0; s[y + 1, x] = 2
    s[4, 4] = s[4, 27] = s[27, 4] = s[27, 27] = 0; quad(B, 'bay.under', 0, s)
    # a pillar of the dock and the wall at the stage's edge
    t = z(1); t[:, 0] = 3; t[:, 1] = 2; t[:, 14:] = 0; t[:, 5] = t[:, 10] = 0; t[:, 6] = 2; t[0] = 2; t[0, 14:] = 0; t[15] = 0; t[3, 3] = t[11, 3] = t[3, 12] = t[11, 12] = 3; B['bay.wall'] = (0, t)
    # ---- server hall: a floor of raised tiles, cables underneath
    t = z(1); t[0] = 3; t[1:3] = 2; t[3] = 1; t[4] = 0; t[0:4, 15] = 0; t[1:3, 0] = 3; t[5:] = 0
    t[5:, 6:10] = 1; t[5:, 6] = 2; t[5, 4:12] = 2; t[6, 4:12] = 1; t[9, :6] = t[9, 10:] = 1; t[12, :6] = t[12, 10:] = 1; t[13, :6] = t[13, 10:] = 1; t[15] = 1; B['hall.floor'] = (0, t)
    t = z(1); t[0] = 2; t[15] = 0; t[:, 15] = 0; t[:, 0] = 2; t[15, 0] = 0
    for y in (4, 7, 10): t[y, 3:13] = 0; t[y + 1, 3:13] = 2
    t[2, 2] = t[2, 13] = t[13, 2] = t[13, 13] = 0; B['hall.under'] = (0, t)
    t = z(1); t[0] = 3; t[:, 0] = 2; t[15] = 0; t[:, 15] = 0; t[1, 1:15] = 2; t[3:13, 3:13] = 0; t[12, 4:13] = 2; t[4:13, 12] = 2; t[5:7, 5:11] = t[9:11, 5:11] = 1; t[5, 5:11] = t[9, 5:11] = 2; B['hall.wall'] = (0, t)
    # ---- the core: dark blocks, a bright seam
    t = z(1); t[0] = 3; t[1:3] = 2; t[3] = 0; t[4:6] = 3; t[4, ::4] = 2; t[6] = 0; t[7] = 2; t[15] = 0; t[8:15, 7] = 0; t[8:15, 8] = 2; t[11, 2:6] = t[11, 10:14] = 0; B['core.floor'] = (0, t)
    s = z(1, 32, 32); s[0] = s[:, 0] = 2; s[31] = s[:, 31] = 0; s[4:28, 4:28] = 0; s[5:27, 5:27] = 1; s[27, 5:28] = 2; s[5:28, 27] = 2
    s[10, 8:16] = 0; s[10:16, 16] = 0; s[16, 16:24] = 0; s[21, 8:14] = 0; s[10, 7:9] = 3; s[16, 23:25] = 3; s[21, 7:9] = 3; s[21, 14:16] = 2; quad(B, 'core.under', 0, s)
    t = z(1); t[:, 0] = 3; t[:, 1] = 2; t[:, 15] = 0; t[0, 2:15] = 2; t[15] = 0; t[3:13, 5:11] = 0; t[4:12, 6:10] = 3; t[4:12, 9] = 2; t[11, 6:10] = 2; B['core.wall'] = (0, t)
    # ---- everywhere: ladder, door, duct
    t = z(); t[:, 2] = t[:, 12] = 3; t[:, 3] = t[:, 13] = 2
    for y in (2, 10): t[y, 4:12] = 3; t[y + 1, 4:12] = 2; t[y + 2, 4:12] = 1
    B['ladder'] = (0, t)
    t = z(1); t[:, 0] = 2; t[:, 15] = 0; t[0] = 3; t[14:] = 0
    for y in (3, 6, 9): t[y, 2:14] = 2; t[y + 1, 2:14] = 0
    t[11:13, 6:10] = 3; B['door'] = (0, t)
    t = z(1); t[0] = 3; t[1] = 2; t[2, :] = 1; t[4:12] = 0; t[14] = 0; t[15] = 2
    for x in range(1, 16, 4): t[4:12, x:x + 2] = 1; t[4:12, x] = 2
    t[13] = 2; B['duct'] = (0, t)

def casing(B):
    """cooling plant: everything solid is one casing, put together from quarters by what lies around it: frost on top, a rail round
    the sides and the underside, plates in running bond inside. B['duct.mass<phase><8 bits: solid at NW N NE W E SW S SE>']"""
    fill = z(1, 32, 32); fill[15::16] = 0; fill[::16] = 2; fill[:, 31] = 0        # plates along the edges, 32 x 16
    deep = z(0, 32, 32)                                                   # inside them the fins of the radiator
    for x in range(1, 32, 4): deep[:, x:x + 2] = 1
    deep[12:16] = 0; deep[13] = 2; deep[14] = 1
    frost = art("""################ ################ o##oo#####o####o .oo..o###o.o##o. ......o#o...oo.. .......o........ ................ oooooooooooooooo""")
    left = z(); left[:, 0] = 3; left[:, 1:3] = 2; left[:, 3] = 1; left[:, 4] = 0; left[5:7, 1] = 0; left[6, 2] = 1; left[13:15, 1] = 0; left[14, 2] = 1
    right = z(); right[:, 11] = 0; right[:, 12] = 2; right[:, 13:15] = 1; right[:, 15] = 0; right[5:7, 13] = 0; right[13:15, 13] = 0
    under = z(); under[11] = 0; under[12] = 2; under[13:15] = 1; under[15] = 0; under[13, 2:4] = under[13, 10:12] = 0
    for phase in range(4):
        base = fill[phase // 2 * 16:][:16, phase % 2 * 16:][:, :16]
        for m in range(256):
            nw, n, ne, w, e, sw, s, se = ((m >> k) & 1 for k in range(7, -1, -1)); t = (deep[phase // 2 * 16:][:16, phase % 2 * 16:][:, :16] if m == 255 else base).copy()
            for y, x, v, h, d in ((0, 0, n, w, nw), (0, 8, n, e, ne), (8, 0, s, w, sw), (8, 8, s, e, se)):
                q = (slice(y, y + 8), slice(x, x + 8)); side = left if x == 0 else right; cols = slice(0, 5) if x == 0 else slice(11, 16)
                if not h: t[y:y + 8, cols] = side[y:y + 8, cols]
                if not v:
                    if y == 0:
                        t[q] = frost[:8, x:x + 8]
                        if not h: t[7, cols] = side[7, cols]; t[2:7, 0 if x == 0 else 15] = side[2:7, 0 if x == 0 else 15]; t[0, 0 if x == 0 else 15] = 0; t[1, 15 if x else 0] = 2
                    else:
                        t[11:16, x:x + 8] = under[11:16, x:x + 8]
                        if not h:
                            for r in range(11, 15): t[r, cols] = side[r % 4, cols] if (r < 12) else t[r, cols]
                            t[15, x:x + 8] = 0; e0 = 0 if x == 0 else 15; t[11:14, e0] = side[11, e0]; t[14, e0] = 0
                            if x == 0: t[11:13, 1:3] = 2
                            else: t[11:14, 12] = 2
                elif h and not d:                           # an inner corner: the rail turns
                    if y == 0: t[0:5, cols] = 1; t[4, cols] = 0; t[0:5, 4 if x == 0 else 11] = 0; t[0, 0 if x == 0 else 15] = 2
                    else: t[11:16, cols] = 1; t[11, cols] = 0; t[11:16, 4 if x == 0 else 11] = 0; t[15, 0 if x == 0 else 15] = 2
            B[f'duct.mass{phase}{m:02X}'] = (0, t)

def climb(B, f):
    # a container: ribs, doors with bars; top edge
    t = z(1); t[:, 0::4] = 0; t[:, 1::4] = 2; t[15] = 1; B['box'] = (1, t)
    t = t.copy(); t[0] = 3; t[1] = 2; t[2] = 1; t[3] = 0; B['boxtop'] = (1, t)
    lit = lambda k: (k * 5 + f * (1 + k % 3)) % 4
    def rack(top):
        t = z(1); t[:, 0] = 2; t[:, 15] = 0; y0 = 4 if top else 0
        for k, y in enumerate(range(y0, 16, 4)):
            t[y:y + 3, 2:14] = 0; t[y, 2:14] = 0; t[y + 1, 3:8] = 1; t[y + 1, 9:13] = 1
            c = lit(k + 2 * top); t[y + 1, 9 + c] = 3; t[y + 1, 9 + (c + 2) % 4] = 2
        if top: t[0] = 3; t[1:3] = 2; t[3] = 1; t[1:3, 15] = 1
        return t
    B['racktop'], B['rack'] = (1, rack(1)), (1, rack(0))
    # a tank of coolant: round from left to right, a band at the top
    t = z(1); t[:, 0] = 0; t[:, 1] = 1; t[:, 3:5] = 3; t[:, 5:8] = 2; t[:, 12:15] = 1; t[:, 15] = 0; t[7] = 1; t[8] = 0; t[7, 3:5] = 2; B['tank'] = (1, t)
    t = t.copy(); t[0] = 3; t[1:3] = 2; t[3] = 0; t[5] = 1; B['tanktop'] = (1, t)

def power(B, f):
    # live contacts: two prongs a block, a spark that jumps from tip to tip
    for q in range(2):
        t = z(); t[13:] = 1; t[13] = 2; t[15] = 0
        for x in (1, 9): 
            for k, w in enumerate((1, 1, 1, 2, 2, 3, 3)): t[6 + k, x + 3 - w:x + 3 + w] = 2; t[6 + k, x + 3 - w] = 3; t[6 + k, x + 2 + w] = 1
        s = (f + 2 * q) % 4; c = 3 if s < 2 else 11
        if s % 2 == 0: t[1:7, c:c + 2] = 3; t[3:5, c - 2:c + 4] = 3; t[2, c - 1:c + 3] = t[5, c - 1:c + 3] = 3
        else:                                              # the arc
            for x in range(8): t[(3, 2, 4, 2, 1, 3, 1, 4)[x], (c + x) % 16] = 3; t[(4, 3, 5, 3, 2, 4, 2, 5)[x], (c + x) % 16] = 2
        B[f'spark{q}'] = (3, t); B[f'hang{q}'] = (3, t[::-1])                          # hang: from a ceiling, tips down
    t = z(); t[0] = t[:, 0] = 3; t[1:15, 1:15] = 2; t[15] = t[:, 15] = 1; t[4:12, 4:12] = 1; t[5:11, 5:11] = 0; t[6:10, 6] = t[6:10, 9] = 3; t[7, 6:10] = 3; B['cache'] = (3, t)
    # a vent in the floor: slots, air
    t = z(0); t[0:2] = 3; t[2] = 2; t[0:3, 2:14] = 0; t[14] = 2; t[15] = 1; t[:, 0:2] = 2; t[:, 14:] = 1; t[:, 0] = 3            # a shaft: its rim, chevrons that run upwards
    for k in range(3):
        y = (k * 8 + 8 - f * 2) % 16
        for i in range(6):
            for w, c in ((0, 3), (1, 2)):
                r = y + i // 2 + w
                if r < 14: t[r, 7 - i] = t[r, 8 + i] = c
    B['vent'] = (0, t)

def bay(B):
    # the ceiling: trusses; a window of 3 x 6 blocks between pillars; a wall below with a pipe
    s = z(0, 32, 32); s[0:3] = 2; s[1] = 1; s[27:30] = 2; s[28] = 1
    for x in range(32): y = 3 + abs(x - 16) * 24 // 16 if x else 27; s[max(3, min(26, y)), x] = 2; s[max(3, min(26, y + 1)), x] = 1
    quad(B, 'bay.truss', 2, s)
    t = z(); t[:, 0:2] = t[:, 14:] = 1; t[:, 2:14] = 1; t[:, 3] = 2; t[:, 7:9] = 0; t[:, 12] = 0; t[7, 1:15] = 0; t[8, 1:15] = 2; B['bay.pillar'] = (2, t)
    t = z(); t[0:12] = 1; t[1] = 2; t[5:8] = 0; t[5:7, 2::4] = 2; t[12] = 2; B['bay.sill'] = (2, t)              # over the window: a rail
    stars = lambda *p: [(y, x) for y, x in p]
    for k, p in enumerate((((3, 4), (9, 12), (13, 2)), ((6, 9), (12, 13)), ((2, 2), (11, 6)))):
        t = z()
        for y, x in p: t[y, x] = 2 if k else 3
        B[f'bay.sky{k}'] = (2, t)
    yy, xx = np.mgrid[:32, :48] - 15.5; xx = xx - 8; r = np.hypot(yy, xx); s = z(0, 32, 48); s[r < 13] = 3                # in the middle of its window
    for cy, cx, cr in ((-5, 4, 3.2), (5, -5, 2.6), (6, 6, 1.8), (-7, -5, 1.6)): q = np.hypot(yy - cy, xx - cx); s[q < cr] = 2
    s[(r < 13) & (np.hypot(yy + 3, xx - 4) > 14)] = 2; s[4, 3] = s[27, 44] = s[9, 42] = 3
    for k in range(6): B[f'bay.moon{k}'] = (2, s[k // 3 * 16:k // 3 * 16 + 16, k % 3 * 16:k % 3 * 16 + 16])
    def houses(hs, seed, base=0):                          # a row of buildings, lit windows
        t = z(1) if base else z()
        x = 0
        for k, (w, h) in enumerate(hs):
            t[16 - h:, x:x + w] = 1
            for y in range(16 - h + 2, 16, 3):
                for q in range(x + 1, x + w - 1, 2):
                    if (y * 7 + q * 13 + seed * 5 + k) % 5 < 2: t[y, q] = 3
            x += w
        return t
    for k, hs in enumerate((((5, 9), (6, 13), (5, 5)), ((4, 5), (7, 11), (5, 14)), ((6, 14), (5, 7), (5, 10)))): B[f'bay.top{k}'] = (2, houses(hs, k))
    for k in range(3): t = houses(((5, 16), (6, 16), (5, 16)), k + 3, 1); t[:, 5] = 0 if k == 1 else 1; B[f'bay.town{k}'] = (2, t)
    t = z(1); t[0] = 2; t[1] = 2; t[2] = 0; t[8:12] = 2; t[9:11] = 1; t[12] = 0; t[15] = 0; t[3:8, 15] = t[13:, 15] = 0; B['bay.low0'] = (2, t)
    t = z(1); t[0] = 0; t[:, 15] = 0; t[14:] = 0; t[14] = 2; t[5, 3:12] = t[8, 3:12] = 0; B['bay.low1'] = (2, t)
    # a shutter: closed, for the dock's wall
    t = z(1); t[3::4] = 0; t[0::4] = 2; B['bay.shut'] = (2, t)

def hall(B, f):
    t = z(); t[1] = 1; t[14] = 1; t[3:5] = 1; t[6:8] = 1; t[9:12] = 1; t[2:14, 7] = 1; t[3] = t[9] = 2                              # pulses: 4 pixels a picture, both ways
    for x in range(6): t[3, (f * 4 + x) % 16] = 3; t[10, (8 - f * 4 + x) % 16] = 3
    t[6, (f * 8 + 3) % 16] = t[6, (f * 8 + 4) % 16] = 3; B['hall.tray'] = (2, t)
    s = z(0, 32, 32); s[:, 5:7] = s[:, 25:27] = 1; s[:, 13:19] = 1; s[:, 14] = 2; s[8:10, 3:9] = s[8:10, 23:29] = 2; s[20:22, 11:21] = 2; s[30] = 1; quad(B, 'hall.drop', 2, s)
    t = z(); t[4:7] = 2; t[5] = 3; t[7] = 1; t[4:8, 0] = t[4:8, 15] = 1; t[0:4, 3] = t[0:4, 12] = 1; B['hall.lamp'] = (2, t)
    # a cabinet, 32 wide: frame, glass, units with lights
    for k in range(4):
        s = z(0, 16, 32); s[:, 0:2] = 1; s[:, 30:] = 1; s[:, 0] = 2; s[:, 3] = s[:, 28] = 1
        for j, y in enumerate((1, 6, 11)):
            kind = (k * 3 + j) % 4
            s[y:y + 4, 5:27] = 1; s[y, 5:27] = 2 if kind == 0 else 1
            if kind == 0: s[y + 2, 7:20:2] = 0; s[y + 2, 22] = 3; s[y + 2, 24] = 2
            if kind == 1: s[y + 1:y + 3, 7:25] = 0; s[y + 1, 8 + 3 * k % 9] = 3; s[y + 2, 12:20] = 2
            if kind == 2: s[y + 1:y + 3, 7:11] = s[y + 1:y + 3, 13:17] = s[y + 1:y + 3, 19:23] = 0; s[y + 3, 25] = 3
            if kind == 3: s[y:y + 4, 5:27] = 0; s[y + 1, 6:26:3] = 1
        B[f'hall.cabL{k}'], B[f'hall.cabR{k}'] = (2, s[:, :16]), (2, s[:, 16:])
    s = z(1, 16, 32); s[0:2] = 2; s[2] = 0; s[5:11, 4:28] = 0; s[6:10, 5:27] = 1; s[7, 6:16] = 3; s[7, 20:22] = 2; s[13:] = 0; s[14:, 3:29] = 1; s[14, 3:29] = 2; s[3:13, 0] = 2; B['hall.capL'], B['hall.capR'] = (2, s[:, :16]), (2, s[:, 16:])
    # the aisle, 32 x 128: floor and ceiling run to a point, lamps and racks get smaller
    s = z(0, 128, 32)
    for y in range(128):
        for x in range(32):
            u, v = abs(x - 15.5), abs(y - 58.0); d = max(u / 15.5, v / 70)
            if u / 15.5 >= v / 70:                       # a side: racks
                q = int(9 / max(d, .12)) ; s[y, x] = 1 if q % 3 else 0
                if u > 14: s[y, x] = 2
                elif int((y - 58) / max(d, .12) / 6) % 2 and q % 3 == 1: s[y, x] = 0
            elif y > 58: s[y, x] = 1 if int(8 / d) % 2 else 0
            else: s[y, x] = 3 if u < 3.4 * d and int(9 / d) % 2 else 0
    s[52:64, 13:19] = 0; s[54:62, 14:18] = 2; s[56:60, 15:17] = 3
    for k in range(16): B[f'hall.aisle{k}'] = (2, s[k // 2 * 16:k // 2 * 16 + 16, k % 2 * 16:k % 2 * 16 + 16])

def duct(B, f):
    def two(name, s): B[name + '0'], B[name + '1'] = (2, s[:, :16]), (2, s[:, 16:])
    # the wall: plates of 32 x 32, louvres in a frame
    s = z(0, 32, 32); s[1:31, 1:31] = 1; s[3:29, 3:29] = 0
    for y in range(5, 28, 4): s[y, 5:27] = 1
    for y, x in ((2, 2), (2, 29), (29, 2), (29, 29)): s[y, x] = 2
    quad(B, 'duct.back', 2, s)
    # round pipes: dark edge, body, shine, body, shade. PIPE is a cut through one of 24
    cut = np.array([0, 1, 1, 1, 2, 2, 3, 3, 2, 2, 2, 2, 2, 2, 2, 1, 2, 1, 1, 1, 1, 1, 1, 0], 'u1'); small = np.array([0, 1, 2, 3, 3, 2, 2, 2, 2, 1, 2, 1, 1, 0], 'u1')
    def lay(s, y0=1): s[y0:y0 + 14] = small[:, None]; return s
    m = lay(z(0, 16, 32)); B['duct.main'] = (2, m[:, :16])
    t = m[:, :16].copy(); t[0:16, 3:13] = 0; t[0:16, 4:12] = np.concatenate(([1], small, [1]))[:, None]; t[0, 4:12] = 2; t[15, 4:12] = 1; t[:, 7:9] = 0; t[1:15, 7] = 0; t[1:15, 8] = 1; B['duct.flange'] = (2, t)
    up = z(0, 16, 32); up[:] = 0; up[:, 4:28] = cut                                   # the upright pipe; a window in it, coolant rises behind the glass
    s = up.copy(); s[1:15, 12:20] = 0; s[2:14, 13:19] = 1
    for k in range(3): y = (k * 5 + 12 - f * 4 + 16) % 16; q = [r for r in (y, y + 1) if 2 <= r % 16 < 14]; s[[r % 16 for r in q], 14 + k % 2 * 2:16 + k % 2 * 2] = 3
    two('duct.pipe', s)
    s = lay(z(0, 16, 32)); s[:, 2:30] = 0; s[0:16, 3:29] = 1; s[1, 3:29] = 3; s[2:4, 3:29] = 2; s[:, 3] = 2; s[14, 4:29] = 0; yy, xx = np.mgrid[:16, :32]; r = np.hypot(yy - 7.5, xx - 15.5); s[r < 5.6] = 0; s[r < 4.6] = 2; s[r < 2.4] = 0; s[r < 1.6] = 3; s[7:9, 6:8] = s[7:9, 24:26] = 2; two('duct.cross', s)
    # a gauge on the pipe: a dial, its needle trembles
    s = np.vstack([up, up]); yy, xx = np.mgrid[:32, :32] - 15.5; r = np.hypot(yy, xx); s[r < 13.6] = 0; s[r < 12.6] = 2; s[r < 10.6] = 0; s[(r < 12.6) & (r > 11.4) & (yy + xx < -8)] = 3; s[r < 9.6] = 1; s[(r < 9.6) & (yy > 4)] = 0
    for a in range(-3, 4): y, x = 15.5 - 7.6 * np.cos(a * .55), 15.5 + 7.6 * np.sin(a * .55); s[int(round(y - .01)), int(round(x - .01))] = 3
    for k in range(7): s[15 - k, 15 + k // 2:17 + k // 2] = 3
    s[14:18, 14:18] = 3; s[21:24, 12:20] = 2; s[22, 13:19] = 0; quad(B, 'duct.gauge', 2, s)
    # an air duct from main to main, a fan in the middle of it
    s = z(0, 16, 32); s[:, 2:30] = 1; s[:, 2] = 2; s[:, 29] = 0; s[:, 5:27] = 0; s[:, 6:26] = 1; s[7:9, 2:30] = 0; s[9, 2:29] = 2; s[7:10, 5] = 0
    for x in (9, 15, 21): s[1:6, x:x + 2] = s[11:15, x:x + 2] = 0
    two('duct.riser', s)
    s = z(1, 32, 32); s[0] = s[:, 0] = 2; s[31] = s[:, 31] = 0; s[1, 1:30] = 2; yy, xx = np.mgrid[:32, :32] - 15.5; r = np.hypot(yy, xx); an = np.arctan2(yy, xx) - np.pi / 2 * f / FRAMES
    s[r < 14.4] = 2; s[r < 13.2] = 0; w = np.sin(an * 4 + r * .2); s[(r < 12.4) & (w > -.15)] = 1; s[(r < 12.2) & (w > .3)] = 2; s[(r < 11.6) & (w > .88)] = 3; s[r < 4.6] = 0; s[r < 3.6] = 2; s[r < 1.6] = 3
    for y, x in ((2, 2), (2, 28), (28, 2), (28, 28)): s[y:y + 2, x:x + 2] = 3
    quad(B, 'duct.fan', 2, s)
    t = z()                                                                          # the air over a vent: streaks, two blocks wide it is even on both sides
    for x, y0, n in ((2, 3, 5), (6, 11, 4), (9, 11, 4), (13, 3, 5)):
        for k in range(n + 3): t[(y0 + k - f * 4) % 16, x] = 3 if k < 2 else 2 if k < n else 1
    B['duct.air'] = (2, t)

def core(B, f):
    # boards of 32 x 32: tracks with a light that runs along them (moving), or at rest
    path = [(4, x) for x in range(0, 12)] + [(4 + k, 12 + k) for k in range(8)] + [(12, x) for x in range(20, 32)]
    path2 = [(27, x) for x in range(31, 18, -1)] + [(27 - k, 18 - k) for k in range(6)] + [(21, x) for x in range(12, -1, -1)]
    for name, run in (('core.trace', 1),):
        t = z(); t[3:5] = 1; t[3, :] = 1; t[11] = 1; t[8, 0:6] = 1; t[8, 6] = 2; t[11:, 10] = 1; t[4] = 0; t[14, 10] = 2
        for x in range(5): t[3, (f * 4 + x) % 16] = 3 if x > 2 else 2; t[11, (12 - f * 4 + x) % 16] = 3 if x < 2 else 2
        B[name] = (2, t)
    s = z(0, 32, 32); s[2:30, 2:30] = 1; s[3:29, 3:29] = 0; s[8:24, 8:24] = 1; s[9:23, 9:23] = 0; s[8, 8:24] = 2; s[8:24, 8] = 2; s[11:21, 11:21] = 1; s[13:19, 13:19] = 2; s[14:18, 14:18] = 3
    for k in (9, 12, 15, 16, 19, 22): s[4:8, k] = s[24:28, k] = s[k, 4:8] = s[k, 24:28] = 1; s[4, k] = s[27, k] = s[k, 4] = s[k, 27] = 2
    quad(B, 'core.chip', 2, s)
    s = z(0, 32, 32)
    for y, x0, x1 in ((3, 0, 14), (3, 20, 32), (11, 0, 8), (11, 16, 32), (19, 6, 32), (27, 0, 22)): s[y, x0:x1] = 1
    for k in range(5): s[3 + k, 14 + k % 6] = 1; s[11 + k, 8 + k] = 1; s[27 - k, 22 + k] = 1
    for y, x in ((3, 14), (11, 16), (19, 6), (27, 0), (3, 20), (23, 27)): s[y - 1:y + 2, x - (x > 30):x + 2] = 2; s[y, x] = 0
    s[15:31, 13] = 1; quad(B, 'core.board', 2, s); quad(B, 'core.drawb', 2, s[:, ::-1])       # and its mirror picture
    # a glass column 32 wide: light rises in rings
    s = z(0, 16, 32); s[:, 2:5] = 1; s[:, 27:30] = 1; s[:, 2] = 2; s[:, 27] = 2; s[:, 6] = 1; s[:, 25] = 1
    for y in range(16):
        q = (y + f * 4) % 16
        if q < 3: s[y, 8:24] = 2 if q != 1 else 3
        elif q < 5: s[y, 10:22] = 1
        elif q == 9: s[y, (9, 12, 15, 16, 19, 22)] = 1
    s[:, 8] = np.where(s[:, 8] > 0, 1, 0); s[:, 23] = s[:, 8]; B['core.col0'], B['core.col1'] = (2, s[:, :16]), (2, s[:, 16:])
    s = z(1, 16, 32); s[0] = 2; s[2:14, 1:31] = 1; s[3] = 3; s[4] = 2; s[8:11, 4:28] = 0; s[9, 5:27:3] = 3; s[15] = 0; s[:2, 0:2] = s[:2, 30:] = 0; B['core.capL'], B['core.capR'] = (2, s[:, :16]), (2, s[:, 16:])
    t = z(); t[2:4] = 1; t[6:10] = 1; t[6] = 2; t[12:14] = 1; t[7:9, 2::5] = 3; B['core.bus'] = (2, t)

def blocks(f=0):
    B = {}; steel(B); casing(B); climb(B, f); power(B, f); bay(B); hall(B, f); duct(B, f); core(B, f)
    B['blank'] = (2, z()); return B
