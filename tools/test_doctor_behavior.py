"""Section tests for assembled Doctor stage AI. No full-game input script."""
from pathlib import Path
import re
from cpu6502 import CPU

symbols = {name:int(addr,16) for addr,name in re.findall(
    r'base \$([\da-f]+); (\w+):', Path('build/mm4quote.sym').read_text())}


def test_ogre_clock():
    cpu = CPU(banks=(60,0x56))
    cpu.x = 23
    active = []
    for frame in range(1,61):
        cpu.call(symbols['OgreClock'])
        if not cpu.z:
            active.append(frame)
    assert len(active)==50
    assert [active[t-1] for t in (30,40,50)] == [35,47,59]


def test_archer():
    for height in (80,128):
        cpu = CPU(banks=(60,0x5C))
        cpu.x = 23
        cpu.ram[0x330],cpu.ram[0x347] = 60,160
        cpu.ram[0x378],cpu.ram[0x38F] = height,128
        cpu.ram[0x317] = 0x7A
        for frame in range(1,52):
            if frame==15:
                # Cross to the other side after the bow is drawn.
                cpu.ram[0x330],cpu.ram[0x378] = 200,208-height
            assert cpu.ram[0x316]==0
            cpu.call(symbols['Hell_Archer'])
        assert cpu.ram[0x316]==0x7A and cpu.ram[0x56E]==0x96
        cpu.x = 22
        def velocity():
            return tuple(cpu.rd(base+22)+256*cpu.rd(base+46) for base in (0x7D00,0x7D30))
        initial = (65536-640,65536-640 if height==80 else 0)
        assert velocity()==initial,velocity()
        moves = []
        for name in ('CS_MoveSolid','CS_MoveFree'):
            cpu.stubs[symbols[name]] = lambda c,n=name: moves.append(n)
        for _ in range(13):
            cpu.call(symbols['ArrowTick'])
            assert velocity()==initial
        assert moves == ['CS_MoveFree']*4+['CS_MoveSolid']*9
        cpu.call(symbols['ArrowTick'])
        assert velocity()==(65536-480,(65536-480 if height==80 else 0)+11),velocity()


if __name__ == '__main__':
    test_ogre_clock()
    test_archer()
    print('Passed Ogre clock, locked aim, arrow release, speed and gravity')
