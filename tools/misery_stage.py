"""Toad's stage in Cave Story Grasstown art, with native geometry and hazards.

Only metatile graphics/palette selectors, stage background palettes, and the
stage-1 background CHR load change. Blocks, screens, collision bits, room logic,
water/current shapes, doors, enemies and checkpoints retain their native bytes.
Source: CSE2/game_english/data/Stage/PrtWeed.pbm. No approximate tile merging.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
from PIL import Image, ImageDraw
from plains2chr import NES

SOURCE = Path('CSE2/game_english/data/Stage/PrtWeed.pbm')
BANK = 0x58
OVERLAY = range(0x80, 0xD0)  # native middle-stage background overlay at PPU $0800-$0CFF
# Keep palette 2's native water/current colours and animation in each room set.
PALS = {0: (0x0F, 0x0C, 0x00, 0x10), 1: (0x0F, 0x0C, 0x00, 0x1B),
        3: (0x0F, 0x01, 0x09, 0x19)}


def vanilla():
    return Path('build/vanilla.nes').read_bytes()[16:]


def decode(data):
    return np.array([[[((data[t*16+y] >> (7-x)) & 1) |
                       (((data[t*16+y+8] >> (7-x)) & 1) << 1)
                      for x in range(8)] for y in range(8)] for t in range(256)], dtype=np.uint8)


def encode(tile):
    return bytes(sum((int(tile[y,x]) & 1) << (7-x) for x in range(8)) for y in range(8)) + \
           bytes(sum((int(tile[y,x]) >> 1) << (7-x) for x in range(8)) for y in range(8))


def build():
    rom = vanilla()
    stage = rom[0x21*8192:0x22*8192]
    native = decode(rom[0x10*8192+0x1000:0x10*8192+0x2000])
    # Graphics set 1 loads 16 pages beginning at $10:$9000 (4 KB, ending $10:$9FFF).
    art = np.asarray(Image.open(SOURCE).convert('RGB'), dtype=np.int32)
    rock = np.asarray(Image.open('CSE2/game_english/data/bkBlue.pbm').convert('RGB'), dtype=np.int32)
    tables = bytearray(stage[:0x500])
    # Collision classes other than air/solid have engine-specific silhouettes.
    keep = {m for m in range(256) if stage[0x400+m] >> 4 not in (0, 1)} | {0xFD, 0xFE, 0xFF}
    kept_tiles = {stage[q*256+m] for m in keep for q in range(4)}
    patterns = {native[t].tobytes(): t for t in kept_tiles if t not in OVERLAY}
    out = native.copy()
    free = iter(t for t in range(256) if t not in kept_tiles and t not in OVERLAY)
    # Infer each native metatile's exposed edges from its actual map occurrences.
    # Water/hazard classes count as non-solid; only the art selection uses this.
    edges = defaultdict(Counter)
    phases = defaultdict(Counter)
    for screen in range(29):
        grid = np.zeros((16, 16), dtype=np.uint8)
        sid = stage[0x1500+screen]
        for i in range(64):
            block = stage[0x900+sid*64+i]
            for k in range(4): grid[(i//8)*2+k//2,(i%8)*2+k%2] = stage[0x500+block*4+k]
        for y in range(16):
            for x in range(16):
                m = int(grid[y,x])
                phases[m][(x % 2,y % 2)] += 1
                if stage[0x400+m] >> 4 != 1: continue
                mask = tuple(not (0<=y+dy<16 and 0<=x+dx<16) or
                             stage[0x400+int(grid[y+dy,x+dx])] >> 4 == 1
                             for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)))
                edges[m][mask] += 1
    cells = {}
    def source_cell(index, pal, phase=(0,0)):
        key = (index, pal, phase if pal == 1 else None)
        if key not in cells:
            x, y = (index % 16)*16, (index // 16)*16
            rgb = art[y:y+16,x:x+16].copy()
            if pal == 1:
                # Grasstown's grass-rimmed rock shows bkBlue through Weed's navy
                # transparent pixels; the reference map relies on both layers.
                px,py=phase
                transparent=(rgb==np.array((0,0,32))).all(2)
                rgb[transparent]=rock[py*16:py*16+16,px*16:px*16+16][transparent]
            colors = np.array([NES[c] for c in PALS[pal]], dtype=np.int32)
            # Exact source art, reduced only to the chosen NES palette.
            pixels = ((rgb[:,:,None,:] - colors[None,None,:,:])**2).sum(3).argmin(2).astype(np.uint8)
            cells[key] = pixels
        return cells[key]
    def tile_id(tile):
        key = tile.tobytes()
        if key not in patterns:
            try: t = next(free)
            except StopIteration: raise ValueError('Grasstown art exceeds 256 exact background tiles')
            patterns[key] = t
            out[t] = tile
        return patterns[key]
    for m in range(256):
        if m in keep: continue
        solid = stage[0x400+m] >> 4 == 1
        if solid:
            if m >= 0x90:
                pal = 0
                px,py=phases[m].most_common(1)[0][0] if phases[m] else (0,0)
                index = ((0x09,0x0A),(0x19,0x1A))[py][px]
            else:
                pal = 1
                up, down, left, right = edges[m].most_common(1)[0][0] if edges[m] else (True,)*4
                index = 0  # transparent Weed tile reveals the blue rock backdrop
                if not up: index = 0x40 + (m & 1)
                elif not down: index = 0x10 + (m & 1)
                elif not left: index = 0x27
                elif not right: index = 0x28
        else:
            pal = 3
            # Recessed vine wall behind the playable passage, distinct from rock.
            index = (0x23,0x24,0x33,0x34)[m % 4] if m < 0xD0 else 0
        phase = phases[m].most_common(1)[0][0] if phases[m] else (0,0)
        cell = source_cell(index, pal, phase)
        for q in range(4):
            y, x = (q//2)*8, (q%2)*8
            tables[q*256+m] = tile_id(cell[y:y+8,x:x+8])
        tables[0x400+m] = (stage[0x400+m] & 0xFC) | pal
    chr_data = b''.join(encode(tile) for tile in out)
    palettes = bytearray(stage[0x1590:0x15CC])
    for rec in range(3):
        for pal, colors in PALS.items():
            palettes[rec*20+pal*4:rec*20+pal*4+4] = bytes(colors)
            palettes[rec*20+16+pal] = 0  # native animations must not overwrite new colours
    return bytes(tables), chr_data, bytes(palettes), keep


def emit():
    tables, chr_data, palettes, keep = build()
    # The bank must be unused in the unexpanded assembled hack; expand.py mirrors
    # fixed banks only, leaving this new CHR bank intact.
    lines = ['; Generated by tools/misery_stage.py; Grasstown art, native stage-1 route.',
             'bank $21', 'org $A000']
    def db(data):
        for i in range(0,len(data),16):
            lines.append('  db ' + ','.join(f'${b:02X}' for b in data[i:i+16]))
    db(tables)
    lines.append('org $B590');db(palettes)
    # Initial stage graphics set 1: replace only the background load descriptor.
    assert vanilla()[0x28*8192+0x1909:0x28*8192+0x190D] == bytes((0x10,0x10,0x90,0))
    lines += ['bank $28','org $B909', f'  db ${BANK:02X},$10,$80,$00', f'bank ${BANK:02X}','org $8000']
    db(chr_data)
    Path('hack/gen/misery_stage.asm').write_text('\n'.join(lines)+'\n')
    print(f'Misery stage: {len(keep)} native hazard/door metatiles preserved, exact 256-tile CHR set')


def preview(path):
    tables, data, palettes, _ = build()
    tiles = decode(data)
    stage = vanilla()[0x21*8192:0x22*8192]
    atlas = Image.new('RGB',(4*260,8*256),(40,40,40))
    draw = ImageDraw.Draw(atlas)
    for screen in range(29):
        sid = stage[0x1500+screen]
        img = np.zeros((256,256,3),np.uint8)
        for i in range(64):
            block = stage[0x900+sid*64+i]
            for k in range(4):
                mt = stage[0x500+block*4+k]
                pal = tables[0x400+mt]&3
                colors = np.array([NES[c] for c in palettes[pal*4:pal*4+4]],np.uint8)
                for q in range(4):
                    y=(i//8)*32+(k//2)*16+(q//2)*8
                    x=(i%8)*32+(k%2)*16+(q%2)*8
                    img[y:y+8,x:x+8] = colors[tiles[tables[q*256+mt]]]
        x,y=(screen%4)*260,(screen//4)*256
        atlas.paste(Image.fromarray(img[:240]),(x,y))
        draw.text((x+4,y+240),f'screen {screen}',fill='white')
    atlas.save(path)


if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1]=='preview': preview(sys.argv[2])
    else: emit()
