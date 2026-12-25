"""Mesen section tests. Use a temporary checkpoint to reach the last doors."""
from pathlib import Path
from tempfile import TemporaryDirectory

from mesen import Run


def check_pause(folder, page):
    rom = bytearray(Path('build/mm4quote_wire.nes').read_bytes())
    for bank in (62, 126, 254):
        rom[16 + bank * 8192 + 0x90B] = page
    path = Path(folder) / f'corridor{page}.nes'
    path.write_bytes(rom)
    run = Run(str(path), fresh_save=True, zero_ram=True).wait(840)
    for _ in range(2):
        run.tap('start', after=90)
    run.wait(90).hold(4, 'a').write(0x1F, 1).wait(155)
    if page == 18:
        run.hold(738, 'right').wait(99)
    else:
        run.wait(100).hold(40, 'right')
    fields = (0x22, 0x2B, 0x2D, 0x316, 0x317, 0xBF)
    run.read('before', *fields).chr('before', 0, 8191)
    run.tap('start', after=104).read('menu', 0x22)
    run.tap('start', after=111).read('after', *fields).chr('after', 0, 8191)
    if page == 18:
        for i in range(18):
            run.write(0x3C,60).wait(32)
            run.read(f'orbit{i}',0x316,0x317,0x346,0x347,0x38E,0x38F,0x56E,0x56F,0xBF)
            if i%4 == 0:
                run.snap(f'orbit{i}')
    result = run.go()
    assert not result.timeout, result.timeout
    assert result.reads['menu'] == [16], result.reads
    before = result.reads['before']
    assert before[0] == 12 and before[:3] == result.reads['after'][:3], result.reads
    if page == 18:
        assert before[3:] == [0xA6, 0xA6, 31], result.reads
        assert result.reads['after'][3:] == before[3:], result.reads
        for i in range(18):
            row = result.reads[f'orbit{i}']
            assert row[:2] == [0xA6,0xA6] and row[-1] == 31,row
            assert row[2]+row[3] == 256 and row[4]+row[5] == 222,row
            assert all(0x70<=a<=0x73 for a in row[6:8]),row
        assert len({result.reads[f'orbit{i}'][2] for i in range(18)}) >= 3
        Path('build/doctor-sections').mkdir(exist_ok=True)
        result.save_grid('build/doctor-sections/twins.png',cols=3)
    assert len(result.chr['before']) == 8192
    assert result.chr['before'] == result.chr['after']
    print(f'Passed pause and resume from page {page}')


if __name__ == '__main__':
    with TemporaryDirectory() as folder:
        for page in (8, 18):
            check_pause(folder, page)
