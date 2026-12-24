"""The three agents' sprites (boss of stage 4) for tools/datacenter_stage.py; code: hack/agents.asm.

  tiles $A0-$BF  always there: the three-part health bar (15), poof, what more than one agent uses
  tiles $C0-$FF  a page per agent (hack/boss_pages.asm), chosen by the boss's animation: its poses and what it makes
"""
import numpy as np
import datacenter_sprites as P

ANIM0 = 0x20                                            # the boss's animations: $20 up, at most 23 (boss_pages' table)
BODY, PART = 3, 2                                       # sprite palettes: the agent on stage; the bar's three colours
PALETTES = [0x0F, 0x26, 0x21, 0x27, 0x0F, 0x16, 0x26, 0x37]
MAIN = [(1, {7: 1}), (BODY, {1: 1, 2: 2, 3: 3})]       # Clawd, Codex: black comes from Mega Man's palette 1
STAR = [(BODY, {1: 1, 2: 2, 3: 3}), (PART, {4: 1, 5: 2, 6: 3})]
# palette 3 of each agent, then the star's moods (it has no face): calm, red, yellow
COLOURS = [(0x16, 0x26, 0x37), (0x11, 0x21, 0x30), (0x11, 0x16, 0x2A), (0x16, 0x26, 0x06), (0x27, 0x38, 0x17)]
# the arena in each agent's colours: floor and walls, the wall of conduits (hack/datacenter_anim.asm Dc_Tint)
ROOM = [((0x17, 0x27, 0x37), (0x07, 0x17, 0x37)), ((0x01, 0x11, 0x31), (0x0C, 0x02, 0x21)), ((0x03, 0x13, 0x33), (0x04, 0x14, 0x34))]
TEXT = ['wake agents', 'clawd', 'codex', 'gemini', 'spawn 3', 'rm floor', 'strike --all', 'git push -f', 'starfall', 'orbit 6', 'done', 'exit 1',
        'drop --all', 'compact', 'grep -r', 'git merge', 'ping 6', 'sine', 'fast mode', 'Usage Quota', '  Reached.']

def low(t, key='.nbw...k'): return np.array([[key.index(c) for c in r] for r in t.split()], 'u1')
MINI = [low("""
..wwwwwwwwwwwb..
..wbkbbbbbbkbn..
wwbbkbbbbbbkbbbn
wbbbkbbbbbbkbbnn
..wbbbbbbbbbbn..
..nnnnnnnnnnnn..
"""+f) for f in ("...bn.bn.bn.bn.. ...bn.bn.bn.bn..", "..bn.bn...bn.bn. ..bn.........bn.")]
MARK = [low("..wwww.. ..wbbn.. ..wbbn.. wwwbbbnn .wbbbbn. ..wbbn.. ...bn... ........"), low("........ ..wwww.. ..wbbn.. ..wbbn.. wwwbbbnn .wbbbbn. ..wbbn.. ...bn...")]
CARET = [low("wwn..... .wwn.... ..wwn... ...wwn.. ...wwn.. ..wwn... .wwn.... wwn....."), low("bbn..... .bbn.... ..bbn... ...bbn.. ...bbn.. ..bbn... .bbn.... bbn.....")]
BLOCK = low("""
wwwwwwwwwwwwwwwb
wwbbbbbbbbbbbbbn
wbnnnnnnnnnnnnbn
wbnnnnnnnnnnnnbn
wbnnnnnwwnnnnnbn
wbnnnnwnnwnnnnbn
wbnnnnwnnwnnnnbn
wbnwwwwnnwwwwnbn
wbnnnnwnnwnnnnbn
wbnnnnwnnwnnnnbn
wbnnnnnwwnnnnnbn
wbnnnnnnnnnnnnbn
wbnnnnnnnnnnnnbn
wbbbbbbbbbbbbbbn
wnnnnnnnnnnnnnnn
bnnnnnnnnnnnnnnn
""")
WALL = low("""
wwwwwwwwwwwwwwwn
wbbbbbbbbbbbbbbn
wbnnnnbnnnnnnbbn
wbbbbbbbbbbbbbbn
wbnnnnnnnbnnnbbn
wbbbbbbbbbbbbbbn
wbnnbnnnnnnnnbbn
wbbbbbbbbbbbbbbn
wbnnnnnbnnnnnbbn
wbbbbbbbbbbbbbbn
wbnnnbnnnnnnnbbn
wbbbbbbbbbbbbbbn
wbnnnnnnnnbnnbbn
wbbbbbbbbbbbbbbn
wbbbbbbbbbbbbbbn
nnnnnnnnnnnnnnnn
""")                                                    # a page of text: the context, compacted
SHARD = [low("...n.... ...n.... ..nnn... nnnnnnn. ..nnn... ...n.... ...n.... ........"), low("........ .n...n.. ..n.n... ...n.... ..n.n... .n...n.. ........ ........")]
POOF = [low("........ ..w..w.. .w....w. ...ww... ...ww... .w....w. ..w..w.. ........"), low("w......w ........ ........ ........ ........ ........ ........ w......w")]
def bar(colour, lit):
    """8 x 8 of the health bar: a rail and `lit` of 4 bars of 2 pixels from below"""
    t = np.zeros((8, 8), 'u1'); t[:, 0] = colour; t[:, 7] = colour
    for k in range(lit): t[6 - 2 * k, 1:7] = colour
    return t

def build(L, Sheet):
    """-> pages (the tiles that are always there, one page per agent), defs; animations go to L"""
    both = Sheet(0xA0, 32); pages = [both]
    for p in range(3):
        for lit in range(5): both.at[(p, lit)] = 0; both.t.append(bar(p + 1, lit))
    L.anims = ANIM0 - 1; poof = [L.sprite(both.cut(s, 4, 4, [(PART, {3: 3})])) for s in POOF]
    def agent():
        s = Sheet(0xC0, 64); pages.append(s); return s
    def pose(S, s, dx=0): return L.sprite(S.cut(s, 12, len(s) - 12, MAIN))
    # Clawd and its subagents
    S = agent(); p = lambda *a, **k: pose(S, P.clawd(*a, **k)); names = lambda *n: [L.names[k] & 31 for k in n]
    stand = p(); L.anim('CLAWD_STAND', 7, [stand] * 7 + [p('shut')]); L.anim('CLAWD_LOW', 0, [p('open', 'low')]); L.anim('CLAWD_JUMP', 0, [p('open', 'jump')])
    L.anim('CLAWD_MAD', 0, [p('mad', 'low')]); L.anim('CLAWD_RUN', 2, [p('mad', 'run', 0), p('mad', 'run', 1)])
    later = [('MINI', 5, [L.sprite(S.cut(s, 8, 0, [(BODY, {1: 1, 2: 2, 3: 3, 7: 1})])) for s in MINI]), ('MARK', 5, [L.sprite(S.cut(s, 4, 4, MAIN)) for s in MARK]), ('WALL', 0, [L.sprite(S.cut(WALL, 8, 8, MAIN))])]
    # Codex, its cursor and its commits
    S = agent(); p = lambda *a, **k: pose(S, P.codex(*a, **k))
    L.anim('CODEX_STAND', 19, [p(), p('blink')]); L.anim('CODEX_LOW', 0, [p('open', 'low')]); L.anim('CODEX_JUMP', 0, [p('happy', 'jump')]); L.anim('CODEX_MAD', 0, [p('mad', 'low')]); L.anim('CODEX_THROW', 0, [p('mad', 'throw')])
    later += [('CARET', 3, [L.sprite(S.cut(s[:, ::-1], 4, 4, MAIN)) for s in CARET]), ('BLOCK', 0, [L.sprite(S.cut(BLOCK, 8, 8, MAIN))])]
    # the star and its sparks; in a mood (STAR_FAST) it has no pale tones: they are the bar's colours
    S = agent(); plain = [(BODY, {1: 1, 5: 1, 2: 2, 4: 2, 3: 3}), (PART, {6: 3})]
    L.anim('STAR_SPIN', 5, [L.sprite(S.cut(P.star(t), 12, 12, STAR)) for t in range(4)]); L.anim('STAR_FAST', 1, [L.sprite(S.cut(P.star(t), 12, 12, plain)) for t in range(4)])
    y, x = np.mgrid[:16, :16] - 7.5; core = x * x + y * y < 7       # the small ones: even points, a light middle
    small = [L.sprite(S.cut(np.where(P.star(t, 16, 3) > 0, np.where(core, 1, 3), 0).astype('u1'), 8, 8, [(PART, {1: 1, 3: 3})])) for t in range(3)]
    later += [('SHARD', 2, [L.sprite(S.cut(s, 4, 4, [(PART, {1: 1, 2: 3, 3: 3})])) for s in SHARD]), ('SPARK', 3, small)]
    boss = L.anims; assert boss - ANIM0 < 23
    for name, delay, frames in later: L.anim(name, delay, frames)
    L.anim('POOF', 3, poof)
    who = {k: [v & 31 for n, v in L.names.items() if n.startswith(k)] for k in ('CLAWD', 'CODEX', 'STAR')}
    return dict(pages=[s.t for s in pages], anims=list(who.values()), defs={'BAR': 0xA0})

def words(text, done):
    """Ag_Text: per text: 1 = clear the window first, its place in the name table, tiles, $FF"""
    out, rows = [], []
    for i, w in enumerate(TEXT):
        ok = w == 'done'; font = done if ok else text; ok |= w[0] == ' '; row = 4 if ok else 3
        tiles = [0 if c == ' ' else font[c] for c in (w if ok else '> ' + w)]; assert len(tiles) <= 14, w
        rows.append(f'Ag_Text{i}:'); rows.append('  db ' + ','.join(f'${v:02X}' for v in [0 if ok else 1, row * 32 + 9, *tiles, 0xFF]))
    n = range(len(TEXT)); out = ['Ag_TextLo:', *[f'  db Ag_Text{i}' for i in n], 'Ag_TextHi:', *[f'  db Ag_Text{i}>>8' for i in n], 'Ag_Colours:', *['  db ' + ','.join(f'${v:02X}' for v in c) for c in COLOURS]]
    return out + rows
