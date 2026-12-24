"""The data centre stage (design: docs/DATACENTER_STAGE.md): sprites, 16 x 16 blocks, the map. Everything is drawn here.

    python3 -I tools/datacenter_art.py map OUT.png      the whole stage with its enemies
    python3 -I tools/datacenter_art.py sprites OUT.png  all sprites, enlarged
    python3 -I tools/datacenter_art.py check            every room can be crossed (jump 3 up, 3 across; slide; ladders)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from nes_palette import MESEN
RGB = np.array(MESEN, 'u1')

# ---- sprites: 1-3 = colours of the palette, 0 = clear. Two palettes are free for enemies; the boss changes one of them per agent
PAL = {'clawd': (0x26, 0x16, 0x0F), 'codex': (0x21, 0x0F, 0x30), 'star': (0x11, 0x16, 0x1A), 'star2': (0x27, 0x16, 0x1A), 'bots': (0x10, 0x0F, 0x2A), 'guard': (0x27, 0x0F, 0x30)}
def art(text, key='.o+#'): return np.array([[key.index(c) for c in r] for r in text.split()], 'u1')

EYES = {'open': ['##', '##', '##', '##'], 'shut': ['..', '..', '##', '..'], 'mad': ['#...', '###.', '.###', '..##']}
def clawd(eyes='open', pose='stand', look=0):
    """24 x 16, Mega Man's width"""
    out = np.zeros((16, 24), 'u1'); top, bottom = {'stand': (0, 12), 'low': (4, 14), 'jump': (0, 11)}[pose]; wide = 1 if pose == 'low' else 0
    out[top:bottom, 3 - wide:21 + wide] = 1; out[bottom - 1, 3 - wide:21 + wide] = 2
    a = top + {'stand': 5, 'low': 5, 'jump': 1}[pose]; out[a:a + 3, 0:3] = out[a:a + 3, 21:24] = 1
    for x in {'stand': (4, 8, 14, 18), 'low': (3, 8, 14, 19), 'jump': (5, 9, 13, 17)}[pose]: out[bottom:min(16, bottom + (3 if pose != 'low' else 2)), x:x + 2] = 1
    e = [r.ljust(4, '.') for r in EYES[eyes]]; y = top + 3
    for j, r in enumerate(e):
        for i, c in enumerate(r):
            if c == '#': out[y + j, 6 + look + i] = out[y + j, 17 + look - i] = 3
    return out

CODEX = """
.......ooooo.ooo........
.....ooooooooooooo......
...oooooooooooooooo.....
..oooooooooooooooooooo..
.oooo++++++++++++++oooo.
.ooo++++++++++++++++ooo.
.ooo++++++++++++++++ooo.
.ooo++++++++++++++++ooo.
.ooo++++++++++++++++ooo.
.ooo++++++++++++++++ooo.
..oo++++++++++++++++oo..
..oooo++++++++++++oooo..
....oooooooooooooooo....
.......oooooooooo.......
.....o.oooooooooo.o.....
....oo.o#oooooooo.oo....
....oo.oo#o##oooo.oo....
.......o#oooooooo.......
.......oooooooooo.......
.......ooo....ooo.......
.......ooo....ooo.......
"""
FACES = {'open': ['##........', '.##.......', '..##......', '.##...####', '##........'], 'mad': ['##......##', '.###..###.', '..##..##..', '..........', '...####...'],
         'happy': ['.##....##.', '#..#..#..#', '#..#..#..#'], 'hurt': ['##......##', '.##....##.', '..##..##..', '.##....##.', '##......##']}
def codex(face='open', pose='stand', look=0):
    """24 x 24"""
    a = art(CODEX); out = np.zeros((24, 24), 'u1')
    if pose == 'low': a = np.delete(a, [13, 18, 19], 0)
    if pose == 'jump': a = np.delete(a, [20], 0); a[8:14, 0:3] = np.where(a[8:14, 0:3] == 0, 0, a[8:14, 0:3]); a[14:17, 4:6] = a[14:17, 18:20] = 0; a[12:15, 2:5] = a[12:15, 19:22] = 1
    for j, r in enumerate(FACES[face]):
        for i, c in enumerate(r):
            if c == '#': a[5 + j, 7 + look + i] = 3
    out[24 - len(a):] = a; return out

def star(turn, mood=None):
    """24 x 24, turn 0-3 of a quarter. Colours: 1 blue 2 red 3 green, 4 = colour 1 of the second palette (yellow); a mood uses 1 and 3"""
    out = np.zeros((24, 24), 'u1'); a = np.pi / 2 * turn / 4
    for y in range(24):
        for x in range(24):
            u, v = (x - 11.5) / 11.5, (y - 11.5) / 11.5; p, q = u * np.cos(a) + v * np.sin(a), v * np.cos(a) - u * np.sin(a)
            r = abs(p) ** .62 + abs(q) ** .62
            if r > 1.03: continue
            if mood: out[y, x] = 3 if r < .72 else 1; continue
            d = np.hypot(u - .45, v) - .62; odd = (x + y) % 2
            out[y, x] = 1 if d < -.12 or d < .12 and odd else min((np.hypot(u - i, v - j), c) for c, i, j in ((2, 0, -.95), (4, -.95, 0), (3, 0, .95)))[1]
    return out

RUNNER = [art("""
.......oo.......
.......oo.......
....oooooooo....
...oooooooooo...
..oo++++++++oo..
..oo+#+++#++oo..
..oo+#+++#++oo..
..oo++++++++oo..
...oooooooooo...
....oooooooo....
....oo....oo....
...ooo....ooo...
"""), art("""
.......oo.......
.......oo.......
....oooooooo....
...oooooooooo...
..oo++++++++oo..
..oo+#+++#++oo..
..oo+#+++#++oo..
..oo++++++++oo..
...oooooooooo...
....oooooooo....
......ooo.oo....
......ooo.......
""")]
CRAWLER = art("""
.oo..oo..oo..oo.
.o...o....o...o.
.oo..oo..oo..oo.
..oooooooooooo..
.oooooooooooooo.
.oo++++++++++oo.
.oo+##++++##+oo.
.oo++++++++++oo.
..oooooooooooo..
....oooooooo....
""")
SCOUT = [art("""
.oooooo..oooooo.
.......++.......
.......oo.......
....oooooooo....
...oooooooooo...
..ooo++++++ooo..
..oo++####++oo..
..oo++####++oo..
..oo++####++oo..
..ooo++++++ooo..
...oooooooooo...
....oooooooo....
......o..o......
......+..+......
"""), art("""
....ooo..ooo....
.......++.......
.......oo.......
....oooooooo....
...oooooooooo...
..ooo++++++ooo..
..oo++####++oo..
..oo++####++oo..
..oo++####++oo..
..ooo++++++ooo..
...oooooooooo...
....oooooooo....
......o..o......
......+..+......
""")]
REVIEWER = art("""
...........oo...........
........oooooooo........
.......oooooooooo.......
......oo++++++++oo......
......oo+#++#+++oo......
......oo++++++++oo......
......oooooooooooo......
##########.ooooooo......
#++++++++#.ooooooo......
#+#++++#+#oooooooo......
#++#++#++#oooooooo......
#+++##+++#oooooooo......
#+++##+++#.ooooooo......
#++#++#++#.ooooooo......
#+#++++#+#.oooooo.......
#++++++++#..oo..oo......
##########..oo..oo......
...........ooo..ooo.....
""")
FORK = art("""
oooooooooooooooo
o++++++++++++++o
o+oooooooooooo+o
o+o++++++++++o+o
o+o+#+#+++##+o+o
o+o++++++++++o+o
o+oooooooooooo+o
o++++++++++++++o
o+++o++++++o+++o
o++o+++oo+++o++o
o+o+++o++o+++o+o
o+o++o++++o++o+o
o+o++++++++++o+o
o+++++#++#+++++o
o+++++#++#+++++o
o++++++++++++++o
o+++++####+++++o
o++++++++++++++o
o+oooooooooooo+o
o+o++++++++++o+o
o+o+#+#+++##+o+o
o+o++++++++++o+o
o+oooooooooooo+o
o+o++++++++++o+o
o+o+##+++#+#+o+o
o+o++++++++++o+o
o+oooooooooooo+o
o++++++++++++++o
oooooooooooooooo
""")
SHARD = art("...o... ...o... ..ooo.. ooo#ooo ..ooo.. ...o... ...o...")
CARET = art("ooo..... .ooo.... ..ooo... ...ooo.. ..ooo... .ooo.... ooo.....")

# ---- 16 x 16 blocks; colours 0-3 of BG palettes: 0 steel, 1 racks (blue, green lights), 2 the far wall, 3 power (sparks, cache blocks)
BG = [(0x0F, 0x00, 0x10, 0x30), (0x0F, 0x01, 0x11, 0x2A), (0x0F, 0x0C, 0x01, 0x1C), (0x0F, 0x07, 0x27, 0x38)]
def rows(*r): return np.array([[int(c) for c in x] for x in r], 'u1')
def blocks():
    B = {}; z = lambda: np.zeros((16, 16), 'u1')
    t = z(); t[0] = 3; t[1:3] = 2; t[3] = 1; t[4:6] = 0; t[1:3, 0] = 3; t[1:3, 15] = 1                          # floor: a raised tile with its vents
    for x in range(2, 14, 3): t[1:3, x] = 0
    t[6:, 7:9] = 1; t[6:, 7] = 2; t[14:, 5:11] = 1; t[8, :7] = 1; t[11, 9:] = 1; t[9, :7] = 0
    B['floor'] = (0, t)
    t = z(); t[:, 7:9] = 1; t[:, 7] = 2; t[2] = 1; t[3, ::2] = 1; t[9] = 1; t[6, 9:] = 1; t[12, :7] = 1; t[13, 1:7:2] = 1; B['under'] = (0, t)
    t = z(); t[:] = 1; t[0] = 2; t[:, 0] = 2; t[15] = 0; t[:, 15] = 0; t[2, 2] = t[2, 13] = t[13, 2] = t[13, 13] = 3; t[5:11, 4:12] = 0; t[6:10:2, 5:11] = 2; B['wall'] = (0, t)
    t = z(); t[0] = 2; t[1] = 1; t[:, 0] = t[:, 15] = 1; t[0:2, 1:15] = 2; t[2] = 1
    for y in (5, 9, 13): t[y - 1:y + 2, 2:14] = 1; t[y, 3:9] = 0; t[y, 10] = 3; t[y, 12] = 2
    B['racktop'] = (1, t)
    t = z(); t[:, 0] = t[:, 15] = 1
    for y, led in ((1, 11), (5, 10), (9, 12), (13, 10)): t[y - 1:y + 2, 2:14] = 1; t[y, 3:9] = 0; t[y, led] = 3; t[y, 23 - led] = 2
    B['rack'] = (1, t)
    t = z(); t[:, 2:4] = t[:, 12:14] = 2; t[:, 3] = t[:, 13] = 1
    for y in (2, 6, 10, 14): t[y, 4:12] = 3; t[y + 1, 4:12] = 1
    B['ladder'] = (0, t)
    t = z(); t[12:] = 1; t[13, ::4] = 2
    for x, h in ((2, 3), (7, 0), (12, 4)):
        for y in range(h, 12): t[y, x + (0, 1, 1, 0)[y % 4]] = 3; t[y, x + (1, 2, 2, 1)[y % 4]] = 2
    B['spark'] = (3, t)
    t = z(); t[0] = t[:, 0] = 3; t[1:15, 1:15] = 2; t[15] = t[:, 15] = 1; t[4:12, 4:12] = 1; t[5:11, 5:11] = 0; t[6:10, 6] = t[6:10, 9] = 3; t[7, 6:10] = 3; B['cache'] = (3, t)
    t = z(); t[:, 0] = t[:, 15] = 1; t[1:15, 2:14] = 1; t[2:14:2, 3:13] = 2; t[2:14:2, 11:13] = 3; B['door'] = (0, t)
    # the far wall: dark racks, a tray of cables, a plain panel
    t = z(); t[:, 0] = t[:, 15] = 1
    for y, led in ((2, 11), (7, 4), (12, 9)): t[y - 1:y + 2, 2:14] = 1; t[y, 3:13] = 0; t[y, led] = 3; t[y, led - 1] = 2
    B['far'] = (2, t)
    t = z(); t[:, 0] = t[:, 15] = 1
    for y, led in ((2, 6), (7, 12), (12, 3)): t[y - 1:y + 2, 2:14] = 1; t[y, 3:13] = 0; t[y, led] = 2
    B['far2'] = (2, t)
    t = z(); t[3] = t[12] = 1; t[4, :] = 2; t[6] = 3; t[8] = 2; t[10, :] = 1; t[3:13, 7] = 1; B['tray'] = (2, t)
    t = z(); t[15] = 1; t[:, 15] = 1; t[7, 7] = 1; B['blank'] = (2, t)
    yy, xx = np.mgrid[:32, :32] - 15.5; r = np.hypot(yy, xx); an = np.arctan2(yy, xx); t = np.zeros((32, 32), 'u1')     # a fan, 2 x 2
    t[(r < 15.5)] = 1; t[(r < 13.5)] = 0; t[(r < 13) & (np.sin(an * 4 + r * .22) > .25)] = 2; t[(r < 13) & (np.sin(an * 4 + r * .22) > .85)] = 3; t[r < 3.5] = 1; t[r < 2] = 3
    for k in range(4): B[f'fan{k}'] = (2, t[k // 2 * 16:k // 2 * 16 + 16, k % 2 * 16:k % 2 * 16 + 16])
    t = z(); t[:, 2:14] = 1; t[:, 4:12] = 0; t[:, 5:7] = 2; t[::4, 5:11] = 3; t[2::4, 8:10] = 3; B['core'] = (2, t)                 # a glass column with light in it
    t = z(); t[:, 3:13] = 1; t[:, 5] = 3; t[:, 6:9] = 2; t[0:2] = 2; t[2] = 0; B['pipe'] = (2, t)
    t = z(); t[2:14, 1:15] = 1; t[3:13, 2:14] = 0; t[4, 3:9] = 3; t[6, 3:12] = 2; t[8, 3:7] = 3; t[10, 3:10] = 2; B['screen'] = (2, t)
    t = z(); t[:2] = 2; t[2] = 1; t[13] = 1; t[14:] = 2; t[3:13, 1::4] = 1; t[7:9] = 1; B['duct'] = (0, t)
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
  ('# 0 2 13 14; ^ 3 15 14 14; R 4 5 10 14; R 8 9 8 14; R 12 13 10 14', 'scout 7 4; run 8 7; scout 14 5'),
  ('# 0 15 13 14; # 3 6 10 10', 'fork 10 12; hp 4 9'),
  ('# 0 1 13 14; ^ 2 13 14 14; B 3 4 11 11; B 6 7 9 9; B 9 10 11 11; B 12 12 10 10; # 14 15 13 14', 'scout 8 3'),
  ('# 0 15 13 14; R 3 5 11 12; W 14 15 0 12; H 12 12 13 14', 'rev 9 12; run 4 10')]),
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
  ('# 0 2 12 14; ^ 3 12 14 14; B 4 5 10 10; R 7 8 9 14; B 10 11 7 7; # 13 15 9 14', 'scout 6 3; scout 11 3'),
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
    if y < 3: return 'blank'
    if y == 3: return 'tray'
    k = x % 16; alt = 'far' if (x + y) % 3 else 'far2'
    if theme == 'bay': return 'screen' if k in (6, 7) and y in (5, 6) else 'blank' if k in (5, 6, 7, 8, 15) else alt
    if theme == 'duct': return f'fan{(y - (5 if y < 7 else 8)) * 2 + (k - 3) % 2}' if k in (3, 4, 11, 12) and y in (5, 6, 8, 9) else 'pipe' if k in (0, 7) else 'blank'
    if theme == 'core': return 'core' if k in (2, 6, 9, 13) else 'blank' if k in (1, 3, 5, 7, 8, 10, 12, 14) else alt
    return 'blank' if k in (3, 7, 11, 15) else alt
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
        if a == 'run': paste(img, RUNNER[0], PAL['bots'], X, Y - 12, True)
        if a == 'crawl': paste(img, CRAWLER, PAL['bots'], X, oy + y * 16)
        if a == 'scout': paste(img, SCOUT[0], PAL['bots'], X, Y - 14)
        if a == 'rev': paste(img, REVIEWER, PAL['guard'], X - 4, Y - 18)
        if a == 'fork': paste(img, FORK, PAL['bots'], X, Y - 29)
        if a in ('hp', 'etank', 'check'):
            c = {'hp': (0x30, 0x16), 'etank': (0x21, 0x30), 'check': (0x2A, 0x0F)}[a]; img[Y - 14:Y - 1, X + 2:X + 14] = RGB[c[0]]; img[Y - 11:Y - 4, X + 5:X + 11] = RGB[c[1]]

if __name__ == '__main__':
    from PIL import Image, ImageDraw
    what = sys.argv[1]
    if what == 'check': sys.exit(check())
    if what == 'sprites':
        S = [(clawd(), 'clawd'), (clawd('open', 'low'), 'clawd'), (clawd('mad', 'jump'), 'clawd'), (codex(), 'codex'), (codex('mad', 'low'), 'codex'), (codex('mad', 'jump'), 'codex'), *[(star(t), 'star') for t in range(4)],
             (star(0, 'mad'), 'star'), *[(r, 'bots') for r in RUNNER], (CRAWLER, 'bots'), (SCOUT[0], 'bots'), (REVIEWER, 'guard'), (FORK, 'bots'), (SHARD, 'star2'), (CARET, 'codex')]
        im = np.zeros((2 * 34, 10 * 28, 3), 'u1'); im[:] = (40, 40, 60)
        for i, (s, p) in enumerate(S): paste(im, s, PAL[p], i % 10 * 28 + 2, i // 10 * 34 + 32 - len(s), second=PAL['star2'])
        Image.fromarray(im).resize((im.shape[1] * 5, im.shape[0] * 5), 0).save(sys.argv[2])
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
