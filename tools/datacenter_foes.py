"""The data centre's enemies, drawn (stage 4; user, 2026-12-24). All face left; colours are NES colours.
A room has two sprite palettes of its own (ROOMS); Mega Man's second one (black, white, skin) is always there too. cells() turns a picture
into 8 x 8 sprites: each takes the palette that fits it best, two on top of each other only where that is worth it, and never more
than LIMIT on a line: the PPU draws 8, Mega Man takes 3.

    python3 -I tools/datacenter_foes.py OUT.png     every picture as the game shows it, with its sprites a line and the room's tiles
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
from datacenter_art import RGB as NES
sin, cos, pi = math.sin, math.cos, math.pi
K, W, TAN, GRY, RED, ORA, GRN, LIM = 0x0F, 0x30, 0x37, 0x10, 0x16, 0x27, 0x1A, 0x2A
BLU, SKY, PUR, MAG = 0x11, 0x21, 0x13, 0x15
LIMIT = 5
FACE = (K, W, TAN)                                      # sprite palette 1, Mega Man's
# black is in every palette: then a sprite of 8 x 8 can have an outline whatever its colours are
ROOMS = {'bay': ((K, GRY, W), (K, RED, ORA)), 'bugs': ((K, GRY, W), (K, GRN, LIM)), 'hall': ((K, SKY, W), (K, PUR, ORA)), 'twins': ((K, SKY, W), (K, PUR, ORA)),
         'duct': ((K, GRY, W), (K, BLU, SKY)), 'fall': ((K, GRY, W), (K, MAG, W)), 'core': ((K, GRY, W), (K, RED, ORA))}

class Pic:
    """a picture of NES colours (-1 = nothing) with an anchor, the object's place"""
    def __init__(s, w, h, at=None): s.w, s.h = w, h; s.at = at or (w // 2, h // 2); s.a = np.full((h, w), -1, int); s.y, s.x = np.mgrid[:h, :w]
    def ell(s, cx, cy, rx, ry=None): ry = ry or rx; rx += .3; ry += .3; return ((s.x - cx) / rx) ** 2 + ((s.y - cy) / ry) ** 2 <= 1
    def rect(s, x0, y0, x1, y1, r=0):
        m = (s.x >= x0) & (s.x <= x1) & (s.y >= y0) & (s.y <= y1)
        if r:
            for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)): m &= ~(((s.x - cx) * sx + (s.y - cy) * sy) < r)
        return m
    def poly(s, *p): i = Image.new('L', (s.w, s.h)); ImageDraw.Draw(i).polygon([(round(a), round(b)) for a, b in p], fill=1); return np.array(i) > 0
    def seg(s, x0, y0, x1, y1, w=2):
        dx, dy = x1 - x0, y1 - y0; L = dx * dx + dy * dy or 1; t = np.clip(((s.x - x0) * dx + (s.y - y0) * dy) / L, 0, 1)
        return (s.x - x0 - t * dx) ** 2 + (s.y - y0 - t * dy) ** 2 <= (w / 2) ** 2 + .1
    def sh(s, m, dx, dy):
        o = np.zeros_like(m); H, V = m.shape
        o[max(dy, 0):H + min(dy, 0), max(dx, 0):V + min(dx, 0)] = m[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):V + min(-dx, 0)]; return o
    def put(s, m, c, light=None, rim=1, line=True, dark=None, top=None):
        """a part: outline, colour, light from the upper left or (top) from above, for what is the same on both sides"""
        if line: s.a[m | s.sh(m, 1, 0) | s.sh(m, -1, 0) | s.sh(m, 0, 1) | s.sh(m, 0, -1)] = K
        s.a[m] = c
        if dark is not None: s.a[m & ~s.sh(m, -rim, -rim)] = dark
        if light is not None: s.a[m & ~s.sh(m, rim, rim)] = light
        if top is not None: s.a[m & ~s.sh(m, 0, rim)] = top
        return s
    def fill(s, m, c): s.a[m] = c; return s
    def px(s, X, Y, text, **c):
        c = {'k': K, 'w': W, **c}
        for j, r in enumerate(text.split()):
            for i, v in enumerate(r):
                if v != '.' and 0 <= Y + j < s.h and 0 <= X + i < s.w: s.a[int(Y) + j, int(X) + i] = c[v]
        return s
    def add(s, p, x, y):
        x, y = int(round(x)), int(round(y)); x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + p.w, s.w), min(y + p.h, s.h)
        if x0 < x1 and y0 < y1: b = p.a[y0 - y:y1 - y, x0 - x:x1 - x]; t = s.a[y0:y1, x0:x1]; t[b >= 0] = b[b >= 0]
        return s
def eye(p, x, y, r=3, iris=K, angry=False):
    p.put(p.ell(x, y, r), W); p.fill(p.rect(x - r + 1, y - 1, x - r + 2, y + 1), iris)
    if angry: p.fill(p.seg(x - r, y - r + 1, x + r, y - r - 1, 2) & (p.y >= y - r - 1), K)

# ---- walking. Four pictures: a foot is in front, under the body, behind, and then swings to the front in the air; the other one is two pictures away.
# On the floor it moves back as far as the body moves on in that time (ANIMS), so that it doesn't slide
def step(f, far): return ((-far, 0), (0, 0), (far, 0), (0, 1))[f % 4]                # -> x from the middle (all face left), in the air?
def strip(p, x, y): p.at = p.at[0] - x, p.at[1] - y; return p                       # p's upper left corner lies at x, y of the whole
# ---- 1 hall: the Orchestrator, a conductor without legs; hair and gloves white, a tail coat; and those who follow the baton
def orchestrator(arm=0, look='open', bob=0):
    """arm: 0 points at Mega Man, 1 up, 2 hanging"""
    p = Pic(40, 40, (20, 20)); x = 21
    p.put(p.poly((x - 2, 27), (x + 2, 27), (x, 33 + bob * 2)), ORA)
    p.put(p.poly((x - 5, 22), (x + 5, 22), (x + 9, 30), (x + 7, 36), (x + 1, 27), (x - 1, 27), (x - 7, 36), (x - 9, 30)), PUR)
    p.put(p.rect(x - 6, 18, x + 6, 25, 1), PUR); p.fill(p.poly((x - 3, 18), (x + 3, 18), (x, 25)), W); p.px(x - 3, 18, 'o.o.o.o ooooooo o.o.o.o'.replace('o.o.o.o', 'oo...oo'), o=ORA)
    ax, ay, bx, by = {0: (-10, 20, -8, 1), 1: (-9, 8, -4, -7), 2: (-9, 27, -4, 6)}[arm]
    p.put(p.seg(x - 6, 20, x + ax, ay, 4), PUR); p.put(p.seg(x + ax, ay, x + ax + bx, ay + by, 1.4), TAN); p.put(p.ell(x + ax, ay, 2.3), W)
    p.put(p.seg(x + 6, 20, x + 9, 26, 4), PUR); p.put(p.ell(x + 9.5, 27, 2.2), W)
    for dx, dy, r in ((-6, 5, 3), (6, 5, 3.4), (-7, 10, 3), (8, 10, 3.4), (-2.5, 3, 3), (3, 3, 3), (8, 15, 2.4)): p.put(p.ell(x + dx, dy + 1, r), SKY, W)
    p.put(p.ell(x, 9.5, 7, 6.6), SKY, W, 2); p.fill(p.ell(x - 1, 10, 6, 4.2), K)
    e = {'open': 'ww....ww ww....ww ww....ww', 'mad': 'w......w www..www .ww..ww.', 'shut': '........ ww....ww ........'}[look]; p.px(x - 5, 7, e, o=ORA)
    p.px(x - 6, 12, '..ww..ww.. .wwwwwwww. ww..ww..ww'); return p
def subagent(f=0, look='open', arms=False):
    out = []
    for k, c in ((0, W), (2, SKY)):                     # the far foot is darker
        dx, up = step(f + k, 4); p = Pic(8, 5, (11, 14)); p.put(p.rect(2, 1, 5, 2), c); out.append(strip(p, 7 + dx, 19 - 2 * up))
    b = Pic(22, 24, (11, 14 + f % 2)); x, y = 11, 13
    if arms:
        for s in (-1, 1): b.put(b.seg(x + s * 5, y - 2, x + s * 6, y - 9, 2), ORA)
    b.put(b.ell(x, y, 6), ORA)
    b.fill(b.rect(x - 6, y - 2, x + 2, y + 2, 1), K)
    if look == 'x': b.px(x - 6, y - 1, 'w.w..w.w .w....w. w.w..w.w')
    else: b.px(x - 5, y - 1, 'ww..ww ww..ww')
    b.put(b.rect(x + 3, y - 3, x + 5, y + 3, 1), PUR); return [out[0], b, out[1]]

# ---- 2 anywhere: the Bug; shot, it is two small ones
def leg(f):
    p = Pic(8, 5, (0, 0)); dx, up = step(f, 2); p.fill(p.seg(4, 0, 3 + dx, 3 - up, 1.8), GRY); p.fill(p.rect(2 + dx, 3 - up, 4 + dx, 4 - up), W); return p
def legs(f, at, xs, y): out = [leg(f + 2 * (i % 2)) for i in range(len(xs))]; [setattr(p, 'at', (at[0] - x, at[1] - y)) for p, x in zip(out, xs)]; return out
def bug(f=0):
    p = Pic(34, 26, (17, 16)); u = f % 2
    p.put(p.seg(7, 9, 4, 5 + u, 1.4), GRY); p.put(p.ell(4, 4.5 + u, 1.5), LIM)
    p.put(p.ell(8, 12.5, 5, 5), GRY, W); eye(p, 6.5, 12, 2.4)
    s = p.ell(20, 14, 11.5, 11) & (p.y <= 17); p.put(s, GRN, LIM, 2); p.fill(p.seg(17, 3, 21, 17, 1.2) & s, K)
    for x, y, r in ((14, 9, 1.6), (16, 14, 1.2), (23, 7, 1.6), (26, 12, 2), (21, 13, 1)): p.fill(p.ell(x, y, r) & s, K)
    return [*legs(f, p.at, (8, 16, 24), 19), p]
def bugling(f=0):
    p = Pic(18, 14, (9, 8)); p.put(p.ell(4.5, 6, 3), GRY, W); p.fill(p.rect(3, 5, 4, 6), K)
    s = p.ell(10.5, 7, 5.4, 5) & (p.y <= 8); p.put(s, GRN, LIM); p.fill(p.seg(10, 3, 11, 8, 1) & s, K); return [*legs(f, p.at, (4, 10), 11), p]

# ---- 3 bay: Dolly, a hand truck; each hit knocks a crate off, without crates it lies down and races
def crates(p, x, y, n):
    """n boxes of 16 x 12 with their outline, the lowest one's floor at y"""
    for k in range(n): t = y - 12 * (k + 1); p.fill(p.rect(x, t, x + 15, t + 12), K); p.fill(p.rect(x + 1, t + 1, x + 14, t + 11), ORA); p.fill(p.rect(x + 1, t + 9, x + 14, t + 11) | p.rect(x + 1, t + 5, x + 14, t + 5), RED); p.px(x + 5, t + 3, 'kk..kk .kkkk. ..kk.. ..kk.. .kkkk. kk..kk')
def wheel(p, x, y, roll):
    """16 x 16, the same on all four sides"""
    p.fill(p.ell(x + 7.5, y + 7.5, 7), K); p.fill(p.ell(x + 7.5, y + 7.5, 6), GRY); p.fill(p.ell(x + 7.5, y + 7.5, 4), K); p.fill(p.ell(x + 7.5, y + 7.5, 4) & ((abs(p.x - x - 7.5) < 1) | (abs(p.y - y - 7.5) < 1) if not roll else abs(abs(p.x - x - 7.5) - abs(p.y - y - 7.5)) < 1), W)
def dolly(n=3, roll=0, look='open'):
    a = Pic(36, 48, (17, 31)); a.put(a.rect(20, 10, 21, 31) | a.rect(24, 10, 25, 31), RED)
    for y in (15, 23): a.put(a.rect(20, y, 25, y + 1), RED); a.fill(a.rect(20, y, 25, y), ORA)
    a.put(a.ell(23, 7, 7, 5), RED, top=ORA); a.fill(a.rect(17, 5, 25, 9, 1), K); a.px(18, 6, 'ww..ww wk..wk ww..ww' if look == 'open' else 'w....w ww..ww wk..wk'); a.put(a.rect(30, 3, 32, 9, 1), GRY, W)
    b = Pic(36, 48, (17, 31)); b.put(b.rect(3, 43, 15, 44), RED); crates(b, 2, 42, n); c = Pic(36, 48, (17, 31)); wheel(c, 16, 32, roll); return [c, b, a]
def dolly_flat(roll=0):
    p = Pic(42, 24, (20, 7)); p.put(p.seg(5, 1, 8, 7, 2), RED); p.put(p.rect(18, 12, 30, 13), RED, top=ORA); p.put(p.rect(18, 18, 30, 19), RED, top=ORA); p.put(p.rect(21, 12, 22, 19), RED)
    p.put(p.ell(32, 12, 7, 6), RED, top=ORA); p.fill(p.rect(26, 10, 34, 14, 1), K); p.px(27, 11, 'w....w ww..ww wk..wk'); c = Pic(42, 24, (20, 7)); wheel(c, 1, 8, roll); return [c, p]
def loose(f=0):
    p = Pic(16, 16, (8, 8)); crates(p, 0, 13, 1); p.fill(p.rect(0, 13, 15, 13), K)
    if f: p.a = np.rot90(p.a).copy()
    return p

# ---- 4 core: the Captcha: nine squares of 8 x 8, so that a tick is only another tile
TICK = '........ ......kk k....kk. kk..kk.. .kkkk... ..kk.... ........ ........'
def captcha(ticks=0, look='open', lit=False, f=0):
    p = Pic(32, 44, (16, 20)); order = (0, 1, 2, 5, 8, 7, 6, 3)
    p.put(p.rect(1, 1, 30, 32, 1), GRY, top=W); p.fill(p.rect(4, 7, 27, 30), K); p.fill(p.rect(8, 3, 23, 5), RED if lit else K); p.px(10, 4, 'w.w.w.w' if not lit else 'k.k.k.k')
    for i in range(9):
        x, y = 4 + i % 3 * 8, 7 + i // 3 * 8
        if i == 4:
            if look == 'shut': p.fill(p.rect(x + 1, y + 1, x + 7, y + 7), ORA); p.px(x, y, TICK)          # solved: all nine
            else: p.fill(p.ell(x + 3.5, y + 3.5, 3.6, 3), W); p.fill(p.rect(x + 2, y + 3, x + 3, y + 4), K)
        elif i in order[:ticks]: p.fill(p.rect(x + 1, y + 1, x + 7, y + 7), ORA); p.px(x, y, TICK)
        else: p.px(x, y, ('........ .ggggggg .ggggggg .gg...gg .gg...gg .gg...gg .ggggggg .ggggggg', '........ ....g... ...ggg.. ...ggg.. ..ggggg. ..ggggg. .ggggggg .ggggggg')[i % 2], g=GRY)
    for x in (4, 20): p.put(p.rect(x + 1, 34, x + 6, 35), GRY); p.put(p.poly((x + 2, 37), (x + 5, 37), (x + 4 - f % 2, 41)), W)
    return p
def light(f=0):
    """its light, 16 x 24: Mega Man's size, in 6 sprites (there are 64 in all)"""
    out = []
    for k in range(3):
        for j in range(2): p = Pic(8, 8, (8 - j * 8, 12 - k * 8)); p.fill((p.x + p.y + f) % 2 == 0, ORA); p.fill(p.x == (0, 7)[j], ORA); out.append(p)
    return out
def bolt(f=0): p = Pic(8, 8); p.fill(p.ell(3.5, 3.5, 3.7), K); p.fill(p.ell(3.5, 3.5, 2.7), ORA if f else RED); p.fill(p.rect(3, 3, 4, 4), W); return p

# ---- 5 the mini-boss: twin Orchestrators, a third taller than the others, one in purple, one in orange. Head and coat are 24 pixels wide each and
# don't overlap: some 23 sprites, the head's first (what doesn't fit into a frame is left out from the end), as there are two of them, their energy, their subagents and Mega Man
def twin(who=0, arm=0, look='open', bob=0):
    """arm: 0 points at Mega Man, 1 up, 2 up and over to the other side, 3 the baton down in front (it swoops)"""
    x, at = 32, (32, 32); c, h, a = Pic(64, 72, at), Pic(64, 72, at), Pic(64, 72, at); A, B = (ORA, PUR) if who else (PUR, ORA)
    m = c.rect(21, 32, 42, 43, 2) | c.poly((20, 41), (43, 41), (43, 53), (40, 55), (34, 44), (29, 44), (23, 55), (20, 53)); c.fill(m, K); c.fill(m & c.sh(m, 1, 0) & c.sh(m, -1, 0) & c.sh(m, 0, 1) & c.sh(m, 0, -1), A)
    c.fill(c.poly((30, 44), (33, 44), (33, 50 + bob), (32, 52 + bob), (31, 52 + bob), (30, 50 + bob)), B); c.fill(c.rect(22, 33, 26, 34) | c.rect(37, 33, 41, 34), B); c.fill(c.rect(37, 36, 37, 43), K)
    c.fill(c.poly((28, 32), (35, 32), (32, 42), (31, 42)), B); c.fill(c.poly((30, 32), (33, 32), (32, 38), (31, 38)), K)
    ax, ay, bx, by = {0: (14, 36, -10, 1), 1: (15, 21, -4, -10), 2: (16, 17, 7, -10), 3: (15, 44, -8, 8)}[arm]
    b = Pic(64, 72, at); b.put(b.seg(23, 36, ax, ay, 4), A)                                    # the sleeve, and the hand with the baton: a palette each
    a.put(a.seg(ax, ay, ax + bx, ay + by, 1.4), TAN); a.put(a.ell(ax, ay, 2.6), W); f = Pic(64, 72, at); f.put(f.ell(40.5, 45.5, 2.6), W)
    for dx, dy, r in ((-6.4, 13.5, 3.8), (6.6, 13, 4), (-7.2, 20, 3.2), (7.2, 19.5, 3.4), (-2.6, 11.6, 3.6), (2.8, 11.6, 3.6), (6.8, 26, 3.8)): h.put(h.ell(x - .5 + dx, dy, r), SKY, W)
    h.put(h.ell(x - 1, 21, 7.9, 7.4), SKY, W); h.fill(h.ell(x - 1.5, 21.5, 7.2, 5.8), K)
    e = {'open': 'ww....ww ww....ww ww....ww ww....ww', 'mad': 'w......w ww....ww www..www .ww..ww.'}[look]; h.px(x - 6, 17, e)
    h.px(x - 7, 23, '..ww..ww.. .wwwwwwww. wwwwwwwwww ww..ww..ww'); h.a[:, :20] = h.a[:, 44:] = h.a[:8] = -1; return [h, a, f, b, c]
def note(f=0): p = Pic(8, 8); p.px(0, 0, ('...ooooo ...o...o ...o...o ...o...o .ooo.ooo oooooooo ooo.ooo. ........', '..ooooo. ..o...o. ..o...o. ..o...o. ooo.ooo. ooo.ooo. .o...o.. ........')[f], o=ORA); return p
def bar(n):                                             # the purple one's energy: n units (the orange one's are MM4's own tiles)
    p = Pic(8, 8); p.fill(p.rect(0, 0, 7, 7), K)
    for k in range(n): p.fill(p.rect(1, 6 - 2 * k, 6, 6 - 2 * k), PUR)
    return p
def lock(): p = Pic(16, 8, (8, 0)); p.fill(p.rect(0, 0, 15, 7), K); p.fill(p.rect(1, 1, 14, 6), ORA); [p.fill(p.poly((x, 6), (x + 3, 1), (x + 5, 1), (x + 2, 6)), K) for x in (1, 6, 11)]; return p

# ---- 6 anywhere: the Cursor: an arrow with an eye; it aims, points, grabs Mega Man by the head and drags him off. The anchor is 18 above his middle
CURSOR = {
 'arrow': """kk.............. kwk............. kwwk............ kwwwk........... kwwwwk.......... kwwwwwk......... kwwwwwwk........ kkkwwwwwk.......
  kwkkkwwwwk...... kwkkkkkwwwk..... kwkwwkkwwwwk.... kwkwwkkwwwwwk... kwwkkkwwwwwwwk.. kwwwwwwwwwwgggk. kwwwwwwwwgggkkkk kwwwwkwwgkkk....
  kwwwkkwwgk...... kwwk..kwwgk..... kwk...kwwgk..... kk.....kwwgk.... k......kwwgk.... ........kwwgk... ........kggk.... .........kk.....""",
 'hand': """....kk.......... ...kwwk......... ...kwwk......... ...kwwk......... ...kwwkkk....... ...kwwkwwkkk.... ...kwwkwwkwwkk.. ...kwwkwwkwwkwk.
  .kkkwwkwwkwwkwwk kwwkwwwwwwwwwwwk kwwwwwwwwwwwwwwk .kwwwwkwkwkwwwgk ..kwwwkwkwkwwwgk ...kwwkwkwkwwgk. ....kwwwwwwwggk. ....kkkkkkkkkkk.
  ...kmoooooooommk ...kmoooooooommk ...kkkkkkkkkkkkk ....kmoooooommk. ....kmoooooommk. ....kmoooooommk. .....kkkkkkkkk.. ................""",
 'fist': """....kkkkkkkk.... ...kmoooooomk... ...kmoooooomk... ...kmoooooomk... ..kkkkkkkkkkkk.. ..kmoooooooomk.. ..kmoooooooomk.. ..kkkkkkkkkkkk..
  .kwwwwwwwwwwwwk. kwwwwwwwwwwwwggk kwwwwwwwwwwwwggk kwwkwwwkwwwkwwgk kwwkwwwkwwwkwwgk kwwkwwwkwwwkwwgk kwwkwwgkwwgkwwgk kwwkwwgkwwgkwwgk
  kwgkwwgkwwgkwwgk .kk.kkk.kkk.kkk."""}
GLASS = """.kkkkkkk kwwwwwww kggggggg .kkkkkkk ..kw1111 ..kw1122 ..kw2222 ..kwmmmm ..kkwmmm ...kkwmm ....kkwm .....kwm
  .....kwm ....kkwm ...kkwkm ..kkwkkm ..kwkkkm ..kwk33m ..kw3333 ..kwmmmm .kkkkkkk kggggggg kwwwwwww .kkkkkkk"""
def cursor(look, f=0):
    """arrow (f: it blinks); hand: it has locked on; fist, from above: his head is in it; glass: it lost him, or has let him go"""
    if look == 'glass':
        t = GLASS
        for k, c in (('1', 'mkk'), ('2', 'mmk'), ('3', 'kmm')): t = t.replace(k, c[f])
        t = ' '.join(r + r[::-1] for r in t.split())
    else: t = CURSOR[look]
    p = Pic(16, 24, (8, 12)); p.px(0, 0, t, g=GRY, m=MAG, o=W)        # (o: the second colour of the room's own palette)
    if f and look == 'arrow': p.px(1, 7, 'wwwwwww wwwwwww wwwwwww kwwwwkw wkkkkww wwwwwww')
    return p
def lost(f=0):
    """he isn't where it had locked on: it looks this way and that way, a question mark over it"""
    p = Pic(16, 40, (8, 28)); a = cursor('arrow').a; p.a[16:40] = a[:, ::-1] if f else a
    q = Pic(16, 40, (8, 28)); q.px(4, 5, '.kkkkkk. kkoooomk koomkook .kkkkook ..kkoomk ..koomkk ..kkkkk. ..koomk. ..kkkkk.', o=W, m=MAG); return [q, p]
def aim(f=0):
    """four corners round him, closer together when it has got him"""
    p = Pic(40, 40, (20, 20)); d = 15 - 3 * f; x, y = np.where(p.x < 20, 19 - p.x, p.x - 20), np.where(p.y < 20, 19 - p.y, p.y - 20)
    out, near = np.maximum(x, y), np.minimum(x, y) >= d - 7
    p.fill((out == d - 2) & near, MAG); p.fill((out == d - 1) & near, W); return p           # bright outside: the rooms are dark

# ---- the cache block that comes and goes
def cache(): p = Pic(16, 16, (8, 8)); p.fill(p.rect(0, 0, 15, 15), K); p.fill(p.rect(1, 1, 14, 14), W); p.fill(p.rect(2, 2, 14, 14), SKY); p.fill(p.rect(4, 4, 11, 11), K); p.fill(p.rect(6, 6, 9, 9), W); return p

# ---- pictures -> sprites
def dist(a, b): x, y = np.asarray(NES[a], float), np.asarray(NES[b], float); return float((((x - y) / 255) ** 2).sum()) * (1.5 if K in (a, b) else 1)
def turned(t): return min(v.tobytes() for v in (t, t[:, ::-1], t[::-1], t[::-1, ::-1]))
def lines(c): ys = sorted({v[2] for v in c}); return [sum(v[2] <= y < v[2] + 8 for v in c) for y in ys]
def cells(ps, pals, have=None, limit=LIMIT):
    """a picture or a list of parts, front first -> its sprites and the most on a line. have: the tiles there are already"""
    out = []; have = set() if have is None else have; ps = ps if isinstance(ps, list) else [ps]
    for p in ps:
        c = part(p, pals, have, limit, {l: sum(v[2] <= l < v[2] + 8 for v in out) for l in range(-60, 90)}); out += c; have |= {turned(v[0]) for v in c}
    ys = [v[2] for v in out]; return out, max(sum(y <= l < y + 8 for y in ys) for l in range(min(ys), max(ys) + 8))
MEMO = {}
def part(p, pals, have, limit, busy, price=1.6, new=2.2):
    """-> [(8 x 8 of 0-3, palette, y, x)] from the anchor, front first. pals: {number: three colours}"""
    key = p.a.tobytes(), p.a.shape, p.at
    if key in MEMO: return MEMO[key]
    a = p.a; ys, xs = np.nonzero(a >= 0); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; a = np.pad(a[y0:y1, x0:x1], 8, constant_values=-1); H, V = a.shape; used = [c for c in np.unique(a) if c >= 0]; F = {}
    for n, cs in pals.items():
        e, i = np.zeros(a.shape), np.zeros(a.shape, 'u1')
        for c in used: d = [dist(c, k) for k in cs]; j = int(np.argmin(d)); e[a == c] = d[j]; i[a == c] = j + 1
        F[n] = e, i
    top = y0 - 8 - p.at[1]; names = list(pals); best = None; fresh = lambda t: 0 if turned(t) in have else new
    for dy in range(8):
        total, rows = 0, []
        for y in range(dy, H - 7, 8):
            if not (a[y:y + 8] >= 0).any(): continue
            found = None
            for dx in range(8):
                cost, out = 0, []
                for x in range(dx, V - 7, 8):
                    s = slice(y, y + 8), slice(x, x + 8)
                    if not (a[s] >= 0).any(): continue
                    one = [(F[n][0][s].sum() + price + fresh(F[n][1][s]), [(F[n][1][s], n)]) for n in names]
                    for g, n in enumerate(names):
                        for m in names[g + 1:]:
                            first = F[n][0][s] <= F[m][0][s]; q = (F[n][1][s] * first, F[m][1][s] * ~first)
                            if q[0].any() and q[1].any(): one.append((np.minimum(F[n][0][s], F[m][0][s]).sum() + 2.6 * price + fresh(q[0]) + fresh(q[1]), [(q[0], n), (q[1], m)]))
                    one.sort(key=lambda v: v[0]); cost += one[0][0]; out.append((x, one))
                pick = [o[1][0] for o in out]
                while sum(len(v[1]) for v in pick) > limit:                    # too many: the double ones that lose least become single
                    c = [(min(w[0] for w in out[k][1] if len(w[1]) == 1) - v[0], k) for k, v in enumerate(pick) if len(v[1]) > 1]
                    if not c: cost += 1000; break
                    k = min(c)[1]; pick[k] = min((w for w in out[k][1] if len(w[1]) == 1), key=lambda w: w[0]); cost += min(c)[0]
                cost += .7 * sum(max(0, busy[l] + sum(len(v[1]) for v in pick) - limit) for l in range(y + top, y + top + 8))      # lines that parts in front of it use already
                if found is None or cost < found[0] - 1e-6: found = cost, [(t, n, y, o[0]) for o, v in zip(out, pick) for t, n in v[1]]
            total += found[0]; rows += found[1]
        if best is None or total < best[0] - 1e-6: best = total, rows
    ax, ay = p.at[0] - x0 + 8, p.at[1] - y0 + 8; MEMO[key] = [(t.copy(), n, int(y - ay), int(x - ax)) for t, n, y, x in best[1]]; return MEMO[key]
# what is drawn once for all rooms has its tiles in the same places everywhere; its colours are those of the room
SHARED = {'BUG': ('bugs', [bug(k) for k in range(4)]), 'LING': ('bugs', [bugling(k) for k in range(4)]), 'CACHE': ('hall', [cache()]), 'CURSOR': ('fall', [cursor('arrow'), cursor('arrow', 1), cursor('hand'), cursor('fist'), *[cursor('glass', k) for k in range(3)], lost(0), lost(1)]), 'AIM': ('fall', [aim(0), aim(1)]),
          'SUB': ('hall', [*[subagent(k) for k in range(4)], *[subagent(k, 'open', True) for k in range(4)], *[subagent(k, 'x', True) for k in range(4)]])}
# (the duct has the bay's tiles)
WHERE = {'bay': ('BUG', 'LING', 'CURSOR', 'AIM'), 'bugs': ('BUG', 'LING', 'CURSOR', 'AIM'), 'hall': ('BUG', 'LING', 'CACHE', 'SUB'), 'twins': ('SUB',), 'duct': (), 'fall': ('BUG', 'LING', 'CURSOR', 'AIM'), 'core': ('BUG', 'LING', 'CACHE', 'CURSOR', 'AIM')}
PICTURES = {
 'hall': {'ORCH': [orchestrator(0), orchestrator(0, 'open', 1), orchestrator(1, 'mad')]},
 'twins': {**{f'TWIN{w}': [twin(w), twin(w, 0, 'open', 1), twin(w, 1, 'mad'), twin(w, 2, 'mad'), twin(w, 3, 'mad'), twin(w, 0, 'mad')] for w in (0, 1)}, 'BAR': [bar(n) for n in range(5)], 'LOCK': [lock()], 'NOTE': [note(0), note(1)]},
 'bay': {'DOLLY': [dolly(3), dolly(3, 1), dolly(2), dolly(2, 1), dolly(1, 0, 'mad'), dolly(1, 1, 'mad'), dolly_flat(0), dolly_flat(1)], 'CRATE': [loose(0), loose(1)]},
 'bugs': {},
 'fall': {},
 'core': {'CAPT': [captcha(8, 'shut'), *[captcha(k, 'open', True, k // 2 % 2) for k in range(9)]], 'LIGHT': [light(0), light(1)], 'BOLT': [bolt(0), bolt(1)]}}
# animations: name, frames a picture stays + 1, pictures; the Captcha's in a row
ANIMS = {'BUG': [('BUG', 3, [0, 1, 2, 3])], 'LING': [('LING', 1, [0, 1, 2, 3])], 'CACHE': [('CACHE1', 0, [0])], 'CURSOR': [('CURSOR', 5, [0] * 12 + [1]), ('CURSOR_HAND', 0, [2]), ('CURSOR_GRAB', 0, [3]), ('CURSOR_BUSY', 13, [4, 5, 6]), ('CURSOR_LOST', 19, [7, 8])], 'AIM': [('AIM', 7, [0, 1]), ('AIM_LOCKED', 0, [1])],
 'ORCH': [('ORCH', 14, [0, 1]), ('ORCH_UP', 0, [2])], 'SUB': [('SUB', 2, [0, 1, 2, 3]), ('SUB_ARMS', 3, [4, 5, 6, 7]), ('SUB_X', 2, [8, 9, 10, 11])],
 **{f'TWIN{w}': [(f'TWIN{w}', 14, [0, 1]), (f'TWIN{w}_UP', 9, [2, 3]), (f'TWIN{w}_DIVE', 0, [4]), (f'TWIN{w}_MAD', 0, [5])] for w in (0, 1)}, 'NOTE': [('NOTE', 5, [0, 1])], 'LOCK': [('LOCK', 0, [0])], 'BAR': [],
 'DOLLY': [('DOLLY3', 11, [0, 1]), ('DOLLY2', 8, [2, 3]), ('DOLLY1', 6, [4, 5]), ('DOLLY_FLAT', 2, [6, 7])], 'CRATE': [('CRATE', 4, [0, 1])],
 'CAPT': [('CAPT_SHUT', 0, [0]), *[(f'CAPT{k}', 0, [k + 1]) for k in range(9)]], 'LIGHT': [('LIGHT', 2, [0, 1])], 'BOLT': [('BOLT', 3, [0, 1])]}
def pals(room): return {1: FACE, 2: ROOMS[room][0], 3: ROOMS[room][1]}
def convert():
    """-> {name or (room, name): [sprites]}, {room: its 96 tiles}. A sprite is (tile 0-95, attribute, y, x)"""
    parts, rooms = {}, {r: [None] * 96 for r in ROOMS}; spot = 0
    def put(cs, at, tiles):                             # at: turned -> number
        out = []
        for c, _ in cs:
            q = []
            for t, k, y, x in c:
                for f, v in ((0, t), (0x40, t[:, ::-1]), (0x80, t[::-1]), (0xC0, t[::-1, ::-1])):
                    if v.tobytes() in at: q.append((at[v.tobytes()], k | f, y, x)); break
                else:
                    n = next(tiles); at[t.tobytes()] = n[0]
                    for r in n[1]: rooms[r][n[0]] = t
                    q.append((n[0], k, y, x))
            out.append(q)
        return out
    assert ROOMS['hall'] == ROOMS['twins']              # the subagents' colours
    MEMO.clear(); have, at = {}, {}; count = iter(range(96))
    for name, (room, ps) in SHARED.items():
        mine = [r for r in ROOMS if name in WHERE[r]]; key = 'BUG' if name == 'LING' else name                  # (the small bugs have tiles of the big one)
        parts[name] = put([cells(p, pals(room), have.setdefault(key, set())) for p in ps], at.setdefault(key, {}), ((n, mine) for n in count))
    for room, names in PICTURES.items():
        MEMO.clear(); have, at = set(), {}; free = [n for n in range(96) if rooms[room][n] is None]; tiles = ((n, [room]) for n in free)
        for name, ps in names.items(): parts[room, name] = put([cells(p, pals(room), have) for p in ps], at, tiles)
    return parts, rooms
if __name__ == '__main__':
    parts, rooms = convert(); im = Image.new('RGB', (480, 1400), (52, 58, 92)); x, y, h = 2, 2, 0
    for room in ROOMS:
        q = pals(room)
        for name, cs in [(n, parts[n]) for n in WHERE[room]] + [(k[1], v) for k, v in parts.items() if k[0] == room]:
            for c in cs:
                o = Pic(200, 200)
                for n, k, v, u in reversed(c):
                    t = rooms[room][n]; t = t[:, ::-1] if k & 0x40 else t; t = t[::-1] if k & 0x80 else t
                    for j, i in zip(*np.nonzero(t)): o.a[v + 100 + j, u + 100 + i] = q[k & 3][t[j, i] - 1]
                a = o.a; ys, xs = np.nonzero(a >= 0); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
                if x + a.shape[1] > 478: x, y, h = 2, y + h + 4, 0
                m = a >= 0; b = np.array(im.crop((x, y, x + a.shape[1], y + a.shape[0]))); b[m] = NES[a[m]]; im.paste(Image.fromarray(b), (x, y)); x += a.shape[1] + 5; h = max(h, a.shape[0])
            print(room, name, 'sprites a line', [max(lines([(0, 0, v[2], 0) for v in c])) for c in cs], 'of', [len(c) for c in cs])
        print(room, 'tiles', sum(t is not None for t in rooms[room])); x, y, h = 2, y + h + 6, 0
    im = im.crop((0, 0, 480, y)); im.resize((im.width * 3, im.height * 3), 0).save(sys.argv[1])
