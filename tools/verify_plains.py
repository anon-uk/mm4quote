"""Bounded Mesen regression for the Plains B3 fall; stage-entry fixtures only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

root = Path(__file__).resolve().parents[1]
rom = (root / "build/mm4quote.nes").read_bytes()
fails = 0

def check(name, ok, detail):
    global fails
    print(("PASS " if ok else "FAIL ") + name + " " + str(detail), flush=True)
    fails += not ok

for old in (True, False):
    data = bytearray(rom)
    # Start at B3 using the native checkpoint loader. Expanded fixed banks mirror
    # $3E at $7E; patch both in the ignored fixture ROM, never the build itself.
    for bank in (0x3E, 0x7E, 0xFE):
        p = 16 + bank * 8192 + (0xC8BB & 8191)
        data[p:p + 4] = bytes([12, 1, 0x43, 0])
    for bank in (0x22, 0x51):
        data[16 + bank * 8192 + 0x1531] = 0xA2 if old else 0xA3
    path = root / f"build/plains-fall-{'old' if old else 'fixed'}.nes"
    path.write_bytes(data)
    r = Run(str(path)).start_stage('drill', checkpoint=1)
    landing = r.steps.pop()
    r.write(0x330, 48)  # native teleport lands beside the hole before the fall fixture
    r.steps.append(landing)
    # Actual arrival-relative B3 state: page12, relative3. Place over the exit hole.
    r.write(0x2E, 3).write(0x330, 232).write(0x378, 218)
    if old:
        r.wait(40).read('end', 0x30, 0x2B, 0xB0).snap('old-fall')
    else:
        r.until(0x2B, 0x42, limit=120, what='enter waterfall room')
        r.wait(140).read('end', 0x30, 0x2B, 0xB0).snap('fixed-fall')
        r.chr('cave', 0, 4095)
    result = r.go()
    values = result.reads.get('end', [])
    if old:
        check('shortened room count reproduces fatal fall', len(values) == 3 and values[0] == 7, (values, result.timeout))
    else:
        check('fixed fall enters waterfall alive', result.code == 0 and not result.timeout and
              len(values) == 3 and values[0] not in (7, 9) and values[2] & 31 == 28, values)
        cave = rom[16 + 0x52 * 8192 + 4096:16 + 0x52 * 8192 + 8192]
        check('cave CHR upload matches built cave set', result.chr.get('cave') == cave, result.timeout)
    result.save_grid(str(root / f"build/shots/plains-fall-{'old' if old else 'fixed'}.png"), cols=1)
    path.unlink()

checkpoint = Run().start_stage('drill', checkpoint=1).wait(30).read('checkpoint', 0x348, 0xB0, 0x30).go()
v = checkpoint.reads.get('checkpoint', [])
check('middle checkpoint lands on playable upper plains', checkpoint.code == 0 and not checkpoint.timeout
      and v == [23, 156, 0], (v, checkpoint.timeout))

print('all passed' if not fails else f'{fails} FAILED', flush=True)
sys.exit(bool(fails))
