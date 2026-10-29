# Curly in place of Eddie (user, 2026-10-29): MM4's item robot (enemy $31 -> object type $42,
# $32 -> $43) keeps its AI, but draws Cave Story's Curly (CSE2 NpcRegu.pbm, ActNpc117's
# left-facing frames) from a sprite bank of its own:
#   bank $4C ($A000): anim / frame / offset tables for anims $58-$5A (Curly) and $6D (MM4's
#     teleport beam, copied); MM4's object-type table points types $42/$43 at it
#   bank $4B ($9000): Curly's 16 tiles, streamed into sprite tiles $E0-$EF (Eddie's) while
#     one is on screen (hack/curly.asm)
# Colours (user's option B, docs/curly_preview.png): hair and face in palette 1 (Quote's
# face: black, white, pale yellow), the outfit in palette 0 (Quote's body: red with the
# Polar Star, it follows the weapon).
#   python3 -I tools/curly2chr.py        (run by build.sh) -> hack/gen/curly_gfx.asm
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pbm import Bmp

CS = "CSE2/game_english/data/"
TILE_BANK, SPRITE_BANK = 0x4B, 0x4C
TILE0 = 0xE0
# NpcRegu.pbm colours -> palette index, top (palette 1) / bottom (palette 0) half
TOP = {33: 2, 34: 2, 35: 1, 36: 3, 37: 3, 38: 3, 39: 3, 40: 1, 41: 1, 42: 1}
BOT = {33: 2, 34: 2, 35: 1, 36: 2, 37: 2, 38: 1, 39: 1, 40: 1, 41: 3, 42: 3}
# frames (ActNpc117 rcLeft, y 96): stand, walk A, walk B, the "giving" pose
CELLS = {"stand": 0, "walkA": 16, "walkB": 32, "give": 48}
# Eddie's anims, same lengths and timing (his AI acts on frame numbers 4 and 7 of $59):
# $5A walking in, $59 the item comes out, $58 standing after
ANIMS = {0x5A: (4, ["walkA", "stand", "walkB"]),
         0x59: (2, ["stand", "give", "give", "give", "give", "give", "give", "give"]),
         0x58: (8, ["stand"] * 10 + ["give"])}

def chr_bytes(rows):
    lo = bytes(sum(((v & 1) << (7 - x)) for x, v in enumerate(r)) for r in rows)
    hi = bytes(sum((((v >> 1) & 1) << (7 - x)) for x, v in enumerate(r)) for r in rows)
    return lo + hi

def build():
    b = Bmp(CS + "Npc/NpcRegu.pbm")
    tiles, tile_id, frames = [], {}, {}
    for name, cx in CELLS.items():
        pieces = []
        for ty in (0, 1):
            cmap, pal = (TOP, 1) if ty == 0 else (BOT, 0)
            for tx in (0, 1):
                rows = tuple(tuple(cmap.get(b.px(cx + tx * 8 + x, 96 + ty * 8 + y), 0) if b.px(cx + tx * 8 + x, 96 + ty * 8 + y) else 0
                                   for x in range(8)) for y in range(8))
                if not any(any(r) for r in rows):
                    continue
                if rows not in tile_id:
                    tile_id[rows] = TILE0 + len(tiles)
                    tiles.append(rows)
                pieces.append((tile_id[rows], pal, ty * 8 - 8, tx * 8 - 8))     # feet at y+8, as Eddie's
        frames[name] = pieces
    assert len(tiles) <= 16, f"Curly needs {len(tiles)} tiles (Eddie's slots $E0-$EF hold 16)"
    return tiles, frames

def main():
    tiles, frames = build()
    van = open("build/vanilla.nes", "rb").read()[16:]
    rd37 = lambda a: van[(0x36 if a < 0xA000 else 0x37) * 0x2000 + (a & 0x1FFF)]
    # bank $4C ($A000-$BFFF): data from $A000, tables at $B800-$BFFF
    blob = bytearray(0x2000)
    ptr = [0xA000]
    def put(data):
        a = ptr[0]; blob[a - 0xA000: a - 0xA000 + len(data)] = data; ptr[0] += len(data)
        assert ptr[0] < 0xB800
        return a
    def setp(lo, i, a):
        hi = {0xB800: 0xBA00, 0xB900: 0xBB00, 0xBC00: 0xBD00, 0xBE00: 0xBF00}[lo]
        blob[lo - 0xA000 + i], blob[hi - 0xA000 + i] = a & 0xFF, a >> 8
    # offset sets: one per frame layout, k (facing left) and k + 1 (mirrored)
    fid, oset_of = {}, {}
    nexto = [0]
    for n, (name, pcs) in enumerate(frames.items()):
        key = tuple((dy, dx) for _, _, dy, dx in pcs)
        if key not in oset_of:
            k = nexto[0]; nexto[0] += 2; oset_of[key] = k
            setp(0xBC00, k, put(bytes(v & 0xFF for dy, dx in key for v in (dy, dx))))
            setp(0xBC00, k + 1, put(bytes(v & 0xFF for dy, dx in key for v in (dy, -dx - 8))))
        fid[name] = 1 + n
        setp(0xB800, fid[name], put(bytes([len(pcs) - 1, oset_of[key]]) + bytes(b for t, p, _, _ in pcs for b in (t, p))))
    for a, (dur, names) in ANIMS.items():
        setp(0xBE00, a, put(bytes([len(names) - 1, dur]) + bytes(fid[n] for n in names)))
    # anim $6D (leaving: MM4's teleport beam, tiles $33-$37 of the resident page): copied as is
    ap = rd37(0xBE00 + 0x6D) | rd37(0xBF00 + 0x6D) << 8
    hdr, dur = rd37(ap), rd37(ap + 1)
    fr = [rd37(ap + 2 + i) for i in range((hdr & 0x7F) + 1)]
    tbl_lo, tbl_hi = (0xB900, 0xBB00) if hdr & 0x80 else (0xB800, 0xBA00)
    new_ids = {}
    for f in dict.fromkeys(fr):
        sp = rd37(tbl_lo + f) | rd37(tbl_hi + f) << 8
        cnt, os_ = rd37(sp) + 1, rd37(sp + 1)
        data = bytes(rd37(sp + 2 + i) for i in range(2 * cnt))
        for k in (os_, os_ + 1):
            op = rd37(0xBC00 + k) | rd37(0xBD00 + k) << 8
            setp(0xBC00, nexto[0] + (k - os_), put(bytes(rd37(op + i) for i in range(2 * cnt))))
        new_ids[f] = 0x40 + len(new_ids)
        setp(0xB800, new_ids[f], put(bytes([cnt - 1, nexto[0]]) + data))
        nexto[0] += 2
    setp(0xBE00, 0x6D, put(bytes([hdr & 0x7F, dur]) + bytes(new_ids[f] for f in fr)))
    L = ["; generated by tools/curly2chr.py: Curly in place of Eddie (object types $42/$43)",
         f"bank ${TILE_BANK:02X}", "org $9000", "Curly_Tiles:"]
    for rows in tiles + [((0,) * 8,) * 8] * (16 - len(tiles)):
        L.append("  db " + ", ".join(f"${v:02X}" for v in chr_bytes(rows)))
    L += [f"bank ${SPRITE_BANK:02X}", "org $A000"]
    for i in range(0, 0x2000, 32):
        L.append("  db " + ", ".join(f"${v:02X}" for v in blob[i:i + 32]))
    L += ["", "; MM4's object type -> sprite bank table ($3EDFFA): Eddie's types use Curly's bank",
          "bank $3F", "org $E03C", f"  db ${SPRITE_BANK:02X}, ${SPRITE_BANK:02X}"]
    open("hack/gen/curly_gfx.asm", "w").write("\n".join(L) + "\n")
    print(f"Curly: {len(tiles)} tiles, {len(frames)} frames, anims $58-$5A + $6D")

if __name__ == "__main__":
    main()
