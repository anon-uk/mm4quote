"""PROMPT, the AI agents' weapon (slot 8, hack/prompt.asm) in Mesen.
    python3 -I tools/verify_prompt.py [use | climb | boss | pause | get]      without an argument: all (~2 min)
use: chosen in the menu, colours and tile page; what each command costs, where it goes, how long it lasts; Fast Mode; nothing without energy.
climb: a subagent goes over the data centre's racks. boss: what Trevor loses. get: the agents beaten: YOU GOT PROMPT, a full bar of it. pause: menu and another weapon in mid Fast Mode.
"""
import re, subprocess, sys
sys.path.insert(0, 'tools')
from mesen import Run
ROM = open('build/mm4quote.nes', 'rb').read(); PAGE = ROM[16 + 3 * 0x2000 + 0xC00:][:256]
TYPE, X, Y, STATE, ANIM = (lambda s: 0x300 + s), (lambda s: 0x330 + s), (lambda s: 0x378 + s), (lambda s: 0x498 + s), (lambda s: 0x558 + s)
fails = []
def check(what, ok, more=''):
    print(('PASS ' if ok else 'FAIL ') + what, more if not ok else ''); fails.extend([] if ok else [what])
def choose(r): return r.write(0xB8, 0x9C).wait(20).hold(6, 'start').wait(60).hold(4, 'down').wait(14).hold(6, 'start').wait(80)
def go(r, what):
    z = r.go(timeout=100); check(what + ': runs', not (z.timeout or z.code), (z.timeout, z.code)); return z
def fire(r, *pad, charge=3): return r.hold(2, *pad).hold(charge, 'b', *pad).hold(1, *pad)
def trace(r, tag, n):
    for f in range(n): r.read(f'{tag}{f}', *[a(s) for s in (1, 2, 3) for a in (TYPE, X, Y)], 0x330, 0x378).wait(1)
def seen(z, tag, n, slot):       # [(frame, x, y)] while the command is there
    v = [z.reads[f'{tag}{f}'] for f in range(n)]; k = 3 * (slot - 1); return [(f, r[k + 1], r[k + 2]) for f, r in enumerate(v) if r[k] == 8]

def use():
    r = choose(Run(fresh_save=True).start_stage('toad').wait(60)).read('sel', 0xA0, 0x611, 0x612, 0x613).chr('page', 0x1900, 0x19FF)
    for way in ('right', 'left'):
        r.hold(3, way).wait(12)
        for tag, pad, n in (('spawn', (), 40), ('strike', ('up',), 24), ('orbit', ('down',), 56)):
            r.write(0xB8, 0x9C); fire(r, *pad); trace(r, way + tag, n); r.read(way + tag + 'cost', 0xB8).wait(90)
    r.write(0xB8, 0x9C).hold(3, 'right').wait(12); fire(r, charge=110); trace(r, 'fast', 100); r.read('fastcost', 0xB8).wait(60)
    r.write(0xB8, 0x80); fire(r); trace(r, 'none', 4); r.write(0xB8, 0x82); fire(r, charge=110); trace(r, 'low', 4); r.read('lowcost', 0xB8)
    z = go(r, 'use')
    if z.timeout or z.code: return
    check('chosen in the menu, its colours', z.reads['sel'] == [8, 0x0F, 0x2A, 0x00], z.reads['sel']); check('its tiles', z.chr['page'] == PAGE and any(PAGE))
    for way, d in (('right', 1), ('left', -1)):
        a = seen(z, way + 'spawn', 40, 1); mm = z.reads[way + 'spawn0'][9]; dx = [(q[1] - p[1]) * d for p, q in zip(a, a[1:])]
        check(f'{way}: spawn runs 2 px a frame, 1 unit', len(a) > 30 and sum(v == 2 for v in dx) >= len(dx) - 2 and set(dx) <= {0, 2} and z.reads[way + 'spawncost'] == [0x9B], (len(a), dx, z.reads[way + 'spawncost']))
        a = seen(z, way + 'strike', 24, 2); a = a[1:]
        check(f'{way}: strike 48 px ahead, from the top to the floor, 2 units', a and all(p[1] == mm + 48 * d for p in a) and a[0][2] <= 48 and a[-1][2] > 200 and z.reads[way + 'strikecost'] == [0x9A], (mm, a, z.reads[way + 'strikecost']))
        a = seen(z, way + 'orbit', 56, 3)
        check(f'{way}: orbit stays with Mega Man 44 frames, 2 units', 43 <= len(a) <= 45 and all(p[1] == mm for p in a) and z.reads[way + 'orbitcost'] == [0x9A], (len(a), a[:2], z.reads[way + 'orbitcost']))
    s, b, o = [seen(z, 'fast', 100, k) for k in (1, 2, 3)]; falls = sorted({p[1] for p in b[1:]})
    check('Fast Mode: orbit, strike, spawn one after another, 6 units', o and b and s and o[0][0] < b[0][0] < s[0][0] and z.reads['fastcost'] == [0x96], ([v[0][0] if v else None for v in (o, b, s)], z.reads['fastcost']))
    check('Fast Mode: three bolts 32 px apart, the subagent faster', len(falls) == 3 and falls[2] - falls[1] == falls[1] - falls[0] == 32 and s[12][1] - s[2][1] >= 27, (falls, s[:10]))
    check('nothing without energy; the last units are enough for Fast Mode', not any(seen(z, 'none', 4, k) for k in (1, 2, 3)) and seen(z, 'low', 4, 3) and z.reads['lowcost'] == [0x80], z.reads['lowcost'])
def climb():
    r = choose(Run(fresh_save=True).start_stage('ring', 0, 4).wait(60)).hold(3, 'right').wait(12); fire(r)
    for f in range(150): r.read(f'c{f}', TYPE(1), X(1), Y(1), STATE(1), ANIM(1)).wait(1)
    z = go(r, 'climb')
    if z.timeout or z.code: return
    v = [z.reads[f'c{f}'] for f in range(150)]; v = [p for p in v if p[0] == 8]; top = lambda a, b: min((p[2] for p in v if a <= p[1] < b), default=255)      # racks: 32 px high at X 112, 48 at 176
    check('climb: over both racks (32 and 48 px) and on', 140 < top(116, 144) < 156 and top(180, 224) < 140 and max(p[1] for p in v) > 235, (top(116, 144), top(180, 224), v[::6]))
def boss():
    mm = None
    for go2 in (0, 1):
        r = choose(Run(fresh_save=True).goto_boss('dive')).hold(2, 'right').wait(4)
        if not go2:
            z = go(r.read('mm', 0x330, 0x348, 0x378), 'boss')
            if z.timeout or z.code: return
            mm = z.reads['mm']; continue
        def hold(dx): x = mm[0] + dx; r.write(X(23), x & 255).write(0x348 + 23, mm[1] + (x >> 8)).write(0xB0, 0x9C).write(0x480 + 23, 0).write(0x468 + 23, 60)
        for tag, pad, dx in (('spawn', (), 40), ('strike', ('up',), 48), ('orbit', ('down',), 28)):
            r.write(0x450 + 23, 28)
            for _ in range(4): hold(dx); r.hold(1, 'b', *pad)
            r.hold(1, *pad)
            for f in range(60): hold(dx); r.read(f'{tag}{f}', 0x450 + 23).wait(1)
            for _ in range(40): hold(dx); r.wait(1)
        z = go(r, 'boss')
        if z.timeout or z.code: return
        for tag, n in (('spawn', 2), ('strike', 4), ('orbit', 3)):
            hp = [z.reads[f'{tag}{f}'][0] for f in range(60)]; hits = [a - b for a, b in zip(hp, hp[1:]) if a != b]
            check(f'boss: {tag} takes {n} from Trevor, once', hits == [n], hits)
def pause():
    r = choose(Run(fresh_save=True).start_stage('toad').wait(60)).hold(3, 'right').wait(12); fire(r, charge=110)
    r.wait(12).read('on', TYPE(2), TYPE(3)).hold(6, 'start').wait(60).hold(4, 'up').wait(14).hold(6, 'start').wait(80).read('off', 0xA0, *map(TYPE, (1, 2, 3)), 0x612, 0x613).hold(3, 'b').wait(6).read('shot', TYPE(1), 0xA0)
    z = go(r.wait(60).read('alive', 0x30), 'pause')
    if z.timeout or z.code: return
    check('pause: another weapon chosen in mid Fast Mode', z.reads['on'] == [8, 8] and z.reads['off'] == [0, 0, 0, 0, 0x2C, 0x11] and z.reads['shot'][0] not in (0, 8) and z.reads['alive'] == [0], z.reads)
def get():
    import verify_agents as A
    r = A.enter().write(0xB8, 0)
    for hp in (63, 32, 1):
        r.until(A.STATE, 3, limit=1500).write(0x30, 0).write(0x330, 40).wait(2).write(A.HP, hp).write(0xBF, hp).write(A.FAST, 7)
        for _ in range(60): r.write(0xB0, 0x9C).hold(3, 'b').hold(3)
    r.until(0xB8, 0x9C, limit=3000, what='the weapon')
    for i in range(60): r.wait(10).chr(f'line{i}', 0x18F, 0x194, 'nesNametableRam')
    z = go(r.snap('get'), 'get')
    if z.timeout or z.code: return
    z.save_grid('build/shots/verify_prompt_get.png'); check('get: YOU GOT PROMPT', any(list(z.chr[f'line{i}']) == [0x80 + ord(c) - 65 for c in 'PROMPT'] for i in range(60)), [z.chr[f'line{i}'].hex() for i in (10, 30, 59)])
PARTS = dict(get=get, use=use, climb=climb, boss=boss, pause=pause)
if __name__ == '__main__':
    for name in sys.argv[1:] or PARTS: PARTS[name]()
    print('FAIL' if fails else 'PASS', fails or ''); sys.exit(bool(fails))
