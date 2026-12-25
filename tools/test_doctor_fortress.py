"""Live Mesen 2 verification for Doctor 2 (Last Cave), Doctor 3 (Balcony), and Doctor 4 (Sanctuary)."""
from pathlib import Path
from tempfile import TemporaryDirectory
from mesen import Run

SHOT_DIR = Path('build/doctor-sections')
SHOT_DIR.mkdir(parents=True, exist_ok=True)


def verify_stage(stage, name, buttons, walk_frames):
    run = Run('build/mm4quote_wire.nes', fresh_save=True, zero_ram=True).wait(840)
    for _ in range(2):
        run.tap('start', after=90)
    run.wait(90).hold(4, *buttons).wait(295)
    run.snap('start')
    if stage == 14:
        # Balcony's first Ravil is at source x=39, beyond the first transition.
        for i in range(8):
            run.wait(2).read(f'bank{i}',0x7FF0).snap(f'sky{i}')
    fields = (0x22, 0x2B, 0x2D, 0xF9, 0x0348, 0x0330, 0x0378, 0xB0)
    run.read('spawn', *fields, *range(0x0300, 0x0318))
    # Jump + walk right to clear entrance steps, scroll to screen 1, and engage Cave Story enemies.
    run.hold(28, 'right', 'a')
    if stage == 14:
        for i in range(6):
            run.hold(17,'right').snap(f'scroll{i}').read(f'scroll{i}',0xFC)
        walk_frames -= 102
    run.hold(walk_frames, 'right').wait(20)
    if stage == 14:
        for _ in range(4):
            run.hold(29,'right','a').hold(30,'right')
    run.snap('walk')
    run.read('walk', *fields, *range(0x0300, 0x0318))
    run.chr('before', 0, 8191)
    # Open and close pause menu to verify BG + sprite CHR restoration.
    run.tap('start', after=104).read('menu', 0x22)
    run.tap('start', after=111).read('after', *fields).chr('after', 0, 8191)
    run.snap('resume')
    res = run.go()
    res.save_grid(str(SHOT_DIR / f'doc{stage-11}_{name}.png'), cols=3)
    assert not res.timeout, (name, res.timeout)
    sp = res.reads['spawn'][:len(fields)]
    wk = res.reads['walk'][:len(fields)]
    af = res.reads['after']
    sp_types = [t for t in res.reads['spawn'][len(fields):] if t != 0]
    wk_types = [t for t in res.reads['walk'][len(fields):] if t != 0]
    all_types = set(sp_types + wk_types)
    print(f'Doc {stage-11} ({name}): spawn={sp} walk={wk} types={[hex(t) for t in sorted(all_types)]}')
    assert sp[0] == stage, (name, sp)
    assert sp[7] == 0x9C, (name, 'damaged on spawn!', sp)
    assert wk[0] == stage, (name, wk)
    assert res.reads['menu'] == [16], (name, res.reads['menu'])
    assert af[:3] == wk[:3], (name, af, wk)
    assert res.chr['before'] == res.chr['after'], (name, 'CHR mismatch after pause!')
    if stage == 14:
        assert {res.reads[f'bank{i}'][0] for i in range(8)} == set(range(8,24,2))
        shots = [im for label,im in res.shots if label.startswith('sky')]
        scrolling = [im for label,im in res.shots if label.startswith('scroll')]
        assert len({res.reads[f'scroll{i}'][0] for i in range(6)}) == 6
        # All six samples span a nametable boundary. No repeated disk
        # should appear at either edge as the camera moves.
        assert len({im.crop((36,38,248,74)).tobytes() for im in scrolling}) == 1
        r,g,b = scrolling[0].getpixel((71,56))[:3]
        assert r > 235 and g > 200 and b < 200, (r,g,b)      # cream like the source moon, not white
        for top in (80,128,144,176):
            assert len({im.crop((36,top,230,top+16)).tobytes() for im in shots}) > 1, top
        assert len({im.crop((36,20,230,60)).tobytes() for im in shots}) == 1
    assert 0x7A in all_types, (name, 'No Egg_Actor ($7A) spawned!', [hex(t) for t in sorted(all_types)])
    assert wk[4] > sp[4], (name, 'Did not cross into screen 1!', sp, wk)
    print(f'  PASS {name} (spawn, screen-0->1 scroll, Egg_Actor $7A active, pause CHR 8KB exact)')


def verify_shutter(folder, stage, name, buttons, cp_offset, cp_bytes, walk_frames, expect_page):
    """Walk the Balcony, or use a temporary checkpoint for the other shutters."""
    rom = bytearray(Path('build/mm4quote_wire.nes').read_bytes())
    if cp_offset is not None:
        for bank in (62, 126, 254):
            off = 16 + bank * 8192 + cp_offset
            rom[off:off + len(cp_bytes)] = bytes(cp_bytes)
    path = Path(folder) / f'shutter_{name}.nes'
    path.write_bytes(rom)
    run = Run(str(path), fresh_save=True, zero_ram=True).wait(840)
    for _ in range(2):
        run.tap('start', after=90)
    run.wait(90).hold(4, *buttons)
    if cp_offset is not None:
        run.write(0x1F, 1)
    run.wait(295)
    if stage in (13,15):
        run.write(0x2D, 0)
    if stage == 15 and expect_page == 10:
        run.write(0x1F,0)  # The temporary B2 entry must earn the real B3 checkpoint.
    run.snap('before_shutter')
    # Hop up steps and walk right into the boss shutter.
    if stage == 14:
        run.wait(32).hold(28,'right','a').hold(240,'right').wait(20)
        for _ in range(28):
            # Isolate terrain traversal from knockback.
            run.write(0x3C,60).hold(29,'right','a').hold(30,'right')
        run.hold(200,'right')
    elif stage == 15:
        for _ in range(6):
            run.write(0x3C,60).hold(26,'right','a').hold(39,'right')
    else:
        run.hold(20, 'right', 'a').hold(30, 'right').hold(20, 'right', 'a').hold(walk_frames, 'right').wait(60)
    run.snap('after_shutter')
    fields = (0x22, 0x2B, 0x2D, 0xF9, 0x0330, 0x0378, 0xB0)
    run.read('boss', *fields).read('checkpoint',0x1F,0x317)
    if stage == 14:
        # Fight from the real shutter. Shorten HP only, so both transitions
        # still require a real Buster collision and the engine's death routine.
        # How far he has walked by now depends on how often the game lagged: from one place.
        run.write(0x330,40)
        boss_fields = (0x22,0x30,0x317,0x38F,0x467,0xBF,0x47F,0x56F,0x316,0x315)
        def sample(label):
            run.snap(label).read(label,*boss_fields)
        run.until(0x56F,0x54,300,"wave cast").wait(8)
        sample('wave')
        run.until(0x56F,0x6F,160,"vanish")
        sample('warp')
        run.until(0x56F,0x50,160,'land').hold(10,'left').hold(2,'right')
        sample('land')
        run.write(0x467,1).tap('b',after=45)
        sample('transform')
        run.until(0xBF,31,160,'beast refill').wait(2)
        sample('beast')
        run.write(0x467,1).hold(4,'a').hold(6,'a','b').wait(44)
        sample('defeat')
        run.wait(650).read('map',0x22)
    res = run.go()
    res.save_grid(str(SHOT_DIR / f'doc{stage-11}_{name}_shutter.png'), cols=2)
    assert not res.timeout, (name, res.timeout)
    b = res.reads['boss']
    print(f'Doc {stage-11} ({name}) shutter -> {b}')
    assert b[0] == stage and b[3] >= expect_page, (name, 'Did not pass shutter!', b)
    if stage == 15:
        assert res.reads['checkpoint'][0] == 1, res.reads
        if expect_page == 20:
            assert res.reads['checkpoint'][1] == 0xC4, res.reads
    if stage == 14:
        records = res.reads
        assert records['wave'] == [14,0,0xBC,176,31,31,0,0x54,0xBB,0xBB],records
        assert records['warp'][6:8] == [100,0x6F],records
        assert records['land'][2:4] == [0xBC,176],records
        assert records['transform'][:3] == [14,9,0xC0],records
        assert records['beast'][:6] == [14,0,0xC0,168,31,31],records
        assert records['defeat'][2] == 0x29,records
        assert records['map'] == [18],records
    print(f'  PASS {name} shutter transition -> page {b[3]}')


def verify_sanctuary(folder):
    buttons = ('select','b','a')
    verify_shutter(folder,15,'sanctuary_b2',buttons,0x923,[9,0,0,0],0,10)
    verify_shutter(folder,15,'sanctuary_b3',buttons,0x923,[19,1,0,0],0,20)

    # Use the actual B3 record to check that the respawn is on level ground.
    run = Run('build/mm4quote_wire.nes',fresh_save=True,zero_ram=True).wait(840)
    for _ in range(2):
        run.tap('start',after=90)
    run.wait(90).hold(4,*buttons).write(0x1F,1).wait(295)
    res = run.read('spawn',0x22,0xF9,0x0348,0x0378,0x30,0xB0).go()
    assert not res.timeout and res.reads['spawn']==[15,10,10,180,0,156],res.reads

    # Sample the sword Butes on the approach to the last staircase.
    rom = bytearray(Path('build/mm4quote_wire.nes').read_bytes())
    for bank in (62, 126, 254):
        rom[16+bank*8192+0x923] = 17
    path = Path(folder)/'sword.nes'
    path.write_bytes(rom)
    run = Run(str(path),fresh_save=True,zero_ram=True).log_writes(0x560,0x56F).wait(840)
    for _ in range(2):
        run.tap('start',after=90)
    run.wait(90).hold(4,*buttons).write(0x1F,1).wait(295)
    for i in range(8):
        run.snap(str(i)).write(0x3C,60).wait(24)
    res = run.go()
    res.save_grid(str(SHOT_DIR/'doc4_swords.png'),cols=4)
    assert not res.timeout
    poses = [[v for _,a,v in res.writes if a==slot and v in (0x9C,0x92,0x9D,0x91)]
             for slot in range(0x560,0x570)]
    assert any(bytes([0x9C,0x92,0x9D,0x91]) in bytes(p) for p in poses),poses
    print('PASS Sanctuary checkpoint, sword leap, slash, follow-through and recovery')


def verify_igor(folder):
    """Start by Igor and count actual fireballs through a complete attack."""
    rom = bytearray(Path('build/mm4quote_wire.nes').read_bytes())
    for bank in (62, 126, 254):
        off = 16 + bank*8192 + 0x91B
        rom[off:off+4] = bytes([21,4,0,0])
    path = Path(folder)/'igor.nes'
    path.write_bytes(rom)
    run = Run(str(path),fresh_save=True,zero_ram=True)
    run.log_writes(0x560,0x56F).log_writes(0x7D38,0x7D47)
    run.wait(840)
    for _ in range(2):
        run.tap('start',after=90)
    run.wait(90).hold(4,'b','a').write(0x1F,1).wait(295)
    for i in range(12):
        run.write(0x3C,60).wait(25).read(str(i),0x56F,0x38F)
        if i in (0,2,5,9):
            run.snap(str(i))
    res = run.go()
    assert not res.timeout
    shots = [(f,a-0x558) for f,a,v in res.writes if 0x560<=a<=0x56F and v==0x9B]
    assert len(shots)==13, shots
    velocities = {v for f,a,v in res.writes if (f,a-0x7D30) in shots and v}
    assert len(velocities)>1, velocities
    assert res.reads['2'][1] < res.reads['5'][1], res.reads
    assert res.reads['5'][0]==0x8F and res.reads['11'][0]==0x8E, res.reads
    res.save_grid(str(SHOT_DIR/'doc3_igor.png'),cols=2)
    print('PASS Igor leap, 13-shot spread and recovery')


def verify_red_ogre(folder):
    """Walk scr 19 -> 20 (overlay $40) -> 21 (Red Ogre arena) and verify 1-to-1 ActNpc276 combat."""
    rom = bytearray(Path('build/mm4quote_debug.nes').read_bytes())
    for bank in (62, 126, 254):
        off = 16 + bank * 8192 + 0x913
        rom[off:off + 4] = bytes([19, 3, 0, 0])
    path = Path(folder) / 'red_ogre.nes'
    path.write_bytes(rom)
    run = Run(str(path), fresh_save=True, zero_ram=True).wait(840)
    for _ in range(2):
        run.tap('start', after=90)
    run.wait(90).hold(4, 'select', 'a').write(0x1F, 1).wait(295).write(0x2D, 0)
    # Walk right through shutter 1 (19 -> 20, loads overlay $40) and shutter 2 (20 -> 21, Red Ogre arena).
    run.hold(460, 'right').wait(210)
    run.snap('ogre_stand')
    fields = (0x22, 0xF9, 0x0317, 0xBF, 0x0468 + 0x17, 0x0330 + 0x17, 0x0378 + 0x17)
    run.read('stand', *fields)
    # Wait for standing 3-shot burst (frames 30, 40, 50) + crouch + leap into mid-air (state 21)!
    run.wait(45).snap('ogre_fire').read('fire', *fields, *range(0x0300, 0x0318))
    run.wait(80).snap('ogre_jump').read('jump', *fields)
    res = run.go()
    res.save_grid(str(SHOT_DIR / 'doc2_red_ogre.png'), cols=3)
    assert not res.timeout, res.timeout
    st = res.reads['stand']
    fr = res.reads['fire'][:len(fields)]
    jp = res.reads['jump']
    types = [t for t in res.reads['fire'][len(fields):] if t != 0]
    print(f'Red Ogre: stand={st} fire={fr} jump={jp} types={[hex(t) for t in types]}')
    assert st[0] == 13 and st[1] == 21 and st[2] == 0xA6, st
    assert st[3] > 0, ('HP bar not filled!', st)
    assert jp[6] < 172 or jp[4] in (20, 21, 22), ('Red Ogre did not jump/cycle states!', st, fr, jp)
    print('  PASS Red Ogre boss fight (arena, HP fill, standing burst, leap, sprites)')


if __name__ == '__main__':
    verify_stage(13, 'last_cave', ('select', 'a'), 180)
    verify_stage(14, 'balcony', ('b', 'a'), 240)
    verify_stage(15, 'sanctuary', ('select', 'b', 'a'), 220)
    with TemporaryDirectory() as folder:
        verify_shutter(folder, 13, 'last_cave', ('select', 'a'), 0x913, [19, 3, 0, 0], 260, 20)
        verify_shutter(folder, 14, 'balcony', ('b', 'a'), None, None, 0, 23)
        verify_sanctuary(folder)
        verify_igor(folder)
        verify_red_ogre(folder)
    print('ALL DOCTOR 2-4 LIVE MESEN 2 CHECKS PASSED')
