"""Compare compiled enemy pixels/anchors with the supplied source ZIP.

Usage: python3 -I tools/test_shovel_enemy_packing.py /path/to/enemies.zip
Source sheets are not committed. This checks every installed pose in both facings,
including opaque black, across both CHR sets; Mesen verifies runtime behavior.
"""
import argparse
import sys
import zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shovel_enemy_sprites import convert, PALETTES
from plains2chr import NES

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=Path)
args = parser.parse_args()
rom = Path('build/mm4quote.nes').read_bytes()[16:]
metadata = rom[0x5D*8192:0x5E*8192]
animations = {'beeto': {0x20: [0,1,2,1]},
              'blorb': {0x21: [0,1,2,3], 0x23: [2,3]},
              'boneclang': {0x22: [1,2], 0x24: [10], 0x25: [7], 0x26: [9]},
              'divedrake': {0x30: [0,1,2], 0x31: [6]}}
fails = 0

def check(label, ok):
    global fails
    print(('PASS ' if ok else 'FAIL ') + label, flush=True)
    fails += not ok

def pointer(lo, hi, index):
    return (metadata[(lo+index)&8191] | metadata[(hi+index)&8191]<<8)&8191

def signed(value):
    return value-256 if value&128 else value

def raster(sid, group, facing, palette):
    pos = pointer(0xB800, 0xBA00, sid)
    count, offsets = metadata[pos]+1, metadata[pos+1]
    coords = pointer(0xBC00, 0xBD00, offsets+facing)
    pixels, ranges = {}, []
    for piece in range(count):
        tid, attr = metadata[pos+2+piece*2:pos+4+piece*2]
        if attr&3 != palette: raise AssertionError('sprite uses the wrong colour palette')
        dy, dx = (signed(v) for v in metadata[coords+piece*2:coords+piece*2+2])
        check_tile = 0xA0 <= tid < 0x100
        if not check_tile: raise AssertionError(f'enemy tile outside allocation: {tid}')
        base = 0x60*8192 + group*4096 + (tid-0xA0)*16
        tile = rom[base:base+16]
        ranges.append(dy)
        for y in range(8):
            for x in range(8):
                value = (tile[y]>>(7-x)&1) | ((tile[y+8]>>(7-x)&1)<<1)
                if value:
                    ox = 7-x if (attr^(facing*64))&64 else x
                    oy = 7-y if attr&128 else y
                    pixels[dx+ox, dy+oy] = value
    peak = max(sum(y <= line < y+8 for y in ranges) for line in range(-64,64))
    return pixels, peak

with zipfile.ZipFile(args.source) as archive:
    for name, anims in animations.items():
        source = next(n for n in archive.namelist() if not n.startswith('__MACOSX/')
                      and name in n.lower() and n.endswith('.png'))
        tiles, frames, pictures = convert(archive.read(source), name)
        palette = [tuple(NES[c]) for c in PALETTES[name]]
        groups = (0,1) if name == 'blorb' else (1,) if name == 'boneclang' else (0,)
        for aid, indices in anims.items():
            ap = pointer(0xBE00, 0xBF00, aid)
            check(f'{name} animation {aid:02X}: frame count', metadata[ap]+1 == len(indices))
            for seq, source_frame in enumerate(indices):
                frame, picture = frames[source_frame], pictures[source_frame]
                shift = (-8,-3) if name == 'boneclang' and source_frame in (9,10) else (0,0)
                expected = {}
                for y in range(picture.height):
                    for x in range(picture.width):
                        pixel = picture.getpixel((x,y))
                        if pixel[3]:
                            expected[x-picture.width//2+shift[0], y-picture.height//2+shift[1]] = palette.index(pixel[:3])+1
                old_peak = max(sum(p['y'] <= line < p['y']+8 for p in frame['pieces']) for line in range(-64,64))
                sid = metadata[ap+2+seq]
                for group in groups:
                    for facing in (0,1):
                        actual, peak = raster(sid, group, facing, 3 if name in ('blorb','divedrake') else 2)
                        want = {(-x-1,y):v for (x,y),v in expected.items()} if facing else expected
                        check(f'{name} {source_frame}, set{group}, facing{facing}: exact source pixels and row budget', actual == want and peak <= old_peak)
                if name == 'boneclang' and source_frame in (1,2,9,10):
                    check(f'Boneclang {source_frame}: feet remain at the walking baseline', max(y for x,y in expected) == 14)
                if name == 'blorb':
                    check('green Blorb source row', frame['row'] == 2)

print('all passed' if not fails else f'{fails} FAILED')
raise SystemExit(bool(fails))
