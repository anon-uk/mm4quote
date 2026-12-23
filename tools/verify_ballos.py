"""Live Mesen 2 verification for all 4 phases of Ballos in Doctor 4 (Sanctuary)."""
from pathlib import Path
from tempfile import TemporaryDirectory
from mesen import Run

SHOT_DIR = Path('build/doctor-sections')
SHOT_DIR.mkdir(parents=True, exist_ok=True)


def verify_ballos():
    with TemporaryDirectory() as folder:
        rom = bytearray(Path('build/mm4quote_wire.nes').read_bytes())
        # Place temporary checkpoint on Sanctuary page 19 (right before the boss shutter).
        for bank in (62, 126):
            off = 16 + bank * 8192 + 0x923
            rom[off:off + 4] = bytes([19, 1, 0, 0])
        path = Path(folder) / 'ballos.nes'
        path.write_bytes(rom)

        run = Run(str(path), fresh_save=True, zero_ram=True).wait(840)
        for _ in range(2):
            run.tap('start', after=90)
        run.wait(90).hold(4, 'select', 'b', 'a').write(0x1F, 1).wait(295).write(0x2D, 0)
        # Walk right through the B3 boss shutter into Ballos's arena (page 20 -> 21).
        for _ in range(6):
            run.write(0x3C, 60).hold(26, 'right', 'a').hold(39, 'right')
        run.wait(40)  # during HP fill / seated intro
        fields = (0x22, 0x317, 0x60F8, 0xBF, 0x0467, 0x0347, 0x038F, 0x056F)
        run.write(0x3C, 60).read('intro', *fields)
        run.wait(220).write(0x3C, 60).snap('p1').read('p1', *fields)

        # Trigger Phase 1 -> Phase 2 transition (drop buffered HP to 32)
        run.write(0x0467, 32).write(0x3C, 60).wait(60).snap('p2').read('p2', *fields)

        # Trigger Phase 2 -> Phase 3 transition (perimeter roll + orbiting eyes)
        run.write(0x0467, 32).write(0x3C, 60).wait(45).snap('p3').read('p3', *fields)

        # Trigger Phase 3 -> Phase 4 transition (crimson hover + platforms + spikes)
        run.write(0x0467, 32).write(0x3C, 60).wait(45).snap('p4').read('p4', *fields)

        res = run.go()
        res.save_grid(str(SHOT_DIR / 'doc4_ballos.png'), cols=2)
        assert not res.timeout, res.timeout
        for k in ('intro', 'p1', 'p2', 'p3', 'p4'):
            print(f'Ballos {k}: {res.reads[k]}')
        assert res.reads['intro'][:3] == [15, 0xC4, 0] and res.reads['intro'][6] == 140 and res.reads['intro'][7] in (0x16, 0x11), res.reads['intro']
        assert res.reads['p1'][:3] == [15, 0xC4, 0] and res.reads['p1'][3] == 31 and res.reads['p1'][6] == 140 and res.reads['p1'][7] in (0x24, 0x11, 0x12, 0x13, 0x14), res.reads['p1']
        assert res.reads['p2'][:3] == [15, 0xC4, 1] and res.reads['p2'][3] == 31, res.reads['p2']
        assert res.reads['p3'][:3] == [15, 0xC4, 2] and res.reads['p3'][3] == 31, res.reads['p3']
        assert res.reads['p4'][:4] == [15, 0xC4, 3, 31], res.reads['p4']
        assert res.reads['p4'][5:7] == [128, 96], res.reads['p4']
        print('PASS Ballos intro + all 4 phases live in Mesen 2')


if __name__ == '__main__':
    verify_ballos()
