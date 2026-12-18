"""Mario's stage: Pharaoh Man's stage (stage 3, data bank $23) reskinned in Super Mario Bros. 3's
desert tiles (user, 2026-11-07: "for Mario's stage, use desert stage tiles"). MM4's layout,
rooms, checkpoints, doors and every cell's collision stay; only the art changes, cell by cell,
from SMB3's own data (SMB3_DIR: a checkout of github.com/captainsouthbird/smb3; CHR/*.pcx,
PRG/prg020.asm Tile_Layout_TS9 and prg027.asm PalSet_Desert; block names from smb3.asm):
  outdoor sky       TILE9_SKY $80 (the desert's light-blue sky, palette set 0)
  (MM4 cell byte = collision | palette: $1x firm, $Cx quicksand, $3x spikes, $5x door, $0x air)
  dune lip ($01)    MM4 draws its dunes in this air row over the quicksand; SMB3's quicksand
                    top carries its own surface edge, so the row is sky and the top quicksand
                    row is TILE3_QUICKSAND_TOP: the surface meets Quote's feet
  ground / walls    the sand-brick nine-patch TILE9_BRICK_UL..LR $55-$5D (UM $56 is also
                    SMB3's plain desert ground), edge pieces where a side is exposed
  firm stone ($11)  TILE9_THINVBLOCK_T/B $9B/$88 (one cell wide), else TILE9_BIGBLOCK $98-$87,
                    so firm footing stands out from the sinking sand
  quicksand         SMB3's quicksand, TILE3_QUICKSAND_TOP/MID $49/$4A of the Hills tileset
                    (World 2's quicksand levels), in the desert palette; animated in SMB3
  spikes ($33)      TILE9_SPIKEUP $7E, or TILE9_SPIKEDOWN $7D hanging from a ceiling
  pyramid back wall ($02, and air pockets inside the pyramid): SMB3's dark desert bricks $8D
                    (user, 2026-11-07: "the underground area needs a background"; opaque, so the
                    stage keeps one universal sky colour)
  ? blocks, bricks  (user, 2026-11-07) one-cell-thick floating platforms are SMB3 bricks
                    TILEA_BRICK $67 with a ? block TILEA_QBLOCK $60 every 4th; lone firm cells
                    are ? blocks. Collision is unchanged (they are not hittable)
  decoration        background cactus TILE9_CACTUS $93 / palm TILE9_TREETOP_* + TILE9_TREE on
                    open-desert ground
  boss door ($53)   MM4's own door (as Grasstown and Plains)
Build: stage bank $23 (metatiles, blocks, screens, palettes; palette cycling off) and the
background tiles at $54:$9000, loaded by every graphics entry that loaded Pharaoh's background
(stage set $28:$B94B, the interior set $BACF/$BAD3, pause restore $BB8E).
BG palettes: 1/2 = SMB3's desert palettes 1/2 (0 and 3 repeat 2); colour 0 = the desert sky
$22. MM4's door and frame are recoloured into palette 2 with black ink where MM4 showed its
black background; spikes in the pyramid get black gaps.
    python3 -I tools/mario_desert_reskin.py preview out.png | emit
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
# MM4's cell byte ($A400+metatile) = collision (bits 7-2) | palette (bits 1-0):
SOLID = {0x11, 0x12, 0x13}              # collision $10, firm
PILLAR = {0x11, 0x12}                   # firm, palette 1/2 in the open desert: stone columns
QSAND = {0xC1}                          # collision $C0: quicksand
# ($00/$01/$02 are air in palettes 0/1/2: outdoors $01 is MM4's dune lip drawn over the
# quicksand's top, inside the pyramid $01 the paired wall decorations and $02 the back wall)
SPIKE, DOOR, BACKWALL = 0x33, 0x53, 0x02
QBLOCK, BRICK = 0x60, 0x67              # TILEA_QBLOCKFLOWER (? block), TILEA_BRICK
BACKBRICK = 0x8D                        # SMB3's dark desert bricks: opaque, dark behind the tan walls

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
            if a == DOOR or (a == 0x12 and DOOR in (at(y, x - 1), at(y, x + 1))):
                out[y, x] = "door"; continue       # the door and its frame ($12): MM4's own art
            if a in QSAND:
                out[y, x] = (0x49 if at(y - 1, x) not in QSAND else 0x4A, True, inside); continue
            if a == SPIKE:
                out[y, x] = (0x7D if solid(y - 1, x) and not solid(y + 1, x) else 0x7E, False, inside); continue
            if a in SOLID:
                if not inside and a in PILLAR and not solid(y, x - 1) and not solid(y, x + 1):
                    out[y, x] = (0x9B if not solid(y - 1, x) else 0x88, False, False); continue
                up, dn, lf, rt = (not solid(y - 1, x)), (not solid(y + 1, x)), (not solid(y, x - 1)), (not solid(y, x + 1))
                if up and dn and lf and rt:           # a lone firm cell: a ? block (user)
                    out[y, x] = (QBLOCK, False, inside); continue
                if up and dn:                         # a floating one-cell-thick platform:
                    run = x                           # bricks, a ? block every 4th from its left end
                    while solid(y, run - 1) and not solid(y - 1, run - 1) and not solid(y + 1, run - 1): run -= 1
                    out[y, x] = (QBLOCK if (x - run) % 4 == 1 else BRICK, False, inside); continue
                row = 0 if up else (2 if dn else 1)
                col = 0 if (lf and not rt) else (2 if (rt and not lf) else 1)
                if not inside and a in PILLAR:
                    big = [[0x98, 0x99, 0x9A], [0x81, 0x82, 0x83], [0x84, 0x86, 0x87]]
                    out[y, x] = (big[row][col], False, False)
                else:
                    out[y, x] = (0x55 + row * 3 + col, False, inside)
                continue
            # air / back wall: SMB3's dark bricks inside the pyramid (user: not black)
            if inside:
                out[y, x] = (BACKBRICK, False, True)
            else:
                out[y, x] = (0x80, False, False)
    # decoration on the open desert: a palm every 14 cells and a cactus between, on the
    # ground surface, where 3 rows above are open sky
    for y in range(H):
        for x in range(W):
            air = lambda yy, xx: 0 <= yy < H and 0 <= xx < W and m[yy, xx] in (0x00, 0x01)
            if scr[y, x] in OUTDOOR and air(y, x) and y + 1 < H and (m[y + 1, x] in SOLID or m[y + 1, x] in QSAND) and \
               all(air(y - k, x) for k in range(1, 4)):
                if x % 14 == 3 and all(air(y, x + d) and air(y - 1, x + d) for d in (-1, 1)):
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

PALETTE_EVENTS = (0xD9, 0xDA, 0xDD)
CHR_BANK, CHR_SRC = 0x54, 0x90           # $54:$9000-$9FFF (bank $54 holds data to $055F)
OUT = "hack/gen/mario_desert.asm"

def vanilla_mt_pixels(rom, mt):
    """MM4 metatile mt of Pharaoh's stage as pixel indices; its tiles below $80 come from the
    pyramid's tile half ($26:$9800, where the door and its frame are), the rest from $11:$1800"""
    bk = G.bank(rom, STAGE_BANK); rd = lambda a: bk[a & 0x1FFF]
    out = np.zeros((16, 16), int)
    for q in range(4):
        t = rd(0xA000 + q * 0x100 + mt)
        src = G.bank(rom, 0x26)[0x1800 + t * 16:] if t < 0x80 else G.bank(rom, 0x11)[0x1800 + (t - 0x80) * 16:]
        for y in range(8):
            for x in range(8):
                out[(q >> 1) * 8 + y, (q & 1) * 8 + x] = ((src[y] >> (7 - x)) & 1) | (((src[y + 8] >> (7 - x)) & 1) << 1)
    return out, rd(0xA400 + mt) & 3

# MM4 drew the door and its frame over a black background colour; here the background colour
# is the desert sky, so they are recoloured into SMB3's desert palette 2 ($0F $27 $17) with
# their background as black ink (Mesen: the sky showed through the door and the spikes)
INK_DOOR = np.array([1, 2, 3, 1])         # vanilla door: bg, $38, $17, $07
INK_FRAME = np.array([1, 2, 3, 1])        # vanilla frame: bg, $26, $16, $08

def screens_for_rom():
    """-> grasstown_reskin.tables() screens (img indices, pal slot, col nibble, control) + palettes"""
    rom = G.vanilla(); bk = G.bank(rom, STAGE_BANK); rd = lambda a: bk[a & 0x1FFF]
    pos, att = grids()
    m, scr = world(pos, att)
    out = choose(m, scr)
    xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
    X0, Y0 = min(xs), min(ys)
    Bk = Blocks()
    interior = [rd(0xB590 + 20 + i) for i in range(16)]           # vanilla interior palettes
    door_px, door_p = vanilla_mt_pixels(rom, 0xFF)
    SLOT = {1: 1, 2: 2}
    pals = [Bk.pal[2][1:], Bk.pal[1][1:], Bk.pal[2][1:], Bk.pal[2][1:]]
    frames = {}
    res = []
    for si in range(NSCREENS):
        x0, y0 = (pos[si][0] - X0) * 16, (pos[si][1] - Y0) * 16
        img = np.zeros((256, 256), np.uint8); pal = np.zeros((16, 16), np.uint8)
        a = att[si]; col = a >> 4; control = a & 0xFC
        for r in range(16):
            for c in range(16):
                cell = out[y0 + r, x0 + c]
                if cell == "door":
                    if a[r, c] == DOOR:
                        px, p = INK_DOOR[door_px], 2
                    else:                                   # the door frame: vanilla metatile
                        mt = None
                        sid = rd(0xB500 + si)
                        blk = rd(0xA900 + sid * 0x40 + (r // 2) * 8 + c // 2)
                        mt = rd(0xA500 + blk * 4 + (r & 1) * 2 + (c & 1))
                        if mt not in frames: frames[mt] = vanilla_mt_pixels(rom, mt)[0]
                        px, p = INK_FRAME[frames[mt]], 2
                else:
                    b, hills, inside = cell
                    px, sp = Bk.pix(b, hills)
                    p = SLOT[sp]
                    if inside and b in (0x7D, 0x7E):        # spikes in the pyramid: black gaps
                        px = np.where(px == 0, 1, px)
                img[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = px
                pal[r, c] = p
        res.append(dict(img=img, pal=pal, col=col, control=control))
    return res, pals

ANIM_PAGES = (0x60, 0x62, 0x64, 0x66)     # SMB3's PT2_Anim: the background's animated half
ANIM_ORG = 0x9C00                         # bank $50, after the MM3 code (docrobot_mm3.asm)
ANIM_DATA = 0x9D00                        # frame data (code computes ANIM_DATA + index * 16)

def anim_asm(pats):
    """SMB3 animates its background by cycling the CHR of tiles $80-$FF through four pages
    (PRG030 PT2_Anim, every 8 frames): here the ? block's sparkle and the quicksand. Each used
    tile that differs across the pages gets its four frames; Desert_Anim (called every frame
    from Plains_WaterTick on stage 3) uploads one frame's tiles through MM4's NMI queue,
    4 tiles a frame, on the first frames of each 8."""
    B = Blocks()
    pos, att = grids(); m, scr = world(pos, att); out = choose(m, scr)
    used = set()
    for c in set(v for v in out.values() if v != "door"):
        b, h, _ = c; UL, LL, UR, LR = B.ts3 if h else B.ts9
        used |= {(h, t) for t in (UL[b], LL[b], UR[b], LR[b])}
    base = lambda h, t: np.array((B.t3 if h else B.t9)[t], np.uint8).tobytes()
    pages = [chr_tiles(p) + chr_tiles(p + 1) for p in ANIM_PAGES]
    anim = []
    for h, t in sorted(used):
        if t < 0x80: continue
        fr = [np.array(pg[t - 0x80], np.uint8).tobytes() for pg in pages]
        if any(f != fr[0] for f in fr):
            # its frame-0 pattern must be its own tile (no static cell shares it)
            assert sum(1 for u in used if base(*u) == base(h, t)) == 1, (h, hex(t))
            anim.append((pats.index(base(h, t)), fr))
    import plains_build as PB
    n = len(anim); parts = (n + 3) // 4
    L = ["", "; SMB3 background animation (? blocks, quicksand): Desert_Anim, bank $50",
         "bank $50", f"org ${ANIM_ORG:04X}", "Desert_Anim:",
         # the queue $0780 is shared: $19 = row writes (+1), $1A = MM4's scroll columns (+32);
         # with both set the NMI writes the one buffer both ways (Mesen: striped tiles and
         # smeared columns while scrolling), so nothing is queued while either is pending
         "  LDA $19", "  ORA $1A", "  BNE .rts", "  INC $60B0", "  LDA $60B0", "  AND #7", f"  CMP #{parts}", "  BCS .rts",
         "  ASL", "  ASL", "  STA $02", "  CLC", "  ADC #4", f"  CMP #{n}", "  BCC +", f"  LDA #{n}", "+",
         "  STA $04", "  LDA $60B0", "  LSR", "  LSR", "  LSR", "  AND #3", "  TAY", "  LDA Desert_PhaseN,y",
         "  STA $03", "  LDX #0", ".tile:", "  LDY $02", "  CPY $04", "  BCS .end", "  LDA Desert_AnimTiles,y",
         "  PHA", "  LSR", "  LSR", "  LSR", "  LSR", "  STA $0780,x", "  PLA", "  ASL", "  ASL", "  ASL", "  ASL",
         "  STA $0781,x", "  LDA #15", "  STA $0782,x", "  TYA", "  CLC", "  ADC $03",
         # frame data at ANIM_DATA + index * 16
         "  PHA", "  ASL", "  ASL", "  ASL", "  ASL", "  STA $00", "  PLA", "  LSR", "  LSR", "  LSR", "  LSR",
         "  CLC", f"  ADC #${ANIM_DATA >> 8:02X}", "  STA $01", "  LDY #0", ".copy:",
         "  LDA ($00),y", "  STA $0783,x", "  INX", "  INY", "  CPY #16", "  BNE .copy", "  INX", "  INX", "  INX",
         "  INC $02", "  JMP .tile", ".end:", "  CPX #0", "  BEQ .rts", "  LDA #$FF", "  STA $0780,x", "  STA $19",
         ".rts:", "  RTS", "Desert_AnimTiles:"]
    PB.db(L, [i for i, _ in anim])
    L.append("Desert_PhaseN:"); PB.db(L, [ph * n for ph in range(4)])
    L += ["  warnpc $%04X" % ANIM_DATA, "org $%04X" % ANIM_DATA, "Desert_AnimData:"]
    for ph in range(4):
        for _, fr in anim:
            px = np.frombuffer(fr[ph], np.uint8).reshape(8, 8)
            PB.db(L, list(PB.chr_bytes([px.tobytes()])))
    L.append("Desert_AnimEnd:")
    L.append("  warnpc $A000")
    assert ANIM_DATA + n * 4 * 16 <= 0xA000
    return L

def emit():
    import plains_build as PB
    rom = G.vanilla(); bk = G.bank(rom, STAGE_BANK); rd = lambda a: bk[a & 0x1FFF]
    screens, pals = screens_for_rom()
    # tile 0 is solid black ink: MM4 clears the opened boss door to tile 0 (vanilla's tile 0
    # drew its black background); the sky gets its own all-transparent tile
    pats, mts, blocks, lays, which = G.tables(screens, tile0=np.ones((8, 8), np.uint8).tobytes())
    print(f"Mario desert: {len(pats)} tiles, {sum(1 for x in mts if any(x))} metatiles, {len(blocks)} blocks, {len(lays)} screens")
    assert len(pats) <= 256
    L = ["; generated by tools/mario_desert_reskin.py: Pharaoh Man's stage in SMB3's desert tiles",
         f"; bank ${STAGE_BANK:02X}: metatiles, blocks, screens, screen list, palettes;",
         f"; bank ${CHR_BANK:02X} ${CHR_SRC:02X}00: the background tiles", "", f"bank ${STAGE_BANK:02X}", "org $A000"]
    for q in range(5):
        PB.db(L, [x[q] for x in mts])
    L.append("org $A500"); PB.db(L, [v for b4 in blocks for v in b4] + [0] * (4 * (256 - len(blocks))))
    L.append("org $A900"); PB.db(L, [v for l in lays for v in l])
    L.append("org $B500"); PB.db(L, [which[i] for i in range(len(screens))])
    # all four room palette sets are the desert set, with no palette cycling (vanilla cycled
    # the night sky / torches: bytes 16-17 of each set)
    pb = []
    for p in pals: pb += [SKY] + list(p)
    L.append("org $B590"); PB.db(L, (pb + [0, 0, 0, 0]) * 4, 20)
    # MM4's palette-event controllers (map ids $D9/$DA at screens 5 and 10, $DD at 18; at
    # 0,0) would set vanilla's night/pyramid colours over the desert palettes (Mesen: green
    # pyramid walls from checkpoint 1): removed. Every enemy and pickup stays (until SMB3's).
    ens = []
    for i in range(128):
        e = tuple(rd(a + i) for a in (0xB100, 0xB180, 0xB200, 0xB280))
        if e[0] == 0xFF: break
        if e[3] not in PALETTE_EVENTS: ens.append(e)
    pad = lambda v: v + [0xFF] * (128 - len(v))
    L.append("org $B100")
    for k in range(4):
        PB.db(L, pad([e[k] for e in ens]))
    # first enemy per screen, 33 screens ($B321+ holds other data in this stage)
    L.append("org $B300"); PB.db(L, [sum(1 for e in ens if e[0] < sc) for sc in range(NSCREENS)])
    L += ["", "bank $28",
          "org $B94B", f"  db ${CHR_BANK:02X}, $10, ${CHR_SRC:02X}, $00",        # stage set
          "org $BACF", f"  db ${CHR_BANK:02X}, $08, ${CHR_SRC:02X}, $00",        # interior set:
          "org $BAD3", f"  db ${CHR_BANK:02X}, $08, ${CHR_SRC + 8:02X}, $08",    # both halves ours
          "org $BB8E", f"  db ${CHR_BANK:02X}, $08, ${CHR_SRC:02X}, $00"]        # pause restore
    L += anim_asm(pats)
    L += ["", f"bank ${CHR_BANK:02X}", f"org ${CHR_SRC:02X}00"]
    PB.db(L, list(PB.chr_bytes(pats) + bytes(16 * (256 - len(pats)))))
    open(OUT, "w").write("\n".join(L) + "\n")
    print("Mario desert:", OUT)

def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "emit":
        if not os.path.isdir(SMB3):
            print("Mario desert: SMB3_DIR absent; keeping", OUT); return
        return emit()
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
