"""The AI agents (stage 4's boss, hack/agents.asm) in Mesen.
    python3 -I tools/verify_agents.py [fight | look | tint | cmd0 ... cmd11 | fast | hurt | menu]      without an argument: all of them (~8 min)
fight: each agent's own energy (31, a buster shot takes 1) is shot empty, the next one comes with a full bar, they look at Mega Man, the win, the red last words.
look: the tiles on screen are the agent's own, also after a pause.
fast: at half of its energy an agent says so and gives two commands in a row, three with 3 or less left. cmdN: a command runs to its end and the agent comes
back. hurt: fire and lightning hurt only where they are drawn. menu: the debug ROM's list starts the stage in the room before the door;
a pause gives every pattern back; a death leads back to that room.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run, ST_TELEPORT, ST_STAND
STATE, STEP, HP, ON, ORDER, POS, WHO, BASE, HOPS, ALT, WAVE, MASK = 0x497, 0x527, 0x467, 0x7D00, 0x7D01, 0x7D04, 0x7D05, 0x7D06, 0x7D07, 0x7D0B, 0x7D15, 0x7D17
CMD, TEXT, FILL, FAST, CHAIN, SLOT = 0x7D0E, 0x7D0F, 0x7D1E, 0x7D1F, 0x7D20, 23
fails = []
def check(what, ok, more=''):
    print(('PASS ' if ok else 'FAIL ') + what, more if not ok else ''); fails.extend([] if ok else [what])
def enter(first=None):
    r = Run(fresh_save=True).start_stage('ring', checkpoint=2).write(0xA9, 0x21).wait(10).hold(150, 'right').until(ON, 0xA5, limit=900, what='the agents')
    if first is not None:
        for i, v in enumerate([first] + [k for k in range(3) if k != first]): r.write(ORDER + i, v)
    return r
TEXTS = (4, 5, 12, 13, 6, 7, 14, 15, 8, 9, 16, 17)
def command(c): return enter(c // 4).until(STATE, 3, limit=1200).write(HOPS, 0).until(STATE, 9, limit=600).write(CMD, c).write(TEXT, TEXTS[c]).until(STATE, 10, limit=300, what=f'command {c}')
def done(r, what):
    z = r.go(timeout=110); check(what + ': runs', not (z.timeout or z.code), (z.timeout, z.code)); return z

def fight():
    r = enter()
    for i, hp in enumerate((63, 32, 1)):
        r.until(STATE, 3, limit=1500).read(f'p{i}', POS, WHO, *range(ORDER, ORDER + 3)).read(f'f{i}', HP, BASE, FILL).write(0x30, 0).write(0x330, 40).wait(2).write(HP, hp).write(0xBF, hp).write(FAST, 2).write(HOPS, 9)      # (it would leave for the prompt)
        for _ in range(80): r.write(0xB0, 0x9C).hold(3, 'b').hold(3)
        r.read(f'e{i}', 0xBF, POS)
    z = done(r.until(0x30, 8, limit=1200, what='the win').wait(100).read('red', 0x60E, TEXT).snap('quota'), 'fight')
    if z.timeout or z.code: return
    p = [z.reads[f'p{i}'] for i in range(3)]; check('fight: one after another, each once', [v[0] for v in p] == [0, 1, 2] and sorted(v[1] for v in p) == [0, 1, 2] and all(v[1] == v[2 + v[0]] for v in p), p)
    f = [z.reads[f'f{i}'] for i in range(3)]; check('fight: each starts with 31 of its own (less the shots still in the air), the bar full', f[0][0] == 93 and all(27 <= v[0] - v[1] <= 31 for v in f) and all(v[2] == 31 for v in f), f)
    e = [z.reads[f'e{i}'][0] for i in range(3)]; check('fight: a part never takes from the next', 31 < e[0] <= 62 and 0 < e[1] <= 31 and e[2] == 0, e)
    check('fight: "Usage Quota Reached." in red', z.reads['red'] == [0x16, 20], z.reads['red'])
def shot():
    """an uncharged shot takes 1 of 31, as on the other bosses"""
    r = enter().until(STATE, 3, limit=1500).write(0x30, 0).write(0x330, 40).write(HOPS, 9).read('n0', HP, 0xBF)
    for i in range(1, 25):
        r.write(0xB0, 0x9C).write(HOPS, 9).hold(2, 'b').wait(12)
        r.read(f'n{i}', HP, 0xBF)
    z = done(r.snap('shot'), 'shot')
    if z.timeout or z.code: return
    v = [z.reads[f'n{i}'] for i in range(25)]; d = [a[0] - b[0] for a, b in zip(v, v[1:])]
    check('shot: an uncharged shot takes 1', max(d) == 1 and sum(d) >= 2 and all(a == b for a, b in v), v)
def face():
    for who in range(3):
        r = enter(who).until(STATE, 3, limit=1200)
        for i, (x, bx) in enumerate(((40, 128), (210, 128))): r.write(0x30, 0).write(0x330, x).write(0x347, bx).write(HOPS, 3).until(STATE, 4, limit=300).write(0x330, x).until(STATE, 5, limit=100).read(f'd{i}', 0x53F, 0x330, 0x347).until(STATE, 3, limit=300)
        z = done(r, f'face {who}')
        if not (z.timeout or z.code): d = [z.reads[f'd{i}'] for i in (0, 1)]; check(f'face {who}: turns round with Mega Man', (d[0][0] ^ d[1][0]) & 0x40, d)
def tint():
    from agents_art import ROOM
    r = enter().wait(2); P = [0x600 + k for k in (1, 2, 3, 9, 10, 11)]; r.read('before', *P).snap('before')
    for i in range(3):
        r.until(STATE, 1, limit=1500, what='its name').wait(16).read(f'dark{i}', *P).until(STATE, 3, limit=1500, what='on stage').write(HOPS, 9).read(f't{i}', WHO, *P).snap(f'{i}')
        if not i: r.tap('start', after=90).tap('start', after=120).read('menu', WHO, *P).snap('after the menu').write(0x30, 0)
        if i < 2: r.write(0xB0, 0x9C).until(STATE, 3, limit=900).write(HP, 62 - 31 * i).write(0xBF, 62 - 31 * i).until(STATE, 12, limit=300, what='out')
    z = done(r, 'colours')
    if z.timeout or z.code: return
    z.save_grid('build/shots/agents_colours.png', 3); want = lambda v: [c for q in ROOM[v[0]] for c in q]
    check("colours: the room starts in the stage's own", z.reads['before'] == [0x00, 0x10, 0x30, 0x0C, 0x1C, 0x31], z.reads['before'])
    for i in range(3): v = z.reads[f't{i}']; check(f'colours: agent {v[0]} has the room in its own', v[1:] == want(v), v); check(f'colours: agent {v[0]}, through black', z.reads[f'dark{i}'].count(0x0F) >= 3, z.reads[f'dark{i}'])
    v = z.reads['menu']; check('colours: they stay after the menu', v[1:] == want(v), v)
def look():
    """the tiles on screen are the agent's own: every one on stage, with the bars and what they share, also after a pause"""
    import re; rom = open('build/mm4quote.nes', 'rb').read()[16:]
    d = {k: int(v, 16) for k, v in re.findall(r'define (AG_CHR\w*) \$(\w+)', open('hack/gen/datacenter_defs.asm').read())}
    def art(i): a = d['AG_CHR3_BANK' if i == 3 else 'AG_CHR_BANK'] * 0x2000 + (d[f'AG_CHR{i}'] & 0x1FFF); return rom[a:a + 16 * d[f'AG_CHR{i}_N']]
    for who in range(3):
        r = enter(who).until(STATE, 3, limit=1500).write(HOPS, 9); see = lambda n: r.read('who' + n, WHO).chr('all' + n, 0x1A00, 0x1BFF, 'nesPpuMemory').chr('own' + n, 0x1C00, 0x1FFF, 'nesPpuMemory')
        see('').wait(30).snap(''); r.tap('start', after=90).tap('start', after=120).until(STATE, 3, limit=900); z = done(see('_after_a_pause').snap(''), f'look {who}')
        if z.timeout or z.code: continue
        for n in ('', '_after_a_pause'):
            a, b = art(0), art(1 + who); check(f'look {who}{n}: its own tiles and the shared ones', z.reads['who' + n] == [who] and bytes(z.chr['all' + n][:len(a)]) == a and bytes(z.chr['own' + n][:len(b)]) == b, z.reads['who' + n])
def fast():
    for hp, n in ((62 + 15, 2), (62 + 6, 3)):
        r = enter(0); r.prefix.append('emu.addEventCallback(function() emu.write(0xB0, 0x9C, emu.memType.nesInternalRam) end, emu.eventType.endFrame)')      # his energy stays full
        r.until(STATE, 3, limit=1200).write(HP, hp).write(0xBF, hp).until(STATE, 14, limit=900, what='fast mode').read('m', FAST, TEXT)
        for i in range(n):
            r.until(STATE, 9, limit=900, what=f'command {i}').read(f'c{i}', CMD, CHAIN).until(STATE, 10, limit=300)
        z = done(r.until(STATE, 11, limit=900, what='done'), f'fast at {hp - 62}')
        if z.timeout or z.code: continue
        c = [z.reads[f'c{i}'] for i in range(n)]
        check(f'fast at {hp - 62}: said, {n} commands in a row, never the same twice running', z.reads['m'][1] == 18 and [v[1] for v in c] == list(range(n - 1, -1, -1)) and all(x[0] != y[0] for x, y in zip(c, c[1:])), (z.reads['m'], c))
def cmd(c):
    r = command(c)
    for i in range(6): r.write(0xB0, 0x9C).wait(20).read(f'n{i}', *[0x300 + k for k in range(8, 23)])
    for i in range(5): r.write(0xB0, 0x9C).wait(50)      # (longer, and he dies)
    z = done(r.write(0xB0, 0x9C).until(STATE, 3, limit=900, what='the agent again').read('left', *[0x300 + k for k in range(8, 23)]), f'command {c}')
    if z.timeout or z.code: return
    check(f'command {c}: makes something', any(t in (0x9A, 0x56) for i in range(6) for t in z.reads[f'n{i}'])); check(f'command {c}: takes it away', not any(t in (0x9A, 0x56) for t in z.reads['left']))
def hurt():
    for c, places in ((1, (40, 80, 112, 144, 176, 216)), (4, (30, 50, 100, 120, 150))):
        r = command(c).until(STEP, 1, limit=60)
        for x in places: r.write(WAVE, 0).write(0x330, x).write(0xB0, 0x9C).until(STEP, 2, limit=200).wait(3).read(f'x{x}', 0x330, MASK).wait(17).read(f'h{x}', 0xB0).until(STEP, 3, limit=200).write(0x30, 0).wait(2)
        z = done(r, ('fire', 'lightning')[c // 4])
        if z.timeout or z.code: continue
        for x in places:
            at, m = z.reads[f'x{x}']; lost = z.reads[f'h{x}'][0] < 0x9C
            near = [abs(at - v) for i, v in enumerate((40, 80, 112, 144, 176, 216)) if m >> i + 1 & 1] if c == 1 else [abs(at - 28 - 16 * k) for k in range(m, 14, 3)]
            if min(near) < 8: check(f'{("fire", "lightning")[c // 4]}: hurts at {x}', lost, (at, m))
            if min(near) > 24: check(f'{("fire", "lightning")[c // 4]}: safe at {x}', not lost, (at, m))
def menu():
    r = Run('build/mm4quote_debug.nes', fresh_save=True).wait(60 * 14)
    for _ in range(2): r.tap('start', after=90)
    r.wait(96).tap('select', after=30)
    for _ in range(5): r.tap('down', after=6)
    there = lambda n: r.until(0x30, ST_TELEPORT, limit=3000, what=n).until(0x30, ST_STAND, limit=900, what=n).wait(20).read(n, 0x22, 0xF9)
    r.tap('a', after=30); there('start'); r.hold(150, 'right').until(ON, 0xA5, limit=900).until(STATE, 3, limit=1500).chr('a', 0, 0x1000).write(0xB0, 0x9C).hold(5, 'start').wait(60).hold(5, 'start').wait(50).chr('b', 0, 0x1000)
    r.write(0xB0, 0x81); there('again'); z = done(r, 'menu')
    if z.timeout or z.code: return
    moving = {n + i for n, t in json.loads(open('hack/gen/datacenter_stage.json').read())['parts'].values() for i, v in enumerate(t) if len(v) > 1}     # the background's moving tiles
    a, b = z.chr['a'][:0x1000], z.chr['b'][:0x1000]; same = [k for k in range(256) if bytes(a[16 * k:16 * k + 16]) != bytes(b[16 * k:16 * k + 16])]
    print('  start', z.reads['start'], 'again', z.reads['again']); check('menu: stage 4, the room before the door', z.reads['start'][0] == 4 and z.reads['start'] == z.reads['again'])
    check('menu: the pause gives every pattern back', not [k for k in same if k not in moving], same)

names = {'tint': tint, 'look': look, 'fight': fight, 'shot': shot, **{f'cmd{c}': (lambda c=c: cmd(c)) for c in range(12)}, 'face': face, 'fast': fast, 'hurt': hurt, 'menu': menu}
if __name__ == '__main__':
    for n in sys.argv[1:] or names: names[n]()
    sys.exit(1 if fails else 0)
