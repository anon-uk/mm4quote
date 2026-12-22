"""Mesen section tests. Use a temporary checkpoint to reach the last doors."""
from pathlib import Path
from tempfile import TemporaryDirectory

from mesen import Run


def check_pause(folder, page):
    rom = bytearray(Path('build/mm4quote_wire.nes').read_bytes())
    for bank in (62, 126):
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
    result = run.go()
    assert not result.timeout, result.timeout
    assert result.reads['menu'] == [16], result.reads
    before = result.reads['before']
    assert before[0] == 12 and before[:3] == result.reads['after'][:3], result.reads
    if page == 18:
        assert before[3:] == [0xA6, 0xA6, 31], result.reads
        assert result.reads['after'][3:] == before[3:], result.reads
    assert len(result.chr['before']) == 8192
    assert result.chr['before'] == result.chr['after']
    print(f'Passed pause and resume from page {page}')


if __name__ == '__main__':
    with TemporaryDirectory() as folder:
        for page in (8, 18):
            check_pause(folder, page)
