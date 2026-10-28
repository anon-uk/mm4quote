# Render the first frame of every animation in banks $0C/$0D to a contact sheet,
# using sprite tiles from bank $00 ($8000 = PPU tile 0) and $01 for tiles $80+.
import sys, os, zlib, struct
sys.path.insert(0, "tools")
from mm4spr import Mapper, anim, sprite, rom

def tile_px(t):
    o = 0x00 * 0x2000 + t * 16  # bank $00/$01 contiguous: tiles $00-$1FF
    d = rom[o:o + 16]
    return [[((d[y] >> (7 - x)) & 1) | (((d[y + 8] >> (7 - x)) & 1) << 1) for x in range(8)] for y in range(8)]

PAL = {0: [None, (0, 0, 0), (60, 188, 252), (0, 112, 236)],
       1: [None, (0, 0, 0), (252, 252, 252), (252, 188, 176)],
       2: [None, (0, 0, 0), (200, 76, 12), (252, 152, 56)],
       3: [None, (0, 0, 0), (0, 168, 0), (128, 208, 16)]}
m = Mapper(int(os.environ.get("B8", "0C"), 16), int(os.environ.get("BA", "0D"), 16))
lo, hi, out = int(sys.argv[1], 16), int(sys.argv[2], 16), sys.argv[3]
CELL, COLS, S = 56, 8, 3
n = hi - lo
rows = (n + COLS - 1) // COLS
W, H = COLS * CELL, rows * CELL
img = [[(48, 48, 48) if ((x // CELL + y // CELL) % 2) else (64, 64, 64) for x in range(W)] for y in range(H)]
for i, a in enumerate(range(lo, hi)):
    try:
        p, hdr, dur, frames = anim(m, a)
        f = next((f for f in frames if f), 0)
        if not f:
            continue
        sp, oset, tiles, offs = sprite(m, f, bool(hdr & 0x80))
    except Exception:
        continue
    cx, cy = (i % COLS) * CELL + CELL // 2, (i // COLS) * CELL + CELL // 2
    for (t, at), (dy, dx) in reversed(list(zip(tiles, offs))):
        px = tile_px(t)
        for y in range(8):
            for x in range(8):
                sx = 7 - x if at & 0x40 else x
                sy = 7 - y if at & 0x80 else y
                c = PAL[at & 3][px[sy][sx]]
                X, Y = cx + dx + x, cy + dy + y
                if c and 0 <= X < W and 0 <= Y < H:
                    img[Y][X] = c
    # anim id marker: a short white tick per bit
    for b in range(8):
        if a >> (7 - b) & 1:
            img[(i // COLS) * CELL + 1][(i % COLS) * CELL + 2 + b * 2] = (255, 255, 0)
raw = b"".join(b"\0" + b"".join(bytes(c) * S for c in row) for row in img for _ in range(S))
def chunk(k, d): return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
open(out, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W * S, H * S, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
