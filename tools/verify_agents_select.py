"""Mesen: the AI agents as a normal boss (stage 4): stage select, introduction, start of the stage, old saves, the way to
the Doctor's castle after six bosses. Credits: verify_credits_roll.py. Pictures: build/shots/agents_select_*.png

    python3 -I tools/verify_agents_select.py [select old castle ...]     (default: all)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import agents_select as A
from mesen import Run

bad = 0; SHOTS = Path('build/shots'); SHOTS.mkdir(parents=True, exist_ok=True)
def check(what, ok, more=''):
    global bad
    print('PASS' if ok else 'FAIL', what, '' if ok else more); bad += not ok
def title(): return Run(fresh_save=True).wait(60 * 14).tap('start', after=90)
def saved(beaten, castle=0, prompt=0):
    """a game in the battery memory, then CONTINUE"""
    r = title().write(0x6011, 2).write(0x6012, 0).write(0x6013, beaten).write(0x6014, castle)
    for i in range(16): r.write(0x6015 + i, prompt if i == 8 else 0x9C if i == 0 else 0)
    return r.write(0x6010, 1).tap('down').tap('down').tap('start', after=190)

def screen(r): return r.chr('nt', 0, 0x3FF, 'nesNametableRam').chr('chr', 0, 0x1FFF).chr('oam', 0, 255, 'nesSpriteRam').read('a9', 0xA9)
def portrait(z):
    """which of the agents' pieces are on the screen: background tiles, sprites, name"""
    f, chunks, show, ov = A.portrait(); nt, c, oam = z.chr['nt'], z.chr['chr'], z.chr['oam']
    tiles = all(c[a:a + 16] == d for a, d in chunks)
    back = all(nt[a - 0x2000:][:len(d)] == d for a, d in show)
    have = {tuple(oam[i:i + 4]) for i in range(0, 256, 4)}
    sprites = all(tuple(ov[i:i + 4]) in have for i in range(0, len(ov), 4))
    return tiles, back, sprites, nt[0x123:0x129] == bytes(A.A('  AI  ')) and nt[0x143:0x149] == bytes(A.A('AGENTS'))

def select():
    r = title().tap('start', after=190); screen(r).snap('select')
    r.tap('up').tap('left').tap('start', after=60).read('stage', 0x22)
    for i in range(8): r.wait(30).read(f'intro{i}', 0x300, 0x558, 0x540).snap(f'intro{i}')
    r.until(0x30, 0x0A, what='teleport').until(0x30, 0, what='landing').wait(20).read('in', 0x22, 0x348, 0x1F, 0xBF).snap('stage')
    z = r.go(timeout=60); assert not z.timeout, z.timeout
    for n, i in z.shots: i.save(SHOTS / f'agents_select_{n}.png')
    check('stage select: a new game has only Bright and Dust Man counted as beaten', z.reads['a9'] == [0x21], z.reads['a9'])
    check("the agents' portrait, sprites and name are drawn", portrait(z) == (True,) * 4, portrait(z))
    check('top left starts stage 4', z.reads['stage'] == [4], z.reads['stage'])
    check('introduction: their type and animation, all steps', all(z.reads[f'intro{i}'][:2] == [0xDE, 0x48] for i in (1, 2, 3)) and z.reads['intro5'][2] == 5, [z.reads[f'intro{i}'] for i in range(8)])
    im = dict(z.shots); box = np.array(im['intro5'])[70:128, 85:165].reshape(-1, 3); n = len({tuple(c) for c in box})
    check('introduction: the three are visible in their colours', n >= 7, n)
    check('the stage starts at its beginning', z.reads['in'][:3] == [4, 0, 0], z.reads['in'])

def old():
    for what, args, want in (('an old save without the PROMPT weapon', (0x33, 0, 0), 0x23), ('the agents beaten, PROMPT owned', (0x33, 0, 0x9C), 0x33), ('an old save already in the castle', (0xFF, 1, 0), 0xFF)):
        z = screen(saved(*args)).snap('x').go(timeout=60); a9 = z.reads['a9'][0]; z.shots[-1][1].save(SHOTS / f'agents_select_old{want:02X}{args[1]}.png')
        check(f'{what}: bosses beaten ${want:02X}', a9 == want, hex(a9))
        if not args[1]:
            _, back, sprites, name = portrait(z); there = not want & 0x10
            check(f"{what}: the portrait is {'there' if there else 'gone'}", (back, sprites) == (there, there), (back, sprites, name))

def castle():
    for beaten, opens in ((0xFF, True), (0xEF, False)):
        z = saved(beaten, 0, 0x9C if opens else 0).wait(300).snap('c').tap('start', after=300).read('s', 0x22, 0xA9, 0xAA).snap('d').go(timeout=60)
        for n, i in z.shots: i.save(SHOTS / f'agents_select_castle{beaten:02X}{n}.png')
        check(f"{'six' if opens else 'five'} bosses beaten: START in the middle {'goes on to the castle' if opens else 'does nothing'}", (z.reads['s'][0] == 0x12) == opens, z.reads['s'])

if __name__ == '__main__':
    for name in sys.argv[1:] or ('select', 'old', 'castle'): globals()[name]()
    sys.exit(bad > 0)
