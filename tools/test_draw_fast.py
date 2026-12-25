"""The unrolled loops of hack/draw_fast.asm against the loops they stand for, on random input (CPU level):
the sprite loop against MM4's $3E:DDC3, clearing OAM against $C42C, the energy bar against Core_Bar's own loop."""
import os, random, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM
SYM = {m[2]: int(m[1], 16) for m in re.finditer(r'base \$([0-9a-f]+); ([\w.]+):', open('build/mm4quote.sym').read())}
SRC = ROM[0x85 * 8192:0x85 * 8192 + 0x300]; RAM = 0x6D00; at = lambda n: RAM + SYM[n] - SYM['Fast_Src']
fails = 0; rnd = random.Random(4)
def check(name, ok, detail=''):
    global fails; print(('PASS ' if ok else 'FAIL ') + name + (f' ({detail})' if detail else '')); fails += not ok
def cpu(**zp):
    c = CPU(banks=(0x80, 0x81))
    for i, v in enumerate(SRC): c.sram[RAM - 0x6000 + i] = v
    for i in range(256): c.ram[0x200 + i] = OAM[i]
    for k, v in zp.items(): c.ram[int(k[1:], 16)] = v
    return c
def out(c): return bytes(c.ram[0x200:0x300]), c.ram[0x97]
bad = []; hidden = full = 0
for n in range(3000):
    OAM = bytes(rnd.randrange(256) for _ in range(256)); size = rnd.choice((1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 16, 23, 27, 36)); reach = rnd.choice((16, 32, 56, 127))
    tiles = [rnd.randrange(256) for _ in range(2 * size + 2)]; offs = [rnd.randint(-reach, reach) & 255 for _ in range(2 * size + 2)]
    zp = dict(_00=0, _01=rnd.randrange(0x88), _02=0x00, _03=0x05, _04=size - 1, _05=0x00, _06=0x06, _10=rnd.choice((0, 0x40)), _11=rnd.choice((0, 0x20)), _12=rnd.randrange(256), _13=rnd.randrange(256), _97=rnd.randrange(64) * 4, _EF=0)
    if n % 40 == 0: zp[rnd.choice(('_00', '_EF'))] = 120                                      # MM4's own loop has to go on with these
    if n % 41 == 0: zp['_01'] = 0x88
    r = []
    for entry in ('new', 'old'):
        c = cpu(**zp); c.y = 1
        for i, v in enumerate(tiles): c.ram[0x500 + i] = v
        for i, v in enumerate(offs): c.ram[0x600 + i] = v
        c.x = zp['_97']
        if entry == 'new': c.call(at('Draw_Fast'))
        elif zp['_97']: c.call(0xDDC3)
        r.append(out(c))
    a, b = r; free = b[1] or 256                                                             # past $97 the bytes are not shown: one is left half written by either loop
    clean = lambda o: bytes(v for i, v in enumerate(o[0]) if i < free or (i % 4 == 0 and i == free))
    if a[1] != b[1] or clean(a) != clean(b): bad.append((n, size, zp, a[1], b[1]))
    hidden += zp['_97'] and b[1] and b[1] - zp['_97'] < 4 * size; full += zp['_97'] != 0 and b[1] == 0
check('sprite loop: 3000 random objects come out as MM4 draws them', not bad, bad[:1] or f'{hidden} partly outside, {full} filled OAM')
check('the cases that matter were among them', hidden > 300 and full > 300)
OAM = bytes(rnd.randrange(256) for _ in range(256)); r = []
for v in (4,):
    c = cpu(_97=v); c.call(0xC421); a = out(c)[0]; check('$C421 hides all 64 sprites and leaves the rest', all(a[i] == (0xF8 if i % 4 == 0 else OAM[i]) for i in range(256)) and c.x == 0)
c = cpu(_97=0x40); c.call(0xC421); a = out(c)[0]; check('$C421 from $97 on, as MM4', all(a[i] == (0xF8 if i % 4 == 0 and i >= 0x40 else OAM[i]) for i in range(256)))
bad = []
for value in range(29):
    for x in (4, 0x40, 0xE4):
        c = cpu(_00=value, _01=2, _02=0x28, _97=x); c.x = x; c.call(at('Bar_Fast')); a = out(c); want = bytearray(OAM); left = value
        for k in range(7): want[x + 4 * k:x + 4 * k + 4] = bytes((0x48 - 8 * k, 0x80 | min(left, 4), 2, 0x28)); left = max(0, left - 4)
        if a != (bytes(want), (x + 28) & 255): bad.append((value, x))
check('energy bar: every value, 0-28', not bad, bad[:3])
print('all passed' if not fails else f'{fails} FAILED'); sys.exit(bool(fails))
