"""Mesen: the scene after Dr. Cossack's fight (hack/cossack_scene.asm; user, 2026-12-26): Wily on his knees in Misery's bubble, the Doctor on the
ground under it, "Tyrant" from when he appears, his ten pages, the way he comes and goes line by line, and the way on. Fixture: a checkpoint
before the fight and Cossack's energy cut to 2, where MM4 starts the scene; then only A is pressed. Pictures: build/shots/cossack_scene.png

With the other three Cossack stages done, the flight to the island follows (hack/doctor_flight.asm): the Doctor, his crystal and the bubble rise through the
stars, he goes line by line, the bubble gets smaller, then the island. Pictures: build/shots/doctor_flight.png

    python3 -I tools/verify_cossack_scene.py [scene|flight]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run
import cossack_scene as C
bad = 0
def check(what, ok, more=''):
    global bad
    print('PASS' if ok else 'FAIL', what, '' if ok else more, flush=True); bad += not ok
FLIGHT = 'flight' in sys.argv[1:]
d = bytearray(Path('build/mm4quote.nes').read_bytes())
for bank in (0x3E, 0x7E, 0xFE): a = 16 + bank * 8192 + 0x8A7 + 11 * 8 + 4; d[a:a + 4] = bytes([0x12, 9, 0, 0x51])
p = Path(f'build/cossack{int(FLIGHT)}.nes'); p.write_bytes(d); r = Run(p, fresh_save=True)
r.prefix.append('''local m, v, n, f, was, text = emu.memType.nesInternalRam, emu.memType.nesPpuMemory, 0, 0, '', ''
local A = '.123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
emu.addEventCallback(function() n = n + 1; emu.write(0xB0, 0x9C, m); if emu.read(0x30, m) < 3 then emu.write(0x3C, 40, m) end
  if emu.read(0x317, m) == 0x92 and emu.read(0x30, m) == 0 then f = f + 1; if f == 60 then emu.write(0x467, 2, m) end end
  local on = emu.read(0x316, m) == 0xA5; if not on then if seen and not gone then gone = true; print('S gone ' .. n) end return end; seen = true
  local s = string.format('step %d track %02x doc %02x,%02x,%02x wily %02x,%02x bubble %02x,%02x', emu.read(0x496, m), emu.read(0xD9, m), emu.read(0x313, m), emu.read(0x343, m), emu.read(0x38B, m), emu.read(0x341, m), emu.read(0x389, m), emu.read(0x342, m), emu.read(0x38A, m))
  if s ~= was then was = s; print('S ' .. n .. ' ' .. s) end
  local t = ''; for _, a in ipairs({0x2844, 0x2884}) do for i = 0, 23 do local c = emu.read(a + i, v); t = t .. (c == 0 and ' ' or c < 36 and A:sub(c + 1, c + 1) or ({[36] = '.', [39] = '?', [40] = '!', [44] = "'", [46] = ','})[c] or '~') end t = t .. '|' end
  if t ~= text then text = t; print('T ' .. n .. ' ' .. t) end
end, emu.eventType.endFrame)''')
r.start_stage('ring', 1, stage=11)
if FLIGHT: r.write(0xAA, 7)
r.hold(260, 'right').wait(560)
for k in range(9): r.hold(4, 'a').wait(46)
r.wait(20)
for k in range(6): r.hold(4, 'a').wait(66)
for k in range(60 if FLIGHT else 70): r.wait(21); (r.hold(4, 'a') if k % 5 == 4 else r.wait(4)); None if FLIGHT else r.snap('')
if FLIGHT:
    r.wait(40)
    for k in range(64): r.chr('star', 0x1E0, 0x1F0) if k == 30 else None; r.wait(15).snap('').read(f'f{k}', 0x22, 0xD9, *(a + s for s in (17, 18, 19, 20) for a in (0x300, 0x330, 0x378, 0x558)))
z = r.go(timeout=88); p.unlink(); z.save_grid(f"build/shots/{'doctor_flight' if FLIGHT else 'cossack_scene'}.png", 10); check('it runs', not z.timeout and not z.code, (z.timeout, z.code))
if FLIGHT:
    import re
    A = {n: int(v) for n, v in re.findall(r'define CS_A_(\w+) (\d+)', Path('hack/gen/cossack_scene.asm').read_text())}
    F = [z.reads[f'f{k}'] for k in range(64)]; F = [(f[0], f[1], *(f[2 + 4 * i:6 + 4 * i] for i in range(4))) for f in F]
    on = [f for f in F if f[0] == 0x12 and any(o[0] == 0xA5 for o in f[2:])]; four = [f for f in on if all(o[0] == 0xA5 for o in f[2:])]
    check('stage $12, "Tyrant" with them on the screen', len(on) > 30 and sum(f[1] == 7 for f in on) >= len(on) - 6, [(hex(f[0]), hex(f[1])) for f in on][:8])
    check('all four rise together', len(four) > 20 and four[0][4][2] > 200 and min(f[4][2] for f in four) == 144, [f[4] for f in four][:6])
    check('the bubble over the Doctor, Wily in it, the crystal beside him', all(f[3][1] == f[2][1] and abs(f[4][1] - f[3][1]) <= 1 and 55 <= f[4][2] - f[3][2] <= 75 and 4 <= f[3][2] - f[2][2] <= 6 and f[5][1] - f[3][1] == 22 for f in four if f[4][2] == 144), [f[2:] for f in four if f[4][2] == 144][:4])
    check('he laughs, then puts out his hand', [a for a in (A['LAUGH'], A['DOC2']) if any(f[4][3] == a for f in four)] == [A['LAUGH'], A['DOC2']])
    far = [f[3][3] for f in on if f[4][0] == 0]; check('he is gone, then the bubble smaller and smaller', far and sorted(far) == far and {A['FAR1'], A['FAR2'], A['FAR3'], A['FAR4']} <= set(far), far)
    check('then the island, no sprites left', F[-1][0] == 0x12 and F[-1][1] != 7 and all(o[0] != 0xA5 for o in F[-1][2:]), F[-1]); check('a star is a dot', sum(bin(v).count('1') for v in z.chr['star']) == 1, z.chr['star'].hex())
    sys.exit(1 if bad else 0)
S = [l.split() for l in z.log.splitlines() if l.startswith('S ')]; texts = [l.split(' ', 2)[2] for l in z.log.splitlines() if l.startswith('T ')]
steps = []; [steps.append(int(w[3])) for w in S if w[2] == 'step' and (not steps or steps[-1] != int(w[3]))]
check('all its steps, in order', [s for s in steps if s] == list(range(1, 10)), steps)
at = 0
for i, (_, a, b) in enumerate(C.TEXT):
    want = a.ljust(24) + '|' + b.ljust(24) + '|'; j = next((k for k in range(at, len(texts)) if texts[k].ljust(50) == want), None); check(f'page {i + 1}: {a} / {b}', j is not None, texts[at:at + 3]); at = j or at
g = lambda w, k: [int(x, 16) for x in w[w.index(k) + 1].split(',')]; talk = [w for w in S if w[2] == 'step' and int(w[3]) == 6]
check('while he talks: the Doctor on the ground, Wily above him in the middle of the bubble', talk and all(g(w, 'doc')[0] == 0xA5 and g(w, 'doc')[2] == 0xA0 and g(w, 'bubble')[1] < 0x70 and abs(g(w, 'bubble')[0] - g(w, 'doc')[1]) <= 1 and 0 <= g(w, 'bubble')[1] - g(w, 'wily')[1] <= 6 for w in talk), talk[:2])
check('"Tyrant" from when he appears, not before', all((w[5] == '07') == (5 <= int(w[3]) < 9) for w in S if w[2] == 'step' and int(w[3]) not in (0, 9)), [w for w in S if w[2] == 'step'][:3])
check('the stage goes on', any(w[1] == 'gone' for w in S), S[-2:]); sys.exit(1 if bad else 0)
