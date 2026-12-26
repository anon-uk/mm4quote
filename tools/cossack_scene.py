"""The scene after Dr. Cossack's fight (stage $0B): Dr. Wily in one of Misery's bubbles, the Doctor, his speech. -> hack/gen/cossack_scene.asm
(hack/cossack_scene.asm plays it; user, 2026-12-26). The Doctor's poses are the source's (NpcDr.pbm, as in tools/doctor_boss.py) in the colours that
room has; Wily, Kalinka and Cossack are MM4's own sprites. The bubble is drawn here; it moves as ActNpc066's does.

    python3 -I tools/cossack_scene.py [preview.png]        (without the CSE2 checkout the committed file stays)"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = Path('hack/gen/cossack_scene.asm'); SRC = Path('CSE2/game_english/data/Npc/NpcDr.pbm')
BANK = 0x87; BEG = 0xAA00
FREE = [*range(0xA0, 0xBE), 0xBF, *range(0xD8, 0xEE), 0xBE, *range(0xC0, 0xCB)]      # tiles of Cossack's machine, Proto Man and MM4's walking Wily: not needed any more
PALS = [(0x0F, 0x2C, 0x11), (0x0F, 0x30, 0x37), (0x0F, 0x37, 0x27), (0x37, 0x10, 0x16)]
# two lines of 24 to a page; who: 0 Wily, 1.. the Doctor's pose (1 stands, 2 hand out, 3 one arm up, 4 both)
TEXT = [(0, "IT WAS MY PLAN...", "HE TOOK ALL OF IT..."),
        (1, "HEH HEH HEH...", "WAS IT, DR.WILY?"),
        (2, "COSSACK FOUGHT FOR WILY.", "WILY SCHEMED FOR ME."),
        (1, "YOU EXPECTED HIM, DIDN'T", "YOU, MEGAMAN? AS ALWAYS."),
        (2, "I COUNTED ON IT. IT WAS", "ALMOST TOO EASY."),
        (3, "EVERY ONE OF YOU DANCED", "SO NICELY TO MY FIDDLE."),
        (1, "THE RED CRYSTAL IS MINE.", "SOON, SO IS THIS WORLD."),
        (2, "COME TO MY ISLAND, THEN.", "TRY TO FACE ME."),
        (3, "YOU WILL KNEEL LIKE THE", "REST OF THEM!")]
FONT = {' ': 0, '.': 0x24, '-': 0x25, '?': 0x27, '!': 0x28, "'": 0x2C, ',': 0x2E, **{chr(65 + i): 10 + i for i in range(26)}, **{str(i): i for i in range(1, 10)}}

def bubble(f=0):
    """32 x 32, colours of palette 0 (2 cyan, 3 blue); f: the shimmer. A quarter, mirrored; the light in it apart"""
    y, x = np.mgrid[:32, :32]; X, Y = x - 15.5, y - 15.5; r = np.hypot(X * (1.05 if f else 1), Y * (1 if f else 1.05)); a = np.zeros((32, 32), int)
    a[(r < 15.9) & (r >= 14.7)] = 2; a[(r < 14.7) & (r >= 13.6) & ((abs(X) + abs(Y)).astype(int) % 2 == f)] = 3
    return a
LIGHT = ["..222...", ".22.....", "22......", "2.......", "2.......", "........", "2.......", "........"]

MAP = {(255, 234, 226): 'a', (204, 165, 170): 'b', (45, 0, 0): 'c', (103, 29, 58): 'd', (183, 120, 98): 'e', (153, 97, 114): 'f', (218, 173, 148): 'g', (255, 0, 0): 'h', (149, 67, 49): 'i', (114, 15, 0): 'j'}
HELMET = dict(a=1, b=2, f=2, h=3, j=3, e=1, g=1, i=0, c=0, d=0)               # palette 3: grey, the crystal red
COAT = dict(a=2, b=2, c=1, d=1, e=3, g=3, i=1, h=1, j=1, f=3)                 # palette 1: white with black lines, skin

def doctor():
    from PIL import Image
    rgb = np.array(Image.open(SRC).convert('RGB'), int); out = []
    for i in (0, 3, 4, 6):
        f = [[MAP.get(tuple(int(v) for v in rgb[y, i * 24 + x]), '.') for x in range(24)] for y in range(32)]; parts = []
        for ty in range(4):
            for tx in range(3):
                t = [row[tx * 8:tx * 8 + 8] for row in f[ty * 8:ty * 8 + 8]]; head = ty < 2 and sum(c in 'fhj' for r in t for c in r) > 3
                u = np.array([[0 if c == '.' else (HELMET if head else COAT)[c] for c in r] for r in t])
                for y in range(8):
                    for x in range(8):
                        X = tx * 8 + x; Y = ty * 8 + y
                        if head: continue
                        if t[y][x] == 'b' and X and f[Y][X - 1] == 'a': u[y, x] = 1                   # where the light side of the coat ends
                        if ty == 3 and Y > 28 and t[y][x] in 'df': u[y, x] = 3                         # shoes
                if (u > 0).any() and not (not head and set(np.unique(u)) <= {0, 1}): parts.append((u, 3 if head else 1, tx * 8 - 12, ty * 8 - 16))
        out.append(parts)
    return out

class Tiles:
    def __init__(self): self.at = {}; self.more = {}; self.far = False
    def get(self, t):
        """-> tile number, attributes for flips"""
        for at, u in ((0, t), (0x40, t[:, ::-1]), (0x80, t[::-1]), (0xC0, t[::-1, ::-1])):
            if u.tobytes() in self.at: return self.at[u.tobytes()], at
            if u.tobytes() in self.more: return self.more[u.tobytes()], at
        if self.far: n = self.more[t.tobytes()] = 0x40 + len(self.more); return n, 0
        n = FREE[len(self.at)]; self.at[t.tobytes()] = n; return n, 0
def raw(t): return bytes(int(''.join(str(int(v) >> b & 1) for v in r), 2) for b in (0, 1) for r in t)

def build():
    T = Tiles(); frames = {}
    for i, parts in enumerate(doctor()): frames[f'DOC{i + 1}'] = [(*T.get(t), p, x, y) for t, p, x, y in parts]
    for f in (0, 1):
        a = bubble(f); ps = []
        if not f: L = np.array([[int(c) if c != '.' else 0 for c in r] for r in LIGHT]); ps.append((*T.get(L), 1, -9, -9))
        for ty in range(4):
            for tx in range(4):
                t = a[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                if t.any(): ps.append((*T.get(t), 0, tx * 8 - 16, ty * 8 - 16))
        frames[f'BUB{f + 1}'] = ps
    import mm4spr; mm4spr.rom = Path('build/vanilla.nes').read_bytes()[16:]; mp = mm4spr.Mapper(0x0C, 0x0D)
    v = mm4spr.rom; mp = mm4spr.Mapper(0x0A, 0x0B)                                                      # MM4's last scene: Wily on his knees, his face on the floor
    for n, f in (('WILY1', 0x50), ('WILY2', 0x51)):
        _, _, ti, of = mm4spr.sprite(mp, f, 0); frames[n] = []
        for (t, at), (dy, dx) in zip(ti, of):
            d = v[BEG + (t - 0xA0) * 16:][:16]; u = np.array([[(d[y] >> 7 - x & 1) | (d[y + 8] >> 7 - x & 1) << 1 for x in range(8)] for y in range(8)]); n_, fl = T.get(u); frames[n].append((n_, fl ^ at & 0xC0, 1, dx, dy))
    blank = np.zeros((8, 8), int); T.at[blank.tobytes()] = FREE[len(T.at)]; frames['NONE'] = [(T.at[blank.tobytes()], 0, 1, 0, 0)]
    # the flight to the island (hack/doctor_flight.asm): the red crystal, and the bubble getting smaller, Wily in it; their tiles (from $40 on) are only loaded there
    T.far = True; art = lambda rows: np.array([[int(c) if c != '.' else 0 for c in r] for r in rows])
    def put(a, pal, x0, y0): return [(*T.get(t), pal, x0 + tx, y0 + ty) for ty in range(0, a.shape[0], 8) for tx in range(0, a.shape[1], 8) for t in [a[ty:ty + 8, tx:tx + 8]] if t.any()]
    frames['CRY1'] = put(art(CRYSTAL), 3, -4, -8); frames['CRY2'] = put(art(GLINT), 3, -4, -8)
    for n, size, small in (('FAR1', 24, WILY_12), ('FAR2', 16, WILY_8), ('FAR3', 8, None)):
        y, x = np.mgrid[:size, :size]; c = (size - 1) / 2; r = np.hypot(x - c, y - c); a = np.zeros((size, size), int); a[r < size / 2] = 3; a[(r < size / 2) & (r >= size / 2 - 1.1)] = 2; a[r < size / 2 - (2.2 if size > 8 else 1.1)] = 0
        frames[n] = (put(art(small), 1, -len(small[0]) // 2, -4) if small else []) + put(a, 0, -size // 2, -size // 2)
    frames['FAR4'] = put(art(['........'] * 3 + ['...22...'] * 2 + ['........'] * 3), 0, -4, -4)
    return T, frames
CRYSTAL = ['...33...', '...33...', '..3113..', '..3113..', '.311333.', '.311333.', '31133333', '31133333', '31333333', '33333333', '.333333.', '.333333.', '..3333..', '..3333..', '...33...', '...33...']
GLINT = ['...33...', '...33...', '..3333..', '..3331..', '.333313.', '.333133.', '33331333', '33313333', '33133333', '33133333', '.133333.', '.333333.', '..3333..', '..3333..', '...33...', '...33...']
WILY_12 = ['................', '.......222......', '.....2222222....', '...222222222....', '..22222222222...', '..332222222222..', '..3322222222222.', '................']
WILY_8 = ['........', '........', '...222..', '..22222.', '.3222222', '.3222222', '........', '........']
ANIMS = [('NONE', 8, ['NONE']), ('WILY', 0, ['WILY1']), ('SPEAK', 14, ['WILY2', 'WILY2', 'WILY1']), ('BUBBLE', 3, ['BUB1', 'BUB2']), ('DOC1', 8, ['DOC1']), ('DOC2', 8, ['DOC2']),
         ('DOC3', 8, ['DOC3']), ('DOC4', 8, ['DOC4']), ('LAUGH', 7, ['DOC4', 'DOC3']), ('CRYSTAL', 9, ['CRY1', 'CRY1', 'CRY1', 'CRY2']), *((f'FAR{k}', 8, [f'FAR{k}']) for k in range(1, 5))]

def emit(T, frames):
    L = ['; generated by tools/cossack_scene.py - do not edit', f'bank ${BANK:02X}']
    def at(a, d): L.append(f'org ${a:04X}'); L.extend('  db ' + ','.join(f'${v & 255:02X}' for v in d[i:i + 16]) for i in range(0, len(d), 16))
    p = 0xA000; order = list(frames)
    for i, n in enumerate(order, 1):
        ps = frames[n]
        for flip in (0, 1):
            d = [v for t, at_, pal, x, y in ps for v in (y, -x - 8 if flip else x)]; at(0xBC00 + 2 * i + flip, [p & 255]); at(0xBD00 + 2 * i + flip, [p >> 8]); at(p, d); p += len(d)
        d = [len(ps) - 1, 2 * i] + [v for t, at_, pal, x, y in ps for v in (t, at_ | pal)]; at(0xB800 + i, [p & 255]); at(0xBA00 + i, [p >> 8]); at(p, d); p += len(d)
    names = {}; last = 0
    for k, (n, dur, fs) in enumerate([*ANIMS], 1):
        names[n] = k; d = [len(fs) - 1, dur] + [order.index(f) + 1 for f in fs]; last = p if n == 'NONE' else last; at(0xBE00 + k, [p & 255]); at(0xBF00 + k, [p >> 8]); at(p, d); p += len(d)
    at(0xBE78, [last & 255]); at(0xBF78, [last >> 8])                 # $78, the picture MM4 creates its Wily with
    assert p < 0xB000
    # what the code reads (bank $86)
    L += [f'define CS_A_{n} {k}' for n, k in names.items()] + ['bank $86', 'org $A800', 'Cs_Tiles:']
    ts = sorted((n, np.frombuffer(b, int).reshape(8, 8)) for b, n in T.at.items()); doc = {n: t for n, t in ts}
    # the Doctor's standing pose comes and goes line by line (ActNpc139): his tiles start out empty; Cs_DocRows = the up to three in each row, in Cs_DocTiles
    rows = [sorted({t for t, at_, pal, x, y in frames['DOC1'] if y == 8 * k - 16}) for k in range(4)]; mine = [t for q in rows for t in q]
    assert len(set(mine)) == len(mine) == len(frames['DOC1']) and max(map(len, rows)) <= 3 and not any(at_ & 0x80 for t, at_, *_ in frames['DOC1'])
    L += ['  db ' + ','.join(f'${v:02X}' for v in (n, *(bytes(16) if n in mine else raw(t)))) for n, t in ts]
    L += ['  db 0', 'Cs_Pose:', '  db ' + ','.join(str(w) for w, _, _ in TEXT) + ',$FF']
    for n in (0, 1):
        L += [f'Cs_Page{"LH"[n]}:', '  db ' + ','.join(f'Cs_P{i}' + ('>>8' if n else '') for i in range(len(TEXT)))]
    for i, (_, a, b) in enumerate(TEXT):
        assert len(a) <= 24 and len(b) <= 24, (i, len(a), len(b)); L += [f'Cs_P{i}:', '  db ' + ','.join(str(FONT[c]) for c in a) + ',$FD,' + ','.join(str(FONT[c]) for c in b) + ',$FF']
    L += ['Cs_DocTiles:'] + ['  db ' + ','.join(f'${v:02X}' for v in (n, *raw(doc[n]))) for n in mine] + ['  db 0']
    L += ['Ds_Tiles:'] + ['  db ' + ','.join(f'${v:02X}' for v in (n, *raw(np.frombuffer(b, int).reshape(8, 8)))) for b, n in T.more.items()] + ['  db 0']
    L += ['Ds_Pals:'] + ['  db ' + ','.join(f'${v:02X}' for v in (0x0F, *p)) for p in (PALS[0], PALS[1], (0x30, 0x30, 0x30), PALS[3])]
    L += ['Cs_DocRows:', '  db ' + ','.join(str(17 * mine.index(q[k]) if k < len(q) else 255) for q in rows for k in range(3))]
    L += ['Cs_DataEnd:', '  warnpc $C001']; OUT.write_text('\n'.join(L) + '\n'); return len(ts)

def preview(T, frames, path):
    from PIL import Image
    from datacenter_art import RGB
    import pickle
    tiles = {n: np.frombuffer(b, int).reshape(8, 8) for b, n in T.at.items()}; mm = Path('build/vanilla.nes').read_bytes()[16:]
    im = np.zeros((44, 40 * len(frames), 3), 'u1'); im[:] = (0, 0, 0)
    for k, (n, ps) in enumerate(frames.items()):
        for t, at, pal, x, y in reversed(ps):
            if t not in tiles: continue
            u = tiles[t]; u = u[::-1] if at & 0x80 else u; u = u[:, ::-1] if at & 0x40 else u
            for j, i in zip(*np.nonzero(u)): im[22 + y + j, k * 40 + 20 + x + i] = RGB[PALS[pal][u[j, i] - 1]]
    Image.fromarray(im).resize((im.shape[1] * 4, im.shape[0] * 4), 0).save(path)

if __name__ == '__main__':
    if not SRC.exists(): sys.exit(0 if OUT.exists() else 'needs the CSE2 checkout')
    T, frames = build(); n = emit(T, frames); print(f'{OUT}: {n} tiles of {len(FREE)},', {k: len(v) for k, v in frames.items()})
    if len(sys.argv) > 1: preview(T, frames, sys.argv[1])
