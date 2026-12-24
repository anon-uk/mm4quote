"""Mesen: the last screen. Under PRESENTED BY CAPCOM the line is written by hand, then the three AIs play their scene: every
frame of it, picture by picture, is the one hack/ai_thanks.asm is meant to show, through the page switches and into the loop.
    python3 -I tools/verify_ai_thanks.py [0-3]     (needs build/mm4quote.nes; a number = one of four parts)
Starts at the credits roll; the castle and the ride before it are skipped (verify_way_back_home plays them)."""
import sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import ai_thanks as A
from mesen import Run
from nes_palette import MESEN

ROM = Path('build/mm4quote.nes').read_bytes(); RGB = np.array(MESEN, 'u1'); bad = 0
PARTS, LENGTH = 4, A.START + A.LOOP + 100; EACH = LENGTH // PARTS + 1
def check(what, ok, detail=''):
    global bad
    print('PASS' if ok else 'FAIL', what, detail); bad += not ok

def scene():
    """frame by frame: {'c': picture, ..., 's': (turn, mood)}; the star waits a frame when another picture is drawn"""
    events = [A.spread(A.PLAY), A.spread(A.WAVES)]; now = {}; mood = None; phase = left = 0; dirty = False; out = []
    for f in range(LENGTH + 10):
        t = f + min(events[0]); e = events[0].get(t) if t < A.START else events[1].get((t - A.START) % A.LOOP); drew = False; heard = []
        if mood:
            left -= 1
            if not left: left = A.MOODS[mood][0]; phase = (phase + 1) % 4; dirty = True; heard += [mood] if not phase else []
        if e: heard.append(e)
        if e in A.MOODS: mood = e; left = A.MOODS[e][0]; dirty = True
        elif e: now[e[0]] = e; drew = True
        if dirty and not drew: now['s'] = phase, None; dirty = False
        now['mood'] = mood; now['heard'] = [A.sound(n) for n in heard if A.sound(n)] if t < A.START + A.LOOP + min(events[1]) else []; out.append(dict(now))
    return out

def draw(img, quarters, mood=None):
    pal = [(0x0F, *p) for p in A.PALETTES]
    if mood and A.MOODS[mood][1]: pal[0] = (0x0F, 0x20, *A.MOODS[mood][1])
    h, w = img.shape; q = np.repeat(np.repeat(np.array(quarters).reshape(2, 2), 16, 0), 16, 1)[:h, :w]
    return RGB[np.array(pal)[q, img]]

STARS = {(k, own): A.star(t, not own) for k, t in enumerate(A.TURNS) for own in (True, False)}
BOX = {'c': (48, 192, 32), 'p': (112, 192, 32), 's': (176, 192, 32), '<': (88, 192, 16), '>': (152, 192, 16)}
def want(k, now):
    if k == 's':
        if 's' not in now: return np.full((32, 32, 3), RGB[0x0F])
        own = A.MOODS[now['mood']][1] is None; return draw(STARS[now['s'][0], own], A.STAR if own else (0,) * 4, now['mood'])
    img = A.FRAMES[now[k]] if k in now else np.zeros((BOX[k][2],) * 2, 'u1')
    return draw(img, dict(c=A.CLAUDE, p=A.CODEX).get(k, (3,) * 4))

def part(k):
    rom = bytearray(ROM); o = 16 + 0x1B * 8192 + 3; rom[o:o + 11] = bytes.fromhex('2057c4a91320bcf64cfe82'); first = k * EACH
    with tempfile.TemporaryDirectory() as d:
        path = Path(d, 'ai.nes'); path.write_bytes(rom)
        r = Run(str(path), fresh_save=True).start_stage('pharaoh').wait(30).write(0x133, 1).write(0x134, 0).write(0x30, 0x13)
        r.prefix.append('emu.addMemoryCallback(function(a, v) if v == 0x18 and emu.read(0x7CB1, emu.memType.nesDebug) == 2 and emu.read(0x7500, emu.memType.nesDebug) == 0x20 then '
                        'print("LINE " .. emu.getState()["ppu.scanline"]) end end, emu.callbackType.write, 0x2001, 0x2001)')
        r.log_writes(0x4000, 0x400F).wait(10400).until(0x7CB1, 1).snap('before').wait(sum(c != ' ' for c in ''.join(A.LINES)) * A.SLOW // 2).snap('half').until(0x7CB1, 2).snap('written')
        if first: r.wait(first)
        for i in range(EACH): r.read(f'{i}', *(0x200 + 4 * j + b for j in range(11) for b in (0, 3))).snap(f'{i}').wait(1)
        res = r.go(timeout=110)
    assert not res.timeout, res.timeout
    shots = {n: np.array(s.convert('RGB')) for n, s in res.shots}; lines = [int(l[5:]) for l in res.log.split('\n') if l.startswith('LINE ')]
    if not k:
        t = A.text(); y = 96 + A.TOP * 8; on = lambda s: (s[y:y + 32] == RGB[0x20]).all(2)
        check('the line is written from the left: nothing, a part, all of it, every pixel', on(shots['before'])[t == 1].mean() < .02 and .3 < on(shots['half'])[t == 1].mean() < .7
              and on(shots['written'])[t == 1].all() and on(shots['written'])[t == 0].sum() < 30, [round(float(on(shots[n])[t == 1].mean()), 2) for n in ('before', 'half', 'written')])
    check(f'part {k}: {len(lines)} frames, all is written before the picture starts', len(lines) >= EACH and 241 <= min(lines) and max(lines) < 260, (min(lines), max(lines)))
    # MM4's stars move every frame: a shot equal to the one before is Mesen's, handed over once too often (seen on a busy machine)
    stale = {i for i in range(1, EACH) if (shots[f'{i}'] == shots[f'{i - 1}']).all()}; check(f'part {k}: fresh screenshots', len(stale) < 4, sorted(stale))
    play = scene(); results = []
    # what is heard: a sound writes its channel's four registers, the pitch's low byte varies in the voices
    groups = {}
    for f, a, v in res.writes: groups.setdefault(f, []).append((a, v))
    meant = [(n, h) for n, now in enumerate(play) for h in now['heard'] if n < first + EACH - 6]
    regs = lambda h: [(0x4000 + (A.SOUNDS[h][0] & 12) + i, v) for i, v in enumerate(A.SOUNDS[h][1:]) if i != 2 or A.SOUNDS[h][0] < 0x80]
    start = min((f for f, w in groups.items() if all(x in w for x in regs(meant[0][1]))), key=lambda f: -sum(all(x in groups.get(f + n - meant[0][0], ()) for x in regs(h)) for n, h in meant))
    miss = [(n, h) for n, h in meant if not all(x in groups.get(start + n - meant[0][0], ()) for x in regs(h))]; end = start + first + EACH - 6 - meant[0][0]
    extra = [f for f in groups if start <= f < end and f - start + meant[0][0] not in {n for n, _ in meant}]
    check(f'part {k}: the {len(meant)} sounds up to there are heard in their frames, no other', not miss and not extra, (miss[:4], extra[:4]))
    for late in range(4):                               # frames from the play's start to the first shot
        wrong = []
        for i in range(EACH):
            n = first + i - late
            if n < 0 or i in stale: continue
            s, oam = shots[f'{i}'], res.reads[f'{i}']
            for name, (x, y, size) in BOX.items():
                off = (s[y:y + size, x:x + size] != want(name, play[n])).any(2)
                for j in range(11):                     # MM4's stars pass in front
                    b, a = oam[j * 2] - y, oam[j * 2 + 1] - x; off[max(0, b - 1):max(0, b + 10), max(0, a - 5):max(0, a + 13)] = False
                if off.any(): wrong.append((n, name, play[n].get(name), int(off.sum())))
        results.append((len(wrong), late, wrong[:6]))
    n, late, w = min(results); check(f'part {k}: frames {first}-{first + EACH - 1} of the play are the pictures meant, every pixel (shown {late} frames later)', not n, (n, w))
    if n:
        from PIL import Image
        Path('build/shots').mkdir(exist_ok=True); Image.fromarray(shots[f'{w[0][0] + late - first}']).save(f'build/shots/ai_thanks_{k}.png')

if __name__ == '__main__':
    vanilla = Path('build/vanilla.nes')
    if vanilla.exists():
        a, b = (f[16 + 0x1B * 8192:][:8192] for f in (ROM, vanilla.read_bytes())); diff = [i for i in range(0x576, 0x678) if a[i] != b[i]]
        check("MM4's own scene, CAPCOM's letters included, is unchanged but for the one call", diff and set(diff) <= {0x64F, 0x650} and a[0x64E] == 0x20, [hex(0x8000 + i) for i in diff])
    for k in ([int(sys.argv[1])] if len(sys.argv) > 1 else range(PARTS)): part(k)
    sys.exit(bad > 0)
