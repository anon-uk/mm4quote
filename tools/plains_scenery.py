# Plains of Passage outdoor scenery for the NES (Drill Man's stage; docs/PLAINS_STAGE.md).
# Shovel Knight's backdrop is parallax layers (clouds, far hills + teal pines + the Tower of
# Fate, big near pines). On the NES it becomes one static background screen built from those
# elements, cut from the map art and laid out on the 8-px tile grid so tiles repeat:
# * pines are rebuilt as a tip + repeated tiers (each tier 16 px wider: the left/right halves
#   shift by one tile, a 16-px core slice is repeated), so any height costs the same tiles;
# * clouds and hills are horizontal strips repeating with a short period.
#   python3 -I tools/plains_scenery.py out.png        (preview + tile count)
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image
import plains2chr as P

MAP, KIT = P.MAP, P.KIT
# outdoor palettes (colour 0 = sky $21): 0 clouds, 1 far (teal pines, hills, tower), 2 dirt,
# 3 green (near pines, grass)
OUT_PALS = [(0x30, 0x3C, 0x1C), (0x0C, 0x1C, 0x0F), (0x07, 0x17, 0x0F), (0x1A, 0x2A, 0x0F)]
# (palette 1 is the cave rock palette too, so cave pieces work in both tile sets)

def rgb(c): return tuple(int(v) for v in c)

# map colour -> (palette, index) per layer
NEAR = {(0, 0, 0): 3, (0, 104, 0): 1, (0, 120, 0): 1, (0, 184, 0): 1}
FAR = {(0, 64, 88): 1, (0, 120, 0): 2, (0, 104, 0): 2, (0, 136, 148): 2, (0, 0, 0): 3}

def cut(m, x0, y0, x1, y1, cmap, cx=None):
    """element pixels -> index image (0 = transparent); with cx, only the run of element
    colours around column cx in each row (drops neighbouring trees)"""
    h, w = y1 - y0, x1 - x0
    out = np.zeros((h, w), np.uint8)
    for y in range(h):
        row = [cmap.get(rgb(m[y0 + y, x0 + x]), 0) for x in range(w)]
        if cx is None:
            out[y] = row; continue
        c = cx - x0
        if not row[c]:
            continue
        l = c
        while l > 0 and (row[l - 1] or any(row[max(0, l - 4):l - 1])): l -= 1
        r = c
        while r < w - 1 and (row[r + 1] or any(row[r + 2:r + 5])): r += 1
        out[y, l:r + 1] = row[l:r + 1]
    return out

def tierify(elem, split, tip, band, tiers):
    """pine = elem rows [0, tip) + `tiers` copies of rows [tip, tip + band) each 16 px wider:
    left part (split-32..split) shifted 8 px left per tier, right part shifted right, the
    16-px core slice (split-16..split) repeated in between. Output centred, width 32+16*tiers+32."""
    W = 64 + 16 * tiers
    H = tip + band * tiers
    out = np.zeros((H, W), np.uint8)
    mid = W // 2
    t = elem[:tip, split - 32:split + 32]
    out[:tip, mid - 32:mid + 32] = t
    for k in range(tiers):
        b = elem[tip:tip + band]
        y = tip + band * k
        grow = 8 * k
        out[y:y + band, mid - 32 - grow:mid - grow] = b[:, split - 32:split]
        out[y:y + band, mid + grow:mid + 32 + grow] = b[:, split:split + 32]
        for j in range(k):
            out[y:y + band, mid - grow + 16 * j:mid - grow + 16 * j + 16] = b[:, split - 16:split]
        # the core between the halves (16k px) is filled above; nothing else
    return out

def near(cmap, c):
    """cmap lookup tolerant of the tileset's off-by-one colours"""
    for k, v in cmap.items():
        if sum(abs(int(a) - b) for a, b in zip(c, k)) <= 8:
            return v
    return 0

def strip(t, y, h, period, cmap, x0=None):
    """a horizontal band of the tileset art (RGBA), seamless period, -> index image"""
    s = t[y:y + h]
    if x0 is None:
        x0 = P.seamless_start(s, period)
    out = np.zeros((h, period), np.uint8)
    for yy in range(h):
        for xx in range(period):
            px = s[yy, x0 + xx]
            out[yy, xx] = 0 if px[3] == 0 else near(cmap, px[:3])
    return out

CLOUD = {(255, 255, 255): 1, (252, 248, 252): 1, (164, 232, 252): 2, (56, 192, 252): 0, (0, 136, 148): 3}

def elements():
    m = P.load_map()
    t = np.array(Image.open(KIT).convert("RGBA")).astype(np.int32)
    big = cut(m, 240, 688, 360, 816, NEAR, cx=298)          # the opening's big pine
    big = tierify(big, 58, 56, 24, 3)                       # split at x 298 (crop col 58)
    teal = cut(m, 400, 712, 480, 800, FAR, cx=432)          # a far teal pine
    teal = tierify(teal, 32, 40, 24, 2)
    tower = cut(m, 348, 656, 404, 784,
                {(0, 64, 88): 1, (0, 136, 148): 2})       # exclude foreground tree colours
    tufts = cut(m, 448, 800, 512, 816, FAR)                 # far forest floor, grass tufts
    hills = strip(t, 128, 16, 64, FAR, x0=144)               # light far hill tops
    # Keep the complete sky height: starting at row 16 cut through cloud shapes.
    # Use clean tileset pixels; map composites contain foreground-tree occlusions.
    clouds = strip(t, 0, 96, CLOUD_PERIOD, CLOUD)
    haze = strip(t, 96, 16, 32, CLOUD)
    return dict(big=big, teal=teal, tower=tower, hills=hills, clouds=clouds, haze=haze, tufts=tufts)

CLOUD_PERIOD = 256
BIG_X = (0, 192, 256)
TEAL_X = (56, 148)
TOWER_X = 76

def compose(el, tower=True, ground=208):
    """one 256x240 scenery screen: index image + palette per 16x16 cell (back to front)"""
    img = np.zeros((240, 256), np.uint8)
    lay = np.zeros((240, 256), np.uint8)                    # topmost layer's palette per pixel
    def put(e, x, y, pal):
        h, w = e.shape
        for yy in range(h):
            Y = y + yy
            if not 0 <= Y < 240: continue
            for xx in range(w):
                X = x + xx
                if 0 <= X < 256 and e[yy, xx]:
                    img[Y, X] = e[yy, xx]; lay[Y, X] = pal + 1
    for x in range(0, 256, el["clouds"].shape[1]):
        put(el["clouds"], x, 0, 0)
    for x in range(0, 256, el["haze"].shape[1]):
        put(el["haze"], x, 96, 0)
    for x in range(0, 256, el["hills"].shape[1]):
        put(el["hills"], x, ground - 48, 1)
    img[ground - 32:ground] = 2; lay[ground - 32:ground] = 2   # far hills / forest floor
    for x in range(0, 256, el["tufts"].shape[1]):
        put(el["tufts"], x, ground - 16, 1)
    if tower:
        put(el["tower"], TOWER_X, 16, 1)
    for x in TEAL_X:
        put(el["teal"], x - el["teal"].shape[1] // 2, ground - el["teal"].shape[0], 1)
    for x in BIG_X:
        put(el["big"], x - el["big"].shape[1] // 2, ground - el["big"].shape[0], 3)
    pal = np.zeros((15, 16), np.uint8)
    for cy in range(15):
        for cx in range(16):
            sl = (slice(cy * 16, cy * 16 + 16), slice(cx * 16, cx * 16 + 16))
            c = lay[sl].ravel()
            c = c[c > 0]
            p = (np.bincount(c).argmax() - 1) if len(c) else 0
            pal[cy, cx] = p
            # pixels of other layers -> the nearest colour of this cell's palette
            blk, lb = img[sl], lay[sl]
            for q in set(lb.ravel()) - {0, p + 1}:
                src = [P.NES[P.BACK]] + [P.NES[v] for v in OUT_PALS[q - 1]]
                dst = np.array([P.NES[P.BACK]] + [P.NES[v] for v in OUT_PALS[p]])
                lut = [int(((dst - np.array(c3)) ** 2).sum(1).argmin()) for c3 in src]
                sel = lb == q
                blk[sel] = np.array(lut, np.uint8)[blk[sel]]
    return img, pal

def tiles(img, rows=None):
    s = set()
    for y in range(0, img.shape[0], 8):
        for x in range(0, img.shape[1], 8):
            s.add(img[y:y + 8, x:x + 8].tobytes())
    return s

def reduce(imgs, pals, K, palset=OUT_PALS):
    """merge the 8x8 patterns of index images (with per-16x16 palettes) down to K, keeping
    the set that minimises the rendered colour error (greedy k-medoids). In place."""
    PAL = np.array([[P.NES[P.BACK]] + [P.NES[c] for c in p] for p in palset], np.int32)
    occ = []
    for n, (img, pal) in enumerate(zip(imgs, pals)):
        for y in range(0, img.shape[0], 8):
            for x in range(0, img.shape[1], 8):
                occ.append((n, y, x, img[y:y + 8, x:x + 8].tobytes(), pal[y // 16, x // 16]))
    pats = sorted(set(o[3] for o in occ))
    if len(pats) <= K:
        return len(pats)
    Pm = np.array([np.frombuffer(q, np.uint8) for q in pats])
    E = np.zeros((len(occ), len(pats)))
    for i, (n, y, x, q, p) in enumerate(occ):
        ref = PAL[p][np.frombuffer(q, np.uint8)]
        E[i] = ((PAL[p][Pm] - ref[None]) ** 2).sum((1, 2))
    alive = np.ones(len(pats), bool)
    while alive.sum() > K:
        Ea = np.where(alive[None], E, np.inf)
        o = np.argsort(Ea, axis=1)
        inc = np.zeros(len(pats))
        np.add.at(inc, o[:, 0], Ea[np.arange(len(occ)), o[:, 1]] - Ea[np.arange(len(occ)), o[:, 0]])
        inc[~alive] = np.inf
        for j in np.argsort(inc)[:max(1, min(int((alive.sum() - K) * 0.1), 10))]:
            alive[j] = False
    ch = np.where(alive[None], E, np.inf).argmin(1)
    for i, (n, y, x, q, p) in enumerate(occ):
        imgs[n][y:y + 8, x:x + 8] = Pm[ch[i]].reshape(8, 8)
    return len(pats)

def render(img, pal, pals=OUT_PALS):
    out = np.zeros(img.shape + (3,), np.uint8)
    for cy in range(img.shape[0] // 16):
        for cx in range(img.shape[1] // 16):
            cols = np.array([P.NES[P.BACK]] + [P.NES[c] for c in pals[pal[cy, cx]]], np.uint8)
            out[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16] = cols[img[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16]]
    return Image.fromarray(out)

if __name__ == "__main__":
    el = elements()
    a, pa = compose(el, True)
    b, pb = compose(el, False)
    K = int(sys.argv[2]) if len(sys.argv) > 2 else 180
    n = reduce([a, b], [pa, pb], K)
    print("scenery tiles (both screens):", n, "->", len(tiles(a) | tiles(b)))
    im = Image.new("RGB", (512, 240))
    im.paste(render(a, pa), (0, 0)); im.paste(render(b, pb), (256, 0))
    if len(sys.argv) > 1 and sys.argv[1] != "-":
        im.resize((1024, 480), Image.NEAREST).save(sys.argv[1])
