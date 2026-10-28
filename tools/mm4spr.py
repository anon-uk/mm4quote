# Decode MM4 object animations / metasprites from the built ROM.
# Layout (read by Obj_Draw at $3EDC67), banks mapped $8000=$F5, $A000=$F6:
#   anim ptr      = $BE00[anim] | $BF00[anim] << 8
#   anim data     = [flags|count-1, frame duration, frame ids...]  (flags bit7: use alt sprite table)
#   sprite ptr    = $B800/$BA00[id]  (alt: $B900/$BB00[id])
#   sprite data   = [count-1, offset-set index, (tile, attr) * count]
#   offset ptr    = $BC00/$BD00[set (+1 when facing right)]: (dy, dx) per sprite, signed
import sys
import os
rom = open(os.environ.get("ROM", "build/vanilla.nes"), "rb").read()[16:]

class Mapper:
    def __init__(self, b8000, bA000):
        self.b = {0x8000: b8000, 0xA000: bA000}
    def rd(self, addr, n=1):
        base = addr & 0xE000
        bank = self.b.get(base)
        if bank is None:
            bank = 0x3E if base == 0xC000 else 0x3F
        o = bank * 0x2000 + (addr & 0x1FFF)
        return rom[o:o + n]
    def b1(self, addr):
        return self.rd(addr)[0]

def s8(v):
    return v - 256 if v >= 128 else v

def anim(m, a):
    p = m.b1(0xBE00 + a) | m.b1(0xBF00 + a) << 8
    hdr = m.b1(p)
    n = (hdr & 0x7F) + 1
    return p, hdr, m.b1(p + 1), list(m.rd(p + 2, n))

def sprite(m, sid, alt=False):
    lo, hi = (0xB900, 0xBB00) if alt else (0xB800, 0xBA00)
    p = m.b1(lo + sid) | m.b1(hi + sid) << 8
    cnt = m.b1(p) + 1
    oset = m.b1(p + 1)
    tiles = [(m.b1(p + 2 + i * 2), m.b1(p + 3 + i * 2)) for i in range(cnt)]
    op = m.b1(0xBC00 + oset) | m.b1(0xBD00 + oset) << 8
    offs = [(s8(m.b1(op + i * 2)), s8(m.b1(op + i * 2 + 1))) for i in range(cnt)]
    return p, oset, tiles, offs

if __name__ == "__main__":
    m = Mapper(0x0C, 0x0D)
    lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
    for a in range(lo, hi):
        p, hdr, dur, frames = anim(m, a)
        print(f"anim {a:02X} @{p:04X} flags {hdr & 0x80:02X} dur {dur:3d} frames {' '.join(f'{f:02X}' for f in frames)}")
        if len(sys.argv) > 3:
            for f in dict.fromkeys(frames):
                if f == 0:
                    continue
                sp, oset, tiles, offs = sprite(m, f, bool(hdr & 0x80))
                desc = " ".join(f"{t:02X}/{at:02X}@{dy},{dx}" for (t, at), (dy, dx) in zip(tiles, offs))
                print(f"    spr {f:02X} @{sp:04X} oset {oset:02X}: {desc}")
