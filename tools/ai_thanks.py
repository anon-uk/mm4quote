"""The last screen (PRESENTED BY CAPCOM): a handwritten "Created with help from these three AI's" and, at the bottom, Clawd
(Claude, Anthropic), the Codex pet (OpenAI) and the Gemini star (Google), who quarrel, stare, laugh and then notice the player
(user, 2026-12-23). The star has no face: it spins all the time and shows its mood by colour.

    python3 -I tools/ai_thanks.py ROM                last step of build.sh: assembles hack/ai_thanks.asm and puts all in the ROM
    python3 -I tools/ai_thanks.py --text FONT.woff   sets the line again into hack/gen/ai_thanks_text.txt
    python3 -I tools/ai_thanks.py --preview out.png  every picture

All of it is background, no sprite. The art is drawn here, small, after the companies' own pictures; the line is set in Patrick
Hand (SIL Open Font License; the user's choice). Notes: docs/CREDITS.md. Check: tools/verify_ai_thanks.py."""
import subprocess
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
TEXT, GEN, ASM = HERE / 'hack/gen/ai_thanks_text.txt', HERE / 'hack/gen/ai_thanks.asm', HERE / 'hack/ai_thanks.asm'
LINES = ["Created with help from", "these three AI's"]
LETTERS = {0x00, *(ord(c) - 55 for c in 'PRESENTEDBY')}  # tiles of MM4's line above: stay
TOP, FIGURES = 7, 12                                    # rows of the nametable (row 0 is line 96 of the screen)
COLUMN = 6                                              # of Clawd; the pet 8 further, the star 16; the gaps between: + 5, + 13
CHUNK = 128
PAGES = range(8, 32, 2)                                 # graphics units nobody uses here, 2 KB each: tiles $80-$FF

# (bank, address, bytes): the Plains rooms' block tables behind their last block (tools/plains_runtime_art.py; no layout has a
# number that high) and, in the banks of rooms 0-6, the layouts of screens 23-31 (those rooms end before screen 16)
ROOM = [(0x64, 0xA648, 696), (0x67, 0xA638, 712), (0x68, 0xA694, 620), (0x6A, 0xA678, 648), (0x64, 0xAEC0, 576),
        (0x65, 0xAEC0, 576), (0x66, 0xAEC0, 576), (0x67, 0xAEC0, 576), (0x68, 0xAEC0, 576), (0x69, 0xAEC0, 576), (0x6A, 0xAEC0, 576)]
# four palettes of three colours. The line is in the first; the star takes one per quarter
PALETTES = [(0x20, 0x11, 0x1A), (0x26, 0x1A, 0x11), (0x21, 0x11, 0x30), (0x16, 0x27, 0x11)]
CLAUDE, CODEX, STAR = (1, 1, 1, 1), (2, 2, 2, 2), (3, 3, 1, 0)        # palettes of the quarters: top left, right, bottom left, right

# ---- how the three look: 32 x 32 pixels, colours 0-3 of the palette of their quarter
def stamp(out, rows, x, y, v=None):
    """draws a picture of characters: '.' nothing, ' ' black, else its colour (or v)"""
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != '.': out[y + j, x + i] = 0 if c == ' ' else ' o+#'.index(c) if v is None else v
def flip(rows): return [r[::-1] for r in rows]
EYE = {'open': ['..  .', '..  .', '..  .', '..  .'], 'shut': ['.....', '.....', '.    ', '.....'], 'wide': ['.   .', '.   .', '.   .', '.   .', '.   .'],
       'mad': [' ....', '  ...', '   ..', '    .', '.   .'], 'ha': ['.. ..', '.   .', '  .  ', ' ... ']}

# Clawd: the block letters of Claude Code's start screen, a quarter of a letter = 2 x 4 pixels here
def clawd(eyes='open', look=0, arms='mm', up=0, legs=0):
    """look: -1 left, 1 right; arms: u(p) m(iddle) d(own), left and right"""
    out = np.zeros((32, 32), 'u1'); y = 12 - up; out[y:y + 16, 4:28] = 1
    for x, a in ((0, arms[0]), (28, arms[1])): out[(k := y + {'u': 0, 'm': 8, 'd': 11}[a]):k + 4, x:x + 4] = 1
    for x in [(6, 10, 20, 24), (4, 10, 18, 24), (6, 12, 20, 26)][legs]: out[y + 16:min(32, y + 20), x:x + 2] = 1
    e = EYE[eyes]; stamp(out, e, 7 + look * 2, y + 3); stamp(out, flip(e), 20 + look * 2, y + 3)
    return out

# the Codex pet: a cloud with a terminal for a face. o light, + dark, # white
PET = """
..........ooooo...............
........oooooooo.ooooo........
.......oooooooooooooooo.......
.......ooooooooooooooooo......
.....oooooooooooooooooooo.....
...ooo+oooooooooooooooo+ooo...
..ooooooooooooooooooooooooo...
..oooooo+..........+oooooooo..
..ooooo..............ooooooo..
..ooooo..............oooooo+..
...+ooo..............ooooo+...
..+oooo..............oooooo...
..+oooo..............oooooo...
..++ooo..............ooooo+...
..++ooo..............oooo++...
...+++oo............oooo++....
....+++++ooooooooooooo+++.....
......++++++.+++++.+++........
........+++...+++.............
.........oooooooooooo.........
.......o.ooooooooooooo.o......
......oo.oo#oooooooooo.oo.....
.....ooo.ooo#oo##ooooo.ooo....
.....o+o.oo#ooooooooo+.o+o....
.....+++.++ooooooooo++.+++....
.........++++++++++++.........
.........++++....++++.........
.........+ooo....ooo+.........""".split('\n')[1:]
FACES = {'open': ['##........', '.##.......', '..##......', '.##...####', '##....####'],
         'shut': ['..........', '#..#..#..#', '#..#..#..#', '.##....##.', '..........'],
         'ha':   ['.##....##.', '#..#..#..#', '..........', '..######..', '...####...'],
         'happy': ['..........', '.##....##.', '#..#..#..#', '#..#..#..#', '..........'],
         'wide': ['.##....##.', '####..####', '####..####', '####..####', '.##....##.'],
         'mad':  ['##......##', '.###..###.', '..##..##..', '..........', '..######..'],
         'yell': ['##......##', '.###..###.', '..######..', '..######..', '...####...']}
# raised arms, from row 10 on, after the official sheet's wave: paw, thick arm, joined to the shoulder. _ is the outline on the head
ARMS = {'1': ['..........', '..........', '..........', '__.__.....', 'oo_oo_....', 'ooooo__...', '+oooooo_..', '.+oooooo_.', '..+++oooo_', '.....++oo.', '......__..'],
        '2': ['__.__.....', 'oo_oo_....', 'ooooo_....', 'ooooo_....', '+oooo_....', '_ooooo_...', '_+oooo_...', '._+oooo_..', '.._+ooooo_', '....+oooo.', '......__..']}
def pet(face='open', look=0, arms='dd', up=0):
    """arms: d(own) or 1, 2 = raised, his right one (on the left) and his left one"""
    rows = [list(r + '.') for r in PET]
    for j, r in enumerate(FACES[face]):
        for i, c in enumerate(r):
            if c == '#': rows[9 + j][9 + i + look * 2] = '#'
    for side, a in enumerate(arms):
        if a == 'd': continue
        at = (lambda i: 30 - i) if side else (lambda i: i)
        for j in range(20, 25):
            for i in range(5, 9): rows[j][at(i)] = '.'
        for j, r in enumerate(ARMS[a]):
            for i, c in enumerate(r):
                if c != '.': rows[10 + j][at(i)] = c.replace('_', '.')
    out = np.zeros((36, 32), 'u1')
    for j, r in enumerate(rows):
        for i, c in enumerate(r): out[4 + j, 1 + i] = '.o+#'.index(c)
    return out[up:up + 32]

# the Gemini star, four pictures of a quarter turn. In its own colours they stay in their places: red above, yellow left, green
# below, blue middle and right. plain: colours 2 and 3 of palette 0, which its mood sets
ANCHORS = (('red', 0, -.95), ('yellow', -.95, 0), ('green', 0, .95))
BLUE = .45, .62, .12                                   # its middle, radius and half the edge's width
def star(turn=0, plain=False, size=15.6):
    out = np.zeros((32, 32), 'u1'); a = np.radians(turn); COLOURS = {'red': 0x16, 'yellow': 0x27, 'green': 0x1A, 'blue': 0x11}
    def inside(x, y, size):
        u, v = (x - 16) / size, (y - 16) / size; p, q = abs(u * np.cos(a) + v * np.sin(a)), abs(v * np.cos(a) - u * np.sin(a))
        return p ** .66 + q ** .66 <= 1.02
    for y in range(32):
        for x in range(32):
            if sum(inside(x + i, y + j, size) for i in (.17, .5, .83) for j in (.17, .5, .83)) < 5: continue
            if plain: out[y, x] = 3 if inside(x + .5, y + .5, size * .55) else 2; continue
            u, v = (x + .5 - 16) / size, (y + .5 - 16) / size; pal = PALETTES[STAR[(y >= 16) * 2 + (x >= 16)]]
            # blue is a disc with a dithered edge, the same in all four; beside it a quarter shows the nearest colour it has (below
            # left: no yellow, so the left arm is yellow above and green below, dithered too)
            d = np.hypot(u - BLUE[0], v) - BLUE[1]; odd = (x + y) % 2
            n = 'blue' if d < -BLUE[2] or d < BLUE[2] and odd else min((np.hypot(u - i, v - j), n) for n, i, j in ANCHORS if COLOURS[n] in pal)[1]
            if n == 'yellow' and y == 15 and odd: n = 'blue' if d < .1 else n
            out[y, x] = 1 + pal.index(COLOURS[n])
    return out
TURNS = [22.5 * k for k in range(4)]
# mood: frames a picture, its two colours (None: its own four)
MOODS = {'calm': (7, None), 'twirl': (3, None), 'cross': (5, (0x27, 0x37)), 'shouting': (2, (0x16, 0x27)), 'glaring': (9, (0x06, 0x16)),
         'giggling': (5, (0x28, 0x38)), 'laughing': (3, (0x28, 0x30)), 'spent': (8, (0x2A, 0x3A)), 'startled': (2, (0x21, 0x30))}

# what flies between them, 16 x 16: 1 red, 2 yellow
def mark(rows, up=0):
    out = np.zeros((16, 16), 'u1'); w = len(rows[0]); x, y = (16 - w) // 2, (16 - len(rows)) // 2 - up
    for j, r in enumerate(rows):
        for i, c in enumerate(r): out[y + j, x + i] = '.o#'.index(c)
    return out
MARKS = {
 'curse': ['..oo..oo....oo', 'oooooooooo..oo', '..oo..oo....oo', '..oo..oo....oo', 'oooooooooo..oo', '..oo..oo......', '..oo..oo....oo'],
 'burst': ['......#.......', '.#...##...#...', '..##.##.##....', '...######.....', '#####..#####..', '...######.....', '..##.##.##....', '.#...##...#...', '.....#........'],
 'swirl': ['...ooooooo....', '.ooo.....ooo..', 'oo...ooo...oo.', 'oo.oo...oo.oo.', 'oo.oo..ooo.oo.', 'oo..ooooo.oo..', '.oo......oo...', '..ooooooo.....'],
 'spark1': ['.......##.....', '......##......', '.....##.......', '#...#######..#', '##......##..##', '.##....##..##.', '......##......', '.....##.......'],
 'spark2': ['.....oo.......', '......oo......', '.oo....oo...oo', '..ooooooo..oo.', '....oo....oo..', '.....oo.......', '......oo......', '.......o......'],
 'ha1': ['##..##..####..', '##..##.##..##.', '######.######.', '##..##.##..##.', '##..##.##..##.'],
 'look': ['...##...', '..####..', '..####..', '..####..', '...##...', '...##...', '........', '...##...', '...##...']}

FRAMES = {
 'c': clawd(), 'c shut': clawd('shut'), 'c left': clawd(legs=1), 'c right': clawd(legs=2), 'c wide': clawd('wide'),
 'c yell1': clawd('mad', 1, 'mu', 2, 1), 'c yell2': clawd('mad', 1, 'um', 0, 2), 'c huff': clawd('open', 1), 'c huff2': clawd('shut', 1), 'c mad': clawd('mad', 1, 'dd'),
 'c ha1': clawd('ha', 0, 'mm'), 'c ha2': clawd('ha', 0, 'uu', 3, 1), 'c up1': clawd('open', 0, 'mu', 2), 'c up2': clawd('open', 0, 'mm'),  'c up3': clawd('ha', 0, 'mu', 2),
 'p': pet(), 'p shut': pet('shut'), 'p wide': pet('wide'),
 'p yell1': pet('yell', -1, '1d'), 'p yell2': pet('yell', -1, 'dd'), 'p yell3': pet('yell', 1, 'd1'), 'p yell4': pet('yell', 1, 'dd'), 'p left': pet('open', -1), 'p right': pet('open', 1),
 'p madl': pet('mad', -1), 'p madr': pet('mad', 1), 'p ha1': pet('ha'), 'p ha2': pet('ha', 0, 'dd', 2), 'p 1': pet('happy', 0, '1d'), 'p 2': pet('happy', 0, '2d'),
}
for n, r in MARKS.items():
    for side in '<>': FRAMES[f'{side} {n}'] = mark(flip(r) if side == '>' and n.startswith('spark') else r)
for side in '<>': FRAMES[side] = np.zeros((16, 16), 'u1'); FRAMES[f'{side} ha2'] = mark(MARKS['ha1'], 4)

# ---- sounds: channel and four APU registers; envelope, sweep and length counters play them. VOICE: the pitch varies
VOICE, P1, P2, TRI, NOISE = 0x80, 0, 4, 8, 12
SOUNDS = {
 'growl up': (VOICE | P1, 0x82, 0x9B, 0xC0, 0x19), 'growl down': (VOICE | P1, 0x42, 0x93, 0x80, 0x19), 'hmph': (P1, 0x83, 0x94, 0x40, 0x72),
 'chirp up': (VOICE | P2, 0x41, 0x9C, 0xA0, 0x18), 'chirp down': (VOICE | P2, 0x81, 0x94, 0x80, 0x18),
 'star shout': (VOICE | TRI, 0x12, 0, 0x60, 0x18), 'star growl': (TRI, 0x20, 0, 0x80, 0x1B), 'star giggle': (VOICE | TRI, 0x0C, 0, 0x40, 0x18), 'star twirl': (VOICE | TRI, 0x10, 0, 0x30, 0x18),
 'curse': (NOISE, 0x03, 0, 0x07, 0x18), 'burst': (NOISE, 0x04, 0, 0x0B, 0x18), 'zap': (NOISE, 0x01, 0, 0x84, 0x18), 'zap 2': (NOISE, 0x01, 0, 0x88, 0x18),
 'ha': (VOICE | P1, 0x81, 0x93, 0x40, 0x19), 'hee': (VOICE | P2, 0x41, 0x94, 0x80, 0x18), 'oh': (P1, 0x86, 0x08, 0x54, 0x20), 'oh 2': (P2, 0x86, 0x08, 0x3F, 0x20),
 'hi': (P1, 0x82, 0x9C, 0x10, 0x19), 'hello': (P2, 0x42, 0x9D, 0x80, 0x18)}
SOUND_OF = {'c yell1': 'growl up', 'c yell2': 'growl down', 'c huff2': 'hmph', 'p yell1': 'chirp up', 'p yell2': 'chirp down', 'p yell3': 'chirp up', 'p yell4': 'chirp down',
 'curse': 'curse', 'swirl': 'burst', 'burst': 'burst', 'spark1': 'zap', 'spark2': 'zap 2', '< look': 'oh', '> look': 'oh 2', 'c ha2': 'ha', 'p ha2': 'hee', 'c up1': 'hi', 'p 1': 'hello'}
MOOD_SOUND = {'shouting': 'star shout', 'glaring': 'star growl', 'giggling': 'star giggle', 'laughing': 'star giggle', 'twirl': 'star twirl'}
def sound(name): return SOUND_OF.get(name) or SOUND_OF.get(name[2:]) or MOOD_SOUND.get(name)
def number(name): return list(SOUNDS).index(name) + 1 if name else 0

# ---- the play: (frame, picture or mood of the star). Frames count from the end of the writing
def every(start, step, *names, times=1): return [(start + k * step, n) for k, n in enumerate(names * times)]
PLAY = [
 # in they come, already at it
 *every(8, 8, 'c yell1', 'c yell2', times=4), (10, 'p left'), (12, 'cross'), (14, '< curse'), (72, 'c huff'), (73, '<'),
 *every(78, 8, 'p yell1', 'p yell2', times=4), (80, '< swirl'), (108, '< burst'), (110, 'c huff2'), (118, 'c huff'), (142, 'p right'), (143, '<'),
 (148, 'shouting'), (151, '> curse'), (180, '> swirl'), (212, 'cross'), (214, '>'),
 *every(216, 8, 'p yell3', 'p yell4', times=3), (218, '> burst'), (264, 'p left'), (265, '>'),
 # all at once
 *every(268, 9, 'c yell1', 'c yell2', times=4), *every(270, 9, 'p yell1', 'p yell2', 'p yell3', 'p yell4', times=2), (272, 'shouting'),
 *every(274, 18, '< curse', '< burst', times=2), *every(278, 18, '> swirl', '> curse', times=2),
 # silence; the stare
 (344, 'c mad'), (346, 'p madl'), (348, 'glaring'), (350, '<'), (351, '>'),
 *every(376, 6, '< spark1', '< spark2', times=5), (436, '<'), (438, 'p madr'), *every(444, 6, '> spark1', '> spark2', times=5), (504, '>'), (506, 'p madl'),
 # it cannot be kept up
 (548, 'p shut'), (566, 'c huff2'), (572, 'giggling'),
 *every(584, 9, 'p ha1', 'p ha2', times=10), *every(596, 9, 'c ha1', 'c ha2', times=9), (602, 'laughing'),
 *every(598, 14, '< ha1', '< ha2', times=5), *every(605, 14, '> ha1', '> ha2', times=5), (738, '<'), (745, '>'), (750, 'spent'), (764, 'p'), (762, 'c'),
 # oh: somebody is there
 (786, 'c wide'), (788, '< look'), (806, 'p wide'), (812, 'startled'), (814, '> look'), (846, '<'), (847, '>'), (852, 'c'), (856, 'p'), (862, 'calm')]
START = 880                                             # from here on, again and again
LOOP = 420
WAVES = [*every(0, 12, 'c up1', 'c up2', times=6), *every(4, 12, 'p 1', 'p 2', times=6), (8, 'twirl'), (146, 'c'), (150, 'p'), (154, 'calm'),
         (190, 'c shut'), (198, 'c'), (214, 'p shut'), (222, 'p'),
         *every(262, 10, 'c left', 'c right', times=4), (342, 'c'), (300, 'twirl'), (336, 'calm'), (330, 'p shut'), (338, 'p'), (370, 'c shut'), (378, 'c')]
SLOW, WAIT = 3, 60                                      # frames a column of the line takes to write; the pause before


def cut(img):
    """-> 8 x 8 tiles of a picture, as bytes"""
    h, w = img.shape
    return [[pack(img[y:y + 8, x:x + 8]) for x in range(0, w, 8)] for y in range(0, h, 8)]
def pack(t): return np.packbits(t & 1, axis=1).tobytes() + np.packbits(t >> 1, axis=1).tobytes()

SIZE = 14
def write_text(font):
    """whole pixels, so that a letter looks the same each time"""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(font, SIZE); out = np.zeros((32, 256), 'u1'); wide = lambda c: 5 if c == ' ' else round(f.getlength(c))
    for n, t in enumerate(LINES):
        im = Image.new('1', (256, 40)); d = ImageDraw.Draw(im); d.fontmode = '1'; x = (256 - sum(map(wide, t))) // 2
        for c in t: d.text((x, 3 * (c == "'")), c, font=f, fill=1); x += wide(c)        # the font's apostrophe floats: 3 pixels down
        a = np.array(im); top = np.nonzero(a.any(1))[0][0]; assert not a[top + 16:].any(); out[n * 16:n * 16 + 16] = a[top:top + 16]
    TEXT.write_text('\n'.join(''.join('.#'[int(v)] for v in r) for r in out) + '\n')

def text(): return np.array([[c == '#' for c in r] for r in TEXT.read_text().split()], 'u1')

def squeeze(t):
    """a tile as Load wants it: per plane a bit for each row that differs from the one above, then those rows"""
    out = b''
    for p in (t[:8], t[8:]):
        m, rows, last = 0, b'', 0
        for v in p: m = m * 2 + (v != last); rows += bytes([v]) if v != last else b''; last = v
        out += bytes([m]) + rows
    return out

def spread(events):
    """one thing a frame -> {frame: name}"""
    out = {}
    for t, n in sorted(events, key=lambda e: e[0]):
        while t in out: t += 1
        out[t] = n
    return out

class Play:
    """script, picture tables and graphics pages"""
    def __init__(self):
        own, plain = ([cut(star(t, p)) for t in TURNS] for p in (False, True)); ids = {(bytes(16),) * 2: 0}; self.star = []
        for a, b in zip(own, plain):
            for r, q in zip(a, b): self.star += [ids.setdefault(k, len(ids) + 127) for k in zip(r, q)]
        assert bytes(16) not in {k[1] for k in ids if k != (bytes(16),) * 2}
        pairs = [k for k in ids if ids[k]]; self.stars = [[k[0] for k in pairs], [k[1] for k in pairs]]     # own colours, plain
        self.first = 128 + len(pairs); self.pages, self.pictures, self.shown = [], {}, {}; self.own = False; self.last = {}
        self.head = self.script(spread(PLAY), START); here = dict(self.shown), len(self.pages)
        self.again = self.script(spread(WAVES), LOOP, True)
        assert here == (dict(self.shown), len(self.pages)), 'the waving has to fit one page and end as it begins'

    def script(self, events, length, loop=False):
        out, times = [], sorted(events); assert times[-1] < length
        gaps = [b - a for a, b in zip(times, times[1:] + [length + (times[0] if loop else min(spread(WAVES)))])]
        for t, gap in zip(times, gaps):
            n = events[t]
            if n in MOODS:
                speed, colours = MOODS[n]; own = colours is None
                if own != self.own: self.own = own; out += self.turn()
                q = STAR if own else (0,) * 4; pal = colours or PALETTES[0][1:]
                out.append(('mood', speed, *pal, 3 << 0 | q[0] << 2 | q[2] << 6, q[1] | q[3] << 4, number(sound(n)), gap))
            else:
                p = [t for r in cut(FRAMES[n]) for t in r]; page = self.pages[-1] if self.pages else None
                if page is None or not self.room(page, p):
                    self.shown.pop(n[0], None); out += self.turn(); page = self.pages[-1]; assert self.room(page, p), n
                for t_ in p:
                    if any(t_) and t_ not in page['at']: 
                        free = set(range(self.first, 256)) - set(page['at'].values()); page['at'][t_] = self.last.get(t_) if self.last.get(t_) in free else min(free - set(self.last.values()) or free)
                        self.last.setdefault(t_, page['at'][t_])
                key = n[0], tuple(page['at'].get(t_, 0) for t_ in p), sound(n); self.shown      # the same numbers can be another drawing on another page
                self.shown[n[0]] = p
                self.pictures.setdefault(key, len(self.pictures)); out.append(('picture', key, gap))
        for g in gaps: assert 0 < g < 256
        return out

    def room(self, page, p): return len(set(page['at']) | {t for t in p if any(t)}) <= 256 - self.first
    def turn(self):
        """a new page; what stands on the screen keeps its numbers"""
        old = self.pages[-1]['at'] if self.pages else {}
        keep = {t: old[t] for p in self.shown.values() for t in p if any(t)}; self.pages.append(dict(own=self.own, at=keep))
        return [('page', len(self.pages) - 1)]

def build(rom):
    """-> [(offset in the ROM, bytes)]"""
    play = Play(); line = cut(text()); free = [t for t in range(128) if t not in LETTERS]; low = {}
    for r in line:
        for t in r:
            if any(t) and t not in low: low[t] = free[len(low)]
    # the art, each run of tiles once: (page's unit, first tile, tiles)
    runs, streams = [], {}
    def add(name, unit, first, tiles): streams.setdefault(name, tiles); runs.append((name, unit, first))
    def by_number(unit, at):
        items = sorted((n, t) for t, n in at.items())
        while items:
            k = 1
            while k < len(items) and items[k][0] == items[0][0] + k: k += 1
            add(tuple(t for _, t in items[:k]), unit, items[0][0], [t for _, t in items[:k]]); del items[:k]
    by_number(2, low); assert len(play.pages) <= len(PAGES), len(play.pages)
    for unit, p in zip(PAGES, play.pages):
        add('own' if p['own'] else 'plain', unit, 128, play.stars[0 if p['own'] else 1]); by_number(unit, p['at'])
    holes = [list(h) for h in ROOM]; out = []
    for b, a, n in ROOM: assert not any(rom[b * 8192 + a - 0xA000:][:n]), f'${b:02X}:${a:04X} is in use'
    def put(b, a, data): out.append((b * 8192 + a - 0xA000, bytes(data)))
    places = {}
    for name, tiles in sorted(streams.items(), key=lambda s: -len(s[1])):
        parts, todo = [], [squeeze(t) for t in tiles]
        while todo:
            fits = lambda h: next((k for k in range(len(todo), 0, -1) if sum(map(len, todo[:k])) <= h[2]), 0)
            whole = [h for h in holes if fits(h) == len(todo)]; h = min(whole, key=lambda h: h[2]) if whole else max(holes, key=lambda h: h[2])
            k = min(fits(h), 255); assert k, 'no room left'; data = b''.join(todo[:k]); put(h[0], h[1], data); parts.append((h[0], h[1], k))
            h[1] += len(data); h[2] -= len(data); del todo[:k]
        places[name] = parts
    pieces = []
    for name, unit, first in runs:
        for b, a, k in places[name]: pieces += [b, a & 255, a >> 8, k, unit, first]; first += k
    # tables. Pictures: Clawd's, the pet's, marks left, marks right
    order = sorted(play.pictures, key=lambda k: ('cp<>'.index(k[0]), play.pictures[k])); count = [sum(k[0] in g for k in order) for g in ('c', 'cp', 'cp<')]
    assert len(order) < 0xFD; code = {k: i for i, k in enumerate(order)}
    def lower(events):
        o = []
        for e in events:
            if e[0] == 'page': o += [0xFF, PAGES[e[1]], 0]
            elif e[0] == 'mood': o += [0xFE, *e[1:]]
            else: o += [code[e[1]], e[2]]
        return o
    pen, second = [], None
    for n in range(2):
        rows = [[low.get(t, 0) for t in r] for r in line[n * 2:n * 2 + 2]]; used = [c for c in range(32) if any(r[c] for r in rows)]
        if n: second = len(pen) // 3
        for c in range(used[0], used[-1] + 1): pen += [((TOP + n * 2) * 32 + c) & 255, *(r[c] for r in rows)]
    attributes = [0] * 8; q = np.zeros((4, 16), int)
    for c, v in ((COLUMN, 1), (COLUMN + 8, 2)): q[:, c // 2:c // 2 + 2] = v
    for c in (COLUMN + 4, COLUMN + 6, COLUMN + 12, COLUMN + 14): q[0, c // 2] = 3
    attributes = [int(q[0, i * 2] | q[0, i * 2 + 1] << 2 | q[1, i * 2] << 4 | q[1, i * 2 + 1] << 6) for i in range(8)]
    def tables(path, *parts):
        asm = ['; generated by tools/ai_thanks.py']
        for n, d in parts: asm += [n + ':', *('  db ' + ','.join(f'${v:02X}' for v in d[i:i + 16]) for i in range(0, len(d), 16))]
        path.write_text('\n'.join(asm) + '\n')
    tables(GEN, ('Lines', pen), ('Star', play.star), ('Figures', [v for k in order if k[0] in 'cp' for v in k[1]]), ('Marks', [v for k in order if k[0] in '<>' for v in k[1]]),
           ('SoundOf', [number(k[2]) for k in order]), ('Script', lower(play.head)), ('Again', lower(play.again) + [0xFD]))
    tables(GEN.with_name('ai_thanks_load.asm'), ('Attributes', attributes), ('Colours', [v for p in PALETTES for v in (0x0F, *p)]), ('Pieces', pieces + [0]))
    tables(GEN.with_name('ai_thanks_sounds.asm'), ('Sounds', [v for d in SOUNDS.values() for v in d]))
    defines = dict(SLOW=SLOW, WAIT=WAIT, COLUMNS=len(pen) // 3, LINE2=second, AT=FIGURES * 32 + COLUMN & 255, PETS=count[0], MARKS=count[1], RIGHT=count[2], PAGE=PAGES[0])
    # assembled into a copy, twice (the first run tells how long the loading part is); then cut into chunks
    top = HERE / 'build/ai_thanks_top.asm'; tmp = HERE / 'build/ai_thanks.tmp'; more = 0
    for _ in range(2):
        tmp.write_bytes(bytes(16) + bytes(rom[:0x1C * 8192])); bank = bytearray(tmp.read_bytes()); bank[16:16 + 16384] = bytes(16384); tmp.write_bytes(bank)
        top.write_text('arch nes.cpu\nheader\nbanksize $2000\n' + ''.join(f'define AI_{k} {v}\n' for k, v in dict(defines, SECOND=more).items()) + f'incsrc ../hack/{ASM.name}\n')
        r = subprocess.run([HERE / 'tools/bin/xkas', '-o', tmp, '-e', tmp.with_suffix('.sym'), top.name], capture_output=True, text=True, cwd=HERE / 'build'); msg = r.stdout + r.stderr
        assert r.returncode == 0 and 'error' not in msg, msg
        new = tmp.read_bytes()[16:]; images = [new[i * 8192:i * 8192 + 0x780].rstrip(b'\0') + b'\0' for i in (1, 0)]; more = 3 * -(-len(images[0]) // CHUNK) + 1
    table = b''
    for image in images:
        for i in range(0, len(image), CHUNK):
            d = image[i:i + CHUNK]; h = min((h for h in holes if h[2] >= CHUNK), key=lambda h: h[2]); put(h[0], h[1], d)      # (the last one copies a little more than it needs)
            table += bytes([h[0], h[1] & 255, h[1] >> 8]); h[1] += len(d); h[2] -= len(d)
        table += b'\0'
    assert table[more - 1] == 0 and len(table) <= 60; assert not any(rom[0x1B * 8192 + 0x1656:0x1B * 8192 + 0x1798]), '$1B:$9656 is in use'
    part = bytearray(new[0x1B * 8192:]); at = part.index(bytes(60), 0x1656); part[at:at + len(table)] = table
    for a, n in ((0x4A8, 3), (0x64E, 3), (0x1656, 0x1798 - 0x1656)): out.append((0x1B * 8192 + a, bytes(part[a:a + n])))
    print(f'AI thanks: {len(low)} tiles of writing, {len(play.pages)} pages, {len(order)} pictures, {len(play.stars[0])} star tiles; RAM {len(images[0])}, then {len(images[1])} bytes; '
          f'{sum(len(squeeze(t)) for s in streams.values() for t in s)} bytes of art in {len(pieces) // 6} pieces, {sum(h[2] for h in holes)} left')
    return out

def main(path):
    data = bytearray(Path(path).read_bytes())
    for a, b in build(data[16:]): data[16 + a:16 + a + len(b)] = b
    Path(path).write_bytes(bytes(data))

def preview(path):
    from PIL import Image, ImageDraw
    from nes_palette import MESEN
    names = [n for n in FRAMES if n[0] != '>']; S = 3; out = Image.new('RGB', (10 * 110, 210 + (len(names) // 10 + 1) * 112), (60, 0, 60)); d = ImageDraw.Draw(out); rgb = np.array(MESEN, 'u1')
    out.paste(Image.fromarray(rgb[np.where(text(), 0x20, 0x0F)]).resize((1024, 128), 0), (8, 0))
    lut = np.array([[0x0F, *p] for p in PALETTES])
    for k, t in enumerate(TURNS): FRAMES[f's {k}'], FRAMES[f'z {k}'] = star(t), star(t, True)
    names += [n for n in FRAMES if n[0] in 'sz']; lut = np.concatenate([lut, [[0x0F, 0x20, 0x16, 0x27]]])
    for i, n in enumerate(names):
        img = FRAMES[n]; h, w = img.shape; q = np.array(dict(c=CLAUDE, p=CODEX, s=STAR, z=(4,) * 4).get(n[0], (3,) * 4)).reshape(2, 2)
        q = np.repeat(np.repeat(q, 16, 0), 16, 1)[:h, :w]; x, y = 6 + i % 10 * 110, 200 + i // 10 * 112
        out.paste(Image.fromarray(rgb[lut[q, img]]).resize((w * S, h * S), 0), (x, y)); d.text((x, y + 97), n, fill=(255, 255, 0))
    out.save(path)

if __name__ == '__main__':
    sys.path.insert(0, str(HERE / 'tools')); a = sys.argv[1:]
    if a[:1] == ['--text']: write_text(a[1])
    elif a[:1] == ['--preview']: preview(a[1])
    else: main(a[0])
