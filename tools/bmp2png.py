# tools/bmp2png.py in.bmp out.png [scale] — 4/8-bit indexed BMP to PNG (for viewing CSE2 sheets)
import sys, struct, zlib
d = open(sys.argv[1], "rb").read()
S = int(sys.argv[3]) if len(sys.argv) > 3 else 3
off, = struct.unpack_from("<I", d, 10)
w, h, _, bpp = struct.unpack_from("<iiHH", d, 18)
ncol = struct.unpack_from("<I", d, 46)[0] or (1 << bpp)
pal = [tuple(d[54 + i * 4: 54 + i * 4 + 3][::-1]) for i in range(ncol)]
stride = ((w * bpp + 31) // 32) * 4
def px(x, y):
    row = off + (h - 1 - y) * stride
    if bpp == 4:
        b = d[row + x // 2]
        return (b >> 4) if x % 2 == 0 else (b & 15)
    return d[row + x]
rows = []
for y in range(h):
    line = b"".join(bytes(pal[px(x, y)]) * S for x in range(w))
    rows += [b"\0" + line] * S
def chunk(k, c): return struct.pack(">I", len(c)) + k + c + struct.pack(">I", zlib.crc32(k + c) & 0xffffffff)
open(sys.argv[2], "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * S, h * S, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))
print(w, h, bpp, "palette:", [f"{i}:{c[0]:02X}{c[1]:02X}{c[2]:02X}" for i, c in enumerate(pal)])
