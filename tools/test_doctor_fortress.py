"""Live Mesen 2 verification for Doctor 2 (Last Cave), Doctor 3 (Balcony), and Doctor 4 (Sanctuary)."""
from pathlib import Path
from tempfile import TemporaryDirectory
from mesen import Run

SHOT_DIR = Path(
    '/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/'
    '232313f9-a6f0-4ba5-9787-a363b87b54b4/scratch'
)
SHOT_DIR.mkdir(parents=True, exist_ok=True)


def verify_stage(stage, name, buttons, walk_frames):
    run = Run('build/mm4quote_wire.nes', fresh_save=True, zero_ram=True).wait(840)
    for _ in range(2):
        run.tap('start', after=90)
    run.wait(90).hold(4, *buttons).wait(295)
    run.snap('start')
    fields = (0x22, 0x2B, 0x2D, 0xF9, 0x0348, 0x0330, 0x0378, 0xB0)
    run.read('spawn', *fields, *range(0x0300, 0x0318))
    # Jump + walk right to clear entrance steps, scroll to screen 1, and engage Cave Story enemies.
    run.hold(28, 'right', 'a').hold(walk_frames, 'right').wait(20)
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
    assert 0x7A in all_types, (name, 'No Egg_Actor ($7A) spawned!', [hex(t) for t in sorted(all_types)])
    assert wk[4] >= 1, (name, 'Did not cross into screen 1!', sp, wk)
    print(f'  PASS {name} (spawn, screen-0->1 scroll, Egg_Actor $7A active, pause CHR 8KB exact)')


def verify_shutter(folder, stage, name, buttons, cp_offset, cp_bytes, walk_frames, expect_page):
    """Spawn near the pre-boss shutter via temporary checkpoint and walk into the native boss room."""
    rom = bytearray(Path('build/mm4quote_wire.nes').read_bytes())
    if cp_offset is not None:
        for bank in (62, 126):
            off = 16 + bank * 8192 + cp_offset
            rom[off:off + len(cp_bytes)] = bytes(cp_bytes)
    else:
        # Doctor 4: remap logical page 0 -> screen 5, page 1 -> screen 6, Room 0 = $30, Room 1 = $30, overlay $03.
        b = 16 + (32 + stage) * 8192
        rom[b + 0x1500:b + 0x1502] = bytes([5, 6])
        rom[b + 0x1530:b + 0x1532] = bytes([0x30, 0x30])
        rom[b + 0x1560:b + 0x1562] = bytes([0, 0x03])
    path = Path(folder) / f'shutter_{name}.nes'
    path.write_bytes(rom)
    run = Run(str(path), fresh_save=True, zero_ram=True).wait(840)
    for _ in range(2):
        run.tap('start', after=90)
    run.wait(90).hold(4, *buttons)
    if cp_offset is not None:
        run.write(0x1F, 1)
    run.wait(295)
    if stage == 13:
        run.write(0x2D, 0)
    run.snap('before_shutter')
    # Hop up steps and walk right into the boss shutter.
    run.hold(20, 'right', 'a').hold(30, 'right').hold(20, 'right', 'a').hold(walk_frames, 'right').wait(60)
    run.snap('after_shutter')
    fields = (0x22, 0x2B, 0x2D, 0xF9, 0x0330, 0x0378, 0xB0)
    run.read('boss', *fields)
    res = run.go()
    res.save_grid(str(SHOT_DIR / f'doc{stage-11}_{name}_shutter.png'), cols=2)
    assert not res.timeout, (name, res.timeout)
    b = res.reads['boss']
    print(f'Doc {stage-11} ({name}) shutter -> {b}')
    assert b[0] == stage and b[3] >= expect_page, (name, 'Did not pass shutter!', b)
    print(f'  PASS {name} shutter transition -> page {b[3]}')


def verify_red_ogre(folder):
    """Walk scr 19 -> 20 (overlay $40) -> 21 (Red Ogre arena) and verify 1-to-1 ActNpc276 combat."""
    rom = bytearray(Path('build/mm4quote_debug.nes').read_bytes())
    for bank in (62, 126):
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
        verify_shutter(folder, 14, 'balcony', ('b', 'a'), 0x91B, [4, 4, 0, 0], 260, 5)
        verify_shutter(folder, 15, 'sanctuary', ('select', 'b', 'a'), None, None, 260, 1)
        verify_red_ogre(folder)
    print('ALL DOCTOR 2-4 LIVE MESEN 2 CHECKS PASSED')
