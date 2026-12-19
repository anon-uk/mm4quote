"""Castlevania III (U) level $02, Forest of Madness, read straight from the CV3 disassembly
(cyneprepou4uk/NES-Games-Disassembly, folder "Castlevania 3"; CV3_DIR). Claude, 2026-12-19.

What CV3 does, and where it is in the disassembly:
- rooms: bank_90 _off044 (per sub-level 00-04: room count - 1, room pointers, stairs
  transition bytes); a room = cam_pos_hi (screens - 1), then per screen 6 rows x 8 columns
  of 32x32 block ids (_off047_*).
- blocks: bank_90 _off045 (16 tile bytes, 4x4) and _off046 (one attribute byte a block).
- BG CHR (MMC5, 8x16 sprites: BG = $5128-$512B, 1 KB each): [$40, room byte 0, room byte 1,
  $43] (bank_80 sub_90CD_set_chr_banks; per-room bytes: off_81B7.. _bg_Forest_of_Madness).
- sprite CHR per room ($5122/$5123): off_8314.. _spr_Forest_of_Madness.
- BG palettes: palette 0 = $0F,$16,$26,$20 (_off003_8766_09); palettes 1-3 colours 1-3 = 9
  colours of tbl_8779 picked per room (off_870A.. _bg).
- collision: a 16x16 cell's type comes from its top-left tile (bank_FF sub_D3B9_convert_byte):
  tiles $00-$7F through the 8 thresholds of room bank 0's table, $80-$BF through room bank 1's
  (bank_80 tbl_843D; $4D: tiles $B8-$BF -> 6), $C0+: $DC/$DD -> 5, $DE/$DF -> 7, $E4/$E5 -> 0.
- candles: bank_8E _off051_* (type byte, X word); enemy spawners: bank_94 off_95B9.. ;
  stairs: see STAIRS below.
    python3 -I tools/cv3_forest.py OUT_DIR      (reference PNGs of every room)
"""
import os, re, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
CV3_DIR = Path(os.environ.get("CV3_DIR", "build/references/NES-Games-Disassembly/Castlevania 3"))

# (sub-level, room) -> _off047 label suffix, in each sub-level's own order (_off044)
ROOMS = {
    (0, 0): "_off047_9C57_02_00_00_Forest_of_Madness",
    (0, 1): "_off047_9B05_02_00_01_Forest_of_Madness",
    (1, 0): "_off047_99E4_02_01_00_Forest_of_Madness",
    (2, 0): "_off047_9CE8_02_02_00_Forest_of_Madness",
    (2, 1): "_off047_9B96_02_02_01_Forest_of_Madness",
    (3, 0): "_off047_9F5C_02_03_00_Forest_of_Madness",
    (3, 1): "_off047_9DDA_02_03_01_Forest_of_Madness",
    (3, 2): "_off047_9DA9_02_03_02_Forest_of_Madness",
    (4, 0): "_off047_9F8D_02_04_00_Forest_of_Madness",
    (4, 1): "_off047_9E9B_02_04_01_Forest_of_Madness",
}
BG_BANKS = {   # (sub, room) -> (room byte 0, room byte 1, sprite bank $5125)
    (0, 0): (0x4B, 0x4D, 0x36), (0, 1): (0x4B, 0x4D, 0x36), (1, 0): (0x4B, 0x4D, 0x36),
    (2, 0): (0x4C, 0x4D, 0x36), (2, 1): (0x4B, 0x4D, 0x36),
    (3, 0): (0x4C, 0x4D, 0x36), (3, 1): (0x4B, 0x4D, 0x36), (3, 2): (0x4C, 0x4D, 0x36),
    (4, 0): (0x4C, 0x4D, 0x4C), (4, 1): (0x4C, 0x4D, 0x36),
}
SPR_BANKS = {  # (sub, room) -> ($5122, $5123)
    (0, 0): (0x08, 0x0F), (0, 1): (0x0C, 0x13), (1, 0): (0x0C, 0x0D),
    (2, 0): (0x0A, 0x13), (2, 1): (0x0A, 0x7B),
    (3, 0): (0x0A, 0x13), (3, 1): (0x0C, 0x0D), (3, 2): (0x08, 0x19),
    (4, 0): (0x1C, 0x13), (4, 1): (0x0C, 0x13),
}
PAL_SET = {    # (sub, room) -> con_8779 index
    (0, 0): 6, (0, 1): 6, (1, 0): 7, (2, 0): 7, (2, 1): 7,
    (3, 0): 8, (3, 1): 7, (3, 2): 7, (4, 0): 8, (4, 1): 8,
}
PAL0 = [0x0F, 0x16, 0x26, 0x20]
FIXED_BG = (0x40, 0x43)            # $5128, $512B
COLL_TABLES = {0x4B: [(8, 0x80)], 0x4C: [(8, 0x80)], 0x4D: [(6, 0xB8), (2, 0xC0)]}


def asm(name):
    return (CV3_DIR / name).read_text(errors="replace")


def label_bytes(txt, label):
    """the .byte/.word data after `label:` up to the next label (words little-endian)"""
    m = re.search(rf"^{re.escape(label)}:", txt, re.M)
    if not m:
        raise KeyError(label)
    out = []
    for line in txt[m.end():].splitlines():
        s = line.split(";")[0].strip()
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*:", s):
            break
        mb = re.search(r"\.byte\s+(.+)", s)
        mw = re.search(r"\.word\s+(.+)", s)
        if mb:
            for t in mb.group(1).split(","):
                t = t.strip()
                v = re.search(r"\$([0-9A-Fa-f]+)\s*$", t)
                if v: out.append(int(v.group(1), 16))
        elif mw:
            for t in mw.group(1).split(","):
                v = re.search(r"\$([0-9A-Fa-f]+)\s*$", t.strip())
                if v:
                    w = int(v.group(1), 16); out += [w & 0xFF, w >> 8]
    return out


class Forest:
    def __init__(self):
        b90 = asm("bank_90.asm")
        self.blocks = label_bytes(b90, "_off045_0x022120_02_Forest_of_Madness")
        self.attrs = label_bytes(b90, "_off046_0x022640_02_Forest_of_Madness")
        self.chr = (CV3_DIR / "CHR_ROM.chr").read_bytes()
        b80 = asm("bank_80.asm")
        m = re.search(r"^tbl_8779_9_colors_for_background:", b80, re.M)
        cols = []
        for line in b80[m.end():].splitlines():
            s = line.split(";")[0]
            if re.match(r"^\s*[A-Za-z_]\w*:", s): break
            mb = re.search(r"\.byte\s+(.+)", s)
            if mb: cols += [int(t.strip()[1:], 16) for t in mb.group(1).split(",")]
        self.colors9 = cols
        self.rooms = {}
        for key, lab in ROOMS.items():
            d = label_bytes(b90, lab)
            n = d[0] + 1
            self.rooms[key] = [d[1 + s * 48: 1 + (s + 1) * 48] for s in range(n)]

    def bg_chr(self, key):
        """256 tiles x 16 bytes: [$40, room0, room1, $43]"""
        b0, b1, _ = BG_BANKS[key]
        return b"".join(self.chr[b * 1024:(b + 1) * 1024] for b in (FIXED_BG[0], b0, b1, FIXED_BG[1]))

    def palettes(self, key):
        c = self.colors9[PAL_SET[key] * 9: PAL_SET[key] * 9 + 9]
        return [PAL0] + [[0x0F] + c[i * 3:i * 3 + 3] for i in range(3)]

    def coll_of_tile(self, key, t):
        b0, b1, _ = BG_BANKS[key]
        if t < 0x80 or t < 0xC0:
            tab = COLL_TABLES[b0 if t < 0x80 else b1]
            th = [v for n, v in tab for _ in range(n)]
            return sum(1 for v in th if t >= v)
        return {0xDC: 5, 0xDD: 5, 0xDE: 7, 0xDF: 7}.get(t, 0)

    def room_tiles(self, key):
        """(tiles[rows=24][cols], pal[24][cols], coll[12][cols/2]) of the whole room"""
        scr = self.rooms[key]
        W = len(scr) * 32
        tiles = np.zeros((24, W), int); pal = np.zeros((24, W), int)
        for s, body in enumerate(scr):
            for br in range(6):
                for bc in range(8):
                    bi = body[br * 8 + bc]
                    blk = self.blocks[bi * 16:(bi + 1) * 16]
                    at = self.attrs[bi]
                    for ty in range(4):
                        for tx in range(4):
                            q = (ty // 2) * 2 + (tx // 2)
                            y, x = br * 4 + ty, s * 32 + bc * 4 + tx
                            tiles[y, x] = blk[ty * 4 + tx]
                            pal[y, x] = (at >> (q * 2)) & 3
        coll = np.array([[self.coll_of_tile(key, tiles[y * 2, x * 2]) for x in range(W // 2)] for y in range(12)])
        return tiles, pal, coll

    def render(self, key, coll_overlay=False):
        from nes_palette import NES
        tiles, pal, coll = self.room_tiles(key)
        chrb = self.bg_chr(key)
        pals = self.palettes(key)
        H, W = tiles.shape
        img = np.zeros((H * 8, W * 8, 3), np.uint8)
        for y in range(H):
            for x in range(W):
                t = tiles[y, x]
                lo = chrb[t * 16:t * 16 + 8]; hi = chrb[t * 16 + 8:t * 16 + 16]
                p = pals[pal[y, x]]
                for r in range(8):
                    for c in range(8):
                        v = ((lo[r] >> (7 - c)) & 1) | (((hi[r] >> (7 - c)) & 1) << 1)
                        img[y * 8 + r, x * 8 + c] = NES[p[v]]
        if coll_overlay:
            for y in range(coll.shape[0]):
                for x in range(coll.shape[1]):
                    if coll[y, x]:
                        col = {6: (255, 0, 0), 5: (0, 255, 0), 7: (0, 128, 255)}.get(coll[y, x], (255, 255, 0))
                        img[y * 16, x * 16:x * 16 + 16] = col
                        img[y * 16:y * 16 + 16, x * 16] = col
        return img


if __name__ == "__main__":
    from PIL import Image
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "build/cv3_ref")
    out.mkdir(parents=True, exist_ok=True)
    f = Forest()
    for key in ROOMS:
        Image.fromarray(f.render(key, coll_overlay=True)).save(out / f"room_{key[0]}_{key[1]}.png")
        tiles, pal, coll = f.room_tiles(key)
        print(key, "screens", len(f.rooms[key]), "coll types", sorted(set(coll.flatten())),
              "tile banks used", sorted({t >> 6 for t in tiles.flatten()}))
