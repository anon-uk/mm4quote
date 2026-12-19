"""Castlevania III: Mad Forest enemy & Trevor Belmont sprite extractor.

Extracts actual 8x16 sprite tiles verbatim from CV3's CHR_ROM.chr:
  - Stage enemies (bank $48 @ $A000, src_hi=$80 -> PPU $1A00-$1FFF, tiles $A0-$FF):
      Zombie (bank $08), Crow/Raven (bank $08), Spider (bank $0C),
      Mad Forest Owl (bank $0C), Skeleton + Bone (bank $13).
  - Trevor Belmont + Whip + Sub-weapons (bank $48 @ $B000, src_hi=$90 -> PPU $1A00-$1FFF):
      Trevor stand/walk/jump/whip/throw (bank $00), Vampire Killer whip chain/star (bank $01),
      Cross/Boomerang, Axe, Holy Water bottle (bank $01), Holy Water flame (bank $08).

Emits hack/gen/madforest_gfx.asm:
  - bank $48: enemy CHR ($A000) and Trevor/weapon CHR ($B000)
  - bank $47: MM4 sprite bank ($A000-$BFFF) with frames, offset sets, and animations
  - bank $28: stage 6 enemy CHR/palettes ($B9A6) and intro CHR ($BB70)
  - bank $29: stage 6 arena overlay $2A ($BB89) -> Trevor CHR & palettes
  - defines for all animation IDs and palettes

    python3 -I tools/madforest_gfx.py [preview OUT.png]
Without CV3_DIR, keeps committed hack/gen/madforest_gfx.asm.
"""
import os, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))

CV3_DIR = Path(os.environ.get("CV3_DIR", "build/references/NES-Games-Disassembly/Castlevania 3"))
OUT_ASM = Path("hack/gen/madforest_gfx.asm")

CHR_BANK = 0x48
SPR_BANK = 0x47
TILE0 = 0xA0
TILE_LIMIT = 96

# Exact CV3 palettes from bank_80.asm:
# Stage enemies: Pal 2 = Zombie/Bone/Skeleton ($0F,$0B,$2A,$30), Pal 3 = Owl/Crow/Spider ($0F,$13,$17,$30)
ENEMY_PAL2 = [0x0F, 0x0B, 0x2A, 0x30]
ENEMY_PAL3 = [0x0F, 0x13, 0x17, 0x30]
# Trevor arena: Pal 2 = Trevor (_off003_8982_0A pal 0: $0F,$08,$26,$37), Pal 3 = sub-weapons (pal 1)
TREVOR_PAL2 = [0x0F, 0x08, 0x26, 0x37]
TREVOR_PAL3 = [0x0F, 0x0F, 0x22, 0x34]   # CV3 sprite palette 1 (axe, cross, holy water)

# Animation IDs (in bank $47; never use 0 because MM4 Obj_Draw skips anim 0):
# Stage enemies:
ANIM_ZOMBIE_WALK  = 0x01
ANIM_CROW_PERCH   = 0x02
ANIM_CROW_FLY     = 0x03
ANIM_SPIDER       = 0x04
ANIM_OWL_PERCH    = 0x05
ANIM_OWL_SWOOP    = 0x06
ANIM_SKEL_WALK    = 0x07
ANIM_SKEL_THROW   = 0x08
ANIM_BONE         = 0x09

# Trevor Belmont & sub-weapons (in bank $47, using arena tileset $B000):
ANIM_TREVOR_STAND = 0x10
ANIM_TREVOR_WALK  = 0x11
ANIM_TREVOR_JUMP  = 0x12
ANIM_TREVOR_WIND  = 0x13  # whip / sub-weapon windup
ANIM_TREVOR_WHIP  = 0x14  # whip extended strike
ANIM_TREVOR_THROW = 0x15  # sub-weapon follow-through
ANIM_TREVOR_WHIP_TIP = 0x16  # extended Morning Star chain whip hitbox sprite
ANIM_AXE          = 0x17
ANIM_CROSS        = 0x18
ANIM_HOLYWATER    = 0x19
ANIM_FLAME        = 0x1A
ANIM_TREVOR_INTRO = 0x4A  # arena entrance ($44 + 6) & stage-select intro


def decode_bank(chr_rom: bytes, bank: int) -> np.ndarray:
    """Decode a 1 KB CV3 CHR bank into (64, 8, 8) uint8 pixel arrays."""
    raw = chr_rom[bank * 1024 : (bank + 1) * 1024]
    tiles = np.zeros((64, 8, 8), np.uint8)
    for t in range(64):
        p0 = raw[t * 16 : t * 16 + 8]
        p1 = raw[t * 16 + 8 : t * 16 + 16]
        for y in range(8):
            for x in range(8):
                b = 7 - x
                tiles[t, y, x] = ((p0[y] >> b) & 1) | (((p1[y] >> b) & 1) << 1)
    return tiles


def pair_8x16(banks: dict, bank: int, pair: int, pal: int, dy: int, dx: int, hflip: bool = False):
    """Return 2 (px, pal, dy, dx) 8x8 entries for a CV3 8x16 sprite pair."""
    t_top = banks[bank][pair * 2]
    t_bot = banks[bank][pair * 2 + 1]
    if hflip:
        t_top = np.fliplr(t_top)
        t_bot = np.fliplr(t_bot)
    return [(t_top, pal, dy, dx), (t_bot, pal, dy + 8, dx)]


def build_enemy_frames(banks: dict):
    """Build exact CV3 Mad Forest enemy metasprites (facing left, feet at dy=+16)."""
    fr = {}
    # 1. Zombie (bank $08, pal 2): 16x32 (feet at +16, head at -16)
    fr["z0"] = (pair_8x16(banks, 0x08, 0, 2, -16, -8) + pair_8x16(banks, 0x08, 1, 2, -16, 0) +
                pair_8x16(banks, 0x08, 2, 2,   0, -8) + pair_8x16(banks, 0x08, 3, 2,   0, 0))
    fr["z1"] = (pair_8x16(banks, 0x08, 0, 2, -16, -8) + pair_8x16(banks, 0x08, 1, 2, -16, 0) +
                pair_8x16(banks, 0x08, 4, 2,   0, -8) + pair_8x16(banks, 0x08, 5, 2,   0, 0))
    # 2. Crow/Raven (bank $08, pal 3): 16x16
    fr["c_perch"] = pair_8x16(banks, 0x08, 11, 3, -8, -8) + pair_8x16(banks, 0x08, 12, 3, -8, 0)
    fr["c_fly0"]  = pair_8x16(banks, 0x08, 13, 3, -8, -8) + pair_8x16(banks, 0x08, 14, 3, -8, 0)
    fr["c_fly1"]  = pair_8x16(banks, 0x08, 18, 3, -8, -8) + pair_8x16(banks, 0x08, 19, 3, -8, 0)
    # 3. Spider (bank $0C, pal 3): 16x16 (pair 4/5 mirrored + silk thread above)
    fr["sp0"] = (pair_8x16(banks, 0x0C, 4, 3, -8, -8) + pair_8x16(banks, 0x0C, 4, 3, -8, 0, hflip=True) +
                 pair_8x16(banks, 0x0C, 6, 3, -24, -4))
    fr["sp1"] = (pair_8x16(banks, 0x0C, 5, 3, -8, -8) + pair_8x16(banks, 0x0C, 5, 3, -8, 0, hflip=True) +
                 pair_8x16(banks, 0x0C, 6, 3, -24, -4))
    # 4. Mad Forest Owl (bank $0C, pal 3): 16x16 perched, 24x16 swooping (symmetric wings)
    fr["o_perch"] = pair_8x16(banks, 0x0C, 8, 3, -8, -8) + pair_8x16(banks, 0x0C, 9, 3, -8, 0)
    fr["o_sw0"]   = (pair_8x16(banks, 0x0C, 11, 3, -8, -12) + pair_8x16(banks, 0x0C, 13, 3, -8, -4) +
                     pair_8x16(banks, 0x0C, 11, 3, -8, 4, hflip=True))
    fr["o_sw1"]   = (pair_8x16(banks, 0x0C, 18, 3, -8, -12) + pair_8x16(banks, 0x0C, 16, 3, -8, -4) +
                     pair_8x16(banks, 0x0C, 18, 3, -8, 4, hflip=True))
    # 5. Skeleton (bank $13, pal 2): 16x32 (feet at +16) + Spinning Bone (bank $13, pal 2)
    fr["sk0"] = (pair_8x16(banks, 0x13, 0, 2, -16, -8) + pair_8x16(banks, 0x13, 1, 2, -16, 0) +
                 pair_8x16(banks, 0x13, 2, 2,   0, -8) + pair_8x16(banks, 0x13, 3, 2,   0, 0))
    fr["sk1"] = (pair_8x16(banks, 0x13, 0, 2, -16, -8) + pair_8x16(banks, 0x13, 1, 2, -16, 0) +
                 pair_8x16(banks, 0x13, 4, 2,   0, -8) + pair_8x16(banks, 0x13, 5, 2,   0, 0))
    fr["sk_th"] = (pair_8x16(banks, 0x13, 10, 2, -16, -8) + pair_8x16(banks, 0x13, 11, 2, -16, 0) +
                   pair_8x16(banks, 0x13, 2,  2,   0, -8) + pair_8x16(banks, 0x13, 3,  2,   0, 0))
    fr["bn0"] = pair_8x16(banks, 0x13, 28, 2, -8, -4)
    fr["bn1"] = pair_8x16(banks, 0x13, 30, 2, -8, -4)
    fr["bn2"] = pair_8x16(banks, 0x13, 28, 2, -8, -4, hflip=True)

    anims = {
        ANIM_ZOMBIE_WALK: (10, ["z0", "z1"]),
        ANIM_CROW_PERCH:  (16, ["c_perch"]),
        ANIM_CROW_FLY:    (6,  ["c_fly0", "c_fly1"]),
        ANIM_SPIDER:      (8,  ["sp0", "sp1"]),
        ANIM_OWL_PERCH:   (16, ["o_perch"]),
        ANIM_OWL_SWOOP:   (6,  ["o_sw0", "o_sw1"]),
        ANIM_SKEL_WALK:   (10, ["sk0", "sk1"]),
        ANIM_SKEL_THROW:  (12, ["sk_th"]),
        ANIM_BONE:        (4,  ["bn0", "bn1", "bn2"]),
    }
    return fr, anims


# --- Trevor from CV3's own metasprites (Claude, 2026-12-19; replaces hand-guessed tile pairs).
# bank_9A sprite set 00 (_off039_825C_00): [count, then per sprite: Y byte = (dy << 1) | 1 if the
# attribute is the previous one's, tile (8x16: bit 0 = pattern table), attribute (unless reused),
# X], drawn as is facing left (sub_8079). Sprite CHR for Trevor ($5120-$5127): $00, $01, -, -,
# $40 (holy-water flames' table $1000).
CV3_SPR_BANKS = {0: 0x00, 1: 0x01, 4: 0x40}
# CV3 palette -> MM4 sprite palette: enemies get 2 and 3 only. 0 (Trevor, whip) -> 2; 1 (axe,
# cross, holy water: $0F,$0F,$22,$34) -> 3; 3 (flames: $0F,$0F,$16,$25) -> 2 (no third
# palette: Trevor's $26/$37 stand in for the flames' $16/$25).
CV3_PAL = {0: 2, 1: 3, 2: 3, 3: 2}


def cv3_set00():
    import re
    sys.path.insert(0, os.path.dirname(__file__))
    from cv3_forest import label_bytes
    txt = (CV3_DIR / "bank_9A.asm").read_text()
    m = re.search(r"^_off039_825C_00:", txt, re.M)
    labels = []
    for line in txt[m.end():].splitlines():
        s_ = line.split(";")[0].strip()
        w = re.search(r"\.word\s+(\w+)", s_)
        if w: labels.append(w.group(1))
        elif re.match(r"^[A-Za-z_]\w*:", s_) and labels: break
    def meta(sid):
        b = label_bytes(txt, labels[sid // 2])
        i, out, attr = 1, [], 0
        for _ in range(b[0]):
            y = b[i]; t = b[i + 1]; i += 2
            if not y & 1:
                attr = b[i]; i += 1
            x = b[i]; i += 1
            out.append(((y - 256 if y >= 128 else y) >> 1, t, attr, x - 256 if x >= 128 else x))
        return out
    return meta


def cv3_frame(banks, meta, *sids):
    """8x8 (px, MM4 palette, dy, dx) pieces of CV3 sprites drawn together (facing left)."""
    out = []
    for sid in sids:
        for dy, t, a, dx in meta(sid):
            bank = banks[CV3_SPR_BANKS[((t & 0xFE) >> 6) + 4 * (t & 1)]]
            T = (t & 0xFE) % 64
            halves = [bank[T], bank[T + 1]]
            if a & 0x80:
                halves = [np.flipud(halves[1]), np.flipud(halves[0])]
            for h, px in enumerate(halves):
                if a & 0x40:
                    px = np.fliplr(px)
                out.append((px, CV3_PAL[a & 3], dy + 8 * h, dx))
    return out


def build_trevor_frames(banks: dict):
    """CV3 Trevor Belmont, his whip and sub-weapons (sprite set 00 ids), facing left."""
    meta = cv3_set00()
    f = lambda *s: cv3_frame(banks, meta, *s)
    fr = {
        "t_st": f(0x02),                                    # stand
        "t_w0": f(0x06), "t_w1": f(0x08), "t_w2": f(0x0A),  # walk (stride, pass, stride)
        "t_jp": f(0x0E),                                    # jump (crouched)
        "t_wd0": f(0x18, 0x2C), "t_wd1": f(0x1A, 0x2E),     # whip: raised, swinging
        "t_wh": f(0x1C, 0x32),                              # whip out: the morning star
        "t_th0": f(0x18), "t_th1": f(0x1A), "t_th2": f(0x1C),  # sub-weapon throw: same body
        "axe0": f(0x46), "axe1": f(0x48), "axe2": f(0x4A), "axe3": f(0x4C),
        "crs0": f(0x40), "crs1": f(0x42), "crs2": f(0x44),
        "hw0": f(0x52),                                     # thrown holy water
        "fl0": f(0x5E), "fl1": f(0x60),
    }
    # the whip's hitbox object: one transparent tile (hiding it with $0528 bit 2 would also
    # skip MM4's player collision, $3F:F96D)
    fr["none"] = [(np.zeros((8, 8), np.uint8), 2, -4, -4)]
    anims = {
        # CV3's whip timing _off042_BE19_00 (5/7/9 frames), duration 0 = one frame an entry
        ANIM_TREVOR_STAND:    (12, ["t_st"]),
        ANIM_TREVOR_WALK:     (8,  ["t_w0", "t_w1", "t_w2", "t_w1"]),   # sequence: inference
        ANIM_TREVOR_JUMP:     (12, ["t_jp"]),
        ANIM_TREVOR_WIND:     (0,  ["t_wd0"] * 5 + ["t_wd1"] * 7),
        ANIM_TREVOR_WHIP:     (12, ["t_wh"]),
        ANIM_TREVOR_THROW:    (0,  ["t_th0"] * 5 + ["t_th1"] * 7 + ["t_th2"] * 9),
        ANIM_TREVOR_WHIP_TIP: (12, ["none"]),
        ANIM_AXE:             (3,  ["axe0", "axe1", "axe2", "axe3"]),
        ANIM_CROSS:           (3,  ["crs0", "crs1", "crs2"]),
        ANIM_HOLYWATER:       (8,  ["hw0"]),
        ANIM_FLAME:           (4,  ["fl0", "fl1"]),
        ANIM_TREVOR_INTRO:    (10, ["t_st", "t_st", "t_wd0", "t_wd1", "t_wh", "t_wh"]),
    }
    return fr, anims


def pack_tileset(fr: dict, anims: dict):
    """Deduplicate 8x8 tiles (with H-flip) into <= 96 tiles starting at $A0."""
    tiles = []
    tmap = {}

    def get_tile(px: np.ndarray):
        k = px.tobytes()
        if k in tmap:
            return tmap[k], 0
        kf = np.fliplr(px).tobytes()
        if kf in tmap:
            return tmap[kf], 0x40
        idx = TILE0 + len(tiles)
        tiles.append(px)
        tmap[k] = idx
        return idx, 0

    encoded_frames = {}
    for _, (_, keys) in anims.items():
        for k in keys:
            if k in encoded_frames:
                continue
            entries = []
            for px, pal, dy, dx in fr[k]:
                if not px.any() and len(fr[k]) > 1:
                    continue
                t, fl = get_tile(px)
                entries.append((t, fl | pal, dy, dx))
            encoded_frames[k] = entries
    assert len(tiles) <= TILE_LIMIT, f"Too many tiles: {len(tiles)} > {TILE_LIMIT}"
    return tiles, encoded_frames


def chr_bytes(tiles: list[np.ndarray], pad_to: int = 96) -> bytes:
    out = bytearray()
    for t in tiles:
        out += bytes(int("".join(str(v & 1) for v in row), 2) for row in t)
        out += bytes(int("".join(str(v >> 1) for v in row), 2) for row in t)
    if len(tiles) < pad_to:
        out += bytes((pad_to - len(tiles)) * 16)
    return bytes(out)


def build_all():
    chr_rom = (CV3_DIR / "CHR_ROM.chr").read_bytes()
    banks = {b: decode_bank(chr_rom, b) for b in (0x00, 0x01, 0x08, 0x0C, 0x13, 0x40)}

    e_fr, e_anims = build_enemy_frames(banks)
    t_fr, t_anims = build_trevor_frames(banks)

    e_tiles, e_enc = pack_tileset(e_fr, e_anims)
    t_tiles, t_enc = pack_tileset(t_fr, t_anims)

    # Combine all frames & animations into ONE MM4 sprite bank ($47, data @ $A000-$B7FF, tables @ $B800-$BFFF)
    data = bytearray()
    ptrs = []

    def put(lo, hi, idx, raw):
        addr = 0xA000 + len(data)
        ptrs.append((lo + idx, hi + idx, addr))
        data.extend(raw)

    sid = 1
    oset = 0
    for enc, anims in ((e_enc, e_anims), (t_enc, t_anims)):
        key_sid = {}
        for aid, (dur, keys) in anims.items():
            fids = []
            for k in keys:
                if k not in key_sid:
                    conv = bytearray()
                    off_l = bytearray()
                    off_r = bytearray()
                    for t, attr, dy, dx in enc[k]:
                        conv += bytes([t, attr])
                        off_l += bytes([dy & 255, dx & 255])
                        off_r += bytes([dy & 255, (-dx - 8) & 255])
                    put(0xBC00, 0xBD00, oset, bytes(off_l))
                    put(0xBC00, 0xBD00, oset + 1, bytes(off_r))
                    put(0xB800, 0xBA00, sid, bytes([len(conv) // 2 - 1, oset]) + bytes(conv))
                    key_sid[k] = sid
                    sid += 1
                    oset += 2
                fids.append(key_sid[k])
            put(0xBE00, 0xBF00, aid, bytes([len(fids) - 1, dur]) + bytes(fids))

    assert len(data) <= 0x1800, f"Sprite bank $47 data overflow: {len(data)}"
    assert sid < 128 and oset < 254, (sid, oset)
    return dict(
        e_tiles=e_tiles, t_tiles=t_tiles,
        e_fr=e_fr, t_fr=t_fr,
        t_head=[banks[0x00][0], banks[0x00][1], banks[0x00][2], banks[0x00][3]],
        data=bytes(data), ptrs=ptrs,
        sid=sid, oset=oset,
    )


def emit(res):
    L = [
        "; generated by tools/madforest_gfx.py from Castlevania III CHR_ROM.chr",
        f"; Stage enemies: {len(res['e_tiles'])} tiles @ ${CHR_BANK:02X}:$A000 (src_hi=$80)",
        f"; Trevor & sub-weapons: {len(res['t_tiles'])} tiles @ ${CHR_BANK:02X}:$B000 (src_hi=$90)",
        f"; MM4 sprite bank ${SPR_BANK:02X}: {len(res['data'])} bytes, {res['sid']-1} frames",
        "",
    ]

    def db(raw):
        for i in range(0, len(raw), 16):
            L.append("  db " + ",".join(f"${v & 255:02X}" for v in raw[i : i + 16]))

    def at(addr, raw):
        L.append(f"org ${addr:04X}")
        db(list(raw))

    # Bank $48: CHR data
    L.append(f"bank ${CHR_BANK:02X}")
    at(0xA000, chr_bytes(res["e_tiles"], 96))
    at(0xB000, chr_bytes(res["t_tiles"], 96))

    # Bank $47: MM4 sprite bank
    L += ["", f"bank ${SPR_BANK:02X}"]
    at(0xA000, res["data"])
    for lo, hi, addr in res["ptrs"]:
        L.append(f"org ${lo:04X}")
        L.append(f"  db ${addr & 255:02X}")
        L.append(f"org ${hi:04X}")
        L.append(f"  db ${(addr >> 8) & 255:02X}")

    # Bank $28: Stage 6 enemy palettes & sprite CHR load ($B9A6, preserving $B9B6 $1900 page) + Intro CHR ($BB74)
    L += [
        "",
        "bank $28",
        "org $B9A6",
        "  db " + ",".join(f"${v:02X}" for v in ENEMY_PAL2 + ENEMY_PAL3),
        "org $B9BA",
        f"  db ${CHR_BANK:02X}, $06, $80, $1A, $FF",
        "org $BB74",
        f"  db ${CHR_BANK:02X}, $06, $90, $1A",
    ]

    # Bank $29: Stage 6 arena overlay $2A ($BB89, 17 bytes) -> Trevor palettes & 96 tiles
    L += [
        "",
        "bank $29",
        "org $BB89",
        "  db " + ",".join(f"${v:02X}" for v in TREVOR_PAL2 + TREVOR_PAL3),
        f"  db ${CHR_BANK:02X}, $60, $90, $1A, $FF",
    ]

    # Bank $49 $9E00: Trevor 32x32 stage-select portrait (16 BG tiles -> PPU $0500-$05FF, BG pal 1: $0F,$37,$16,$30)
    # Extracted directly from CV3 Trevor's upper sprite (bank $00 pairs 0,1), pixel-doubled to 32x32.
    # Color remap: CV3 0->0 (black), 1 (dark brown)->2 (crimson), 2 (red-orange)->2 (crimson), 3 (skin)->1 (skin)
    p_src = np.zeros((16, 16), np.uint8)
    p_src[0:8, 0:8]   = res["t_head"][0]
    p_src[8:16, 0:8]  = res["t_head"][1]
    p_src[0:8, 8:16]  = res["t_head"][2]
    p_src[8:16, 8:16] = res["t_head"][3]
    remap = np.array([0, 2, 2, 1], np.uint8)
    p32 = np.repeat(np.repeat(remap[p_src], 2, axis=0), 2, axis=1)
    ptiles = [p32[r * 8 : (r + 1) * 8, c * 8 : (c + 1) * 8] for r in range(4) for c in range(4)]
    L += ["", "bank $49", "org $9C00", "Trevor_PortraitCHR:"]
    db(list(chr_bytes(ptiles, 16)))
    L.append("  warnpc $9D01")

    # Defines
    L += [
        "",
        f"define MF_CHR_BANK ${CHR_BANK:02X}",
        f"define MF_SPR_BANK ${SPR_BANK:02X}",
        "define TREVOR_PAL2 " + ",".join(f"${v:02X}" for v in TREVOR_PAL2),
        "define TREVOR_PAL3 " + ",".join(f"${v:02X}" for v in TREVOR_PAL3),
        f"define MF_A_ZOMBIE ${ANIM_ZOMBIE_WALK:02X}",
        f"define MF_A_CROW_P ${ANIM_CROW_PERCH:02X}",
        f"define MF_A_CROW_F ${ANIM_CROW_FLY:02X}",
        f"define MF_A_SPIDER ${ANIM_SPIDER:02X}",
        f"define MF_A_OWL_P  ${ANIM_OWL_PERCH:02X}",
        f"define MF_A_OWL_S  ${ANIM_OWL_SWOOP:02X}",
        f"define MF_A_SKEL_W ${ANIM_SKEL_WALK:02X}",
        f"define MF_A_SKEL_T ${ANIM_SKEL_THROW:02X}",
        f"define MF_A_BONE   ${ANIM_BONE:02X}",
        f"define TR_A_STAND  ${ANIM_TREVOR_STAND:02X}",
        f"define TR_A_WALK   ${ANIM_TREVOR_WALK:02X}",
        f"define TR_A_JUMP   ${ANIM_TREVOR_JUMP:02X}",
        f"define TR_A_WIND   ${ANIM_TREVOR_WIND:02X}",
        f"define TR_A_WHIP   ${ANIM_TREVOR_WHIP:02X}",
        f"define TR_A_THROW  ${ANIM_TREVOR_THROW:02X}",
        f"define TR_A_WHIPEX ${ANIM_TREVOR_WHIP_TIP:02X}",
        f"define TR_A_AXE    ${ANIM_AXE:02X}",
        f"define TR_A_CROSS  ${ANIM_CROSS:02X}",
        f"define TR_A_HW     ${ANIM_HOLYWATER:02X}",
        f"define TR_A_FLAME  ${ANIM_FLAME:02X}",
        f"define TR_A_INTRO  ${ANIM_TREVOR_INTRO:02X}",
    ]

    OUT_ASM.parent.mkdir(parents=True, exist_ok=True)
    OUT_ASM.write_text("\n".join(L) + "\n")
    print(f"Mad Forest GFX emitted: enemies={len(res['e_tiles'])} tiles, "
          f"Trevor={len(res['t_tiles'])} tiles, sprbank=${SPR_BANK:02X} ({len(res['data'])} B)")


def save_preview(res, out_path: str):
    from PIL import Image
    import plains2chr as P

    def render_row(fr_dict, keys, pal2, pal3):
        cell = 48
        img = np.full((cell, len(keys) * cell, 3), 24, np.uint8)
        pals = {2: np.array([P.NES[x] for x in pal2], np.uint8),
                3: np.array([P.NES[x] for x in pal3], np.uint8)}
        for i, k in enumerate(keys):
            cx, cy = i * cell + cell // 2, cell // 2 + 4
            for px, pal, dy, dx in fr_dict[k]:
                cols = pals[pal]
                for y in range(8):
                    for x in range(8):
                        v = px[y, x]
                        if v:
                            yy, xx = cy + dy + y, cx + dx + x
                            if 0 <= yy < cell and 0 <= xx < img.shape[1]:
                                img[yy, xx] = cols[v]
        return img

    r1 = render_row(res["e_fr"], ["z0", "z1", "c_perch", "c_fly0", "c_fly1", "sp0", "sp1",
                                  "o_perch", "o_sw0", "o_sw1", "sk0", "sk1", "sk_th", "bn0", "bn1"],
                    ENEMY_PAL2, ENEMY_PAL3)
    r2 = render_row(res["t_fr"], ["t_st", "t_w0", "t_w1", "t_w2", "t_jp", "t_wd0", "t_wd1", "t_wh",
                                  "t_th2", "axe0", "axe1", "crs0", "crs1", "hw0", "fl0", "fl1"],
                    TREVOR_PAL2, TREVOR_PAL3)
    w = max(r1.shape[1], r2.shape[1])
    sheet = np.full((r1.shape[0] + r2.shape[0] + 4, w, 3), 40, np.uint8)
    sheet[:r1.shape[0], :r1.shape[1]] = r1
    sheet[r1.shape[0] + 4:, :r2.shape[1]] = r2
    Image.fromarray(sheet).save(out_path)
    print(f"Saved sprite preview: {out_path} ({sheet.shape[1]}x{sheet.shape[0]})")


if __name__ == "__main__":
    if not (CV3_DIR / "CHR_ROM.chr").exists():
        print("Mad Forest GFX: CV3_DIR absent; keeping committed", OUT_ASM)
        sys.exit(0)
    res = build_all()
    if len(sys.argv) >= 3 and sys.argv[1] == "preview":
        save_preview(res, sys.argv[2])
    else:
        emit(res)
