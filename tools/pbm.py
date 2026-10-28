# Minimal reader for CSE2's .pbm (Windows BMP, 4/8-bit indexed).
import struct
class Bmp:
    def __init__(self, path):
        d = open(path, "rb").read()
        self.off, = struct.unpack_from("<I", d, 10)
        self.w, self.h, _, self.bpp = struct.unpack_from("<iiHH", d, 18)
        ncol = struct.unpack_from("<I", d, 46)[0] or (1 << self.bpp)
        self.pal = [tuple(d[54 + i * 4: 57 + i * 4][::-1]) for i in range(ncol)]
        self.stride = ((self.w * self.bpp + 31) // 32) * 4
        self.d = d
    def px(self, x, y):
        row = self.off + (self.h - 1 - y) * self.stride
        if self.bpp == 4:
            b = self.d[row + x // 2]
            return (b >> 4) if x % 2 == 0 else (b & 15)
        return self.d[row + x]
    def rgb(self, x, y):
        return self.pal[self.px(x, y)]
