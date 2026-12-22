"""Build CSE2 layouts & Cave Story encounters for Doctor stages 2, 3, and 4.

Keeps each stage's native MM4 boss arena, boss spawns, boss room overlays, and
shutter heights intact while replacing the pre-boss stage with authentic CSE2
maps (Priso2 Last Cave Hidden, Blcny1 Balcony, Hell2+Hell3 Blood Stained
Sanctuary) populated with shared Egg_Actor ($89) Cave Story enemies.
"""
import struct
from pathlib import Path
import numpy as np
from PIL import Image
from misery_stage import encode
from nes_palette import NES
from egg_corridor import representatives
from test_egg_corridor import reachable

SOURCE = Path('CSE2/game_english/data/Stage')

# Shared Cave Story enemy sprite palettes (loaded in bank $28 for all Doctor stages).
ENEMY_PALS = [0x0F, 0x0C, 0x1C, 0x30, 0x0F, 0x17, 0x27, 0x38]

# Ridged shutter halves (same visual style as Doctor 1).
SHUTTER_HALF = np.array([[int(c) for c in row] for row in (
    "13333333", "13222222", "13111111", "13222222",
    "13222222", "13111111", "13222222", "10000000")])


def load_pxm(name):
    raw = (SOURCE / name).read_bytes()
    w, h = struct.unpack('<HH', raw[4:8])
    return np.frombuffer(raw[8:], dtype=np.uint8).reshape(h, w)


def cse2_kind(attr_byte):
    """Map a CSE2 .pxa attribute byte to an MM4 metatile kind (0 air, 1 solid, 3 spike)."""
    if attr_byte in (0x41, 0x43, 0x44, 0x54, 0x55, 0x56, 0x57, 0x74, 0x75, 0x76, 0x77):
        return 1
    if attr_byte in (0x42, 0x62):
        return 3
    return 0


LAVA = (0x07, 0x08, 0x09, 0x0A, 0x17, 0x18)     # PrtJail


def sink_lava(grid, attr):
    """Lower lava that is flush with the floor by one tile (2026-12-22).

    MM4 kills on the first pixel of foot contact, so a flush pit of N tiles needs a jump of
    16N + 14 px; Mega Man's longest is 54, and the original pits are made for Cave Story's
    Booster. One tile down, a pit is like any MM4 pit: he can stand over its edge.
    """
    kind = np.vectorize(lambda t: cse2_kind(attr[t]) if t < 256 else 1)(grid)
    for y in range(1, 14):
        x = 0
        while x < grid.shape[1]:
            a = x
            while x < grid.shape[1] and grid[y, x] in LAVA and kind[y - 1, x] == 0:
                x += 1
            if x == a:
                x += 1
                continue
            flush = [c for c in (a - 1, x) if 0 <= c < grid.shape[1] and kind[y, c] == 1 and kind[y - 1, c] == 0]
            if flush:
                grid[y + 1, a:x] = grid[y, a:x]
                grid[y, a:x] = 0
                kind[y, a:x] = 0


def vanilla_spawns(s, min_screen):
    """Return vanilla spawn tuples (screen, x, y, map_id) for screens >= min_screen."""
    out = []
    for i in range(128):
        scr = s[0x1100 + i]
        if scr == 255:
            break
        if scr >= min_screen:
            out.append((int(scr), int(s[0x1180 + i]), int(s[0x1200 + i]), int(s[0x1280 + i])))
    return out


def snap_ground_y(terrain, mx, my, sp):
    """Return exact spawn Y so ground enemies' feet sit pixel-exact on the floor below (mx, my)."""
    half_h = {0: 20, 1: 8, 4: 20}.get(sp)
    if half_h is None:
        return my * 16 + 8
    fy = my
    while fy < 15 and terrain.get((mx, fy), 1) == 0:
        fy += 1
    return fy * 16 - half_h


def emit_spawns(emit, bank, custom, boss):
    """Merge custom Egg_Actor spawns with untouched vanilla boss spawns."""
    records = sorted(custom) + sorted(boss)
    assert len(records) < 128, (bank, len(records))
    for i in range(4):
        emit(bank, 0xB100 + i * 128, [e[i] for e in records] + [255] * (128 - len(records)))
    emit(bank, 0xB300, [sum(e[0] < s for e in records) for s in range(48)])


def pack_stage(emit, stage, s, chrdata, palettes, name, grid, boss_pages,
               attr, solid_tile, bg_tile, clouds=None, bg_fn=None):
    """Pack custom pre-boss CSE2 screens + reskinned native boss screens into 1-byte blocks."""
    bank = 32 + stage
    art = np.asarray(Image.open(SOURCE / f'Prt{name}.pbm').convert('RGB'), dtype=int)
    table = bytearray(s[:1280])

    # Preserve native special tiles (ladders, spikes, teleporters, shutters).
    special = {m for m in range(256) if (s[1024 + m] >> 4) > 1 or m >= 253}
    reserved = {s[m + q * 256] for m in special for q in range(4)}

    # Draw ridged shutter halves into tile 255's CHR patterns (if 255 uses 2 distinct tiles).
    shutter_chr = sorted({s[255 + q * 256] for q in range(4)})
    if len(shutter_chr) == 2:
        for t, half in zip(shutter_chr, (SHUTTER_HALF, SHUTTER_HALF[:, ::-1])):
            chrdata[t * 16:t * 16 + 16] = encode(half)

    # Decode native boss pages (keeping all special tiles and exact solid/air geometry).
    pre_screens = grid.shape[1] // 16
    total_screens = pre_screens + len(boss_pages)
    boss_grids = []
    for p in boss_pages:
        g = np.zeros((16, 16), dtype=int)
        for i in range(64):
            b = s[0x900 + 64 * p + i]
            for q in range(4):
                g[i // 8 * 2 + q // 2, i % 8 * 2 + q % 2] = s[1280 + 4 * b + q]
        boss_grids.append(g)

    # Quantize every unique (cse2_tile, kind) used in custom screens + boss reskins.
    free_meta = iter(sorted(set(range(253)) - special))
    meta_map = {}  # (source_id, kind) -> metatile_id
    sky_map = {}   # (pixels_bytes, kind) -> metatile_id
    tiles = {}     # (metatile_id, q) -> 64-byte palette-index pattern
    meta_rgb = {}  # metatile_id -> mean RGB vector for block deduplication

    def get_meta(src_id, kind):
        key = (int(src_id), int(kind))
        if key in meta_map:
            return meta_map[key]
        if src_id >= 256 and clouds is not None:
            cy, cx = divmod(src_id - 256, 16)
            light = clouds[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16].mean(axis=2)
            pixels = np.digitize(light, [115, 150, 190]).astype(np.uint8)
            skey = (pixels.tobytes(), int(kind))
            if skey in sky_map:
                m = meta_map[key] = sky_map[skey]
                return m
            m = meta_map[key] = sky_map[skey] = next(free_meta)
            pal = 2
            meta_rgb[m] = np.array([NES[palettes[pal][p]] for p in pixels.flat], dtype=int).mean(axis=0)
        else:
            m = meta_map[key] = next(free_meta)
            y, x = divmod(src_id, 16)
            rgb = art[16 * y:16 * y + 16, 16 * x:16 * x + 16]
            options = [3] if kind == 3 else ([0, 1] if kind == 1 else [0, 1, 2])
            best = None
            for p in options:
                cols = np.array([NES[c] for c in palettes[p]], dtype=int)
                err = ((rgb[:, :, None, :] - cols) ** 2).sum(axis=3)
                score = int(err.min(axis=2).sum())
                if best is None or score < best[0]:
                    best = (score, p, err.argmin(axis=2).astype(np.uint8))
            _, pal, pixels = best
            if name == 'Jail' and kind == 1 and pal == 0:
                pixels = np.digitize(rgb.mean(axis=2), [6, 26, 65]).astype(np.uint8)
            meta_rgb[m] = rgb.mean(axis=(0, 1))
        table[1024 + m] = (kind << 4) | pal
        for q in range(4):
            r, c = (q // 2) * 8, (q % 2) * 8
            tiles[m, q] = bytes(pixels[r:r + 8, c:c + 8].astype('u1'))
        return m

    # Convert custom pre-boss grid to metatile IDs.
    full_meta = np.zeros((16, total_screens * 16), dtype=np.uint8)
    for y in range(16):
        for x in range(pre_screens * 16):
            t = int(grid[y, x])
            if t == 255:
                full_meta[y, x] = 255
            elif t >= 512:
                om = t - 512
                full_meta[y, x] = om
                table[1024 + om] = s[1024 + om] | 1  # cool grey/silver ladder palette
            elif t >= 256:
                full_meta[y, x] = get_meta(t, 0)
            else:
                k = cse2_kind(attr[t])
                if t == 0 and bg_fn is not None:
                    full_meta[y, x] = get_meta(bg_fn(x % 16, y), 0)
                else:
                    full_meta[y, x] = get_meta(t, k)

    # Convert boss pages (preserve all special tiles & exact collision kinds).
    for bi, g in enumerate(boss_grids):
        page = pre_screens + bi
        for y in range(16):
            for x in range(16):
                om = int(g[y, x])
                if om in special:
                    full_meta[y, page * 16 + x] = om
                    table[1024 + om] = s[1024 + om] | 3
                else:
                    okind = s[1024 + om] >> 4
                    assert okind in (0, 1), (stage, page, x, y, om, okind)
                    if okind == 1:
                        src = solid_tile(x, y)
                    else:
                        src = bg_tile(x, y)
                    full_meta[y, page * 16 + x] = get_meta(src, okind)

    # Pack 8x8 CHR patterns into available non-reserved slots.
    slots = sorted(set(range(256)) - reserved)
    patterns = list(tiles.values())
    unique_pats = list(dict.fromkeys(patterns))
    if len(unique_pats) <= len(slots):
        chosen = unique_pats
        pat_ids = {p: i for i, p in enumerate(unique_pats)}
    else:
        vectors = np.array([list(t) for t in unique_pats], dtype=int)
        groups = np.zeros(len(vectors), dtype=int)
        chosen, pat_ids = representatives(patterns, groups, vectors, len(slots))
    for t_slot, data in zip(slots, chosen):
        chrdata[t_slot * 16:t_slot * 16 + 16] = encode(np.frombuffer(data, dtype='u1').reshape(8, 8))
    for (m, q), data in tiles.items():
        table[m + 256 * q] = slots[pat_ids[data]]

    # Build 2x2 blocks and pack to <= 256 while preserving exact collision & special tiles.
    blocks = [tuple(int(t) for t in full_meta[y:y + 2, x:x + 2].flat)
              for page in range(total_screens)
              for y in range(0, 16, 2)
              for x in range(16 * page, 16 * page + 16, 2)]
    unique_blocks = list(dict.fromkeys(blocks))
    if len(unique_blocks) <= 256:
        chosen_blocks = unique_blocks
        block_ids = {b: i for i, b in enumerate(unique_blocks)}
    else:
        # Group by exact 2x2 collision signature; protect any block containing a special tile.
        sig_to_gid = {}
        groups = []
        vectors = []
        next_gid = 1
        for b in unique_blocks:
            if any(m in special for m in b):
                gid = next_gid
                next_gid += 1
            else:
                sig = tuple(table[1024 + m] >> 4 for m in b)
                if sig not in sig_to_gid:
                    sig_to_gid[sig] = next_gid
                    next_gid += 1
                gid = sig_to_gid[sig]
            groups.append(gid)
            vec = np.concatenate([meta_rgb.get(m, np.zeros(3)) for m in b])
            vectors.append(vec)
        chosen_blocks, block_ids = representatives(
            blocks, np.array(groups, dtype=int), np.array(vectors, dtype=int), 256)
    layout = [block_ids[b] for b in blocks]

    # Verify 100% collision fidelity and special tile preservation.
    for idx, (orig_b, packed_id) in enumerate(zip(blocks, layout)):
        pb = chosen_blocks[packed_id]
        for om, pm in zip(orig_b, pb):
            if om in special:
                assert pm == om, (name, idx, om, pm)
            assert (table[1024 + om] >> 4) == (table[1024 + pm] >> 4), (name, idx, om, pm)

    emit(bank, 0xA000, table + bytes(m for b in chosen_blocks for m in b))
    emit(bank, 0xA900, layout)
    print(f'{name}: {len(chosen)}/{len(slots)} CHR, {len(chosen_blocks)}/256 blocks, {total_screens} screens')

    # Return decoded terrain dict {(x, y): kind} for reachability checks.
    terrain = {}
    for page in range(total_screens):
        for bi in range(64):
            b = chosen_blocks[layout[page * 64 + bi]]
            for q in range(4):
                x = page * 16 + (bi % 8) * 2 + (q % 2)
                y = (bi // 8) * 2 + (q // 2)
                if y < 15:
                    terrain[x, y] = table[1024 + b[q]] >> 4
    return terrain


JAIL_ENEMY_PALS = [0x0F, 0x06, 0x16, 0x30, 0x0F, 0x16, 0x27, 0x38]


def build_last_cave(emit, s, chrdata, palettes):
    """Doctor 2 (Stage 13, bank $2D): Last Cave (Hidden) from Priso2.pxm + Red Ogre arena.

    Follows Priso2's 4-tier cavern climb using native MM4 vertical ladder transitions
    ($25 -> $A4 -> $A3 -> $B4 -> $30 -> $30), keeping authentic midnight-indigo rock,
    glowing red lava, Red Critters/Presses/Lava Drips, and Priso2's actual Red Ogre arena.
    """
    priso = load_pxm('Priso2.pxm')
    attr = (SOURCE / 'Jail.pxa').read_bytes()
    solid = 0x01      # PrtJail solid rock top
    fill = 0x03       # PrtJail solid rock body
    ladder = 512 + 24 # Stage 13 native ladder metatile (24, kind 2)
    ladder_top = 512 + 16   # its top rung (kind 4): without it Mega Man falls back into the ladder

    # All 22 screens (0..21) built directly from Priso2.pxm, including boss airlock & Red Ogre arena.
    grid = np.full((16, 22 * 16), fill, dtype=np.uint16)

    # Room 0 (screens 0..5, cols 0..95, $25): Priso2 Bottom Cavern (y=45..59, x=0..95)
    grid[:15, 0:96] = priso[45:60, 0:96]
    # Room 1 (screens 6..10, cols 96..175, $A4): Priso2 Tier 3 (y=30..44, x=16..95)
    grid[:15, 96:176] = priso[30:45, 16:96]
    # Room 2 (screens 11..14, cols 176..239, $A3): Priso2 Tier 2 (y=15..29, x=32..95)
    grid[:15, 176:240] = priso[15:30, 32:96]
    # Room 3 (screens 15..19, cols 240..319, $B4): Priso2 Top Tier + Press Gauntlet (y=0..14, x=0..79)
    grid[:15, 240:320] = priso[0:15, 0:80]

    # --- Room 0 (cols 0..95): Entrance + lava hops + right vertical ladder shaft (col 92) ---
    grid[0:10, 2:10] = 0
    grid[10, 1:16] = solid
    grid[11:15, 1:16] = fill
    grid[:, 0] = fill
    # Creative Mega Man stone pillars across Booster-wide lava pits
    for x in (36, 37, 39, 40, 48, 49, 83, 84):
        grid[10, x] = solid
        grid[11:15, x] = fill
    # Clear low ceiling spikes over jumps (keep full sliding/jumping headroom)
    for x0, x1, y0, y1 in [(20, 95, 5, 9), (74, 95, 5, 10)]:
        for y in range(y0, y1):
            for x in range(x0, x1):
                if cse2_kind(attr[int(grid[y, x])]) != 0:
                    grid[y, x] = 0
    # Right vertical climb shaft at scr 5 col 12 (col 92): ladder from floor y=10 straight up to y=0
    grid[0:10, 91:95] = 0
    grid[0:10, 92] = ladder
    grid[10, 89:95] = solid
    grid[11:15, 89:95] = fill
    grid[:, 95] = fill

    # --- Room 1 (cols 96..175): Enter via ladder at scr 6 col 12 (col 108) -> climb at scr 10 col 12 (col 172) ---
    grid[:, 96] = fill
    # Entry shaft from below at col 108 (scr 6 col 12)
    grid[5:10, 100:115] = 0
    grid[10, 97:115] = solid
    grid[11:15, 97:115] = fill
    grid[10:15, 108] = ladder
    grid[10, 108] = ladder_top
    # Clear low overhead spikes and bridge Booster-wide lava pits in Tier 3
    for y in range(5, 10):
        for x in range(110, 174):
            if cse2_kind(attr[int(grid[y, x])]) != 0:
                grid[y, x] = 0
    for x in (118, 119, 122, 123, 126, 127, 130, 131, 134, 135, 138, 139, 141, 142, 145, 146, 149, 150, 153, 154, 157, 158, 163, 164):
        grid[10, x] = solid
        grid[11:15, x] = fill
    # Right vertical climb shaft at scr 10 col 12 (col 172)
    grid[0:10, 170:175] = 0
    grid[0:10, 172] = ladder
    grid[10, 166:175] = solid
    grid[11:15, 166:175] = fill
    grid[:, 175] = fill

    # --- Room 2 (cols 176..239): Enter via ladder at scr 11 col 12 (col 188) -> climb at scr 14 col 12 (col 236) ---
    grid[:, 176] = fill
    # Entry shaft from below at col 188 (scr 11 col 12)
    grid[5:10, 180:194] = 0
    grid[10, 177:194] = solid
    grid[11:15, 177:194] = fill
    grid[10:15, 188] = ladder
    grid[10, 188] = ladder_top
    # Clear low overhead spikes & bridge Tier 2 lava pits
    for y in range(5, 10):
        for x in range(190, 238):
            if cse2_kind(attr[int(grid[y, x])]) != 0:
                grid[y, x] = 0
    for x in (196, 197, 202, 203, 208, 209, 215, 216, 219, 220, 222, 223, 226, 227, 228, 229):
        grid[10, x] = solid
        grid[11:15, x] = fill
    # Right vertical climb shaft at scr 14 col 12 (col 236)
    grid[0:10, 234:239] = 0
    grid[0:10, 236] = ladder
    grid[10, 230:239] = solid
    grid[11:15, 230:239] = fill
    grid[:, 239] = fill

    # --- Room 3 (cols 240..319): Top Tier Press Gauntlet -> Shutter at scr 19 col 15 (col 319) ---
    grid[:, 240] = fill
    # Entry shaft from below at col 252 (scr 15 col 12)
    grid[4:9, 244:258] = 0
    grid[9, 241:258] = solid
    grid[10:15, 241:258] = fill
    grid[9:15, 252] = ladder
    grid[9, 252] = ladder_top
    # Open Top Tier Press corridor cleanly with comfortable headroom
    for y in range(5, 9):
        for x in range(254, 306):
            if cse2_kind(attr[int(grid[y, x])]) != 0:
                grid[y, x] = 0
    for x in (259, 260, 265, 266, 272, 273, 278, 279, 284, 285, 290, 291, 296, 297, 302, 303):
        grid[9, x] = solid
        grid[10:15, x] = fill
    # Descending approach to boss airlock shutter at col 319 (rows 8..11, floor 12)
    for x in range(306, 320):
        floor = min(12, 9 + (x - 306) // 3)
        grid[4:floor, x] = 0
        grid[floor, x] = solid
        grid[floor + 1:15, x] = fill
    grid[4:8, 319] = fill
    grid[7, 319] = solid
    grid[8:12, 319] = 255

    # --- Room 4 (screen 20, cols 320..335, $30, overlay $40): Boss airlock corridor ---
    grid[:, 320:336] = fill
    grid[5:12, 320:335] = 0
    grid[12, 320:336] = solid
    grid[8:12, 335] = 255

    # --- Room 5 (screen 21, cols 336..351, $30): Actual Priso2 Red Ogre Arena (Priso2[0:15, 70:86]) ---
    grid[:15, 336:352] = priso[0:15, 70:86]
    # Ensure clean arched ceiling, open arena combat space (rows 4..11), and flat floor at row 12
    grid[0:3, 336:352] = fill
    grid[4:12, 337:351] = 0
    grid[4:8, 336] = fill
    grid[8:12, 336] = 0
    grid[:, 351] = fill
    grid[12, 336:352] = solid
    grid[13:15, 336:352] = fill

    # A pillar one tile wide between two spikes cannot be landed on: clear the near one.
    grid[9, 56] = 0
    sink_lava(grid, attr)

    terrain = pack_stage(
        emit, 13, s, chrdata, palettes, 'Jail', grid, [], attr,
        solid_tile=lambda x, y: 0x01 if y == 12 else 0x03 + (x % 2) + 16 * (y % 2),
        bg_tile=lambda x, y: 0)

    # Verify every tier is 100% traversable with Mega Man's normal jump!
    assert reachable(terrain, (4, 10), (91, 10)), 'Doctor 2 Room 0 -> ladder unreachable'
    assert reachable(terrain, (109, 10), (171, 10)), 'Doctor 2 Room 1 -> ladder unreachable'
    assert reachable(terrain, (189, 10), (235, 10)), 'Doctor 2 Room 2 -> ladder unreachable'
    assert reachable(terrain, (253, 9), (318, 12)), 'Doctor 2 Room 3 -> shutter unreachable'

    # Room table: 4 vertical-climbing Last Cave tiers + airlock (overlay $40) + Red Ogre arena.
    emit(45, 0xB530, [0x25, 0xA4, 0xA3, 0xB4, 0x30, 0x30])
    emit(45, 0xB540, [255])
    emit(45, 0xB550, [0, 0, 0, 0, 0, 0])
    emit(45, 0xB560, [0, 0, 0, 0, 0x40, 0])

    # Checkpoint 1: trigger at screen 11 (Room 2 start), respawn safely at screen 11.
    emit(62, 0xC8A5, [11])
    emit(62, 0xC913, [11, 2, 0, 0])

    # Populate authentic Last Cave enemies (Red Critters, Presses, Lava Drips, Red Bats)
    # + Red Ogre boss ($6C -> object $A6 -> RedOgre_Init) on screen 21!
    npc_to_sp = {241: 1, 246: 3, 245: 2, 243: 6}
    custom = []
    pxe = (SOURCE / 'Priso2.pxe').read_bytes()
    for x, y, flag, ev, npc, bits in struct.iter_unpack('<6H', pxe[8:]):
        if npc not in npc_to_sp:
            continue
        sp = npc_to_sp[npc]
        if 45 <= y < 60 and x < 96:
            mx, my = x, y - 45
        elif 30 <= y < 45 and 16 <= x < 96:
            mx, my = 96 + (x - 16), y - 30
        elif 15 <= y < 30 and 32 <= x < 96:
            mx, my = 176 + (x - 32), y - 15
        elif 0 <= y < 15 and x < 80:
            mx, my = 240 + x, y
        else:
            continue
        if mx < 12 or mx >= 312 or my < 2 or my > 11:
            continue
        # Keep ladder shafts clear of enemies
        if any(abs(mx - lx) <= 2 for lx in (92, 108, 172, 188, 236, 252)):
            continue
        if terrain.get((mx, my), 1) != 0:
            continue
        tag = sp | (8 if (bits & 0x1000) else 0)
        if sp in (0, 1, 4):     # ground enemies: the nearest column with a floor, not lava
            floor = lambda c: next((terrain[c, y] for y in range(my, 15) if terrain.get((c, y), 1)), 1)
            mx = next((c for d in (0, 1, -1, 2, -2, 3, -3) for c in (mx + d,)
                       if terrain.get((c, my), 1) == 0 and floor(c) == 1), None)
            if mx is None:
                continue
        sy = snap_ground_y(terrain, mx, my, sp)
        custom.append((mx // 16, 16 * (mx % 16) + tag, sy, 0x89))
    custom = custom[:48]
    # Screen 21: Red Ogre boss ($6C)
    boss = [(21, 192, 172, 0x6C)]
    emit_spawns(emit, 45, custom, boss)


def red_ogre(emit):
    """Pack 1-to-1 NpcRed.pbm sprites & colors for Doctor 2 Red Ogre (ActNpc276 & ActNpc277).

    Tightly aligns each combat frame and 16x16 scythe blade so Red Ogre + 2 simultaneous
    projectiles stay <= 7 sprites/scanline (avoiding NES 8-sprite scanline dropout), and
    packs all 7 combat poses + 3 scythe frames globally into 96 CHR tiles via representatives().
    """
    arr = np.asarray(Image.open(SOURCE.parent / 'Npc/NpcRed.pbm').convert('RGB'), dtype=int)
    pal2 = np.array([NES[c] for c in (0x0F, 0x06, 0x16, 0x27)], dtype=int)
    pal3 = np.array([NES[c] for c in (0x0F, 0x0B, 0x1B, 0x30)], dtype=int)

    # Split metadata cleanly across bank $5D's free blocks (frame IDs only use <= $64).
    blocks = [
        [0xA61D, 0xA800, bytearray()],
        [0xB6DC, 0xB800, bytearray()],
        [0xB870, 0xBA00, bytearray()],
        [0xBA70, 0xBC00, bytearray()],
    ]
    seen_rec = {}

    def put(table, key, values):
        raw = bytes(v & 255 for v in values)
        if raw in seen_rec:
            address = seen_rec[raw]
        else:
            address = None
            for blk in blocks:
                if blk[0] + len(blk[2]) + len(raw) <= blk[1]:
                    address = blk[0] + len(blk[2])
                    blk[2].extend(raw)
                    break
            assert address is not None, f'Bank $5D metadata full ({len(raw)}B needed)'
            seen_rec[raw] = address
        emit(0x5D, table + key, [address & 255])
        emit(0x5D, table + key + (512 if table == 0xB800 else 256), [address >> 8])

    def quant_tile(sub):
        mask = sub.max(2) == 0
        fg = sub[~mask]
        e2 = ((fg[:, None, :] - pal2[1:]) ** 2).sum(axis=2).min(axis=1).sum()
        e3 = ((fg[:, None, :] - pal3[1:]) ** 2).sum(axis=2).min(axis=1).sum()
        pidx = 2 if e2 <= e3 else 3
        cols = pal2 if pidx == 2 else pal3
        d = ((sub[:, :, None, :] - cols[1:]) ** 2).sum(axis=3).argmin(axis=2) + 1
        px = np.where(mask, 0, d).astype(np.uint8)
        return bytes(px.flat), pidx

    # First pass: collect raw 8x8 tiles for all 7 active combat poses + 3 tight 16x16 scythes.
    raw_frames = {}  # sid -> list of (px_bytes, pidx, dy, dx)
    all_tiles = []
    protected_tiles = set()

    # 8 active Red Ogre poses (0,1,2,3,4,5,6,7); tight x0 keeps torso <= 3 sprites wide!
    active_poses = [0, 1, 2, 3, 4, 5, 6, 7]
    for idx in active_poses:
        frame = arr[64:104, 32 * idx:32 * idx + 32]
        ys, xs = np.where(frame.max(2) > 0)
        x0 = min(int(xs.min()), 8)
        y0 = int(ys.min())
        parts = []
        for y in range(y0, int(ys.max()) + 1, 8):
            for x in range(x0, int(xs.max()) + 1, 8):
                sub = np.zeros((8, 8, 3), dtype=int)
                h = min(8, 40 - y)
                w = min(8, 32 - x)
                sub[:h, :w] = frame[y:y + h, x:x + w]
                if (sub.max(2) > 0).any():
                    px_b, pidx = quant_tile(sub)
                    parts.append((px_b, pidx, y - 20, x - 16))
                    all_tiles.append(px_b)
        raw_frames[0x59 + idx] = parts

    # 3 spinning scythe projectile frames (ActNpc277), tight 16x16 around visual center -> 2 sprites wide!
    for i in range(3):
        frame = arr[0:24, 128 + 24 * i:152 + 24 * i]
        ys, xs = np.where(frame.max(2) > 0)
        cx = max(0, min(8, (int(xs.min()) + int(xs.max()) + 1) // 2 - 8))
        cy = max(0, min(8, (int(ys.min()) + int(ys.max()) + 1) // 2 - 8))
        crop = frame[cy:cy + 16, cx:cx + 16]
        parts = []
        for y in range(0, 16, 8):
            for x in range(0, 16, 8):
                sub = crop[y:y + 8, x:x + 8]
                if (sub.max(2) > 0).any():
                    px_b, pidx = quant_tile(sub)
                    parts.append((px_b, pidx, y - 8, x - 8))
                    all_tiles.append(px_b)
                    protected_tiles.add(px_b)
        raw_frames[0x62 + i] = parts

    # Global weighted farthest-first packing into 96 CHR tiles (protecting all 12 scythe tiles!).
    unique_tiles = list(dict.fromkeys(all_tiles))
    if len(unique_tiles) <= 96:
        chosen = unique_tiles
        tile_ids = {t: i for i, t in enumerate(unique_tiles)}
    else:
        vectors = np.array([list(t) for t in unique_tiles], dtype=int)
        groups = np.zeros(len(unique_tiles), dtype=int)
        for i, t in enumerate(unique_tiles):
            if t in protected_tiles:
                groups[i] = i + 1
        chosen, tile_ids = representatives(all_tiles, groups, vectors, 96)

    chr_bytes = b''.join(encode(np.frombuffer(t, dtype='u1').reshape(8, 8)) for t in chosen)

    # Emit sprite metadata for active combat frames + scythes (1-to-1 idle 20f breathing & 1f scythe spin).
    for sid, parts in raw_frames.items():
        for flip in range(2):
            put(0xBC00, 2 * sid + flip, [v for _, _, y, x in parts for v in (y, -8 - x if flip else x)])
        put(0xB800, sid, [len(parts) - 1, sid * 2] + [v for px_b, p, _, _ in parts for v in (160 + tile_ids[px_b], p)])
    put(0xBE00, 0x75, [1, 20, 0x59, 0x5A])  # exact ActNpc276 idle breathing (20f toggle)
    for i in range(1, 9):
        src_sid = 0x59 + (7 if i == 8 else i)
        put(0xBE00, 0x75 + i, [0, 4, src_sid])
    put(0xBE00, 0x7E, [2, 1, 0x62, 0x63, 0x64])  # exact ActNpc277 1f scythe spin

    total_meta = sum(len(b[2]) for b in blocks)
    print(f'Red Ogre sprites {len(chosen)}/{len(unique_tiles)} tiles, {total_meta} metadata bytes')
    assert len(chosen) <= 96
    for start, limit, buf in blocks:
        if buf:
            emit(0x5D, start, buf)
    emit(0x55, 0x9100, chr_bytes)
    # Bank 41 ($29) overlay $40 at $BD27 (13 <= 17 bytes): Red Ogre crimson + Cave Story teal palettes + CHR.
    emit(41, 0xBD27, [0x0F, 0x06, 0x16, 0x27, 0x0F, 0x0B, 0x1B, 0x30, 0x55, len(chosen), 0x91, 0x1A, 0xFF])


def build_balcony(emit, s, chrdata, palettes):
    """Doctor 3 (Stage 14, bank $2E): Balcony from CSE2 Blcny1.pxm + bkFog.pbm."""
    blcny = load_pxm('Blcny1.pxm')
    attr = (SOURCE / 'White.pxa').read_bytes()
    fog = Image.open(SOURCE.parent / 'bkFog.pbm').convert('RGB')
    sky = np.asarray(fog.resize((256, 160), Image.Resampling.NEAREST), dtype=int)
    clouds = np.pad(sky, ((0, 96), (0, 0), (0, 0)), mode='edge')

    solid = 0x10  # PrtWhite solid stone block
    grid = np.full((16, 5 * 16), solid, dtype=np.uint16)
    # 5 horizontal screens from Blcny1 bottom strip (y=65..79, x=0..79)
    grid[:15, 0:80] = blcny[65:80, 0:80]
    # Replace non-solid black-background shadow/decor tiles in the sky with seamless bkFog clouds.
    for y in range(10):
        for x in range(80):
            if cse2_kind(attr[int(grid[y, x])]) == 0:
                grid[y, x] = 0

    # Ensure clean spawn at screen 0 (x=4) on the left balcony ledge (floor at y=10).
    grid[0:10, 1:10] = 0
    grid[10, 1:10] = solid
    grid[11:15, 1:10] = solid
    grid[:, 0] = solid
    # Step smoothly from ledge y=10 up to balcony y=8..9 across x=10..28
    grid[3:10, 10:16] = 0
    grid[7:10, 16:28] = 0
    grid[9, 10:14] = solid
    grid[10:15, 10:28] = solid
    # Descending approach on screen 4 (cols 66..79) to native shutter at col 79 (rows 8..11, floor 12)
    for x in range(66, 80):
        floor = min(12, 9 + (x - 66) // 3)
        grid[0:floor, x] = 0
        grid[floor, x] = solid
        grid[floor + 1:15, x] = solid
    grid[4:8, 79] = solid
    grid[8:12, 79] = 255

    terrain = pack_stage(
        emit, 14, s, chrdata, palettes, 'White', grid, list(range(5, 15)), attr,
        solid_tile=lambda x, y: 0x10 + (x % 2) + 16 * (y % 2),
        bg_tile=lambda x, y: 256 + y * 16 + x,
        clouds=clouds,
        bg_fn=lambda x, y: 256 + y * 16 + x)

    assert reachable(terrain, (4, 10), (78, 12)), 'Doctor 3 start -> shutter unreachable'

    # Keep rooms 5..14 (Boss Rush hub & Wily Machine) and $B540/$B550/$B560[5..14] 100% untouched!
    b530 = bytearray(s[0x1530:0x1540])
    b530[0:5] = bytes([0x20, 0x20, 0x20, 0x20, 0x30])
    emit(46, 0xB530, b530)
    b560 = bytearray(s[0x1560:0x1570])
    b560[0:5] = bytes([0, 0, 0, 0, 0])
    emit(46, 0xB560, b560)

    # Active Balcony Cave Story encounters on screens 0..4 (feet snapped to exact floor)
    # + untouched Boss Rush/Wily spawns (5..14).
    balcony_specs = [
        (0, 12, 7, 1),   # Critter on Balcony entrance
        (1, 5, 5, 6),    # Beetle swooping under clouds
        (1, 11, 6, 1),   # Critter
        (2, 4, 4, 5),    # Basu flying shooter
        (2, 10, 6, 4),   # Counter Bomb on balcony
        (3, 5, 6, 1),    # Critter
        (3, 11, 4, 5),   # Basu
        (4, 4, 5, 6),    # Beetle before Boss Rush shutter
        (4, 9, 8, 1),    # Critter guarding shutter
    ]
    custom = [(scr, 16 * tx + sp, snap_ground_y(terrain, scr * 16 + tx, ty, sp), 0x89)
              for scr, tx, ty, sp in balcony_specs]
    emit_spawns(emit, 46, custom, vanilla_spawns(s, 5))


def build_sanctuary(emit, s, chrdata, palettes):
    """Doctor 4 (Stage 15, bank $2F): Blood Stained Sanctuary from Hell2.pxm + Hell3.pxm."""
    hell2 = load_pxm('Hell2.pxm')
    hell3 = load_pxm('Hell3.pxm')
    attr = (SOURCE / 'Hell.pxa').read_bytes()
    solid = 0x46  # PrtHell crimson top brick
    fill = 0x10   # PrtHell crimson wall brick

    grid = np.full((16, 6 * 16), fill, dtype=np.uint16)
    # Room 0 (screens 0..2, cols 0..47): Hell2 B2 falling-block corridor (y=1..15, x=16..63)
    grid[:15, 0:48] = hell2[1:16, 16:64]
    # Room 1 (screens 3..5, cols 48..95): Hell3 B3 gauntlet (y=1..15, x=16..63)
    grid[:15, 48:96] = hell3[1:16, 16:64]

    # Clean spawn at screen 0 (x=4): open vertical drop shaft into B2 corridor, floor at y=13.
    grid[0:13, 2:8] = 0
    grid[13, 1:48] = solid
    grid[14, 1:48] = fill
    grid[:, 0] = fill

    # Room 0 -> Room 1 seam (cols 46..55): smooth floor at y=13 into Hell3.
    grid[8:13, 46:57] = 0
    grid[13, 46:57] = solid
    grid[14, 46:57] = fill

    # Room 1 (Hell3, cols 48..95): stepping-stone islands across spike pits + climb to shutter at row 8!
    for x in (58, 59, 63, 64, 67, 68, 72, 73, 78, 79):
        grid[12, x] = solid
        grid[13:15, x] = fill
    # Clear low overhead spikes over the jumps
    for y in range(7, 12):
        for x in range(54, 84):
            if cse2_kind(attr[int(grid[y, x])]) == 3:
                grid[y, x] = 0
    # Staircase climb on screen 5 (cols 80..95) up to native Wily Capsule shutter (col 95, rows 4..7, floor 8)
    for x in range(80, 96):
        floor = max(8, 12 - (x - 80) // 3)
        grid[2:floor, x] = 0
        grid[floor, x] = solid
        grid[floor + 1:15, x] = fill
    grid[0:4, 95] = fill
    grid[4:8, 95] = 255

    terrain = pack_stage(
        emit, 15, s, chrdata, palettes, 'Hell', grid, [6, 7], attr,
        solid_tile=lambda x, y: 0x46 + (x % 2) if y == 10 else 0x10 + (x % 2) + 16 * (y % 2),
        bg_tile=lambda x, y: 0x6F if x in (4, 11) else 0)

    assert reachable(terrain, (4, 13), (94, 8)), 'Doctor 4 start -> shutter unreachable'

    # Room table: Room 0 (3 scr Hell2), Room 1 (3 scr Hell3 -> shutter), Room 2 (Wily Capsule), Room 3 (end).
    emit(47, 0xB530, [0x22, 0x32, 0x30, 0x40])
    emit(47, 0xB540, [255])
    emit(47, 0xB550, [0, 0, 0, 1])
    emit(47, 0xB560, [0, 0, 0x03, 0])

    # Sanctuary encounters (ground enemies snapped pixel-exact to floor) + untouched Wily Capsule on scr 6.
    sanctuary_specs = [
        # Hell2 (screens 0..2): falling blocks & flying/ground Butes
        (0, 11, 3, 3),   # Falling Block (Press)
        (1, 3, 3, 2),    # Small Falling Block
        (1, 7, 7, 6),    # Bute (Beetle)
        (1, 11, 10, 1),  # Bute Sword (Critter)
        (1, 12, 3, 3),   # Falling Block
        (2, 4, 6, 5),    # Bute Archer (Basu)
        (2, 9, 3, 2),    # Small Falling Block
        (2, 13, 8, 6),   # Bute (Beetle)
        # Hell3 (screens 3..5): Deleets, Butes, Mesas
        (3, 6, 9, 4),    # Deleet (Counter Bomb)
        (3, 12, 5, 5),   # Bute Archer (Basu)
        (4, 4, 9, 1),    # Bute Sword (Critter)
        (4, 9, 9, 0),    # Mesa (Dragon Zombie)
        (4, 14, 9, 4),   # Deleet (Counter Bomb)
        (5, 4, 5, 5),    # Bute Archer (Basu)
        (5, 9, 6, 1),    # Critter on climb to Wily Capsule
    ]
    custom = [(scr, 16 * tx + sp, snap_ground_y(terrain, scr * 16 + tx, ty, sp), 0x89)
              for scr, tx, ty, sp in sanctuary_specs]
    emit_spawns(emit, 47, custom, vanilla_spawns(s, 6))
