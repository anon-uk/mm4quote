"""The data centre's sprites. The enemies are one family, sizes of the same subagent: a dome, a black visor with lit eyes, limbs with joints.
Every one is built from both of the stage's sprite palettes and looks to the left. Pixels:
  . clear   cool palette: k black, b blue, w white   warm palette: r red, o orange, g green
A cell of 8 x 8 with colours of both becomes two hardware sprites (tools/datacenter_stage.py, Sheet.cut)."""
import numpy as np
COOL, WARM = 0, 3
KEY = '.kbwrogGOR'                                       # G O R: a light on a visor, with black under it: all looks then share the visor's tiles
def rows(t): return np.array([[KEY.index(c) for c in r] for r in t.split()], 'u1')
def mir(t):
    """a drawing's left half -> the whole"""
    a = rows(t); return np.hstack([a, a[:, ::-1]])
def over(a, x, y, t, flip=False):
    """a changed copy: '.' leaves, '_' clears"""
    a = a.copy()
    for j, r in enumerate(t.split()):
        for i, c in enumerate(r[::-1] if flip else r):
            if c != '.': a[y + j, x + i] = 0 if c == '_' else KEY.index(c)
    return a
def assemble(parts, w, h):
    """[(picture, x, y)], front first -> one picture"""
    o = np.zeros((h, w), 'u1')
    for m, x, y in parts[::-1]: c = o[y:y + m.shape[0], x:x + m.shape[1]]; m = m[:c.shape[0], :c.shape[1]]; c[m > 0] = m[m > 0]
    return o

# ---- Runner, 16 x 16, blue: the smallest. Two legs with knees and boots under a dome
RUNNER = """
......kook......
.......kk.......
....kkkkkkkk....
...kwwbbbbbbk...
..kwwbbbbbbbbk..
.kkwbbbbbbbbbbk.
.kkkkkkkkkkbbbk.
.kGkkkGkkkkkbbk.
.kGkkkGkkkkkbbk.
.kkkkkkkkkkbbbk.
..kbbbbbbbbbbk..
...kkkkkkkkkk...
"""
STEPS = ["""
...kbbkkkkbbk...
..kbbk....kbbk..
..kook....kook..
.kkkkk....kkkkk.
""", """
....kbbkkbbk....
....kbbk.kbook..
...koook.kkook..
...kkkkk..kkk...
"""]
def runner(step=0, look='open'):
    a = rows(RUNNER)
    if look == 'blink': a = over(a, 2, 7, 'kkkkk GkkkG')
    if look == 'wide': a = over(over(a, 2, 6, 'GGkkGG GGkkGG GGkkGG'), 8, 0, 'rr')
    if look == 'tired': a = over(a, 2, 7, 'kkkkkk GGkkGG')
    return np.vstack([a, rows(STEPS[step])])

# ---- Crawler, 24 x 16, green: a spider. A round body between four arched legs: out of its side, up to the knee, down to the foot.
# Under the ceiling the legs are upside down, the face is not
CRAWLER = mir("""
..kkkk
.kwggg
kwgggg
kwgggg
kkkkkk
kkOOkk
kkOkkk
kkkkkk
.kgggg
..kkkk
""")
LEGS = [rows("""
........
..kkk...
.kwwbk..
.kwkbbk.
kwbkkbbk
kwbk.kbb
kbk...kk
kbk.kkkk
kbk.kwbb
kbkkwbkk
kbkkwbk.
kbkkbk..
kwk.kbk.
kwk.kbk.
kk..kwwk
....kkkk
"""), rows("""
...kkk..
..kwwbk.
.kwbkbbk
.kwbkkbb
.kbk..kb
.kbk...k
..kbk...
..kbkkkk
..kbkkbb
..kbkwbk
..kbkwbk
..kbkbk.
..kwkbk.
.kwwkbk.
.kkkkwwk
....kkkk
""")]
def crawler_parts(f=0, eye='open', hang=True):
    b = CRAWLER
    if eye == 'shut': b = over(b, 2, 5, 'kkkkkkkk OOkkkkOO')
    if eye == 'wide': b = over(b, 2, 4, 'OOkkkkOO OOkkkkOO OOkkkkOO')
    legs = [(LEGS[f], 0), (LEGS[1 - f][:, ::-1], 16)]
    return [(b, 6, 5 if hang else 3), *[(m[::-1] if hang else m, x, 0) for m, x in legs]]
def crawler(*a, **k): return assemble(crawler_parts(*a, **k), 24, 16)

# ---- Scout, 24 x 16, white: a flying eye; mast and rotor on top, under its belly two claws around the packet it will drop
SCOUT = """
........................
...........kk...........
..........kbbk..........
........kkkkkkkk........
......kkwwwwwwwwkk......
.....kwwwwwwwwwwbbk.....
.....kkkkkkkkkwwwbk.....
....kkkGGGGGkkkwwbbk....
....kkGGkkkGGkkwwbbk....
....kkGGkwkGGkkwwbbk....
....kkkGGGGGkkkwwbbk....
.....kkkkkkkkkwwbbk.....
.....kbwwwwwwwwbbbk.....
......kkbbbbbbbbkk......
......kkkkkkkkkkkk......
.....kook......kook.....
....kook........kook....
....kok..........kok....
.....kok........kok.....
"""
def scout(f=0, lit=False):
    return assemble(scout_parts(f, lit), 24, 24)
def scout_parts(f=0, lit=False): return [(scout_body(f, lit), 0, 0), *([] if lit else [(packet(), 8, 15)])]     # lit: it has let go
def scout_body(f=0, lit=False):
    a = over(rows(SCOUT), 2 if f == 0 else 6, 0, 'wwwwwwwwbbwwwwwwwwww' if f == 0 else 'bbbbbwwbbbbb')
    if lit: a = over(a, 6, 7, 'kGGGGGk GGGGGGG GGwwwGG kGGGGGk')
    return a

# ---- Guard, 24 x 28, red: tall and hooded. Its arm holds a page in front of it by the edge
GUARD = """
............kk..........
...........kook.........
..........kkkkkkk.......
.........krorrrrrk......
........krorrrrrrrk.....
........krorrrrrrrk.....
.......kkkkkkkkkrrk.....
.......kwwkkwwkkrrk.....
.......kwwkkwwkkrrk.....
.......kkkkkkkkkrrk.....
........krrrrrrrrrk.....
.........kkkkkkkkk......
........krorrrrrrrk.....
.......krorrrrrrrrrk....
.......krorrrrrrrrrk....
.......krorrrrrrrrrk....
.......krrrrrrrrrrrk....
.......krrrrrrrrrrrk....
.......krrrrrrrrrrrk....
.......kkkkkkkkkkkkk....
.......kbbbbooobbbbk....
.......krrrrrkrrrrrk....
.......krrrrkkkrrrrk....
.......kbbbk...kbbbk....
.......kbbbk...kbbbk....
......kwbbbbk.kwbbbbk...
......kbbbbbk.kbbbbbk...
......kkkkkkk.kkkkkkk...
"""
ARM_HOLD = rows("""
......kkkkk.
.....koooook
.....koooork
kkkk.kooorrk
kwwkkkorrrk.
kwwbbbbkkk..
kwwbbbbbk...
kkkkkkkkk...
""")
ARM_THROW = rows("""
.............kkkkk..
............koooook.
.kk.kk......koooork.
kwwkwwkkkkkkkooorrk.
kwwwwbbbbbbbbkorrk..
.kwwwbbbbbbbbbkkk...
..kwwkkkkkkkkk......
...kk...............
""")
SHIELD = rows("""
kkkkkkkkkkk
kwwwwwwwwbk
kwkkkkkkkbk
kwkwwwwwkbk
kwkbwwwbkbk
kwkwbwbwkbk
kwkwwbwwkbk
kwkwbwbwkbk
kwkbwwwbkbk
kwkwwwwwkbk
kwkooowwkbk
kwkwwwwwkbk
kwkoooookbk
kwkwwwwwkbk
kwkkkkkkkbk
kwbbbbbbbbk
kkkkkkkkkkk
""")
def reviewer_parts(open_=False): return [(ARM_THROW, 0, 12), (rows(GUARD), 0, 0)] if open_ else [(ARM_HOLD, 8, 12), (SHIELD, 0, 9), (rows(GUARD), 0, 0)]
def guard_parts(open_=False): return [(reviewer(open_), 0, 0)]                       # whole: arm, shield and body share their sprites
def reviewer(*a): return assemble(reviewer_parts(*a), 24, 28)

# ---- Fork Rack, 24 x 32, steel and black: a server cabinet on casters with a face in its middle bay; the bay's shutter goes up
RACK = """
.kkkkkkkkkkk
kwwwwwwwwwww
kwbbbbbbbbbb
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbbbbbbbbbb
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbbbbbbbbbb
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbbbbbbbbbb
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbkkkkkkkkk
kwbbbbbbbbbb
kkkkkkkkkkkk
..kbbk......
.kkwwkk.....
.kwkkbk.....
..kkkk......
"""
def rack_parts(state=0):
    """0 asleep, 1 its lamps run, 2 open: a Runner's eyes inside. Lamps and face lie on the cabinet's black, one row of two sprites each"""
    lamp = {0: 'gg.g......o.gg..', 1: 'gggggggggggggg..', 2: 'rr.r......r.rr..'}[state]
    face = {0: '..gg........gg.. ..gg........gg.. ................ ................ ....gggggggg....', 1: '..g..........g.. ..gg........gg.. ..gg........gg.. ................ ....gggggggg.... .....gggggg.....',
            2: 'oooooooooooooooo ................ oooooooooooooooo ................ ................ ....gg....gg.... ....gg....gg.... ....gg....gg....'}[state]
    return [(rows(lamp), 5, 4), (rows(lamp), 5, 20), (rows(lamp), 5, 24), (rows(face), 4, 10 if state < 2 else 8), (mir(RACK), 0, 0)]
def rack(state=0): return assemble(rack_parts(state), 24, 32)

# ---- Cooler, 32 x 32, orange: the big brother. Its chest is a fan; shoulders, piston arms, hammers for fists.
# Head, chest and feet are 16 wide and the arms 8 each, so no line needs more than 8 sprites
C_HEAD = mir("""
..kkkkkk
.kwooooo
kwoooooo
kkkkkkkk
kkkGGGkk
kkkGGGkk
krrrrrrr
.kkkkkkk
""")
C_FEET = mir("""
.kbbk...
.kbbk...
kkkkkk..
kwwbbbk.
kbbbbbk.
kkkkkkk.
""")
def chest(f):
    """16 x 16: an orange frame around a fan of four blades, turned by an eighth in picture 1"""
    y, x = np.mgrid[:16, :16] - 7.5; r = np.hypot(x, y); t = (np.arctan2(y, x) / (np.pi / 2) + f / 2) % 1
    o = np.full((16, 16), KEY.index('o'), 'u1'); o[0] = o[:, 0] = KEY.index('o'); o[-1] = o[-2, 1:-1] = KEY.index('r')
    o[r < 8.1] = 1; o[(r < 7.6) & (r > 6.5)] = 2; b = (r < 5.8) & (t < .56); o[b] = 3; o[b & (t > .36)] = 2; o[r < 2] = 1; o[r < 1] = 3; return o
SHOULDER = rows('..ooooo. .oooooor oooooorr oooooorr ooooorrr .orrrrr. ..rrrr..')
PISTON = rows('.kwbk. .kwbk. .kwbk. .kwbk. .kwbk. .kwbk. .kwbk. .kwbk.')
HAMMER = rows('.kkkkkk. kwwwwwbk kwbbbbbk kwbbbbbk kbbbbbbk kkkkkkkk kbwbwbwk .kkkkkk.')
def heavy_parts(fan=0, arms='down', eyes='open', step=0):
    """[(picture, x, y)], front first. Arms hang from the shoulders at y 11: down, up (fists over the head), slam (fists on the floor)"""
    h = C_HEAD
    if eyes == 'shut': h = over(h, 3, 4, 'kkkkkkkkkk GGGkkkkGGG')
    if eyes == 'mad': h = over(h, 3, 4, 'GkkkkkkkkG GGGkkkkGGG')
    feet = [(C_FEET[:, :8], 8, 26), (C_FEET[1:, 8:] if step else C_FEET[:, 8:], 16, 26)]
    y, q = {'down': (17, 20), 'up': (3, 0), 'slam': (17, 24)}[arms]; m = HAMMER if arms != 'up' else HAMMER[::-1]
    out = [(h, 8, 3), (chest(fan), 8, 10), *feet]
    for x, k in ((0, 1), (24, -1)): out += [(SHOULDER[:, ::k], x, 11), (m[:, ::k], x, q), (PISTON, x + 1, y)]
    return out
def heavy(*a, **k): return assemble(heavy_parts(*a, **k), 32, 32)

# ---- Cable, 40 x 24, striped: a patch cord that flies; its plug is a head with the family's visor
PLUG = rows("""
.....kkkkk......
....kwwwbbk.....
..kkkkkkkkkkkk..
.kwwwwwwwwwwbbk.
kwkkkkkkkkwwbbbk
kwkGGkkGGkkwbbbk
kwkGGkkGGkkwbbbk
kwkkkkkkkkwwbbbk
kwwwwwwwwwwbbbbk
.kbbbbbbbbbbbbk.
..kkkkkkkkkkkk..
""")
LINK = [rows('..kkkk.. .kwwbbk. kwbbbbbk kwbbbbbk kbbbbbbk kbbbbbbk .kbbbbk. ..kkkk..'), rows('..kkkk.. .kwwwwk. kwwwwwbk kwwwwwbk kwwwwwbk kwwwwbbk .kbbbbk. ..kkkk..')]
TAIL = rows('kkkkk... kwwwkkkk kwbbkwwk kwbbkkkk kbbbkwwk kkkkkkkk')
def swing(k, f): return int(round(4.5 * np.sin(k * .85 - f * np.pi / 2) * min(1, k / 2)))
def chain_parts(f=0): return [(over(PLUG, 3, 5, 'kkkkkk GGkkGG') if f == 3 else PLUG, 0, 7), *[(LINK[k % 2], 7 + k * 6, 9 + swing(k, f)) for k in range(1, 4)], (TAIL, 31, 10 + swing(4, f))]
def chain(f=0): return assemble(chain_parts(f), 40, 25)

# ---- what they throw, and the cache block
def packet(): return rows('..kkkk.. .kwwbbk. kwbbbbbk kwbggbbk kbbggbbk kbbbbbbk .kbbbbk. ..kkkk..')
def page(): return rows('kkkkkk.. kwwwwkk. kwbbwwbk kwwwwwwk kwbbbbwk kwwwwwwk kwbbwwwk kkkkkkkk')
def surge(f=0): return rows(('...o.... ..oo..o. o.og.oo. ooggogo. .oggogoo oggwwggo ogwwwwgg ggwwwwgo', '.o...... .oo..o.. ..og.ooo .oogoggo oogggog. ogggwggo ggwwwwgo ogwwwwgg')[f])
def cache():
    q = rows('kkkkkkkk kwwwwwww kwbbbbbb kwbkkkkk kwbkkkkk kwbkkggk kwbkkggk kwbkkkkk'); q = np.hstack([q, q[:, ::-1]]); return np.vstack([q, q[::-1]])

# ---- the agents. Clawd and Codex: 1-3 dark/middle/light of the agent's own palette, 7 black (Mega Man's outline palette)
def clawd(eyes='open', pose='stand', step=None):
    """24 x 16: the crab of Claude Code's start screen, lit"""
    a_ = np.zeros((16, 24), 'u1'); top, h = {'stand': (0, 12), 'low': (4, 9), 'jump': (0, 11), 'run': (1, 11)}[pose]; x, w = (3, 18) if pose != 'low' else (2, 20)
    b = a_[top:top + h, x:x + w]; b[:] = 2; b[0] = 3; b[1, 0:2] = b[2, 0:1] = 3; b[-1] = 1; b[1:, -1] = 1; b[-2, 3:] = 1
    a = top + {'stand': 4, 'low': 3, 'jump': 0, 'run': 3}[pose]
    for q, s in ((0, 0), (21, 1)): a_[a:a + 4, q:q + 3] = 2; a_[a, q:q + 3] = 3; a_[a + 3, q:q + 3] = 1; a_[a:a + 4, q + 2 if s else q] = 1 if s else 3; a_[a, q] = 3
    y = top + h
    for i, lx in enumerate({'stand': (4, 8, 14, 18), 'low': (3, 8, 14, 19), 'jump': (5, 9, 13, 17), 'run': (4, 8, 14, 18)}[pose]):
        n = {'stand': 4, 'low': 3, 'jump': 3, 'run': 4 if step is None or (i + step) % 2 else 2}[pose]; a_[y:y + n, lx] = 2; a_[y:y + n, lx + 1] = 1
    y = top + (3 if pose != 'low' else 2)
    for q, m in ((4, 0), (13, 1)):                       # towards the left
        if eyes == 'open': a_[y:y + 4, q + 1:q + 3] = 7
        if eyes == 'shut': a_[y + 3, q:q + 3] = 7
        if eyes == 'mad':
            for j, r in enumerate(('#...', '###.', '.###', '..##')):
                for i, c in enumerate(r[::-1] if m else r):
                    if c == '#': a_[y + j, q - m + i] = 7
    return a_
# Codex, 24 x 24: 1-3 dark/middle/light of its palette, k = 7 black. Body, arms and legs are parts, like the enemies'
CK = '.nbw...k'
def low(t): return np.array([[CK.index(c) for c in r] for r in t.split()], 'u1')
CX_HEAD = low("""
......nnnnn.nnnn........
....nnbbbbbnbbbbnnn.....
...nbwwwbbbbwwbbbbbn....
..nbwwbbbbbbbbbbbbbbnn..
.nbwbbbbbbbbbbbbbbbbbbn.
.nbbkkkkkkkkkkkkkkkbbbn.
nbbkkkkkkkkkkkkkkkkkbbbn
nbbkkkkkkkkkkkkkkkkkbbbn
nbbkkkkkkkkkkkkkkkkkbbbn
nbbkkkkkkkkkkkkkkkkkbbbn
nbbkkkkkkkkkkkkkkkkkbbn.
.nbbkkkkkkkkkkkkkkkbbn..
.nbbbbbbbbbbbbbbbbbbbn..
..nnnnnnnnnnnnnnnnnnn...
""")
CX_HEAD[:, 19][CX_HEAD[:, 19] == 7] = 2                  # the visor is 16 wide: two sprites a line, five for the whole of Codex
CX_BODY = {'stand': low('nbbbbbbbbn nwbbbbbbbn nwbbbbbbbn nbbbbbbbbn nbbbbbbbbn nbbnnnnbbn nbbn..nbbn nwwn..nwwn nnnn..nnnn'),
           'low': low('..nbbbbbbbbn.. .nbbbbbbbbbbn. nbbbnnnnnnbbbn nwwwn....nwwwn nnnnn....nnnnn'),
           'jump': low('...nbbbbbbbbn... ...nwbbbbbbbn... ...nwbbbbbbbn... ..nbbbbbbbbbbn.. .nbbbnnnnnnbbbn. nbbnn......nnbbn nwwn........nwwn .nn..........nn.')}
CX_BODY['throw'] = CX_BODY['stand']
CX_ARM = {'hang': low('..nnnn .nbbbn nbbbn. nbbn.. nwwn.. nwwn.. .nn...'), 'bent': low('.nnnnn nbbbbn nbbn.. .nwwn. .nwwn. ..nn..'), 'out': low('.nnn.... nwwwnnnn nwwbbbbb nwwbbbbb .nnnnnnn'), 'far': low('.nn........ nwwnnnnnnn. nwwbbbbbbbn nwwbbbbbbbn .nnnnnnnnn.')}
CX_FACE = {'open': 'w......... .w........ ..w....... .w...wwww. w.........', 'blink': 'w......... .w........ ..w....... .w........ w.........', 'mad': 'ww......ww .www..www. ..ww..ww.. .......... ...wwww...',
           'happy': '.ww....ww. w..w..w..w w..w..w..w .......... ...wwww...'}
def codex(face='open', pose='stand'):
    h = CX_HEAD.copy(); b = CX_BODY[pose]; top = 24 - len(b) - 13
    for j, r in enumerate(CX_FACE[face].split()):
        for i, c in enumerate(r):
            if c == 'w': h[6 + j, 13 - i] = 3             # it looks to the left, like every picture
    arms = {'stand': [('hang', 3, 0, 0), ('hang', 15, 0, 1)], 'low': [('bent', 1, -1, 0), ('bent', 17, -1, 1)], 'jump': [('out', 0, 0, 0), ('out', 16, 0, 1)], 'throw': [('far', 0, 0, 0), ('hang', 15, 0, 1)]}[pose]
    parts = [(CX_ARM[n][:, ::-1] if q else CX_ARM[n], x, top + 13 + y) for n, x, y, q in arms]; body = (b, 12 - b.shape[1] // 2, top + 13)
    return assemble([(h, 0, top)] + ([*parts, body] if pose != 'jump' else [body, *parts]), 24, 24)
def star(t=0, size=24, turns=4, tip=None):
    """the four-pointed star, its sides curved in at every angle. 1-3 = blue, red, green of its palette; 4-6 = pale red, pale blue, yellow of the bar's.
    The colours keep their places while the shape turns: blue from the middle to the right, the others at the other points, pale tones where they meet it"""
    a = np.pi / 2 * t / turns; tip = tip or (size / 2 + .3) * (1 + .20 * np.sin(2 * a) ** 2); n = 8; c = size / 2; k = (np.arange(size * n) + .5) / n - c; v, u = np.meshgrid(k, k, indexing='ij')
    p, q = np.abs(u * np.cos(a) + v * np.sin(a)) / tip, np.abs(v * np.cos(a) - u * np.sin(a)) / tip
    g = .60 - .11 * np.sin(2 * a) ** 2; m = (p ** g + q ** g < 1.02).reshape(size, n, size, n).mean((1, 3)) > .36; k = (np.arange(size) + .5 - c) / c; y, x = np.meshgrid(k, k, indexing='ij')
    top, low, left = -y - .30 - .35 * x, y - .30 - .35 * x, -x - .26; e = np.max([top, low, left], 0); part = np.argmax([top, low, left], 0)
    o = np.where(e < 0, 1, np.choose(part, [2, 3, 6])); o = np.where((e >= -.10) & (e < 0), 5, o); o = np.where((part == 0) & (e >= 0) & (e < .10), 4, o); return np.where(m, o, 0).astype('u1')
