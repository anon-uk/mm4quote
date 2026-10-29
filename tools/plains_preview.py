# Preview of Shovel Knight's Plains of Passage on NES limits (Drill Man's stage, user request;
# docs/PLAINS_STAGE.md). From assets/plains/shovel-knight-plains-pc-map.webp:
# * every map colour -> the nearest NES colour (Shovel Knight's are NES colours already)
# * each 16x16 cell -> the best of 4 background palettes (3 colours + the shared sky blue)
# * tiles merged until the whole stage fits 256 background tiles (rare ones -> the nearest
#   common one)
# Writes a preview PNG of map regions at NES resolution, with Quote for scale.
#   python3 -I tools/plains_preview.py out.png [x y w h ...]   (map pixels; defaults: the opening)
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image

MAP = "assets/plains/shovel-knight-plains-pc-map.webp"
VOID = (28, 96, 126)
# NES palette (2C02, as tools/menu2chr.py)
import ast, re
NES = ast.literal_eval(re.search(r"^NES = (\[.*?\])\n", open(os.path.join(os.path.dirname(__file__), "menu2chr.py")).read(), re.S | re.M).group(1))
BACK = 0x21                                    # sky blue, the shared backdrop
PALS = [(0x30, 0x31, 0x1C),                    # sky: white, pale blue, teal (clouds, distant trees)
        (0x0C, 0x1C, 0x0F),                    # forest: dark teal, teal, black
        (0x07, 0x17, 0x0F),                    # dirt / rock: dark brown, ochre, black
        (0x09, 0x2A, 0x0F)]                    # grass: dark green, light green, black
MAX_TILES = 240                                # (some left for MM4's fixed background tiles)

def nes_rgb(i): return np.array(NES[i], dtype=np.int32)

def load():
    return np.array(Image.open(MAP).convert("RGB")).astype(np.int32)

def quantize(m):
    """-> per-pixel palette colour index 0-3, per 16x16 cell palette number"""
    H, W, _ = m.shape
    choices = [np.stack([nes_rgb(BACK)] + [nes_rgb(c) for c in p]) for p in PALS]
    idx = np.zeros((H, W), dtype=np.uint8)
    cellpal = np.zeros((H // 16, W // 16), dtype=np.uint8)
    for cy in range(H // 16):
        for cx in range(W // 16):
            blk = m[cy * 16:(cy + 1) * 16, cx * 16:(cx + 1) * 16].reshape(-1, 3)
            best = None
            for p, ch in enumerate(choices):
                d = ((blk[:, None, :] - ch[None, :, :]) ** 2).sum(2)
                e = d.min(1).sum()
                if best is None or e < best[0]:
                    best = (e, p, d.argmin(1))
            cellpal[cy, cx] = best[1]
            idx[cy * 16:(cy + 1) * 16, cx * 16:(cx + 1) * 16] = best[2].reshape(16, 16)
    return idx, cellpal

def reduce_tiles(idx, keep, limit=MAX_TILES):
    """merge 8x8 patterns until at most `limit` remain (frequent ones kept, rare -> nearest kept)"""
    H, W = idx.shape
    tiles = {}
    pos = []
    for ty in range(H // 8):
        for tx in range(W // 8):
            if not keep[ty // 2, tx // 2]:
                continue
            t = idx[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].tobytes()
            tiles[t] = tiles.get(t, 0) + 1
            pos.append((ty, tx, t))
    order = sorted(tiles, key=lambda t: -tiles[t])
    kept = order[:limit]
    K = np.array([np.frombuffer(t, dtype=np.uint8) for t in kept]).astype(np.int16)
    sub = {}
    for t in order[limit:]:
        v = np.frombuffer(t, dtype=np.uint8).astype(np.int16)
        sub[t] = kept[int((K != v).sum(1).argmin())]
    out = idx.copy()
    for ty, tx, t in pos:
        if t in sub:
            out[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = np.frombuffer(sub[t], dtype=np.uint8).reshape(8, 8)
    return out, len(tiles), len(kept)

def render(idx, cellpal, x, y, w, h):
    img = np.zeros((h, w, 3), dtype=np.uint8)
    for yy in range(h):
        for xx in range(w):
            c = idx[y + yy, x + xx]
            p = cellpal[(y + yy) // 16, (x + xx) // 16]
            img[yy, xx] = NES[BACK] if c == 0 else NES[PALS[p][c - 1]]
    return Image.fromarray(img)

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "build/plains_preview.png"
    regions = [int(v) for v in sys.argv[2:]] or [0, 976, 512, 240, 720, 976, 512, 240]
    m = load()
    H, W, _ = m.shape
    keep = np.array([[not (m[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16] == VOID).all(axis=2).all()
                      for cx in range(W // 16)] for cy in range(H // 16)])
    keep[:8, :30] = False                      # the title / legend box
    idx, cellpal = quantize(m)
    red, n0, n1 = reduce_tiles(idx, keep)
    print(f"tiles: {n0} distinct after palettes -> {n1} kept")
    rows = []
    for i in range(0, len(regions), 4):
        x, y, w, h = regions[i:i + 4]
        a = render(idx, cellpal, x, y, w, h)
        b = render(red, cellpal, x, y, w, h)
        src = Image.fromarray(m[y:y + h, x:x + w].astype(np.uint8))
        rows.append((src, a, b))
    S = 2
    Wd = max(r[0].width for r in rows) * S
    canvas = Image.new("RGB", (Wd, sum(r[0].height * S * 3 + 12 for r in rows)), (40, 40, 40))
    yy = 0
    for r in rows:
        for im in r:
            canvas.paste(im.resize((im.width * S, im.height * S), Image.NEAREST), (0, yy))
            yy += im.height * S + 4
    canvas.save(out)
    print("wrote", out)

if __name__ == "__main__":
    main()
