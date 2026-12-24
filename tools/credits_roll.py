"""The credits roll's text, characters and pictures (engine: hack/credits_roll.asm, how it works: docs/CREDITS.md).

Runs on the finished ROM (build.sh, after expand): hack/gen/credits_art.json only names tiles by their hashes, and this
finds them in the ROM. A list of (bank, address, count) goes into the holes below, no second copy of any art.

    python3 -I tools/credits_roll.py build/mm4quote.nes [-v]
"""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nes_palette import MESEN

ART = Path(__file__).resolve().parent.parent / 'hack/gen/credits_art.json'
META, META_BANK = 0x8C4B, 0x1B
BLACK = (0x0F, 0x0E, 0x0D, 0x1D, 0x1E, 0x1F, 0x2E, 0x2F, 0x3E, 0x3F)
WHITE = 0x30

# (bank, address in the $A000 window, bytes): room nothing else uses, zero before this runs.
# $1B: MM4's roll call and its list of names, replaced by this. The others: gaps behind code.
CAST_ROOM = [(0x1B, 0xACF1, 0xAE36 - 0xACF1), (0x1B, 0xB55D, 0xB656 - 0xB55D), (0x1B, 0xA340, 0xA483 - 0xA340)]     # in META's bank
ROOM = [(0x4D, 0xA4C0, 330), (0x54, 0xBED1, 303), (0x5F, 0xA588, 500), (0x45, 0xBD88, 632), (0x46, 0xA68A, 370), (0x45, 0xAE9D, 350),
        (0x50, 0xBACB, 305), (0x45, 0xA6DC, 288), (0x50, 0xA6D1, 268), (0x63, 0xBE90, 368), (0x41, 0xB2E5, 280),
        (0x44, 0xAC33, 460), (0x4E, 0xBEC1, 319), (0x6D, 0xA76E, 450), (0x41, 0xAB07, 248), (0x6F, 0xBF30, 208), (0x5C, 0xA814, 236)]
STOCK = (0x1B, 0xAC4B, 0xAE36 - 0xAC4B), (0x1B, 0xB55D, 571), CAST_ROOM[2]     # held MM4's data, not zeros ($B656-: tools/ai_thanks.py)

# sprite palettes by first use: three colours, black is transparent (the screen is black)
PAL = {'s0': (0x1C, 0x2C, 0x0F), 's1': (0x02, 0x27, 0x30), 's2': (0x1A, 0x0A, 0x10), 's3': (0x27, 0x36, 0x16),
       'trevor': (0x08, 0x26, 0x37), 'doc': (0x15, 0x27, 0x0F), 'skin': (0x30, 0x37, 0x16),
       'coat': (0x05, 0x10, 0x17), 'cave': (0x11, 0x1B, 0x30), 'green': (0x1A, 0x2A, 0x30),
       'bone': (0x16, 0x25, 0x26), 'ballos': (0x07, 0x17, 0x22), 'robe': (0x16, 0x1A, 0x27), 'mega': (0x2C, 0x11, 0x0F),
       'ai': (0x16, 0x27, 0x2A)}
SLOT = {'s0': 0, 's1': 1, 's2': 2, 's3': 3, 'trevor': 0, 'doc': 0, 'skin': 2, 'coat': 3, 'cave': 1, 'green': 3,
        'bone': 0, 'ballos': 3, 'robe': 0, 'mega': 1, 'ai': 3}
USES = {'SHOVEL': ('s0', 's1'), 'MISERY': ('s1', 's2'), 'MARIO': ('s3',), 'TREVOR': ('trevor',), 'DOCROBOT': ('doc', 'skin'),
        'DOCTOR': ('coat', 'skin'), 'JELLY': ('cave',), 'CRITTER': ('cave',), 'FROG': ('cave',), 'TROOPA': ('skin',),
        'BRO': ('green',), 'DIVEDRAKE': ('green',), 'BEETO': ('bone',), 'SKELETON': ('bone',),
        'BALLOS': ('ballos', 'robe', 'skin'), 'ETANK': ('mega',), 'MEGAMAN': ('mega', 'skin'),
        'AGENTS': ('mega', 'ai')}

TWO_LINES = ('SHOVEL', 'AGENTS', 'TREVOR', 'DOCROBOT', 'DOCTOR', 'MARIO')          # the character is beside the middle of two

# The roll. ('text', column, line, character or None, rows until the next), ('picture', name), ('out',), ('wait', rows)
R, N = 19, 22                                           # columns of text on the right; beside a big character
def T(line, wait, col=R, cast=None): return ('text', col, line, cast, wait)
def master(robot, first, last): return [T(robot, 3), T(first, 2), T(last, 5)]

def roll(thanks):
    out = [T('CAST', 5, N), T('SHOVEL', 2, N, 'SHOVEL'), T('KNIGHT', 4, N), T('YACHT CLUB', 14, N),
           T('MISERY', 4, N, 'MISERY'), ('picture', 'GRASSTOWN', 0), T('STUDIO', 2, N), T('PIXEL', 12, N),
           T('MARIO', 4, N, 'MARIO'), ('picture', 'DESERT', 0), T('NINTENDO', 14, N),
           T('TREVOR', 2, N, 'TREVOR'), T('BELMONT', 4, N), ('picture', 'FOREST', 0), T('KONAMI', 14, N),
           ('out', 9), T('AI', 2, N, 'AGENTS'), T('AGENTS', 4, N), T('ANTHROPIC', 2, N), T('GOOGLE', 2, N), T('OPENAI', 12, N),
           T('DOC', 2, N, 'DOCROBOT'), T('ROBOT', 4, N), ('picture', 'SHADOW', 0), T('CAPCOM', 14, N),
           T('THE', 2, N, 'DOCTOR'), T('DOCTOR', 6, N), ('picture', 'EGG', 12),
           T('JELLY', 5, N, 'JELLY'), ('picture', 'GRASSTOWN', 0), T('CRITTER', 5, N, 'CRITTER'), T('FROG', 6, N, 'FROG'),
           T('PARATROOPA', 6, N, 'TROOPA'), ('picture', 'DESERT', 0), T('BOOMERANG', 2, N, 'BRO'), T('BRO', 6, N),
           T('DIVEDRAKE', 5, N, 'DIVEDRAKE'), T('BEETO', 5, N, 'BEETO'), ('picture', 'FOREST', 0),
           T('SKELETON', 16, N, 'SKELETON'), ('picture', 'SANCTUARY', 21),
           T('BALLOS', 16, N, 'BALLOS'), ('picture', 'COSSACK1', 6),
           *master('BRIGHT MAN', 'YOSHITAKA', 'ENOMOTO'), *master('TOAD MAN', 'ATSUSHI', 'OOTSUKA'),
           *master('DRILL MAN', 'MASAYUKI', 'HOSHI'), *master('PHARAOH MAN', 'TAKAYUKI', 'EBARA'), ('picture', 'COSSACK4', 2),
           *master('RING MAN', 'HIROMI', 'UCHIDA'), *master('DUST MAN', 'YUUSUKE', 'MURATA'),
           *master('DIVE MAN', 'SUGURU', 'NAKAYAMA'), *master('SKULL MAN', 'TOSHIYUKI', 'MIYACHI'), ('wait', 6), ('out', 12),
           T('SPECIAL THANKS', 5, 9, 'ETANK')]
    out += [T(n, 3, 11) for n in thanks]
    return out + [('wait', 38), ('end',)]


def digest(tile): return hashlib.blake2b(tile, digest_size=6).hexdigest()

def distance(a, b): return sum((x - y) ** 2 for x, y in zip(MESEN[a], MESEN[b]))

def picture_palettes(pic, pattern):
    """New palettes with black as colour 0 and white as colour 1 of the first (the text's) -> (12 colours, per old
    palette (new palette, new colour of each old colour))"""
    old = [[int(p[i:i + 2], 16) for i in range(0, 8, 2)] for p in pic['palettes']]
    used = {}
    for t in pic['tiles']:
        d = pattern[t[:-1]]
        for a, b in zip(d[:8], d[8:]):
            used.setdefault(int(t[-1]), set()).update((a >> i & 1) + 2 * (b >> i & 1) for i in range(8))
    fix = lambda c: 0x0F if c in BLACK else WHITE if c == 0x20 else c
    sets = {p: {fix(old[p][i]) for i in idx} - {0x0F} for p, idx in used.items()}
    names, change = {p: {c: c for c in s} for p, s in sets.items()}, None
    groups = []                                         # [colours, old palettes]
    for p, s in sorted(sets.items(), key=lambda q: -len(q[1])):
        for g in groups:
            if len(g[0] | s) <= 3: g[0] |= s; g[1].append(p); break
        else: groups.append([set(s), [p]])
    def white():
        for g in groups:
            if WHITE in g[0] or len(g[0]) < 3: g[0].add(WHITE); return g
    first = white()
    while len(groups) + (first is None) > 4:            # the two most alike become one
        best = None
        for g in groups:
            for h in groups:
                if g is h: continue
                near = {c: min(g[0], key=lambda k: distance(c, k)) for c in h[0]}
                cost = sum(distance(c, k) for c, k in near.items())
                if best is None or cost < best[0]: best = cost, g, h, near
        _, g, h, near = best
        for p in h[1]: names[p] = {c: near.get(k, k) for c, k in names[p].items()}
        g[1] += h[1]; groups.remove(h)
        first = first if first in groups else white()
    if first is None: first = [{WHITE}, []]
    else: groups.remove(first)
    colours, where = [], {}
    for i, g in enumerate([first] + groups):
        order = sorted(g[0], key=lambda c: (c != WHITE or i, c)); order += [0x0F] * (3 - len(order)); colours.append(order)
        for p in g[1]:
            m = []
            for k in range(4):
                c = fix(old[p][k]); m.append(0 if c == 0x0F or c not in names[p] else 1 + order.index(names[p][c]))
            where[p] = (i, m)
    colours += [[0x0F] * 3] * (4 - len(colours))
    return colours, where

def runs(places):
    """[(offset in the ROM, new colours)] -> the engine's list"""
    out, i = [], 0
    while i < len(places):
        at, perm = places[i]; n = 1
        while i + n < len(places) and places[i + n] == (at + 16 * n, perm) and (at + 16 * n) >> 13 == at >> 13: n += 1
        a = 0x8000 + (at & 8191); out += [at >> 13, a & 255, a >> 8, n, sum(c << 2 * k for k, c in enumerate(perm))]; i += n
    return out + [255]


class Roll:
    def __init__(self, rom, claim=True):
        self.rom, self.art = rom, json.loads(ART.read_text())
        self.want = {t for c in self.art['cast'].values() for _, _, t, *_ in c}
        for p in self.art['pictures'].values(): self.want |= {t[:-1] for t in p['tiles']} | {s[2] for s in p.get('sprites', [])}
        self.place, self.pattern = {}, {}
        for i in range(0, len(rom) - 16):
            if i & 8191 > 8176: continue                # not across banks
            h = digest(rom[i:i + 16])
            if h in self.want and (h not in self.place or i % 16 == 0 and self.place[h] % 16): self.place[h] = i; self.pattern[h] = bytes(rom[i:i + 16])
        assert not self.want - self.place.keys(), f'{len(self.want - self.place.keys())} tiles are not in the ROM'
        if not claim: return
        self.free = [list(r) for r in ROOM]; self.casts = [list(r) for r in CAST_ROOM]
        self.thanks = names(rom)
        for b, a, n in STOCK: self.fill(b, a, bytes(n))
        for b, a, n in ROOM: assert not any(rom[b * 8192 + a - 0xA000:][:n]), f'${b:02X}:${a:04X} is in use'

    def fill(self, bank, at, data):
        o = bank * 8192 + (at & 8191); self.rom[o:o + len(data)] = data

    def put(self, data, pool=None):
        """-> (bank, address at $8000)"""
        pool = self.free if pool is None else pool
        r = min((r for r in pool if r[2] >= len(data)), key=lambda r: r[2])
        b, a = r[0], r[1]; self.fill(b, a, bytes(data)); r[1] += len(data); r[2] -= len(data)
        return b, 0x8000 + (a & 8191)

    # ---- characters
    def cast(self, name, parts, line):
        """Table: count, then dy, dx, tile, attributes. line: beside a text's first column, else as placed"""
        w, h = max(p[1] for p in parts) + 8, max(p[0] for p in parts) + 8
        dy, dx = (4 - h // 2 - 1, min(-4 - w, -15 - w // 2)) if line else (-1, 0)
        if name in TWO_LINES: dy += 8
        assert max(sum(p[0] <= y < p[0] + 8 for p in parts) for y in range(h)) <= 8, f'{name}: more than 8 sprites side by side'
        out = [len(parts)]
        for y, x, t, a, colours in parts:
            colours = [int(colours[i:i + 2], 16) for i in range(0, 6, 2)]
            best = None
            for u in USES[name]:
                have = PAL[u]; m = [0] + [0 if c in BLACK else 1 + have.index(c) if c in have else None for c in colours]
                if None not in m: best = u, tuple(m); break
            assert best, (name, colours)
            key = (t, best[1])
            if key not in self.tiles: self.tiles.append(key)
            out += [(y + dy) & 255, (x + dx) & 255, self.tiles.index(key), a | SLOT[best[0]]]
        return out

    # ---- pictures: 16 colours, 32 attributes, map, character + 1, its place, tiles
    def picture(self, name, casts):
        p = self.art['pictures'][name]; colours, where = picture_palettes(p, self.pattern)
        keys = sorted({(self.place[t[:-1]], tuple(where[int(t[-1])][1])) for t in p['tiles']})
        assert len(keys) <= 128, (name, len(keys))
        number = [keys.index((self.place[t[:-1]], tuple(where[int(t[-1])][1]))) for t in p['tiles']]
        blocks, layout = [], []
        for r in range(15):
            for c in range(8):
                q = tuple(number[p['cells'][(2 * r + i) * 16 + 2 * c + j]] for i in (0, 1) for j in (0, 1))
                if q not in blocks: blocks.append(q)
                layout.append(blocks.index(q))
        assert len(blocks) <= 256
        attr = bytearray(32)
        for r in range(15):
            for c in range(8):
                pals = {where[int(p['tiles'][p['cells'][(2 * r + i) * 16 + 2 * c + j]][-1])][0] for i in (0, 1) for j in (0, 1)}
                assert len(pals) == 1, (name, r, c)
                attr[r // 2 * 4 + c // 2] |= pals.pop() << (r % 2 * 4 + c % 2 * 2)
        b, a = self.put(layout + [t for q in blocks for t in q])
        who, x, y = 0, 0, 0
        if 'sprites' in p: who, x, y = casts.index('MEGAMAN') + 1, min(s[1] for s in p['sprites']), min(s[0] for s in p['sprites'])
        self.check[name] = dict(keys=len(keys), blocks=len(blocks))
        return self.put([c for q in colours for c in [0x0F] + q] + list(attr) + [b, a & 255, a >> 8, who, x, y] + runs(keys))

    # ---- the script, with the colours its characters need and a check that nobody loses theirs on the screen
    def script(self, items, casts, pictures):
        out, now, slots, lines, left, held = [], 0, [(None, 0)] * 4, [], 0, None
        def colours(names, until):
            for u in names:
                s = SLOT[u]; have, free = slots[s]
                if have != u:
                    assert have is None or free <= now, f'row {now}: palette {s} still shows {have} until {free}, {u} wanted'
                    out.append([0x82, 0x11 + 4 * s, *PAL[u]])
                slots[s] = (u, max(until, free if have == u else 0))
        def hold():                                     # the picture's character stays until it has left
            if held:
                for u in USES['MEGAMAN']: slots[SLOT[u]] = (u, max(slots[SLOT[u]][1], now + 12))
        for kind, *a in items:
            hold()
            if kind == 'text':
                col, text, cast, wait = a
                assert col + len(text) <= 32 and (col < 16 or len(text) <= 13), text
                assert col >= 16 or left <= now, f'row {now}: a wide line meets a picture'
                if cast: colours(USES[cast], now + 37)
                lines = [t for t in lines if t + 37 > now] + [now]; assert len(lines) <= 16, (now, text)
                code = [0 if c == ' ' else 1 + self.glyphs.index(c) for c in text]
                out.append([len(text), col, casts.index(cast) + 1 if cast else 0, wait, *code]); now += wait
            elif kind == 'picture':
                name, wait = a[0], max(a[1], 1); held = 'sprites' in self.art['pictures'][name]
                if held: colours(USES['MEGAMAN'], now + 12)
                assert now >= self.busy, f'row {now}: the picture before is still moving'
                out.append([0x81, pictures.index(name) + 1, wait]); self.busy = now + 11; left = 1 << 30; now += wait
            elif kind == 'out': out.append([0x84, a[0]]); left = now + 9; now += a[0]; held = None; assert a[0] >= 9
            elif kind == 'wait': out.append(['wait', a[0]]); now += a[0]
            elif kind == 'end': out.append([0x80])
        self.rows = now
        # waits belong to the entry before
        done = []
        for e in out:
            if e[0] == 'wait': done[-1][3 if done[-1][0] < 0x80 else -1] += e[1]
            else: done.append(e)
        return done

    def store_script(self, entries):
        """-> where it starts; a jump leads from each hole to the next"""
        first, after = None, None
        while entries:
            r = max(self.free, key=lambda r: r[2]); at, n, chunk = r[1], 0, []
            while entries and n + len(entries[0]) + 4 <= r[2]: chunk += entries[0]; n += len(entries.pop(0))
            assert n, 'no room for the script'
            here = (r[0], 0x8000 + (at & 8191))
            if first is None: first = here
            else: self.fill(after[0], after[1], bytes([here[0], here[1] & 255, here[1] >> 8]))
            self.fill(r[0], at, bytes(chunk) + (b'\x88' if entries else b''))
            after = (r[0], at + n + 1); r[1] += n + 4; r[2] -= n + 4
        return first

    def write(self, thanks, verbose=False):
        items = roll(thanks); self.check, self.tiles, self.busy = {}, [], 0
        text = ''.join(i[2] for i in items if i[0] == 'text'); self.glyphs = sorted(set(text) - {' '}); assert len(self.glyphs) <= 40
        casts = list(dict.fromkeys(i[3] for i in items if i[0] == 'text' and i[3])) + ['MEGAMAN']
        pictures = list(dict.fromkeys(i[1] for i in items if i[0] == 'picture')); assert len(pictures) <= 8 and len(casts) <= 32
        self.casts_, self.pictures_ = casts, pictures
        for again in (0, 1):                            # first which tiles, then their numbers in the ROM's order
          tables = []; self.tiles.sort(key=lambda k: (self.place[k[0]], k[1]))
          for c in casts:
              if c == 'MEGAMAN':
                  s = next(p['sprites'] for p in self.art['pictures'].values() if 'sprites' in p)
                  y0, x0 = min(q[0] for q in s), min(q[1] for q in s)
                  for p in self.art['pictures'].values():
                      if 'sprites' in p: assert [q[2:] for q in p['sprites']] == [q[2:] for q in s]
                  tables.append(self.cast(c, [[y - y0, x - x0, *z] for y, x, *z in s], False))
              else: tables.append(self.cast(c, self.art['cast'][c], True))
        assert len(self.tiles) <= 256, len(self.tiles)
        at = [None] * len(casts)
        for i in sorted(range(len(casts)), key=lambda i: -len(tables[i])): at[i] = self.put(tables[i], self.casts)[1]
        tl = self.put(runs([(self.place[t], m) for t, m in self.tiles]))
        pics = [self.picture(n, casts) for n in pictures]
        entries = self.script(items, casts, pictures); start = self.store_script(entries)
        code = lambda c: 0x80 + ord(c) - 65 if c.isalpha() else 0xF9 if c == '.' else 0xEF + int(c)
        pad = lambda v, n: list(v) + [0] * (n - len(v))
        first = [0x0F, 0x30, 0x0F, 0x0F] + [0x0F] * 28
        meta = pad([a & 255 for a in at], 32) + pad([a >> 8 for a in at], 32) + pad([a & 255 for _, a in pics], 8) \
            + pad([a >> 8 for _, a in pics], 8) + pad([b for b, _ in pics], 8) + [start[0], start[1] & 255, start[1] >> 8] \
            + [tl[1] & 255, tl[1] >> 8, tl[0]] + first + pad([code(c) for c in self.glyphs], 40)
        assert len(meta) == 166; self.fill(META_BANK, 0xA000 + (META & 8191), bytes(meta))
        used = sum(r[2] for r in ROOM) - sum(r[2] for r in self.free)
        print(f'credits roll: {self.rows} rows ({self.rows * 8 / 25:.0f} s), {len(casts)} characters in {len(self.tiles)} tiles, {len(pictures)} pictures, {used} bytes')
        if verbose: print(self.check, 'free', self.free, self.casts)


def names(rom):
    """MM4's own SPECIAL THANKS, as text: the entries of its list before PRESENTED BY"""
    out = rom[0x1B * 8192 + 0x155D:0x1B * 8192 + 0x1798].split(b'\xFF')
    out = [''.join(' ' if c == 0 else chr(55 + c) for c in n[2:]) for n in out]
    assert len(out) == 33 and out[0] == 'SPECIAL THANKS' and all(c == ' ' or c.isalpha() for n in out for c in n), out
    return out[1:]

def main(path, verbose=False):
    data = bytearray(Path(path).read_bytes()); rom = bytearray(data[16:])
    r = Roll(rom); r.write(r.thanks, verbose)
    Path(path).write_bytes(bytes(data[:16]) + bytes(rom))

if __name__ == '__main__': main(sys.argv[1], '-v' in sys.argv)
