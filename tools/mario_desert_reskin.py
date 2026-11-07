"""Mario's stage: Pharaoh Man's stage (stage 3, data bank $23) reskinned in Super Mario Bros. 3's
desert tiles (user, 2026-11-07: "for Mario's stage, use desert stage tiles"). MM4's layout,
rooms, checkpoints, doors and every cell's collision stay; only the art changes, cell by cell,
from SMB3's own data (SMB3_DIR: a checkout of github.com/captainsouthbird/smb3; CHR/*.pcx,
PRG/prg020.asm Tile_Layout_TS9 and prg027.asm PalSet_Desert; block names from smb3.asm):
  outdoor sky       TILE9_SKY $80 (the desert's light-blue sky, palette set 0)
  (cell classes: bit 4 = firm; $01 sand surface and $C1 body = quicksand, $11 firm stone)
  ground / walls    the sand-brick nine-patch TILE9_BRICK_UL..LR $55-$5D (UM $56 is also
                    SMB3's plain desert ground), edge pieces where a side is exposed
  firm stone ($11)  TILE9_THINVBLOCK_T/B $9B/$88 (one cell wide), else TILE9_BIGBLOCK $98-$87,
                    so firm footing stands out from the sinking sand
  quicksand         SMB3's quicksand, TILE3_QUICKSAND_TOP/MID $49/$4A of the Hills tileset
                    (World 2's quicksand levels), in the desert palette; animated in SMB3
  spikes ($33)      TILE9_SPIKEUP $7E, or TILE9_SPIKEDOWN $7D hanging from a ceiling
  pyramid back wall ($02, and air pockets inside the pyramid): black, as SMB3's pyramid
                    interior (drawn with the palettes' black ink: one universal sky colour)
  decoration        background cactus TILE9_CACTUS $93 / palm TILE9_TREETOP_* + TILE9_TREE on
                    open-desert ground
  lone firm cells   TILE9_BLOCK $7F
  boss door ($53)   MM4's own door (as Grasstown and Plains)
    python3 -I tools/mario_desert_reskin.py preview out.png
"""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image
import plains2chr as P
import grasstown_reskin as G

SMB3 = os.environ.get("SMB3_DIR", "build/references/smb3")
STAGE_BANK = 0x23
NSCREENS = 33
OUTDOOR = range(0, 11)                  # the open desert before the drop into the pyramid
SKY = 0x22
SOLID = {0x11, 0x12, 0x13}             # bit 4: firm (tools/docrobot_stage.py floor_at)
PILLAR = {0x11, 0x12}                   # firm stone in the open desert (columns among the sand)
QSAND = {0x01, 0xC1}                    # $01 the sand surface Quote sinks through, $C1 the body
SPIKE, DOOR, BACKWALL = 0x33, 0x53, 0x02

def chr_tiles(n):
    im = Image.open(f"{SMB3}/CHR/chr{n:03d}.pcx"); px = im.load()
    return [[[px[(t % 16) * 8 + x, (t // 16) * 8 + y] & 3 for x in range(8)] for y in range(8)] for t in range(64)]

def layout(prg, label):
    src = open(f"{SMB3}/PRG/{prg}").read().split(label + ":")[1]
    body = "\n".join(l.split(";")[0] for l in src.split("\n") if l.strip().startswith(".byte"))
    v = [int(x, 16) for x in re.findall(r"\$([0-9A-F]{2})", body)][:1024]
    return v[0:256], v[256:512], v[512:768], v[768:1024]          # UL, LL, UR, LR

def desert_palettes():
    line = open(f"{SMB3}/PRG/prg027.asm").read().split("PalSet_Desert:")[1].split("\n")[1]
    p = [int(x, 16) for x in re.findall(r"\$([0-9A-F]{2})", line.split(";")[0])]
    return [p[i * 4:i * 4 + 4] for i in range(4)]

class Blocks:
    """SMB3 blocks as 16x16 pixel index arrays (0-3) + palette, desert (TS9) and Hills (TS3)"""
    def __init__(self):
        self.pal = desert_palettes()
        self.ts9 = layout("prg020.asm", "Tile_Layout_TS9")
        self.ts3 = layout("prg016.asm", "Tile_Layout_TS3")
        self.t9 = chr_tiles(0x30) + chr_tiles(0x31) + chr_tiles(0x60) + chr_tiles(0x61)
        self.t3 = chr_tiles(0x1C) + chr_tiles(0x1D) + chr_tiles(0x60) + chr_tiles(0x61)
    def pix(self, b, hills=False):
        UL, LL, UR, LR = self.ts3 if hills else self.ts9
        T = self.t3 if hills else self.t9
        out = np.zeros((16, 16), int)
        for t, ox, oy in ((UL[b], 0, 0), (LL[b], 0, 8), (UR[b], 8, 0), (LR[b], 8, 8)):
            out[oy:oy + 8, ox:ox + 8] = np.array(T[t])
        return out, b >> 6
    def rgb(self, b, hills=False, black_bg=False):
        px, p = self.pix(b, hills)
        cols = [0x0F if black_bg else SKY] + self.pal[p][1:]
        return np.array([[P.NES[cols[v]] for v in row] for row in px], np.int32)

def grids():
    rom = G.vanilla(); bk = G.bank(rom, STAGE_BANK)
    rd = lambda a: bk[a & 0x1FFF]
    G.NSCREENS = NSCREENS
    pos = G.room_layout(bk)
    att = {}
    for s in range(NSCREENS):
        sid = rd(0xB500 + s)
        a = np.zeros((16, 16), int)
        for i in range(64):
            blk = rd(0xA900 + sid * 0x40 + i)
            for k in range(4):
                a[(i >> 3) * 2 + (k >> 1), (i & 7) * 2 + (k & 1)] = rd(0xA400 + rd(0xA500 + blk * 4 + k))
        att[s] = a
    return pos, att

def world(pos, att):
    """one global attribute map (rows x cols) over the stage's screen layout"""
    xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
    X0, Y0 = min(xs), min(ys)
    W, H = (max(xs) - X0 + 1) * 16, (max(ys) - Y0 + 1) * 16
    m = np.full((H, W), -1, int); scr = np.full((H, W), -1, int)
    for s, (x, y) in pos.items():
        m[(y - Y0) * 16:(y - Y0) * 16 + 16, (x - X0) * 16:(x - X0) * 16 + 16] = att[s]
        scr[(y - Y0) * 16:(y - Y0) * 16 + 16, (x - X0) * 16:(x - X0) * 16 + 16] = s
    return m, scr

def choose(m, scr):
    """-> per cell (block, hills?, black background?) or "door" / None (outside the stage)"""
    H, W = m.shape
    at = lambda y, x: m[y, x] if 0 <= y < H and 0 <= x < W and m[y, x] >= 0 else 0x13
    solid = lambda y, x: at(y, x) in SOLID or at(y, x) == DOOR
    out = {}
    for y in range(H):
        for x in range(W):
            a = m[y, x]
            if a < 0: continue
            inside = scr[y, x] not in OUTDOOR
            if a == DOOR: out[y, x] = "door"; continue
            if a in QSAND:
                out[y, x] = (0x49 if at(y - 1, x) not in QSAND else 0x4A, True, inside); continue
            if a == SPIKE:
                out[y, x] = (0x7D if solid(y - 1, x) and not solid(y + 1, x) else 0x7E, False, inside); continue
            if a in SOLID:
                if not inside and a in PILLAR and not solid(y, x - 1) and not solid(y, x + 1):
                    out[y, x] = (0x9B if not solid(y - 1, x) else 0x88, False, False); continue
                up, dn, lf, rt = (not solid(y - 1, x)), (not solid(y + 1, x)), (not solid(y, x - 1)), (not solid(y, x + 1))
                if up and dn and lf and rt:           # a lone firm cell: SMB3's plain block
                    out[y, x] = (0x7F, False, inside); continue
                row = 0 if up else (2 if dn else 1)
                col = 0 if (lf and not rt) else (2 if (rt and not lf) else 1)
                if not inside and a in PILLAR:
                    big = [[0x98, 0x99, 0x9A], [0x81, 0x82, 0x83], [0x84, 0x86, 0x87]]
                    out[y, x] = (big[row][col], False, False)
                else:
                    out[y, x] = (0x55 + row * 3 + col, False, inside)
                continue
            # air / back wall
            if inside:
                out[y, x] = (0x80, False, True)
            else:
                out[y, x] = (0x80, False, False)
    # decoration on the open desert: a palm every 14 cells and a cactus between, on the
    # ground surface, where 3 rows above are open sky
    for y in range(H):
        for x in range(W):
            if scr[y, x] in OUTDOOR and m[y, x] == 0 and y + 1 < H and (m[y + 1, x] in SOLID or m[y + 1, x] in QSAND) and \
               all(0 <= y - k and m[y - k, x] == 0 for k in range(1, 4)):
                if x % 14 == 3 and all(m[y, x + d] == 0 and m[y - 1, x + d] == 0 for d in (-1, 1) if 0 <= x + d < W):
                    out[y, x] = (0x92, False, False); out[y - 1, x] = (0x92, False, False)
                    out[y - 2, x - 1] = (0x8F, False, False); out[y - 2, x] = (0x90, False, False); out[y - 2, x + 1] = (0x91, False, False)
                elif x % 14 == 10:
                    out[y, x] = (0x93, False, False)
    return out

def render(m, scr, out, door):
    H, W = m.shape
    B = Blocks()
    img = np.zeros((H * 16, W * 16, 3), np.int32)
    cache = {}
    for (y, x), c in out.items():
        if c == "door": rgb = door
        else:
            if c not in cache: cache[c] = B.rgb(*c)
            rgb = cache[c]
        img[y * 16:y * 16 + 16, x * 16:x * 16 + 16] = rgb
    return Image.fromarray(img.astype(np.uint8))

def main():
    if len(sys.argv) < 3 or sys.argv[1] != "preview":
        raise SystemExit(__doc__)
    pos, att = grids()
    m, scr = world(pos, att)
    out = choose(m, scr)
    rom = G.vanilla(); bk = G.bank(rom, STAGE_BANK)
    door = np.full((16, 16, 3), 96, np.int32)       # (preview: MM4's door drawn grey)
    im = render(m, scr, out, door)
    im.save(sys.argv[2])
    B = Blocks(); tiles = set()
    for c in set(v for v in out.values() if v != "door"):
        b, hills, _ = c
        UL, LL, UR, LR = B.ts3 if hills else B.ts9
        tiles |= {(hills, t) for t in (UL[b], LL[b], UR[b], LR[b])}
    print("preview", im.size, "cells", len(out), "distinct SMB3 blocks", len(set(out.values())) - 1,
          "8x8 tiles", len(tiles), "(+ MM4's boss door)")

if __name__ == "__main__":
    main()
