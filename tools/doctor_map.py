"""Doctor stage map: the island picture between the Doctor stages (stage-$12 page 2).

The scene is rebuilt from CSE2's NpcIsland sheet (the ending's falling-island
picture: sky and mountains at x0, island at (160,0), forest at (160,48)).
See docs/DOCTOR_MAP.md.
"""
from pathlib import Path
from PIL import Image
import numpy as np
from misery_stage import encode

# NES colour numbers. $11 is the backdrop (sky); colour emphasis darkens all
# of these by about a quarter while the map shows.
SKY = 0x11
PALETTES = [[SKY, 0x32, 0x22, 0x01],   # clouds
            [SKY, 0x22, 0x12, 0x01],   # castle and rock
            [SKY, 0x22, 0x1B, 0x01],   # moss
            [SKY, 0x01, 0x0A, 0x0C]]   # mountains and forest

SHEET = 'CSE2/game_english/data/Npc/NpcIsland.pbm'
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])


def sheet():
    return np.array(Image.open(Path(SHEET)).convert('RGB'))


def colour(image, rgb):
    return (image == rgb).all(2)


def smooth(classes, count, width, height):
    """Enlarge a class map with rounded edges: each class is scaled bilinearly
    on its own and the strongest one wins each pixel."""
    layers = [np.array(Image.fromarray(np.where(classes == i, 255, 0).astype(np.uint8))
                       .resize((width, height), Image.BILINEAR), float)
              for i in range(count)]
    return np.stack(layers).argmax(0)


def paste(canvas, big, colours, left, top):
    """Draw class map `big` (0 is transparent) at left,top, clipped to the screen."""
    for code, value in colours.items():
        ys, xs = np.nonzero(big == code)
        xs, ys = xs+left, ys+top
        keep = (xs >= 0) & (xs < 256) & (ys >= 0) & (ys < 256)
        canvas[ys[keep], xs[keep]] = value


def clouds(canvas, image):
    part = image[0:20, 0:160]
    light, mid = colour(part, (184, 193, 230)), colour(part, (127, 148, 189))
    # Three groups, each enlarged 2x and placed at 1.6x of its source position.
    for x0, x1, left in ((0, 22, 0), (22, 76, 36), (115, 160, 256-90)):
        classes = np.where(light, 1, np.where(mid, 2, 0))[:, x0:x1]
        if x0 == 0:     # the corner cloud overlaps the second one's columns
            classes = np.where(np.arange(22)[None, :]+np.arange(20)[:, None] < 34, classes, 0)
        if x0 == 22:
            classes = np.where((np.arange(x0, x1)[None, :] > 24) | (np.arange(20)[:, None] > 8),
                               classes, 0)
        big = smooth(classes, 3, (x1-x0)*2, 40)
        paste(canvas, big, {1: 0x32, 2: 0x22}, left, 10)


def mountains(canvas, image):
    part = colour(image[0:80, 0:160], (12, 53, 107))
    ridge = np.argmax(part, 0).astype(float)
    x = (np.arange(256)+.5)/256*160-.5
    height = np.interp(x, np.arange(160), ridge)
    height = np.convolve(np.pad(height, 2, 'edge'), [.1, .2, .4, .2, .1], 'valid')
    top = np.round(240-(80-height)*2).astype(int)
    for column, y in enumerate(top):
        canvas[y:, column] = 0x01


def island(canvas, image):
    part = image[0:24, 160:200]
    names = {(109, 99, 148): 1, (73, 79, 128): 2, (38, 60, 109): 3, (3, 103, 62): 4,
             (0, 70, 49): 5, (0, 41, 0): 5, (2, 41, 90): 6}
    classes = np.zeros(part.shape[:2], int)
    for rgb, code in names.items():
        classes[colour(part, rgb)] = code
    classes[(classes == 0) & (part.sum(2) > 0)] = 6
    big = smooth(classes, 7, 200, 120)
    y, x = np.mgrid[0:120, 0:200]
    dither = BAYER[y % 4, x % 4]
    out = np.zeros((120, 200), np.uint8)
    for code, value in {1: 0x22, 2: 0x12, 3: 0x01, 6: 0x01}.items():
        out[big == code] = value
    out[big == 4] = 0x1B
    out[big == 5] = np.where((x+y) % 2 == 0, 0x1B, 0x01)[big == 5]

    # Rock: lit just under the green line, broken into ledges and fading down.
    rock = big == 6
    under = np.zeros((120, 200), int)          # depth below the last non-rock
    for row in range(1, 120):
        under[row] = np.where(rock[row], under[row-1]+1, 0)
    lit = rock & (x < 156)
    out[lit & (under <= 2) & ((x+y) % 2 == 0)] = 0x12
    out[lit & (under > 2) & (under <= 6) & (x % 4 == 0) & (y % 2 == 0)] = 0x12
    # Two sunlit facets on the rock's left side (the light is top left).
    for x0, y0, x1, y1 in ((44, 72, 74, 86), (86, 74, 104, 90)):
        facet = rock & (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
        facet &= (x-x0) > (y-y0)*1.2
        facet &= (x-x0) < (y-y0)*.6+(x1-x0)*.6
        out[facet & ((x+2*y) % 4 == 0)] = 0x12

    # Castle: sunlit left edges, window slits and courses on the walls.
    wall = big == 2
    edge = np.isin(big, (1, 2)) & (np.roll(big, -1, 1) == 0) & (y < 75)
    left = ~np.roll(np.isin(big, (1, 2)), 2, 1)
    out[wall & left & (y < 75)] = 0x22
    out[wall & (y % 6 == 0) & (x % 2 == 0) & (y < 70)] = 0x01
    out[edge & wall] = 0x01
    ox, oy = -31, -37                          # screen -> island coordinates
    for sx, sy, height in ((112, 72, 4), (119, 72, 4), (116, 84, 4), (127, 84, 4),
                           (86, 112, 3), (94, 112, 3), (104, 107, 3), (145, 101, 3)):
        area = out[sy+oy:sy+oy+height, sx+ox:sx+ox+2]
        area[np.isin(area, (0x22, 0x12))] = 0x01
    paste(canvas, out, {c: c for c in (0x22, 0x12, 0x01, 0x1B)}, 31, 37)


def forest(canvas, image):
    part = image[48:80, 160:320]
    classes = np.zeros(part.shape[:2], int)
    classes[colour(part, (0, 41, 0))] = 1
    classes[colour(part, (0, 49, 21))] = 2
    classes[colour(part, (0, 70, 49)) | colour(part, (3, 103, 62))] = 2
    big = smooth(classes, 3, 320, 64)
    paste(canvas, big, {1: 0x0A, 2: 0x0C}, -32, 172)
    canvas[236:] = 0x0A


def scene():
    """The 256x256 page as NES colour numbers."""
    image = sheet()
    canvas = np.full((256, 256), SKY, np.uint8)
    clouds(canvas, image)
    mountains(canvas, image)
    island(canvas, image)
    forest(canvas, image)
    return canvas


def cells(canvas):
    """Fit every 16x16 cell to one palette: (y, x, palette, 16x16 indices)."""
    from nes_palette import MESEN
    for y in range(0, 256, 16):
        for x in range(0, 256, 16):
            cell = canvas[y:y+16, x:x+16]
            costs = []
            for palette in PALETTES:
                diff = np.array(MESEN)[cell][:, :, None, :]-np.array(MESEN)[palette]
                dist = (diff**2).sum(3)
                costs.append((dist.min(2).sum(), dist.argmin(2)))
            # Ties (sky and one dark blue) go to the palette of that band.
            order = (0, 1, 2, 3) if y < 48 else (3, 0, 1, 2) if y >= 144 else (1, 2, 0, 3)
            p = min(order, key=lambda i: costs[i][0])
            yield y, x, p, costs[p][1], int(costs[p][0])


def pack(limit=256):
    """Cells -> at most `limit` patterns. When the picture needs more, the two
    most alike forest/mountain/cloud patterns are merged until it fits."""
    fitted, uses, soft, used = {}, {}, {}, {}
    for y, x, p, pix, _ in cells(scene()):
        tiles = [pix[j:j+8, i:i+8].tobytes() for j, i in ((0, 0), (0, 8), (8, 0), (8, 8))]
        fitted[y, x] = (p, tiles)
        for tile in tiles:
            uses[tile] = uses.get(tile, 0)+1
            used.setdefault(tile, set()).add(p)
            soft[tile] = soft.get(tile, True) and not 48 <= y < 144
    order = list(uses)
    pixels = np.array([np.frombuffer(t, np.int64) for t in order])
    alive = np.ones(len(order), bool)
    loose = np.array([soft[t] for t in order])
    alias, merged = {}, 0
    # A change of shade between the trees hardly shows; a dot in the sky does.
    differ = np.array([((pixels != row)*np.where((row >= 2) & (pixels >= 2), 1,
                        np.where((row == 0) | (pixels == 0), 12, 4))).sum(1) for row in pixels])
    differ[~loose] = differ[:, ~loose] = 9999
    # Only patterns drawn with the same palettes: indices then mean one colour.
    kind = np.array([sum(1 << p for p in used[t]) for t in order])
    differ[kind[:, None] != kind[None, :]] = 9999
    np.fill_diagonal(differ, 65)
    while alive.sum() > limit:
        a, b = np.unravel_index(differ.argmin(), differ.shape)
        if uses[order[a]] < uses[order[b]]:
            a, b = b, a
        alias[order[b]] = order[a]
        uses[order[a]] += uses[order[b]]
        merged = max(merged, int(differ[a, b]))
        alive[b] = False
        differ[b] = differ[:, b] = 9999
    for key, (p, tiles) in fitted.items():
        for i, tile in enumerate(tiles):
            while tile in alias:
                tile = alias[tile]
            tiles[i] = tile
    return fitted, merged


def pattern(tile):
    return encode(np.frombuffer(tile, np.int64).reshape(8, 8))


# Route markers (pixels, multiples of 8): where Mega Man starts, the dots of
# the first two stages, then the skulls (16x16) of the third, on top of the
# castle, and of the fourth, at the bottom of the island.
POINTS = ((24, 152), (48, 104), (80, 96))
SKULLS = ((112, 40), (128, 128))
# One path per stage: the corners it runs through; its ends touch the markers.
ROUTES = (((24, 144), (24, 104), (40, 104)),
          ((56, 104), (72, 104), (72, 96)),
          ((80, 88), (80, 48), (104, 48)),
          ((128, 48), (136, 48), (136, 120)))
ROUTE_DATA, ROUTE_END = 0x8AB7, 0x8B53   # MM4's own island route bytes, bank $39


def sign(v):
    return (v > 0)-(v < 0)


def route(corners, start, end):
    """OAM entries (y, tile, attributes, x) for one path from marker to marker."""
    path = [corners[0]]
    for x1, y1 in corners[1:]:
        x, y = path[-1]
        while (x, y) != (x1, y1):
            x, y = x+8*sign(x1-x), y+8*sign(y1-y)
            path.append((x, y))
    ends = [start]+path+[end]
    out = []
    for before, (x, y), after in zip(ends, path, ends[2:]):
        sides = {(sign(px-x), 0) if abs(px-x) >= abs(py-y) else (0, sign(py-y))
                 for px, py in (before, after)}
        if not any(dy for _, dy in sides):
            tile, attributes = 0x1F, 0x03
        elif not any(dx for dx, _ in sides):
            tile, attributes = 0x2A, 0x03
        else:               # the corner tile joins right and bottom; flip it
            tile, attributes = 0x1E, 0x03 | (0x40 if (-1, 0) in sides else 0) \
                                     | (0x80 if (0, -1) in sides else 0)
        out.append((y, tile, attributes, x))
    return out


def build_route(emit, rom):
    """Island markers and paths, and the two hooks in MM4's island map code."""
    bank = rom[0x39*8192:0x3A*8192]
    assert bank[0x435:0x438] == bytes([0x20, 0x51, 0xC4])   # JSR fade in
    assert bank[0x442:0x445] == bytes([0x20, 0x1A, 0x82])   # JSR backdrop flash
    markers = []
    for x, y in POINTS:
        markers += [y, 0x20, 0x03, x]
    for x, y in SKULLS:
        for i, (dx, dy) in enumerate(((0, 0), (8, 0), (0, 8), (8, 8))):
            markers += [y+dy, 0x22+i, 0x02, x+dx]
    emit(0x39, 0x89E0, markers)
    # Centres of the markers each path connects.
    stops = [(x, y) for x, y in POINTS]+[(x+4, y+4) for x, y in SKULLS]
    data, pointers = [], []
    for i, corners in enumerate(ROUTES):
        pointers.append(ROUTE_DATA+len(data))
        for entry in route(corners, stops[i], stops[i+1]):
            data += entry
        data.append(0)
    # The PPU draws eight sprites on a line; markers and paths must stay within.
    rows = markers[0::4]
    rows += [e[0] for i, c in enumerate(ROUTES) for e in route(c, stops[i], stops[i+1])]
    assert max(sum(r <= line < r+8 for r in rows) for line in range(240)) <= 8
    emit(0x39, 0x8B57, [p & 255 for p in pointers])
    emit(0x39, 0x8B5F, [p >> 8 for p in pointers])
    # Darken the colours (PPUMASK emphasis, all three) just before the fade in.
    # The next Screen_On writes $18 again.
    dusk = ROUTE_DATA+len(data)
    data += [0xA5, 0xFE, 0x09, 0xE0, 0x85, 0xFE, 0x4C, 0x51, 0xC4]
    # MM4 flashes the backdrop here; the backdrop is now the sky, so only wait.
    wait = ROUTE_DATA+len(data)
    data += [0xA2, 0x3C, 0x4C, 0x15, 0xFF]
    assert ROUTE_DATA+len(data) <= ROUTE_END
    emit(0x39, ROUTE_DATA, data)
    emit(0x39, 0x8435, [0x20, dusk & 255, dusk >> 8])
    emit(0x39, 0x8442, [0x20, wait & 255, wait >> 8])


def build_map(emit, rom):
    build_route(emit, rom)
    # $3F10 mirrors the backdrop, so the sprite palettes' first colour is sky too.
    for address in (0x880E, 0x882E):
        emit(0x39, address, sum(PALETTES, []))
        emit(0x39, address+16, [SKY])
        emit(0x39, address+29, [0x30])
    patterns, metas, blocks, layout = {}, {}, {}, []
    stage = rom[0x32*8192:0x33*8192]
    shared = set(stage[0x900:0x980])
    used = {m for b in shared for m in stage[1280+4*b:1284+4*b]}
    free = iter(sorted(set(range(256))-used))
    fitted, _ = pack()
    for y in range(0, 256, 32):
        for x in range(0, 256, 32):
            block = []
            for dy, dx in ((0, 0), (0, 16), (16, 0), (16, 16)):
                p, raw = fitted[y+dy, x+dx]
                tiles = [patterns.setdefault(pattern(t), len(patterns)) for t in raw]
                key = (*tiles, p)
                if key not in metas:
                    metas[key] = next(free)
                block.append(metas[key])
            layout.append(blocks.setdefault(tuple(block), max(shared)+1+len(blocks)))
    assert len(patterns) <= 256 and max(layout) < 256, (len(patterns), max(layout))
    emit(0x19, 0xB000, b''.join(patterns))
    for meta, idx in metas.items():
        for i, v in enumerate(meta):
            emit(0x32, 0xA000+256*i+idx, [v])
    for block, idx in blocks.items():
        emit(0x32, 0xA500+4*idx, block)
    emit(0x32, 0xA980, layout)


if __name__ == '__main__':   # preview of the packed picture, without the ROM
    from nes_palette import MESEN
    out = np.zeros((256, 256, 3), np.uint8)
    fitted, worst = pack()
    for (y, x), (p, tiles) in fitted.items():
        for t, (j, i) in zip(tiles, ((0, 0), (0, 8), (8, 0), (8, 8))):
            pix = np.frombuffer(t, np.int64).reshape(8, 8)
            out[y+j:y+j+8, x+i:x+i+8] = np.array(MESEN)[np.array(PALETTES[p])[pix]]*.75
    Path('build').mkdir(exist_ok=True)
    Image.fromarray(out[:240]).resize((768, 720), 0).save('build/map_preview.png')
    print('patterns', len({pattern(t) for _, ts in fitted.values() for t in ts}),
          'largest merge (pixels)', worst)
