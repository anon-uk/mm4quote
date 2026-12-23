"""Compile 1-to-1 Ballos Phase 1 (NpcPriest.pbm + NpcSym.pbm) and Phases 2-4 (NpcBallos.pbm) sprites.

Emits:
  - Bank 41 ($29) overlay $03 at $B8D8 (Phase 1 palettes + CHR $65:$B600 -> PPU $1A00)
  - Bank $65:$B600-$BBFF (96 Phase 1 CHR tiles)
  - Bank $67:$B600-$BBFF (96 Phase 2-4 CHR tiles, swapped in on Phase 1 -> Phase 2)
  - Bank $5F:$B200-$B7FF (sprite metadata) and $5F:$B800-$BFFF (MM4 sprite pointer tables)
"""
from pathlib import Path
import numpy as np
from PIL import Image
from egg_corridor import SOURCE
from misery_stage import encode
from doctor_sprites import sprite_choices, vertical_choices, pack_poses

# Exact CSE2 ActNpc340 (Ballos Phase 1) left-facing rects in NpcPriest.pbm.
PHASE1_POSES = [
    (0, 0, 48, 40),      # 0: seated / intro
    (48, 0, 48, 40),     # 1: hover 1
    (96, 0, 48, 40),     # 2: hover 2
    (144, 0, 48, 40),    # 3: prepare / charge telegraph
    (192, 0, 48, 40),    # 4: dive down 1
    (240, 0, 48, 40),    # 5: dive down 2
    (0, 80, 48, 40),     # 6: horizontal rush 1
    (48, 80, 48, 40),    # 7: horizontal rush 2
    (96, 80, 48, 40),    # 8: vertical rush up 1
    (144, 80, 48, 40),   # 9: vertical rush up 2
    (192, 80, 48, 40),   # 10: defeated / kneeling
]

# Exact CSE2 ActNpc331 (bone), ActNpc332 (shockwave), ActNpc333 (lightning) in NpcSym.pbm.
PHASE1_EFFECTS = [
    (288, 80, 16, 16),   # 11: bone 0
    (304, 80, 16, 16),   # 12: bone 1
    (144, 96, 24, 24),   # 13: shockwave 0
    (168, 96, 24, 24),   # 14: shockwave 1
    (80, 120, 24, 24),   # 15: lightning bolt/marker
]

PALETTES_P1 = {
    2: np.array([[0, 0, 0], [0, 148, 0], [132, 156, 255], [255, 255, 255]], int),
    3: np.array([[0, 0, 0], [156, 82, 62], [255, 152, 21], [255, 255, 255]], int),
}
PALETTES_P2 = {
    2: np.array([[0, 0, 0], [37, 29, 66], [108, 98, 108], [255, 165, 37]], int),
    3: np.array([[0, 0, 0], [104, 16, 16], [200, 40, 32], [255, 165, 37]], int),
}
PALETTES_RGB = {k: [tuple(int(x) for x in c) for c in v] for k, v in PALETTES_P1.items()}


def quantize_ballos(rgb, is_effect=False, phase2=False):
    pals = PALETTES_P2 if phase2 else PALETTES_P1
    mask = rgb.sum(axis=2) > 0
    if phase2:
        cand = [3] if is_effect else [2]
    else:
        cand = [3] if is_effect else [2, 3]
    best = None
    for pal in cand:
        cols = pals[pal][1:]
        diff = ((rgb[:, :, None, :] - cols[None, None, :, :]) ** 2).sum(axis=3)
        idx = np.argmin(diff, axis=2) + 1
        err = np.where(mask, np.min(diff, axis=2), 0).sum()
        if best is None or err < best[0]:
            best = (err, pal, np.where(mask, idx, 0).astype('u1'))
    _, pal, px = best
    tile, flip = min(
        (v.tobytes(), flag)
        for v, flag in [(px, 0), (px[:, ::-1], 64), (px[::-1], 128), (px[::-1, ::-1], 192)]
    )
    return tile, pal | flip


def fit_ballos_tiles(frames, limit):
    """Deduplicate tiles across all 4 OAM flip orientations down to `limit`."""
    from collections import Counter
    counts = Counter(t for parts in frames.values() for t, *_ in parts)
    tiles = list(counts)
    ids = np.arange(len(tiles))
    if len(tiles) > limit:
        v = np.array([list(t) for t in tiles], int)
        variants = v.reshape(-1, 8, 8)
        errors = []
        for flip in range(4):
            other = variants[:, ::-1 if flip & 2 else 1, ::-1 if flip & 1 else 1].reshape(-1, 64)
            mask = ((v[:, None] != 0) != (other[None] != 0)).sum(2)
            error = ((v[:, None] - other[None]) ** 2).sum(2) + mask * 8
            errors.append(error)
        costs = np.min(errors, axis=0) * np.array(list(counts.values()))[:, None]
        np.fill_diagonal(costs, 10**9)
        swaps = {}
        active = set(range(len(tiles)))
        while len(active) > limit:
            a, b = np.unravel_index(costs.argmin(), costs.shape)
            a, b = int(a), int(b)
            ids[ids == a] = b
            flip_flag = 64 * int(np.argmin([e[a, b] for e in errors]))
            swaps[tiles[a]] = flip_flag
            active.remove(a)
            costs[a, :] = costs[:, a] = 10**9
        for k, parts in frames.items():
            frames[k] = [(t, p ^ swaps.get(t, 0), y, x) for t, p, y, x in parts]
    selected = sorted(set(ids))
    return [tiles[i] for i in selected], {t: selected.index(i) for t, i in zip(tiles, ids)}


def _max_row_sprites(packed):
    max_row = 0
    for parts in packed.values():
        rows = {}
        for _, _, y, _ in parts:
            for sy in range(y, y + 8):
                rows[sy] = rows.get(sy, 0) + 1
                if rows[sy] > max_row:
                    max_row = rows[sy]
    return max_row


def compile_phase1(tile_limit=96):
    """Compile all Ballos Phase 1 poses (NpcPriest.pbm) + projectiles (NpcSym.pbm)."""
    priest = Image.open(SOURCE.parent / 'Npc/NpcPriest.pbm').convert('RGB')
    sym = Image.open(SOURCE.parent / 'Npc/NpcSym.pbm').convert('RGB')
    raw_frames = {}
    for i, (u, v, w, h) in enumerate(PHASE1_POSES):
        rgb = np.array(priest.crop((u, v, u + w, v + h)), int)
        raw_frames[i] = sprite_choices(rgb, lambda sub: quantize_ballos(sub, False), h // 2) + \
            vertical_choices(rgb, lambda sub: quantize_ballos(sub, False), h // 2)
    for j, (u, v, w, h) in enumerate(PHASE1_EFFECTS):
        idx = len(PHASE1_POSES) + j
        rgb = np.array(sym.crop((u, v, u + w, v + h)), int)
        raw_frames[idx] = sprite_choices(rgb, lambda sub: quantize_ballos(sub, True), h // 2) + \
            vertical_choices(rgb, lambda sub: quantize_ballos(sub, True), h // 2)

    packed = dict(zip(raw_frames, pack_poses(list(raw_frames.values()))))
    chosen, ids = fit_ballos_tiles(packed, tile_limit)
    return chosen, ids, packed, _max_row_sprites(packed)


def compile_phase2_to_4(tile_limit=96):
    """Compile Ballos Phases 2-4 (48x48 giant head from NpcBallos.pbm + eyes/skulls/platforms/spikes/bats)."""
    ballos = Image.open(SOURCE.parent / 'Npc/NpcBallos.pbm').convert('RGB')
    sym = Image.open(SOURCE.parent / 'Npc/NpcSym.pbm').convert('RGB')
    dr = Image.open(SOURCE.parent / 'Npc/NpcDr.pbm').convert('RGB')
    raw_frames = {}

    # 0..3: 48x48 giant Ballos head (closed/open stone, closed/open crimson), <= 6 sprites/scanline.
    for i, (fx, fy, is_red) in enumerate([(0, 0, False), (120, 0, False), (0, 120, True), (120, 120, True)]):
        im = ballos.crop((fx, fy, fx + 120, fy + 120)).resize((48, 48), Image.Resampling.NEAREST)
        rgb = np.array(im, int)
        raw_frames[i] = sprite_choices(rgb, lambda sub, r=is_red: quantize_ballos(sub, r, True), 24) + \
            vertical_choices(rgb, lambda sub, r=is_red: quantize_ballos(sub, r, True), 24)

    # 4: ActNpc342 orbiting eye (40x40 -> 16x16)
    eye = np.array(ballos.crop((240, 48, 280, 88)).resize((16, 16), Image.Resampling.NEAREST), int)
    raw_frames[4] = sprite_choices(eye, lambda sub: quantize_ballos(sub, False, True), 8)

    # 5..6: ActNpc345 falling skull (16x16 x 2)
    for k, sx in enumerate((128, 144)):
        sk = np.array(sym.crop((sx, 176, sx + 16, 192)), int)
        raw_frames[5 + k] = sprite_choices(sk, lambda sub: quantize_ballos(sub, False, True), 8)

    # 7: ActNpc346 orbiting stone platform (32x16 -> 24x16)
    plat = np.array(ballos.crop((240, 0, 272, 16)).resize((24, 16), Image.Resampling.NEAREST), int)
    raw_frames[7] = sprite_choices(plat, lambda sub: quantize_ballos(sub, False, True), 8)

    # 8: ActNpc348 floor spikes (32x24 -> 16x16)
    spk = np.array(sym.crop((128, 152, 160, 176)).resize((16, 16), Image.Resampling.NEAREST), int)
    raw_frames[8] = sprite_choices(spk, lambda sub: quantize_ballos(sub, True, True), 8)

    # 9..10: ActNpc269 red bat (16x16 x 2)
    for k, bx in enumerate((232, 248)):
        bt = np.array(dr.crop((bx, 0, bx + 16, 16)), int)
        raw_frames[9 + k] = sprite_choices(bt, lambda sub: quantize_ballos(sub, True, True), 8)

    # 11: ActNpc146 lightning bolt (24x24 -> 16x24)
    bolt = np.array(sym.crop((80, 120, 104, 144)).resize((16, 24), Image.Resampling.NEAREST), int)
    raw_frames[11] = sprite_choices(bolt, lambda sub: quantize_ballos(sub, True, True), 12)

    packed = dict(zip(raw_frames, pack_poses(list(raw_frames.values()))))
    chosen, ids = fit_ballos_tiles(packed, tile_limit)
    return chosen, ids, packed, _max_row_sprites(packed)


def ballos_boss(emit):
    """Emit Ballos Phase 1 + Phases 2-4 CHR, overlay $03, and bank $4D sprite tables."""
    c1, id1, p1, _ = compile_phase1(80)
    c2, id2, p2, _ = compile_phase2_to_4(80)
    print(f'Ballos Phase 1: {len(c1)} tiles; Phase 2-4: {len(c2)} tiles')

    # Bank 41 ($29) overlay $03 at $B8D8: Phase 1 true NpcPriest palettes (green robe, periwinkle skin, gold/orange) + CHR $6F:$BB00 -> PPU $1A00.
    emit(41, 0xB8D8, [0x0F, 0x1A, 0x22, 0x30, 0x0F, 0x07, 0x27, 0x30, 0x6F, 80, 0x9B, 0x1A, 0xFF])
    chr1 = b''.join(encode(np.frombuffer(t, 'u1').reshape(8, 8)) for t in c1).ljust(80 * 16, b'\0')
    chr2 = b''.join(encode(np.frombuffer(t, 'u1').reshape(8, 8)) for t in c2).ljust(80 * 16, b'\0')
    emit(0x6F, 0xBB00, chr1)
    emit(0x63, 0xBB00, chr2)

    # Bank $4D sprite metadata pools (skipping $B800..$B81F, $BA00..$BA1F, $BC00..$BC3B, $BD00..$BD3B, $BE00..$BE17, $BF00..$BF17).
    pool_starts = [0xA500, 0xB730, 0xB820, 0xBA20, 0xBC3C, 0xBD3C, 0xBE18, 0xBF18]
    pools = [
        [0xA500, 0xA600], [0xB730, 0xB800],
        [0xB820, 0xBA00], [0xBA20, 0xBC00],
        [0xBC3C, 0xBD00], [0xBD3C, 0xBE00],
        [0xBE18, 0xBF00], [0xBF18, 0xC000],
    ]
    offsets = {}

    def put(table, index, values):
        data = bytes(v & 255 for v in values)
        if data not in offsets:
            for pool in pools:
                if pool[0] + len(data) <= pool[1]:
                    offsets[data] = pool[0]
                    emit(0x4D, pool[0], data)
                    pool[0] += len(data)
                    break
            else:
                raise AssertionError('Ballos sprite metadata overflow')
        addr = offsets[data]
        emit(0x4D, table + index, [addr & 255])
        emit(0x4D, table + index + (512 if table == 0xB800 else 256), [addr >> 8])

    # Emit Phase 1 sprite frames (sid 1..16) and Phase 2-4 frames (sid 17..28); sid 0 is MM4's null-frame sentinel.
    for raw_id, parts in p1.items():
        sid = 1 + raw_id
        flips = (0, 1) if raw_id < 11 else (0, 0)
        for fi, use_flip in enumerate(flips):
            put(0xBC00, 2 * sid + fi, [v for _, _, y, x in parts for v in (y, -8 - x if use_flip else x)])
        put(0xB800, sid, [len(parts) - 1, 2 * sid] + [v for t, p, _, _ in parts for v in (160 + id1[t], p)])
    for idx, parts in p2.items():
        sid = 17 + idx
        for fi in range(2):
            put(0xBC00, 2 * sid + fi, [v for _, _, y, x in parts for v in (y, x)])
        put(0xB800, sid, [len(parts) - 1, 2 * sid] + [v for t, p, _, _ in parts for v in (160 + id2[t], p)])

    # Animation table ($BE00/$BF00); anim $00 is MM4's no-draw sentinel, so start at $01.
    anims = {
        0x14: (10, [2, 3]),         # P1 hover
        0x01: (4, [4]),             # P1 prepare
        0x02: (2, [5, 6]),          # P1 dive down
        0x03: (2, [7, 8]),          # P1 horizontal rush
        0x04: (2, [9, 10]),         # P1 vertical rush up
        0x05: (4, [11]),            # P1 kneeling/defeat
        0x06: (4, [1]),             # P1 seated
        0x07: (3, [12, 13]),        # P1 bone (ActNpc331)
        0x08: (2, [14, 15]),        # P1 shockwave (ActNpc332)
        0x09: (2, [16]),            # P1 lightning (ActNpc333)
        0x0A: (4, [17]),            # P2/3 stone head closed
        0x0B: (4, [18]),            # P2/3 stone head open eyes
        0x0C: (4, [19]),            # P4 crimson head closed
        0x0D: (4, [20]),            # P4 crimson head open eyes
        0x0E: (4, [21]),            # P3 orbiting eye (ActNpc342)
        0x0F: (4, [22, 23]),        # P2/3/4 falling skull (ActNpc345)
        0x10: (4, [24]),            # P4 orbiting platform (ActNpc346)
        0x11: (4, [25]),            # P4 floor spike (ActNpc348)
        0x12: (3, [26, 27]),        # P4 red bat (ActNpc269)
        0x13: (2, [28]),            # P4 lightning bolt (ActNpc146)
    }
    for aid, (delay, seq) in anims.items():
        put(0xBE00, aid, [len(seq) - 1, delay] + seq)
    used = sum(p[0] - s for p, s in zip(pools, pool_starts))
    print(f'Ballos bank $4D metadata: {used} bytes across {len(pools)} pools')


def audit_phase2_to_4():
    """Audit NpcBallos.pbm 120x120 giant head frames for BG-layer CHR tile count."""
    sheet = Image.open(SOURCE.parent / 'Npc/NpcBallos.pbm').convert('RGB')
    unique_tiles = set()
    per_frame = []
    for fx, fy in [(0, 0), (120, 0), (0, 120), (120, 120)]:
        arr = np.array(sheet.crop((fx, fy, fx + 120, fy + 120)), int)
        frame_tiles = set()
        for y in range(0, 120, 8):
            for x in range(0, 120, 8):
                sub = arr[y:y + 8, x:x + 8]
                lum = sub.mean(axis=2)
                px = np.where(sub.sum(axis=2) == 0, 0, np.digitize(lum, [70, 135, 195])).astype('u1')
                frame_tiles.add(px.tobytes())
        per_frame.append(len(frame_tiles))
        unique_tiles.update(frame_tiles)
    return per_frame, len(unique_tiles)


def render_preview(out_path):
    chosen, ids, packed, max_row = compile_phase1()
    cols, cell = 4, 64
    rows = (len(packed) + cols - 1) // cols
    canvas = np.zeros((rows * cell, cols * cell, 3), dtype='u1')
    for idx, parts in packed.items():
        ox = (idx % cols) * cell + cell // 2
        oy = (idx // cols) * cell + cell // 2
        for tile_key, attr, dy, dx in parts:
            tile = np.frombuffer(chosen[ids[tile_key]], 'u1').reshape(8, 8)
            if attr & 64:
                tile = tile[:, ::-1]
            if attr & 128:
                tile = tile[::-1, :]
            pal = PALETTES_RGB[attr & 3]
            for py in range(8):
                for px in range(8):
                    c = tile[py, px]
                    if c:
                        ty, tx = oy + dy + py, ox + dx + px
                        if 0 <= ty < canvas.shape[0] and 0 <= tx < canvas.shape[1]:
                            canvas[ty, tx] = pal[c]
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(canvas).save(out_path)
    return len(chosen), max_row
