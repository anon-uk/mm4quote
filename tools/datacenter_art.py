"""The data centre stage (design: docs/DATACENTER_STAGE.md): sprites, 16 x 16 blocks, the map. Everything is drawn here.

    python3 -I tools/datacenter_art.py map OUT.png      the whole stage with its enemies
    python3 -I tools/datacenter_art.py check            every room can be crossed (jump 3 up, 3 across; slide; ladders)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from nes_palette import MESEN
import datacenter_sprites as P
RGB = np.array(MESEN, 'u1')

# ---- the two sprite palettes of the stage (pictures: tools/datacenter_sprites.py)
PAL = {'cool': (0x0F, 0x21, 0x30), 'warm': (0x16, 0x27, 0x2A)}
def art(text, key='.o+#'): return np.array([[key.index(c) for c in r] for r in text.split()], 'u1')

# ---- 16 x 16 blocks; colours 0-3 of BG palettes: 0 steel, 1 racks (blue, green lights), 2 the far wall, 3 power (sparks, cache blocks)
BG = [(0x0F, 0x00, 0x10, 0x30), (0x0F, 0x01, 0x11, 0x2A), (0x0F, 0x0C, 0x01, 0x1C), (0x0F, 0x07, 0x27, 0x38)]
FRAMES = 4                                              # pictures of every moving block
MOVES = ['spark', 'tray', 'rack', 'racktop', 'far', 'far2', 'screen', 'core', 'fan0', 'fan1', 'fan2', 'fan3', 'pipe']      # in this order in CHR
PERIOD = {'bay': 8, 'duct': 5, 'core': 6, 'term': 10}                                                                       # frames a picture
def blocks(f=0):
    """name -> (palette, 16 x 16 picture), at picture f of the moving ones"""
    B = {}; z = lambda c=0: np.full((16, 16), c, 'u1')
    t = z(); t[0] = 3; t[1:4] = 2; t[4] = 1; t[1:5, 15] = 1; t[1:4, 0] = 3; t[2, 3:13:3] = t[2, 4:13:3] = 1                     # floor: a raised tile, its shadow, the beam under it
    t[6:9] = 1; t[6] = 2; t[9:, 7:9] = 1; t[9:, 7] = 2; t[9:11, 5:11] = 1; t[12:15, 0:7] = t[12:15, 9:] = 1; t[12, 0:7] = t[12, 9:] = 2; t[15, 7:9] = 1; B['floor'] = (0, t)
    t = z(1); t[0] = 2; t[:, 0] = 2; t[15] = 0; t[:, 15] = 0; t[7:9] = 0; t[9] = 2; t[7:9, 15] = 0; t[3, 3] = t[3, 12] = t[12, 3] = t[12, 12] = 0; t[2, 2] = t[2, 11] = t[11, 2] = t[11, 11] = 2; B['under'] = (0, t)
    t = z(1); t[0] = 3; t[:, 0] = 2; t[15] = 0; t[:, 15] = 0; t[1, 1:15] = 2; t[3:13, 3:13] = 0; t[3, 3:13] = 0; t[12, 4:13] = 2; t[4:13, 12] = 2; t[5:7, 5:11] = t[9:11, 5:11] = 1; t[5, 5:11] = t[9, 5:11] = 2; B['wall'] = (0, t)
    lit = lambda k: (k * 5 + f * (1 + k % 3)) % 4                 # a light's own rhythm
    def rack(top):
        t = z(1); t[:, 0] = 2; t[:, 15] = 0; y0 = 4 if top else 0
        for k, y in enumerate(range(y0, 16, 4)):
            t[y:y + 3, 2:14] = 0; t[y + 1, 3:8] = 1; t[y + 1, 9:13] = 1
            c = lit(k + 2 * top); t[y + 1, 9 + c] = 3; t[y + 1, 9 + (c + 2) % 4] = 2
        if top: t[0] = 3; t[1:3] = 2; t[3] = 1; t[1:3, 15] = 1
        return t
    B['racktop'], B['rack'] = (1, rack(1)), (1, rack(0))
    t = z(); t[:, 2:4] = t[:, 12:14] = 2; t[:, 3] = t[:, 13] = 1; t[:, 2] = t[:, 12] = 3
    for y in (2, 6, 10, 14): t[y, 4:12] = 3; t[y + 1, 4:12] = 2; t[y + 1, 4] = 1
    B['ladder'] = (0, t)
    t = z(); t[12:] = 1; t[12] = 2; t[14, 1::4] = 2                # live contacts: posts with an arc that jumps between them
    for x in (1, 6, 11): t[8:12, x + 1:x + 3] = 2; t[8, x:x + 4] = 3; t[9:12, x + 2] = 1
    zig = [(0, 5, 3, 6, 4, 2, 5, 3), (2, 0, 4, 1, 5, 3, 6, 4), (5, 3, 6, 2, 4, 1, 3, 5), (1, 4, 2, 5, 3, 6, 4, 2)][f]
    for k, x in enumerate((1, 6, 11)):
        for y in range(8):
            v = x + [0, 1, 2, 2, 1, 1, 0, 1][(y + zig[(y + k * 3) % 8]) % 8]
            if y >= (k + f) % 3 * 2: t[y, v:v + 2] = (3, 2)
    B['spark'] = (3, t)
    t = z(); t[0] = t[:, 0] = 3; t[1:15, 1:15] = 2; t[15] = t[:, 15] = 1; t[4:12, 4:12] = 1; t[5:11, 5:11] = 0; t[6:10, 6] = t[6:10, 9] = 3; t[7, 6:10] = 3; B['cache'] = (3, t)
    t = z(1); t[:, 0] = 2; t[:, 15] = 0; t[0] = 3; t[14:] = 0
    for y in (3, 6, 9): t[y, 2:14] = 2; t[y + 1, 2:14] = 0
    t[11:13, 6:10] = 3; B['door'] = (0, t)
    # the far wall: dark racks, a tray of cables with data running in them, large panels
    def far(k0):
        t = z(); t[:, 0] = t[:, 15] = 1
        for k, y in enumerate((2, 7, 12)): t[y - 1:y + 2, 2:14] = 1; t[y, 3:13] = 0; c = 3 + (lit(k + k0) * 2 + k * 3 + k0) % 9; t[y, c] = 3; t[y, 15 - c] = 2 if 15 - c != c else 3
        return t
    B['far'], B['far2'] = (2, far(0)), (2, far(4))
    t = z(); t[1] = 1; t[14] = 1; t[3:5] = 1; t[6:8] = 1; t[9:12] = 1; t[2:14, 7] = 1; t[3] = t[9] = 2                              # pulses: 4 pixels a picture, both ways
    for x in range(6): t[3, (f * 4 + x) % 16] = 3; t[10, (8 - f * 4 + x) % 16] = 3
    t[6, (f * 8 + 3) % 16] = t[6, (f * 8 + 4) % 16] = 3; B['tray'] = (2, t)
    for k in range(4):                                              # a panel of 32 x 32 with rivets
        t = z(); x, y = k % 2, k // 2
        if x: t[:, 15] = 1
        else: t[:, 0] = 0
        if y: t[15] = 1
        t[3 if not y else 11, 3 if not x else 11] = 1; B[f'blank{k}'] = (2, t)
    t = B['blank0'][1].copy(); t[:, 5:7] = 1; t[:, 9] = 1; t[4:6, 4:8] = 2; t[12, 9] = 2; B['cable'] = (2, t)                     # cables hanging from the ceiling
    t = z(); t[2:4, 1:15] = 1; t[4:7, 0:16] = 2; t[5:8, 1:15] = 3; t[8, 2:14] = 1; t[0:2, 3] = t[0:2, 12] = 1; t[11, 3:13:3] = 1; B['lamp'] = (2, t)
    yy, xx = np.mgrid[:32, :32] - 15.5; r = np.hypot(yy, xx); an = np.arctan2(yy, xx) - np.pi / 2 * f / FRAMES; t = np.zeros((32, 32), 'u1')     # a fan, 2 x 2
    t[r < 15.7] = 1; t[(r < 15.2) & (yy < 0) & (xx < 0) & (r > 14)] = 2; t[r < 13.6] = 0; w = np.sin(an * 4 + r * .2); t[(r < 13) & (w > .05)] = 1; t[(r < 12.6) & (w > .45)] = 2; t[(r < 12) & (w > .93)] = 3; t[r < 4] = 1; t[r < 2.6] = 2; t[14:16, 14:16] = 3
    for k in range(4): B[f'fan{k}'] = (2, t[k // 2 * 16:k // 2 * 16 + 16, k % 2 * 16:k % 2 * 16 + 16])
    t = z(); t[:, 1:3] = t[:, 13:15] = 1; t[:, 1] = t[:, 13] = 2; t[:, 3:13] = 0                                                       # a glass column, light rising in it
    for y in range(16):
        q = (y + f * 4) % 16; n = [4, 4, 3, 2, 1, 1, 0, 0][q % 8]
        if n: t[y, 8 - n:8 + n] = 2; t[y, 8 - max(0, n - 1):8 + max(0, n - 1)] = 3
    t[:, 4] = np.where(np.arange(16) % 8 < 6, 1, 0); B['core'] = (2, t)
    t = z(); t[:, 3:13] = 1; t[:, 4] = 2; t[:, 11:13] = 1; t[:, 6:10] = 0; t[0:3, 2:14] = 1; t[0, 2:14] = 2                       # a coolant pipe with a window: bubbles rise
    for k, x in enumerate((6, 8, 7)): y = (3 + k * 5 - f * 4) % 16; t[y, x:x + 2] = 3; t[(y + 1) % 16, x:x + 2] = 2
    t[0:3, 2:14] = 1; t[0, 2:14] = 2; B['pipe'] = (2, t)
    t = z(); t[1:14, 0:16] = 1; t[2:13, 1:15] = 0; t[1, 1:15] = 2                                                                 # a monitor, its text rolls up
    for y in range(5): n = (9, 5, 11, 7, 3, 10, 6, 8)[(y + f * 2) % 8]; t[3 + y * 2, 2:2 + n] = 3 if (y + f * 2) % 4 == 0 else 2
    B['screen'] = (2, t)
    t = z(1); t[0] = 3; t[1] = 2; t[15] = 0; t[14] = 0; t[5:7] = 0; t[7] = 2; t[2:5, 1::8] = 0; t[8:14, 5::8] = 0; t[10:12, 1:4] = 2; t[10:12, 9:12] = 2; B['duct'] = (0, t)
    return B

# ---- the map. A screen is 16 x 15 blocks; "what x0 x1 y0 y1" (inclusive), later ones over earlier ones:
# # floor (its top row is a raised tile), W wall, R rack, D duct (solid), H ladder, ^ sparks (deadly), B cache block (comes and goes), | door
# enemies "name x y" stand on row y: run(ner), crawl(er, hangs under row y), scout, rev(iewer), fork (rack); hp, etank, check(point)
ROOMS = [   # name, how one gets on, screens
 ('1 LOADING BAY', 'up', [
  ('# 0 15 12 14; W 0 0 0 11; R 9 10 11 11; R 12 13 10 11', 'run 14 11'),
  ('# 0 5 12 14; # 8 15 12 14; ^ 6 7 14 14; R 10 12 10 11', 'run 4 11; run 11 9; scout 7 5'),
  ('# 0 15 12 14; R 2 3 10 11; R 5 7 8 11; D 10 15 0 1; W 14 15 2 11; H 12 12 0 11', 'run 9 11; crawl 11 2')]),
 ('2 RISER', 'up', [
  ('W 0 0 0 14; W 15 15 0 14; # 0 15 13 14; H 12 12 13 14; # 5 10 10 10; # 1 4 7 7; # 8 12 5 5; D 3 14 0 0; H 2 2 0 6', 'crawl 7 1; run 9 9; crawl 11 1')]),
 ('3 SERVER HALL', 'down', [
  ('# 0 15 13 14; W 0 0 0 12; H 2 2 13 14; R 7 8 11 12; R 10 12 9 12', 'scout 9 4; run 14 12'),
  ('# 0 2 13 14; ^ 3 15 14 14; R 4 5 10 14; R 8 9 8 14; R 12 13 10 14', 'scout 7 4; run 8 7; cable 14 6'),
  ('# 0 15 13 14; # 3 6 10 10', 'fork 10 12; hp 4 9'),
  ('# 0 1 13 14; ^ 2 13 14 14; B 3 4 11 11; B 6 7 9 9; B 9 10 11 11; B 12 12 10 10; # 14 15 13 14', 'scout 8 3'),
  ('# 0 15 13 14; R 3 5 11 12; W 14 15 0 12; H 12 12 13 14', 'heavy 9 12; run 4 10')]),
 ('4 COLD DROP', 'down', [
  ('W 0 0 0 14; W 15 15 0 14; # 0 15 12 14; H 12 12 0 3; # 6 12 4 4; W 6 8 5 10; H 2 2 12 14', 'crawl 3 1; check 13 11; run 4 11')]),
 ('5 COOLING DUCT', 'down', [
  ('W 0 0 0 11; # 0 15 12 14; D 4 15 0 1; H 2 2 0 11; D 9 15 7 10', 'run 6 11; scout 12 4; hp 13 11'),
  ('# 0 3 12 14; ^ 4 6 14 14; # 7 9 12 14; ^ 10 12 14 14; # 13 15 12 14; D 0 15 0 1; ^ 7 9 5 5; D 7 9 2 4', 'scout 5 6; crawl 14 2'),
  ('# 0 15 12 14; # 4 7 10 14; # 8 11 8 14; # 12 15 6 14', 'fork 13 5; run 9 7'),
  ('# 0 5 6 14; # 6 15 12 14; # 9 11 5 5; W 15 15 0 11; H 13 13 12 14', 'etank 10 4; rev 9 11; crawl 14 1')]),
 ('6 FREE FALL', 'fall', [
  ('W 0 0 0 14; W 15 15 0 14; H 13 13 0 4; # 6 14 5 5; # 1 8 9 9; ^ 1 2 8 8; ^ 12 14 11 11; # 12 14 12 14; # 1 7 13 14', 'run 6 8; crawl 3 1')]),
 ('6B', 'down', [
  ('W 0 0 0 14; W 15 15 0 14; # 9 14 5 5; ^ 13 14 4 4; # 3 7 8 8; ^ 3 3 7 7; # 0 15 12 14; H 3 3 12 14', 'scout 8 9; hp 13 11')]),
 ('7 THE CORE', 'door', [
  ('W 0 0 0 11; # 0 15 12 14; H 3 3 0 11; R 7 8 10 11; R 11 13 8 11', 'rev 10 11; run 12 7'),
  ('# 0 2 12 14; ^ 3 12 14 14; B 4 5 10 10; R 7 8 9 14; B 10 11 7 7; # 13 15 9 14', 'scout 6 3; cable 12 5'),
  ('# 0 2 9 14; # 3 15 12 14; R 8 9 10 11; W 15 15 0 7; | 15 15 8 11', 'fork 6 11; rev 12 11')]),
 ('8 GATE', 'door', [('W 0 0 0 7; W 15 15 0 7; # 0 15 12 14; | 0 0 8 11; | 15 15 8 11; D 1 14 0 1', '')]),
 ('9 TERMINAL', '', [('W 0 0 0 11; W 15 15 0 11; # 0 15 12 14; D 1 14 0 0', 'boss 12 11')])]
def screen(text):
    g = np.full((15, 16), '.')
    for item in text.split(';'):
        c, x0, x1, y0, y1 = item.split(); x0, x1, y0, y1 = map(int, (x0, x1, y0, y1)); g[y0:y1 + 1, x0:x1 + 1] = c
    return g
def actors(text): return [(a.split()[0], int(a.split()[1]), int(a.split()[2])) for a in text.split(';') if a.strip()]
SOLID = set('#WRDB')

def reach(g, start):
    """blocks where Mega Man can stand or hang, from start: walk, slide, jump 3 up and 3 across (a gap), fall, ladder"""
    h, w = g.shape; solid = lambda x, y: not 0 <= x < w or (y >= 0 and y < h and g[y, x] in SOLID); free = lambda x, y: not solid(x, y) and not (0 <= y < h and g[y, x] == '^')
    body = lambda x, y: free(x, y) and free(x, y - 1)
    stands = lambda x, y: y + 1 < h and (solid(x, y + 1) or g[y + 1, x] == 'H' and g[y, x] != 'H')
    seen, todo, exits = set(), [start], set()
    while todo:
        x, y = todo.pop()
        if (x, y) in seen or not 0 <= x < w: continue
        seen.add((x, y)); ladder = 0 <= y < h and g[y, x] == 'H'
        if y >= h - 1 or y <= 0: exits.add((x, y))
        if ladder or y + 1 < h and g[y + 1, x] == 'H':
            for d in (-1, 1):
                if 0 <= y + d < h and (g[y + d, x] == 'H' or d < 0 and body(x, y + d)): todo.append((x, y + d))
        if ladder or not stands(x, y):                                                   # drops off
            k = y
            while k + 1 < h and not stands(x, k) and free(x, k + 1): k += 1
            if stands(x, k): todo.append((x, k))
            elif k == h - 1: exits.add((x, k))
        if stands(x, y) or ladder:
            for d in (-1, 1):
                if free(x + d, y): todo.append((x + d, y))                                  # a step, or a slide where only one is free
                if not body(x, y): continue
                for up in range(0 if ladder else 3, -1, -1):
                    if not all(free(x, y - 1 - k) for k in range(up + 1)): continue
                    for far in range(1, 5 if up < 3 else 4):                                 # 3 blocks of gap = 4 across
                        if not body(x + d * far, y - up): break
                        todo.append((x + d * far, y - up))
    return seen, exits
def check():
    bad = 0; here = None
    for name, way, screens in ROOMS:
        g = np.hstack([screen(s) for s, _ in screens]); h, w = g.shape
        if here is None: start = (3, 11)
        else: x, how = here; start = {'up': (x, 13), 'down': (x, 0), 'fall': (x, 0), 'door': (1, 11)}[how]
        seen, exits = reach(g, start)
        if way == 'door' or not way: ok = (w - (2 if way else 3), 11) in seen; out = None
        else:
            out = [x for x in range(w) if g[0 if way == 'up' else 14, x] == 'H' and (way == 'up' or g[0, x] != 'H') and (x, 0 if way == 'up' else 14) in seen]
            if start[1] == (0 if way == 'up' else 13): out = [x for x in out if x != start[0]]     # not the way he came
            if way == 'fall': out = sorted(x for x, y in exits if y == 14)
            ok = bool(out)
        items = [(a, x + 16 * i, y) for i, (_, t) in enumerate(screens) for a, x, y in actors(t) if a in ('hp', 'etank', 'check')]
        lost = [a for a in items if (a[1], a[2]) not in seen]
        print('ok  ' if ok and not lost else 'FAIL', name, f'{w // 16} screens, start {start}, out {out}', 'not reached: ' + str(lost) if lost else ''); bad += not ok or bool(lost)
        here = (out[-1] % w if out else 1, way)
        if way in ('up', 'down', 'fall') and out: here = (out[-1] % 16, way)
    return bad
def picture(sprite, pal, back=None, flip=False, second=None):
    s = sprite[:, ::-1] if flip else sprite; lut = np.array([(0, 0, 0), *(RGB[c] for c in pal), RGB[second[0]] if second else (0, 0, 0)], 'u1'); out = lut[s]
    return out if back is None else np.where((s > 0)[..., None], out, back)
def paste(img, sprite, pal, x, y, flip=False, second=None):
    h, w = sprite.shape; X, Y = max(0, -x), max(0, -y); W, H = min(w, img.shape[1] - x), min(h, img.shape[0] - y)
    if W > X and H > Y: s = sprite[:, ::-1] if flip else sprite; img[y + Y:y + H, x + X:x + W] = picture(s[Y:H, X:W], pal, img[y + Y:y + H, x + X:x + W], second=second)

NAMES = {'W': 'wall', 'R': 'rack', 'D': 'duct', 'H': 'ladder', '^': 'spark', 'B': 'cache', '|': 'door'}
def behind(theme, x, y):
    """the far wall"""
    k = x % 16; panel = f'blank{y % 2 * 2 + x % 2}'; alt = 'far' if (x + y) % 3 else 'far2'
    if y < 3:
        if theme != 'duct' and y == 2 and k in (6, 13): return 'lamp'
        return 'cable' if k in (2, 10) and y < 3 else panel
    if y == 3: return 'tray'
    if theme == 'bay': return 'screen' if k in (6, 7) and y in (5, 6) else panel if k in (5, 6, 7, 8, 15) else alt
    if theme == 'duct': return f'fan{(y - (5 if y < 7 else 8)) * 2 + (k - 3) % 2}' if k in (3, 4, 11, 12) and y in (5, 6, 8, 9) else 'pipe' if k in (0, 7) else panel
    if theme == 'core': return 'core' if k in (2, 6, 9, 13) else panel if k in (1, 3, 5, 7, 8, 10, 12, 14) else alt
    return panel if k in (3, 7, 11, 15) else alt
THEME = {'1': 'bay', '2': 'hall', '3': 'hall', '4': 'duct', '5': 'duct', '6': 'duct', '7': 'core', '8': 'core', '9': 'core'}
def draw(g, theme='hall'):
    B = blocks(); h, w = g.shape; out = np.zeros((h * 16, w * 16, 3), 'u1')
    for y in range(h):
        for x in range(w):
            c = g[y, x]; above = g[y - 1, x] if y else c
            if c == '#': n = 'floor' if above != '#' else 'under'
            elif c == 'R': n = 'racktop' if above != 'R' else 'rack'
            elif c == '.': n = behind(theme, x, y)
            else: n = NAMES[c]
            pal, t = B[n]; out[y * 16:y * 16 + 16, x * 16:x * 16 + 16] = RGB[np.array(BG[pal])[t]]
    return out
def populate(img, text, ox=0, oy=0):
    for a, x, y in actors(text):
        X, Y = ox + x * 16, oy + y * 16 + 16
        pic = {'run': (P.runner, 0, 16), 'crawl': (P.crawler, 4, None), 'scout': (P.scout, 4, 17), 'rev': (P.reviewer, 5, 28), 'fork': (P.rack, 4, 32), 'heavy': (P.heavy, 8, 32), 'cable': (P.chain, 6, 22)}.get(a)
        if pic: paste(img, pic[0](), (*PAL['cool'], *PAL['warm'], 0x2A, 0x27, 0x16), X - pic[1], oy + y * 16 if pic[2] is None else Y - pic[2])
        if a in ('hp', 'etank', 'check'):
            c = {'hp': (0x30, 0x16), 'etank': (0x21, 0x30), 'check': (0x2A, 0x0F)}[a]; img[Y - 14:Y - 1, X + 2:X + 14] = RGB[c[0]]; img[Y - 11:Y - 4, X + 5:X + 11] = RGB[c[1]]

if __name__ == '__main__':
    from PIL import Image, ImageDraw
    what = sys.argv[1]
    if what == 'check': sys.exit(check())
    if what == 'map':
        lines, used = [[]], 0
        for r in ROOMS:
            if used + len(r[2]) > 5: lines.append([]); used = 0
            lines[-1].append(r); used += len(r[2])
        im = Image.new('RGB', (5 * 264, len(lines) * 258), (30, 30, 40)); d = ImageDraw.Draw(im); end = {'up': 'ladder up', 'down': 'ladder down', 'fall': 'drop', 'door': 'door', '': 'boss'}
        for j, line in enumerate(lines):
            X = 4
            for name, way, screens in line:
                a = draw(np.hstack([screen(s) for s, _ in screens]), THEME[name[0]])
                for i, (_, t) in enumerate(screens): populate(a, t, i * 256)
                im.paste(Image.fromarray(a), (X, j * 258 + 16)); d.text((X + 2, j * 258 + 2), f'{name}  ({end[way]})', fill=(255, 255, 255)); X += a.shape[1] + 8
        im.save(sys.argv[2])
