# Plains of Passage (Shovel Knight) as Drill Man's stage, NES-style (docs/PLAINS_STAGE.md).
# Step 1 (this file so far): read the map, classify every 16x16 cell, and render a preview
# of the NES version: the terrain kit from the tileset (rows 13-16), redrawn in 4 palettes,
# repeating cloud / treeline bands for the sky, black + cave rock for caves.
#   python3 -I tools/plains2chr.py preview out.png x0 y0 w h [...]   (map pixels)
import os, sys, ast, re
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image

MAP = "assets/plains/shovel-knight-plains-pc-map.webp"
KIT = "assets/plains/plainsOfPassage.png"
VOID = (28, 96, 126)
NES = ast.literal_eval(re.search(r"^NES = (\[.*?\])\n", open(os.path.join(os.path.dirname(__file__), "menu2chr.py")).read(), re.S | re.M).group(1))
BACK = 0x21
PALS = [(0x30, 0x31, 0x1C),     # 0 sky: clouds, the sky gradient
        (0x0C, 0x1C, 0x0F),     # 1 far forest, cave rock
        (0x07, 0x17, 0x0F),     # 2 dirt, rock, ladder, spikes
        (0x1A, 0x2A, 0x0F)]     # 3 grass tops, plants, the pine treeline
BUDGET = {"terrain": 100, "cave": 32, "decor": 16}         # 8x8 tiles; the backdrop ~90 more

# kit tile -> class: solid, grass (solid, top edge), ladder, spike, decor, cave (background)
SOLID = {(6, 14), (7, 14), (8, 14), (13, 14), (16, 14), (17, 14), (18, 14), (24, 14), (0, 15), (4, 15), (5, 15),
         (6, 15), (9, 15), (10, 15), (12, 15), (13, 15), (15, 15), (16, 15), (17, 15), (18, 15), (19, 15), (20, 15),
         (23, 15), (1, 16)}
GRASS = {(9, 14), (10, 14), (11, 14), (12, 14), (14, 14), (15, 14), (19, 14), (20, 14), (22, 14), (23, 14),
         (11, 15), (14, 15), (24, 15), (0, 16)}
LADDER = {(5, 14)}
SPIKE = {(22, 15)}
DECOR = {(14, 13), (15, 13), (21, 14), (1, 15), (2, 15), (3, 15), (7, 15), (8, 15), (21, 15)}

def nes(i): return np.array(NES[i], dtype=np.int32)

def load_map():
    return np.array(Image.open(MAP).convert("RGB")).astype(np.int32)

def load_kit():
    t = np.array(Image.open(KIT).convert("RGBA")).astype(np.int32)
    kit = {}
    for ty in range(13, 17):
        for tx in range(25):
            c = t[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16]
            if c[:, :, 3].max():
                kit[(tx, ty)] = c
    return kit

BROWNS = [(80, 48, 0), (172, 128, 0)]

def brownish(b):
    p = b.reshape(-1, 3)
    return sum(((np.abs(p - np.array(c)).sum(1) <= 12).mean() for c in BROWNS)) >= 0.05

def classify(m, kit):
    """-> (H/16, W/16) arrays: kit tile key or None, class string"""
    H, W, _ = m.shape
    keys = list(kit)
    arr = np.stack([kit[k][:, :, :3] for k in keys])
    alpha = np.stack([kit[k][:, :, 3] > 0 for k in keys])
    nopq = alpha.sum((1, 2))
    tile = np.empty((H // 16, W // 16), dtype=object)
    cls = np.empty((H // 16, W // 16), dtype=object)
    for cy in range(H // 16):
        for cx in range(W // 16):
            b = m[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16]
            if (b == VOID).all() or (cy < 8 and cx < 30):
                cls[cy, cx] = "void"; continue
            ok = (np.abs(arr - b[None]).sum(3) <= 12) & alpha
            frac = ok.sum((1, 2)) / nopq
            frac[nopq < 64] *= 0.9                    # (sparse tiles must match better)
            i = int(frac.argmax())
            k = keys[i]
            if frac[i] >= 0.9 and (k in SOLID or k in GRASS) and not brownish(b):
                frac[i] = 0                            # (dark tree parts: not ground)
            if frac[i] >= 0.9 and k not in SOLID | GRASS | LADDER | SPIKE | DECOR and (b.sum(2) == 0).mean() > 0.85:
                frac[i] = 0                            # (near-black cave pieces: plain cave air)
            if frac[i] >= 0.9:
                tile[cy, cx] = k
                cls[cy, cx] = ("solid" if k in SOLID else "grass" if k in GRASS else "ladder" if k in LADDER else
                               "spike" if k in SPIKE else "decor" if k in DECOR else "cave")
            else:
                black = (b.sum(2) == 0).mean()
                cls[cy, cx] = "cavebg" if black > 0.6 else "sky"
    return tile, cls

def collision(cls):
    """-> (H/16, W/16) of '.' air, '#' solid, 'H' ladder, '^' spike, 'x' void. A black / cave
    region is air only if a grass top faces into it from below, or it holds a ladder or a
    plant; otherwise it's the black inside of solid ground (as Shovel Knight draws it)."""
    h, w = cls.shape
    col = np.full((h, w), ".", dtype="<U1")
    for y in range(h):
        for x in range(w):
            c = cls[y, x]
            col[y, x] = {"void": "x", "solid": "#", "grass": "#", "ladder": "H", "spike": "^"}.get(c, ".")
    dark = np.isin(cls, ["cave", "cavebg"])
    seen = np.zeros((h, w), bool)
    for y in range(h):
        for x in range(w):
            if not dark[y, x] or seen[y, x]:
                continue
            comp, stack, air = [], [(y, x)], False
            seen[y, x] = True
            while stack:
                cy, cx = stack.pop(); comp.append((cy, cx))
                if cy + 1 < h and cls[cy + 1, cx] == "grass": air = True
                for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny < h and 0 <= nx < w:
                        if cls[ny, nx] in ("ladder", "decor", "sky"): air = True
                        if dark[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True; stack.append((ny, nx))
            if not air:
                for cy, cx in comp:
                    col[cy, cx] = "#"
    return col

def tiles8(ti, alpha):
    """the 8x8 patterns a 16x16 kit cell needs (both fills of its transparent pixels: sky, black)"""
    out = set()
    for v in ((0, 3) if (~alpha).any() else (0,)):
        t = ti.copy(); t[~alpha] = v
        out.update(t[a:a + 8, b:b + 8].tobytes() for a in (0, 8) for b in (0, 8))
    return out

def curate(tile, cls, kit):
    """keep the most used kit cells of each group within BUDGET 8x8 tiles; the rest become the
    nearest kept cell of their class (rare plants are dropped)"""
    import collections
    group = {"grass": "terrain", "solid": "terrain", "ladder": "terrain", "spike": "terrain",
             "cave": "cave", "decor": "decor"}
    cnt = collections.Counter((cls[i], k) for i, k in np.ndenumerate(tile) if k is not None)
    used = {g: set() for g in BUDGET}
    keep = set()
    for (c, k), n in cnt.most_common():
        g = group[c]
        new = tiles8(nes_tile(kit[k], cell_pal(c)), kit[k][:, :, 3] > 0)
        if len(used[g] | new) <= BUDGET[g] or c in ("ladder", "spike"):
            used[g] |= new; keep.add((c, k))
    sub = {}
    for (c, k) in cnt:
        if (c, k) in keep:
            continue
        a = nes_tile(kit[k], cell_pal(c))
        cand = [kk for (cc, kk) in keep if cc == c]
        sub[(c, k)] = min(cand, key=lambda kk: int((nes_tile(kit[kk], cell_pal(c)) != a).sum())) if cand and c != "decor" else None
    out = tile.copy(); cls2 = cls.copy()
    for i, k in np.ndenumerate(tile):
        if k is not None and (cls[i], k) in sub:
            out[i] = sub[(cls[i], k)]
            if out[i] is None:
                cls2[i] = "sky"
    return out, cls2, {g: len(v) for g, v in used.items()}

def cell_pal(c):
    return 1 if c == "cave" else 3 if c in ("grass", "decor") else 2

def nes_tile(rgba, pal):
    """16x16 RGBA -> palette index 0-3 (0 = backdrop / transparent), nearest of the palette"""
    ch = np.stack([nes(BACK)] + [nes(c) for c in PALS[pal]])
    px = rgba[:, :, :3].reshape(-1, 3)
    d = ((px[:, None, :] - ch[None]) ** 2).sum(2)
    out = d.argmin(1).reshape(16, 16)
    if rgba.shape[2] == 4:
        out[rgba[:, :, 3] == 0] = 0
    return out

def best_pal(rgba, pals=range(4)):
    errs = []
    for p in pals:
        ch = np.stack([nes(BACK)] + [nes(c) for c in PALS[p]])
        px = rgba[:, :, :3].reshape(-1, 3)
        m = (rgba[:, :, 3].reshape(-1) > 0) if rgba.shape[2] == 4 else np.ones(len(px), bool)
        errs.append(((px[m][:, None, :] - ch[None]) ** 2).sum(2).min(1).sum())
    return list(pals)[int(np.argmin(errs))]

# the sky, by screen row (16 px): (tileset backdrop pixel row, palette, period px) or None
# for plain sky. Clouds high, the gradient, the far forest, then the pines down to the
# ground (rows 13-14 are usually ground).
# (pixel row, palette, period, colour index for the strip's transparent pixels)
BACKDROP = {0: (32, 0, 64, 0), 1: (48, 0, 64, 0),
            5: (96, 0, 32, 0), 6: (112, 0, 32, 0)}

def backdrop_tiles():
    """the distinct 8x8 patterns of the sky bands and the ground scenery"""
    out = set()
    for b in backdrop_bands():
        if b:
            img = b[1]
            out.update(img[y:y + 8, x:x + 8].tobytes() for y in (0, 8) for x in range(0, img.shape[1], 8))
    img, _ = backdrop_ground()
    out.update(img[y:y + 8, x:x + 8].tobytes() for y in range(0, 64, 8) for x in range(0, 256, 8))
    return out

def seamless_start(strip, period):
    """x where the strip's columns at x and x + period are most alike (least visible seam)"""
    best = None
    for x in range(0, strip.shape[1] - period, 8):
        a, b = strip[:, x], strip[:, x + period]
        e = int((np.abs(a - b).sum(1) > 0).sum())
        if best is None or e < best[0]:
            best = (e, x)
    return best[1]

def backdrop_bands():
    """the sky's repeating strips from the tileset's backdrop art (rows 0-12)"""
    t = np.array(Image.open(KIT).convert("RGBA")).astype(np.int32)
    bands = []
    for row in range(15):
        spec = BACKDROP.get(row)
        if spec is None:
            bands.append(None); continue
        y, pal, period, fill = spec
        strip = t[y:y + 16, :, :]
        x0 = seamless_start(strip, period)
        cell = strip[:, x0:x0 + period]
        img = np.zeros((16, period), np.uint8)
        for k in range(period // 16):
            c = cell[:, k * 16:(k + 1) * 16]
            ti = nes_tile(c, pal)
            ti[c[:, :, 3] == 0] = fill
            img[:, k * 16:(k + 1) * 16] = ti
        bands.append((pal, img))
    return bands

def pine():
    """an NES-style pine, 32x64, colour indices (1 body, 2 highlight, 3 shade); drawn green
    (palette 3) near and teal (palette 1) far with the same tiles"""
    P = np.zeros((64, 32), np.uint8)
    tiers = [(0, 16, 1, 6), (11, 31, 3, 10), (25, 47, 5, 13), (40, 59, 7, 16)]
    for t0, t1, a, b in tiers:
        for y in range(t0, t1):
            hw = a + (b - a) * (y - t0) / (t1 - t0 - 1)
            hw = int(round(hw)) - (1 if (y - t0) % 4 == 3 else 0)
            for x in range(16 - hw, 16 + hw):
                d = x - 15.5
                if y == t1 - 1 or d > hw - 2.5 or (d > hw * 0.5 and (y + x) % 3 == 0):
                    c = 3
                elif d < -hw * 0.45 and (y + (x >> 1)) % 4 < 2:
                    c = 2
                else:
                    c = 1
                if P[y, x] == 0 or c != 3 or y >= t1 - 2:
                    P[y, x] = c
    P[59:64, 14:18] = 3
    return P

def backdrop_ground():
    """the scenery standing on the ground: 4 rows of 16 px (64 px) x 256, colour index + per
    16x16 cell palette. Pines (green near, teal far) on a far teal forest band."""
    img = np.zeros((64, 256), np.uint8)
    pal = np.ones((4, 16), np.uint8)
    for x in range(256):                                 # far forest: a bumpy teal band
        top = 36 + (3, 1, 0, 2, 4, 2, 1, 3)[(x // 4) % 8] - (2 if x % 32 in range(12, 20) else 0)
        img[top:56, x] = 2
        img[top + 8:56, x][((np.arange(top + 8, 56) // 2 + x // 3) % 7) == 0] = 1
        img[56:64, x] = 1
    tree = pine()
    m = tree > 0
    for x, kind in ((0, "G"), (48, "T"), (96, "G"), (128, "G"), (176, "T"), (224, "G")):
        reg = img[:, x:x + 32]
        if kind == "G":                                  # a near pine's cells take its palette
            reg[(~m) & (reg > 0)] = 3                    # (forest behind it -> shade)
            pal[:, x // 16:x // 16 + 2] = 3
        reg[m] = tree[m]
    return img, pal

SKYCOL = [(56, 192, 252), (255, 255, 255), (252, 248, 252), (0, 104, 0), (0, 184, 0), (0, 88, 0), (0, 120, 0)]

def outdoor(m, cy, cx):
    """air cell outdoors (sky, trees) rather than in a cave: by its original pixels"""
    b = m[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16].reshape(-1, 3)
    hit = np.zeros(len(b), bool)
    for c in SKYCOL:
        hit |= (np.abs(b - np.array(c)).sum(1) <= 12)
    return hit.mean() >= 0.1

def outdoor_mask(m, cls, col):
    """air cells under open sky: in each column, from the top down, outdoors once a sky-coloured
    air cell is met, until ground (or the map's void) closes it"""
    h, w = col.shape
    out = np.zeros((h, w), bool)
    for x in range(w):
        state = False
        for y in range(h):
            if col[y, x] == "x" or col[y, x] in "#^":
                state = False
            elif col[y, x] == ".":
                b = m[y * 16:y * 16 + 16, x * 16:x * 16 + 16].reshape(-1, 3)
                if cls[y, x] == "sky" and (np.abs(b - np.array(SKYCOL[0])).sum(1) <= 12).mean() >= 0.1:
                    state = True
                out[y, x] = state
        for y in range(h - 2, -1, -1):                  # clouds above the open sky
            if out[y + 1, x] and not out[y, x] and col[y, x] == "." and cls[y, x] == "sky" and outdoor(m, y, x):
                out[y, x] = True
    for _ in range(4):                                  # dark tree trunks between sky cells
        add = []
        for y in range(h):
            for x in range(1, w - 1):
                if not out[y, x] and col[y, x] == "." and cls[y, x] in ("cave", "cavebg", "sky") and (
                        out[y, x - 1] and out[y, x + 1] or
                        (out[y, x - 1] or out[y, x + 1]) and (out[y - 1, x] or out[y + 1, x] if 0 < y < h - 1 else False)):
                    add.append((y, x))
        for y, x in add:
            out[y, x] = True; col[y, x] = "."; cls[y, x] = "sky"
    return out

def render_nes(m, kit, tile, cls, col, x0, y0, w, h, bands, sky_top):
    out = np.zeros((h, w, 3), np.uint8)
    cache = {}
    if not hasattr(render_nes, "od"):
        render_nes.od = outdoor_mask(m, cls, col)
        render_nes.ground = backdrop_ground()
    od = render_nes.od
    for cy in range(y0 // 16, (y0 + h) // 16):
        for cx in range(x0 // 16, (x0 + w) // 16):
            k, c, cc = tile[cy, cx], cls[cy, cx], col[cy, cx]
            Y, X = cy * 16 - y0, cx * 16 - x0
            if cc == "x":
                out[Y:Y + 16, X:X + 16] = VOID; continue
            if cc == "." and od[cy, cx]:                # (plants outdoors dropped: palettes)
                c, k = "sky", None
            elif cc == "." and c == "sky":
                c, k = "cavebg", None                    # waterfalls, cave openings: cave
            if k is not None and c in ("solid", "grass", "ladder", "spike", "decor", "cave"):
                if k not in cache:
                    pal = cell_pal(c)
                    cache[k] = (pal, nes_tile(kit[k], pal))
                pal, ti = cache[k]
                cols = [NES[BACK]] + [NES[v] for v in PALS[pal]]
                blk = np.array(cols, np.uint8)[ti]
                H_, W_ = od.shape
                near = any(od[yy, xx] for yy, xx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1))
                           if 0 <= yy < H_ and 0 <= xx < W_)
                if c == "decor" or near:             # gaps show the sky (or, in caves, black)
                    blk[ti == 0] = NES[BACK]
                else:
                    blk[ti == 0] = NES[0x0F]
                out[Y:Y + 16, X:X + 16] = blk
            elif cc == "#" or c == "cavebg" or c == "cave":
                out[Y:Y + 16, X:X + 16] = NES[0x0F]   # black inside ground / cave air
            else:
                g = cy
                while g < col.shape[0] and col[g, cx] == "." and od[g, cx]:
                    g += 1
                rel = 3 - (g - 1 - cy)                    # scenery row (3 = just above ground)
                gimg, gpal = render_nes.ground
                if 0 <= rel <= 3 and g < col.shape[0] and col[g, cx] in "#^":
                    p = gpal[rel, cx % 16]
                    cols = np.array([NES[BACK]] + [NES[v] for v in PALS[p]], np.uint8)
                    out[Y:Y + 16, X:X + 16] = cols[gimg[rel * 16:rel * 16 + 16, (cx % 16) * 16:(cx % 16) * 16 + 16]]
                    continue
                row = (cy * 16 - sky_top) // 16 % 15
                if row > 6: row = 3
                b = bands[row]
                if b is None:
                    out[Y:Y + 16, X:X + 16] = NES[BACK]
                else:
                    pal, img = b
                    cols = np.array([NES[BACK]] + [NES[v] for v in PALS[pal]], np.uint8)
                    per = img.shape[1]
                    out[Y:Y + 16, X:X + 16] = cols[img[:, (cx * 16) % per:(cx * 16) % per + 16]]
    return Image.fromarray(out)

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "preview":
        m = load_map(); kit = load_kit(); tile, cls = classify(m, kit); col = collision(cls)
        tile, cls, used = curate(tile, cls, kit); print("tiles kept:", used, "backdrop", len(backdrop_tiles()))
        bands = backdrop_bands()
        regs = [int(v) for v in sys.argv[3:]]
        rows = []
        for i in range(0, len(regs), 4):
            x, y, w, h = regs[i:i + 4]
            rows.append((Image.fromarray(m[y:y + h, x:x + w].astype(np.uint8)), render_nes(m, kit, tile, cls, col, x, y, w, h, bands, y)))
        S = 2
        Wd = max(r[0].width for r in rows) * S
        canvas = Image.new("RGB", (Wd, sum(r[0].height * S * 2 + 12 for r in rows)), (40, 40, 40))
        yy = 0
        for a, b in rows:
            for im in (a, b):
                canvas.paste(im.resize((im.width * S, im.height * S), Image.NEAREST), (0, yy)); yy += im.height * S + 4
        canvas.save(sys.argv[2]); print("wrote", sys.argv[2]); sys.exit(0)

    m = load_map(); kit = load_kit()
    tile, cls = classify(m, kit)
    import collections
    print(collections.Counter(cls.ravel()))
