"""Compile Ballos: the humanoid (NpcPriest.pbm) and the stone head of phases 2-4 (NpcBallos.pbm), 80 tiles each.

Emits the overlay at $29:$B8D8, CHR at $6F:$BB00 and $63:$BB00, and the sprite metadata and tables in bank $4D.
Colours: source_palette.py BALLOS_P1 / BALLOS_P2 (hack/ballos.asm Ballos_P2Pal holds the second pair).
"""
from pathlib import Path
import numpy as np
from PIL import Image
from egg_corridor import SOURCE
from misery_stage import encode
from nes_palette import NES
from source_palette import BALLOS_P1, BALLOS_P2, best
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

# ActNpc331 (bone, NpcPriest), 332 (shockwave) and 333/146 (lightning): the last two are on the Caret sheet.
PHASE1_EFFECTS = [
    ('Npc/NpcPriest', 288, 80, 16, 16),   # 11: bone 0
    ('Npc/NpcPriest', 304, 80, 16, 16),   # 12: bone 1
    ('Caret', 144, 96, 24, 24),           # 13: shockwave 0
    ('Caret', 192, 96, 24, 24),           # 14: shockwave 1
    ('Caret', 288, 172, 16, 24),          # 15: falling lightning
]
BALLOS = {1: BALLOS_P1, 2: BALLOS_P2}      # source_palette.py; the ROM's copy of the second pair: Ballos_P2Pal


def sheet(name):
    return Image.open(SOURCE.parent / f'{name}.pbm').convert('RGB')


def quantize_ballos(rgb, form=1, stone=False):
    options = (0, 1)
    if stone:                               # a gold tile of the head stays gold beside an eye, a tooth or a wound
        r, g, b = rgb.transpose(2, 0, 1)
        vivid = ((r > 48) & (r > 2 * g + 18)) | ((b > 110) & (b > r)) | (b > 185)
        options = (int(vivid.sum() * 4 >= (rgb.max(axis=2) > 0).sum()),)
    pal, px = best(BALLOS[form], rgb, options)
    tile, flip = min(
        (v.tobytes(), flag)
        for v, flag in [(px, 0), (px[:, ::-1], 64), (px[::-1], 128), (px[::-1, ::-1], 192)]
    )
    return tile, 2 + pal | flip


def choices(rgb, form, stone=False):
    quantize = lambda sub: quantize_ballos(sub, form, stone)
    anchor = rgb.shape[0] // 2
    return sprite_choices(rgb, quantize, anchor) + vertical_choices(rgb, quantize, anchor)


def shrink(image, size):
    """Average the source pixels under each target pixel; the outline stays the nearest source pixel's."""
    out = np.array(image.resize((size, size), Image.Resampling.BOX), int)
    out[np.array(image.resize((size, size), Image.Resampling.NEAREST)).max(axis=2) == 0] = 0
    return out


def head(sheet_, top, closed):
    """The 120x120 body, with the two eyelids of BossBallos.cpp's ActBossChar_Eye for the closed state."""
    body = sheet_.crop((0, top, 120, top + 120))
    if closed:
        px = np.array(body)
        for x, u in ((24, 272), (72, 296)):
            lid = np.array(sheet_.crop((u, 0, u + 24, 16)))
            px[16:32, x:x + 24] = np.where(lid.max(axis=2, keepdims=True) > 0, lid, px[16:32, x:x + 24])
        body = Image.fromarray(px)
    return shrink(body, 48)


def fit_ballos_tiles(frames, limit, protected=()):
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
        fixed = {p[0] for i in protected for p in frames[i]}
        costs[[t in fixed for t in tiles]] = 10**9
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
    """Compile all Ballos Phase 1 poses (NpcPriest.pbm) + projectiles."""
    raw_frames = {}
    for i, (name, u, v, w, h) in enumerate([('Npc/NpcPriest', *pose) for pose in PHASE1_POSES] + PHASE1_EFFECTS):
        raw_frames[i] = choices(np.array(sheet(name).crop((u, v, u + w, v + h)), int), 1)
    packed = dict(zip(raw_frames, pack_poses(list(raw_frames.values()))))
    chosen, ids = fit_ballos_tiles(packed, tile_limit)
    return chosen, ids, packed, _max_row_sprites(packed)


def compile_phase2_to_4(tile_limit=96):
    """Compile Ballos Phases 2-4 (48x48 giant head from NpcBallos.pbm + eyes/skulls/platforms/spikes/bats)."""
    ballos, hell, dr, caret = map(sheet, ('Npc/NpcBallos', 'Stage/PrtHell', 'Npc/NpcDr', 'Caret'))
    # 0..3: head whole, closed/open eyes, then wounded (phase 4) closed/open; the sheet's red copies are damage flashes.
    images = [head(ballos, top, closed) for top in (0, 120) for closed in (True, False)]
    # 4: ActNpc342 orbiting eye (40x40 -> 16x16)
    images.append(shrink(ballos.crop((240, 48, 280, 88)), 16))
    # 5..6: ActNpc345 falling skull
    images += [np.array(hell.crop((x, 176, x + 16, 192)), int) for x in (128, 144)]
    # 7: ActNpc346 platform, both ends of its 32 pixels
    images.append(np.concatenate([np.array(ballos.crop((x, 0, x + 12, 16)), int) for x in (240, 260)], axis=1))
    # 8: ActNpc348 floor spikes: the shorter pair, two plain rows of its shafts left out to fit 16x16 (four sprites)
    images.append(np.concatenate([np.array(hell.crop((176, y, 192, y + 8)), int) for y in (158, 168)]))
    # 9..10: ActNpc269 red bat
    images += [np.array(dr.crop((x, 0, x + 16, 16)), int) for x in (232, 248)]
    # 11: ActNpc146 falling lightning
    images.append(np.array(caret.crop((288, 172, 304, 196)), int))
    raw_frames = {i: choices(im, 2, stone=i < 4) for i, im in enumerate(images)}
    packed = dict(zip(raw_frames, pack_poses(list(raw_frames.values()))))
    chosen, ids = fit_ballos_tiles(packed, tile_limit, (0, 1))
    return chosen, ids, packed, _max_row_sprites(packed)


def ballos_boss(emit):
    """Emit Ballos Phase 1 + Phases 2-4 CHR, overlay $03, and bank $4D sprite tables."""
    c1, id1, p1, _ = compile_phase1(80)
    c2, id2, p2, _ = compile_phase2_to_4(80)
    print(f'Ballos Phase 1: {len(c1)} tiles; Phase 2-4: {len(c2)} tiles')

    # Bank 41 ($29) overlay $03 at $B8D8: Phase 1 true NpcPriest palettes (green robe, periwinkle skin, gold/orange) + CHR $6F:$BB00 -> PPU $1A00.
    emit(41, 0xB8D8, [*BALLOS_P1[0].nes, *BALLOS_P1[1].nes, 0x6F, 80, 0x9B, 0x1A, 0xFF])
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
            pal = [NES[c] for c in BALLOS_P1[(attr & 3) - 2].nes]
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
