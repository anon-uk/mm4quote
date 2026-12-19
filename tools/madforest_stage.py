"""Castlevania III: Mad Forest stage extractor -> MM4 stage 6 (bank $26) + BG CHR (bank $40).

Pulls the actual Castlevania III Mad Forest level data directly from the CV3 disassembly
(build/references/NES-Games-Disassembly/Castlevania 3/):
  - 32x32 blocks (_off045_0x022120_02_Forest_of_Madness) & attributes (_off046_0x022640)
  - Room screen arrays (_off047_*_02_*_Forest_of_Madness in bank_90.asm)
  - BG CHR 1 KB banks $4B, $4D, $4C verbatim from CHR_ROM.chr (192 tiles total, packed into
    MM4's single 256-tile BG CHR set in bank $40)
  - Exact Mad Forest BG palettes from bank_80.asm (con_8779_06, _07, _08)
  - Exact CV3 tile solidity from bank_80.asm (_off001_8499_4B / _off001_84AF_4D) and
    bank_FF.asm (sub_D3B9_convert_byte: tiles $B8-$BF in bank $4D are solid $10)

    python3 -I tools/madforest_stage.py [preview OUT.png]
Without build/references/NES-Games-Disassembly/Castlevania 3, keeps committed hack/gen/.
"""
import json, os, re, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))

CV3_DIR = Path(os.environ.get("CV3_DIR", "build/references/NES-Games-Disassembly/Castlevania 3"))
OUT_ASM = Path("hack/gen/madforest_stage.asm")
OUT_JSON = Path("hack/gen/madforest_stage.json")

STAGE_SLOT = 6
STAGE_BANK = 0x26
CHR_BANK = 0x40
STAGE_MUSIC = 0x05  # Mad Forest (replaces Dive Man's track $05)
ARENA_OVERLAY = 0x2A  # Stage 6 arena sprite overlay set in bank $29 ($BB89)

# Exact CV3 Mad Forest BG palettes from bank_80.asm:
# Pal 0 is CV3's shared torch/brick/HUD palette ($0F,$16,$26,$20);
# Pals 1-3 are con_8779_06 ($87AF), con_8779_07 ($87B8), con_8779_08 ($87C1).
CV3_PALETTES = [
    # Set 0: con_8779_06 (02_00_00 ruined temple & Trevor's arena)
    [0x0F, 0x16, 0x26, 0x20,  0x0F, 0x0B, 0x1C, 0x2A,  0x0F, 0x02, 0x09, 0x06,  0x0F, 0x00, 0x20, 0x18],
    # Set 1: con_8779_07 (02_01_00 iconic Mad Forest & 02_02_00 deep forest)
    [0x0F, 0x16, 0x26, 0x20,  0x0F, 0x08, 0x18, 0x2A,  0x0F, 0x02, 0x09, 0x06,  0x0F, 0x02, 0x20, 0x13],
    # Set 2: con_8779_08 (02_04_00 statue hall & 02_04_01 fog ruins)
    [0x0F, 0x16, 0x26, 0x20,  0x0F, 0x0B, 0x1C, 0x2A,  0x0F, 0x02, 0x09, 0x08,  0x0F, 0x02, 0x31, 0x12],
]

# Room chain (all horizontal rightward rooms; flags = $20 | (nscreens - 1)):
# (name, bank_90_label, screen_slice, bg0_bank, pal_idx, exit_shutter)
ROOM_PLAN = [
    ("temple_ruins",  "_off047_9C57_02_00_00_Forest_of_Madness", slice(0, 3), 0x4B, 0, False),
    ("mad_forest",    "_off047_99E4_02_01_00_Forest_of_Madness", slice(0, 6), 0x4B, 1, True),
    ("deep_forest",   "_off047_9CE8_02_02_00_Forest_of_Madness", slice(0, 4), 0x4C, 1, True),
    ("statue_hall",   "_off047_9F8D_02_04_00_Forest_of_Madness", slice(0, 2), 0x4C, 2, False),
    ("fog_ruins",     "_off047_9E9B_02_04_01_Forest_of_Madness", slice(2, 3), 0x4C, 2, False),
    ("boss_corridor", "_off047_9E9B_02_04_01_Forest_of_Madness", slice(3, 4), 0x4C, 2, True),
    ("trevor_arena",  "_off047_9C57_02_00_00_Forest_of_Madness", slice(1, 2), 0x4B, 0, False),
]


def parse_asm_bytes(txt: str, label: str) -> list[int]:
    m = re.search(rf"^{re.escape(label)}:", txt, re.M)
    if not m:
        raise ValueError(f"Label not found: {label}")
    out = []
    for line in txt[m.end():].splitlines():
        s = line.strip()
        if not s or s.startswith(";"):
            continue
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*:", s):
            break
        mb = re.search(r"\.byte\s+([^;]+)", s)
        if mb:
            for tok in mb.group(1).split(","):
                tok = tok.strip()
                if tok.startswith("$"):
                    out.append(int(tok[1:], 16))
    return out


def cv3_tile_to_mm4(ti: int, bg0_bank: int) -> int:
    """Map a CV3 8x8 tile index into our unified 256-tile MM4 BG CHR bank $40.
      $00-$3F: CV3 bank $40 (shared; $01-$04 replaced by the shutter)
      $40-$7F: CV3 bank $4B (temple/forest BG)
      $80-$BF: CV3 bank $4D (shared solid ground/foliage/bricks)
      $C0-$FF: CV3 bank $4C (deep forest/statue/fog BG)
    """
    if ti < 0x40:
        # CV3 bank $40 (shared): $3A-$3C vine pieces, $3D/$3E solid colour-1/2 fills.
        # $01-$04 hold the shutter here; the forest uses none of them.
        assert ti == 0 or ti > 4, ti
        return ti
    if 0x40 <= ti < 0x80:
        return ti if bg0_bank == 0x4B else (ti + 0x80)
    if 0x80 <= ti < 0xC0:
        return ti
    return 0x00


def cv3_metatile_solid(tl_tile: int) -> int:
    """Exact CV3 solidity from bank_80.asm (_off001_8499_4B, _off001_84AF_4D) + bank_FF.asm."""
    return 0x10 if (0xB8 <= tl_tile < 0xC0) else 0x00


def build_chr(chr_rom: bytes) -> bytearray:
    """Pack CV3 banks $4B, $4D, $4C verbatim into 4096 bytes ($00-$FF)."""
    out = bytearray(4096)
    b4b = chr_rom[0x4B * 1024 : 0x4C * 1024]
    b4d = chr_rom[0x4D * 1024 : 0x4E * 1024]
    b4c = chr_rom[0x4C * 1024 : 0x4D * 1024]
    out[0x00 * 16 : 0x40 * 16] = chr_rom[0x40 * 1024 : 0x41 * 1024]
    out[0x40 * 16 : 0x80 * 16] = b4b
    out[0x80 * 16 : 0xC0 * 16] = b4d
    out[0xC0 * 16 : 0x100 * 16] = b4c
    # Shutter 2x2 tiles ($01-$04): CV3 gothic door pillar tile $B8 (bank $4D offset $38) + $B9/$BA/$BB
    for i, src_t in enumerate((0x38, 0x38, 0x38, 0x38)):
        out[(1 + i) * 16 : (2 + i) * 16] = b4d[src_t * 16 : (src_t + 1) * 16]
    return out


def build_stage():
    chr_rom = (CV3_DIR / "CHR_ROM.chr").read_bytes()
    txt90 = (CV3_DIR / "bank_90.asm").read_text()
    blocks = parse_asm_bytes(txt90, "_off045_0x022120_02_Forest_of_Madness")
    attrs = parse_asm_bytes(txt90, "_off046_0x022640_02_Forest_of_Madness")

    chr_data = build_chr(chr_rom)

    # Each cell in a 16x16 screen grid is a metatile tuple: (tl, tr, bl, br, attr_col)
    # where attr_col = (collision & 0xF0) | (pal & 0x03).
    BLANK = (0x00, 0x00, 0x00, 0x00, 0x00)
    SHUTTER = (0x01, 0x02, 0x03, 0x04, 0x50 | 0x03)  # collision $50 = MM4 boss door, pal 3 (stone/silver)
    SWAMP_TILES = {0x86, 0x87, 0x96, 0x97}

    def extract_screen(body: list[int], sc: int, bg0_bank: int, room_name: str):
        grid = [[BLANK for _ in range(16)] for _ in range(16)]
        # Place CV3's 6x8 32x32 blocks (12x16 metatiles) at MM4 rows 2..13
        for br in range(6):
            for bc in range(8):
                bi = body[sc * 48 + br * 8 + bc]
                at = attrs[bi]
                blk = blocks[bi * 16 : (bi + 1) * 16]
                for qr in range(2):
                    for qc in range(2):
                        q = qr * 2 + qc
                        pi = (at >> (q * 2)) & 3
                        t00 = blk[(qr * 2) * 4 + (qc * 2)]
                        t01 = blk[(qr * 2) * 4 + (qc * 2 + 1)]
                        t10 = blk[(qr * 2 + 1) * 4 + (qc * 2)]
                        t11 = blk[(qr * 2 + 1) * 4 + (qc * 2 + 1)]
                        col = cv3_metatile_solid(t00)
                        mt = (
                            cv3_tile_to_mm4(t00, bg0_bank),
                            cv3_tile_to_mm4(t01, bg0_bank),
                            cv3_tile_to_mm4(t10, bg0_bank),
                            cv3_tile_to_mm4(t11, bg0_bank),
                            col | pi,
                        )
                        grid[2 + br * 2 + qr][bc * 2 + qc] = mt
        # Extend bottom rows 14..15:
        # In CV3 Mad Forest, the walkable grass top is at row 12 ($B8-$BF solid) and row 13 is
        # decorative dirt underneath. Extend solid dirt into rows 14..15 whenever row 12 OR 13 is solid.
        # In deep_forest (02_02_00), swamp water tiles ($86/$87/$96/$97) at row 13 become MM4 water ($60)
        # over a solid swamp bed at rows 14..15.
        for x in range(16):
            r12_solid = (grid[12][x][4] & 0xF0) == 0x10
            r13_solid = (grid[13][x][4] & 0xF0) == 0x10
            if r12_solid or r13_solid:
                tl, tr, bl, br, ac = grid[13][x]
                solid_dirt = (tl, tr, bl, br, 0x10 | (ac & 3))
                grid[13][x] = solid_dirt
                grid[14][x] = solid_dirt
                grid[15][x] = solid_dirt
            elif room_name == "deep_forest" and (grid[13][x][0] in SWAMP_TILES or grid[13][x][2] in SWAMP_TILES):
                tl, tr, bl, br, ac = grid[13][x]
                grid[13][x] = (tl, tr, bl, br, 0x60 | (ac & 3))  # MM4 water!
                grid[14][x] = (0x86, 0x87, 0x86, 0x87, 0x10 | (ac & 3))  # solid swamp bed
                grid[15][x] = (0x86, 0x87, 0x86, 0x87, 0x10 | (ac & 3))
        return grid

    screens = []
    rooms_meta = []
    solid_ground_sample = None

    for name, lbl, slc, bg0_bank, pal_idx, exit_shutter in ROOM_PLAN:
        data = parse_asm_bytes(txt90, lbl)
        nscr = data[0] + 1
        body = data[1 : 1 + nscr * 48]
        idxs = list(range(nscr))[slc]
        s0 = len(screens)
        for sc in idxs:
            g = extract_screen(body, sc, bg0_bank, name)
            if solid_ground_sample is None:
                # Grab a real CV3 mossy solid ground metatile from row 12
                for x in range(16):
                    if (g[12][x][4] & 0xF0) == 0x10:
                        solid_ground_sample = g[12][x]
                        break
            screens.append(g)
        rooms_meta.append(dict(
            name=name, start=s0, count=len(idxs), pal=pal_idx,
            exit_shutter=exit_shutter, bg0=bg0_bank,
        ))

    # --- Arena customization (last screen = Room 5, Trevor Belmont's Arena) ---
    arena_idx = len(screens) - 1
    ag = screens[arena_idx]
    # Flat mossy floor at row 12..15 (matching CV3's row-12 grass top!), open playfield rows 1..11
    # Keep CV3's iconic Greek columns in rows 1..11 as passable background!
    for x in range(16):
        for y in range(1, 12):
            tl, tr, bl, br, ac = ag[y][x]
            if (ac & 0xF0) == 0x10:
                ag[y][x] = BLANK
        ag[12][x] = solid_ground_sample
        ag[13][x] = solid_ground_sample
        ag[14][x] = solid_ground_sample
        ag[15][x] = solid_ground_sample
    # Solid arena walls on col 0 (rows 0..11, shutter entry at rows 8..11) and col 15 (rows 0..11)
    for y in range(12):
        ag[y][0] = solid_ground_sample
        ag[y][15] = solid_ground_sample
    # Solid ceiling row 0 in arena
    for x in range(16):
        ag[0][x] = solid_ground_sample

    # --- Clean up room transitions & shutters (floor_y = 12 = CV3 grass top) ---
    def ensure_open_walk(s_out, s_in, floor_y=12):
        for y in range(floor_y - 4, floor_y):
            for x in (13, 14, 15):
                if (screens[s_out][y][x][4] & 0xF0) == 0x10:
                    screens[s_out][y][x] = BLANK
            for x in (0, 1, 2):
                if (screens[s_in][y][x][4] & 0xF0) == 0x10:
                    screens[s_in][y][x] = BLANK
        for x in (13, 14, 15):
            for yy in range(floor_y, 16):
                screens[s_out][yy][x] = solid_ground_sample
        for x in (0, 1, 2):
            for yy in range(floor_y, 16):
                screens[s_in][yy][x] = solid_ground_sample

    def ensure_shutter(s_out, s_in, floor_y=12):
        # Solid wall above shutter, 4-cell MM4 shutter at col 15 rows [floor_y-4..floor_y-1]
        for y in range(0, floor_y - 4):
            screens[s_out][y][15] = solid_ground_sample
            screens[s_in][y][0] = solid_ground_sample
        for y in range(floor_y - 4, floor_y):
            screens[s_out][y][15] = SHUTTER
            for x in (11, 12, 13, 14):
                if (screens[s_out][y][x][4] & 0xF0) == 0x10:
                    screens[s_out][y][x] = BLANK
            screens[s_in][y][0] = solid_ground_sample
            for x in (1, 2, 3):
                if (screens[s_in][y][x][4] & 0xF0) == 0x10:
                    screens[s_in][y][x] = BLANK
        for x in (11, 12, 13, 14, 15):
            for yy in range(floor_y, 16):
                screens[s_out][yy][x] = solid_ground_sample
        for x in (0, 1, 2):
            for yy in range(floor_y, 16):
                screens[s_in][yy][x] = solid_ground_sample

    for r_idx in range(len(rooms_meta) - 1):
        rm = rooms_meta[r_idx]
        s_out = rm["start"] + rm["count"] - 1
        s_in = rooms_meta[r_idx + 1]["start"]
        if rm["exit_shutter"]:
            ensure_shutter(s_out, s_in, floor_y=12)
        else:
            ensure_open_walk(s_out, s_in, floor_y=12)

    # --- Ensure jumpable path across any wide pit (> 4 cells) or high ledge (> 3 cells) ---
    # In CV3 02_02_00 (deep_forest, screens 9..12), there are mossy platforms over wide pits;
    # let's check reachability and add minimal mossy stepping stones only where Mega Man's jump
    # can't bridge a CV3 stair/gap.
    # Screen 10 (deep_forest[1]): bridge the pit with a 2-tile mossy stepping stone at row 12
    # Screen 11 (deep_forest[2]): mossy stepping stone at row 12 cols 6..7
    # Screen 13 (statue_hall[0]): stairs up from row 13 to row 11
    for sc_idx in range(len(screens) - 1):
        # Ensure screen 0 col 4 has solid floor at row 13 (spawn point)
        if sc_idx == 0:
            for x in range(2, 7):
                if (screens[0][13][x][4] & 0xF0) != 0x10:
                    screens[0][13][x] = solid_ground_sample
                    screens[0][14][x] = solid_ground_sample
                    screens[0][15][x] = solid_ground_sample

    # Auto-bridge any pit wider than 3 columns on rows 9..13 in rooms 0..4
    for rm in rooms_meta[:-1]:
        # Build stitched collision map of the room
        w = rm["count"] * 16
        def col_has_floor(gx):
            sc = rm["start"] + gx // 16
            lx = gx % 16
            return any((screens[sc][y][lx][4] & 0xF0) == 0x10 for y in range(6, 14))
        gap_start = None
        for gx in range(w):
            if not col_has_floor(gx):
                if gap_start is None:
                    gap_start = gx
            else:
                if gap_start is not None:
                    gap_len = gx - gap_start
                    if gap_len > 3:
                        # Place 2-cell mossy stepping stones every 5 cells across the pit at row 12
                        px = gap_start + 3
                        while px < gx - 2:
                            for dx in (0, 1):
                                if px + dx < gx:
                                    sc = rm["start"] + (px + dx) // 16
                                    lx = (px + dx) % 16
                                    screens[sc][12][lx] = solid_ground_sample
                            px += 5
                    gap_start = None

    # Deduplicate metatiles (reserve $FF for SHUTTER, $00 for BLANK)
    mts = [None] * 256
    mts[0] = BLANK
    mts[0xFF] = SHUTTER
    mt_map = {BLANK: 0, SHUTTER: 0xFF}
    next_mt = 1
    mt_grids = []
    for g in screens:
        gg = [[0] * 16 for _ in range(16)]
        for y in range(16):
            for x in range(16):
                m = g[y][x]
                if m not in mt_map:
                    assert next_mt < 255, "Too many metatiles (>254)"
                    mt_map[m] = next_mt
                    mts[next_mt] = m
                    next_mt += 1
                gg[y][x] = mt_map[m]
        mt_grids.append(gg)
    mts = [m if m is not None else BLANK for m in mts]

    # Build 32x32 blocks (2x2 metatiles) and 64-byte screen layouts
    blocks_out, bid = [], {}
    lays, lid, which = [], {}, []
    for gg in mt_grids:
        lay = []
        for br in range(8):
            for bc in range(8):
                b4 = (
                    gg[br * 2][bc * 2],
                    gg[br * 2][bc * 2 + 1],
                    gg[br * 2 + 1][bc * 2],
                    gg[br * 2 + 1][bc * 2 + 1],
                )
                if b4 not in bid:
                    bid[b4] = len(blocks_out)
                    blocks_out.append(b4)
                lay.append(bid[b4])
        lay = tuple(lay)
        if lay not in lid:
            lid[lay] = len(lays)
            lays.append(lay)
        which.append(lid[lay])

    assert len(blocks_out) <= 256, f"Too many 32x32 blocks: {len(blocks_out)}"
    assert len(lays) <= 32, f"Too many screen layouts: {len(lays)}"
    assert len(screens) <= 48, f"Too many screens: {len(screens)}"

    return dict(
        chr_data=chr_data,
        mts=mts,
        blocks=blocks_out,
        lays=lays,
        which=which,
        rooms=rooms_meta,
        screens=screens,
        mt_count=next_mt,
    )


def emit(st):
    L = [
        "; generated by tools/madforest_stage.py",
        "; Castlevania III: Mad Forest -> MM4 stage 6 (bank $26) + BG CHR (bank $40)",
        "",
    ]

    def db(raw):
        for i in range(0, len(raw), 16):
            L.append("  db " + ",".join(f"${v & 255:02X}" for v in raw[i : i + 16]))

    def at(addr, raw):
        L.append(f"org ${addr:04X}")
        db(list(raw))

    L.append(f"bank ${STAGE_BANK:02X}")
    mts = st["mts"]
    for q in range(5):
        at(0xA000 + q * 0x100, [m[q] for m in mts])
    blocks = st["blocks"]
    at(0xA500, [v for b4 in blocks for v in b4] + [0] * (4 * (256 - len(blocks))))
    at(0xA900, [v for l in st["lays"] for v in l])

    # Authentic Mad Forest enemy placements: (screen, x, y, map_id)
    #   $37 = Zombie, $38 = Crow, $39 = Owl, $3A = Skeleton, $45 = Spider, $79 = Boss trigger
    arena_scr = st["rooms"][-1]["start"]
    recs = [
        # Room 0: temple_ruins (screens 0-2)
        (0, 200, 176, 0x37),  # Zombie on temple bridge
        (1,  96, 176, 0x37),  # Zombie by Greek columns
        (1, 200, 176, 0x3A),  # Skeleton guarding temple exit
        (2, 128,  80, 0x38),  # Crow perched above ruins
        (2, 192, 176, 0x37),  # Zombie before Mad Forest
        # Room 1: mad_forest (screens 3-8) - Owls in trees, Zombies & Crows on forest path
        (3, 180,  88, 0x39),  # Mad Forest Owl perched in canopy
        (4,  96, 176, 0x37),  # Zombie on forest path
        (4, 196,  80, 0x39),  # Owl perched in trees
        (5, 112, 176, 0x3A),  # Skeleton before skull pit
        (5, 208,  84, 0x38),  # Crow over skull pit
        (6, 112, 176, 0x37),  # Zombie past skull pit
        (6, 192,  80, 0x39),  # Owl in canopy
        (7, 120, 176, 0x3A),  # Skeleton by fence
        (7, 208,  88, 0x39),  # Owl watching ruin gate
        (8, 128, 176, 0x37),  # Zombie before gothic door
        # Room 2: deep_forest (screens 9-12) - Spiders dropping over swamp, Owls & Skeletons
        (9,  160,  56, 0x45),  # Spider dropping from canopy
        (10,  96,  56, 0x45),  # Spider over mossy chasm
        (10, 192,  80, 0x39),  # Owl in deep forest
        (11, 112,  56, 0x45),  # Spider over swamp
        (11, 208,  84, 0x38),  # Crow over swamp
        (12, 128, 176, 0x3A),  # Skeleton before statue hall door
        # Room 3: statue_hall (screens 13-14)
        (13, 144,  56, 0x45),  # Spider in statue hall
        (14, 120, 176, 0x3A),  # Skeleton among statues
        (14, 208,  84, 0x38),  # Crow above statues
        # Room 4: fog_approach (screens 15-16)
        (15, 180,  80, 0x39),  # Owl in fog ruins
        (16, 112, 176, 0x3A),  # Skeleton guarding Trevor's boss door
        # Room 5: trevor_arena (screen 17)
        (arena_scr, 216, 0, 0x79),
    ]
    recs.sort(key=lambda e: (e[0], e[1]))
    at(0xB100, b"".join(bytes([e[k] for e in recs] + [255] * (128 - len(recs))) for k in range(4)))
    at(0xB300, [sum(e[0] < sc for e in recs) for sc in range(48)])

    which = st["which"]
    at(0xB500, which + [0] * (48 - len(which)))
    rooms = st["rooms"]
    at(0xB530, [0x20 | (rm["count"] - 1) for rm in rooms] + [0] * (16 - len(rooms)))
    at(0xB540, [255] * 16)
    at(0xB550, [rm["pal"] for rm in rooms] + [0] * (16 - len(rooms)))
    # Room overlays: only the final arena room loads stage 6's boss sprite overlay ($2A)
    arena_room = len(rooms) - 1
    at(0xB560, [ARENA_OVERLAY if r == arena_room else 0 for r in range(16)])
    # Palettes at $B590 (20 bytes per set: 16 BG + 4 padding)
    at(0xB590, [v for p in CV3_PALETTES for v in list(p) + [0, 0, 0, 0]])

    # BG CHR in bank $40 ($A000-$AFFF)
    L += ["", f"bank ${CHR_BANK:02X}"]
    at(0xA000, st["chr_data"])

    # Bank $28: Stage 6 BG CHR load ($B9AE) & pause-menu restore ($BB9D)
    L += [
        "",
        "bank $28",
        "org $B9AE",
        f"  db ${CHR_BANK:02X}, $10, $80, $00",
        "org $BB9D",
        f"  db ${CHR_BANK:02X}, $08, $80, $00",
    ]

    # Bank $3E: Stage 6 checkpoints (cp1 = Room 2 deep_forest screen 9, cp2 = Room 5 boss_corridor screen 16)
    cp1_room, cp2_room = 2, 5
    cp_bytes = [
        rooms[cp1_room]["start"], cp1_room, 0, rooms[cp1_room]["pal"],
        rooms[cp2_room]["start"], cp2_room, 0, rooms[cp2_room]["pal"],
    ]
    L += ["", "bank $3E"]
    at(0xC8A7 + STAGE_SLOT * 8 + 4, cp_bytes)
    at(0xC85B + STAGE_SLOT, [STAGE_MUSIC])

    OUT_ASM.parent.mkdir(parents=True, exist_ok=True)
    OUT_ASM.write_text("\n".join(L) + "\n")

    meta = dict(
        slot=STAGE_SLOT,
        bank=STAGE_BANK,
        chr_bank=CHR_BANK,
        nscreens=len(st["screens"]),
        nblocks=len(st["blocks"]),
        nlays=len(st["lays"]),
        nmetatiles=st["mt_count"],
        rooms=rooms,
        checkpoints=[[rooms[cp1_room]["start"], cp1_room], [rooms[cp2_room]["start"], cp2_room]],
    )
    OUT_JSON.write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Mad Forest stage emitted: {meta['nscreens']} screens, {len(rooms)} rooms, "
          f"{meta['nmetatiles']} metatiles, {meta['nblocks']} 32x32 blocks, {meta['nlays']} layouts")


def save_preview(st, out_path: str):
    from PIL import Image
    import plains2chr as P

    chr_data = st["chr_data"]
    tiles = np.zeros((256, 8, 8), np.uint8)
    for t in range(256):
        p0 = chr_data[t * 16 : t * 16 + 8]
        p1 = chr_data[t * 16 + 8 : t * 16 + 16]
        for y in range(8):
            for x in range(8):
                b = 7 - x
                tiles[t, y, x] = ((p0[y] >> b) & 1) | (((p1[y] >> b) & 1) << 1)

    rooms = st["rooms"]
    screens = st["screens"]
    max_w = max(rm["count"] for rm in rooms) * 256
    total_h = len(rooms) * (256 + 8)
    sheet = np.full((total_h, max_w, 3), 32, np.uint8)

    for ri, rm in enumerate(rooms):
        pal = CV3_PALETTES[rm["pal"]]
        y0 = ri * (256 + 8)
        for ci in range(rm["count"]):
            g = screens[rm["start"] + ci]
            im = np.zeros((256, 256, 3), np.uint8)
            for y in range(16):
                for x in range(16):
                    t00, t01, t10, t11, ac = g[y][x]
                    pi = ac & 3
                    cols = np.array([P.NES[pal[0]]] + [P.NES[pal[pi * 4 + k]] for k in (1, 2, 3)], np.uint8)
                    im[y * 16 : y * 16 + 8, x * 16 : x * 16 + 8] = cols[tiles[t00]]
                    im[y * 16 : y * 16 + 8, x * 16 + 8 : x * 16 + 16] = cols[tiles[t01]]
                    im[y * 16 + 8 : y * 16 + 16, x * 16 : x * 16 + 8] = cols[tiles[t10]]
                    im[y * 16 + 8 : y * 16 + 16, x * 16 + 8 : x * 16 + 16] = cols[tiles[t11]]
            sheet[y0 : y0 + 256, ci * 256 : (ci + 1) * 256] = im
    Image.fromarray(sheet).save(out_path)
    print(f"Saved preview: {out_path} ({sheet.shape[1]}x{sheet.shape[0]})")


if __name__ == "__main__":
    if not (CV3_DIR / "bank_90.asm").exists():
        print("Mad Forest stage: CV3 disassembly absent; keeping committed", OUT_ASM)
        sys.exit(0)
    st = build_stage()
    if len(sys.argv) >= 3 and sys.argv[1] == "preview":
        save_preview(st, sys.argv[2])
    else:
        emit(st)
