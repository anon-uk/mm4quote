"""Mesen cave/cliff route checks with native checkpoint-loading fixtures.

After positioning at each start ladder, all movement uses controller input.
This does not claim a full playthrough from the opening screen.
"""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

ROOT = Path(__file__).resolve().parents[1]
rom = (ROOT / 'build/mm4quote.nes').read_bytes()
symbols = (ROOT / 'build/mm4quote.sym').read_text()
start = int(re.search(r'base \$([0-9a-f]+); Plains_StartStub:', symbols).group(1), 16)
fails = 0

def check(name, ok, detail):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + ' ' + str(detail), flush=True)
    fails += not ok

for label, page, room, cave in [('cave', 21, 4, True), ('cave-entry', 20, 3, True),
                               ('cliff', 28, 5, False)]:
    data = bytearray(rom)
    for bank in (0x3E, 0x7E, 0xFE):
        p = 16 + bank * 8192 + (0xC8BB & 8191)
        data[p:p + 4] = bytes([page, room, 0x43, int(cave)])
    if cave:
        # Production checkpoints are outdoors. This fixture alone starts in cave:
        # select its stage-data bank before native drawing, and its initial CHR.
        for bank in (0x3F, 0x7F, 0xFF):
            p = 16 + bank * 8192 + (start & 8191)
            assert data[p:p + 2] == bytes([0xA9, 0])
            data[p + 1] = room
        data[16 + 0x28 * 8192 + (0xB92C & 8191)] = 0x90
    path = ROOT / f'build/plains-climb-{label}.nes'
    path.write_bytes(data)
    try:
        r = Run(str(path)).start_stage('drill', checkpoint=1)
        r.write(0x2E, 0 if room == 4 else 5)
        r.write(0x330, 168 if cave else 200).write(0x378, 192 if room == 4 else 80)
        if cave:
            r.hold(150 if room == 4 else 360, 'up').read('platform', 0x330, 0x378, 0x30)
            r.hold(104, 'left').hold(650, 'up')
        else:
            r.hold(440, 'up')
        r.wait(30).read('end', 0x2B, 0x348, 0x30, 0xB0).snap(label)
        r.chr('outdoor', 0, 4095)
        res = r.go()
        values = res.reads.get('end', [])
        check(label + ': route completes alive', res.code == 0 and not res.timeout and
              len(values) == 4 and values[0] & 15 == (5 if cave else 7) and
              values[2] not in (7, 9) and values[3] & 31 == 28, (values, res.timeout))
        expected = rom[16 + 0x52 * 8192:16 + 0x52 * 8192 + 4096]
        check(label + ': outdoor CHR matches after climb', res.chr.get('outdoor') == expected, res.timeout)
        if cave:
            check('cave crossing platform supports walking', res.reads.get('platform') == [168, 100, 0],
                  res.reads.get('platform'))
        res.save_grid(str(ROOT / f'build/shots/plains-climb-{label}.png'), cols=1)
    finally:
        path.unlink()

print('all passed' if not fails else f'{fails} FAILED', flush=True)
sys.exit(bool(fails))
