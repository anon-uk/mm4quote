# Plains of Passage stage builder (Drill Man's stage; docs/PLAINS_STAGE.md).
# The route follows the Shovel Knight map: each MM4 screen is a 256x240 window of the map
# (ROUTE). Every 16x16 cell becomes one of:
#   terrain: the map's own pixels (grass, dirt, ladders, spikes, cave rock), same palettes
#            in both tile sets so they share tiles;
#   scenery: outdoor air -> the static scenery screen (tools/plains_scenery.py) at that cell;
#   cave:    cave air -> the map pixels (waterfalls, rock curtains) or black.
# Two background tile sets: "out" (terrain + scenery) and "cave" (terrain + cave art).
#   python3 -I tools/plains_build.py preview out.png     (all screens + budget counts)
import os, sys, pickle
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image, ImageDraw
import plains2chr as P
import plains_scenery as S

# palettes per set (colour 0 = sky $21 everywhere); 2 dirt and 3 green are shared
PALS = {"out": S.OUT_PALS,
        "cave": [(0x2C, 0x1C, 0x0C), (0x0C, 0x1C, 0x0F), (0x07, 0x17, 0x0F), (0x1A, 0x2A, 0x0F)]}
REMOVE = {(0, 15)}                     # objects drawn as kit pieces (dirt blocks): -> air
WATERFALL = (3104, 1120)               # one cell of the repeating waterfall
CYAN = (0, 232, 228)

# rooms: (MM4 room flags, tile set, [map window x, y per screen]). Flags as MM4's own:
# $20 scrolls horizontally, $80 entered by climbing up, $40 entered by going down
# (with $20: horizontal after the arrival screen). Windows of one vertical shaft may
# overlap a little where the map's shafts aren't a whole number of screens tall.
ROUTE = [
    (0x20, "out", [(16 + 256 * i, 640) for i in range(9)]),                 # A opening -> ladder up
    (0xA0, "out", [(2064 + 256 * i, 400) for i in range(4)]),               # B, the dragon's cave
    (0x40, "cave", ["C0", "C1"]),                                           # C waterfall drop
    (0x60, "cave", [(2832 + 256 * i, 1040) for i in range(6)]),             # D lower caves
    (0x80, "cave", ["E1", "E0"]),                                           # E climb
    (0xA0, "out", [(4112 + 256 * i, 400) for i in range(6)]),               # F upper plains
    (0x80, "out", ["G0"]),                                                  # G cliff
    (0xA0, "out", [(5392 + 256 * i, 0) for i in range(5)] + ["BOSS20"]),    # H the ridge -> gate
    (0x30, "out", ["BOSS21"]),                                              # corridor (MM4's)
    (0x30, "out", ["BOSS22"]),                                              # arena (MM4's)
]
VANILLA = "build/vanilla.nes"
DOOR_MT = (0xFD, 0xFE, 0xFF)           # MM4's boss doors: kept as metatiles $FD-$FF

def vanilla_bank(n):
    rom = open(VANILLA, "rb").read()[16:]
    return rom[n * 0x2000:(n + 1) * 0x2000]

def boss_screen(n):
    """MM4's stage-2 screen n (boss gate / corridor / arena): cell grid from its collision,
    the door metatiles kept"""
    b = vanilla_bank(0x22)
    rd = lambda a: b[a & 0x1FFF]
    sid = rd(0xB500 + n)
    kind = np.empty((15, 16), object)
    coll = np.full((15, 16), ".", "<U1")
    for i in range(64):
        blk = rd(0xA900 + sid * 0x40 + i)
        for k in range(4):
            r, c = (i >> 3) * 2 + (k >> 1), (i & 7) * 2 + (k & 1)
            if r >= 15: continue
            mt = rd(0xA500 + blk * 4 + k)
            if mt in DOOR_MT:
                kind[r, c] = ("door", mt)
                coll[r, c] = {0xFD: "F", 0xFE: "E", 0xFF: "D"}[mt]
            elif rd(0xA400 + mt) & 0xF0:
                kind[r, c] = ("auto",); coll[r, c] = "#"
            else:
                kind[r, c] = ("sky",)
    return kind, coll

def door_art():
    """the door metatiles' pixels from MM4's stage-2 background tiles (bank $11 at $A000)"""
    b = vanilla_bank(0x22)
    chr_ = vanilla_bank(0x11)[:0x1000]
    def tile(t):
        d = chr_[t * 16:t * 16 + 16]
        return np.array([[((d[y] >> (7 - x)) & 1) | (((d[y + 8] >> (7 - x)) & 1) << 1) for x in range(8)] for y in range(8)], np.uint8)
    art = {}
    for mt in DOOR_MT:
        q = np.zeros((16, 16), np.uint8)
        for k in range(4):
            t = b[(0xA000 + k * 0x100 + mt) & 0x1FFF]
            q[(k >> 1) * 8:(k >> 1) * 8 + 8, (k & 1) * 8:(k & 1) * 8 + 8] = tile(t)
        art[mt] = (b[(0xA400 + mt) & 0x1FFF] & 3, q)
    return art

# hand-made screens (shafts between the map's bands) and edits to map screens:
# rows of 16 cells, see apply_edits
SHAFTS = {
    "C0": ["############....",
           "############....",
           "##########......",
           "########........",
           "#######.........",
           "######..........",
           "######..........",
           "######..........",
           "##.....ww.....##",
           "###....ww.....##",
           "####...ww.....##",
           "#####..ww....###",
           "######.ww...####",
           "######.ww...####",
           "######.ww...####"],
    "C1": ["######.ww...####",
           "#####..ww....###",
           "####...ww.....##",
           "###....ww.....##",
           "##.....ww.....##",
           "##.....ww..#####",
           "##.....ww.....##",
           "####...ww.....##",
           "##.....ww.....##",
           "##.....ww.....##",
           "###....ww....###",
           "####...ww...####",
           "#####..ww..#####",
           "#####..ww..#####",
           "#####......#####"],
    "E0": ["##H#############",
           "##H#############",
           "##H...........##",
           "##H....ww.....##",
           "##H....ww.....##",
           "##H....ww.....##",
           "##H#############",
           "##H....ww......#",
           "##H....ww......#",
           "##H....ww......#",
           "##H....ww......#",
           "##H....ww......#",
           "##H....ww......#",
           "##H#############",
           "##H#############"],
    "E1": ["##H#############",
           "##H#############",
           "##H..ww.......##",
           "##H..ww.......##",
           "##H..ww.......##",
           "##H..ww.......##",
           "##H..ww.......##",
           "##########H#####",
           "##...ww...H...##",
           "##...ww...H...##",
           "##...ww...H...##",
           "##...ww...H...##",
           "##...ww...H...##",
           "##########H#####",
           "##########H#####"],
    "G0": ["............H...",
           "............H...",
           "............H...",
           "............H...",
           "............H...",
           "............H...",
           "............H...",
           "............H...",
           "............H...",
           "..##########H##.",
           "############H###",
           "############H###",
           "############H###",
           "############H###",
           "############H###"],
}
# (room, screen in room) -> {row: 16 cells}
V = lambda col, rows: {r: " " * col + "H" for r in rows}
DROPS = {(1, 3), (2, 0), (2, 1)}       # screens left by falling off the bottom: B3, C0, C1
# (MM4 keeps the player 16 px from the edges of a room's end screens and of vertical
# rooms, so ladders there stay off columns 0 and 15)
EDITS = {
    (0, 8): {0: "             H #", 1: "             H .", 2: "             H .", 3: "             H .",
             4: "             H .", 5: "             H ."},           # A: ladder up (col 13)
    (1, 0): {13: "             H #", 14: "             H #"},         # B: ... arriving
    (5, 0): {13: "##H#", 14: "##H#"},                           # F: up from the climb (col 2)
    (1, 2): {10: "  ####"},                                     # B: a ledge over the spikes
    (1, 3): {13: "##############..", 14: "##############.."},                 # B: a hole down to the waterfall
    (3, 0): {0: "      ......", 1: "      ......",              # D: the drop arrives;
             12: "           ...", 13: "           ^^^"},       # its spikes sit in a pit
    (3, 5): V(10, range(12)),                                    # D: ladder up to the climb
    (5, 3): {9: "          ##", 11: "       ##"},            # F: stepping stones over the pit
    (5, 5): V(12, range(14)),                                     # F: ladder up to the cliff
    (7, 0): V(12, range(6, 15)),                                 # H: out of the shaft
}

CACHE = "build/plains_cells.pkl"

def analyse():
    """map -> per-cell classification (cached: the classification takes a while)"""
    if os.path.exists(CACHE) and os.path.getmtime(CACHE) > os.path.getmtime(P.__file__):
        return pickle.load(open(CACHE, "rb"))
    m = P.load_map(); kit = P.load_kit()
    tile, cls = P.classify(m, kit)
    col = P.collision(cls)
    od = P.outdoor_mask(m, cls, col)
    r = (m, tile, cls, col, od)
    os.makedirs("build", exist_ok=True)
    pickle.dump(r, open(CACHE, "wb"))
    return r

def quant(blk, pals):
    """16x16 RGB -> (palette, 16x16 colour index) by least error"""
    best = None
    px = blk.reshape(-1, 3)
    for p, pal in enumerate(pals):
        ch = np.array([P.NES[P.BACK]] + [P.NES[c] for c in pal], np.int32)
        d = ((px[:, None, :] - ch[None]) ** 2).sum(2)
        e = d.min(1).sum()
        if best is None or e < best[0]:
            best = (e, p, d.argmin(1).reshape(16, 16).astype(np.uint8))
    return best[1], best[2]

def kit_cell(kit, k, c, fill):
    pal = P.cell_pal(c)
    q = P.nes_tile(kit[k], pal).astype(np.uint8)
    q[kit[k][:, :, 3] == 0] = fill
    return pal, q

def learn_autotile(tile, cls, col):
    """Shovel Knight's own tiling rules: for each neighbour pattern of a solid cell (solid
    above/below/left/right), the kit piece the map uses most there (None = black inside)"""
    import collections
    h, w = col.shape
    solid = lambda y, x: not (0 <= y < h and 0 <= x < w) or col[y, x] in "#^x"
    cnt = collections.defaultdict(collections.Counter)
    for y in range(h):
        for x in range(w):
            if col[y, x] != "#": continue
            k = tile[y, x]
            if k is not None and cls[y, x] not in ("solid", "grass"): k = None
            if k in REMOVE: continue
            sig = (solid(y - 1, x), solid(y + 1, x), solid(y, x - 1), solid(y, x + 1))
            cnt[sig][k] += 1
    rules = {sig: c.most_common(1)[0][0] for sig, c in cnt.items()}
    rules[(False, True, False, False)] = (15, 14)           # a one-cell column: grass on top
    return rules

def window(m, tile, cls, col, od, x0, y0):
    """a map window -> (kind, coll) cell grids"""
    H, W = col.shape
    kind = np.empty((15, 16), object)
    coll = np.full((15, 16), ".", "<U1")
    for r in range(15):
        for c in range(16):
            cy, cx = (y0 >> 4) + r, (x0 >> 4) + c
            blk = m[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16] if 0 <= cy < H and 0 <= cx < W else None
            if blk is None or col[cy, cx] == "x" or (np.abs(blk - np.array(P.VOID)).sum(2) <= 12).mean() > 0.25:
                kind[r, c] = ("void",); coll[r, c] = "#"; continue
            cc, k, kc = col[cy, cx], tile[cy, cx], cls[cy, cx]
            if k in REMOVE:
                cc, k, kc = ".", None, "cavebg"
            coll[r, c] = cc
            if cc == "." and od[cy, cx]:
                kind[r, c] = ("sky",)
            elif k is not None and kc in ("solid", "grass", "ladder", "spike", "cave", "decor"):
                kind[r, c] = ("kit", k, kc)
            elif cc == "." and (np.abs(blk - np.array(CYAN)).sum(2) <= 12).mean() > 0.2:
                kind[r, c] = ("water",)
            else:
                kind[r, c] = ("black",)
    return kind, coll

def apply_edits(kind, coll, rows, auto):
    """rows: 15 strings (or {row: string}); ' ' keeps a cell, else '#' solid, '.' air,
    'w' waterfall, 's' open sky, 'H' ladder, '^' spikes. Solid cells next to any change are
    re-tiled with the map's own rules."""
    if isinstance(rows, dict):
        rows = [rows.get(r, " " * 16) for r in range(15)]
    changed = np.zeros((15, 16), bool)
    for r, line in enumerate(rows):
        for c, ch in enumerate(line.ljust(16)[:16]):
            if ch == " ": continue
            changed[r, c] = True
            if ch == "#": coll[r, c] = "#"; kind[r, c] = ("auto",)
            elif ch == ".": coll[r, c] = "."; kind[r, c] = ("black",)
            elif ch == "w": coll[r, c] = "."; kind[r, c] = ("water",)
            elif ch == "s": coll[r, c] = "."; kind[r, c] = ("sky",)
            elif ch == "H": coll[r, c] = "H"; kind[r, c] = ("kit", (5, 14), "ladder")
            elif ch == "^": coll[r, c] = "^"; kind[r, c] = ("kit", (22, 15), "spike")
    near = changed.copy()
    near[1:] |= changed[:-1]; near[:-1] |= changed[1:]; near[:, 1:] |= changed[:, :-1]; near[:, :-1] |= changed[:, 1:]
    solid = lambda y, x: not (0 <= y < 15 and 0 <= x < 16) or coll[y, x] in "#^"
    for r in range(15):
        for c in range(16):
            if near[r, c] and coll[r, c] == "#":
                k = auto.get((solid(r - 1, c), solid(r + 1, c), solid(r, c - 1), solid(r, c + 1)))
                if all(solid(r + dy, c + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                    k = None                             # deep inside the ground: black
                kind[r, c] = ("black",) if k is None else ("kit", k, "grass" if k in P.GRASS else "solid")

def build():
    m, tile, cls, col, od = analyse()
    kit = P.load_kit()
    auto = learn_autotile(tile, cls, col)
    wf = quant(m[WATERFALL[1]:WATERFALL[1] + 16, WATERFALL[0]:WATERFALL[0] + 16], PALS["cave"][:1])[1]
    el = S.elements()
    scen = {v: S.compose(el, v) for v in (True, False)}
    doors = door_art()
    screens = []
    for ri, (flags, tset, wins) in enumerate(ROUTE):
        pals = PALS[tset]
        for n, win in enumerate(wins):
            if isinstance(win, str) and win.startswith("BOSS"):
                kind, coll = boss_screen(int(win[4:]))
                solid = lambda y, x: not (0 <= y < 15 and 0 <= x < 16) or coll[y, x] in "#^DEF"
                for r in range(15):
                    for c in range(16):
                        if kind[r, c] == ("auto",):
                            k = auto.get((solid(r - 1, c), solid(r + 1, c), solid(r, c - 1), solid(r, c + 1)))
                            if all(solid(r + dy, c + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)): k = None
                            kind[r, c] = ("black",) if k is None else ("kit", k, "grass" if k in P.GRASS else "solid")
            elif isinstance(win, str):                    # a hand-made screen
                kind = np.empty((15, 16), object); kind[:] = [[("black",)] * 16] * 15
                coll = np.full((15, 16), ".", "<U1")
                apply_edits(kind, coll, SHAFTS[win], auto)
            else:
                kind, coll = window(m, tile, cls, col, od, *win)
                if (ri, n) in EDITS:
                    apply_edits(kind, coll, EDITS[(ri, n)], auto)
            if isinstance(win, str) and win.startswith("BOSS"):
                pass                                      # (air is all open sky there)
            elif tset == "out":
                # outdoors: from the top of each column, air (and the map's border above the
                # band) is open sky until the first ground (dark tree trunks included)
                for c in range(16):
                    for r in range(15):
                        k0 = kind[r, c][0]
                        if k0 == "void" or (coll[r, c] == "." and k0 in ("sky", "black", "water")) or \
                                (k0 == "kit" and kind[r, c][2] in ("decor", "cave") and coll[r, c] == "."):
                            kind[r, c] = ("sky",); coll[r, c] = "."
                        else:
                            break
            else:
                # waterfalls: fill holes left by objects
                for _ in range(2):
                    for r in range(15):
                        for c in range(16):
                            if kind[r, c] == ("black",) and coll[r, c] == ".":
                                nb = [kind[rr, cc] == ("water",) for rr, cc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
                                      if 0 <= rr < 15 and 0 <= cc < 16]
                                if sum(nb) >= 3:
                                    kind[r, c] = ("water",)
            img = np.zeros((240, 256), np.uint8)
            pal = np.zeros((15, 16), np.uint8)
            sv = scen[n % 2 == 1]
            for r in range(15):
                for c in range(16):
                    sl = (slice(r * 16, r * 16 + 16), slice(c * 16, c * 16 + 16))
                    kd = kind[r, c]
                    near = any(0 <= r + dy < 15 and 0 <= c + dx < 16 and kind[r + dy, c + dx][0] == "sky"
                               for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
                    if kd[0] == "sky" and tset == "out":
                        img[sl] = sv[0][sl]; pal[r, c] = sv[1][r, c]
                    elif kd[0] == "sky":
                        img[sl] = 0; pal[r, c] = 0                        # sky seen from a cave
                    elif kd[0] == "kit":
                        pal[r, c], img[sl] = kit_cell(kit, kd[1], kd[2], 0 if near else 3)
                    elif kd[0] == "door":
                        pal[r, c], img[sl] = doors[kd[1]]
                    elif kd[0] == "water" and tset == "cave":
                        img[sl] = wf; pal[r, c] = 0
                    else:
                        img[sl] = 3; pal[r, c] = 2                        # black: cave air, rock inside
            # pits: MM4 would take a fall off the bottom to the room below (or back to the
            # room Quote came up from); Shovel Knight's pits kill, so the bottom row of an open
            # column is (invisible) spikes - except where the route drops on purpose
            if (ri, n) not in DROPS:
                for c in range(16):
                    if coll[14, c] in ".s":
                        coll[14, c] = "^"
            # MM4 screens are 8 blocks (256 px) tall, 240 shown: row 15 repeats row 14
            img = np.vstack([img, img[224:240]])
            pal = np.vstack([pal, pal[14:15]])
            coll = np.vstack([coll, coll[14:15]])
            screens.append(dict(img=img, pal=pal, coll=coll, set=tset, flags=flags, win=win))
    return screens

def budgets(screens):
    """per tile set (each has its own data bank): 8x8 tiles, metatiles, blocks, screens"""
    out = {}
    for tset in PALS:
        t, cells, blocks = set(), set(), set()
        ss = [s for s in screens if s["set"] == tset]
        for s in ss:
            t |= S.tiles(s["img"])
            for r in range(16):
                for c in range(16):
                    cells.add((s["img"][r * 16:r * 16 + 16, c * 16:c * 16 + 16].tobytes(), s["pal"][r, c], s["coll"][r, c]))
            for br in range(8):
                for bc in range(8):
                    blocks.add((s["img"][br * 32:br * 32 + 32, bc * 32:bc * 32 + 32].tobytes(),
                                s["pal"][br * 2:br * 2 + 2, bc * 2:bc * 2 + 2].tobytes(),
                                s["coll"][br * 2:br * 2 + 2, bc * 2:bc * 2 + 2].tobytes()))
        out[tset] = dict(tiles=len(t), metatiles=len(cells), blocks=len(blocks), screens=len(ss))
    return out

def kmedoids(err, w, groups, K):
    """greedy weighted k-medoids: err[i, j] = cost of drawing item i as item j (inf where not
    allowed), w = weights. Drops representatives until K remain; -> chosen representative per item"""
    n = len(w)
    alive = np.ones(n, bool)
    while alive.sum() > K:
        E = np.where(alive[None], err, np.inf)
        o = np.argsort(E, axis=1)
        best = E[np.arange(n), o[:, 0]]
        second = E[np.arange(n), o[:, 1]]
        inc = np.zeros(n)
        np.add.at(inc, o[:, 0], np.where(np.isfinite(second), (second - best) * w, 1e18))
        inc[~alive] = np.inf
        drop = np.argsort(inc)[:max(1, min(int((alive.sum() - K) * 0.05), 8))]
        alive[drop] = False
    return np.where(alive[None], err, np.inf).argmin(1)

def colours(tset):
    return np.array([[P.NES[P.BACK]] + [P.NES[c] for c in p] for p in PALS[tset]], np.int32)

def reduce_blocks(screens, tset, K):
    """merge 32x32 blocks with the same collision until K remain (rendered colour error)"""
    C = colours(tset)
    keys, w, where = {}, [], []
    for si, s in enumerate(screens):
        if s["set"] != tset: continue
        for br in range(8):
            for bc in range(8):
                k = (s["img"][br * 32:br * 32 + 32, bc * 32:bc * 32 + 32].tobytes(),
                     s["pal"][br * 2:br * 2 + 2, bc * 2:bc * 2 + 2].tobytes(),
                     s["coll"][br * 2:br * 2 + 2, bc * 2:bc * 2 + 2].tobytes())
                if k not in keys:
                    keys[k] = len(keys); w.append(0)
                w[keys[k]] += 1
                where.append((si, br, bc, keys[k]))
    items = list(keys)
    if len(items) <= K:
        return len(items)
    rgb = []
    for img, pal, coll in items:
        im = np.frombuffer(img, np.uint8).reshape(32, 32)
        pa = np.frombuffer(pal, np.uint8).reshape(2, 2)
        out = np.zeros((32, 32, 3), np.int32)
        for r in range(2):
            for c in range(2):
                out[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = C[pa[r, c]][im[r * 16:r * 16 + 16, c * 16:c * 16 + 16]]
        rgb.append(out)
    rgb = np.array(rgb)
    n = len(items)
    err = np.full((n, n), np.inf)
    for i in range(n):
        same = np.array([items[j][2] == items[i][2] for j in range(n)])
        err[i, same] = ((rgb[same] - rgb[i][None]) ** 2).sum((1, 2, 3))
    ch = kmedoids(err, np.array(w, float), None, K)
    for si, br, bc, k in where:
        j = ch[k]
        if j == k: continue
        img, pal, coll = items[j]
        s = screens[si]
        s["img"][br * 32:br * 32 + 32, bc * 32:bc * 32 + 32] = np.frombuffer(img, np.uint8).reshape(32, 32)
        s["pal"][br * 2:br * 2 + 2, bc * 2:bc * 2 + 2] = np.frombuffer(pal, np.uint8).reshape(2, 2)
    return n

def reduce_tiles(screens, tset, K, keep=()):
    """merge 8x8 patterns of a tile set until K remain (weighted by use, per palette)"""
    C = colours(tset)
    occ, w = {}, []
    where = []
    for si, s in enumerate(screens):
        if s["set"] != tset: continue
        for y in range(0, 256, 8):
            for x in range(0, 256, 8):
                k = (s["img"][y:y + 8, x:x + 8].tobytes(), int(s["pal"][y // 16, x // 16]))
                if k not in occ:
                    occ[k] = len(occ); w.append(0)
                w[occ[k]] += 1
                where.append((si, y, x, occ[k]))
    pats = sorted(set(k[0] for k in occ))
    if len(pats) <= K:
        return len(pats)
    pid = {q: i for i, q in enumerate(pats)}
    if len(set(keep) & set(pid)) > K:
        raise ValueError("protected art exceeds background pattern budget")
    Pm = np.array([np.frombuffer(q, np.uint8) for q in pats])
    items = list(occ)
    E = np.zeros((len(items), len(pats)))
    for i, (q, p) in enumerate(items):
        ref = C[p][np.frombuffer(q, np.uint8)]
        E[i] = ((C[p][Pm] - ref[None]) ** 2).sum((1, 2))
    # k-medoids over patterns: an item's cost is its error to the nearest kept pattern
    wv = np.array(w, float)
    alive = np.ones(len(pats), bool)
    while alive.sum() > K:
        Ea = np.where(alive[None], E, np.inf)
        o = np.argsort(Ea, axis=1)
        inc = np.zeros(len(pats))
        r = np.arange(len(items))
        np.add.at(inc, o[:, 0], (Ea[r, o[:, 1]] - Ea[r, o[:, 0]]) * wv)
        inc[~alive] = np.inf
        for q in keep:
            if q in pid: inc[pid[q]] = np.inf             # (the doors' tiles stay exact)
        alive[np.argsort(inc)[:max(1, min(int((alive.sum() - K) * 0.05), 8))]] = False
    ch = np.where(alive[None], E, np.inf).argmin(1)
    for si, y, x, k in where:
        screens[si]["img"][y:y + 8, x:x + 8] = Pm[ch[k]].reshape(8, 8)
    return len(pats)

def door_tiles():
    return [q[y:y + 8, x:x + 8].tobytes() for _, q in door_art().values() for y in (0, 8) for x in (0, 8)]

def reduce_all(scr):
    for tset in PALS:
        reduce_blocks(scr, tset, 250)
        keep = door_tiles() if tset == "out" else []
        if tset == "out":
            # The rare tower silhouette was being merged into common sky/tree
            # patterns. Preserve its upper connected outline as an art unit.
            for i, s in enumerate(scr):
                if i != 1 or s["set"] != "out":
                    continue
                keep += [s["img"][y:y + 8, x:x + 8].tobytes()
                         for y in range(16, 80, 8) for x in range(72, 136, 8)]
        reduce_tiles(scr, tset, 256, keep)

def render(s):
    im = S.render(s["img"][:240], s["pal"][:15], PALS[s["set"]])
    return im

# MM4 collision: $10 solid, $20 ladder, $40 a ladder's top (stood on), $30 spikes, $50 door
COLL = {".": 0x00, "#": 0x10, "^": 0x30, "H": 0x20, "T": 0x40, "D": 0x50, "E": 0x10, "F": 0x10}
OUT_BANK, CAVE_BANK, CHR_BANK = 0x22, 0x51, 0x52
PAL_OUT, PAL_CAVE, PAL_OUT2 = 0, 1, 2                  # palette sets ($B590, 20 bytes each)

def chr_bytes(pats):
    out = bytearray()
    for q in pats:
        t = np.frombuffer(q, np.uint8).reshape(8, 8)
        out += bytes(int("".join(str(v & 1) for v in row), 2) for row in t)
        out += bytes(int("".join(str(v >> 1) for v in row), 2) for row in t)
    return bytes(out)

def tables(screens, tset):
    """-> (tile patterns, metatiles [(tl, tr, bl, br, attr)], blocks, layouts, route screen ->
    layout id) for one tile set; metatiles $FD-$FF are MM4's doors"""
    doors = door_art()
    pats = [bytes(64)]                                   # tile 0: plain colour 0
    pid = {pats[0]: 0}
    def tid(q):
        if q not in pid:
            pid[q] = len(pats); pats.append(q)
        return pid[q]
    mts, mid = [None] * 256, {}
    for k, mt in enumerate(DOOR_MT):
        p, q = doors[mt]
        e = (tid(q[:8, :8].tobytes()), tid(q[:8, 8:].tobytes()), tid(q[8:, :8].tobytes()), tid(q[8:, 8:].tobytes()),
             COLL["FED"[k] if mt != 0xFF else "D"] | p)
        mts[mt] = e
    nxt = 0
    blocks, bid = [], {}
    lays, lid = [], {}
    which = {}
    for si, s in enumerate(screens):
        if s["set"] != tset: continue
        grid = np.zeros((16, 16), int)
        for r in range(16):
            for c in range(16):
                q = s["img"][r * 16:r * 16 + 16, c * 16:c * 16 + 16]
                ch = s["coll"][r, c]
                if ch == "H" and r > 0 and s["coll"][r - 1, c] != "H":
                    ch = "T"                             # the top rung: stood on from above
                if ch in "DEF":
                    grid[r, c] = {"F": 0xFD, "E": 0xFE, "D": 0xFF}[ch]; continue
                e = (tid(q[:8, :8].tobytes()), tid(q[:8, 8:].tobytes()), tid(q[8:, :8].tobytes()), tid(q[8:, 8:].tobytes()),
                     COLL[ch] | int(s["pal"][r, c]))
                if e not in mid:
                    while mts[nxt] is not None: nxt += 1
                    mid[e] = nxt; mts[nxt] = e
                grid[r, c] = mid[e]
        lay = []
        for br in range(8):
            for bc in range(8):
                b4 = tuple(grid[br * 2 + k // 2, bc * 2 + k % 2] for k in range(4))
                if b4 not in bid:
                    bid[b4] = len(blocks); blocks.append(b4)
                lay.append(bid[b4])
        lay = tuple(lay)
        if lay not in lid:
            lid[lay] = len(lays); lays.append(lay)
        which[si] = lid[lay]
    assert len(pats) <= 256, (tset, "tiles", len(pats))
    assert len(blocks) <= 256, (tset, "blocks", len(blocks))
    assert len(lays) <= 32, (tset, "screens", len(lays))
    mts = [m or (0, 0, 0, 0, 0) for m in mts]
    return pats, mts, blocks, lays, which

def pal_bytes(tset):
    out = []
    for p in PALS[tset]:
        out += [P.BACK] + list(p)
    return out + [0, 0, 0, 0]

def db(lines, data, per=16):
    for i in range(0, len(data), per):
        lines.append("  db " + ", ".join(f"${v:02X}" for v in data[i:i + per]))

def emit(screens, asm_path, chr_path):
    L = ["; generated by tools/plains_build.py: Plains of Passage (Drill Man's stage)",
         "; bank $22 = outdoor tables, $51 = cave tables (tools/plains_post.py copies $22's",
         "; $B100-$BFFF there), $52 = both background tile sets", ""]
    chr_ = b""
    which = {}
    for tset, bank in (("out", OUT_BANK), ("cave", CAVE_BANK)):
        pats, mts, blocks, lays, w = tables(screens, tset)
        which.update(w)
        print(f"{tset}: {len(pats)} tiles, {sum(1 for m in mts if any(m))} metatiles, {len(blocks)} blocks, {len(lays)} screens")
        L += [f"bank ${bank:02X}", "org $A000"]
        for q in range(5):
            db(L, [m[q] for m in mts])
        b = [v for b4 in blocks for v in b4] + [0] * (4 * (256 - len(blocks)))
        L.append("org $A500"); db(L, b)
        L.append("org $A900"); db(L, [v for l in lays for v in l])
        chr_ += chr_bytes(pats) + bytes(16 * (256 - len(pats)))
    # shared tables (bank $22; copied to $51 after assembly)
    rooms, sets = [], []
    for flags, tset, wins in ROUTE:
        rooms.append(flags | (len(wins) - 1)); sets.append(tset)
    first_cave = sets.index("cave")
    n_cave = sum(1 for t in sets if t == "cave")
    assert all(t == "cave" for t in sets[first_cave:first_cave + n_cave])
    pal_room = [0 if i == 0 else (PAL_CAVE if t == "cave" else PAL_OUT2) for i, t in enumerate(sets)]
    ROOM_SPR = [0x3E, 0x3E, 0x48, 0x12, 0x12, 0x3E, 0x4C, 0x3E, 0x00, 0x2B]
    L += ["", "bank $22", "org $B100"]
    boss = len(screens) - 1
    ens = stage_enemies(screens) + [(boss, 216, 0, 0x79)]
    assert len(ens) < 128
    xs = [e[0] for e in ens] + [0xFF] * (128 - len(ens))
    L.append("; enemies: screen, x, y, id ($B100/$B180/$B200/$B280); Shovel Knight in the arena")
    db(L, xs); db(L, [e[1] for e in ens] + [0xFF] * (128 - len(ens)))
    db(L, [e[2] for e in ens] + [0xFF] * (128 - len(ens))); db(L, [e[3] for e in ens] + [0xFF] * (128 - len(ens)))
    first = [sum(1 for e in ens if e[0] < sc) for sc in range(0x30)]
    L.append("org $B300"); db(L, first)
    L.append("org $B500"); db(L, [which[i] for i in range(len(screens))] + [0] * (0x30 - len(screens)))
    L.append("org $B530"); db(L, rooms + [0] * (16 - len(rooms)))
    L.append("org $B550"); db(L, pal_room + [0] * (16 - len(pal_room)))
    L.append("org $B560"); db(L, ROOM_SPR + [0] * (16 - len(ROOM_SPR)))
    L.append("org $B590"); db(L, pal_bytes("out") + pal_bytes("cave") + pal_bytes("out"), 20)
    # graphics: stage 2's background is our outdoor set (bank $28 graphics set 2, first entry)
    L += ["", "bank $28", "org $B92A", f"  db ${CHR_BANK:02X}, $10, $80, $00"]
    # checkpoints: 1 = the upper plains (F), 2 = the boss corridor (as MM4)
    starts = np.cumsum([0] + [len(w) for _, _, w in ROUTE])
    cp1_room = 5; cp1 = int(starts[cp1_room]); cp2_room = len(ROUTE) - 2; cp2 = int(starts[cp2_room])
    L += ["", "bank $3E", "org $C88F", f"  db ${cp1:02X}, ${cp2:02X}",
          "org $C8BB", f"  db ${cp1:02X}, ${cp1_room:02X}, $43, ${PAL_OUT:02X}, ${cp2:02X}, ${cp2_room:02X}, $00, ${PAL_OUT:02X}"]
    L += ["", f"define PLAINS_CAVE0 ${first_cave:02X}", f"define PLAINS_NCAVE ${n_cave:02X}",
          f"define PLAINS_CAVEBANK ${CAVE_BANK:02X}", f"define PLAINS_CHRBANK ${CHR_BANK:02X}"]
    L += ["", f"bank ${CHR_BANK:02X}", "org $8000", "; background tiles: outdoor set $8000, cave set $9000"]
    db(L, list(chr_))
    # Unused native map-spawn slot88: permanent large health using native C1.
    # This slot was empty in vanilla; no other map is redirected.
    L += ["", "bank $38", "org $8297", "  db $C1", "org $83B7", "  db $1A"]
    open(asm_path, "w").write("\n".join(L) + "\n")


def stage_enemies(screens):
    """Native helicopter Met guards over broad landings, cave fliers in open waterfall rooms.

    Exclude spawn/checkpoint, narrow shafts, arrival screens, exit ladders and doors.
    Pick terrain sites before art reduction; collision is preserved by block merging.
    """
    safe = {0, 8, 9, 12, 13, 14, 20, 21, 22, 23, 28, 29, 30, 35, 36, 37}
    enemies = []
    for i, screen in enumerate(screens):
        if i in safe:
            continue
        cells = screen['coll']
        sites = []
        for row in range(5, 14):
            for col in range(4, 13):
                if all(cells[row, c] == '#' and cells[row - 1, c] == '.' and
                       cells[row - 2, c] == '.' for c in range(col - 1, col + 2)):
                    sites.append((abs(col - 8), -row, col * 16 + 8, row * 16 - 16))
        if not sites:
            continue
        _, _, x, y = min(sites)
        if screen['set'] == 'cave':
            if i % 2:
                enemies.append((i, x, y - 24, 0x30))
        else:
            enemies.append((i, x, y, 0x00))
        if i in (11, 19, 34):
            # Large health, placed after the local encounter on a safe landing.
            _, _, hx, hy = min(sites, key=lambda v: (v[1], -v[2]))
            enemies.append((i, hx, hy + 8, 0x88))
    return sorted(enemies)

if __name__ == "__main__":
    if sys.argv[1] == "emit":
        scr = build()
        reduce_all(scr)
        emit(scr, "hack/gen/plains_data.asm", None)
        sys.exit(0)
    if sys.argv[1] == "preview":
        scr = build()
        print("raw", budgets(scr))
        reduce_all(scr)
        print("reduced", budgets(scr))
        cols = 6
        rows = (len(scr) + cols - 1) // cols
        o = Image.new("RGB", (cols * 260, rows * 244), (60, 60, 60))
        d = ImageDraw.Draw(o)
        for i, s in enumerate(scr):
            o.paste(render(s), ((i % cols) * 260, (i // cols) * 244))
            d.text(((i % cols) * 260 + 4, (i // cols) * 244 + 2), f"{i} {s['set']} {s['win']}", fill=(255, 0, 255))
        o.save(sys.argv[2])
