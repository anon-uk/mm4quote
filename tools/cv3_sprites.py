"""Mad Forest (stage 6): Castlevania III's enemy sprites for MM4 (Claude, 2026-12-20).

CV3 draws its objects with 8x16 sprites from per-room 1 KB CHR banks (bank_9A $8001/$8079:
tbl_823E_sprite_data[obj_type] -> word per sprite id). MM4 runs 8x8 sprites with CHR-RAM, so
this tool converts every frame the Forest's enemies use into MM4 data:

  * frames: per MM4 room, the (obj_type, sprite id) pairs its enemies can show. Taken from
    (1) the frames seen in a full run of the stage (cynes, 2026-12-20, FRAMES_BY_ID; grow it
    with `python3 -I tools/cv3_sprites.py scan`), (2) the whole animation of each one
    (bank_FF tbl_EFB4), (3) every animation the room's AI scripts set (opcodes $0B/$13),
    (4) the death flame (obj $68) in every room;
  * tiles: each frame's 8x16 sprites become two 8x8 sprites (vertical flip swaps them). Each
    distinct CV3 8x8 pattern gets one slot of the stage's enemy area (sprite tiles $A0-$FF,
    PPU $1A00-$1FFF) for the whole stage, different from every other pattern of the same
    room, so a room's frames are the same bytes wherever they recur;
  * palettes: CV3's Forest sprite palettes 1-3 (bank_80 $852C: palette 1 = $0F/$22/$34,
    palette 3 = $0F/$16/$25, palette 2 = the room's three colours from tbl_89CE; palette 0 is
    Trevor's, $08/$26/$37). MM4 has
    sprite palettes 2 and 3 for enemies: each room keeps the two CV3 palettes its frames use
    most and draws the third (room 4 only) with the closer of the two.

Output hack/gen/cv3_sprites.asm:
  bank $4B ($8000 view, after the Mad Forest song): the pattern pool and per-room upload lists;
  bank $45 ($8000 view, from $9000): per-room frame tables and frames for CB_Draw
  (hack/madforest_cv3.asm), per-room palettes and palette maps.
Without CV3_DIR the committed file is kept (like the other CV3 generators).
"""
import collections, os, sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
CV3_DIR = Path(os.environ.get("CV3_DIR", "build/references/NES-Games-Disassembly/Castlevania 3"))
OUT = Path("hack/gen/cv3_sprites.asm")

# MM4 room -> CV3 (blk_id_lo, blk_id_fr), as tools/madforest_stage.py / cv3_port.py
ROOM_ORDER = [(0, 0), (0, 1), (1, 0), (2, 0), (2, 1), (3, 2), (3, 1), (3, 0), (4, 1), (4, 0)]
SLOTS = 96                   # sprite tiles $A0-$FF
TILE0 = 0xA0

# A full run of the stage (cynes, 2026-12-20, rooms by the bridge's CB_ROOM, which clears
# CV3's objects when it changes): object ids seen per room, the sprites each id showed, and
# the AI scripts that ran per room.
IDS_BY_ROOM = {0: [0x4B, 0x4C], 1: [0x43, 0x4D, 0x4E], 2: [0x5F], 3: [0x52, 0x5B, 0x74],
               4: [0x40, 0x52, 0x56, 0x78], 5: [0x49], 6: [0x46, 0x50, 0x5E], 7: [0x4E],
               8: [0x45, 0x4E, 0x5D, 0x68], 9: [0x57, 0x78]}
FRAMES_BY_ID = {
    0x40: [(0x0E, 0x14)],
    0x43: [(0x08, 0xA2), (0x08, 0xA4), (0x08, 0xA6)],
    0x45: [(0x08, 0xCA), (0x08, 0xCC)],
    0x46: [(0x08, 0xDA), (0x08, 0xDC)],
    0x49: [(0x08, 0x0A), (0x08, 0x0C), (0x08, 0x0E), (0x08, 0x10), (0x08, 0x12)],
    0x4B: [(0x08, 0x28), (0x08, 0x2A)],
    0x4C: [(0x08, 0x14), (0x08, 0x16), (0x08, 0x18), (0x08, 0x1A), (0x08, 0x1C)],
    0x4D: [(0x08, 0x92), (0x08, 0x94), (0x08, 0x96), (0x08, 0x98), (0x08, 0x9A)],
    0x4E: [(0x08, 0xA8), (0x08, 0xAA), (0x08, 0xAC), (0x08, 0xEE)],
    0x50: [(0x08, 0xDE), (0x08, 0xE0)],
    0x52: [(0x08, 0x4C), (0x08, 0x4E)],
    0x56: [(0x08, 0x3E)],
    0x57: [(0x08, 0xA8), (0x08, 0xAA), (0x08, 0xAC), (0x08, 0xEE)],
    0x5B: [(0x08, 0x92), (0x08, 0x94)],
    0x5D: [(0x08, 0xBC), (0x08, 0xBE)],
    0x5E: [(0x08, 0xE6), (0x08, 0xE8), (0x08, 0xEA), (0x08, 0xEC)],
    0x5F: [(0x12, 0x02), (0x12, 0x04), (0x12, 0x06), (0x12, 0x08), (0x12, 0x0A), (0x12, 0x0C),
           (0x12, 0x0E)],
    0x68: [(0x08, 0xC0), (0x08, 0xC2), (0x08, 0xC4), (0x08, 0xC6), (0x08, 0xC8), (0x08, 0xD8)],
    0x78: [(0x0A, 0x28)],
}
SCRIPTS_BY_ROOM = {0: [0x07, 0x08], 1: [0x09, 0x0A, 0x5B], 2: [0x63], 3: [0x0E, 0x17],
                   4: [0x0E, 0x12, 0x58, 0x60], 5: [0x04], 6: [0x0C, 0x22, 0x5E], 7: [0x0A],
                   8: [0x0A, 0x1D, 0x57, 0x5D], 9: [0x21, 0x60]}
TYPES = [0x08, 0x0A, 0x0E, 0x12]                  # obj_types the Forest's enemies use


def anim_frames(R, typ, idx):
    f, _, n = R.anim_entries(typ)[idx]
    return {(typ, a) for a in range(f, f + n, 2)}


def expand(R, typ, sid):
    out = {(typ, sid)}
    for f, _, n in R.anim_entries(typ):
        if f <= sid < f + n and (sid - f) % 2 == 0:
            out |= {(typ, a) for a in range(f, f + n, 2)}
    return out


def script_frames(R, L, s):
    from cv3_port import script_ops
    ops, (p, _) = script_ops(L, s)
    out = set()
    for k, op in enumerate(ops):
        a = p + 4 * k
        if op == 0x13 and L.M[a + 1] in TYPES:
            out |= anim_frames(R, L.M[a + 1], L.M[a + 2])
        elif op == 0x0B and L.M[a + 1] in TYPES:
            out |= expand(R, L.M[a + 1], L.M[a + 2])
    return out


def room_frames(R, L):
    from cv3_enemy_ref import mem
    M88 = mem("bank_88.asm")
    rooms = {}
    for r in range(10):
        fr = set()
        for i in IDS_BY_ROOM[r] + [0x68]:
            for t, a in FRAMES_BY_ID.get(i, []):
                fr |= expand(R, t, a)
        death = {M88[0xB6A1 + i - 0x40] for i in IDS_BY_ROOM[r] if 0x40 <= i < 0x68}   # kill_enemy
        for s in SCRIPTS_BY_ROOM[r] + sorted(death):
            fr |= script_frames(R, L, s)
        rooms[r] = {(t, a) for t, a in fr if t in TYPES}
    return rooms


def chr8(R, bank, t):
    """the 16 bytes of CV3 8x8 pattern t of 1 KB CHR bank `bank`"""
    if R.CHR is None:
        R.CHR = (CV3_DIR / "CHR_ROM.chr").read_bytes()
    o = bank * 1024 + t * 16
    return R.CHR[o:o + 16]


def frame_sprites(R, room, typ, sid):
    """[(dy, pattern key, CV3 attr, dx)] as 8x8 sprites, facing left (CV3's data)"""
    bk = R.banks(ROOM_ORDER[room])
    out = []
    for dy, t, at, dx in R.sprite(typ, sid):
        b = bk[((t & 0xFE) >> 6) + 4 * (t & 1)]
        top, bot = (b, (t & 0xFE) % 64), (b, (t & 0xFE) % 64 + 1)
        if at & 0x80:                              # vertical flip: the halves swap too
            top, bot = bot, top
        out.append((dy, top, at, dx))
        out.append((dy + 8, bot, at, dx))
    return out


# NES colour -> rough (level, hue) for the palette compromise (black: $xD-$xF, $0D)
def colour_dist(a, b):
    def lv(c):
        return -1 if (c & 0x0F) >= 0x0D else c >> 4
    def hue(c):
        return 0 if (c & 0x0F) in (0, 0x0D, 0x0E, 0x0F) else c & 0x0F
    d = abs(lv(a) - lv(b)) * 3
    ha, hb = hue(a), hue(b)
    if ha and hb:
        d += min((ha - hb) % 12, (hb - ha) % 12)
    elif ha != hb:
        d += 4
    return d


def cv3_palettes():
    """CV3's Forest sprite palettes 1 and 3, and palette 2 for each room (bank_80 $852C)"""
    from cv3_enemy_ref import mem
    M = mem("bank_80.asm")
    w = lambda a: M[a] | M[a + 1] << 8
    tre = [M[0x8982 + 2 + i] for i in range(16)]   # $3F10 block (_off003_8982_0A)
    p0, p1, p3 = tre[1:4], tre[5:8], tre[13:16]
    p = w(0x85CD + 2 * 2)                          # blk_id_hi 2: the Forest
    p2 = []
    for lo, fr in ROOM_ORDER:
        v = M[w(p + 4 * lo + 2) + fr] * 3
        p2.append([M[0x89CE + v + i] for i in range(3)])
    return p0, p1, p2, p3


def build():
    import cv3_enemy_ref as R
    from cv3_port import Listing
    L = Listing("bank_96.asm")
    rooms = room_frames(R, L)

    # sprites and patterns per room
    spr = {}                                       # (room, typ, sid) -> 8x8 list
    pats = collections.defaultdict(set)            # room -> pattern keys
    use = collections.defaultdict(collections.Counter)   # room -> CV3 palette -> sprites
    for r, fr in rooms.items():
        for typ, sid in sorted(fr):
            s = frame_sprites(R, r, typ, sid)
            spr[(r, typ, sid)] = s
            for dy, key, at, dx in s:
                pats[r].add(key)
                use[r][at & 3] += 1
    # a slot per pattern for the whole stage, unique within each room (greedy colouring,
    # most-shared patterns first)
    rooms_of = collections.defaultdict(set)
    for r, ks in pats.items():
        for k in ks:
            rooms_of[k].add(r)
    slot = {}
    for k in sorted(rooms_of, key=lambda k: (-len(rooms_of[k]), k)):
        taken = {slot[j] for r in rooms_of[k] for j in pats[r] if j in slot}
        free = [s for s in range(SLOTS) if s not in taken]
        if not free:
            raise SystemExit(f"cv3_sprites: no slot for pattern {k} (rooms {sorted(rooms_of[k])})")
        slot[k] = free[0]

    # palettes: MM4 palette 2 / 3 get the room's two most used CV3 palettes
    p0, p1, p2, p3 = cv3_palettes()
    pals, pmap = [], []
    for r in range(10):
        cv = {0: p0, 1: p1, 2: p2[r], 3: p3}
        cnt = use[r]
        order = sorted((0, 1, 2, 3), key=lambda p: (-cnt[p], p))
        keep = sorted(order[:2])
        m = [2, 2, 2, 2]
        for i, p in enumerate(keep):
            m[p] = 2 + i
        for p in (0, 1, 2, 3):
            if p not in keep:
                d = [sum(colour_dist(a, b) for a, b in zip(cv[p], cv[q])) for q in keep]
                m[p] = 2 + d.index(min(d))
        pals.append([0x0F] + cv[keep[0]] + [0x0F] + cv[keep[1]])
        pmap.append(m)
    return rooms, spr, pats, slot, pals, pmap, use


def emit():
    import cv3_enemy_ref as R
    rooms, spr, pats, slot, pals, pmap, use = build()
    pool = sorted(slot, key=lambda k: (slot[k], k))
    o = ["; generated by tools/cv3_sprites.py from the Castlevania III disassembly - do not edit",
         "; Mad Forest enemies' sprites: CV3 frames as MM4 8x8 sprites (hack/madforest_cv3.asm)",
         "", "bank $4B", "org $8440", "CBS_Pool:              ; 16 bytes per CV3 pattern"]
    off = {}
    for i, k in enumerate(pool):
        off[k] = i * 16
        o.append("  db " + ",".join(f"${v:02X}" for v in chr8(R, *k)) + f"   ; {i:3d} bank ${k[0]:02X} ${k[1]:02X} -> slot {slot[k]}")
    # per room: n, then n x (PPU lo, PPU hi, pool address lo, hi)
    o.append("CBS_Up:")
    for r in range(10):
        ks = sorted(pats[r], key=lambda k: slot[k])
        o.append(f"CBS_Up{r}:")
        o.append(f"  db {len(ks)}")
        for k in ks:
            ppu = 0x1000 + (TILE0 + slot[k]) * 16
            o.append(f"  db ${ppu & 255:02X},${ppu >> 8:02X}\n  dw CBS_Pool+{off[k]}")
    o.append("CBS_UpLo:")
    o.append("  db " + ",".join(f"CBS_Up{r}" for r in range(10)))
    o.append("CBS_UpHi:")
    o.append("  db " + ",".join(f"CBS_Up{r}>>8" for r in range(10)))
    o.append("CBS_PoolEnd:")
    o.append("  warnpc $9FAC                ; the song's header (music_mad_forest.asm)")

    # frames (bank $45, $8000 view): per room, per type: lo id, count, words (0 = none)
    o += ["", "bank $45", "org $9000"]
    bodies, names = {}, {}
    for key in sorted(spr):
        r, typ, sid = key
        b = [len(spr[key])]
        for dy, k, at, dx in spr[key]:
            b += [dy & 255, TILE0 + slot[k], at & 0xE3, dx & 255]
        b = tuple(b)
        if b not in bodies:
            bodies[b] = f"CBS_F{len(bodies)}"
        names[key] = bodies[b]
    o.append("CBS_RoomLo:")
    o.append("  db " + ",".join(f"CBS_R{r}" for r in range(10)))
    o.append("CBS_RoomHi:")
    o.append("  db " + ",".join(f"CBS_R{r}>>8" for r in range(10)))
    o.append("CBS_PalMap:                    ; per room: MM4 palette for CV3 palette 0-3")
    for r in range(10):
        o.append("  db " + ",".join(f"${v:02X}" for v in pmap[r]))
    o.append("CBS_Pal:                       ; per room: MM4 sprite palettes 2 and 3")
    for r in range(10):
        o.append("  db " + ",".join(f"${v:02X}" for v in pals[r]) + f"   ; room {r}, CV3 use {dict(use[r])}")
    for r in range(10):
        # header: per type of TYPES: lo id, count (0 = none), then table offset follows
        o.append(f"CBS_R{r}:")
        tabs = []
        for typ in TYPES:
            ids = sorted(a for (rr, t, a) in spr if rr == r and t == typ)
            if not ids:
                o.append("  db 0,0\n  dw 0")
                continue
            lo, hi = ids[0], ids[-1]
            n = (hi - lo) // 2 + 1
            o.append(f"  db ${lo:02X},{n}\n  dw CBS_R{r}T{typ:02X}")
            tabs.append((typ, lo, n))
        for typ, lo, n in tabs:
            o.append(f"CBS_R{r}T{typ:02X}:")
            ws = [names.get((r, typ, lo + 2 * i), "0") for i in range(n)]
            for i in range(0, n, 8):
                o.append("  dw " + ",".join(ws[i:i + 8]))
    for b, nm in bodies.items():
        o.append(f"{nm}:")
        o.append("  db " + ",".join(f"${v:02X}" for v in b))
    o.append("CBS_FramesEnd:")
    o.append("  warnpc $A000")
    OUT.write_text("\n".join(o) + "\n")
    tot = sum(len(pats[r]) for r in range(10))
    print(f"cv3_sprites: {OUT}: {len(pool)} patterns ({len(pool) * 16} bytes), "
          f"{sum(len(v) for v in rooms.values())} room frames, {len(bodies)} distinct, "
          f"room patterns {[len(pats[r]) for r in range(10)]}, palette maps {pmap}, use {[dict(use[r]) for r in range(10)]}")


if __name__ == "__main__":
    if not (CV3_DIR / "bank_9A.asm").exists():
        print("cv3_sprites: no CV3_DIR, keeping", OUT)
        sys.exit(0)
    emit()
