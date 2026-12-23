"""Compare Sanctuary with Running Hell v2's native listening ROM through a loop."""
from pathlib import Path
import running_hell
from cpu6502 import CPU


def player(rom, stage, track, selector):
    cpu = CPU(banks=(0x1E,0x1F),rom=rom[16:])
    cpu.ram[0x22] = stage
    cpu.a = track
    cpu.call(0x8003)
    assert cpu.rd(0x60B3) == selector
    return cpu


def writes(cpu):
    cpu.apu.clear()
    cpu.call(0x8000)
    return [write[1:] for write in cpu.apu]


def test_sanctuary():
    path = Path('build/mm4quote.nes')
    _,reference = running_hell.rom(path)
    rom = path.read_bytes()
    player(rom,8,8,4)
    player(rom,12,9,5)
    player(rom,14,0x16,5)
    expected = player(reference,8,8,4)
    actual = player(rom,15,0x16,8)
    for frame in range(9700):
        assert writes(expected)==writes(actual),frame
    print('Passed fortress routing and 9700 frames of Running Hell v2')


if __name__ == '__main__':
    test_sanctuary()
