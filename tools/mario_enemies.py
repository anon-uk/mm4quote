"""Extract authentic Super Mario Bros. 3 (SMB3) World 2 Desert Land enemy
sprites, palettes, CHR tiles, and Stage 3 spawn remaps into
hack/gen/mario_enemies_gfx.asm.

Sources (SMB3_DIR, a checkout of captainsouthbird/smb3):
  CHR/chr079.pcx  ($4F): Goomba (ObjP72), Koopa Troopa & Paratroopa wings (ObjP6C-6F)
  CHR/chr078.pcx  ($4E): Boomerang Bro (ObjP82) & Boomerang (Boomerang_Patterns)
  CHR/chr019.pcx  ($13): Dry Bones (ObjP3F)
  PRG/prg027.asm:        PalSet_Desert sprite palettes

Sprite layouts match the SMB3 disassembly verbatim:
  - Goomba:        GroundTroop_DrawMirrored (prg004.asm:5218-5348), ObjP72 ($D9,$DB,$DB,$D9)
  - Koopa/Para:    Troopa_Draw (prg004.asm:4268-4504) with head tip ($C1), body ($CB/$C3,$C5),
                   feet ($C7/$C9, $F9/$FB), 1px bob (Troopa_YOffByFrame), wings ($CD/$CF)
  - Boomerang Bro: EnemyBro_DrawAndHandleBump (prg004.asm:1125-1160), ObjP82 (4 frames)
  - Dry Bones:     DryBones_Draw (prg002.asm:4467-4555), ObjP3F (2 walk + 2x 24x16 crumble)
  - Boomerang:     PRG007_B798 (prg007.asm:4693-4729, 4891-4895), 16x16 4-frame spin

Layout in expansion bank $44 (keeps $B700-$B7FF free for Vampire Killer damage table):
  $8000-$85FF  up to 96 8x8 CHR tiles (88 usable SMB3 tiles + 8 reserved platform tiles $C0-$C7)
  $A600-$B1FF  SMB3 enemy 6502 AI (hack/mario_enemies.asm)
  $B200-$B6FF  MM4 sprite/offset/anim records (this file)
  $B700-$B7FF  reserved (Vampire Killer damage table, tools/vk_damage_post.py)
  $B800-$BFFF  MM4 sprite bank pointer tables

Without SMB3_DIR the committed hack/gen/mario_enemies_gfx.asm is kept unchanged.
"""
import argparse
import os
import re
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SMB3 = Path(os.environ.get("SMB3_DIR", "build/references/smb3"))
OUT = Path("hack/gen/mario_enemies_gfx.asm")
BANK = 0x44
CHR_BASE_TILE = 0xA0          # PPU $1A00-$1FFF -> sprite tile indices $A0-$FF
VANILLA = Path("build/vanilla.nes")

# Live Stage 3 sprite palettes ($0610-$061F):
#   SPR PAL 1 ($01): $0F, $0F, $30, $37 (white / warm cream — Koopa head & feet, Dry Bones)
#   SPR PAL 2 ($02): $0F, $0F, $30, $16 (SMB3 PalSet_Desert SPR_PAL1 — Red Koopa/Para, wings, Goomba, Boomerang)
#   SPR PAL 3 ($03): $0F, $0F, $30, $2A (SMB3 PalSet_Desert SPR_PAL2 — Green Para shell, Boomerang Bro)
SPR_PAL2 = (0x0F, 0x0F, 0x30, 0x16)
SPR_PAL3 = (0x0F, 0x0F, 0x30, 0x2A)
SPR_PAL1_PREVIEW = (0x0F, 0x0F, 0x30, 0x37)

# Approximate 2C02 RGB lookup for preview contact sheet only
NES_RGB = {
    0x0F: (0, 0, 0),
    0x16: (181, 49, 32),
    0x2A: (76, 220, 72),
    0x30: (255, 254, 255),
    0x37: (252, 228, 160),
}

# Map IDs in Stage 3 (bank $23) replaced with completely unused IDs ($21-$26):
#   $01 is NOT an enemy (it is Pharaoh Man's moving/falling platform, type $12) — KEPT!
#   $03 -> $22  Green Paratroopa (hop) (11x open desert dunes)
#   $13 -> $23  Red Paratroopa (fly)   (4x open desert sky)
#   $00 -> $26  Dry Bones              (5x pyramid entrance)
#   $5C -> $25  Boomerang Bro          (8x pyramid ranged)
#   $67 -> alternates $21 Goomba (4x) and $24 Red Koopa Troopa (4x) (8x pyramid patrols)
REMAP = {
    0x03: 0x22,
    0x13: 0x23,
    0x5C: 0x25,
    0x00: 0x26,
}

PLATFORM_SLOT_START = 0xC0 - CHR_BASE_TILE   # index 32 (PPU $1C00-$1C7F)
PLATFORM_TILE_COUNT = 8                       # tiles $C0-$C7 (128 bytes from vanilla bank $06:$A000)


def load_chr_pcx(bank_num):
    im = Image.open(SMB3 / "CHR" / f"chr{bank_num:03d}.pcx")
    px = np.array(im) & 3
    h, w = px.shape
    tiles = []
    for ty in range(h // 8):
        for tx in range(w // 8):
            tiles.append(px[ty * 8:(ty + 1) * 8, tx * 8:(tx + 1) * 8])
    return tiles


def tile_to_nes(tile):
    out = []
    for y in range(8):
        p0 = 0
        for x in range(8):
            v = int(tile[y, x]) & 3
            p0 = (p0 << 1) | (v & 1)
        out.append(p0)
    for y in range(8):
        p1 = 0
        for x in range(8):
            v = int(tile[y, x]) & 3
            p1 = (p1 << 1) | ((v >> 1) & 1)
        out.append(p1)
    return bytes(out)


def parse_desert_palettes():
    src = (SMB3 / "PRG" / "prg027.asm").read_text()
    block = src.split("PalSet_Desert:")[1].split("\n\n")[1]
    vals = [int(x, 16) for x in re.findall(r"\$([0-9A-Fa-f]{2})", block)]
    assert 0x16 in vals and 0x2A in vals and 0x30 in vals, f"Unexpected PalSet_Desert: {vals}"
    return SPR_PAL2, SPR_PAL3


class TilePool:
    def __init__(self, platform_bytes=None):
        self.tiles = [bytes(16)] * 96   # full 96-tile ($A0-$FF) bank buffer
        self.arrays = [np.zeros((8, 8), dtype=np.uint8)] * 96
        self.index = {}                 # bytes -> tile_id ($A0+)
        self.reserved = set(range(PLATFORM_SLOT_START, PLATFORM_SLOT_START + PLATFORM_TILE_COUNT))
        self.next_slot = 0
        self.used_count = 0
        if platform_bytes:
            assert len(platform_bytes) == PLATFORM_TILE_COUNT * 16
            for i in range(PLATFORM_TILE_COUNT):
                self.tiles[PLATFORM_SLOT_START + i] = platform_bytes[i * 16:(i + 1) * 16]

    def add(self, tile_arr):
        raw = tile_to_nes(tile_arr)
        if raw in self.index:
            return self.index[raw]
        while self.next_slot in self.reserved:
            self.next_slot += 1
        assert self.next_slot < 96, "Exceeded 96-tile budget (88 usable with reserved $C0-$C7)"
        slot = self.next_slot
        self.next_slot += 1
        self.used_count += 1
        self.tiles[slot] = raw
        self.arrays[slot] = tile_arr
        tid = CHR_BASE_TILE + slot
        self.index[raw] = tid
        return tid


def add_8x16_col(pool, bank_tiles, base_id, odd_id, pal_attr, dx, dy, skip_empty=True):
    """Emit MM4 8x8 pieces matching one SMB3 8x16 sprite column.

    odd_id selects the even/odd tile pair (even = top 8x8, even+1 = bottom 8x8).
    When SPR_VFLIP ($80) is set, the top and bottom 8x8 tiles swap Y positions
    to match NES 8x16 hardware V-flip identically. Empty 8x8 halves are skipped.
    """
    even = odd_id & 0xFE
    top_arr = bank_tiles[even - base_id]
    bot_arr = bank_tiles[even + 1 - base_id]
    vflip = bool(pal_attr & 0x80)
    top_dy = dy + 8 if vflip else dy
    bot_dy = dy if vflip else dy + 8
    pieces = []
    if not skip_empty or top_arr.any():
        pieces.append((top_dy, pool.add(top_arr), pal_attr, dx))
    if not skip_empty or bot_arr.any():
        pieces.append((bot_dy, pool.add(bot_arr), pal_attr, dx))
    return pieces


def render_preview(out_dir, pool, named_frames, pal2, pal3):
    """Render a 4x-scaled contact sheet of all metasprite frames using Stage 3 palettes."""
    pals = {
        1: [NES_RGB[c] for c in SPR_PAL1_PREVIEW],
        2: [NES_RGB[c] for c in pal2],
        3: [NES_RGB[c] for c in pal3],
    }
    scale = 4
    cell_w, cell_h = 44, 52
    cols = 6
    rows = (len(named_frames) + cols - 1) // cols
    bg = (40, 40, 56)
    im = Image.new("RGB", (cols * cell_w * scale, rows * cell_h * scale), bg)
    draw = ImageDraw.Draw(im)

    for idx, (label, pcs) in enumerate(named_frames):
        cx = (idx % cols) * cell_w + cell_w // 2
        cy = (idx // cols) * cell_h + 30
        # Draw subtle origin crosshair & ground line (+16 for tall, +8 for small)
        draw.line([(cx - 16) * scale, (cy + 16) * scale, (cx + 16) * scale, (cy + 16) * scale], fill=(70, 90, 70))
        draw.line([(cx - 16) * scale, (cy + 8) * scale, (cx + 16) * scale, (cy + 8) * scale], fill=(60, 60, 80))
        draw.text(((idx % cols) * cell_w * scale + 4, (idx // cols) * cell_h * scale + 2), label, fill=(230, 230, 230))
        for dy, tid, attr, dx in pcs:
            arr = pool.arrays[tid - CHR_BASE_TILE]
            pal = pals[attr & 3]
            hflip = bool(attr & 0x40)
            vflip = bool(attr & 0x80)
            for py in range(8):
                sy = 7 - py if vflip else py
                for px in range(8):
                    sx = 7 - px if hflip else px
                    cidx = int(arr[sy, sx]) & 3
                    if cidx == 0:
                        continue
                    x0 = (cx + dx + px) * scale
                    y0 = (cy + dy + py) * scale
                    draw.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill=pal[cidx])

    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "smb3_enemies_decomp_preview.png"
    im.save(path)
    print(f"Saved preview contact sheet: {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", type=Path, default=None, help="Directory to write 4x preview contact sheet")
    args = ap.parse_args()

    if not (SMB3 / "CHR" / "chr079.pcx").exists():
        print(f"Mario enemies: SMB3_DIR absent ({SMB3}); keeping committed {OUT}")
        return

    pal2, pal3 = parse_desert_palettes()
    t4f = load_chr_pcx(0x4F)   # $C0-$FF: Goomba, Koopa, Paratroopa wings
    t4e = load_chr_pcx(0x4E)   # $80-$BF: Boomerang Bro, Boomerang
    t13 = load_chr_pcx(0x13)   # $C0-$FF: Dry Bones

    vrom = VANILLA.read_bytes()[16:]
    platform_bytes = vrom[0x06 * 0x2000:0x06 * 0x2000 + PLATFORM_TILE_COUNT * 16]
    pool = TilePool(platform_bytes=platform_bytes)

    PAL_CREAM = 0x01   # $0F, $30, $37 — Koopa head/feet, Dry Bones
    PAL_RED = 0x02     # $0F, $30, $16 — Goomba, Red Koopa/Para, wings, Boomerang
    PAL_GRN = 0x03     # $0F, $30, $2A — Green Para shell, Boomerang Bro

    frames = []
    named_frames = []

    def add_frame(label, pieces):
        frames.append(pieces)
        named_frames.append((label, pieces))
        return len(frames) - 1   # 0-based sprite table index (referenced by anims 1+)

    # Dummy frame 0 (never used; MM4 sprite IDs are 1-based)
    frames.append([(0, CHR_BASE_TILE, 0, 0)])

    # 1. Goomba — ObjP72 = ($D9, $DB, $DB, $D9), GroundTroop_DrawMirrored (prg004.asm:5218)
    #    16x16 alternating waddle; MM4 floor probe Y=$0E is at +8, so dy=-8 seats feet at +8.
    goomba_f0 = add_frame("goomba_0", (
        add_8x16_col(pool, t4f, 0xC0, 0xD9, PAL_RED,        -8, -8) +
        add_8x16_col(pool, t4f, 0xC0, 0xDB, PAL_RED | 0x40,  0, -8)
    ))
    goomba_f1 = add_frame("goomba_1", (
        add_8x16_col(pool, t4f, 0xC0, 0xDB, PAL_RED,        -8, -8) +
        add_8x16_col(pool, t4f, 0xC0, 0xD9, PAL_RED | 0x40,  0, -8)
    ))

    # 2. Koopa / Paratroopa — Troopa_Draw (prg004.asm:4268-4504)
    #    Troopa_YOffByFrame = $06, $05 (frame 1 sits 1px lower).
    #    Foot tiles $C6/$C8/$F8/$FA fill rows 0..4/0..5, so body_y = -6 + y_bob
    #    seats the feet flush on y=+16 (MM4 tall floor probe Y=$0A).
    def make_koopa_frame(label, body_frame, shell_pal, wing_id=None):
        y_bob = 0 if body_frame == 0 else 1
        body_y = -6 + y_bob
        body_front = 0xCB if body_frame == 0 else 0xC3
        foot_l, foot_r = (0xC7, 0xC9) if body_frame == 0 else (0xF9, 0xFB)
        pcs = []
        # Wing behind shell on rear column (Troopa_Draw line 4433: ORA #SPR_PAL1 -> PAL_RED)
        if wing_id is not None:
            pcs += add_8x16_col(pool, t4f, 0xC0, wing_id, PAL_RED, 0, body_y - 8)
        # Head tip ($C1, bottom 8x8 only -> lands at body_y - 8)
        pcs += add_8x16_col(pool, t4f, 0xC0, 0xC1, PAL_CREAM, -8, body_y - 16)
        # Lower head / front body ($CB / $C3, PAL_CREAM per Troopa_Draw line 4387)
        pcs += add_8x16_col(pool, t4f, 0xC0, body_front, PAL_CREAM, -8, body_y)
        # Shell rear column ($C5)
        pcs += add_8x16_col(pool, t4f, 0xC0, 0xC5, shell_pal, 0, body_y)
        # Feet (top 8x8 only -> lands at body_y + 16 = +8..+15, bottom at +16)
        pcs += add_8x16_col(pool, t4f, 0xC0, foot_l, PAL_CREAM, -8, body_y + 16)
        pcs += add_8x16_col(pool, t4f, 0xC0, foot_r, PAL_CREAM,  0, body_y + 16)
        return add_frame(label, pcs)

    rkoopa_0 = make_koopa_frame("rkoopa_0", 0, PAL_RED)
    rkoopa_1 = make_koopa_frame("rkoopa_1", 1, PAL_RED)

    gpara_00 = make_koopa_frame("gpara_0u", 0, PAL_GRN, 0xCD)
    gpara_01 = make_koopa_frame("gpara_0d", 0, PAL_GRN, 0xCF)
    gpara_10 = make_koopa_frame("gpara_1u", 1, PAL_GRN, 0xCD)
    gpara_11 = make_koopa_frame("gpara_1d", 1, PAL_GRN, 0xCF)

    rpara_00 = make_koopa_frame("rpara_0u", 0, PAL_RED, 0xCD)
    rpara_01 = make_koopa_frame("rpara_0d", 0, PAL_RED, 0xCF)
    rpara_10 = make_koopa_frame("rpara_1u", 1, PAL_RED, 0xCD)
    rpara_11 = make_koopa_frame("rpara_1d", 1, PAL_RED, 0xCF)

    # 3. Boomerang Bro — ObjP82, EnemyBro_DrawAndHandleBump (prg004.asm:1125-1160)
    #    16x24 visible (bottom 8x8 of $A5/$A7/$B5/$B7 are empty and skipped).
    #    top dy=-8, bot dy=+8 -> feet land at +16.
    def make_bro_frame(label, top_l, top_r, bot_l, bot_r):
        pcs = (
            add_8x16_col(pool, t4e, 0x80, top_l, PAL_GRN, -8, -8) +
            add_8x16_col(pool, t4e, 0x80, top_r, PAL_GRN,  0, -8) +
            add_8x16_col(pool, t4e, 0x80, bot_l, PAL_GRN, -8,  8) +
            add_8x16_col(pool, t4e, 0x80, bot_r, PAL_GRN,  0,  8)
        )
        return add_frame(label, pcs)

    bro_w0 = make_bro_frame("bro_w0", 0xB1, 0xB3, 0xB5, 0xB7)
    bro_w1 = make_bro_frame("bro_w1", 0xB1, 0xB3, 0xA5, 0xA7)
    bro_t0 = make_bro_frame("bro_t0", 0xBD, 0xBF, 0xB5, 0xB7)
    bro_t1 = make_bro_frame("bro_t1", 0xBD, 0xBF, 0xA5, 0xA7)

    # 4. Dry Bones — ObjP3F, DryBones_Draw (prg002.asm:4467-4555)
    #    Walk 0/1: 16x32 (top dy=-16, bot dy=0 -> feet at +16).
    #    Crumble 0/1: 24x16 (dy=0 -> bone pile rests on floor at +16).
    dry_w0 = add_frame("dry_w0", (
        add_8x16_col(pool, t13, 0xC0, 0xC1, PAL_CREAM, -8, -16) +
        add_8x16_col(pool, t13, 0xC0, 0xC3, PAL_CREAM,  0, -16) +
        add_8x16_col(pool, t13, 0xC0, 0xC5, PAL_CREAM, -8,   0) +
        add_8x16_col(pool, t13, 0xC0, 0xC7, PAL_CREAM,  0,   0)
    ))
    dry_w1 = add_frame("dry_w1", (
        add_8x16_col(pool, t13, 0xC0, 0xC9, PAL_CREAM, -8, -16) +
        add_8x16_col(pool, t13, 0xC0, 0xCB, PAL_CREAM,  0, -16) +
        add_8x16_col(pool, t13, 0xC0, 0xCD, PAL_CREAM, -8,   0) +
        add_8x16_col(pool, t13, 0xC0, 0xCF, PAL_CREAM,  0,   0)
    ))
    dry_c0 = add_frame("dry_c0", (
        add_8x16_col(pool, t13, 0xC0, 0xD1, PAL_CREAM, -12, 0) +
        add_8x16_col(pool, t13, 0xC0, 0xD3, PAL_CREAM,  -4, 0) +
        add_8x16_col(pool, t13, 0xC0, 0xD5, PAL_CREAM,   4, 0)
    ))
    dry_c1 = add_frame("dry_c1", (
        add_8x16_col(pool, t13, 0xC0, 0xF9, PAL_CREAM, -12, 0) +
        add_8x16_col(pool, t13, 0xC0, 0xDD, PAL_CREAM,  -4, 0) +
        add_8x16_col(pool, t13, 0xC0, 0xDF, PAL_CREAM,   4, 0)
    ))

    # 5. Boomerang — PRG007_B798 + Boomerang_Patterns/Attributes (prg007.asm:4693-4729, 4891-4895)
    #    16x16 spinning projectile; SPR_PAL1 (PAL_RED) per line 4705.
    boom_0 = add_frame("boom_0", (
        add_8x16_col(pool, t4e, 0x80, 0x8B, PAL_RED | 0xC0, -8, -8) +
        add_8x16_col(pool, t4e, 0x80, 0x89, PAL_RED | 0xC0,  0, -8)
    ))
    boom_1 = add_frame("boom_1", (
        add_8x16_col(pool, t4e, 0x80, 0x8F, PAL_RED | 0xC0, -8, -8) +
        add_8x16_col(pool, t4e, 0x80, 0x8D, PAL_RED | 0xC0,  0, -8)
    ))
    boom_2 = add_frame("boom_2", (
        add_8x16_col(pool, t4e, 0x80, 0x89, PAL_RED, -8, -8) +
        add_8x16_col(pool, t4e, 0x80, 0x8B, PAL_RED,  0, -8)
    ))
    boom_3 = add_frame("boom_3", (
        add_8x16_col(pool, t4e, 0x80, 0x8D, PAL_RED, -8, -8) +
        add_8x16_col(pool, t4e, 0x80, 0x8F, PAL_RED,  0, -8)
    ))

    if args.preview:
        render_preview(args.preview, pool, named_frames, pal2, pal3)

    # Build animations (1-based IDs! MM4 format: [count-1, dur, frame_id_0, ...])
    # Species 0..5 are consecutive $01..$06 so MarioEn_Init computes species = anim - 1.
    anims = [
        ("ME_A_GOOMBA",   7, [goomba_f0, goomba_f1]),
        ("ME_A_GPARA",    3, [gpara_00, gpara_01, gpara_10, gpara_11]),
        ("ME_A_RPARA",    3, [rpara_00, rpara_01, rpara_10, rpara_11]),
        ("ME_A_RKOOPA",   7, [rkoopa_0, rkoopa_1]),
        ("ME_A_BRO",      7, [bro_w0, bro_w1]),
        ("ME_A_DRY",      7, [dry_w0, dry_w1]),
        ("ME_A_BRO_TH",   7, [bro_t0, bro_t1]),
        ("ME_A_DRY_C0",   7, [dry_c0]),
        ("ME_A_DRY_C1",   7, [dry_c1]),
        ("ME_A_BOOM",     3, [boom_0, boom_1, boom_2, boom_3]),
        ("ME_A_BRO_STOP", 7, [bro_w0]),
    ]

    # Pack exact MM4 sprite bank format (matching tools/mario2chr.py):
    #   offs[0] = (dy, dx) facing left, offs[1] = (dy, -dx - 8) facing right
    #   sprite  = [count - 1, oset, tile0, attr0, tile1, attr1, ...]
    #   anim    = [count - 1, dur, sid0, sid1, ...]
    DATA_BASE = 0xB200
    data = bytearray()
    ptr_entries = []  # (lo_tbl_addr, hi_tbl_addr, target_addr)

    def put_rec(lo_tbl, hi_tbl, idx, raw):
        addr = DATA_BASE + len(data)
        data.extend(raw)
        ptr_entries.append((lo_tbl + idx, hi_tbl + idx, addr))

    oset = 0
    for sid, pcs in enumerate(frames[1:], 1):
        offs_l = bytearray()
        offs_r = bytearray()
        conv = bytearray()
        for dy, tid, attr, dx in pcs:
            conv.extend((tid, attr))
            offs_l.extend((dy & 0xFF, dx & 0xFF))
            offs_r.extend((dy & 0xFF, (-dx - 8) & 0xFF))
        put_rec(0xBC00, 0xBD00, oset, offs_l)
        put_rec(0xBC00, 0xBD00, oset + 1, offs_r)
        put_rec(0xB800, 0xBA00, sid, bytes((len(pcs) - 1, oset)) + bytes(conv))
        oset += 2

    for aid, (name, dur, fids) in enumerate(anims, 1):
        put_rec(0xBE00, 0xBF00, aid, bytes((len(fids) - 1, dur)) + bytes(fids))

    assert DATA_BASE + len(data) <= 0xB700, f"Sprite metadata overflows $B700: ${DATA_BASE + len(data):04X}"

    # Read Stage 3 spawn ID list from hack/gen/mario_desert.asm
    md_text = Path("hack/gen/mario_desert.asm").read_text()
    md_b100 = md_text.split("org $B100")[1].split("org $B300")[0]
    md_bytes = [int(x, 16) for x in re.findall(r"\$([0-9A-Fa-f]{2})", md_b100)]
    assert len(md_bytes) == 512, f"Unexpected mario_desert $B100 block size: {len(md_bytes)}"
    scrs = md_bytes[0:128]
    orig_ids = md_bytes[384:512]
    end_idx = scrs.index(0xFF) if 0xFF in scrs else 128
    new_ids = list(orig_ids)
    patrol_n = 0
    for i in range(end_idx):
        b = orig_ids[i]
        if b == 0x67:
            new_ids[i] = 0x21 if (patrol_n % 2 == 0) else 0x24
            patrol_n += 1
        elif b in REMAP:
            new_ids[i] = REMAP[b]

    lines = [
        "; Generated by tools/mario_enemies.py from SMB3_DIR (do not edit manually).",
        f"; Authentic SMB3 World 2 Desert Land enemies: {pool.used_count}/88 SMB3 tiles + {PLATFORM_TILE_COUNT} platform tiles, {len(frames) - 1} frames, {len(anims)} anims, {len(data)} meta bytes.",
        f"define MARIO_EN_BANK ${BANK:02X}",
        "",
    ]
    for i, (name, _, _) in enumerate(anims, 1):
        lines.append(f"define {name} ${i:02X}")

    # 1. CHR tiles at bank $44:$8000 (loaded to PPU $1A00-$1FFF)
    lines.extend(["", f"bank ${BANK:02X}", "org $8000", "MarioEn_CHR:"])
    for t in pool.tiles:
        lines.append("  db " + ",".join(f"${b:02X}" for b in t))
    lines.append("  warnpc $8601")

    # 2. MM4 sprite/offset/anim records at bank $44:$B200 (warnpc $B700!)
    lines.extend(["", f"org ${DATA_BASE:04X}", "MarioEn_Meta:"])
    for i in range(0, len(data), 16):
        lines.append("  db " + ",".join(f"${b:02X}" for b in data[i:i + 16]))
    lines.append("  warnpc $B700")

    # 3. MM4 sprite bank pointer tables ($B800/$BA00/$BC00/$BD00/$BE00/$BF00) — numeric bytes only
    lines.append("")
    for lo_addr, hi_addr, target in ptr_entries:
        lines.append(f"org ${lo_addr:04X}")
        lines.append(f"  db ${target & 0xFF:02X}")
        lines.append(f"org ${hi_addr:04X}")
        lines.append(f"  db ${(target >> 8) & 0xFF:02X}")

    # 4. Bank $28 Stage 3 graphics sets: load bank $44:$8000 (6 pages -> $1A00-$1FFF)
    #    and apply authentic SMB3 Desert sprite palettes 2/3.
    lines.extend([
        "",
        "bank $28",
        "org $B943                       ; Stage 3 outdoor sprite palettes 2/3 (SMB3 PalSet_Desert)",
        "  db " + ",".join(f"${b:02X}" for b in pal2 + pal3),
        "org $B957                       ; Stage 3 outdoor sprite tiles $1A00-$1FFF",
        f"  db ${BANK:02X}, $06, $80, $1A",
        "  db $FF",
        "org $BAC7                       ; Stage 3 interior sprite palettes 2/3 (SMB3 PalSet_Desert)",
        "  db " + ",".join(f"${b:02X}" for b in pal2 + pal3),
        "org $BADF                       ; Stage 3 interior sprite tiles $1A00-$1FFF",
        f"  db ${BANK:02X}, $06, $80, $1A",
        "  db $FF",
    ])

    # 5. Bank $23 Stage 3 spawn ID list ($B280) and room CHR overlays ($B560-$B569):
    #    remap the 5 vanilla enemy IDs to $21-$26 (preserving map $01 moving platforms),
    #    and clear non-boss overlays ($0F/$3D/$04) while keeping Fire Mario's $2C at $B569.
    lines.extend(["", "bank $23", "org $B280"])
    for i in range(0, 128, 16):
        lines.append("  db " + ",".join(f"${b:02X}" for b in new_ids[i:i + 16]))
    lines.extend([
        "org $B560",
        "  db $00,$00,$00,$00,$00,$00,$00,$00,$00,$2C",
        "",
        "bank $3E",
        "org $C8C5                       ; Stage 3 cp1 vanilla mid-stage sprite set ($44) -> $00",
        "  db $00",
    ])

    OUT.write_text("\n".join(lines) + "\n")
    remapped = sum(1 for a, b in zip(orig_ids, new_ids) if a != b)
    print(f"Mario enemies GFX emitted: {pool.used_count}/88 SMB3 tiles (+{PLATFORM_TILE_COUNT} platform), {len(frames) - 1} frames, {len(anims)} anims, {len(data)} meta bytes (end ${DATA_BASE + len(data):04X}), {remapped} spawns remapped")


if __name__ == "__main__":
    main()
