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

# Castlevania III's Forest of Madness, all ten rooms in CV3's own sub-level order (user,
# 2026-12-19: "Change MM4's camera/room engine ... make sure ... the stage map looks exactly
# the same as the original"). MM4 room index = position here; the arena (Trevor) follows
# the last room through MM4's own boss door. Rooms are linked by hack/madforest_engine.asm
# (stairs, edge exits), not by MM4's room order. Sub-level -> MM4 room:
#   0: R0 (0,0) R1 (0,1) | 1: R2 (1,0) | 2: R3 (2,0) R4 (2,1) | 3: R5 (3,2) R6 (3,1) R7 (3,0)
#   4: R8 (4,1) R9 (4,0) | R10 arena
ROOM_ORDER = [(0, 0), (0, 1), (1, 0), (2, 0), (2, 1), (3, 2), (3, 1), (3, 0), (4, 1), (4, 0)]
ARENA_SRC = ((0, 0), 1)            # arena drawn from (0,0)'s second screen (columns, statues)
CV3_DY = 4                         # MM4 player Y ($0378) = CV3 player Y + 4 (feet: CV3 Y+$10, MM4 y+12)
ROW0 = 2                           # CV3's 12 metatile rows go to MM4 metatile rows 2-13 (y 32-223)

# bank_8E _off051 (stairs): [flags, X]; bit 7 = top end, bit 6 = rises to the left,
# low nibble x 16 = CV3 player Y at that end
STAIRS = {
    (0, 0): [(0x0B, 0x280), (0x87, 0x2C0), (0x47, 0x2E0)],
    (0, 1): [(0xCA, 0x250), (0x07, 0x020)],
    (1, 0): [],
    (2, 0): [(0x4B, 0x0E0), (0xC5, 0x080), (0x05, 0x080), (0x05, 0x360)],
    (2, 1): [(0x89, 0x100), (0x8B, 0x3C0)],
    (3, 0): [(0x45, 0x0E0)],
    (3, 1): [(0x05, 0x060), (0xCB, 0x380)],
    (3, 2): [(0x8B, 0x0C0)],
    (4, 0): [(0x09, 0x040)],
    (4, 1): [(0x0B, 0x040), (0x87, 0x080), (0x8B, 0x0E0), (0xC7, 0x120), (0x4B, 0x160)],
}
# bank_90 _off044 stairs transition bytes [down, up] per room: through the bottom -> room - 1,
# through the top -> room + 1, camera screen += byte; $E0 none, $D1 = the next sub-level
STAIR_EXITS = {
    (0, 0): (None, 0), (0, 1): (0, "next"),
    (2, 0): (None, 0), (2, 1): (0, None),
    (3, 0): (None, 3), (3, 1): (-3, 0), (3, 2): (0, None),
    (4, 0): (None, 0), (4, 1): (0, None),
}
# sub-level starts (bank_88 _off048): (room, X, Y, camera screen); facing left when X >= $80
SUB_START = {1: ((1, 0), 0x40, 0xB0, 0), 2: ((2, 0), 0x20, 0xB0, 0),
             3: ((3, 2), 0x20, 0xB0, 0), 4: ((4, 1), 0xE0, 0x90, 3)}
# CV3's door/edge exits between sub-levels (inferred from the room art and the stairs; CV3's
# own door code was not located): room, side -> next sub-level
EDGE_EXITS = {((1, 0), "right"): 2, ((2, 0), "right"): 3, ((3, 0), "left"): 4}
CHECKPOINTS = [((2, 0), 0), ((4, 0), 0)]    # sub-level 2's start, the last room before the arena


def cv3_tile_to_mm4(ti: int, bg0_bank: int) -> int:
    """One 256-tile MM4 BG set holds every forest room ($43 is never used):
      $00-$3F: CV3 bank $40 (shared; $01-$04 replaced by the shutter, unused by the forest)
      $40-$7F: CV3 bank $4B   $80-$BF: CV3 bank $4D   $C0-$FF: CV3 bank $4C"""
    if ti < 0x40:
        assert ti == 0 or ti > 4, ti
        return ti
    if ti < 0x80:
        return ti if bg0_bank == 0x4B else ti + 0x80
    assert ti < 0xC0, f"bank $43 tile {ti:02X}"
    return ti


def build_chr(chr_rom: bytes) -> bytearray:
    out = bytearray(4096)
    out[0x00 * 16:0x40 * 16] = chr_rom[0x40 * 1024:0x41 * 1024]
    out[0x40 * 16:0x80 * 16] = chr_rom[0x4B * 1024:0x4C * 1024]
    out[0x80 * 16:0xC0 * 16] = chr_rom[0x4D * 1024:0x4E * 1024]
    out[0xC0 * 16:0x100 * 16] = chr_rom[0x4C * 1024:0x4D * 1024]
    b4d = chr_rom[0x4D * 1024:0x4E * 1024]
    for i in range(4):            # boss shutter ($01-$04): CV3's door pillar tile $B8
        out[(1 + i) * 16:(2 + i) * 16] = b4d[0x38 * 16:0x39 * 16]
    return out


def pal_set(key):
    """$B590 set: 0 and 1 = con_8779_06, 2 = _07, 3 = _08 (set 0 only at the stage start;
    MM4's Room_Pal skips index 0)"""
    from cv3_forest import PAL_SET
    return 1 + PAL_SET[key] - 6


def stair_segments():
    """per room: ends [(x, y_mm4, top, dir, seg)], segments [(dir, top_y, bot_y)] with
    top_y 0 = leaves through the top, bot_y $FF = leaves through the bottom; continuation of
    each open segment into the next room (by the stairs transition bytes)"""
    ends, segs = {}, []
    for key in ROOM_ORDER:
        lst = []
        raw = [(f, x, (f & 15) * 16 + CV3_DY, bool(f & 0x80), (f >> 6) & 1) for f, x in STAIRS[key]]
        used = set()
        for i, (f, x, y, top, d) in enumerate(raw):
            if i in used:
                continue
            mate = None
            for j, (f2, x2, y2, top2, d2) in enumerate(raw):
                if j == i or j in used or d2 != d or top2 == top:
                    continue
                dy = (y - y2) if not top else (y2 - y)      # rise from the bottom end
                if dy <= 0:
                    continue
                if not top and x2 == x + (dy if d == 0 else -dy): mate = j
                if top and x2 == x - (dy if d == 0 else -dy): mate = j
            seg = len(segs)
            if mate is None:
                segs.append((d, y if top else 0, 0xFF if top else y, key))
                lst.append((x, y, top, d, seg))
                used.add(i)
            else:
                xb, yb = (x, y) if not top else raw[mate][1:3]
                xt, yt = (x, y) if top else raw[mate][1:3]
                segs.append((d, yt, yb, key))
                lst.append((xb, yb, False, d, seg)); lst.append((xt, yt, True, d, seg))
                used |= {i, mate}
        ends[key] = lst
    return ends, segs


def build_stage():
    from cv3_forest import Forest, BG_BANKS
    f = Forest()
    chr_rom = f.chr
    BLANK = (0x00, 0x00, 0x00, 0x00, 0x00)
    SHUTTER = (0x01, 0x02, 0x03, 0x04, 0x50 | 0x03)    # MM4 boss door ($50)

    def screen(key, sc):
        b0 = BG_BANKS[key][0]
        body = f.rooms[key][sc]
        g = [[BLANK] * 16 for _ in range(16)]
        for br in range(6):
            for bc in range(8):
                bi = body[br * 8 + bc]
                blk, at = f.blocks[bi * 16:bi * 16 + 16], f.attrs[bi]
                for qr in range(2):
                    for qc in range(2):
                        q = qr * 2 + qc
                        t = [blk[(qr * 2 + r) * 4 + qc * 2 + c] for r in range(2) for c in range(2)]
                        solid = 0x10 if 0xB8 <= t[0] < 0xC0 else 0     # CV3: only tiles $B8-$BF
                        g[ROW0 + br * 2 + qr][bc * 2 + qc] = tuple(cv3_tile_to_mm4(v, b0) for v in t) + (solid | ((at >> (q * 2)) & 3),)
        for x in range(16):        # MM4 rows 14-15 (below CV3's playfield): the bottom row again
            m = g[13][x]
            if (g[12][x][4] | m[4]) & 0x10:
                m = m[:4] + (0x10 | (m[4] & 3),)
            g[14][x] = g[15][x] = m
        return g

    screens, rooms = [], []
    for key in ROOM_ORDER:
        s0 = len(screens)
        for sc in range(len(f.rooms[key])):
            screens.append(screen(key, sc))
        rooms.append(dict(key=list(key), start=s0, count=len(screens) - s0, pal=pal_set(key)))

    # CV3's stairs pass through floors; MM4 kills the player when the point 4 px above his
    # centre or the point 4 px below ($3A808A probe $3E: two points) is inside a solid cell. Floor cells a staircase cuts through
    # become ladder tops ($40): stood on like the floor, not solid to that probe.
    ends, _ = stair_segments()
    for room in rooms:
        for x, y, top, d, seg in ends[tuple(room["key"])]:
            step = 1 if d == 0 else -1          # x change going up
            for k in range(0, 0x100):
                px, py = (x + k * step, y - k) if not top else (x - k * step, y + k)
                if not (0 <= py < 0xF0) or px < 0 or px >= room["count"] * 256:
                    break
                if any(e[4] == seg and e[2] != top and (e[1] > py if not top else e[1] < py)
                       for e in ends[tuple(room["key"])]):
                    break                       # past this segment's other end
                g = screens[room["start"] + px // 256]
                for qy in (py - 4, py + 4):
                    if not 0 <= qy < 0xF0:
                        continue
                    cy, cx = qy // 16, (px % 256) // 16
                    m = g[cy][cx]
                    if m[4] & 0x10:
                        g[cy][cx] = m[:4] + (0x40 | (m[4] & 3),)

    # the boss door at the last room's right end, on its floor
    last = screens[rooms[-1]["start"] + rooms[-1]["count"] - 1]
    floor = next(y for y in range(6, 16) if last[y][14][4] & 0x10)
    ground = last[floor][14]
    for y in range(0, floor - 4):
        last[y][15] = ground
    for y in range(floor - 4, floor):
        last[y][15] = SHUTTER
        if last[y][14][4] & 0x10:
            last[y][14] = BLANK
    for y in range(floor, 16):
        last[y][15] = ground

    # arena: (0,0)'s second screen, its columns as background, flat floor and walls
    ag = screen(*ARENA_SRC)
    sample = next(ag[y][x] for y in (12, 13, 11, 10) for x in range(16) if ag[y][x][4] & 0x10)
    for x in range(16):
        for y in range(1, 12):
            if ag[y][x][4] & 0x10:
                ag[y][x] = BLANK
        for y in range(12, 16):
            ag[y][x] = sample
        ag[0][x] = sample
    for y in range(12):
        ag[y][0] = ag[y][15] = sample
    rooms.append(dict(key=None, start=len(screens), count=1, pal=pal_set(ARENA_SRC[0])))
    screens.append(ag)

    mts, mt_map = [BLANK], {BLANK: 0, SHUTTER: 0xFF}
    grids = []
    for g in screens:
        gg = []
        for row in g:
            r = []
            for m in row:
                if m not in mt_map:
                    mt_map[m] = len(mts); mts.append(m)
                    assert len(mts) < 255, "too many metatiles"
                r.append(mt_map[m])
            gg.append(r)
        grids.append(gg)
    mts += [BLANK] * (255 - len(mts)) + [SHUTTER]
    blocks, bid, lays, lid, which = [], {}, [], {}, []
    for gg in grids:
        lay = []
        for br in range(8):
            for bc in range(8):
                b4 = (gg[br * 2][bc * 2], gg[br * 2][bc * 2 + 1], gg[br * 2 + 1][bc * 2], gg[br * 2 + 1][bc * 2 + 1])
                if b4 not in bid:
                    bid[b4] = len(blocks); blocks.append(b4)
                lay.append(bid[b4])
        lay = tuple(lay)
        if lay not in lid:
            lid[lay] = len(lays); lays.append(lay)
        which.append(lid[lay])
    assert len(blocks) <= 256 and len(lays) <= 32 and len(screens) <= 48, (len(blocks), len(lays), len(screens))
    return dict(chr_data=build_chr(chr_rom), mts=mts, blocks=blocks, lays=lays, which=which,
                rooms=rooms, screens=screens, mt_count=len(mt_map) - 1, palettes=f.palettes)


def engine_tables(st):
    """bank $41 data for hack/madforest_engine.asm"""
    rooms = st["rooms"]
    idx = {tuple(r["key"]): i for i, r in enumerate(rooms) if r["key"]}
    ends, segs = stair_segments()
    # transfers: (dest room, mode, cam, x, y, flags); mode 0 = stairs (camera += cam screens,
    # player keeps screen X, Y -/+ $C0, stays on the stairs), 1 = a sub-level start
    T = []
    def start_of(sub):
        key, x, y, cam = SUB_START[sub]
        return (idx[key], 1, cam, x, y + CV3_DY, 0x40 if x < 0x80 else 0)
    up, down, left, right = ([0xFF] * len(rooms) for _ in range(4))
    for key, (dn, upb) in STAIR_EXITS.items():
        r = idx[key]
        if upb == "next":
            up[r] = len(T); T.append(start_of(key[0] + 1))
        elif upb is not None:
            up[r] = len(T); T.append((idx[(key[0], key[1] + 1)], 0, upb & 0xFF, 0, 0, 0))
        if dn is not None:
            down[r] = len(T); T.append((idx[(key[0], key[1] - 1)], 0, dn & 0xFF, 0, 0, 0))
    for (key, side), sub in EDGE_EXITS.items():
        (right if side == "right" else left)[idx[key]] = len(T); T.append(start_of(sub))
    # segment continuation through the top / bottom of the room
    seg_up, seg_dn = [0xFF] * len(segs), [0xFF] * len(segs)
    for s, (d, ty, by, key) in enumerate(segs):
        r = idx[key]
        for tab, out, cond in ((up, seg_up, ty == 0), (down, seg_dn, by == 0xFF)):
            if not cond or tab[r] == 0xFF or T[tab[r]][1] != 0:
                continue
            dest, _, cam, *_ = T[tab[r]]
            cam = cam - 256 if cam > 127 else cam
            ex = [e for e in ends[ROOM_ORDER[dest]] if e[3] == d]
            # an end on the same diagonal: world X shifts by cam screens, Y by 192
            mine = [e for e in ends[key] if e[4] == s][0]
            sx, sy = mine[0] + cam * 256, mine[1] + (192 if out is seg_up else -192)
            for e in ex:
                k = (e[0] - sx) + (e[1] - sy) if d == 0 else (e[0] - sx) - (e[1] - sy)
                if k == 0 and ((out is seg_up and segs[e[4]][2] == 0xFF) or (out is seg_dn and segs[e[4]][1] == 0)):
                    out[s] = e[4]
            assert out[s] != 0xFF, (key, s, "no continuation")
    return dict(T=T, up=up, down=down, left=left, right=right, ends=ends, segs=segs,
                seg_up=seg_up, seg_dn=seg_dn, idx=idx)


def emit(st):
    L = ["; generated by tools/madforest_stage.py",
         "; Castlevania III Forest of Madness (all ten rooms) -> MM4 stage 6 (bank $26),",
         "; BG CHR (bank $40), room engine tables (bank $41, hack/madforest_engine.asm)", ""]

    def db(raw):
        raw = list(raw)
        for i in range(0, len(raw), 16):
            L.append("  db " + ",".join(f"${v & 255:02X}" for v in raw[i:i + 16]))

    def at(addr, raw):
        L.append(f"org ${addr:04X}")
        db(raw)

    rooms = st["rooms"]
    L.append(f"bank ${STAGE_BANK:02X}")
    for q in range(5):
        at(0xA000 + q * 0x100, [m[q] for m in st["mts"]])
    at(0xA500, [v for b4 in st["blocks"] for v in b4] + [0] * (4 * (256 - len(st["blocks"]))))
    at(0xA900, [v for l in st["lays"] for v in l])
    arena = rooms[-1]["start"]
    recs = [(arena, 216, 0, 0x79)]          # the boss trigger (CV3 enemies: madforest_enemies.asm)
    recs.sort(key=lambda e: (e[0], e[1]))
    at(0xB100, b"".join(bytes([e[k] for e in recs] + [255] * (128 - len(recs))) for k in range(4)))
    at(0xB300, [sum(e[0] < sc for e in recs) for sc in range(48)])
    at(0xB500, st["which"] + [0] * (48 - len(st["which"])))
    # flag $20 ("room + 1 continues to the right", $3ECB11) only on room 0 and the arena (the
    # boss door); the engine links the others and keeps $20 in $2B itself
    at(0xB530, [(0x20 if r in (0, len(rooms) - 1) else 0) | (rm["count"] - 1)
                for r, rm in enumerate(rooms)] + [0] * (16 - len(rooms)))
    at(0xB540, [255] * 16)
    at(0xB550, [rm["pal"] for rm in rooms] + [0] * (16 - len(rooms)))
    at(0xB560, [ARENA_OVERLAY if r == len(rooms) - 1 else 0 for r in range(16)])
    from cv3_forest import PAL_SET
    sets = []
    for con in (6, 6, 7, 8):
        key = next(k for k, v in PAL_SET.items() if v == con)
        sets += [v for p in st["palettes"](key) for v in p] + [0, 0, 0, 0]
    at(0xB590, sets)

    L += ["", f"bank ${CHR_BANK:02X}"]
    at(0xA000, st["chr_data"])
    L += ["", "bank $28", "org $B9AE", f"  db ${CHR_BANK:02X}, $10, $80, $00",
          "org $BB9D", f"  db ${CHR_BANK:02X}, $08, $80, $00"]

    idx = {tuple(r["key"]): i for i, r in enumerate(rooms) if r["key"]}
    cps = [(rooms[idx[k]]["start"] + c, idx[k], rooms[idx[k]]["pal"]) for k, c in CHECKPOINTS]
    L += ["", "bank $3E"]
    at(0xC8A7 + STAGE_SLOT * 8 + 4, [v for s, r, p in cps for v in (s, r, 0, p)])
    at(0xC88B + STAGE_SLOT * 2, [s for s, r, p in cps])          # screens that set checkpoints 1/2
    at(0xC85B + STAGE_SLOT, [STAGE_MUSIC])

    E = engine_tables(st)
    L += ["", "; --- room engine tables (bank $41, hack/madforest_engine.asm) ---", "bank $41", "org $9800"]
    def table(name, vals):
        L.append(f"{name}:"); db(vals)
    table("MF_RoomStart", [r["start"] for r in rooms])
    for nm in ("up", "down", "left", "right"):
        table(f"MF_T{nm.capitalize()}", E[nm] + [0xFF] * (16 - len(E[nm])))
    T = E["T"]
    for k, nm in enumerate(("Dest", "Mode", "Cam", "X", "Y", "Face")):
        table(f"MF_Tr{nm}", [t[k] for t in T])
    ends = E["ends"]
    first, ex, exh, ey, ef, es = [], [], [], [], [], []
    for key in ROOM_ORDER:
        first.append(len(ex))
        for x, y, top, d, seg in ends[key]:
            ex.append(x & 255); exh.append(x >> 8); ey.append(y); ef.append((0x80 if top else 0) | (d << 6)); es.append(seg)
    first += [len(ex)] * (17 - len(first))
    table("MF_EndFirst", first)
    for nm, v in (("X", ex), ("XHi", exh), ("Y", ey), ("Flag", ef), ("Seg", es)):
        table(f"MF_End{nm}", v)
    segs = E["segs"]
    table("MF_SegDir", [s[0] for s in segs]); table("MF_SegTop", [s[1] for s in segs])
    table("MF_SegBot", [s[2] for s in segs])
    table("MF_SegUp", E["seg_up"]); table("MF_SegDown", E["seg_dn"])
    L.append("org $B400                       ; the same, for MF_Stair (run with bank $41 at $A000)")
    table("MF_SegDirA", [s[0] for s in segs]); table("MF_SegTopA", [s[1] for s in segs])
    table("MF_SegBotA", [s[2] for s in segs])

    OUT_ASM.parent.mkdir(parents=True, exist_ok=True)
    OUT_ASM.write_text("\n".join(L) + "\n")
    meta = dict(slot=STAGE_SLOT, bank=STAGE_BANK, chr_bank=CHR_BANK, nscreens=len(st["screens"]),
                nblocks=len(st["blocks"]), nlays=len(st["lays"]), nmetatiles=st["mt_count"], rooms=rooms,
                checkpoints=[[s, r] for s, r, p in cps], transfers=T,
                exits={k: E[k] for k in ("up", "down", "left", "right")},
                stairs={f"{k[0]},{k[1]}": v for k, v in ends.items()}, segments=segs,
                seg_up=E["seg_up"], seg_down=E["seg_dn"])
    OUT_JSON.write_text(json.dumps(meta, indent=1) + "\n")
    print(f"Mad Forest stage emitted: {meta['nscreens']} screens, {len(rooms)} rooms, "
          f"{meta['nmetatiles']} metatiles, {meta['nblocks']} blocks, {meta['nlays']} layouts, "
          f"{len(T)} transfers, {len(segs)} stair segments")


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
        pal = [v for p in st["palettes"](tuple(rm["key"] or ARENA_SRC[0])) for v in p]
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
