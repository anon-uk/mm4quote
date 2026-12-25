"""The data centre stage (design: docs/DATACENTER_STAGE.md): sprites, 16 x 16 blocks, the map. Everything is drawn here.

    python3 -I tools/datacenter_art.py map OUT.png      the whole stage with its enemies
    python3 -I tools/datacenter_art.py check            every room can be crossed (jump 3 up, 3 across; slide; ladders)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from nes_palette import MESEN
RGB = np.array(MESEN, 'u1')

# ---- the two sprite palettes of the stage (pictures: tools/datacenter_sprites.py)
PAL = {'cool': (0x0F, 0x21, 0x30), 'warm': (0x16, 0x27, 0x2A)}
def art(text, key='.o+#'): return np.array([[key.index(c) for c in r] for r in text.split()], 'u1')

# ---- 16 x 16 blocks: tools/datacenter_blocks.py. The palettes of the four places: 0 steel, 1 what one climbs on, 2 the far wall, 3 power
from datacenter_blocks import blocks, MOVES, PERIOD, FRAMES
AREAS = {'bay':  [(0x0F, 0x00, 0x10, 0x30), (0x0F, 0x06, 0x16, 0x26), (0x0F, 0x0C, 0x01, 0x37), (0x0F, 0x07, 0x27, 0x38)],
         'hall': [(0x0F, 0x00, 0x10, 0x30), (0x0F, 0x01, 0x11, 0x2A), (0x0F, 0x0C, 0x1C, 0x2B), (0x0F, 0x07, 0x27, 0x38)],
         'duct': [(0x0F, 0x00, 0x10, 0x31), (0x0F, 0x08, 0x18, 0x38), (0x0F, 0x0C, 0x1B, 0x3B), (0x0F, 0x07, 0x27, 0x38)],
         'core': [(0x0F, 0x03, 0x13, 0x33), (0x0F, 0x01, 0x11, 0x2C), (0x0F, 0x04, 0x03, 0x2C), (0x0F, 0x07, 0x27, 0x38)],
         'term': [(0x0F, 0x00, 0x10, 0x30), (0x0F, 0x16, 0x27, 0x38), (0x0F, 0x0C, 0x1C, 0x31), (0x0F, 0x10, 0x2A, 0x30)]}

# ---- the map. A screen is 16 x 15 blocks; "what x0 x1 y0 y1" (inclusive), later ones over earlier ones:
# # floor, W wall, R container / rack / tank, D duct (solid), H ladder, ^ live contacts (deadly), B cache block (comes and goes), V vent (blows upwards), | door
# enemies "name x y" stand on row y: bug, dolly; in the air: orch(estrator), capt(cha), cursor, bal (the twins); hp, etank, check(point)
ROOMS = [   # name, how one gets on, screens
 ('1 LOADING BAY', 'up', [
  ('# 0 15 12 14; W 0 0 0 11; R 7 8 10 11; R 11 13 9 11', 'bug 12 8; bug 15 11'),
  ('# 0 2 12 14; ^ 3 12 14 14; R 5 6 11 14; R 9 10 9 14; # 13 15 12 14', 'cursor 8 6; bug 14 11'),
  ('# 0 15 12 14; R 3 5 10 11; D 10 15 0 1; W 14 15 2 11; H 12 12 0 11', 'bug 4 9; dolly 10 11')]),
 ('2 RISER', 'up', [
  ('W 0 0 0 14; W 15 15 0 14; # 0 15 13 14; H 12 12 13 14; # 5 10 10 10; # 1 4 7 7; # 8 12 5 5; D 3 14 0 0; H 2 2 0 6', 'bug 7 9; bug 3 6; cursor 10 8')]),
 ('3 SERVER HALL', 'down', [
  ('# 0 15 13 14; W 0 0 0 12; H 2 2 13 14; R 7 8 11 12; R 10 12 9 12', 'bug 8 10; bug 14 12'),
  ('# 0 2 13 14; ^ 3 15 14 14; R 4 5 10 14; R 8 9 8 14; R 12 13 10 14', 'bug 8 7'),
  ('# 0 15 13 14; # 3 6 10 10; R 13 14 11 12', 'orch 10 8; hp 4 9'),
  ('# 0 1 13 14; ^ 2 13 14 14; B 3 4 11 11; B 6 7 9 9; B 9 10 11 11; B 12 12 10 10; # 14 15 13 14', ''),
  ('# 0 15 13 14; R 3 5 11 12; W 14 15 0 12; H 12 12 13 14', 'orch 9 8')]),
 ('4 COLD DROP', 'down', [
  ('W 0 0 0 14; W 15 15 0 14; # 0 15 12 14; H 12 12 0 3; # 6 12 4 4; W 6 8 5 10; H 2 2 12 14', 'bug 8 3; cursor 11 8; bug 4 11; check 13 11')]),
 ('5 COOLING DUCT', 'down', [
  ('W 0 0 0 11; # 0 15 12 14; D 4 15 0 1; H 2 2 0 11; D 9 15 7 10', 'dolly 12 6; hp 13 11'),
  ('# 0 3 12 14; ^ 4 6 14 14; # 7 9 12 14; ^ 10 12 14 14; # 13 15 12 14; D 0 15 0 1; ^ 7 9 5 5; D 7 9 2 4', 'cursor 11 8'),
  ('# 0 15 12 14; V 5 6 12 12; # 8 15 6 14', 'bug 11 5; cursor 3 7'),
  ('# 0 4 6 14; # 5 15 12 14; V 9 10 12 12; # 11 14 6 6; W 15 15 0 11; H 13 13 12 14', 'etank 13 5; dolly 7 11')]),
 ('6 FREE FALL', 'fall', [
  ('W 0 0 0 14; W 15 15 0 14; H 13 13 0 4; # 6 14 5 5; # 1 8 9 9; ^ 1 2 8 8; ^ 12 14 11 11; # 12 14 12 14; # 1 9 13 14', 'bug 6 8; cursor 8 11')]),
 ('6B', 'down', [        # the twin Orchestrators' (mini-boss): their lock lies on the hatch
  ('W 0 0 0 14; W 15 15 0 14; # 0 15 12 14; H 3 3 12 14', 'bal 7 6')]),
 ('7 THE CORE', 'door', [
  ('W 0 0 0 11; # 0 15 12 14; H 3 3 0 11; R 7 8 10 11; R 11 13 8 11', 'capt 9 5; bug 12 7'),
  ('# 0 2 12 14; ^ 3 12 14 14; B 4 5 10 10; R 7 8 9 14; B 10 11 7 7; # 13 15 9 14', 'cursor 8 5; bug 14 8'),
  ('# 0 2 9 14; # 3 15 12 14; R 8 9 10 11; W 15 15 0 7; | 15 15 8 11', 'capt 6 6; bug 12 11')]),
 ('8 GATE', 'door', [('W 0 0 0 7; W 15 15 0 7; # 0 15 12 14; | 0 0 8 11; | 15 15 8 11; D 1 14 0 1', '')]),
 ('9 TERMINAL', '', [('W 0 0 0 11; W 15 15 0 11; # 0 15 12 14; D 1 14 0 0', 'boss 12 11')])]
def screen(text):
    g = np.full((15, 16), '.')
    for item in text.split(';'):
        c, x0, x1, y0, y1 = item.split(); x0, x1, y0, y1 = map(int, (x0, x1, y0, y1)); g[y0:y1 + 1, x0:x1 + 1] = c
    return g
def actors(text): return [(a.split()[0], int(a.split()[1]), int(a.split()[2])) for a in text.split(';') if a.strip()]
SOLID = set('#WRDBV')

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
        if stands(x, y) and y + 1 < h and g[y + 1, x] == 'V':                              # the air lifts him 6 blocks, he steers to either side
            for up in range(1, AIR + 1):
                if not free(x, y - 1 - up): break
                for d in (-1, 1):
                    for far in range(1, 4):
                        if not body(x + d * far, y - up): break
                        todo.append((x + d * far, y - up))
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

def behind(theme, x, y):
    """the far wall; everything repeats after 8 or 16 blocks and lies on a grid of 2 x 2: the ROM holds 256 pieces of that size"""
    # a room is 16 wide: its middle lies between 7 and 8, the big things stand there or halfway to the walls
    k, q = (x + 1) % 8, y % 2 * 2 + (x + 1) % 2
    if theme == 'bay':
        if y < 2: return f'bay.truss{q}'
        if y == 2: return 'bay.sill'
        if y > 11: return 'blank'                         # a pit
        if y == 9: return 'bay.low0'
        if y > 9: return 'bay.low1'
        if x % 4 == 0: return 'bay.pillar'
        if x % 16 > 12: return 'bay.shut'
        if x in (5, 6, 7) and y in (4, 5): return f'bay.moon{(y - 4) * 3 + x - 5}'
        if y < 6: return ('bay.sky0', 'blank', 'bay.sky1', 'bay.sky2')[(x + y * 3) % 4]
        return f'bay.top{x % 4 - 1}' if y == 6 else f'bay.town{(x + y) % 4 % 3}'
    if theme == 'hall':                                   # k 0, 1 an aisle, then three cabinets
        if y < 2: return f'hall.drop{q}' if k in (4, 5) else 'blank'
        if y == 2: return 'hall.lamp' if k in (2, 3, 6, 7) else 'blank'
        if y == 3: return 'hall.tray'
        if k < 2: return f'hall.aisle{min(y - 4, 7) * 2 + k}'
        return f'hall.cap{"LR"[k % 2]}' if y == 4 else f'hall.cab{"LR"[k % 2]}{(k // 2 % 2 * 2 + y) % 4}'
    if theme == 'duct':                                   # k 0, 1 an upright pipe with a gauge, 4, 5 an air duct with a fan
        if y in (3, 10): return f'duct.cross{k}' if k < 2 else 'duct.flange' if k in (3, 6) else 'duct.main'
        if y > 3 and k < 2: return f'duct.gauge{q}' if y in (6, 7) else f'duct.pipe{k}'
        if 3 < y < 10 and k in (4, 5): return f'duct.fan{q}' if y in (6, 7) else f'duct.riser{k - 4}'
        return f'duct.back{q}'
    if y == 2: return 'core.bus'                          # k 0, 1 a glass column, 4, 5 a chip, tracks to it from both sides
    if k < 2 and y > 2: return f'core.cap{"LR"[k]}' if y == 3 else f'core.col{k}'
    if y in (7, 8): return 'core.trace'
    if k in (4, 5) and y in (4, 5, 10, 11): return f'core.chip{q}'
    return f'core.{"board" if k < 5 else "drawb"}{y % 2 * 2 + k % 2}'
THEME = {'1': 'bay', '2': 'hall', '3': 'hall', '4': 'duct', '5': 'duct', '6': 'duct', '7': 'core', '8': 'core', '9': 'core'}
CLIMB = {'bay': 'box', 'hall': 'rack', 'duct': 'tank', 'core': 'rack'}
AIR = 6                                                 # blocks the air over a vent reaches
def scenery(g, theme, x, y):
    """behind(), but a fan, a gauge or a chip that something stands in front of is left out: no halves"""
    n = behind(theme, x, y)
    if any(y + k < g.shape[0] and g[y + k, x] == "V" and all(g[y + i, x] == "." for i in range(k)) for k in range(1, AIR + 1)) and "main" not in n and "flange" not in n: return "duct.air"
    at = lambda y, x: 0 <= y < g.shape[0] and 0 <= x < g.shape[1] and g[y, x] == '.'
    if n[:-1] in ('duct.fan', 'duct.gauge', 'core.chip'):
        i = int(n[-1]); y0, x0 = y - i // 2, x - i % 2
        if not all(at(y0 + a, x0 + b) for a in (0, 1) for b in (0, 1)): return {'duct.fan': f'duct.riser{i % 2}', 'duct.gauge': f'duct.pipe{i % 2}'}.get(n[:-1], f'core.board{y % 2 * 2 + (x + 1) % 2}')
    return n
def block(g, theme, x, y):
    """name of the picture at x, y"""
    c = g[y, x]; top = y and g[y - 1, x] != c
    if c == '.': return scenery(g, theme, x, y)
    if theme == 'duct' and c in '#WD':                    # solid at NW N NE W E SW S SE; past the edge as at the edge; a ladder goes through it, a vent is part of it
        h, w = g.shape; sol = lambda v, u: g[min(max(v, 0), h - 1), min(max(u, 0), w - 1)] in '#WDV' or (v > y and g[min(v, h - 1), min(max(u, 0), w - 1)] == 'H')
        n = [sol(y + v, x + u) for v, u in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))]
        for d, a, b in ((0, 1, 3), (2, 1, 4), (5, 6, 3), (7, 6, 4)): n[d] = n[d] if n[a] and n[b] else 0      # a corner matters only between two solid sides
        return f'duct.mass{y % 2 * 2 + x % 2}{sum(bool(v) << 7 - k for k, v in enumerate(n)):02X}'
    if c == '#': return f'{theme}.floor' if top and g[y - 1, x] != 'V' else 'core.under%d' % (y % 2 * 2 + x % 2) if theme == 'core' else 'hall.under' if theme == 'hall' else f'{theme}.under{y % 2 * 2 + x % 2}'
    if c == 'R': return CLIMB[theme] + ('top' if top else '')
    if c == 'W': return f'{theme}.wall'
    return {'D': 'duct', 'H': 'ladder', '^': f'{"hang" if y and g[y - 1, x] in SOLID and not (y + 1 < g.shape[0] and g[y + 1, x] in SOLID) and y < g.shape[0] - 1 else "spark"}{x % 2}', 'B': scenery(g, theme, x, y), '|': 'door', 'V': 'vent'}[c]
def draw(g, theme='hall'):
    B = blocks(); h, w = g.shape; out = np.zeros((h * 16, w * 16, 3), 'u1')
    for y in range(h):
        for x in range(w): pal, t = B[block(g, theme, x, y) if g[y, x] != 'B' else 'cache']; out[y * 16:y * 16 + 16, x * 16:x * 16 + 16] = RGB[np.array(AREAS[theme][pal])[t]]
    return out
def populate(img, text, ox=0, oy=0):
    import datacenter_foes as F
    pic = {'bug': (F.bug, 8, 0), 'dolly': (F.dolly, 16, 0), 'orch': (F.orchestrator, 8, 0), 'capt': (F.captcha, 8, 0), 'cursor': (lambda: F.cursor('arrow'), 8, 0), 'bal': (F.twin, 8, 8)}
    for a, x, y in actors(text):
        X, Y = ox + x * 16, oy + y * 16 + 16
        if a in pic:
            f, up, dx = pic[a]; ps = f(); X += 8 + dx; Y -= up
            for p in reversed(ps if isinstance(ps, list) else [ps]):
                for j, i in zip(*np.nonzero(p.a >= 0)):
                    v, u = Y + j - p.at[1], X + i - p.at[0]
                    if 0 <= v < img.shape[0] and 0 <= u < img.shape[1]: img[v, u] = F.NES[p.a[j, i]]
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
