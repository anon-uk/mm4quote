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


def test_twins_ai():
    cpu = CPU(banks=(60, 0x56))
    sfx = []
    cpu.stubs[symbols['Sound_Play']] = lambda c: sfx.append(c.a)
    cpu.stubs[0xF446] = lambda c: None
    # Setup main slot 23 ($17) and partner slot 22 ($16)
    cpu.x = 23
    cpu.ram[0x0498 + 23] = 22
    cpu.ram[0x0450 + 23] = 31
    cpu.ram[0x0467] = 31
    cpu.ram[0xBF] = 31
    cpu.ram[0x04F8 + 22] = 400 & 0xFF
    cpu.ram[0x0510 + 22] = 400 >> 8
    # Step 461 ticks -> CW (0) reverses to CCW (1)
    for _ in range(461):
        cpu.call(symbols['Twins_Orbit'])
    assert cpu.ram[0x04F8 + 23] == 1, cpu.ram[0x04F8 + 23]
    # Drop HP below 19 -> end of CCW enters low-HP pause (state 2) & both heads state 4
    cpu.ram[0x0450 + 23] = 18
    dur = cpu.ram[0x04F8 + 22] + 256 * cpu.ram[0x0510 + 22]
    for _ in range(dur + 62):
        cpu.call(symbols['Twins_Orbit'])
    assert cpu.ram[0x04F8 + 23] == 2, cpu.ram[0x04F8 + 23]
    assert cpu.ram[0x0468 + 23] == 4 and cpu.ram[0x0468 + 22] == 4
    # Partner damage forwarding & lethal hit -> $29 fortress clear
    cpu.x = 22
    cpu.ram[0x0146] = 23
    cpu.ram[0x0317] = 0xA6
    cpu.ram[0x0467] = 3
    cpu.ram[0xBF] = 3
    cpu.ram[0x05CF] = 0
    cpu.ram[0x0450 + 22] = 0x40 - 2
    cpu.call(symbols['Twins_PartnerDmg'])
    assert cpu.ram[0x0467] == 1 and cpu.ram[0xBF] == 1 and cpu.ram[0x0450 + 22] == 0x40
    # Lethal partner hit clears main boss into $29 and kills partner slot 22
    cpu.ram[0x05CF] = 0
    cpu.ram[0x0450 + 22] = 0x40 - 3
    killed = []
    cpu.stubs[0xDC00] = lambda c: killed.append(c.x)
    cpu.call(symbols['Twins_PartnerDmg'])
    assert cpu.ram[0x0317] == 0x29 and cpu.ram[0x0467] == 0 and 23 in killed and 22 in killed


def test_doctor_boss_ai():
    cpu = CPU(banks=(60, 0x4F))
    sfx = []
    anims = []
    cpu.stubs[symbols['Sound_Play']] = lambda c: sfx.append(c.a)
    cpu.stubs[0xF446] = lambda c: anims.append(c.a)
    cpu.stubs[0xF4DC] = lambda c: None
    cpu.stubs[0xF4F6] = lambda c: None
    # Doctor Form 1: 4th warp (count1 == 3) triggers mid-air burst (state 30) at Y < 176
    cpu.x = 23
    cpu.ram[0x0317] = 0xBC
    cpu.ram[0x0468 + 23] = 100
    cpu.ram[0x0480 + 23] = 58
    cpu.ram[0x0498 + 23] = 3
    cpu.ram[0x0378 + 23] = 96
    cpu.call(symbols['DoctorWarp'])  # tick 58: appear strip $67
    assert anims[-1] == 0x67 and cpu.ram[0x0378 + 23] < 120
    cpu.ram[0x0480 + 23] = 68
    cpu.call(symbols['DoctorWarp'])  # tick 68: mid-air burst state 30
    assert cpu.ram[0x0468 + 23] == 30 and cpu.ram[0x0378 + 23] < 120 and anims[-1] == 0x55
    # Muscle Doctor: dash windup is invulnerable ($81) and launch plays whoosh SFX ($24)
    cpu.ram[0x0317] = 0xC0
    cpu.ram[0x0468 + 23] = 30
    cpu.ram[0x0480 + 23] = 24
    cpu.call(symbols['MuscleTick'])
    assert cpu.ram[0x0468 + 23] == 32 and 0x24 in sfx and anims[-1] == 0x61


if __name__ == '__main__':
    test_ogre_clock()
    test_archer()
    test_twins_ai()
    test_doctor_boss_ai()
    print('Passed Ogre clock, archer, Twin Dragons AI, and Doctor Form 1/2 AI checks')
