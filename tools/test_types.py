"""CPU-free: what of MM4's is still played must find its own objects and pictures in the ROM (2026-12-26: the Cockroach Twins' explosions had been
given to other enemies, and Strike the Earth lay on Doc Robot's tiles).

1. Dr. Cossack's four stages ($22 = 8-11) are MM4's: every object placed there, what it creates and what it turns into when it dies must
   have MM4's own entries in the type tables, except the pairs in MOVED.
2. No generated file (hack/gen) has lost bytes that weren't empty to another one, except the places in REPLACED.

    python3 -I tools/test_types.py        (needs build/vanilla.nes, megaman4-disassembly/)"""
import re, sys
from pathlib import Path
v, m = Path('build/vanilla.nes').read_bytes(), Path('build/mm4quote.nes').read_bytes(); bad = 0
MOVED = {0x49: 0xAB, 0x4A: 0xAF}                       # hack/boss_health.asm: MM4's type -> ours
REPLACED = {'gen/mario_desert.asm', 'gen/cv3_ai.asm', 'gen/stage_select.asm', 'gen/docrobot_presentation.asm', 'gen/docrobot_stages.asm', 'gen/doctor_stages.asm',
            'gen/dmc_bass.asm', 'gen/plains_data.asm', 'gen/agents_select.asm', 'gen/grasstown_data.asm', 'gen/shovel_enemies.asm'}   # tables that a later file changes on purpose
def check(what, ok, more=''):
    global bad
    print('PASS' if ok else 'FAIL', what, '' if ok else more); bad += not ok
o = lambda bank, a: 16 + bank * 8192 + (a & 0x1FFF)
row = lambda d, t: [d[o(0x3A, x) + t] for x in (0x8413, 0x84E3, 0x85B3, 0x8683, 0x8753)]      # contact damage, what it dies into, code's bank and address
placed = lambda d, i: [d[o(0x38, x) + i] for x in (0x817F, 0x820F, 0x829F, 0x832F, 0x83BF, 0x844F)]
entries = {}
for t in range(0xD0): r = row(v, t); entries.setdefault(r[2], []).append((r[4] << 8 | r[3], t))
def owners(bank, a): e = [(x, t) for x, t in sorted(entries.get(bank, [])) if x <= a]; return [t for x, t in e if x == e[-1][0]] if e else []
code = []
for f in ('bank35.asm', 'bank38_3F.asm'):
    for l in Path('megaman4-disassembly', f).read_text(errors='replace').splitlines():
        if q := re.match(r'\s*(.*?)\s*;\s*\$([0-9A-F]{6})', l): code.append((q[1], int(q[2], 16)))
makes = {}
for i, (c, a) in enumerate(code):
    if re.match(r'STA \$0300,[xy]$', c):
        for c2, _ in reversed(code[max(0, i - 5):i]):
            if q := re.match(r'LDA #\$(\w\w)$', c2):
                for t in owners(a >> 16, a & 0xFFFF): makes.setdefault(t, set()).add(int(q[1], 16))
            if c2.startswith('LDA'): break
for s in range(8, 12):
    a = o(0x20 + s, 0xB100); n = next(i for i in range(128) if m[a + i] == 0xFF); ids = set(m[a + 0x180:a + 0x180 + n])
    check(f'stage {s}: {n} objects as MM4 places them', m[a:a + n] == v[a:a + n] and all(placed(m, i) == placed(v, i) for i in ids)); todo = [placed(v, i)[1] for i in ids]; seen, wrong = {}, []
    for t in todo: seen[t] = [t]
    while todo:
        t = todo.pop(); w, ours = row(v, t), MOVED.get(t, t); w[1] = MOVED.get(w[1], w[1])
        if row(m, ours) != w: wrong.append('>'.join('%02x' % x for x in seen[t]))
        for k in makes.get(t, set()) | ({row(v, t)[1]} - {0}):
            if k < 0xD0 and k not in seen: seen[k] = seen[t] + [k]; todo.append(k)
    check(f'stage {s}: the {len(seen)} types they lead to are MM4\'s', not wrong, wrong)
files = set()
def walk(f):
    for x in re.findall(r'^\s*incsrc \.\./hack/([\w/.]+)', Path('hack', f).read_text(errors='ignore'), re.M):
        if x not in files: files.add(x); walk(x)
walk('main.asm')
for x in sorted(f for f in files if f.startswith('gen/') and f not in REPLACED):
    bank = org = None; lost = []
    for l in Path('hack', x).read_text(errors='ignore').splitlines():
        l = l.split(';')[0].strip()
        if q := re.match(r'bank \$?(\w+)$', l): bank = int(q[1], 16)
        elif q := re.match(r'org \$(\w{4})$', l): org = int(q[1], 16)
        elif l.startswith('db ') and org is not None and bank is not None:
            d = l[3:].split(',')
            lost += [(bank, org + k) for k, b in enumerate(d) if re.fullmatch(r'\s*\$\w\w\s*', b) and int(b.strip()[1:], 16) not in (0, 255, m[o(bank, org + k)])]; org += len(d)
        elif re.match(r'[A-Z]{3}\b|dw|fill|org', l): org = None
    lost = [w for w in lost if w not in ((0x1E, 0x8A51), (0x1E, 0x8A52))]        # track $07's pointer: "Tyrant" (tools/mmu_menus.py)
    if lost: check(f'{x} is whole in the ROM', False, (len(lost), ['%02X:%04X' % w for w in lost[:4]]))
print('all passed' if not bad else f'{bad} FAILED'); sys.exit(1 if bad else 0)
