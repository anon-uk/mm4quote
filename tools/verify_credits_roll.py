"""Mesen: the credits roll (hack/credits_roll.asm, tools/credits_roll.py). Every sampled frame is compared, all 256 x 240
pixels, with a picture drawn here from the roll's list: names, characters, pictures, their colours and places.
    python3 -I tools/verify_credits_roll.py [part]     (needs build/mm4quote.nes and build/vanilla.nes; two parts, 0 and 1)
The ride before it is skipped in a copy of the ROM; verify_way_back_home.py plays the ending as it is."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import credits_roll as C
from mesen import Run
from nes_palette import MESEN

ROM = bytearray(Path('build/mm4quote.nes').read_bytes()); BANK = 16 + 0x1B * 8192
PARTS, STEP, COUNT = 2, 75, 66                          # frames between samples
W = dict(p=0x78A1, sx=0x7898, nt=0x7899, show=0x789A, pic=0x78AB)
SROW, SON = 0x7C00, 0x7C40
bad = 0
def check(what, ok, detail=''):
    global bad
    print('PASS' if ok else 'FAIL', what, detail); bad += not ok

def bits(tile):
    b = np.unpackbits(np.frombuffer(tile, 'u1')).reshape(16, 8); return b[:8] + 2 * b[8:]

class Model:
    """The roll as its list says: after n rows, which lines are where"""
    def __init__(self):
        self.roll = C.Roll(ROM[16:], claim=False)
        self.items = C.roll(C.names(Path('build/vanilla.nes').read_bytes()[16:])); self.lines, row = [], 0
        for kind, *a in self.items:
            if kind == 'text': self.lines.append((row, *a[:3])); row += a[3]
            elif kind == 'picture': row += max(a[1], 1)
            elif kind in ('out', 'wait'): row += a[0]
        self.rows = row; self.font = ROM[16 + 0x13 * 8192 + 0x1000:]
        self.pictures = list(dict.fromkeys(i[1] for i in self.items if i[0] == 'picture'))
        self.backs = [self.back(n) for n in self.pictures]
    def at(self, n): return sorted(31 - (n - r) for r, *_ in self.lines if r <= n and 31 - (n - r) > -6)
    def back(self, name):
        p = self.roll.art['pictures'][name]; colours, where = C.picture_palettes(p, self.roll.pattern); out = np.zeros((240, 128), 'u1')
        for i, c in enumerate(p['cells']):
            t = p['tiles'][c]; pal, new = where[int(t[-1])]
            out[i // 16 * 8:][:8, i % 16 * 8:][:, :8] = np.array([0x0F, *colours[pal]])[np.array(new)[bits(self.roll.pattern[t[:-1]])]]
        return out
    def sprites(self, img, parts, x0, y0):
        for y, x, t, a, colours in reversed(parts):
            if y0 + y < 1: continue                     # the console cannot show a sprite above line 1 in part
            g = bits(self.roll.pattern[t]); g = g[:, ::-1] if a & 0x40 else g; g = g[::-1] if a & 0x80 else g
            for j, i in zip(*np.nonzero(g)):
                c = int(colours[2 * g[j, i] - 2:2 * g[j, i]], 16); Y, X = y0 + y + j, x0 + x + i
                if 0 <= Y < 240 and 0 <= X < 256 and c not in C.BLACK: img[Y, X] = c
    def draw(self, n, p, pic):
        img = np.full((240, 256), 0x0F, 'u1')
        if pic: img[:, :128] = self.backs[pic - 1]
        for row, col, text, cast in self.lines:
            y = (31 - (n - row)) * 8 - p
            if row > n or y < -48: continue
            for i, c in enumerate(text):
                if c == ' ': continue
                code = 0x80 + ord(c) - 65; t = self.font[code * 16:code * 16 + 16]
                for j in range(8):
                    m = t[j] & ~t[j + 8]
                    for k in range(8):
                        if m >> 7 - k & 1 and 0 <= y + j < 240: img[y + j, (col + i) * 8 + k] = C.WHITE
        for row, col, text, cast in reversed(self.lines):
            y = (31 - (n - row)) * 8 - p
            if row > n or not cast or y < -48: continue
            parts = self.roll.art['cast'][cast]; w, h = max(q[1] for q in parts) + 8, max(q[0] for q in parts) + 8
            two = 8 if cast in C.TWO_LINES else 0
            self.sprites(img, parts, col * 8 + min(-4 - w, -15 - w // 2), y + 4 - h // 2 + two)
        if pic and 'sprites' in self.roll.art['pictures'][self.pictures[pic - 1]]:
            self.sprites(img, self.roll.art['pictures'][self.pictures[pic - 1]]['sprites'], 0, 0)
        return img

def part(k):
    model = Model(); rom = bytearray(ROM)
    # the ending's start: fade, ask for the song, go to the end of the ride
    rom[BANK + 3:BANK + 14] = bytes.fromhex('2057c4a91320bcf64cfe82')
    colour = {tuple(c): i for i, c in reversed(list(enumerate(MESEN)))}
    with tempfile.TemporaryDirectory() as d:
        path = Path(d, 'roll.nes'); path.write_bytes(rom)
        r = Run(str(path), fresh_save=True).start_stage('pharaoh').wait(30).write(0x133, 1).write(0x134, 0).write(0x30, 0x13)
        r.prefix.append('emu.addMemoryCallback(function(a, v) if v == 0x1E and emu.read(0x7300, emu.memType.nesDebug) == 0x4C and emu.read(0x7302, emu.memType.nesDebug) == 0x79 then '
                        'print("LINE " .. emu.getState()["ppu.scanline"]) end end, emu.callbackType.write, 0x2001, 0x2001)')
        r.wait(300 + k * STEP * COUNT)
        for i in range(COUNT):
            r.read(f'd{i}', *W.values()).wait(2)
            for q in 'ab': r.read(f'{q}{i}', *W.values(), *range(SROW, SROW + 16), *range(SON, SON + 16)).snap(f'{q}{i}').wait(1)
            r.read(f'c{i}', *W.values()).wait(STEP - 4)
        res = r.go(timeout=110)
    assert not res.timeout, res.timeout
    lines = [int(l[5:]) for l in res.log.split('\n') if l.startswith('LINE ')]
    check(f'part {k}: in {len(lines)} frames the picture data is written before the picture starts', len(lines) > 3000 and 241 <= min(lines) and max(lines) < 260, (min(lines), max(lines)))
    shots = dict(res.shots); exact = still = 0; seen, wrong, places = set(), [], []
    for i in range(COUNT):
        s, now, shot = res.reads[f'a{i}'], res.reads[f'b{i}'], np.array(shots[f'b{i}'])
        before, after = res.reads[f'd{i}'], res.reads[f'c{i}']      # around a slide the bottom lines are black
        if before[1] or after[1] or before[4] != now[4] or after[3] != now[3] or not any(s[21:37]) or s[:5] != now[:5] and (s[1] or now[1]) or s[1] or now[1] or s[3] != now[3]: continue   # sliding, or over
        still += 1; rows = sorted(v - 256 if v > 127 else v for v, on in zip(s[5:21], s[21:37]) if on)
        best = None
        for n in range(model.rows + 1):
            if model.at(n) != rows: continue
            for m, p in ((n, s[0]), (n, s[0] - 1), (n - 1, 7), (n, s[0] + 1), (n + 1, 0)):
                if not 0 <= p < 8: continue
                want = MESEN_[model.draw(m, p, s[4] if s[3] == 24 else 0)]; off = int((want != shot).any(2).sum())
                if best is None or off < best[0]: best = off, m, p, want
                if not off: break
            if best and not best[0]: break
        if best is None or best[0]: wrong.append((i, best and best[:3])); Path('build/shots').mkdir(exist_ok=True)
        if best and best[0]:
            from PIL import Image
            Image.fromarray(np.hstack([shot, best[3]]).astype('u1')).save(f'build/shots/credits_{k}_{i}.png')
        else:
            exact += 1; n = best[1] if best else 0
            if max(rows, default=-1) > 0: places.append((i * STEP, n * 8 + best[2]))        # an empty screen could be the start or the end
            seen |= {j for j, l in enumerate(model.lines) if 0 <= 31 - (n - l[0]) < 29 and l[0] <= n}
    check(f'part {k}: {exact} of {still} still frames are the list drawn, every pixel', still > COUNT * .6 and not wrong, wrong[:6])
    (t0, y0), (t1, y1) = places[1], places[-1]; speed = (y1 - y0) / (t1 - t0) * 60.0988
    check(f'part {k}: {speed:.2f} pixels a second, Cave Story 25', abs(speed - 25) < .3)
    print(f'  lines seen: {min(seen)}-{max(seen)} of {len(model.lines)}, without {sorted(set(range(min(seen), max(seen))) - seen)}')

MESEN_ = np.array(MESEN)
for k in ([int(sys.argv[1])] if len(sys.argv) > 1 else range(PARTS)): part(k)
sys.exit(bad > 0)
