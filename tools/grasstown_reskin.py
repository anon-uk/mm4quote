# Toad Man's stage (stage 1, data bank $21) reskinned as Cave Story's Grasstown (user,
# 2026-10-30: "make them actually look like the real thing visually"; layout stays MM4's).
# MM4's own 29 screens, rooms, checkpoints, doors and every cell's collision code stay
# (rain/current areas $80/$A0/$C0, water $60, spikes $30, the boss door $50). Only the art
# changes, cell by cell, from Cave Story's own data (CSE2/game_english/data):
#   earth   -> PrtWeed tiles placed by Grasstown's own tiling rules, learned from Weed.pxm
#              (8-neighbour solid pattern + 2x2 parity: fill 35/36/51/52, grass tops, ...)
#   stone   -> thin structures (not inside any solid 3x3) are Grasstown's stone blocks (1),
#              2x2 stone squares its face blocks (9/10/25/26)
#   air     -> the stage background bkBlue (Stage.cpp: Weed uses bkBlue), with the learned
#              grass tufts / hanging grass next to earth
#   water   -> drawn here (water_kind); spikes -> PrtSand's floor spikes (71, Grasstown has
#              none); the boss door keeps MM4's door art
# Colours: each Cave Story colour has one NES colour (COLMAP), four palettes (PALS); a cell
# takes the palette that draws it with least error (universal colour $0F).
# MM4's enemies and palette events go (enemies by Cave Story's logic come separately); the
# boss entry (Misery, id $79) stays.
#   python3 -I tools/grasstown_reskin.py preview out.png | emit
import os, sys, struct
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image, ImageDraw
import plains2chr as P
import plains_build as B

VANILLA = "build/vanilla.nes"
CS = "CSE2/game_english/data/"
STAGE_BANK = 0x21
CHR_BANK = 0x58                        # new background tile set ($8000, 256 tiles)
GFX_ENTRY = 0xB909                     # bank $28: stage 1's background tile entry
NSCREENS = 29
BOSS_ID = 0x79
BACK = 0x0F
EARTH = {3, 4, 16, 17, 18, 19, 20, 21, 28, 29, 30, 35, 36, 39, 40, 51, 52, 55, 56,
         64, 65, 66, 67, 68, 69, 71, 72, 73, 83, 84, 85, 86, 87, 88, 89}
STONE = {1, 9, 10, 25, 26, 6, 8, 22, 24}
SPIKE = ("PrtSand", 71)
FACE = (9, 10, 25, 26)
FILL = {(0, 0): 35, (1, 0): 36, (0, 1): 51, (1, 1): 52}   # (x&1, y&1) -> Grasstown earth fill
# Cave Story colour -> NES colour (the NES has no dark slate blue: bkBlue is $0C with $01
# facets, the closest of the mixes compared)
COLMAP = {
    (0, 0, 32): 0x0F, (8, 29, 12): 0x0F, (4, 29, 8): 0x0F,                       # outlines
    (21, 41, 62): 0x0C, (25, 53, 78): 0x01, (12, 33, 53): 0x01, (8, 16, 37): 0x0F,  # bkBlue
    (0, 0, 21): 0x0F,
    (12, 45, 29): 0x0A, (21, 82, 33): 0x1A, (45, 115, 62): 0x1A, (90, 148, 45): 0x2A,  # greens
    (32, 57, 42): 0x0C, (57, 85, 73): 0x00, (82, 113, 103): 0x00,                 # stone
    (107, 141, 134): 0x10, (132, 169, 165): 0x10, (193, 214, 226): 0x31,
    (49, 99, 173): 0x21, (0, 37, 152): 0x01,                                      # water
}
# background palettes (colour 0 = $0F): grass on the background, earth, stone,
# background + water
PALS = [(0x0C, 0x1A, 0x2A), (0x0A, 0x1A, 0x2A), (0x0C, 0x00, 0x10), (0x0C, 0x01, 0x21)]
# Moving water (user, 2026-12-18: "moving water is not visible"; 2026-12-22: "in certain areas
# ... it's just the same water stacked on top of itself"). MM4's stage-1 current code ($3C:9314)
# reads the cell under Mega Man: $80 pushes right, $A0 left, $C0 is a waterfall that pushes
# down; $60 is the canal. What a cell shows is not its code alone (water_kind):
#   fall         a waterfall, and a flow cell under water (it spills over a ledge)
#   right, left  a flow with its surface: only the top cell of the water
#   surface, mid, deep   the canal by depth: one row of waves, then calmer and darker
#   None         a flow cell MM4 leaves blank (it only pushes): no water
# All of it in palette 3 (1 = $0C, 2 = $01, 3 = $21). hack/grasstown_fx.asm animates the last
# 14 pattern IDs, outside the rain-swapped first 128. Neighbouring columns use the two tile
# columns in turn (AB BA), so a row repeats after 32 px, and any order of them is seamless.
WATER_IDS = 242                         # $F2-$FF: surface 2, under it 2, mid 2, fall L T/B,
                                        # fall R T/B, right T/B, left T/B
POOL_SCREENS = range(22, 26)            # the canal: only these screens animate patterns $F2-$F7
RAIN_BANK = 0x7A                        # four 2 KB copies of patterns 0-127 with rain
# the falls: per column (start, length, colour) runs down a 16-pixel period
FALL = [
    [(1, 9, 3), (12, 3, 1)], [(11, 4, 3)], [(4, 6, 1)], [(6, 8, 3), (0, 3, 1)], [(14, 4, 3)], [(7, 7, 1)], [(3, 6, 3)], [(12, 5, 1), (8, 2, 3)],
    [(9, 8, 3), (3, 4, 1)], [(2, 4, 3)], [(6, 8, 1)], [(12, 6, 3)], [(4, 8, 3), (14, 2, 1)], [(0, 5, 1), (9, 3, 3)], [(13, 7, 3)], [(6, 6, 1), (3, 2, 3)]]
def fall_strip(side):
    """8x16 indices of the fall's left or right tile column; it moves by rotation"""
    o = np.full((16, 8), 2, np.uint8)
    for x in range(8):
        for y, n, c in FALL[side * 8 + x]:
            for i in range(n): o[(y + i) % 16, x] = c
    return o
def flow_idx(kind, k):
    """8x16: a flow with its surface at the top, step k of 4 (2 px a step)"""
    o = np.full((16, 8), 2, np.uint8)
    offs = (0, 3, 6) if kind == "right" else (5, 1, 4)
    for x in range(8):
        xx = (x - 2 * k) % 8 if kind == "right" else (x + 2 * k) % 8
        o[0, x] = 1 if (xx + offs[0]) % 8 in (6, 7) else 3
        for row, off, n, c in ((4, offs[1], 3, 3), (8, offs[2], 2, 3), (12, offs[0], 3, 3),
                               (6, offs[2], 2, 1), (10, offs[0], 3, 1), (14, offs[1], 2, 1)):
            if (xx - off) % 8 < n: o[row, x] = c
    return o
def pool_tiles(k):
    """the canal's six animated patterns at step k (of 4): waves L/R, under them L/R, mid L/R"""
    wave = (1, 0, 0, 1, 1, 2, 2, 1)     # height of the water line, 8-pixel period, 2 px a step
    out = []
    for side in (0, 1):
        o = np.full((8, 8), 2, np.uint8)
        for x in range(8):
            h = wave[(x - 2 * k) % 8]
            o[:h, x] = 1; o[h, x] = 3
            if side == 0 and (x - 2 * k) % 8 in (1, 2): o[h + 1, x] = 3        # one crest in two is thicker
        out.append(o)
    sway = (0, 1, 2, 1)[k % 4]
    for side in (0, 1):                 # a few short glints, the upper ones lit
        o = np.full((8, 8), 2, np.uint8)
        for y, x, n, c in (((1, 1, 3, 3), (5, 4, 2, 1)) if side == 0 else ((3, 2, 2, 3), (6, 1, 3, 1))):
            for i in range(n): o[y, x + sway + i if x + sway + i < 8 else 7] = c
        out.append(o)
    dither = ("2222222222222222", "2222221222222222", "2212222222122212", "1222122212221222",
              "2212121222121212", "1211121112111211", "1112111111111121", "1111111111111111")
    for side in (0, 1):                 # from blue to the dark: the shade sways
        out.append(np.array([[int(dither[y][(x + sway + 8 * side) % 16]) for x in range(8)] for y in range(8)], np.uint8))
    return out
def deep_tiles():
    """the canal's still patterns: dark water with a few motes, and plain"""
    a = np.full((8, 8), 1, np.uint8); a[2, 1:3] = 2; a[5, 5] = 2
    return a, np.full((8, 8), 1, np.uint8)
def water_tiles(k):
    """the 14 animated 8x8 patterns (palette-3 indices) at step k (of 16), in ID order"""
    out = pool_tiles(k)
    for side in (0, 1):
        f = np.roll(fall_strip(side), 3 * k, 0); out += [f[:8], f[8:]]
    for kind in ("right", "left"):
        f = flow_idx(kind, k); out += [f[:8], f[8:]]
    return out
def water_idx(kind, odd):
    """16x16 indices of a water cell at step 0; odd: in an odd column"""
    t = water_tiles(0); mote, plain = deep_tiles(); a, b = (1, 0) if odd else (0, 1)
    q = {"surface": (t[a], t[b], t[2 + a], t[2 + b]), "mid": (t[4 + a], t[4 + b], *((plain, mote) if odd else (mote, plain))),
         "deep": (plain, plain, *((mote, plain) if odd else (plain, plain))),
         "fall": (t[6 + 2 * a], t[6 + 2 * b], t[7 + 2 * a], t[7 + 2 * b]),
         "right": (t[10], t[10], t[11], t[11]), "left": (t[12], t[12], t[13], t[13])}[kind]
    return np.block([[q[0], q[1]], [q[2], q[3]]])
def water_kind(col, blank, r, c):
    """what the cell shows (see above); col: collision nibbles, blank: cells vanilla draws black"""
    ct = int(col[r, c])
    if ct == 0x6:
        d = 0
        while r - d - 1 >= 0 and col[r - d - 1, c] == 0x6: d += 1
        return ("surface", "mid", "deep")[min(d, 2)]
    if ct == 0xC: return "fall"
    if ct not in (0x8, 0xA) or blank[r, c]: return None
    if r and col[r - 1, c] in (0x8, 0xA, 0xC) and not blank[r - 1, c]: return "fall"
    return "right" if ct == 0x8 else "left"
def water_rgb(kind, odd):
    C = [P.NES[BACK]] + [P.NES[c] for c in PALS[3]]
    return np.array([[C[v] for v in row] for row in water_idx(kind, odd)], np.int32)

def vanilla():
    return open(VANILLA, "rb").read()[16:]

def bank(rom, n):
    return rom[n * 0x2000:(n + 1) * 0x2000]

def cs_tiles(name):
    im = np.array(Image.open(CS + "Stage/" + name + ".pbm").convert("RGB")).astype(np.int32)
    return {t: im[(t // 16) * 16:(t // 16) * 16 + 16, (t % 16) * 16:(t % 16) * 16 + 16] for t in range(im.shape[0] // 16 * 16)}

def weed():
    d = open(CS + "Stage/Weed.pxm", "rb").read()
    w, h = struct.unpack("<HH", d[4:8])
    m = np.frombuffer(d[8:8 + w * h], np.uint8).reshape(h, w).astype(int)
    a = open(CS + "Stage/Weed.pxa", "rb").read()
    return m, a

def is_slope(attr): return 0x50 <= attr <= 0x57
def is_solid(attr): return (attr & 0x0F) in (1, 3) or is_slope(attr)

def sig(solid, y, x):
    """8 neighbours, clockwise from north; out of bounds = solid"""
    return tuple(bool(solid(y + dy, x + dx)) for dy, dx in
                 ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)))

def learn():
    """Grasstown's tiling rules: (8-neighbour pattern, x&1, y&1) -> tile counts, for earth
    cells and for air cells beside earth (grass tufts, hanging grass)"""
    m, a = weed()
    h, w = m.shape
    solid = lambda y, x: not (0 <= y < h and 0 <= x < w) or is_solid(a[m[y, x]])
    stone = lambda y, x: 0 <= y < h and 0 <= x < w and m[y, x] in STONE
    from collections import Counter, defaultdict
    earth, air = defaultdict(Counter), defaultdict(Counter)
    for y in range(h):
        for x in range(w):
            t = m[y, x]; at = a[t]
            s = sig(solid, y, x)
            if t in EARTH and not is_slope(at) and is_solid(at):
                earth[(s, x & 1, y & 1)][t] += 1
            elif not is_solid(at) and (at & 0x0F) == 0 and at in (0x00, 0x40):
                if any(stone(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)): continue
                if any(s): air[(s, x & 1, y & 1)][t] += 1
    return earth, air

def pick(table, s, px, py, default):
    """the most common tile for this pattern; then the 4-neighbour pattern; then default"""
    c = table.get((s, px, py))
    if c: return c.most_common(1)[0][0]
    from collections import Counter
    agg = Counter()
    for (s2, x2, y2), cnt in table.items():
        if (s2[0], s2[2], s2[4], s2[6]) == (s[0], s[2], s[4], s[6]) and (x2, y2) == (px, py):
            agg.update(cnt)
    if agg: return agg.most_common(1)[0][0]
    return default

def room_layout(bk):
    """global cell position of each screen: horizontal rooms run right, $40 rooms go down,
    $80 rooms go up (MM4's room flags, $B530)"""
    rd = lambda a: bk[a & 0x1FFF]
    pos, x, y, s = {}, 0, 0, 0
    for r in range(16):
        f = rd(0xB530 + r)
        for k in range((f & 0x0F) + 1):
            if s >= NSCREENS: break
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

def vanilla_grid(bk, s):
    rd = lambda a: bk[a & 0x1FFF]
    sid = rd(0xB500 + s)
    mt = np.zeros((16, 16), int)
    for i in range(64):
        blk = rd(0xA900 + sid * 0x40 + i)
        for k in range(4):
            mt[(i >> 3) * 2 + (k >> 1), (i & 7) * 2 + (k & 1)] = rd(0xA500 + blk * 4 + k)
    col = np.vectorize(lambda v: rd(0xA400 + v) >> 4)(mt)
    return mt, col

def vanilla_blank(rom, bk, mt):
    """cells vanilla leaves empty but for a few dots of spray (under an eighth lit; tiles bank
    $10 at $9000). Its only such flow cells are the five of metatile $6F, screen 11 column 3"""
    chr_ = bank(rom, 0x10)[0x1000:0x2000]
    def empty(m):
        t = [chr_[bk[q * 0x100 + m] * 16:][:16] for q in range(4)]
        return sum(bin(d[y] | d[y + 8]).count("1") for d in t for y in range(8)) < 32
    return np.vectorize(lambda m: empty(int(m)))(mt)

def door_rgb(rom, bk):
    """metatile $FF (the boss door) as drawn in vanilla (tiles bank $10 at $9000, set 0)"""
    rd = lambda a: bk[a & 0x1FFF]
    chr_ = bank(rom, 0x10)[0x1000:0x2000]
    pal = [rd(0xB590 + i) for i in range(16)]
    p = rd(0xA400 + 0xFF) & 3
    out = np.zeros((16, 16, 3), np.int32)
    for q in range(4):
        t = rd(0xA000 + q * 0x100 + 0xFF)
        d = chr_[t * 16:t * 16 + 16]
        for y in range(8):
            for x in range(8):
                c = ((d[y] >> (7 - x)) & 1) | (((d[y + 8] >> (7 - x)) & 1) << 1)
                out[(q >> 1) * 8 + y, (q & 1) * 8 + x] = P.NES[pal[p * 4 + c] if c else BACK]
    return out

def compose():
    """-> per screen: RGB 256x256, collision nibbles, vanilla metatiles"""
    rom = vanilla()
    bk = bank(rom, STAGE_BANK)
    prt = cs_tiles("PrtWeed")
    spike = cs_tiles(SPIKE[0])[SPIKE[1]]
    back = np.array(Image.open(CS + "bkBlue.pbm").convert("RGB")).astype(np.int32)
    earth, air = learn()
    grids = {s: vanilla_grid(bk, s) for s in range(NSCREENS)}
    # neighbours past a screen's edge continue its edge cells (screens join in several ways)
    cl = lambda v: min(max(v, 0), 15)
    def solid_in(col, Y, X): return col[cl(Y), cl(X)] in (0x1, 0x3, 0x5)
    def earthy(col, Y, X):
        return any(all(solid_in(col, Y + oy + dy, X + ox + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
                   for oy in (-1, 0, 1) for ox in (-1, 0, 1))
    door = door_rgb(rom, bk)
    out = []
    for s in range(NSCREENS):
        mt, col = grids[s]
        mat = {(r, c): ("earth" if earthy(col, r, c) else "stone")
               for r in range(16) for c in range(16) if col[r, c] == 0x1}
        solid = lambda Y, X: solid_in(col, Y, X)
        img = np.zeros((256, 256, 3), np.int32)
        blank = vanilla_blank(rom, bk, mt)
        kinds = np.array([[water_kind(col, blank, r, c) or "" for c in range(16)] for r in range(16)])
        for r in range(16):
            for c in range(16):
                Y, X = r, c
                bg = back[(r * 16) % 64:(r * 16) % 64 + 16, (c * 16) % 64:(c * 16) % 64 + 16]
                ct = col[r, c]
                if ct == 0x5:
                    q = door
                elif ct == 0x1 and mat[(Y, X)] == "earth":
                    q = prt[pick(earth, sig(solid, Y, X), X & 1, Y & 1, FILL[(X & 1, Y & 1)])]
                elif ct == 0x1:
                    # 2x2 stone squares aligned on even cells: a face block
                    oy, ox = Y & ~1, X & ~1
                    sq = all(mat.get((oy + dy, ox + dx)) == "stone" for dy in (0, 1) for dx in (0, 1))
                    q = prt[FACE[(Y - oy) * 2 + (X - ox)] if sq else 1]
                elif ct == 0x3:
                    q = spike
                elif kinds[r, c]:
                    q = water_rgb(kinds[r, c], c & 1)
                else:
                    earth_nb = lambda y, x: mat.get((cl(y), cl(x))) == "earth" or col[cl(y), cl(x)] in (0x3, 0x5)
                    s8 = sig(lambda y, x: solid(y, x) and earth_nb(y, x), Y, X)
                    t = pick(air, s8, X & 1, Y & 1, 0) if any(s8) else 0
                    q = prt[t]
                sl = (slice(r * 16, r * 16 + 16), slice(c * 16, c * 16 + 16))
                if ct == 0x5 or kinds[r, c]:
                    img[sl] = q
                else:
                    tr = (q == 0).all(2)[..., None]
                    if ct == 0x3 and r and kinds[r - 1, c]: bg = np.array(P.NES[PALS[3][0]])     # spikes on the canal's bed
                    img[sl] = np.where(tr, bg, q)
        for k, v in COLMAP.items():
            img[(img == k).all(2)] = P.NES[v]
        control = np.array([[bk[0x400 + int(mt[y,x])] & 0xFC for x in range(16)] for y in range(16)])
        out.append(dict(rgb=img, col=col, mt=mt, control=control, water=kinds))
    return out

# ---- palettes and quantization ----------------------------------------------------
def nes_rgb(i): return np.array(P.NES[i], np.int32)

def quantize(screens, pals):
    C = np.array([[nes_rgb(BACK)] + [nes_rgb(c) for c in p] for p in pals])   # 4x4x3
    wt = np.array([3, 4, 2])
    out = []
    for s in screens:
        img = np.zeros((256, 256), np.uint8)
        pal = np.zeros((16, 16), np.uint8)
        for r in range(16):
            for c in range(16):
                q = s["rgb"][r * 16:r * 16 + 16, c * 16:c * 16 + 16].reshape(256, 1, 1, 3)
                d = (((q - C[None]) ** 2) * wt).sum(3)              # 256 x 4 pals x 4 cols
                e = d.min(2).sum(0)
                p = int(e.argmin())
                pal[r, c] = p
                img[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = d[:, p].argmin(1).reshape(16, 16)
        coll = np.vectorize(lambda v: {0x1: "#", 0x3: "^", 0x5: "D"}.get(v, "."))(s["col"])
        out.append(dict(img=img, pal=pal, coll=coll, col=s["col"], control=s["control"], mt=s["mt"], water=s["water"], set="toad"))
    return out

def finish():
    rgb = compose()
    pals = PALS
    scr = quantize(rgb, pals)
    B.PALS["toad"] = pals
    P.BACK = BACK
    # merges keep the collision (and its exact vanilla code: grouped by "col" through coll)
    # and what kind of water a cell shows
    for s in scr: s["coll"] = np.array([["%02X" % v + w for v, w in zip(*row)] for row in zip(s["control"], s["water"])], "U12")
    B.reduce_blocks(scr, "toad", 250)
    door = set()
    for s in scr:
        for r in range(16):
            for c in range(16):
                if s["col"][r, c] == 0x5:
                    q = s["img"][r * 16:r * 16 + 16, c * 16:c * 16 + 16]
                    door |= {q[y:y + 8, x:x + 8].tobytes() for y in (0, 8) for x in (0, 8)}
    door |= {t.tobytes() for t in (*water_tiles(0), *deep_tiles())}
    B.reduce_tiles(scr, "toad", 255, door)
    return scr, pals

def tables(screens, tile0=bytes(64)):
    """-> tile patterns, metatiles (tl, tr, bl, br, attr), blocks, layouts, screen -> layout.
    The door keeps metatile $FF (MM4's door code looks for it). tile0: pattern 0's pixels
    (MM4 clears an opened boss door to tile 0)."""
    pats = [tile0]
    pid = {pats[0]: 0}
    def tid(q):
        q = q.tobytes()
        if q not in pid: pid[q] = len(pats); pats.append(q)
        return pid[q]
    mts, mid, nxt = [None] * 256, {}, 0
    blocks, bid, lays, lid, which = [], {}, [], {}, {}
    for si, s in enumerate(screens):
        grid = np.zeros((16, 16), int)
        for r in range(16):
            for c in range(16):
                q = s["img"][r * 16:r * 16 + 16, c * 16:c * 16 + 16]
                e = (tid(q[:8, :8]), tid(q[:8, 8:]), tid(q[8:, :8]), tid(q[8:, 8:]),
                     int(s["control"][r, c]) | int(s["pal"][r, c]))
                if s["col"][r, c] == 0x5:
                    assert mts[0xFF] in (None, e), "two different door cells"
                    mts[0xFF] = e; grid[r, c] = 0xFF; continue
                if e not in mid:
                    while mts[nxt] is not None: nxt += 1
                    mid[e] = nxt; mts[nxt] = e
                grid[r, c] = mid[e]
        lay = []
        for br in range(8):
            for bc in range(8):
                b4 = tuple(int(grid[br * 2 + k // 2, bc * 2 + k % 2]) for k in range(4))
                if b4 not in bid: bid[b4] = len(blocks); blocks.append(b4)
                lay.append(bid[b4])
        lay = tuple(lay)
        if lay not in lid: lid[lay] = len(lays); lays.append(lay)
        which[si] = lid[lay]
    assert nxt < 0xFF and len(pats) <= 256 and len(blocks) <= 256 and len(lays) <= 32, \
        (nxt, len(pats), len(blocks), len(lays))
    mts = [m or (0, 0, 0, 0, 0) for m in mts]
    # pattern IDs: the animated water last ($F2-$FF, R1: never rain-swapped), then patterns
    # drawn only in palette 3 with backdrop colours first (they get rain, IDs < $80)
    pal_of = {}
    for m in mts:
        for t in m[:4]: pal_of.setdefault(t, set()).add(m[4] & 3)
    water = [t.tobytes() for t in water_tiles(0)]
    rainy = lambda i: i and pal_of.get(i) == {3} and pats[i] not in water and \
        any(v in (1, 2) for v in pats[i])
    order = [0] + [i for i in range(1, len(pats)) if rainy(i)] + \
            [i for i in range(1, len(pats)) if not rainy(i) and pats[i] not in water]
    assert len(order) <= WATER_IDS, len(order)
    new = {old: n for n, old in enumerate(order)}
    for w, q in enumerate(water):
        new[pats.index(q)] = WATER_IDS + w
    npats = [bytes(64)] * 256
    for o, n in new.items(): npats[n] = pats[o]
    npats = npats[:max(new.values()) + 1]
    mts = [tuple(new[t] for t in m[:4]) + (m[4],) if any(m) else m for m in mts]
    global RAINY
    RAINY = sum(1 for i in range(1, len(pats)) if rainy(i))
    return npats, mts, blocks, lays, which

def rain_phases(pats):
    """four 2 KB copies of patterns 0-127, each with diagonal rain streaks (colour 3, $21)
    drawn over the backdrop colours of the palette-3-only patterns; step k moves them 2 px
    down and 2 px left (MM4's outdoor wind pushes left). An 8-pixel period, with a random
    start per pattern, so the four steps loop."""
    import random
    rnd = random.Random(1210)
    offs = [(rnd.randrange(8), rnd.randrange(8)) for _ in range(128)]
    out = []
    for k in range(4):
        ph = []
        for i in range(128):
            q = np.frombuffer(pats[i], np.uint8).reshape(8, 8).copy() if i < len(pats) else np.zeros((8, 8), np.uint8)
            if 0 < i <= RAINY:
                ox, oy = offs[i]
                for y in range(8):
                    for x in range(8):
                        d = (x + y + ox) % 8                 # one "/" line per tile...
                        if d == 0 and (y - oy - 2 * k) % 8 < 3 and q[y, x] in (1, 2):
                            q[y, x] = 3                      # ...3 px of it lit, falling
            ph.append(q.tobytes())
        out.append(B.chr_bytes(ph))
    return out

def emit(screens, pals, asm_path):
    rom = vanilla()
    bk = bank(rom, STAGE_BANK)
    rd = lambda a: bk[a & 0x1FFF]
    pats, mts, blocks, lays, which = tables(screens)
    print(f"Grasstown: {len(pats)} tiles, {sum(1 for m in mts if any(m))} metatiles, {len(blocks)} blocks, {len(lays)} screens")
    L = ["; generated by tools/grasstown_reskin.py: Toad Man's stage in Grasstown art (Cave Story)",
         f"; bank ${STAGE_BANK:02X}: metatiles, blocks, screens, screen list, palettes, enemies;",
         f"; bank ${CHR_BANK:02X}: the background tiles", "", f"bank ${STAGE_BANK:02X}", "org $A000"]
    for q in range(5):
        B.db(L, [m[q] for m in mts])
    L.append("org $A500"); B.db(L, [v for b4 in blocks for v in b4] + [0] * (4 * (256 - len(blocks))))
    L.append("org $A900"); B.db(L, [v for l in lays for v in l])
    L.append("org $B500"); B.db(L, [which[i] for i in range(len(screens))])
    # Source-based enemies on broad landings/open flight lanes. Native robots,
    # subboss parts and palette events are removed; health pickups remain.
    from grasstown_enemies import placements,REGULAR_ROOMS,KULALA_ROOMS
    ens = placements()
    for i in range(128):
        e = tuple(rd(a + i) for a in (0xB100, 0xB180, 0xB200, 0xB280))
        if e[0] == 0xFF: break
        if e[3] in (BOSS_ID, 0x5B): ens.append(e)
    ens.sort()
    pad = lambda v: v + [0xFF] * (128 - len(v))
    L.append("org $B100")
    for k in range(4):
        B.db(L, pad([e[k] for e in ens]))
    L.append("org $B300"); B.db(L, [sum(1 for e in ens if e[0] < sc) for sc in range(0x30)])
    L.append("org $B560"); B.db(L, [0x2E if rd(0xB560+i)==0x2E else 0x5B if i in KULALA_ROOMS else 0x5C if i in REGULAR_ROOMS else 0x5F for i in range(16)])
    # every room's palette set is the same Grasstown set; no palette animation ($B5A0 bytes 0:
    # vanilla's 80 00 81 00 animated the rain and waterfalls)
    pb = []
    for p in pals: pb += [BACK] + list(p)
    L.append("org $B590"); B.db(L, (pb + [0, 0, 0, 0]) * 3, 20)
    L += ["", "bank $28", f"org ${GFX_ENTRY:04X}", f"  db ${CHR_BANK:02X}, $10, $80, $00"]
    # Initial/checkpoint graphics are loaded by set 1 before room sprite sets
    # run. Keep Quote's common load, replace only its stage-enemy region.
    from grasstown_enemies import PALS as ENEMY_PALS
    L += ["org $B901"]
    B.db(L,[BACK,*ENEMY_PALS[2],BACK,*ENEMY_PALS[3]])
    L += ["org $B915", "  db $62,$06,$80,$1A,$FF"]
    # Pause-menu return uses set $21, a separate first-128-tile restore entry.
    # Point it at Grasstown too; otherwise menu close restores MM4 sewer tiles.
    L += ["org $BB83", f"  db ${CHR_BANK:02X},$08,$80,$00"]
    # Native midstage set overlays $0800-$0CFF. Reload the matching slice of
    # our own CHR instead of native sewer tiles; room transition logic stays.
    L += ["org $BD8A", f"  db ${CHR_BANK:02X}, $05, $88, $08,$FF"]
    L += ["org $BD82"]          # checkpoint overlay also has its own sprite palettes
    B.db(L,[BACK,*ENEMY_PALS[2],BACK,*ENEMY_PALS[3]])
    L += ["", f"bank ${CHR_BANK:02X}", "org $8000"]
    B.db(L, list(B.chr_bytes(pats) + bytes(16 * (256 - len(pats)))))
    print(f"Grasstown: {RAINY} rain patterns (IDs 1-{RAINY}), water $F2-$FF")
    assert RAINY < 128
    L += ["", f"bank ${RAIN_BANK:02X}", "org $8000"]
    for ph in rain_phases(pats): B.db(L, list(ph))
    # hack/grasstown_fx.asm: the falls' two strips, each bit plane 32 bytes (the 16 rows
    # twice: read from any row on); then steps 0-3 of the flows (64 bytes) and the canal (96)
    L += ["", "bank $50", "org $8C40", "Grass_FallChr:"]
    for side in (0, 1):
        for bit in (0, 1):
            B.db(L, [sum(int(v >> bit & 1) << (7 - x) for x, v in enumerate(row)) for row in fall_strip(side)] * 2)
    byt = lambda ts: list(B.chr_bytes([t.tobytes() for t in ts]))
    L.append("Grass_FlowChr:")
    for k in range(4): B.db(L, byt(water_tiles(k)[10:]))
    L.append("Grass_PoolChr:")
    for k in range(4): B.db(L, byt(pool_tiles(k)))
    L += ["Grass_WaterEnd:", "  warnpc $9001"]
    open(asm_path, "w").write("\n".join(L) + "\n")

def render(s, pals):
    C = [[P.NES[BACK]] + [P.NES[c] for c in p] for p in pals]
    im = Image.new("RGB", (256, 240))
    px = im.load()
    for y in range(240):
        for x in range(256):
            px[x, y] = tuple(C[s["pal"][y // 16, x // 16]][s["img"][y, x]])
    return im

if __name__ == "__main__":
    if sys.argv[1] == "emit":
        scr, pals = finish()
        emit(scr, pals, "hack/gen/grasstown_data.asm")
    elif sys.argv[1] == "preview":
        if len(sys.argv) > 3 and sys.argv[3] == "raw":
            rgb = compose()
            ims = [Image.fromarray(s["rgb"][:240].astype(np.uint8)) for s in rgb]
        else:
            scr, pals = finish()
            ims = [render(s, pals) for s in scr]
        cols = 6
        o = Image.new("RGB", (cols * 260, 5 * 244), (60, 60, 60))
        d = ImageDraw.Draw(o)
        for i, im in enumerate(ims):
            o.paste(im, ((i % cols) * 260, (i // cols) * 244))
            d.text(((i % cols) * 260 + 4, (i // cols) * 244 + 2), str(i), fill=(255, 0, 255))
        o.save(sys.argv[2])
