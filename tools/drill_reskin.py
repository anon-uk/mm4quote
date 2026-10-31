# Drill Man's stage reskinned as Shovel Knight's Plains of Passage (user, 2026-10-30:
# "reskin", in place of the map-faithful route of tools/plains_build.py).
# MM4's own stage 2 stays: its 23 screens, rooms, checkpoints, enemies, doors and every
# cell's collision. Only the art changes, cell by cell from the collision:
#   solid    -> Shovel Knight's terrain pieces, by the map's own tiling rules
#   ladders, spikes -> the tileset's ladder / spikes; breakable blocks ($70) -> dirt blocks
#   air      -> outdoor rooms: the static scenery (tools/plains_scenery.py); caves: black
# Outdoor rooms lose MM4's ceilings (open sky), the light alteration of the layout.
# Two tile sets as before (hack/plains.asm): cave rooms 3-4 (screens 5-9), outdoor rest.
#   python3 -I tools/drill_reskin.py preview out.png | emit
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image, ImageDraw
import plains2chr as P
import plains_scenery as S
import plains_build as B

VANILLA = "build/vanilla.nes"
ROOMS = [(0, 1), (2, 2), (3, 4), (5, 6), (7, 9), (10, 10), (11, 13), (14, 20), (21, 21), (22, 22)]
CAVE_ROOMS = (3, 4)                    # contiguous: hack/plains.asm tests a room range
SETS = ["cave" if r in CAVE_ROOMS else "out" for r in range(len(ROOMS))]
DIRT_BLOCK = (0, 15)                   # the tileset's diggable dirt block
DROP_ENEMIES = (0x41, 0xCC)            # room 7's dirt-pit machines, its light flicker

def vanilla():
    rom = open(VANILLA, "rb").read()[16:]
    return rom[0x22 * 0x2000:0x23 * 0x2000]

def screen_room(s):
    return next(i for i, (a, b) in enumerate(ROOMS) if a <= s <= b)

def vanilla_grid(bank, s):
    """-> 16x16 metatile ids and collision nibbles of stage-2 screen s"""
    rd = lambda a: bank[a & 0x1FFF]
    sid = rd(0xB500 + s)
    mt = np.zeros((16, 16), int)
    for i in range(64):
        blk = rd(0xA900 + sid * 0x40 + i)
        for k in range(4):
            mt[(i >> 3) * 2 + (k >> 1), (i & 7) * 2 + (k & 1)] = rd(0xA500 + blk * 4 + k)
    col = np.vectorize(lambda m: rd(0xA400 + m) >> 4)(mt)
    return mt, col

def classify(mt, col, outdoor):
    """vanilla collision -> our cell codes: '.' air, '#' solid, 'H' ladder, '^' spikes,
    'B' breakable dirt, 'D','E','F' doors"""
    g = np.full((16, 16), ".", "<U1")
    for r in range(16):
        for c in range(16):
            m, t = mt[r, c], col[r, c]
            if m in B.DOOR_MT:
                g[r, c] = {0xFD: "F", 0xFE: "E", 0xFF: "D"}[m]
            elif t == 1: g[r, c] = "#"
            elif t in (2, 4): g[r, c] = "H"
            elif t == 3: g[r, c] = "^"
            elif t == 7: g[r, c] = "B"
    if outdoor:
        # open the sky: a column's solid run from the top that has air below it is a ceiling
        for c in range(16):
            r = 0
            while r < 16 and g[r, c] == "#": r += 1
            if 0 < r < 16 and any(g[k, c] == "." for k in range(r, 16)) and \
                    not any(g[k, c] == "H" for k in range(0, min(r + 1, 16))):
                g[:r, c] = "."
    return g

S.CLOUD_PERIOD = 64                    # (a 64-px cloud period: 60 tiles instead of 233)

def protected(screens):
    """8x8 patterns kept exact by the tile merge: terrain, doors, the cloud band and the
    tower (user: clouds/towers must stay aligned, no missing tiles); pines/hills may merge"""
    el = S.elements()
    th, tw = el["tower"].shape
    tx, ty = S.TOWER_X, 208 - 24 - th
    keep = set(B.door_tiles())
    for s in screens:
        if s["set"] != "out": continue
        for y in range(0, 256, 8):
            for x in range(0, 256, 8):
                r, c = y // 16, x // 16
                tower = s["tower"] and tx - 8 <= x < tx + tw + 8 and ty - 8 <= y < ty + th
                if s["coll"][r, c] != "." or y < 112 or tower:
                    keep.add(s["img"][y:y + 8, x:x + 8].tobytes())
    return keep

def build():
    bank = vanilla()
    m, tile, cls, mcol, od = B.analyse()
    kit = P.load_kit()
    auto = B.learn_autotile(tile, cls, mcol)
    wf = B.quant(m[B.WATERFALL[1]:B.WATERFALL[1] + 16, B.WATERFALL[0]:B.WATERFALL[0] + 16], B.PALS["cave"][:1])[1]
    el = S.elements()
    scen = {v: S.compose(el, v) for v in (True, False)}
    doors = B.door_art()
    screens = []
    for s in range(23):
        room = screen_room(s)
        tset = SETS[room]
        mt, col = vanilla_grid(bank, s)
        g = classify(mt, col, tset == "out")
        solid = lambda y, x: not (0 <= y < 16 and 0 <= x < 16) or g[y, x] in "#^BDEF"
        # outdoors: open sky from the top of each column down to the first non-air
        sky = np.zeros((16, 16), bool)
        if tset == "out":
            for c in range(16):
                for r in range(16):
                    if g[r, c] != ".": break
                    sky[r, c] = True
        img = np.zeros((256, 256), np.uint8)
        pal = np.zeros((16, 16), np.uint8)
        sv = scen[s % 2 == 0]
        for r in range(16):
            for c in range(16):
                sl = (slice(r * 16, r * 16 + 16), slice(c * 16, c * 16 + 16))
                ch = g[r, c]
                near = any(0 <= r + dy < 16 and 0 <= c + dx < 16 and sky[r + dy, c + dx]
                           for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
                fill = 0 if near else 3
                if ch in "DEF":
                    pal[r, c], img[sl] = doors[{"F": 0xFD, "E": 0xFE, "D": 0xFF}[ch]]
                elif ch == "#":
                    k = auto.get((solid(r - 1, c), solid(r + 1, c), solid(r, c - 1), solid(r, c + 1)))
                    if all(solid(r + dy, c + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)): k = None
                    if k is None:
                        img[sl] = 3; pal[r, c] = 2
                    else:
                        pal[r, c], img[sl] = B.kit_cell(kit, k, "grass" if k in P.GRASS else "solid", fill)
                elif ch == "H":
                    pal[r, c], img[sl] = B.kit_cell(kit, (5, 14), "ladder", fill)
                elif ch == "^":
                    pal[r, c], img[sl] = B.kit_cell(kit, (22, 15), "spike", fill)
                elif ch == "B":
                    pal[r, c], img[sl] = B.kit_cell(kit, DIRT_BLOCK, "solid", fill)
                elif sky[r, c] and r < 15:
                    img[sl] = sv[0][r * 16:r * 16 + 16, c * 16:c * 16 + 16]; pal[r, c] = sv[1][r, c]
                elif sky[r, c]:
                    img[sl] = img[(r - 1) * 16:r * 16, c * 16:c * 16 + 16]; pal[r, c] = pal[r - 1, c]
                else:
                    img[sl] = 3; pal[r, c] = 2                      # cave air: black
        coll = g.copy()
        coll[coll == "B"] = "B"
        screens.append(dict(img=img, pal=pal, coll=coll, set=tset, flags=0, win=f"drill{s}", mt=mt, vcol=col,
                            tower=s % 2 == 0))
    return screens

PAL_OUT, PAL_CAVE, PAL_OUT2 = 0, 1, 2   # palette sets ($B590): MM4 sets 0/1 were the same

def finish():
    scr = build()
    keep = protected(scr)
    B.reduce_blocks(scr, "out", 250)
    B.reduce_blocks(scr, "cave", 250)
    B.reduce_tiles(scr, "out", 256, keep)
    B.reduce_tiles(scr, "cave", 256, B.door_tiles())
    return scr

def emit(screens, asm_path):
    """only the art: metatiles/blocks/layouts per set, screen list, room palettes, palette
    sets, background tiles. Rooms, enemies, doors, checkpoints stay MM4's (bank $22)."""
    # MM4's $70 cells are pits that room 7's $41 machines fill with dirt during play; here
    # they are plain solid dirt blocks and the machines are gone (as is the $CC light flicker)
    B.COLL["B"] = 0x10
    L = ["; generated by tools/drill_reskin.py: Drill Man's stage in Plains of Passage art",
         "; bank $22 = outdoor tables, $51 = cave tables (tools/plains_post.py copies $22's",
         "; $B100-$BFFF there), $52 = both background tile sets", ""]
    chr_ = b""
    which = {}
    for tset, bank in (("out", B.OUT_BANK), ("cave", B.CAVE_BANK)):
        pats, mts, blocks, lays, w = B.tables(screens, tset)
        which.update(w)
        print(f"{tset}: {len(pats)} tiles, {sum(1 for m in mts if any(m))} metatiles, {len(blocks)} blocks, {len(lays)} screens")
        L += [f"bank ${bank:02X}", "org $A000"]
        for q in range(5):
            B.db(L, [m[q] for m in mts])
        b = [v for b4 in blocks for v in b4] + [0] * (4 * (256 - len(blocks)))
        L.append("org $A500"); B.db(L, b)
        L.append("org $A900"); B.db(L, [v for l in lays for v in l])
        chr_ += B.chr_bytes(pats) + bytes(16 * (256 - len(pats)))
    first_cave, n_cave = CAVE_ROOMS[0], len(CAVE_ROOMS)
    pal_room = [0] * 16
    pal_room[first_cave] = PAL_CAVE
    pal_room[first_cave + n_cave] = PAL_OUT2
    L += ["", "bank $22"]
    bank = vanilla()
    rd = lambda a: bank[a & 0x1FFF]
    ens = []
    for i in range(128):
        e = tuple(rd(a + i) for a in (0xB100, 0xB180, 0xB200, 0xB280))
        if e[0] == 0xFF: break
        if e[3] in DROP_ENEMIES: continue
        ens.append(e)
    pad = lambda v: v + [0xFF] * (128 - len(v))
    L += ["; enemies: MM4's minus the room-7 dirt machines and light flicker", "org $B100"]
    for k in range(4):
        B.db(L, pad([e[k] for e in ens]))
    L.append("org $B300"); B.db(L, [sum(1 for e in ens if e[0] < sc) for sc in range(0x30)])
    L.append("org $B500"); B.db(L, [which[i] for i in range(len(screens))])
    L.append("org $B550"); B.db(L, pal_room)
    L.append("org $B590"); B.db(L, B.pal_bytes("out") + B.pal_bytes("cave") + B.pal_bytes("out"), 20)
    L += ["", "bank $28", "org $B92A", f"  db ${B.CHR_BANK:02X}, $10, $80, $00"]
    # Pause-menu graphics set $22 has its own first-128-pattern restore entry.
    # Keep its leading $FF palette sentinel at $BB88; caves restore separately.
    L += ["org $BB89", f"  db ${B.CHR_BANK:02X}, $08, $80, $00"]
    L += ["", f"define PLAINS_CAVE0 ${first_cave:02X}", f"define PLAINS_NCAVE ${n_cave:02X}",
          f"define PLAINS_CAVEBANK ${B.CAVE_BANK:02X}", f"define PLAINS_CHRBANK ${B.CHR_BANK:02X}"]
    L += ["", f"bank ${B.CHR_BANK:02X}", "org $8000", "; background tiles: outdoor set $8000, cave set $9000"]
    B.db(L, list(chr_))
    open(asm_path, "w").write("\n".join(L) + "\n")

if __name__ == "__main__":
    if sys.argv[1] == "emit":
        emit(finish(), "hack/gen/plains_data.asm")
        sys.exit(0)
    if sys.argv[1] == "preview":
        scr = build()
        print("raw", B.budgets(scr))
        keep = protected(scr)
        print("protected", len(keep))
        B.reduce_tiles(scr, "out", 256, keep)
        print("reduced", B.budgets(scr))
        cols = 6
        o = Image.new("RGB", (cols * 260, 4 * 244), (60, 60, 60))
        d = ImageDraw.Draw(o)
        for i, s in enumerate(scr):
            o.paste(B.render(s), ((i % cols) * 260, (i // cols) * 244))
            d.text(((i % cols) * 260 + 4, (i // cols) * 244 + 2), f"{i} {s['set']} room {screen_room(i)}", fill=(255, 0, 255))
        o.save(sys.argv[2])
