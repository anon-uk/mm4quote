# Render a stage map screen to PNG: tools/render_map.py <stage id> <screen#> <chr bank> <chr src hi> out.png
# Map lookups as in Terrain_ProbeVertical; metatile -> tiles from $A000/$A100/$A200/$A300 (TL TR BL BR).
import sys, zlib, struct
import os
rom = open(os.environ.get("ROM", "build/vanilla.nes"), "rb").read()[16:]
B = 0x2000
stage, scr, cb, csrc, out = int(sys.argv[1], 16), int(sys.argv[2], 16), int(sys.argv[3], 16), int(sys.argv[4], 16), sys.argv[5]
bank = 0x20 + stage
rd = lambda a: rom[bank * B + (a & 0x1FFF)]
chr_ = rom[cb * B + (csrc * 256 - 0x8000) % B: cb * B + (csrc * 256 - 0x8000) % B + 0x1000]
sid = rd(0xB500 + scr)
W = H = 256
img = [[(0, 0, 0)] * W for _ in range(H)]
shade = [(0, 0, 0), (90, 90, 90), (170, 170, 170), (250, 250, 250)]
for i in range(64):
    blk = rd(0xA900 + sid * 0x40 + i)
    by, bx = (i >> 3) * 32, (i & 7) * 32
    for k in range(4):
        mt = rd(0xA500 + blk * 4 + k)
        my, mx = by + (k >> 1) * 16, bx + (k & 1) * 16
        for q in range(4):
            t = rd(0xA000 + q * 0x100 + mt)
            ty, tx = my + (q >> 1) * 8, mx + (q & 1) * 8
            d = chr_[t * 16: t * 16 + 16]
            for y in range(8):
                for x in range(8):
                    c = ((d[y] >> (7 - x)) & 1) | (((d[y + 8] >> (7 - x)) & 1) << 1) if len(d) == 16 else 0
                    if ty + y < H: img[ty + y][tx + x] = shade[c]
S = 2
raw = b"".join(b"\0" + b"".join(bytes(c) * S for c in row) for row in img for _ in range(S))
ch = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
open(out, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W * S, H * S, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))
