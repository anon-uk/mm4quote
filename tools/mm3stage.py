"""Mega Man 3 (U) stage reader (build/mm3/mm3.nes, assembled by tools/mm3_rom.sh; reference only,
never committed). Format, from the disassembly's renderer and room code (bank1E_1F.asm):
  stage n's data is PRG bank n mapped at $A000 ($F5 = $22);
  $AA00 screen list (screen -> layout id); $AA40 room table: low 5 bits = screens - 1,
  $80 = the room is entered going up, $40 going down (else to the right), and its later screens
  continue right with $20, else up/down as the entry; $AA60 room -> (?, palette set) (2 bytes per
  room; the set is the second), palettes $AA82 + 20 * set (16 colours + 4 bytes of palette cycling);
  $AA80/$AA81 BG CHR banks (MMC3 2 KB banks R0/R1, in 1 KB units; CHR-ROM);
  layouts $AF00 + id * 64 (8 x 8 blocks of 32x32, row-major), blocks $B700 + b * 4 (four
  metatile ids: TL TR BL BR), metatiles $BB00/$BC00/$BD00/$BE00 (tiles TL TR BL BR) and
  $BF00 (bits 0-1 palette, bits 4-7 collision: $00 air, $10 solid, $20 ladder, $40 ladder top,
  $3x spikes, $5x MM3's own specials).
The Doc Robot stages are 8 Needle, 9 Gemini, 10 Spark, 11 Shadow (their own banks and CHR).
"""
import os
import numpy as np

ROM = os.environ.get("MM3_ROM", "build/mm3/mm3.nes")
DOC_STAGES = {"needle": 8, "gemini": 9, "spark": 10, "shadow": 11}

def available():
    return os.path.exists(ROM)

class Stage:
    def __init__(self, n):
        r = open(ROM, "rb").read()[16:]
        self.prg, self.chr, self.n = r[:0x40000], r[0x40000:], n
        self.c0, self.c1 = self.rd(0xAA80), self.rd(0xAA81)
    def rd(self, a): return self.prg[self.n * 0x2000 + (a & 0x1FFF)]
    def tile(self, t):
        o = (self.c0 if t < 0x80 else self.c1) * 0x400 + (t & 0x7F) * 16
        b = self.chr[o:o + 16]
        return np.array([[((b[y] >> (7 - x)) & 1) | (((b[y + 8] >> (7 - x)) & 1) << 1) for x in range(8)]
                         for y in range(8)], np.uint8)
    def attr(self, m): return self.rd(0xBF00 + m)
    def mtiles(self, m): return [self.rd(a + m) for a in (0xBB00, 0xBC00, 0xBD00, 0xBE00)]
    def pix(self, m):
        out = np.zeros((16, 16), np.uint8)
        for q, t in enumerate(self.mtiles(m)):
            out[(q >> 1) * 8:(q >> 1) * 8 + 8, (q & 1) * 8:(q & 1) * 8 + 8] = self.tile(t)
        return out
    def palette(self, room=0):
        s = self.rd(0xAA61 + room * 2)
        return [self.rd(0xAA82 + s * 20 + i) & 0x3F for i in range(16)]
    def rooms(self):
        """-> [(flags, first screen, count)] until the screens run out"""
        out, s = [], 0
        for r in range(32):
            f = self.rd(0xAA40 + r)
            n = (f & 0x1F) + 1
            out.append((f, s, n)); s += n
            if self.rd(0xAA40 + r + 1) == 0 and self.rd(0xAA40 + r + 2) == 0: break
        return out
    def grid(self, s):
        """screen s -> 16 x 16 metatile ids"""
        sid = self.rd(0xAA00 + s)
        g = np.zeros((16, 16), int)
        for b in range(64):
            blk = self.rd(0xAF00 + sid * 64 + b)
            for q in range(4):
                g[(b // 8) * 2 + q // 2, (b % 8) * 2 + q % 2] = self.rd(0xB700 + blk * 4 + q)
        return g
    def layout(self):
        """screen -> (x, y) in screens, MM4's interpretation of the room table"""
        pos, x, y = {}, 0, 0
        for r, (f, s0, n) in enumerate(self.rooms()):
            for k in range(n):
                s = s0 + k
                if s > 0:
                    if k == 0:
                        if f & 0x40: y += 1
                        elif f & 0x80: y -= 1
                        else: x += 1
                    elif f & 0x20: x += 1
                    elif f & 0x40: y += 1
                    else: y -= 1
                pos[s] = (x, y)
        return pos
    def render_screen(self, s, room=0):
        from PIL import Image
        import plains2chr as P
        pal = self.palette(room)
        g = self.grid(s)
        im = np.zeros((256, 256, 3), np.uint8)
        for r in range(16):
            for c in range(16):
                m = g[r, c]; p = self.attr(m) & 3; px = self.pix(m)
                cols = np.array([P.NES[pal[0]]] + [P.NES[pal[p * 4 + i]] for i in (1, 2, 3)], np.uint8)
                im[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = cols[px]
        return Image.fromarray(im)
    def render_world(self, path, label=True):
        from PIL import Image, ImageDraw
        pos = self.layout()
        rooms = self.rooms()
        room_of = {s0 + k: r for r, (f, s0, n) in enumerate(rooms) for k in range(n)}
        xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
        X0, Y0 = min(xs), min(ys)
        W, H = (max(xs) - X0 + 1) * 256, (max(ys) - Y0 + 1) * 256
        img = Image.new("RGB", (W, H), (60, 0, 60)); d = ImageDraw.Draw(img)
        for s, (x, y) in pos.items():
            img.paste(self.render_screen(s, room_of[s]), ((x - X0) * 256, (y - Y0) * 256))
            if label: d.text(((x - X0) * 256 + 4, (y - Y0) * 256 + 4), f"s{s} r{room_of[s]}", fill=(255, 255, 0))
        img.save(path)
        return img.size

if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    for name in sys.argv[2:] or DOC_STAGES:
        st = Stage(DOC_STAGES[name])
        print(name, st.rooms(), st.render_world(f"{sys.argv[1]}/{name}.png"))
