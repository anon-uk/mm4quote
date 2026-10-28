# tools/chr2png.py <bank> <addr> <ntiles> <out.png>  — dump 2bpp NES tiles, 16 per row, 2x scale
import sys, zlib, struct
rom = open("build/vanilla.nes", "rb").read()[16:]
b, a, n, out = int(sys.argv[1], 16), int(sys.argv[2], 16), int(sys.argv[3]), sys.argv[4]
off = b * 0x2000 + (a & 0x1FFF)
pal = [(0, 0, 0), (0, 112, 236), (60, 188, 252), (252, 216, 168)]
cols, S = 16, 2
rows = (n + cols - 1) // cols
W, H = cols * 8 * S, rows * 8 * S
px = [[(40, 40, 40)] * W for _ in range(H)]
for t in range(n):
    d = rom[off + t * 16: off + t * 16 + 16]
    tx, ty = (t % cols) * 8, (t // cols) * 8
    for y in range(8):
        for x in range(8):
            c = ((d[y] >> (7 - x)) & 1) | (((d[y + 8] >> (7 - x)) & 1) << 1)
            for sy in range(S):
                for sx in range(S):
                    px[(ty + y) * S + sy][(tx + x) * S + sx] = pal[c]
raw = b"".join(b"\0" + bytes(v for p in row for v in p) for row in px)
def chunk(k, d): return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
open(out, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
