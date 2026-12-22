"""Build the stage 0 section preview from the supplied Japanese DDII listing.

Usage: python3 -I tools/into_the_turf.py "Double Dragon II.zip"
Only read the graphics and the two banks containing Mission 1 background data.
"""
import re
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile


def bank(archive, name):
    # The listing gives the first operand's bytes. Multi-byte literal .byte
    # runs store the other bytes only in the source column.
    data = {}
    for line in archive.read("Double Dragon II/bank_" + name + ".asm").decode().splitlines():
        match = re.match(r".{12}0x[0-9A-F]{6} ..:([0-9A-F]{4}): ((?:[0-9A-F]{2} ){1,3})", line)
        if match:
            address = int(match[1], 16)
            values = bytes.fromhex(match[2])
            statement = line.partition(";")[0]
            if ".byte" in statement and "," in statement:
                for operand in statement.split(",")[1:]:
                    if not re.fullmatch(r"\$[0-9A-F]{2}", operand.strip()):
                        break
                    values += bytes.fromhex(operand.strip()[1:])
            for i, value in enumerate(values):
                data[address+i] = value
    return data


def word(data, addr):
    return data[addr] | data[addr+1] << 8


def mission(path):
    with ZipFile(path) as archive:
        maps = bank(archive, "00")
        fixed = bank(archive, "FF")
        chr_rom = archive.read("Double Dragon II/CHR_ROM.chr")
    # C8AD selects a 10-byte C9D8 descriptor using the camera page.
    pages = []
    # Mission 1 goes right two pages, then up the warehouse ladder.
    for x in (0, 1, 2, 6):
        number = fixed[word(fixed, 0xC933) + x]
        entry = 0xC9D8 + number * 10
        if fixed[entry+9] != 0:
            raise ValueError("Expected map bank 0")
        rows, attrs = word(fixed, entry), word(fixed, entry+2)
        tiles = [bytes(maps[word(maps, rows + 2*y)+i] for i in range(32)) for y in range(30)]
        colors = bytes(maps[attrs+i] for i in range(64))
        pages.append((tiles, colors))
        palette = word(fixed, 0xE2FA + fixed[entry+4]*2)
        banks = [fixed[entry+i] for i in range(5, 9)]
        if x and (palette, banks) != shared:
            raise ValueError("Change of graphics set inside horizontal room")
        shared = palette, banks
    patterns = b"".join(chr_rom[i*1024:(i+1)*1024] for i in banks)
    return pages, patterns, bytes(fixed[palette+i] for i in range(16))


def build(path):
    pages, patterns, palette = mission(path)
    rom = bytearray(Path("build/mm4quote.nes").read_bytes())

    def put(bank_id, addr, data):
        start = 16 + bank_id * 8192 + (addr & 8191)
        rom[start:start + len(data)] = bytes(data)

    select = 16 + 0x39 * 8192
    assert rom[select+0x875] == 0x80 and rom[select+0x1407:select+0x1409] == b'\x09\x31'
    put(0x39, 0x8875, [0])
    put(0x39, 0x9408, [0x30])
    cells, blocks, layout = {}, {}, []
    for screen, (tiles, colors) in enumerate(pages):
        grid = []
        for y in range(16):
            row = []
            for x in range(16):
                # The original bottom six rows display the two-player HUD.
                # Keep MM4's own HUD and anchor jumps to the front of the street.
                cell = (0, 0, 0, 0)
                color = 0
                if y < (15 if screen == 3 else 12):
                    cell = tuple(tiles[2*y+j][2*x+i] for j in range(2) for i in range(2))
                    shift = 4*(y%2) + 2*(x%2)
                    color = (colors[y//2*8+x//2] >> shift) & 3
                floor = 12
                collision = 0x10 if y == floor else 0
                if screen == 3 and x < 4:  # open drop beside the landing
                    collision = 0
                elif screen == 3 and x >= 14 and y == 11:
                    collision = 0x10
                if screen == 2 and x == 12 and y < floor:
                    collision = 0x20
                    if 7 <= y < 10:  # bridge the original depth lane to MM4's floor
                        cell = (0x5E, 0x5F, 0x5E, 0x5F)
                        color = (colors[30] & 3)
                if screen == 3 and x == 12 and y >= floor:
                    collision = 0x40 if y == floor else 0x20
                attr = color | collision
                row.append(cells.setdefault((*cell, attr), len(cells)))
            grid.append(row)
        for y in range(0, 16, 2):
            for x in range(0, 16, 2):
                block = tuple(grid[y+j][x+i] for j in range(2) for i in range(2))
                layout.append(blocks.setdefault(block, len(blocks)))
    assert len(patterns) == 4096 and len(cells) < 255 and len(blocks) <= 256
    put(0x4D, 0xA600, patterns)
    for i in range(5):
        put(0x20, 0xA000+i*256, [cell[i] for cell in cells])
    put(0x20, 0xA500, [v for block in blocks for v in block])
    put(0x20, 0xA900, layout)
    put(0x20, 0xB500, range(len(pages)))
    put(0x20, 0xB530, [0x22, 0x80])
    put(0x20, 0xB550, [0, 0])
    put(0x20, 0xB590, palette)
    put(0x3E, 0xC8AB, [0]*8)
    # Check the player hooks and retired Wire/Balloon entries before patching.
    player = 16 + 0x3C * 8192
    for offset, expected in [(0xE0, "208c94"), (0x214, "ad5805"),
                             (0x2A9, "20bd8c"), (0x34B, "20bd8c"),
                             (0xE9D, "60"), (0xF17, "60")]:
        assert rom.startswith(bytes.fromhex(expected), player + offset), hex(offset)
    assert len(layout) <= 0x400  # Turf_Step starts after the first 16 layouts
    out = Path("build/into_the_turf.nes")
    out.write_bytes(rom)
    subprocess.run(["tools/bin/xkas", "-o", str(out), "hack/turf_depth.asm"], check=True)
    print(len(pages), "screens,", len(cells), "metatiles,", len(blocks), "blocks")


if __name__ == "__main__":
    build(sys.argv[1])
