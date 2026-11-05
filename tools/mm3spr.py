"""Mega Man 3 (U) sprite reader for Doc Robot's art (read-only reference data).
The MM3 ROM is assembled locally from the user's reference disassembly
(refreshing-lemonade/megaman3-disassembly) into the ignored build/mm3/mm3.nes:
    tools/mm3_rom.sh
Format read from MM3's renderer ($1F:F108-$1F:F296 in bank1E_1F.asm):
  boss objects draw from sprite bank $15 ($8000 window): animation pointers $8000/$8080
  (id & $7F) -> [frame count - 1, frame duration, frame ids...];
  frame pointers $8100/$8200 -> [piece count - 1 (bit 7: offsets in bank $14, else $19),
  offset set, (tile, attribute) pairs]; offset sets $BE00/$BF00 of that bank ($A000
  window), facing right = set + 1, (dy, dx) per piece.
Doc Robot's sprite CHR: $1800 page = 1 KB CHR bank $20 (bank $01 table at $A200), $1C00
page = $21/$22 (bank $1D $B81B, per copied Robot Master); palettes: body = sprite palette
2 (bank $01 $A030 set: $0F $0F $27 $15), skull face = global palette 1 ($0F $0F $30 $37).
"""
import os
from pathlib import Path
ROM = Path(os.environ.get("MM3_ROM", Path(__file__).resolve().parent.parent / "build/mm3/mm3.nes"))
B = 0x2000
CHR_PAGES = [0, 0, 0x20, 0x21]          # 1 KB CHR banks for sprite $1000/$1400/$1800/$1C00

def available():
    return ROM.exists()

class MM3:
    def __init__(self):
        r = ROM.read_bytes()[16:]
        self.prg, self.chr = r[:0x40000], r[0x40000:]
    def rd(self, bank, a):
        return self.prg[bank * B + (a & 0x1FFF)]
    def anim(self, aid, abank=0x15):
        p = self.rd(abank, 0x8000 + (aid & 0x7F)) | self.rd(abank, 0x8080 + (aid & 0x7F)) << 8
        n = self.rd(abank, p) + 1
        return self.rd(abank, p + 1), [self.rd(abank, p + 2 + k) for k in range(n)]
    def frame(self, fid, flip=0, abank=0x15):
        """-> [(tile, attribute, dy, dx)]"""
        p = self.rd(abank, 0x8100 + fid) | self.rd(abank, 0x8200 + fid) << 8
        c = self.rd(abank, p)
        obank = 0x14 if c & 0x80 else 0x19
        oset = self.rd(abank, p + 1) + flip
        q = (self.rd(obank, 0xBE00 + oset) | self.rd(obank, 0xBF00 + oset) << 8) - 2
        s8 = lambda v: v - 256 if v > 127 else v
        return [(self.rd(abank, p + 2 + 2 * k), self.rd(abank, p + 3 + 2 * k),
                 s8(self.rd(obank, q + 2 + 2 * k)), s8(self.rd(obank, q + 3 + 2 * k)))
                for k in range((c & 0x7F) + 1)]
    def tile(self, t, pages=CHR_PAGES):
        """16-byte 2bpp pattern of sprite tile t"""
        o = pages[t >> 6] * 0x400 + (t & 63) * 16
        return self.chr[o:o + 16]
