"""Build a separate stage-zero movement study from the current normal ROM."""
from pathlib import Path
from PIL import Image, ImageDraw


def skyline():
    # Three screens, with an extra padded row for the engine's 32px blocks.
    art = Image.new("L", (768, 256), 1)
    pen = ImageDraw.Draw(art)
    rect = pen.rectangle
    line = pen.line
    for x in range(0, 768, 64):
        pen.point((x + 18, 32 + (x % 192) // 2), 3)
        pen.point((x + 47, 17), 2)
    pen.ellipse((167, 26, 201, 60), 3)
    for y in (49, 53, 58):
        line((160, y, 208, y), 1)
    for x in range(0, 768, 32):
        top = (96, 120, 80, 64, 104, 112, 88)[(x // 32) % 7]
        rect((x, top, x + 31, 239), 0)
        rect((x + 8, top - 5, x + 23, top), 0)
        if top == 64:
            line((x + 15, 37, x + 15, top), 0)
            pen.point((x + 15, 36), 3)
        for y in range(top + 5, 224, 8):
            for dx in (4, 12, 20):
                rect((x + dx, y, x + dx + 3, y + 2), 3 if (x // 32 + y // 8 + dx // 8) % 5 == 0 else 2)
    for x in (32, 352, 592):
        for dx in (4, 42):
            rect((x + dx, 112, x + dx + 2, 195), 0)
        for y in (112, 154):
            line((x + 6, y, x + 42, y + 41), 0, 2)
            line((x + 42, y, x + 6, y + 41), 0, 2)
        pen.polygon([(x - 4, 74), (x + 24, 58), (x + 52, 74)], 0)
        rect((x, 74, x + 47, 116), 0)
        for dx in range(3, 45, 5):
            line((x + dx, 76, x + dx, 113), 2 if dx < 18 else 1, 3)
        for y in (82, 107):
            rect((x, y, x + 47, y + 2), 0)
    return art


def build():
    rom = bytearray(Path("build/mm4quote.nes").read_bytes())

    def put(bank, addr, data):
        start = 16 + bank * 8192 + (addr & 8191)
        rom[start:start + len(data)] = bytes(data)

    # Preview only. Restore the right cursor position and clear Bright's cut bit.
    select = 16 + 0x39 * 8192
    assert rom[select + 0x875] == 0x80 and rom[select + 0x1407:select + 0x1409] == b'\x09\x31'
    put(0x39, 0x8875, [0])
    put(0x39, 0x9408, [0x30])
    art = skyline()
    draw = ImageDraw.Draw(art)
    floor = [12]*14 + [10]*5 + [12]*6 + [11]*4 + [9]*5 + [11]*4 + [12]*10
    tiles, cells, blocks = {}, {}, {}
    grid = []
    for row in range(16):
        grid.append([])
        for col, height in enumerate(floor):
            x, y = col*16, row*16
            attr = 0
            if row >= height:
                attr = 0x11
                draw.rectangle((x, y, x+15, y+15), 0)
                for dy in range(0, 16, 4):
                    for dx in range(16):
                        if (dx + dy) % 8:
                            draw.line((x+dx, y+dy, x+dx, y+dy+2), 1 if dy else 2)
                if row == height:
                    draw.rectangle((x, y, x+15, y+7), 0)
                    draw.rectangle((x, y, x+15, y+1), 3)
                    for dx in (0, 8):
                        draw.polygon([(x+dx,y+6),(x+dx+3,y+3),(x+dx+6,y+3),(x+dx+3,y+6)], 2)
            cell = []
            for dx, dy in ((0,0), (8,0), (0,8), (8,8)):
                raw = art.crop((x+dx,y+dy,x+dx+8,y+dy+8)).tobytes()
                cell.append(tiles.setdefault(raw, len(tiles)))
            grid[-1].append(cells.setdefault((*cell, attr), len(cells)))
    layout = []
    for start in (0,16,32):
        for y in range(0,16,2):
            for x in range(start,start+16,2):
                block = tuple(grid[y+j][x+i] for j in range(2) for i in range(2))
                layout.append(blocks.setdefault(block,len(blocks)))
    assert max(len(tiles),len(cells),len(blocks)) < 255
    patterns = [sum(((raw[y*8+x] >> plane) & 1) << (7-x) for x in range(8))
                for raw in tiles for plane in range(2) for y in range(8)]
    put(0x4D, 0xA600, patterns)
    for i in range(5):
        put(0x20, 0xA000+i*256, [cell[i] for cell in cells])
    put(0x20, 0xA500, [v for block in blocks for v in block])
    put(0x20, 0xA900, layout)
    put(0x20, 0xB500, [0,1,2])
    put(0x20, 0xB530, [0x22])
    put(0x20, 0xB550, [0])
    put(0x20, 0xB590, [15, 0x01, 0x12, 0x37, 15, 0x06, 0x16, 0x38])
    put(0x3E, 0xC8AB, [0]*8)
    Path("build/rooftop.nes").write_bytes(rom)
    print(len(tiles), len(cells), len(blocks))


if __name__ == "__main__":
    build()
