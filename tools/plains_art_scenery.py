# Source-derived Plains of Passage scenery. The NES has 256 background patterns per
# set; scale whole source elements on a fixed pixel grid instead of repeating tree
# tiers or merging away their branches. Used only by plains_art_preview.py.
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image
import plains2chr as P

MAP, KIT = P.MAP, P.KIT
# Black is the universal backdrop. Sky colour $21 is explicit in both scenery
# palettes, so a pine/hill attribute cell can still show sky around its silhouette.
# Near pines and far scenery share palette 1: black, green, teal, sky. One distant
# shade becomes black rather than letting 16-pixel attribute cells recolour hills.
BACK = 0x0F
OUT_PALS = [(0x30, 0x3C, 0x21), (0x0A, 0x1C, 0x21),
            (0x07, 0x17, 0x0F), (0x1A, 0x2A, 0x0F)]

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

def scaled(element, width, height):
    """Nearest-neighbour conversion of a complete silhouette, without synthetic tiers."""
    return np.array(Image.fromarray(element).resize((width, height), Image.Resampling.NEAREST))


def elements():
    m = P.load_map()
    t = np.array(Image.open(KIT).convert("RGBA")).astype(np.int32)
    # Leave the full tree inside its crop. Whole-element scaling keeps every tier
    # in its source position and gives the distant layers their own smaller scale.
    big = scaled(cut(m, 240, 688, 368, 816, NEAR, cx=298), 80, 80)
    teal = np.pad(scaled(cut(m, 400, 712, 480, 800, FAR, cx=432), 40, 44),
                  ((0, 0), (4, 4)))
    tower = scaled(cut(m, 348, 656, 404, 784,
                       {(0, 64, 88): 1, (0, 136, 148): 2}), 28, 64)
    tufts = scaled(cut(m, 448, 800, 512, 816, FAR), 32, 8)
    hills = strip(t, 128, 16, 64, FAR, x0=144)
    # The whole 256-pixel source cloud span becomes a 128-pixel period, rather
    # than cutting a 64-pixel vertical slice through the full-sized cloud shapes.
    clouds = scaled(strip(t, 0, 96, 256, CLOUD), 128, 48)
    haze = scaled(strip(t, 96, 16, 64, CLOUD), 32, 8)
    return dict(big=big, teal=teal, tower=tower, hills=hills, clouds=clouds, haze=haze, tufts=tufts)


BIG_X = (64, 192)
TEAL_X = (96,)
TOWER_X = 128


def cave():
    """A clean source rock/window formation plus faceted rock curtains, 256x256.

    These are background pixels only. The native route supplies all collision.
    Restrict the map crop to scenery colours so its treasure pile is not baked in.
    Palette 0 keeps $2C first, as required by the existing cave CHR transition.
    """
    m = P.load_map()
    cmap = {(0, 64, 88): 3, (0, 136, 148): 2, (0, 232, 228): 1,
            (56, 192, 252): 1, (255, 255, 255): 1, (164, 232, 252): 1}
    crop = m[1088:1232, 2912:3056]
    formation = np.zeros(crop.shape[:2], np.uint8)
    for c, v in cmap.items():
        formation[np.all(crop == c, axis=2)] = v
    out = np.zeros((256, 256), np.uint8)
    out[32:176, 64:208] = formation
    # The source tiles' left and right fringes enclose the repeated central
    # facets. Keep a black gap around the window so the play space stays legible.
    kit = np.array(Image.open(KIT).convert("RGBA"))
    for y in range(0, 256, 16):
        for x, tx in ((0, 0), (16, 1), (32, 3), (224, 6), (240, 2)):
            ty = 13 if y % 32 == 0 else 14
            tile = kit[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16]
            cell = np.zeros((16, 16), np.uint8)
            for c, v in cmap.items():
                cell[(np.abs(tile[:, :, :3].astype(np.int32) - c).sum(2) <= 8) & (tile[:, :, 3] > 0)] = v
            out[y:y + 16, x:x + 16] = cell
    return out, np.zeros((16, 16), np.uint8)


def compose(el, tower=True, ground=208):
    """one 256x240 scenery screen: index image + palette per 16x16 cell (back to front)"""
    img = np.full((240, 256), 3, np.uint8)
    lay = np.zeros((240, 256), np.uint8)                    # topmost layer's palette per pixel
    def put(e, x, y, pal):
        h, w = e.shape
        for yy in range(h):
            Y = y + yy
            if not 0 <= Y < 240: continue
            for xx in range(w):
                X = x + xx
                if 0 <= X < 256 and e[yy, xx]:
                    value = int(e[yy, xx])
                    if pal == 3:                        # near: green + opaque black
                        value = (0, 1, 1, 0)[value]
                    elif pal == 1:                      # far: teal + black shade
                        value = (0, 0, 2, 0)[value]
                    img[Y, X] = value
                    lay[Y, X] = 2 if pal in (1, 3) else pal + 1
    for x in range(0, 256, el["clouds"].shape[1]):
        put(el["clouds"], x, 0, 0)
    for x in range(0, 256, el["haze"].shape[1]):
        put(el["haze"], x, el["clouds"].shape[0], 0)
    for x in range(0, 256, el["hills"].shape[1]):
        put(el["hills"], x, ground - 48, 1)
    img[ground - 32:ground] = 2; lay[ground - 32:ground] = 2   # far hills / forest floor
    for x in range(0, 256, el["tufts"].shape[1]):
        put(el["tufts"], x, ground - 16, 1)
    if tower:
        put(el["tower"], TOWER_X, ground - 16 - el["tower"].shape[0], 1)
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
                src = [P.NES[BACK]] + [P.NES[v] for v in OUT_PALS[q - 1]]
                dst = np.array([P.NES[BACK]] + [P.NES[v] for v in OUT_PALS[p]])
                lut = [int(((dst - np.array(c3)) ** 2).sum(1).argmin()) for c3 in src]
                sel = lb == q
                blk[sel] = np.array(lut, np.uint8)[blk[sel]]
    return img, pal

def render(img, pal, pals=OUT_PALS, backdrop=BACK):
    out = np.zeros(img.shape + (3,), np.uint8)
    for cy in range(img.shape[0] // 16):
        for cx in range(img.shape[1] // 16):
            cols = np.array([P.NES[backdrop]] + [P.NES[c] for c in pals[pal[cy, cx]]], np.uint8)
            out[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16] = cols[img[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16]]
    return Image.fromarray(out)

