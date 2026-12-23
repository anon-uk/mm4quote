"""Exercise the normal fortress map with a temporary Doctor progress flag."""
from pathlib import Path
from tempfile import TemporaryDirectory

from mesen import Run


FRAMES = 16


def check_map(stage):
    rom = bytearray(Path('build/mm4quote_wire.nes').read_bytes())
    select = 16 + 0x39 * 8192
    # Restore the branch that debug_rom.py shortens to skip intermissions.
    # Simulate cleared stages immediately before the native castle dispatch.
    assert rom[select+0xF2:select+0xF4] == bytes([0xB0,3])
    rom[select+0xF3] = 10
    progress = (1 << (stage - 8)) - 1
    rom[select+0xFE:select+0x104] = bytes([0xA9,progress,0x85,0xAA,0xEA,0xEA])
    with TemporaryDirectory() as folder:
        path = Path(folder)/'map.nes'
        path.write_bytes(rom)
        run = Run(str(path), fresh_save=True, zero_ram=True).wait(840)
        for _ in range(2):
            run.tap('start', after=90)
        run.wait(90).hold(4,'b','a')
        # Loading and fading in, then the finished map (frame 715).
        for i in range(FRAMES):
            run.wait(715//FRAMES).snap(f'load{i}')
        run.wait(715 % FRAMES)
        run.snap('map').read('screen',0x22,0xAA,0x2A,0xFE)
        run.wait(230).snap('route')
        run.wait(180).read('game',0x22,0x30,0xFE).snap('game')
        res = run.go()
    assert not res.timeout
    assert res.reads['screen'][:2] == [18,progress], res.reads
    # Colour emphasis only while the map shows.
    assert res.reads['screen'][3] == 0xF8 and res.reads['game'][2] == 0x18, res.reads
    assert res.reads['game'][0] == stage, res.reads
    output = Path('build/doctor-sections')
    output.mkdir(exist_ok=True)
    shots = dict(res.shots)
    shots['map'].save(output/f'island-{stage-11}.png')
    shots['route'].save(output/f'island-{stage-11}-route.png')
    shots['game'].save(output/f'island-{stage-11}-after.png')
    for i in range(FRAMES):
        shots[f'load{i}'].save(output/f'island-{stage-11}-load{i:02}.png')
    print('Island map -> Doctor',stage-11,res.reads)


if __name__ == '__main__':
    for stage in (12,13,14,15):
        check_map(stage)
