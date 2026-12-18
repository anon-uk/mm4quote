"""Black Wind bats fetch pickups and come back (user, 2026-12-18: "can the black wind bats
have the ability to pick up health/weapon/e tanks and other pickups and bring them back to
mega man so long as mega man is close enough, if the bat comes back to mega man like it
doesn't find a target or it misses it's target or picks up a item and brings it back, mega
man gains back a ring"). Mesen 2, Misery's stage start (checkpoint 0, open floor, no enemy).

Cases: (1) a small health pickup (+2) 40 px behind Mega Man: the bat flies to it, carries it back,
Mega Man collects it (HP rises) and the shield gets its ring back; (2) nothing to fetch or
hit: the bat turns back and the ring returns; (3) the shield's own 6th bat comes back as a
one-ring shield; (4) a bat that comes back while the 6th is still out: the shield returns
with 2 rings.
Fixtures (RAM writes, not play): the weapon given full; the pickup is MM4's dropped-item
object written into slot 20 (type $9D, anim $1B, $3B:BBC3, as Explosion_DropRoll makes
it); HP set to 10 before the fetch; in cases 3/4 the bats sent by the first presses are
removed so the next press has a free slot.
    python3 -I tools/verify_bat_fetch.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run
fails = 0
def check(name, ok, detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + (f' ({detail})' if detail else ''), flush=True)
    fails += not ok

PAGE, MX, MY = 0, 128, 84            # Mega Man at the stage start (checked below)
def setup():
    q = Run().start_stage('toad').read('start', 0x348, 0x330, 0x378)
    q.write(0xB4, 0x9C)                                      # Misery's weapon, full
    q.hold(6, 'start').wait(40).hold(6, 'down').wait(8).hold(6, 'start').wait(60)
    q.hold(2, 'b').wait(10).read('shield', 0xA0, 0x301, 0x559)
    return q
ST = (0x301, 0x559, 0x302, 0x303, 0x603B)

# 1: fetch
q = setup().write(0xB0, 0x80 | 10)
for a in range(0x300, 0x5D0, 0x18): q.write(a + 20, 0)
for a, v in ((0x300, 0x9D), (0x558, 0x1B), (0x468, 0x14), (0x480, 0xFF), (0x588, 0xC3),
             (0x5A0, 0xBB), (0x528, 0x80), (0x330, MX - 40), (0x348, PAGE), (0x378, MY - 24)):
    q.write(a + 20, v)
q.wait(30).hold(2, 'b').wait(1)
for f in range(160):
    q.wait(1).read(f'f{f}', 0x302, 0x498 + 2, 0x300 + 20, 0x330 + 20, 0x378 + 20, 0xB0, 0x559, 0x332, 0x37A)
    if f in (10, 30, 40):
        q.snap(str(f))
z = q.go()
check('fixture: stage start where planned', z.reads.get('start') == [PAGE, MX, MY], z.reads.get('start'))
check('fixture: shield up', z.reads.get('shield') == [4, 0x0F, 0x01], z.reads.get('shield'))
rows = [z.reads.get(f'f{f}', []) for f in range(160)]
modes = [r[1] for r in rows if r and r[0] == 0x0E]
check('fetch: the bat flies to the pickup, then carries it (modes 1, 2)', 1 in modes and 2 in modes, sorted(set(modes)))
carried = [r for r in rows if r and r[0] == 0x0E and r[1] == 2 and r[2] == 0x9D]
check('fetch: the pickup hangs under the bat', bool(carried) and all(r[3] == r[7] and r[4] == (r[8] + 6) & 255 for r in carried[1:]),
      carried[:2])
got = next((f for f, r in enumerate(rows) if r and r[2] == 0), None)
check('fetch: Mega Man collects it (pickup gone, HP up)', got is not None and rows[-1][5] & 31 > 10, (got, rows[-1][5] & 31 if rows[-1] else None))
check('fetch: the bat comes back, the shield gets its ring (5 -> 6 rings)', rows[0][6] == 0x0C and rows[-1][0] == 0 and rows[-1][6] == 0x01,
      (hex(rows[0][6]) if rows[0] else None, rows[-1][:1], hex(rows[-1][6]) if rows[-1] else None))
z.save_grid('build/shots/verify_bat_fetch.png', cols=3)

# 2-4: no target; the 6th bat; a ring owed while the 6th is out
q = setup()
q.hold(2, 'b').wait(1).read('miss0', *ST)
for f in range(200):
    q.wait(1).read(f'm{f}', *ST, 0x498 + 2)
for k in range(6):                                      # down to the shield itself
    q.hold(2, 'b').wait(1).read(f'p{k}', *ST)
    if k < 5:
        q.write(0x302, 0).write(0x303, 0).wait(2)
for f in range(200):
    q.wait(1).read(f's{f}', *ST)
q.wait(10).read('one', *ST)
z = q.go()
m = [z.reads.get(f'm{f}', []) for f in range(200)]
check('no target: the bat turns back (mode 3)', any(r and r[2] == 0x0E and r[5] == 3 for r in m), sorted({r[5] for r in m if r and r[2] == 0x0E}))
check('no target: back at Mega Man, the ring returns', z.reads.get('miss0', [0, 0])[1] == 0x0C and m[-1][1] == 0x01 and m[-1][2] == 0,
      (z.reads.get('miss0'), m[-1]))
check('six presses: the 6th turns the shield into a bat', z.reads.get('p5', [0])[0] == 0x0E, z.reads.get('p5'))
check("the shield's own bat comes back as a one-ring shield", z.reads.get('one', [0, 0])[:2] == [0x0F, 0x10], z.reads.get('one'))

q = setup()
for k in range(6):
    q.hold(2, 'b').wait(1).read(f'p{k}', *ST)
    if k < 4:
        q.write(0x302, 0).write(0x303, 0).wait(2)
for f in range(220):
    q.wait(1).read(f'r{f}', *ST)
z = q.go()
r = [z.reads.get(f'r{f}', []) for f in range(220)]
check('fixture: the 5th bat and the shield (6th) both out', z.reads.get('p5', [0, 0, 0])[0] == 0x0E and z.reads.get('p5')[2] == 0x0E, z.reads.get('p5'))
check('a bat back while the 6th is out is owed (MS_PEND 1)', any(x and x[0] == 0x0E and x[4] == 1 for x in r))
check('the 6th comes back: the shield has 2 rings', r[-1][:2] == [0x0F, 0x0F] and r[-1][4] == 0, r[-1])
print('all passed' if not fails else f'{fails} FAILED')
sys.exit(1 if fails else 0)
