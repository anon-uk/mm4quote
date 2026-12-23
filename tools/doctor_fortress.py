"""Build CSE2 layouts & Cave Story encounters for Doctor stages 2, 3, and 4.

Adapts CSE2 terrain and spawns to MM4 rooms, with a separate Balcony arena.
Source maps (Priso2 Last Cave Hidden, Blcny1 Balcony, Hell2+Hell3 Blood Stained
Sanctuary) populated with shared Egg_Actor ($89) Cave Story enemies.
"""
import struct
from pathlib import Path
import numpy as np
from PIL import Image
from misery_stage import encode
from nes_palette import NES
from source_palette import BACKGROUND, best
from egg_corridor import representatives
from test_egg_corridor import reachable

SOURCE = Path('CSE2/game_english/data/Stage')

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
    moving = {}
    sky_patterns = set()
    sky_map = {}   # (pixels_bytes, kind) -> metatile_id
    tiles = {}     # (metatile_id, q) -> 64-byte palette-index pattern
    meta_rgb = {}  # metatile_id -> mean RGB vector for block deduplication

    if stage == 14:
        heli = np.asarray(Image.open(SOURCE.parent/'Npc/NpcHeri.pbm').convert('RGB'),int)[:64,:128]

    from egg_corridor import cave_wall
    if stage in (13,15):
        wall = cave_wall('Gray' if stage==13 else 'Red')
        bg_fn = lambda x,y: -1-4*(y%4)-x%4

    def get_meta(src_id, kind, backdrop=None):
        key = (int(src_id), int(kind), backdrop)
        if key in meta_map:
            return meta_map[key]
        if src_id < 0:
            m = meta_map[key] = next(free_meta)
            pal = 2 if stage==13 else 0
            pixels = wall[-1-src_id]
            meta_rgb[m] = np.array(NES[palettes[pal][1]])*pixels.mean()
        elif src_id >= 1024:
            cy,cx = divmod(src_id-1024,8)
            rgb = heli[cy*16:cy*16+16,cx*16:cx*16+16]
            pixels = np.digitize(rgb.mean(axis=2),[32,97,168]).astype('u1')
            # Leave completely transparent corners animated. Composite
            # partial corners against the nearest stationary cloud shade.
            clear = rgb.max(2)==0
            if clear.all():
                return get_meta(256+(7+cy)*16+(3+cx),0)
            backing = fog_shade((1,2,2,3)[cy],3,(16,16))
            pixels[clear] = backing[clear]
            skey = (pixels.tobytes(),kind)
            if skey in sky_map:
                return sky_map[skey]
            m = meta_map[key] = sky_map[skey] = next(free_meta)
            pal = 3
            meta_rgb[m] = rgb.mean(axis=(0,1))
        elif src_id >= 256 and clouds is not None:
            cy, cx = divmod(src_id - 256, 16)
            light = clouds[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16].mean(axis=2)
            pixels = np.digitize(light, [75, 120, 190]).astype(np.uint8)
            # Place each moving edge on the closest 16-pixel metatile row.
            # The scrolling sky has one screen-space disk. The locked
            # arena keeps its original disk in the background.
            if cy<5 and backdrop != 'arena':
                pixels.fill(2)
            if cy in FOG_ROWS:
                band = FOG_ROWS.index(cy)
                skey = (band,cx % (1 << band))
                if skey not in moving:
                    m = moving[skey] = next(free_meta)
                    table[1024+m] = 2 if band < 2 else 3
                    meta_rgb[m] = np.array([80,100,160])
                    for q in range(4):
                        table[m+256*q] = FOG_START[band] + (q//2)*(2 << band) + skey[1]*2 + q%2
                return moving[skey]
            # Match the adjacent edges across the stationary spans. The
            # lower two strips use a darker palette instead of pure black.
            pal = 2 if cy < 9 else 3
            if cy >= FOG_ROWS[0]:
                band = sum(row < cy for row in FOG_ROWS)
                pixels = fog_shade(band, pal, (16,16))
            skey = (pixels.tobytes(), int(kind), pal)
            if skey in sky_map:
                m = meta_map[key] = sky_map[skey]
                return m
            m = meta_map[key] = sky_map[skey] = next(free_meta)
            meta_rgb[m] = np.array([NES[palettes[pal][p]] for p in pixels.flat], dtype=int).mean(axis=0)
        else:
            m = meta_map[key] = next(free_meta)
            y, x = divmod(src_id, 16)
            rgb = art[16 * y:16 * y + 16, 16 * x:16 * x + 16]
            # Sanctuary's palette 2 holds the red banners and skulls. Elsewhere 2 is the backdrop.
            options = [3] if kind == 3 and stage != 15 else ([0, 1, 2] if stage == 15 else [0, 1])
            pal, pixels = best(BACKGROUND[stage], rgb, options)
            if stage == 14 and pal == 1:
                pixels[rgb.max(axis=2) == 0] = 1     # the dark haze behind the slopes, not black
            if backdrop is not None:
                # Composite transparent PrtWhite pixels onto the local fog.
                # Preserve the dark outlines inside the columns and statues.
                pal = 3
                pixels = np.digitize(rgb.mean(axis=2),[60,105,155]).astype('u1')
                clear = rgb.max(axis=2) == 0
                pixels[clear] = fog_shade(backdrop,pal,(16,16))[clear]
            meta_rgb[m] = rgb.mean(axis=(0, 1))
        table[1024 + m] = (kind << 4) | pal
        for q in range(4):
            r, c = (q // 2) * 8, (q % 2) * 8
            tiles[m, q] = bytes(pixels[r:r + 8, c:c + 8].astype('u1'))
            if src_id < 0 or (stage == 14 and 256 <= src_id < 512):
                sky_patterns.add(tiles[m,q])
        return m

    def see_through(t):
        y, x = divmod(t, 16)
        return int((art[16 * y:16 * y + 16, 16 * x:16 * x + 16].max(axis=2) == 0).sum())

    # Convert custom pre-boss grid to metatile IDs.
    full_meta = np.zeros((16, total_screens * 16), dtype=np.uint8)
    for y in range(16):
        for x in range(pre_screens * 16):
            t = int(grid[y, x])
            if t == 255:
                full_meta[y, x] = 255
            elif t >= 1024:
                full_meta[y,x] = get_meta(t,0)
            elif t >= 512:
                om = t - 512
                full_meta[y, x] = om
                table[1024 + om] = s[1024 + om] | 1  # cool grey/silver ladder palette
            elif t >= 256:
                full_meta[y, x] = get_meta(t, 0)
            else:
                k = cse2_kind(attr[t])
                if t == 0 and bg_fn is not None:
                    full_meta[y, x] = get_meta(bg_fn(x % 16, y), 0, 'arena' if stage==14 and x>=128 and y<5 else None)
                elif stage == 14 and (k == 0 or y < 9 and see_through(t) >= 60):
                    full_meta[y, x] = get_meta(t,k,sum(row <= y for row in FOG_ROWS))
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
    if stage == 14:
        first = fog_patterns(emit,Image.open(SOURCE.parent/'bkFog.pbm').convert('RGB'))
        for i,start in enumerate(FOG_START):
            count = 4 << i
            ids = set(range(start,start+count))
            assert not ids & reserved
            reserved.update(ids)
            chrdata[start*16:(start+count)*16] = first[:16*count]
            del first[:16*count]
    slots = sorted(set(range(256)) - reserved)
    patterns = list(tiles.values())
    unique_pats = list(dict.fromkeys(patterns))
    if len(unique_pats) <= len(slots):
        chosen = unique_pats
        pat_ids = {p: i for i, p in enumerate(unique_pats)}
    else:
        vectors = np.array([list(t) for t in unique_pats], dtype=int)
        groups = np.zeros(len(vectors), dtype=int)
        # Keep the moon's edge and the cloud seams pixel-exact. A rare
        # highlight otherwise gets replaced by a common flat sky tile.
        for i, pattern in enumerate(unique_pats):
            if pattern in sky_patterns:
                groups[i] = i+1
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

    # An opening shutter shows four metatiles, bottom row first, then their palettes ($3F:$E682). Every shutter
    # is in a page's last column in rows 8-11 (Sanctuary's second in 4-7, the same pattern): show the backdrop
    # that belongs there, repeating every 8 columns at most, not MM4's own door frame.
    door = []
    for y in (11, 10, 9, 8):
        cells = [m for m in map(int, full_meta[y, 7::8]) if table[1024 + m] >> 4 == 0]
        door.append(max(sorted(set(cells)), key=cells.count))
    emit(bank, 0xB572, door)
    emit(bank, 0xB578, [(table[1024 + m] & 3) << (2 if i % 2 else 6) for i, m in enumerate(door)])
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
    timings = [0]*32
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
        if sp == 2:
            k = mx % 16
            assert not timings[16+k]
            timings[k], timings[16+k] = round(ev*1.2), round(flag*1.2)
        tag = sp | (8 if (bits & 0x1000) else 0)
        if sp in (0, 1, 4):     # ground enemies: the nearest column with a floor, not lava
            floor = lambda c: next((terrain[c, y] for y in range(my, 15) if terrain.get((c, y), 1)), 1)
            mx = next((c for d in (0, 1, -1, 2, -2, 3, -3) for c in (mx + d,)
                       if terrain.get((c, my), 1) == 0 and floor(c) == 1), None)
            if mx is None:
                continue
        sy = snap_ground_y(terrain, mx, my, sp)
        custom.append((mx // 16, 16 * (mx % 16) + tag, sy, 0x89))
    emit(0x5C,0xBFE0,timings)
    # The bat generator at source x=5 lies beyond the cropped second tier.
    # Enter from its left edge, clear of the ladder landing.
    custom.append((6, 0x4E, 72, 0x89))
    custom = sorted(set(custom))
    # Screen 21: Red Ogre boss ($6C)
    boss = [(21, 192, 172, 0x6C)]
    emit_spawns(emit, 45, custom, boss)


def red_ogre(emit):
    """Keep all eight combat poses at native size, with 16px spinning blades."""
    arr = np.asarray(Image.open(SOURCE.parent / 'Npc/NpcRed.pbm').convert('RGB'), dtype=int)

    # Split metadata cleanly across bank $5D's free blocks (leave the NPC frame tables through $7F free).
    blocks = [
        [0xA61D, 0xA800, bytearray()],
        [0xB6DC, 0xB7D4, bytearray()],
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
        # Preserve the source's two reds and single-pixel eyes. Nearest
        # RGB alone maps both skin tones to $16 and erases the face.
        r,g,b = sub.transpose(2,0,1)
        teal = (g>r) & (g>20)
        white = g>200
        if white.any() or teal.sum() <= 2:
            pidx = 2
            d = np.select([white,r>190,r>100],[3,2,1],0)
        else:
            pidx = 3
            d = np.select([r>100,g>70,g>20],[3,2,1],0)
        px = np.where(mask, 0, d).astype(np.uint8)
        # OAM supports per-tile reflection even when the whole actor turns.
        tile,flip = min((v.tobytes(),flag) for v,flag in
                        [(px,0),(px[:,::-1],64),(px[::-1],128),(px[::-1,::-1],192)])
        return tile, pidx | flip

    # First pass: collect raw 8x8 tiles for all 8 active combat poses + 3 tight 16x16 scythes.
    raw_frames = {}  # sid -> list of (px_bytes, pidx, dy, dx)
    all_tiles = []

    from doctor_sprites import sprite_choices, pack_poses
    poses = [sprite_choices(arr[64:104,32*i:32*i+32],quant_tile,17 if i<5 else 21)
             for i in range(8)]
    packed = pack_poses(poses)
    for idx,parts in enumerate(packed):
        all_tiles.extend(p[0] for p in parts)
        raw_frames[0x59+idx] = parts

    # 3 spinning scythe projectile frames (ActNpc277), tight 16x16 around visual center -> 2 sprites wide!
    for i in range(3):
        frame = arr[0:24, 128 + 24 * i:152 + 24 * i]
        # Scale the complete blade, including its tip.

        crop = np.array(Image.fromarray(frame.astype("uint8")).resize((16,16),Image.Resampling.NEAREST),int)
        parts = []
        for y in range(0, 16, 8):
            for x in range(0, 16, 8):
                sub = crop[y:y + 8, x:x + 8]
                if (sub.max(2) > 0).any():
                    px_b, pidx = quant_tile(sub)
                    parts.append((px_b, pidx, y - 8, x - 8))
                    all_tiles.append(px_b)
        raw_frames[0x62 + i] = parts

    # No approximate substitutions. A new pose must still fit the arena set.
    chosen = list(dict.fromkeys(all_tiles))
    assert len(chosen) <= 96
    tile_ids = {t: i for i,t in enumerate(chosen)}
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
    print(f'Red Ogre sprites {len(chosen)}/96 tiles, {total_meta} metadata bytes')
    assert len(chosen) <= 96
    for start, limit, buf in blocks:
        if buf:
            emit(0x5D, start, buf)
    emit(0x55, 0x9100, chr_bytes)
    # Bank 41 ($29) overlay $40 at $BD27 (13 <= 17 bytes): Red Ogre crimson + Cave Story teal palettes + CHR.
    emit(41, 0xBD27, [0x0F, 0x06, 0x16, 0x30, 0x0F, 0x0C, 0x1C, 0x16, 0x55, len(chosen), 0x91, 0x1A, 0xFF])


# Two phases per PRG region. Each phase contains only the four moving
# strips, copied over the corresponding slots of a complete sky CHR page.
FOG_BANKS = [(0x52,0xB500),(0x53,0xA000),(0x60,0xB600),(0x61,0xAA00)]
FOG_START = [1,5,18,56]
FOG_ROWS = (5,8,9,11)


def fog_shade(level, pal, shape):
    # Palette 2 has the moon highlight. Palette 3 adds a shadow color.
    checker = np.indices(shape).sum(axis=0) % 2
    return np.broadcast_to((2, 1+checker, 1, checker, 0)[level]+(pal-2), shape).astype('u1')


def fog_patterns(emit, image):
    frames = [bytearray() for _ in range(8)]
    edges = [88,123,146,176,240]  # Back.cpp, BACKGROUND_TYPE_CLOUDS
    for band in range(4):
        width = 16 << band
        # Each period must close in eight CHR phases. Move the contour
        # independently of the dither so odd offsets do not flash.
        period = width//2
        strip = image.crop((0,edges[band],min(period*2,320),edges[band+1]))
        rgb = np.asarray(strip.resize((period,16),Image.Resampling.BILINEAR))
        # Keep each band distinct even with only three cloud shades and sky.
        light = rgb.mean(axis=2)
        threshold = [154,140,125,110][band]
        # Dither the intermediate steps so strip boundaries meet at the
        # same shade. The checker stays fixed as the contour advances.
        pal = 2 if band < 2 else 3
        contour = np.tile(light > threshold,(1,2))
        for i,frame in enumerate(frames):
            shifted = np.where(np.roll(contour,-i*(period//8),axis=1),
                               fog_shade(band,pal,contour.shape),
                               fog_shade(band+1,pal,contour.shape))
            for y in (0,8):
                for x in range(0,width,8):
                    frame.extend(encode(shifted[y:y+8,x:x+8]))
    for i,(bank,address) in enumerate(FOG_BANKS):
        for j in range(2):
            data = frames[2*i+j]
            assert len(data) == 960
            emit(bank,address+1024*j,data)
    return frames[0]


def build_balcony(emit, s, chrdata, palettes):
    """Keep all 120 columns of the walkable Blcny1 route, rows 61..75."""
    source = load_pxm('Blcny1.pxm')
    attr = (SOURCE/'White.pxa').read_bytes()
    fog = Image.open(SOURCE.parent/'bkFog.pbm').convert('RGB')
    clouds = np.zeros((256,256,3),int)
    clouds[:80] = np.asarray(fog.crop((0,0,320,88)).resize((256,80)))
    grid = np.zeros((16,144),dtype=np.uint16)
    grid[:15,:120] = source[61:76]
    # ActNpc254 parked helicopter. Composite the transparent corners onto
    # the sky, leaving its pad and the decorative pillars non-colliding.
    grid[7:11,51:59] = np.arange(1024,1056).reshape(4,8)
    # Last eight columns are the adapter from event 110 to the MM4 door.
    for x in range(120,127):
        floor = min(12,4+2*(x-120))
        grid[floor:,x] = 0x10
    grid[:,127] = 0x10
    grid[8:12,127] = 255
    grid[12:,128:] = 0x10
    grid[:,143] = 0x10
    grid[:8,128] = 0x10
    grid[8:12,128] = 255
    terrain = pack_stage(
        emit,14,s,chrdata,palettes,'White',grid,[],attr,
        solid_tile=lambda x,y: 0x10+(x%2)+16*(y%2),
        bg_tile=lambda x,y: 256+y*16+x,clouds=clouds,
        bg_fn=lambda x,y: 256+y*16+x)
    for y,x in np.ndindex(15,120):
        assert terrain[x,y] == cse2_kind(attr[source[y+61,x]]), (x,y)
    assert reachable(terrain,(8,10),(126,12))
    # Logical pages 15..22 lead straight into the arena on 23.
    emit(46,0xB565,[0x43])
    emit(46,0xB50F,range(9))
    emit(46,0xB534,[0x37])
    emit(46,0xB554,[0])
    emit(46,0xB564,[0])
    custom = []
    for x,y,_,_,npc,bits in struct.iter_unpack('<6H',(SOURCE/'Blcny1.pxe').read_bytes()[8:]):
        if npc in (115,268):
            sp = 1 if npc==115 else 0
            sy = snap_ground_y(terrain,x,y-61,1)
            custom.append((15+x//16,16*(x%16)+sp,sy,0x89))
    emit_spawns(emit,46,custom,[(23,192,176,0x53)])


def build_sanctuary(emit, s, chrdata, palettes):
    """Two ten-page halls, each ending in a shutter, then the original arena."""
    attr = (SOURCE/'Hell.pxa').read_bytes()
    grid = np.full((16,320),0x10,dtype=np.uint16)
    b2,b3 = grid[:,:160],grid[:,160:]
    b2[:15] = load_pxm('Hell2.pxm')[1:16]
    b3[:15] = load_pxm('Hell3.pxm')[1:16]

    def ledge(room,x,width,y):
        room[y,x:x+width] = 0x46
        room[y+1:15,x:x+width] = 0x10

    def shutter(room,y):
        room[:y-4,159] = 0x10
        room[y-4:y,159] = 255

    # Preserve the broken floor and pillars in the second half of B2.
    b2[:13,7:10] = 0
    ledge(b2,1,82,13)
    ledge(b2,90,2,12)
    b2[10:14,148:160] = 0
    ledge(b2,148,12,12)
    shutter(b2,12)

    # Open the connecting tunnel and the checkpoint's vertical entry.
    b3[8:12,:23] = 0
    b3[:12,7:10] = 0
    ledge(b3,0,24,12)
    # Bridge Booster-length spike beds with short landings. Keep the
    # upper galleries intact above the lower route through Deleet walls.
    for x in (26,30,34,38,42,46,50,54,58,62,66,70,74,78,82,86):
        ledge(b3,x,2,12)
    for x in range(23,90):
        for y in range(7,12):
            if cse2_kind(attr[b3[y,x]]):
                b3[y,x] = 0
    b3[10:14,115:121] = 0
    ledge(b3,115,6,13)
    b3[8:12,120:126] = 0
    ledge(b3,120,6,12)
    # Last stair follows the capsule room's original door height.
    for x in range(144,160):
        floor = max(8,12-(x-144)//3)
        b3[2:floor,x] = 0
        ledge(b3,x,1,floor)
    shutter(b3,8)

    # Preserve the source archer perches inside the adapted Booster route.
    # Their feet are at the next tile boundary, including the stacked pairs.
    # Shift two perches to keep a two-tile passage below the gallery.
    perches = {(65,8):67, (70,8):69}
    source_b3 = load_pxm('Hell3.pxm')
    for x,y,_,_,npc,_ in struct.iter_unpack('<6H',(SOURCE/'Hell3.pxe').read_bytes()[8:]):
        if npc==311:
            column = perches.get((x,y),x)
            b3[y-1,column] = 0  # (96,8) embeds its archer in a solid tile
            b3[y,column] = source_b3[y+1,x]

    terrain = pack_stage(
        emit,15,s,chrdata,palettes,'Hell',grid,[6,7],attr,
        solid_tile=lambda x,y: 0x46+(x%2) if y==10 else 0x10+(x%2)+16*(y%2),
        bg_tile=lambda x,y: 0x6F if x in (4,11) else 0)
    assert reachable(terrain,(8,13),(158,12)), 'Sanctuary B2 route'
    assert reachable(terrain,(168,12),(318,8)), 'Sanctuary B3 route'
    emit(47,0xB500,range(22))
    emit(47,0xB530,[0x39,0x39,0x30,0x40])
    emit(47,0xB540,[255])
    emit(47,0xB550,[0,0,0,1])
    emit(47,0xB560,[0,0,3,0])
    emit(62,0xC8A9,[10,255])
    emit(62,0xC923,[10,1,0,0])

    custom = []
    types = {309:6,310:1,311:5,317:0,322:4}
    for offset,name in [(0,'Hell2'),(160,'Hell3')]:
        data = (SOURCE/(name+'.pxe')).read_bytes()
        for x,y,_,_,npc,bits in struct.iter_unpack('<6H',data[8:]):
            if not 1 <= y <= 15 or npc not in types:
                continue
            # ActNpc309 activates when the player is 17.5 tiles past a
            # right-facing Bute. MM4 reads the map at the leading edge,
            # eight tiles ahead. Spawn one screen behind that trigger.
            if npc == 309 and bits & 4096:
                x += 25
            if not 12 <= x < 158:
                continue
            if npc == 311:
                x = perches.get((x,y),x)
            mx,my = offset+x,y-1
            sp = types[npc]
            if sp in (0,1):
                while my and terrain[mx,my]:
                    my -= 1
                sy = snap_ground_y(terrain,mx,my,sp)
            else:
                sy = 16*my+8
            if terrain.get((mx,sy//16),1) == 0:
                custom.append((mx//16,16*(mx%16)+sp+(8 if bits&4096 else 0),sy,0x89))
    archers = [(page*16+x//16,y//16) for page,x,y,_ in custom if x%8==5]
    assert len(set(archers))==22,archers
    for x,y in archers:
        assert terrain[x,y]==0 and terrain[x,y+1]==1, (x,y)
    for mx in range(13,150,9):
        custom.append((mx//16,16*(mx%16)+2+(mx%2),40,0x89))
    boss = [(page+14,x,y,t) for page,x,y,t in vanilla_spawns(s,6)]
    emit_spawns(emit,47,sorted(set(custom)),boss)
