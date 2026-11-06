"""Doc Robot (Mega Man 3) as the Skull-slot boss: sprites from MM3's own data.
Writes hack/gen/docrobot_gfx.asm: bank $51 tiles ($A000, loaded by the arena's sprite set
to sprite tiles $A0+), metadata $A800-$B7FF and pointer tables $B800-$BFFF, in MM4's
sprite format (tools/mm4spr.py). The boss types draw from sprite bank $51 ($DFFA table).
Needs build/mm3/mm3.nes (tools/mm3_rom.sh); without it the committed output is kept.
Colours: MM3's own (user, 2026-11-05: keep the stock red).
  boss palette 2 = body   $0F $0F $27 $15   (MM3 sprite palette 2)
  boss palette 3 = face   $0F $0F $30 $37   (MM3 global sprite palette 1)
    python3 -I tools/docrobot2chr.py [preview.png]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mm3spr, mm4spr

OUT = Path("hack/gen/docrobot_gfx.asm")
PAL_BODY = (0x0F, 0x0F, 0x27, 0x15)
PAL_FACE = (0x0F, 0x0F, 0x30, 0x37)
# MM3 frames end 16 px below the object (feet of the idle frame: dy +8, 8 rows); MM4 objects
# stand with their feet 12 px below (Mega Man's idle frame: dy +4): every frame 4 px up
FLOOR_DY = -4
# MM4-side animation id -> MM3 Doc Robot animation (bank $15) or ('mm4', native player anim)
ANIMS = {
    1: 0x01,          # idle (frames $03/$08)
    2: 0x05,          # walk ($09 $0A $0B $0A)
    3: 0x03,          # jump ($06)
    4: 0x02,          # shoot ($05 $04 $04 $04)
    5: 0x05,          # committed rush: walk cycle
    14: 0x01,         # E-tank: idle pose + the tank below
    0x4B: (8, [0x03, 0x08, 0x08, 0x06, 0x06, 0x06]),   # stage 7 entrance: six frames of 8 like
                      # MM4's own entrance anims $44-$4B (the intro waits for the last frame)
    10: ("mm4", 0x18),  # shot objects (type $CF) keep MM4's buster pellets for now
    13: ("mm4", 0x20),
}
SHOTS = {11: 0x05, 12: 0x06}   # 8x8 weapon silhouettes from MM4 player CHR (bank $00)
TANK = ['01111110', '12222221', '12333321', '12333321', '12111121', '12122221', '12122221', '12111221',
        '12122221', '12122221', '12111121', '12333321', '12333321', '12222221', '01111110', '00000000']

def rows_tile(rows):
    return bytes(sum((int(c) & 1) << (7 - x) for x, c in enumerate(r)) for r in rows) + \
           bytes(sum((int(c) >> 1) << (7 - x) for x, c in enumerate(r)) for r in rows)

def build():
    mm3 = mm3spr.MM3()
    van = Path("build/vanilla.nes").read_bytes()[16:]
    m4 = mm4spr.Mapper(0x0C, 0x0D)
    tiles, tid = [], {}
    def T(raw):
        if raw not in tid: tid[raw] = len(tiles); tiles.append(raw)
        return 0xA0 + tid[raw]
    tank = [T(rows_tile(TANK[0:8])), T(rows_tile(TANK[8:16]))]
    data, ptr = bytearray(), []
    def put(lo, hi, i, raw):
        ptr.append((lo + i, hi + i, 0xB800 + len(data))); data.extend(raw)
    sid, oset = 1, 0
    for aid, src in ANIMS.items():
        frames = []
        if isinstance(src, tuple) and src[0] == "mm4":   # MM4 player shot art, as before
            _, hdr, dur, fr = mm4spr.anim(m4, src[1])
            for f in fr:
                _, off, ts, _ = mm4spr.sprite(m4, f, bool(hdr & 128))
                conv = []
                for t, at in ts:
                    conv += [T(van[t * 16:t * 16 + 16]), (at & 0xE0) | 2 | (at & 1)]
                offs = []
                for flip in (0, 1):
                    o = m4.b1(0xBC00 + off + flip) | m4.b1(0xBD00 + off + flip) << 8
                    offs.append(m4.rd(o, len(ts) * 2))
                frames.append((conv, offs))
        else:
            dur, fr = src if isinstance(src, tuple) else mm3.anim(src)   # (duration, MM3 frames) or MM3 anim
            for f in fr:
                conv, offs = [], [bytearray(), bytearray()]
                for flip in (0, 1):
                    for t, at, dy, dx in mm3.frame(f, flip):
                        if flip == 0:
                            assert at & 3 in (1, 2), (hex(f), at)      # face / body palettes only
                            conv += [T(mm3.tile(t)), (at & 0xE0) | (3 if at & 3 == 1 else 2)]
                        offs[flip] += bytes([(dy + FLOOR_DY) & 255, dx & 255])
                frames.append((conv, offs))
        new = []
        for conv, offs in frames:
            if aid == 14:
                conv = conv + [tank[0], 3, tank[1], 3]
                offs = [offs[0] + bytes([243, 6, 251, 6]), offs[1] + bytes([243, 242, 251, 242])]
            put(0xBC00, 0xBD00, oset, bytes(offs[0])); put(0xBC00, 0xBD00, oset + 1, bytes(offs[1]))
            put(0xB800, 0xBA00, sid, bytes([len(conv) // 2 - 1, oset]) + bytes(conv))
            new.append(sid); sid += 1; oset += 2
        put(0xBE00, 0xBF00, aid, bytes([len(new) - 1, dur]) + bytes(new))
    for aid, t in SHOTS.items():
        put(0xBC00, 0xBD00, oset, bytes([252, 252])); put(0xBC00, 0xBD00, oset + 1, bytes([252, 252]))
        put(0xB800, 0xBA00, sid, bytes([0, oset, T(van[t * 16:t * 16 + 16]), 3]))
        put(0xBE00, 0xBF00, aid, bytes([0, 8, sid])); sid += 1; oset += 2
    assert len(tiles) <= 96, (len(tiles), "boss CHR")
    assert len(data) < 0x1000, len(data)
    return tiles, data, ptr

def emit(tiles, data, ptr):
    L = ["; generated by tools/docrobot2chr.py from Mega Man 3's Doc Robot (tools/mm3spr.py) - do not edit",
         f"; {len(tiles)} boss tiles at $51:$A000, metadata $A800, pointer tables $B800-$BFFF"]
    def at(addr, raw):
        L.append(f"org ${addr:04X}")
        for i in range(0, len(raw), 16):
            L.append("  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]))
    L.append("bank $51")
    at(0xA000, b"".join(tiles) + bytes(1536 - len(tiles) * 16))
    at(0xA800, bytes(data))
    for lo, hi, a in ptr:
        a -= 0x1000
        at(lo, [a & 255]); at(hi, [a >> 8])
    L += ["", "define DOC_PAL_BODY " + ",".join(f"${v:02X}" for v in PAL_BODY),
          "define DOC_PAL_FACE " + ",".join(f"${v:02X}" for v in PAL_FACE)]
    OUT.write_text("\n".join(L) + "\n")

def preview(tiles, path):
    sys.path.insert(0, "tools")
    import plains2chr as P
    from PIL import Image
    mm3 = mm3spr.MM3()
    pals = {2: PAL_BODY, 3: PAL_FACE}
    fr = [0x03, 0x08, 0x05, 0x04, 0x06, 0x09, 0x0A, 0x0B]
    im = Image.new("RGB", (len(fr) * 48, 56), (90, 110, 140)); px = im.load()
    for k, f in enumerate(fr):
        for t, at, dy, dx in mm3.frame(f):
            raw = mm3.tile(t); p = pals[3 if at & 3 == 1 else 2]
            for y in range(8):
                for x in range(8):
                    v = ((raw[y] >> (7 - x)) & 1) | (((raw[y + 8] >> (7 - x)) & 1) << 1)
                    xx, yy = (7 - x if at & 0x40 else x), (7 - y if at & 0x80 else y)
                    if v: px[k * 48 + 24 + dx + xx, 40 + dy + yy] = tuple(P.NES[p[v]])
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(path)

if __name__ == "__main__":
    if not mm3spr.available():
        print("Doc Robot: build/mm3/mm3.nes absent (tools/mm3_rom.sh); keeping committed", OUT)
        sys.exit(0)
    tiles, data, ptr = build()
    emit(tiles, data, ptr)
    if len(sys.argv) > 1: preview(tiles, sys.argv[1])
    print(f"Doc Robot: {len(tiles)} boss tiles, {len(data)} metadata bytes")
