"""Mesen: the Balcony Doctor's Red Crystal stays with him in both forms, and his RAM is his own.

The crystal steers to DR_TX/DR_TY. They once lay on the bass channel's state, which sent the crystal off the top of the screen;
the shake timer lay on the Wire's use count. Walks to the real arena, then samples every 4 frames.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesen import Run

ROM = sys.argv[1] if len(sys.argv) > 1 else 'build/mm4quote_wire.nes'
SLOTS = range(0x10, 0x18)
FIELDS = [b+s for b in (0x300, 0x330, 0x378, 0x468) for s in SLOTS] + [0x60F6, 0x60F7, 0x60E7]
USES = 2
run = Run(ROM, fresh_save=True, zero_ram=True).wait(840)
for _ in range(2):
    run.tap('start', after=90)
run.wait(90).hold(4, 'b', 'a').wait(327).hold(28, 'right', 'a').hold(240, 'right').wait(20)
for _ in range(28):
    run.write(0x3C, 60).hold(29, 'right', 'a').hold(30, 'right')
run.hold(200, 'right').write(0x60E7, USES)


def sample(tag, frames):
    for i in range(0, frames, 4):
        if i % 32 == 0:
            run.write(0x3C, 60).write(0xB0, 0x9C)
        run.wait(4).read(f'{tag}{i:04d}', *FIELDS)
        if i % 80 == 0:
            run.snap(f'{tag}{i}')


sample('a', 560)
run.write(0x3C, 60).until(0x56F, 0x6F, 300, 'vanish').until(0x56F, 0x50, 160, 'land').hold(10, 'left').hold(2, 'right')
run.write(0x467, 1).tap('b', after=45).until(0xBF, 31, 200, 'beast refill')
sample('b', 720)
res = run.go()
res.save_grid('build/doctor-sections/doc3_crystal.png', cols=4)
assert not res.timeout, res.timeout
for tag, kind in (('a', 0xBC), ('b', 0xC0)):
    worst = near = n = 0
    for key in sorted(k for k in res.reads if k[0] == tag and k[1:].isdigit()):
        v = res.reads[key]
        types, xs, ys, states = (v[i*8:i*8+8] for i in range(4))
        assert types[7] == kind, (key, hex(types[7]))
        crystal = [i for i in range(8) if types[i] == 0xBB and states[i] == 3]
        assert len(crystal) == 1, (key, 'crystals', len(crystal))
        i, (tx, ty, uses) = crystal[0], v[32:]
        dist = max(abs(xs[i]-tx), abs(ys[i]-ty))
        worst, near, n = max(worst, dist), near+(dist <= 24), n+1
        assert uses == USES, (key, "the Wire's use count changed", uses)
    print(f'form {"ab".index(tag)+1}: within 24 px of its target in {near}/{n} samples, farthest {worst}')
    # Only a teleport or a leap may leave it behind, never by more than the arena.
    assert near > n*0.6 and worst < 190, (tag, near, n, worst)
print("Passed: the Red Crystal follows both forms; the Wire's use count is untouched")
