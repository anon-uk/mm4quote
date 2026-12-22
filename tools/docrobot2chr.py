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
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mm3spr, mm4spr

OUT = Path("hack/gen/docrobot_gfx.asm")
WEAPONS = Path("hack/gen/docrobot_mm3_weapons.json")
PAL_BODY = (0x0F, 0x0F, 0x27, 0x15)
PAL_FACE = (0x0F, 0x0F, 0x30, 0x37)
# MM3 frames end 16 px below the object (feet of the idle frame: dy +8, 8 rows); MM4 objects
# stand 12 px above the floor. Account for the NES OAM one-line display delay.
FLOOR_DY = -5
# Doc Robot's own poses (MM3 frame ids, bank $15) and animations ($70+: the native MM4 ids
# $00-$6F belong to the copied Robot Master patterns, below)
POSES = {"idle": [0x03, 0x08], "walk": [0x09, 0x0A, 0x0B, 0x0A], "jump": [0x06], "shoot": [0x05, 0x04]}
OWN = {
    0x70: (8, ["idle"]),      # standing (MM3 anim $01 holds $03 then $08: blink-free here)
    0x71: (6, ["walk"]),
    0x72: (8, ["jump"]),
    0x73: (6, ["shoot"]),
    0x74: (8, ["tank"]),      # E-tank: idle pose + the tank below
    0x75: (8, ["blank"]),     # underground in Drill Man's burrow: one transparent tile (MM4
                              # deletes an object whose frame draws nothing)
    0x4B: (8, [0x03, 0x08, 0x08, 0x06, 0x06, 0x06]),   # stage 7 entrance: six frames of 8 like
                              # MM4's own entrance anims $44-$4B (the intro waits for the last frame)
}
# MM4's Robot Master body animations (sprite bank $0F, ids $00-$6F) -> Doc Robot's pose, from
# the vanilla traces (tools/trace_bosses.py): airborne > 50% -> jump, moving > 50% -> walk,
# one frame -> idle, else (charging, barriers, the rain dance...) -> shoot. Frame counts and
# durations are copied byte for byte: the native AI times its states with $0540/$0570.
NATIVE_POSE = {
    0x34: "idle", 0x35: "jump", 0x38: "shoot",                      # Bright
    0x41: "idle", 0x42: "jump", 0x43: "shoot", 0x6E: "shoot",       # Toad
    0x29: "idle", 0x2A: "shoot", 0x2C: "jump", 0x2D: "jump", 0x2E: "shoot", 0x2F: "jump", 0x30: "jump",  # Drill
    0x39: "idle", 0x3A: "shoot", 0x3B: "jump", 0x3C: "jump",        # Pharaoh
    0x09: "idle", 0x0A: "walk", 0x0B: "walk", 0x0C: "jump", 0x0D: "jump", 0x11: "shoot",  # Ring
    0x12: "idle", 0x13: "shoot", 0x14: "jump", 0x15: "shoot", 0x1C: "shoot",              # Dust
    0x1D: "shoot", 0x1E: "shoot", 0x24: "idle", 0x26: "walk", 0x28: "walk",               # Dive
    0x02: "idle", 0x03: "walk", 0x04: "shoot", 0x05: "shoot", 0x06: "jump",               # Skull
}
TILE_LIMIT = 80          # body tiles $A0-$EF: $F0-$FF take each pattern's projectile tiles
TANK = ['01111110', '12222221', '12333321', '12333321', '12111121', '12122221', '12122221', '12111221',
        '12122221', '12122221', '12111121', '12333321', '12333321', '12222221', '01111110', '00000000']

def rows_tile(rows):
    return bytes(sum((int(c) & 1) << (7 - x) for x, c in enumerate(r)) for r in rows) + \
           bytes(sum((int(c) >> 1) << (7 - x) for x, c in enumerate(r)) for r in rows)

def build():
    mm3 = mm3spr.MM3()
    m0f = mm4spr.Mapper(0x0E, 0x0F)
    tiles, tid = [], {}
    def T(raw):
        if raw not in tid: tid[raw] = len(tiles); tiles.append(raw)
        return 0xA0 + tid[raw]
    tank = [T(rows_tile(TANK[0:8])), T(rows_tile(TANK[8:16]))]
    data, ptr = bytearray(), []
    def put(lo, hi, i, raw):
        ptr.append((lo + i, hi + i, 0xB800 + len(data))); data.extend(raw)
    # one sprite definition per Doc Robot frame (and the E-tank variant of the idle frame)
    sids, state = {}, {"sid": 1, "oset": 0}
    def frame_sid(key):
        if key in sids: return sids[key]
        if key == "blank":
            sid, oset = state["sid"], state["oset"]
            put(0xBC00, 0xBD00, oset, bytes([0xF8, 0xFC])); put(0xBC00, 0xBD00, oset + 1, bytes([0xF8, 0xFC]))
            put(0xB800, 0xBA00, sid, bytes([0, oset, T(bytes(16)), 2]))
            sids[key] = sid; state["sid"] += 1; state["oset"] += 2
            return sid
        f, tank_too = (0x03, True) if key == "tank" else (key, False)
        if key == "skull_fire":
            f = 4
        conv, offs = [], [bytearray(), bytearray()]
        for flip in (0, 1):
            for t, at, dy, dx in mm3.frame(f, flip):
                if flip == 0:
                    assert at & 3 in (1, 2), (hex(f), at)      # face / body palettes only
                    conv += [T(mm3.tile(t)), (at & 0xE0) | (3 if at & 3 == 1 else 2)]
                if key == "skull_fire" and t == 189:
                    # Align the barrel with the copied Skull pattern's ±20,-8 socket.
                    dx += -2 if flip else 2
                    dy -= 6
                offs[flip] += bytes([(dy + FLOOR_DY) & 255, dx & 255])
        if tank_too:
            conv += [tank[0], 3, tank[1], 3]
            offs[0] += bytes([243, 6, 251, 6]); offs[1] += bytes([243, 242, 251, 242])
        sid, oset = state["sid"], state["oset"]
        put(0xBC00, 0xBD00, oset, bytes(offs[0])); put(0xBC00, 0xBD00, oset + 1, bytes(offs[1]))
        put(0xB800, 0xBA00, sid, bytes([len(conv) // 2 - 1, oset]) + bytes(conv))
        sids[key] = sid; state["sid"] += 1; state["oset"] += 2
        return sid
    def seq(items):
        out = []
        for it in items:
            out += [it] if it in ("tank", "blank") else POSES[it] if isinstance(it, str) else [it]
        return out
    for aid, (dur, items) in OWN.items():
        fr = [frame_sid(k) for k in seq(items)]
        put(0xBE00, 0xBF00, aid, bytes([len(fr) - 1, dur]) + bytes(fr))
    # Native AI may set $0540 past an animation's count (Skull Man's jump uses frames 3-4 of
    # anim $06, which lists 3): copy every frame byte up to the next animation's header
    ptrs = sorted({m0f.b1(0xBE00 + a) | m0f.b1(0xBF00 + a) << 8 for a in range(0x70)})
    for aid in range(0x00, 0x70):
        if aid == 0x4B or aid in OWN: continue
        p, hdr, dur, native = mm4spr.anim(m0f, aid)
        nxt = min([q for q in ptrs if q > p], default=p + 2 + len(native))
        native = list(m0f.rd(p + 2, max(len(native), min(nxt - p - 2, 32))))
        pose = seq([NATIVE_POSE.get(aid, "idle")])
        fr = [0 if n == 0 else frame_sid(pose[i % len(pose)]) for i, n in enumerate(native)]
        if aid == 5:
            # $A990 increments the frame when each shot fires (2->3, 5->6, 8->9).
            fr = [frame_sid("skull_fire" if i in (2,3,5,6,8,9) else 5)
                  for i in range(len(native))]
        count = (hdr & 0x7F)                      # the native count (frames past it stay reachable)
        put(0xBE00, 0xBF00, aid, bytes([count, dur]) + bytes(fr))
    # paired MM3 weapons (tools/docrobot_mm3weapons.py): frames whose tiles are streamed with
    # their MM4 pattern's tiles ($85-$8F / $F0-$FF), animations $76-$80
    for w in json.loads(WEAPONS.read_text()):
        wsid = {}
        for key, fd in w["frames"].items():
            sid, oset = state["sid"], state["oset"]
            for flip in (0, 1):
                put(0xBC00, 0xBD00, oset + flip, bytes(v & 255 for dy, dx in fd["offsets"][flip] for v in (dy, dx)))
            put(0xB800, 0xBA00, sid, bytes([len(fd["sprites"]) - 1, oset]) + bytes(v for sp in fd["sprites"] for v in sp))
            wsid[int(key, 16)] = sid; state["sid"] += 1; state["oset"] += 2
        for aid, dur, fs in w["anims"]:
            assert aid not in OWN and aid >= 0x70, hex(aid)
            put(0xBE00, 0xBF00, aid, bytes([len(fs) - 1, dur]) + bytes(wsid[f] for f in fs))
    # The helmet stays in one piece. Broken shoulders and boots lie on either side.
    armor = [(T(mm3.tile(t)), (at & 0xC0) | (3 if at & 3 == 1 else 2))
             for t, at, _, _ in mm3.frame(3)]
    heap = [(18,-7,-12,0), (19,-7,-4,0), (0,-8,-12,0), (3,-8,-4,0),
            (1,0,-12,0), (4,0,-4,0), (6,-16,-4,0x80), (9,8,-4,0x80),
            (9,-21,4,0x40), (12,-13,4,0), (6,-5,4,0), (11,3,4,0), (9,11,4,0)]
    # Dive Man room 14, overlay $49, Wire object $C2 animation $51.
    # Mid_WireTiles streams the two rows of the W capsule into $F0-$F7.
    mapper = mm4spr.Mapper(0x0C, 0x0D)
    _, flags, duration, wire = mm4spr.anim(mapper, 0x51)
    assert wire == [0xEB, 0xEC]
    for phase in range(6):
        sid, os = state["sid"], state["oset"]
        state["sid"] += 1
        state["oset"] += 2
        bits, xy = [], []
        if phase in (3, 4):
            _, _, pieces, offsets = mm4spr.sprite(mapper, wire[phase-3], flags & 128)
            for (tile, _), (dy, dx) in zip(pieces, offsets):
                bits += [0xF0 + (tile & 3) + ((tile & 8) >> 1), 3]
                xy += [(dy+6)&255, 28+dx]
        for part, x, y, flip in heap:
            if phase < 3:
                x += (1 if x >= 0 else -1) * (3, 9, 5)[phase]
                y -= (10, 18, 7)[phase] + (part%4)*3
            t, pal = armor[part]
            bits += [t, pal ^ flip]
            xy += [(y-1)&255, x&255]
        for flip in range(2):
            put(0xBC00,0xBD00,os+flip,bytes(xy))
        put(0xB800,0xBA00,sid,bytes([len(bits)//2-1,os]+bits))
        if phase != 4:
            anim = [1, duration, sid, sid+1] if phase == 3 else [0, 8, sid]
            put(0xBE00,0xBF00,0x81+phase,bytes(anim))
    assert state["sid"] < 256 and state["oset"] < 256, state
    assert len(tiles) <= TILE_LIMIT, (len(tiles), "boss CHR (tiles $F0-$FF are the patterns')")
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
    at(0xA000, b"".join(tiles) + bytes(TILE_LIMIT * 16 - len(tiles) * 16))
    at(0xA800, bytes(data))
    for lo, hi, a in ptr:
        a -= 0x1000
        at(lo, [a & 255]); at(hi, [a >> 8])
    L += ["", "define DOC_PAL_BODY " + ",".join(f"${v:02X}" for v in PAL_BODY),
          "define DOC_PAL_FACE " + ",".join(f"${v:02X}" for v in PAL_FACE)]
    # A separate, scorched copy leaves the final encounter untouched.
    damaged = bytearray(b"".join(tiles).ljust(1280,b"\0"))
    for i in range(2,len(tiles)):
        for y in range(8):
            off = i*16+y
            if (i*3+y)%5 == 0:
                damaged[off+8] &= 0x92
            if i%4 == 2:
                crack = 0x80 >> ((y//2+i)%7)
                damaged[off] &= 255-crack
                damaged[off+8] &= 255-crack
    L.append("bank $5E")
    at(0x8C00,damaged)
    L.append("bank $29")
    at(0xBBC4,[15,15,0x27,0x07,15,15,0x30,0x27,0x5E,80,0x8C,0x1A,255])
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
