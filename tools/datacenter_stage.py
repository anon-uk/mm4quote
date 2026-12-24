"""The data centre stage (stage 4) and the agents' boss fight -> hack/gen/datacenter_stage.asm, hack/gen/datacenter_defs.asm.
Design: docs/DATACENTER_STAGE.md; art and map: tools/datacenter_art.py; code: hack/datacenter.asm, hack/agents.asm.

  bank $24                 map: metatiles, blocks, screens, rooms, enemies, palettes (the weapon table at $B700 stays)
  $5A:$A200-$B1FF          background tiles: what all areas share, the loading bay's, the server hall's
  $10:$8000-$97FF          the other areas' tiles and the moving tiles' pictures 1-3 (also POOLS)
  $4C:$A100-$B0FF          sprite tiles: the stage's enemies, then the three agents
  bank $31                 sprite tables ($B800-$BFFF) and lists ($A9C0-$B0FF)

    python3 -I tools/datacenter_stage.py [preview OUT.png]
"""
import itertools, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import datacenter_art as D
import datacenter_sprites as P
from datacenter_art import art

# room for tiles besides BG_CHR: bank $10 held pictures of cut stages that no list of tiles loads any more (sets $0A and $0C of bank $29 still name $9800-$9CFF;
# the code of hack/datacenter_anim.asm lies at $9D00), padding of MM4's, code's end
POOLS = [(0x10, 0x8000, 0x9280), (0x2D, 0xB800, 0xBB00), (0x1C, 0xAC70, 0xB000)]
SPARE = (0x2D, 0xBB00, 0xC000)
STAGE, BANK, BG_CHR, SPR_CHR, SPR_BANK = 4, 0x24, (0x5A, 0xA200), (0x4C, 0xA100, 0xAF50), 0x31
OUT, DEFS = Path('hack/gen/datacenter_stage.asm'), Path('hack/gen/datacenter_defs.asm')
ANIM = Path('hack/gen/datacenter_anim.asm')
OVERLAY = 0x27                                          # bank $29's set for the arena (Ring Man's, unused)
# tiles $E0-$FF change with the area: the Cooler's, or the Guard's. Sets no other room uses, and their places in bank $29
SWAP = {'heavy': (0x06, 0xB913), 'guard': (0x08, 0xB931)}

# ---- colours: tools/datacenter_art.py; the arena: 1 fire, 3 the terminal
AREAS = D.AREAS
AREA = dict(zip(AREAS, range(5)))
ROOM_AREA = ['bay', 'hall', 'hall', 'duct', 'duct', 'duct', 'duct', 'core', 'core', 'term']
# rooms as MM4 has them: $20 goes on to the right, $40 entered downwards, $80 entered upwards, $10 behind a door
ROOM_FLAGS = [0x20, 0x80, 0xA0, 0x40, 0x60, 0x40, 0x40, 0x60, 0x30, 0x30]

def encode(t):
    t = np.asarray(t); return bytes(int(sum((int(v) & 1) << (7 - i) for i, v in enumerate(r))) for r in t) + bytes(int(sum((int(v) >> 1 & 1) << (7 - i) for i, v in enumerate(r))) for r in t)

# ---- the arena's own background: a wall of conduits (lightning runs in them), the prompt, flames
FONT = {'a': '2054545478', 'c': '3844444420', 'd': '384444487f', 'e': '3854545418', 'f': '087e090102', 'g': '0c5252523e', 'h': '7f08040478', 'i': '00447d4000',
        'k': '7f10284400', 'l': '00417f4000', 'm': '7c04180478', 'n': '7c08040478', 'o': '3844444438', 'p': '7c14141408', 'r': '7c08040408', 's': '4854545420', 't': '043f444020',
        'u': '3c4040207c', 'w': '3c4030403c', 'x': '4428102844', 'b': '7f48444438', '1': '00427f4000', '3': '2141454b31', '6': '3c4a494930', '-': '0808080808', '>': '0041221408', '_': '4040404040',
        'U': '3f4040403f', 'Q': '3e4151215e', 'R': '7f09192946', '.': '0060600000'}
def glyph(c, colour):
    t = np.zeros((8, 8), 'u1')
    for i, b in enumerate(bytes.fromhex(FONT[c])):
        for j in range(7):
            if b >> j & 1: t[j, i + 1] = colour
    return t
def conduit(state=0):
    """8 x 8, repeats downwards: 0 quiet, 1 warning, 2 lightning"""
    t = np.zeros((8, 8), 'u1'); t[:, 0] = t[:, 7] = 1; t[:, 1] = 2; t[:, 3:5] = 1; t[7] = 1; t[7, 1:3] = 2; t[6, 3:5] = 0
    if state == 1: t[1:3, 3:5] = t[4:6, 3:5] = 3
    if state == 2:
        t[:, 2:7] = 2
        for y, x in enumerate((3, 2, 2, 3, 4, 4, 3, 3)): t[y, x:x + 3] = 3
    return t
def panel(k, f=0):
    """8 x 16 beside a conduit, at picture f"""
    t = np.zeros((16, 8), 'u1')
    if k == 0: t[15] = 1; t[3, 3] = t[11, 3] = 1; return t
    for i, y in enumerate((2, 7, 12)): t[y - 1:y + 2, 0:7] = 1; t[y, 1:6] = 0; t[y, 1 + (i * 3 + f * (1 + i)) % 5] = 2
    return t
FLAME = [art('........ ........ ...o.... ...o..o. .o.oo.o. .ooo+oo. .oo++oo. oo+++ooo oo+##+oo oo+##++o oo+###+o .o+###+o .o+####o oo+####o o++####+ o++####+'.replace('o', 'o')),
         art('........ .o...... .o....o. .oo.o.oo ..o.ooo. .oo.o+o. .oo++oo. .oo++ooo oo+#+++o oo+##++o o++##+oo o+###+oo o+####o. o+####oo ++####+o ++####+o')]

class Tiles:
    """the background tiles by area. add() gives a token; place() then gives every token its number:
    0 blank | what two areas share, the moving ones first | region A: bay, cooling plant or arena | region B: server hall or core; in each area the moving ones first"""
    REGION = {'bay': 0, 'duct': 0, 'term': 0, 'hall': 1, 'core': 1}
    def __init__(self): self.tok = []; self.at = {}; self.area = None
    def new(self, data, own=False):
        k = (self.area, data)
        if own or k not in self.at: self.tok.append((self.area, data, own)); self.at.setdefault(k, len(self.tok) - 1); return len(self.tok) - 1
        return self.at[k]
    def add(self, t, own=False): return self.new((encode(t),), own)
    def moving(self, ts): c = tuple(encode(t) for t in ts); return self.new(c[:1] if len(set(c)) == 1 else c)
    def block(self, *b): return tuple(self.moving([p[y:y + 8, x:x + 8] for p in b]) for y in (0, 8) for x in (0, 8))
    def place(self):
        """-> number of every token, {part: (first number, moving, [tiles])}"""
        where = {}
        for a, d, own in self.tok:
            if not own and d != (bytes(16),): where.setdefault(d, []).append(a)
        both = [d for d, a in where.items() if len(set(a)) > 1]; parts = {'all': [d for d in both if len(d) > 1] + [d for d in both if len(d) == 1]}
        for a in self.REGION: mine = [(d, own, i) for i, (b, d, own) in enumerate(self.tok) if b == a and d != (bytes(16),) and (own or d not in both)]; parts[a] = [(d, i if own else None) for d, own, i in sorted(mine, key=lambda m: len(m[0]) == 1)]
        first = {'all': 1}; a0 = 1 + len(parts['all']); b0 = a0 + max(len(parts[a]) for a in self.REGION if not self.REGION[a]); size = b0 + max(len(parts[a]) for a in self.REGION if self.REGION[a])
        print('background tiles:', {k: (len(v), sum(len(d if k == 'all' else d[0]) > 1 for d in v)) for k, v in parts.items()}, 'region A at', a0, 'B at', b0, 'end', size); assert size <= 256
        num = {('all', d): 1 + i for i, d in enumerate(parts['all'])}
        for a in self.REGION:
            first[a] = (a0, b0)[self.REGION[a]]
            for i, (d, own) in enumerate(parts[a]): num[own if own is not None else (a, d)] = first[a] + i
        ids = [0 if d == (bytes(16),) and not own else num[i] if own else num.get(('all', d)) or num[a, d] for i, (a, d, own) in enumerate(self.tok)]
        return ids, {k: (first[k], [d if k == 'all' else d[0] for d in v]) for k, v in parts.items()}

SOLID, LADDER, TOP, SPIKE, DOOR = 0x10, 0x20, 0x40, 0x30, 0x50

def build():
    T = Tiles(); BS = [D.blocks(f) for f in range(D.FRAMES)]; B = BS[0]; mt = {}; mts = []
    pic = lambda n: T.block(*[b[n][1] for b in BS])
    def meta(tiles, attr):
        k = (*tiles, attr)
        if k not in mt: mt[k] = len(mts); mts.append(k)
        return mt[k]
    T.area = 'bay'; blank = T.add(np.zeros((8, 8), 'u1')); meta((blank,) * 4, 0)
    for a in Tiles.REGION:                              # the sparks move in every area
        T.area = a
        for name in ('spark0', 'spark1')[:2 * (T.area != 'term')] + ('door',): pic(name)
    door = (*pic('door'), DOOR)
    jamb = np.zeros((16, 16), 'u1'); jamb[:, 1:3] = jamb[:, 13:15] = 1; jamb[:, 1] = jamb[:, 13] = 2; jamb[7::8, 3:13] = 1
    lintel = jamb.copy(); lintel[0:2] = 2; lintel[2] = 1
    for T.area in ('term', 'core'): T.block(jamb); T.block(lintel)      # the arena's door too
    opened, opened_top = (*T.block(jamb), SOLID | 2), (*T.block(lintel), SOLID | 2)
    screens, enemies, rooms = [], [], []
    for r, (name, way, scr) in enumerate(D.ROOMS):
        g = np.hstack([D.screen(s) for s, _ in scr]); h, w = g.shape; arena = r == len(D.ROOMS) - 1
        T.area = ROOM_AREA[r]; rooms.append((ROOM_FLAGS[r] | (len(scr) - 1), AREA[ROOM_AREA[r]]))
        cells = np.zeros((16, w), int)
        for y in range(0 if arena else h):
            for x in range(w):
                c = g[y, x]; above = g[y - 1, x] if y else c; n = D.block(g, D.THEME[name[0]], x, y)
                flag = {'.': 0, 'B': 0, '^': SPIKE, '|': DOOR, 'H': TOP if above != 'H' and y else LADDER}.get(c, SOLID)
                if c == 'H' and y == 0: flag = LADDER
                pal = B[n][0]; cells[y, x] = meta(pic(n), flag | pal) if c != '|' else -1 if x == w - 1 else -2 - (g[y - 1, x] != '|')
        cells[15] = cells[14]
        for i, (_, text) in enumerate(scr):
            for a, x, y in D.actors(text): enemies.append((len(screens) + i, a, x, y))
        screens += [cells[:, i * 16:i * 16 + 16] for i in range(len(scr))]
    # the arena, drawn by hand: cells of 2 x 2 tiles
    n = np.full((30, 32), T.add(np.zeros((8, 8), 'u1'))); empty = n[0, 0]; a = np.zeros((16, 16), int); wall, duct, floor, under = map(pic, ('hall.wall', 'duct', 'hall.floor', 'hall.under'))
    pipes = [T.add(conduit(), True) for _ in range(14)]; side = [T.block(*[np.hstack([panel(k, f), panel(k, f)]) for f in range(D.FRAMES)])[::2] for k in range(2)]
    text = {c: T.add(glyph(c, 2), True) for c in FONT}; done = {c: T.add(glyph(c, 3), True) for c in 'done'}
    W = {}
    for k in ('title', 'dots', 'left', 'right', 'under'):
        t = np.zeros((8, 8), 'u1')
        if k in ('title', 'dots'): t[:7] = 1
        if k == 'dots': t[2:5, 1:3] = 3; t[2:5, 4:6] = 2
        if k == 'left': t[:, 0] = 1
        if k == 'right': t[:, 7] = 1
        if k == 'under': t[0] = 1
        W[k] = T.add(t, True)
    flames = [T.add(FLAME[0][:8], True), T.add(FLAME[0][8:], True)]
    for x in range(14):
        for y in range(2, 24):
            k = (x + y // 2) % 3 > 0
            n[y, 2 + 2 * x] = side[k][y & 1]; n[y, 3 + 2 * x] = pipes[x]
    a[:] = 2
    def put(x, y, b, at):
        n[y * 2:y * 2 + 2, x * 2:x * 2 + 2] = np.array(b).reshape(2, 2); a[y, x] = at
    for y in range(12): put(0, y, wall, SOLID); put(15, y, wall, SOLID)
    for x in range(1, 15): put(x, 0, duct, SOLID)
    for x in range(16): put(x, 12, floor, SOLID); put(x, 13, under, SOLID); put(x, 14, under, SOLID)
    n[2, 8:24] = W['title']; n[2, 8] = W['dots']; n[3:6, 9:23] = empty; n[3:6, 8] = W['left']; n[3:6, 23] = W['right']; n[6, 8:24] = W['under']; n[7, 8:24] = empty
    a[1:4, 4:12] = 3
    last = np.zeros((16, 16), int)
    for y in range(15):
        for x in range(16): last[y, x] = meta((n[y * 2, x * 2], n[y * 2, x * 2 + 1], n[y * 2 + 1, x * 2], n[y * 2 + 1, x * 2 + 1]), a[y, x])
    attr = [int(a[10, 2 * k] & 3 | (a[10, 2 * k + 1] & 3) << 2 | (a[11, 2 * k] & 3) << 4 | (a[11, 2 * k + 1] & 3) << 6) for k in range(8)]
    last[15] = last[14]; last[8, 0] = -3; last[9:12, 0] = -2; screens[-1] = last
    ids, parts = T.place(); fix = lambda v: ids[v]; n = np.vectorize(fix)(n); final = {}; turn = []
    for m in mts: turn.append(final.setdefault((*map(fix, m[:4]), m[4]), len(final)))
    mts = list(final); assert len(mts) < 0xFC, len(mts); screens = [np.vectorize(lambda v: turn[v] if v >= 0 else v)(q) for q in screens]
    text, done, W = ({k: fix(v) for k, v in q.items()} for q in (text, done, W)); pipes, flames = map(fix, pipes), map(fix, flames); pipes, flames = list(pipes), list(flames)
    special = {-1: 0xFF, -2: 0xFE, -3: 0xFD}
    screens = [np.vectorize(lambda v: special.get(v, v))(s) for s in screens]
    full = mts + [(0,) * 5] * (0xFD - len(mts)) + [(*map(fix, m[:4]), m[4]) for m in (opened_top, opened, door)]
    tables, layouts = ([], []), []                      # two block tables: screens 0-15, then the rest (Dc_Block, hack/egg_corridor.asm)
    for i, s in enumerate(screens):
        lay = []; blocks = tables[i > 15]
        for y in range(0, 16, 2):
            for x in range(0, 16, 2):
                b = tuple(int(v) for v in s[y:y + 2, x:x + 2].ravel())
                if b not in blocks: blocks.append(b)
                lay.append(blocks.index(b))
        layouts.append(lay)
    which = list(range(len(screens))); assert len(tables[0]) <= 256 and len(tables[1]) <= 128 and len(layouts) <= 24, [len(t) for t in tables]
    return dict(parts=parts, mts=full, used=len(mts), tables=tables, layouts=layouts, which=which, rooms=rooms, enemies=enemies, screens=screens, text=text, done=done, pipes=pipes, flames=flames, arena=n, attr=attr, window=W)

# ---- sprites: tools/datacenter_sprites.py. MM4's unflipped set is the left-facing one
BLANK8 = bytes(64)
class Sheet:
    """sprites cut into 8 x 8 cells; mirrored cells share a tile"""
    def __init__(self, first, room): self.first, self.room, self.at, self.t, self.cuts = first, room, {}, [], {}
    def tile(self, c):
        for f, q in ((0, c), (0x40, c[:, ::-1]), (0x80, c[::-1]), (0xC0, c[::-1, ::-1])):
            if q.tobytes() in self.at: return self.at[q.tobytes()], f
        self.at[c.tobytes()] = self.first + len(self.t); self.t.append(c.copy()); assert len(self.t) <= self.room, 'too many tiles'
        return self.at[c.tobytes()], 0
    def thin(self, s, ax, ay, layers):
        """as cut, but first of all with as few sprites on a line as can be: the PPU draws eight, the rest of a line is left out, and enemies share the floor's
        lines with Mega Man. Every row of 8 lines is covered from its left edge on; all heights of the rows are tried, for both palettes together"""
        s = np.asarray(s); key = s.tobytes(), s.shape, repr(layers), 'thin'
        if key not in self.cuts:
            H = s.shape[0]; ways = []
            for pal, colours in layers:
                m = np.select([s == v for v in colours], list(colours.values()), 0).astype('u1')
                if not m.any(): continue
                q = np.pad(m, ((7, 8), (0, 8))); found = []
                forms = lambda c: {k.tobytes() for k in (c, c[:, ::-1], c[::-1], c[::-1, ::-1])}
                for dy in range(8):
                    cells = []; new = set()
                    for y in range(dy, H + 7, 8):
                        if not q[y:y + 8].any(): continue
                        r = np.pad(q[y:y + 8], ((0, 0), (8, 0))); rows_ = []
                        for dx in range(8):                 # of the places with the fewest sprites the one with the fewest new tiles
                            row = [(r[:, x:x + 8], y - 7, x - 8) for x in range(dx, r.shape[1] - 7, 8) if r[:, x:x + 8].any()]
                            fresh = {min(forms(c)) for c, _, _ in row if not forms(c) & self.at.keys()} - new
                            rows_.append((len(row), len(fresh), dx, row, fresh))
                        n = min(rows_, key=lambda v: v[:3]); cells += n[3]; new |= n[4]
                    line = np.zeros(H + 15, int)
                    for _, y, _ in cells: line[y + 7:y + 15] += 1
                    found.append((line, 3 * len(new) + 2 * len(cells), pal, cells))
                ways.append(found)
            best = min(itertools.product(*ways), key=lambda w: (max(sum(v[0] for v in w)), sum(v[1] for v in w)))
            self.cuts[key] = [(t, pal | f, int(y), int(x)) for _, _, pal, cells in best for c, y, x in cells for t, f in (self.tile(c.copy()),)]
        return [(t, p, y - ay, x - ax) for t, p, y, x in self.cuts[key]]
    def cut(self, s, ax, ay, layers, grid=None):
        """-> [(tile, attribute, y, x)]; ax, ay: the object's place in the picture; layers: [(palette, {value in the picture: colour 1-3})].
        Of all grids over a layer it takes the one with the fewest new tiles and sprites; grid 0 keeps the sprites of all pictures in the same places,
        which saves lists"""
        s = np.asarray(s); out = []; key = s.tobytes(), s.shape, repr(layers), grid        # the same part is always cut the same way: its lists are shared
        if key in self.cuts: return [(t, p, y - ay, x - ax) for t, p, y, x in self.cuts[key]]
        for pal, colours in layers:
            m = np.select([s == v for v in colours], list(colours.values()), 0).astype('u1'); best = None
            if not m.any(): continue
            ys, xs = np.nonzero(m); y0, x0 = ys.min(), xs.min(); m = m[y0:ys.max() + 1, x0:xs.max() + 1]
            for dy in range(8) if grid is None else [grid]:
                for dx in range(8) if grid is None else [grid]:
                    q = np.pad(m, ((dy, 7), (dx, 7))); cells = [(q[y:y + 8, x:x + 8], y, x) for y in range(0, q.shape[0] - 7, 8) for x in range(0, q.shape[1] - 7, 8)]; cells = [c for c in cells if c[0].any()]; new = set()
                    for c, _, _ in cells:
                        v = {k.tobytes() for k in (c, c[:, ::-1], c[::-1], c[::-1, ::-1])}
                        if not v & self.at.keys(): new.add(min(v))
                    cost = (3 * len(new) + 2 * len(cells), dy + dx)
                    if best is None or cost < best[0]: best = cost, cells, dy, dx
            _, cells, dy, dx = best
            for c, y, x in cells: t, f = self.tile(c.copy()); out.append((t, pal | f, int(y - dy + y0), int(x - dx + x0)))
        self.cuts[key] = out; return [(t, p, y - ay, x - ax) for t, p, y, x in out]
class Lists:
    """MM4's sprite tables in bank SPR_BANK: sprites $B800/$BA00, offsets $BC00/$BD00, animations $BE00/$BF00"""
    def __init__(self): self.mem = {}; self.pools = [[0xA9C0, 0xB100], [0xA700, 0xA900], [0xB850, 0xBA00], [0xBA50, 0xBC00], [0xBCA0, 0xBD00], [0xBDA0, 0xBE00], [0xBE40, 0xBF00], [0xBF40, 0xC000]]; self.known = {}; self.sprites = self.anims = 0; self.names = {}
    def put(self, table, high, i, data):
        data = bytes(v & 255 for v in data)
        if data not in self.known:
            p = min((p for p in self.pools if p[1] - p[0] >= len(data)), key=lambda p: p[1] - p[0]); self.known[data] = p[0]
            for k, v in enumerate(data): self.mem[p[0] + k] = v
            p[0] += len(data)
        a = self.known[data]; self.mem[table + i] = a & 255; self.mem[high + i] = a >> 8
    def sprite(self, parts):
        self.sprites += 1; n = self.sprites; assert n < 0x50
        self.put(0xBC00, 0xBD00, 2 * n, [v for _, _, y, x in parts for v in (y, x)]); self.put(0xBC00, 0xBD00, 2 * n + 1, [v for _, _, y, x in parts for v in (y, -8 - x)])
        self.put(0xB800, 0xBA00, n, [len(parts) - 1, 2 * n] + [v for t, p, _, _ in parts for v in (t, p)]); return n
    def anim(self, name, delay, sprites, number=None):
        if number is None: self.anims += 1; number = self.anims; assert number < 0x40
        self.names[name] = number; self.put(0xBE00, 0xBF00, number, [len(sprites) - 1, delay, *sprites]); return number

COOL, WARM = 2, 3
SIX = [(WARM, {4: 1, 5: 2, 6: 3, 7: 3, 8: 2, 9: 1}), (COOL, {1: 1, 2: 2, 3: 3, 7: 1, 8: 1, 9: 1})]      # front first
def stage_sprites(L):
    """-> the tiles that are always there, the Cooler's, the Guard's"""
    S = Sheet(0xA0, 64); H, G = Sheet(0xE0, 32), Sheet(0xE0, 32); c = lambda s, ax=None, ay=None, S=S: L.sprite(S.cut(s, np.shape(s)[1] // 2 if ax is None else ax, np.shape(s)[0] - 8 if ay is None else ay, SIX))
    thin = lambda s, ax, ay, S=S: L.sprite(S.thin(s, ax, ay, SIX))
    def parts(ps, ax, ay, S=S, grid=None): return L.sprite([t for m, x, y in ps for t in S.cut(m, ax - x, ay - y, SIX, grid)])
    for q in ((0, 'open', False), (1, 'open', False), (0, 'wide', False), (0,), (1,)): S.thin(P.crawler(*q), 12, 8, SIX)      # first: then all fit in 64 tiles
    run = lambda *a: thin(P.runner(*a), 8, 8); a, b = run(), run(1); L.anim('RUN_WALK', 9, [a, b, a, b, a, b, run(0, 'blink'), b]); L.anim('RUN_DASH', 3, [a, b]); L.anim('RUN_SEES', 0, [run(0, 'wide')]); L.anim('RUN_TIRED', 0, [run(0, 'blink')])
    bug = lambda *a, ay=8: thin(P.crawler(*a), 12, ay)
    a, b = bug(0, 'open', False), bug(1, 'open', False); L.anim('BUG_WALK', 7, [a, b]); L.anim('BUG_DASH', 3, [a, b]); L.anim('BUG_SEES', 0, [bug(0, 'wide', False)]); L.anim('BUG_TIRED', 0, [a])
    hang = [bug(0), bug(1)]; L.anim('CRAWL', 15, hang); L.anim('CRAWL_LEGS', 3, hang); L.anim('CRAWL_FALL', 0, [b])
    L.anim('SCOUT', 2, [parts(P.scout_parts(f), 12, 8) for f in (0, 1)]); L.anim('SCOUT_LIT', 2, [parts(P.scout_parts(f, True), 12, 8) for f in (0, 1)])
    L.anim('REV', 0, [thin(P.reviewer(), 13, 16, G)]); L.anim('REV_OPEN', 0, [thin(P.reviewer(True), 13, 16, G)])
    f = [thin(P.rack(k), 12, 16) for k in range(3)]; L.anim('FORK', 0, f[:1]); L.anim('FORK_LIT', 4, f[:2]); L.anim('FORK_OPEN', 0, f[2:])
    h = lambda *a: parts(P.heavy_parts(*a), 16, 16, H); L.anim('HEAVY', 7, [h(0), h(1, 'down', 'open', 1)] * 3 + [h(0, 'down', 'shut'), h(1, 'down', 'open', 1)]); L.anim('HEAVY_UP', 3, [h(k, 'up', 'mad') for k in (0, 1)]); L.anim('HEAVY_SLAM', 3, [h(k, 'slam', 'mad') for k in (0, 1)])
    L.anim('CABLE', 5, [parts(P.chain_parts(k), 14, 14) for k in range(4)])
    L.anim('PACKET', 0, [c(P.packet(), 4, 4)]); L.anim('PAGE', 0, [c(P.page(), 4, 4, G)]); L.anim('SURGE', 2, [c(P.surge(k), 4, 0, H) for k in (0, 1)])
    one = S.cut(P.cache(), 8, 8, SIX); L.anim('CACHE1', 0, [L.sprite(one)]); L.anim('CACHE2', 0, [L.sprite([(t, a, y, x - 8) for t, a, y, x in one] + [(t, a, y, x + 8) for t, a, y, x in one])])
    return S, H, G

ITEMS = {'hp': 0x5A, 'etank': 0x56}
# kind: map ID, Y of the object above the floor's top (or below the ceiling)
KINDS = {'run': (0x3B, 8), 'crawl': (0x3C, None), 'scout': (0x3E, 8), 'rev': (0x3F, 12), 'fork': (0x44, 16), 'heavy': (0x32, 16), 'cable': (0x5D, 8)}

def emit(st, preview=None):
    L = ['; generated by tools/datacenter_stage.py']; row = lambda v: '  db ' + ','.join(f'${int(x) & 255:02X}' for x in v)
    def at(a, data, bank=None):
        data = list(data)
        if bank is not None: L.append(f'bank ${bank:02X}')
        L.append(f'org ${a:04X}'); L.extend(row(data[i:i + 16]) for i in range(0, len(data), 16))
    recs = []
    for s, a, x, y in st['enemies']:
        X = x * 16 + 8
        if a in KINDS: m, up = KINDS[a]; recs.append((s, X, y * 16 + 8 if up is None else y * 16 + 16 - up, m))
        elif a in ITEMS: recs.append((s, X, y * 16 + 8, ITEMS[a]))
    base = 0                                            # the cache blocks: objects, their turn = their place in this list & 3
    for name, way, scr in D.ROOMS:
        for i, (text, _) in enumerate(scr):
            for item in text.split(';'):
                c, x0, x1, y0, y1 = item.split()
                if c == 'B': recs.append((base + i, (int(x0) + int(x1) + 1) * 8, int(y0) * 16 + 8, 0x4A if x0 == x1 else 0x47))
        base += len(scr)
    if os.environ.get('DC_EMPTY'): recs = []
    recs.append((len(st['screens']) - 1, 216, 0, 0x79)); recs.sort()
    L.append(f'bank ${BANK:02X}')
    for q in range(5): at(0xA000 + q * 256, [m[q] for m in st['mts']])
    at(0xA500, [v for b in st['tables'][0] for v in b] + [0] * (4 * (256 - len(st['tables'][0])))); at(0xAF00, [v for b in st['tables'][1] for v in b])
    at(0xA900, [v for l in st['layouts'] for v in l])
    at(0xB100, [r[k] if i < len(recs) else 255 for k in range(4) for i in range(128) for r in (recs[i] if i < len(recs) else None,)])
    at(0xB300, [sum(r[0] < s for r in recs) for s in range(48)]); at(0xB500, st['which'] + [0] * (48 - len(st['which'])))
    n = len(st['rooms']); assert len(AREAS) <= 7; at(0xB530, [f for f, _ in st['rooms']] + [0] * (16 - n)); at(0xB540, [255] * 16); at(0xB550, [p for _, p in st['rooms']] + [0] * (16 - n)); at(0xB560, [SWAP['guard' if any(a == 'rev' for _, t in scr for a, _, _ in D.actors(t)) else 'heavy'][0] for _, _, scr in D.ROOMS[:-1]] + [OVERLAY] + [0] * (16 - n))
    at(0xB590, [v for pal in AREAS.values() for v in [x for p in pal for x in p] + [0] * 4])
    parts = st['parts']; image = [bytes(16)] * 256      # what the stage's set loads: the shared tiles, the bay, the hall
    for k in ('all', 'bay', 'hall'):
        for i, d in enumerate(parts[k][1]): image[parts[k][0] + i] = d[0]
    at(BG_CHR[1], b''.join(image), BG_CHR[0]); pools = [list(p) for p in POOLS]; put = {}
    def store(name, data):                              # -> bank and address at $8000
        p = min((p for p in pools if p[2] - p[1] >= len(data)), key=lambda p: p[2] - p[1]); put[name] = (p[0], p[1]); at(p[1], data, p[0]); p[1] += len(data)
    for k in ('duct', 'core', 'term'): store((k, 0), b''.join(d[0] for d in parts[k][1]))
    for k in ('bay', 'hall'): put[k, 0] = (BG_CHR[0], BG_CHR[1] - 0x2000 + 16 * parts[k][0])
    for k in parts:
        m = [d for d in parts[k][1] if len(d) > 1]
        for f in range(1, D.FRAMES):
            if m: store((k, f), b''.join(d[f] for d in m))
        if k == 'all': put[k, 0] = (BG_CHR[0], BG_CHR[1] - 0x2000 + 16 * parts[k][0])
    put = {k: (b, a - 0x2000 if a >= 0xA000 else a) for k, (b, a) in put.items()}
    S = Lists(); sheets = stage_sprites(S); import agents_art; boss = agents_art.build(S, Sheet)
    spot = SPR_CHR[1]; places = []
    for i, tiles in enumerate((*[k.t + [np.zeros((8, 8), 'u1')] * (k.room - len(k.t)) for k in sheets], *boss['pages'])):
        data = b''.join(encode(t) for t in tiles)
        if i == 6: places.append(SPARE[1]); at(SPARE[1], data, SPARE[0]); assert SPARE[1] + len(data) <= SPARE[2], hex(len(data))   # the star's page
        else: places.append(spot); at(spot, data, SPR_CHR[0]); spot += len(data)
    assert spot <= SPR_CHR[2], hex(spot)
    run = None
    for a in sorted(S.mem):                             # the sprite tables
        if run and run[0] + len(run[1]) == a: run[1].append(S.mem[a])
        else:
            if run: at(run[0], run[1], SPR_BANK)
            run = [a, [S.mem[a]]]
    at(run[0], run[1], SPR_BANK)
    page = lambda a: (a >> 8) - 0x20
    pal = lambda *names: [v for k in names for v in (0x0F, *D.PAL[k])]
    assert places[0] & 255 == 0
    at(0xB964, pal('cool', 'warm') + [BG_CHR[0], 0x10, page(BG_CHR[1]), 0x00, 0x00, 0x0A, 0x80, 0x10, 0x04, 0x01, 0x93, 0x19, SPR_CHR[0], 0x06, page(places[0]), 0x1A, 0xFF], 0x28)
    for k, i in (('heavy', 1), ('guard', 2)): at(SWAP[k][1], pal('cool', 'warm') + [SPR_CHR[0], 0x20, page(places[i]), 0x1E, 0xFF], 0x29)
    at(0xBB93, [BG_CHR[0], 0x08, page(BG_CHR[1]), 0x00], 0x28)      # the pause menu puts these back (then hack/datacenter_anim.asm the room's own)
    # the arena: palettes and (kept for a pause) the tiles every agent uses
    at(0xBB5A, agents_art.PALETTES + [0x00, 0x10, 0x88, 0x18, 0xFF], 0x29)
    cp = [(sum((f & 15) + 1 for f, _ in st['rooms'][:r]), r, 0, st['rooms'][r][1]) for r in (4, 8)]
    at(0xC8A7 + STAGE * 8 + 4, [v for c in cp for v in c], 0x3E); at(0xC88B + STAGE * 2, [c[0] for c in cp])
    # what each weapon takes off: the types of hack/datacenter.asm, the agents (hack/agents.asm)
    weapons = (0, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13); soft, hard, none = (1, 3, 1, 1, 1, 3, 3, 1, 3, 1, 3), (1, 2, 1, 1, 1, 2, 3, 1, 2, 1, 2), (0,) * 11
    for t, v in {0x50: soft, 0x56: soft, 0x58: soft, 0x59: hard, 0x5E: hard, 0x43: hard, 0x91: soft, 0x61: none, 0x65: none, 0x70: none, 0x8B: (1, 1, 1, 1, 1, 1, 4, 1, 2, 1, 1), 0x9A: none}.items():
        for w, d in zip(weapons, v): at(0xB700 + t, [d], 0x20 + w)
        for w in (1, 2, 3): at(0xB700 + t, [0], 0x20 + w)
    OUT.write_text('\n'.join(L) + '\n')
    d = ['; generated by tools/datacenter_stage.py', f'define DC_SPR_BANK ${SPR_BANK:02X}', f'define DC_GUARD_PAGE ${places[2] >> 8:02X}', *(f'define DCA_{k} ${v:02X}' for k, v in S.names.items()),
         f'define AG_CHR_BANK ${SPR_CHR[0]:02X}', *(f'define AG_CHR{i} ${p - 0x2000:04X}' for i, p in enumerate(places[3:])), f'define AG_CHR3_BANK ${SPARE[0]:02X}', *(f'define AG_CHR{i}_N ${len(t):02X}' for i, t in enumerate(boss['pages'])),
         f'define AG_PIPE ${st["pipes"][0]:02X}', f'define AG_FLAME ${st["flames"][0]:02X}', f'define AG_FLAME2 ${st["flames"][1]:02X}', f'define AG_FLAME_HI ${st["flames"][0] >> 4:02X}', f'define AG_FLAME_LO ${st["flames"][0] << 4 & 255:02X}', *(f'define AG_{k} ${v:02X}' for k, v in boss['defs'].items())]
    DEFS.write_text('\n'.join(d) + '\n')
    # hack/datacenter_anim.asm: the areas' tiles; up to 4 moving ones a frame
    vents, base = [], 0                                 # screen, first block, row: two blocks wide
    for _, _, scr in D.ROOMS:
        for i, (text, _) in enumerate(scr): vents += [(base + i, int(v[1]), int(v[3])) for v in map(str.split, text.split(';')) if v[0] == 'V']
        base += len(scr)
    names = list(AREAS); r16 = lambda n, v: [f'{n}Lo:', row([x & 255 for x in v]), f'{n}Hi:', row([x >> 8 for x in v])]; entries, lists, where = [], [], []
    for k in parts:
        m = sum(len(d) > 1 for d in parts[k][1])
        for x in range(0, m, 4): entries.append((k, x, min(4, m - x)))          # 4 and a change of colours (charging, a hit) fit into vertical blank; 7 tiles alone don't
    for a in names: where.append(len(lists)); lists += [i for i, e in enumerate(entries) if e[0] == a or e[0] == 'all' and a != 'term'] + [255]
    order = [k for k in parts if any(e[0] == k for e in entries)]; src = [put[k, f] for k in order for f in range(D.FRAMES)]; assert all(where[i + 1] - w <= 16 for i, w in enumerate(where[:-1])); blob = [put[a, 0] for a in names]
    ANIM.write_text('\n'.join(['; generated by tools/datacenter_stage.py', 'Dc_RoomArea:', row([AREA[a] for a in ROOM_AREA] + [0] * (16 - n)), 'Dc_Region:', row(0x2A * Tiles.REGION[a] for a in names), 'Dc_AnimWait:', row(D.PERIOD[a] for a in names),
        'Dc_ListAt:', row(where), 'Dc_List:', row(lists), 'Dc_Count:', row(16 * e[2] for e in entries), 'Dc_To:', row(parts[k][0] + x for k, x, _ in entries), 'Dc_In:', row(x for _, x, _ in entries), 'Dc_Part:', row(4 * order.index(k) for k, _, _ in entries), *r16('Dc_From', [a for _, a in src]), 'Dc_FromBank:', row(b for b, _ in src),
        'Dc_VentAt:', row(v[0] for v in vents), 'Dc_VentX0:', row(v[1] * 16 for v in vents), 'Dc_VentX1:', row(v[1] * 16 + 32 for v in vents), 'Dc_VentTop:', row(v[2] * 16 - 104 for v in vents), f'Dc_VentCount:', row([len(vents) - 1]),
        'Dc_Tints:', *(row([*a, *b]) for a, b in agents_art.ROOM),
        *r16('Dc_Blob', [a for _, a in blob]), 'Dc_BlobBank:', row(b for b, _ in blob), 'Dc_BlobN:', row(len(parts[a][1]) for a in names), *r16('Dc_BlobTo', [16 * parts[a][0] for a in names])]) + '\n')
    DEFS.write_text('\n'.join(d) + '\n')
    tab = lambda name, v: [f'{name}:'] + [row(v[i:i + 16]) for i in range(0, len(v), 16)]
    words = agents_art.words(st['text'], st['done']); back = st['arena'][22:24, 2:30].ravel().tolist()
    part = lambda name, *t: Path(f'hack/gen/agents_{name}.asm').write_text('\n'.join(['; generated by tools/datacenter_stage.py for hack/agents.asm', *(v for x in t for v in x)]) + '\n')
    part('data', words, tab('Ag_Sine', [round(255 * np.sin(k * np.pi / 128)) for k in range(128)]))
    part('burn', tab('Ag_FloorBack', back), tab('Ag_FloorAttr', st['attr']), tab('Ag_FlameArt', b''.join(encode(f[k:k + 8]) for f in FLAME for k in (0, 8))))
    part('strike', tab('Ag_PipeArt', b''.join(encode(conduit(k)) for k in range(3))))
    Path('hack/gen/datacenter_stage.json').write_text(json.dumps(dict(rooms=st['rooms'], enemies=recs, checkpoints=cp, parts={k: (v[0], [[t.hex() for t in d] for d in v[1]]) for k, v in parts.items()}, metatiles=st['used'], sprites=S.names, agent_chr=[(SPARE[0] if i == 3 else SPR_CHR[0], p, len(t)) for i, (p, t) in enumerate(zip(places[3:], boss['pages']))]), default=int) + '\n')
    print(f"data centre: {len(st['screens'])} screens, tile ROM left {[p[2] - p[1] for p in pools]}, {st['used']} metatiles, {[len(t) for t in st['tables']]} blocks, {len(recs)} objects; enemies {[len(k.t) for k in sheets]} tiles, agents {[len(t) for t in boss['pages']]}, "
          f"{S.sprites} sprites, {S.anims} animations, list bytes left {[p[1] - p[0] for p in S.pools]}, sprite CHR left {SPR_CHR[2] - spot}")
    return S, sheets, boss

def draw(st):
    """the map from the converted data"""
    images = {}
    for a in AREAS:
        t = [bytes(16)] * 256
        for k in ('all', a):
            for i, d in enumerate(st['parts'][k][1]): t[st['parts'][k][0] + i] = d[0]
        images[a] = t
    pixels = lambda tiles: np.array([[[(b[y] >> (7 - x) & 1) | (b[y + 8] >> (7 - x) & 1) << 1 for x in range(8)] for y in range(8)] for b in tiles], 'u1'); out = []; s = 0
    for flags, area in st['rooms']:
        px = pixels(images[list(AREAS)[area]])
        for _ in range((flags & 15) + 1):
            g = st['screens'][s]; im = np.zeros((240, 256, 3), 'u1'); pal = list(AREAS.values())[area]
            for y in range(15):
                for x in range(16):
                    m = st['mts'][g[y, x]]
                    for q in range(4): im[y * 16 + q // 2 * 8:, x * 16 + q % 2 * 8:][:8, :8] = D.RGB[np.array(pal[m[4] & 3])[px[m[q]]]]
            out.append(im); s += 1
    return out

if __name__ == '__main__':
    st = build(); emit(st)
    if len(sys.argv) > 2:
        from PIL import Image
        im = draw(st); sheet = Image.new('RGB', (260 * 7, 244 * 3))
        for i, a in enumerate(im): sheet.paste(Image.fromarray(a), (i % 7 * 260, i // 7 * 244))
        sheet.save(sys.argv[2])
