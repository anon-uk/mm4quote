"""Encode the supplied dialogue portrait as NES background CHR and attributes.

Usage: python3 -I tools/shovel_portrait.py source.png [--out build/shovel/portrait]
The PNG preview is decoded from the binary outputs, never painted independently.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plains2chr import NES

SOURCE_COLOURS = {(0, 0, 0): 0x0F, (0, 136, 148): 0x1C,
                  (56, 192, 252): 0x2C, (255, 255, 255): 0x30,
                  (252, 160, 72): 0x27}
PALETTES = [(0x0F, 0x1C, 0x2C, 0x30), (0x0F, 0x1C, 0x2C, 0x27),
            (0x0F, 0x1C, 0x30, 0x27), (0x0F, 0x2C, 0x30, 0x27)]


def decode(chr_data, nametable, attribute, palettes):
    """Read the four 16x16 palette selectors and NES planar tile bytes."""
    out = np.zeros((32, 32, 3), np.uint8)
    for y in range(32):
        for x in range(32):
            tile = nametable[(y // 8) * 4 + x // 8]
            bit = 7 - x % 8
            colour = ((chr_data[tile * 16 + y % 8] >> bit) & 1) | (
                ((chr_data[tile * 16 + y % 8 + 8] >> bit) & 1) << 1)
            shift = (y // 16) * 4 + (x // 16) * 2
            pal = (attribute >> shift) & 3
            out[y, x] = NES[palettes[pal * 4 + colour]]
    return out


def convert(source, out):
    image = np.array(Image.open(source).convert('RGB'))
    active = np.any(image != (0, 255, 0), axis=2)
    yy, xx = np.nonzero(active)
    if not len(xx):
        raise ValueError('source has no foreground')
    bounds = [int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1]
    crop = image[bounds[1]:bounds[3], bounds[0]:bounds[2]]
    if crop.shape != (32, 32, 3):
        raise ValueError(f'expected 32x32 foreground, got {crop.shape[:2]}')
    target = np.zeros((32, 32, 3), np.int32)
    for y in range(32):
        for x in range(32):
            rgb = tuple(int(v) for v in crop[y, x])
            if rgb == (0, 255, 0):
                rgb = (0, 0, 0)
            if rgb not in SOURCE_COLOURS:
                raise ValueError(f'unmapped source colour {rgb}')
            target[y, x] = NES[SOURCE_COLOURS[rgb]]
    indices = np.zeros((32, 32), np.uint8)
    attribute = 0
    expected = np.zeros((32, 32, 3), np.uint8)
    choices = []
    for qy in range(2):
        for qx in range(2):
            sl = (slice(qy * 16, qy * 16 + 16), slice(qx * 16, qx * 16 + 16))
            options = []
            for p, codes in enumerate(PALETTES):
                colours = np.array([NES[c] for c in codes], np.int32)
                error = ((target[sl][:, :, None] - colours) ** 2).sum(3)
                options.append((int(error.min(2).sum()), p, error.argmin(2), colours))
            _, p, ix, colours = min(options, key=lambda v: (v[0], v[1]))
            indices[sl] = ix
            expected[sl] = colours[ix]
            attribute |= p << (qy * 4 + qx * 2)
            choices.append(p)
    chr_data = bytearray()
    for ty in range(4):
        for tx in range(4):
            tile = indices[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            for plane in range(2):
                for row in tile:
                    chr_data.append(sum(((int(v) >> plane) & 1) << (7 - x) for x, v in enumerate(row)))
    palette = bytes(c for p in PALETTES for c in p)
    nametable = bytes(range(16))
    out.mkdir(parents=True, exist_ok=True)
    (out / 'portrait.chr').write_bytes(chr_data)
    (out / 'portrait.nam').write_bytes(nametable)
    (out / 'portrait.atr').write_bytes(bytes([attribute]))
    (out / 'portrait.pal').write_bytes(palette)
    # Preview reads the written files through a separate bitplane decoder.
    rendered = decode((out / 'portrait.chr').read_bytes(), (out / 'portrait.nam').read_bytes(),
                      (out / 'portrait.atr').read_bytes()[0], (out / 'portrait.pal').read_bytes())
    assert np.array_equal(rendered, expected), 'CHR/attribute roundtrip failed'
    corrupted = bytearray(chr_data)
    corrupted[0] ^= 128
    assert not np.array_equal(decode(corrupted, nametable, attribute, palette), rendered)
    Image.fromarray(rendered).save(out / 'portrait-native.png')
    Image.fromarray(rendered).resize((512, 512), Image.Resampling.NEAREST).save(out / 'portrait-preview.png')
    result = {'source_sha256': hashlib.sha256(Path(source).read_bytes()).hexdigest(),
              'source_crop': bounds, 'size': [32, 32], 'chr_bytes': len(chr_data),
              'palette_codes': PALETTES, 'quadrant_palettes': choices,
              'attribute_byte': attribute,
              'pixels_approximated_for_attribute_limits': int(np.any(rendered != target, axis=2).sum()),
              'rom_integrated': False}
    (out / 'portrait.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--out', type=Path, default=Path('build/shovel/portrait'))
    args = parser.parse_args()
    convert(args.source, args.out)
