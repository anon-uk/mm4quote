"""Misery (Cave Story) as Toad Man's replacement: sprites from CSE2's NpcMiza.pbm (in the repo).
Writes hack/gen/misery_gfx.asm:
  bank $55 $8000: tiles, loaded by Toad's arena sprite set $2E (bank $29) to sprite tiles $A0+
  bank $57 (sprite bank of the Misery object types, $A000 window): sprites, offset sets,
          anims, in MM4's format (tools/mm4spr.py)
Two sprite palettes (layered where a tile uses both):
  2: 0F 02 30  black, navy, white   (hair, skin, outlines, orbs)
  3: 1A 0A 10  green, dark green, grey  (dress, shading)
Frames face left as drawn (MM4's unflipped objects face left).
    python3 -I tools/misery2chr.py [preview.png]
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image

SHEET = "CSE2/game_english/data/Npc/NpcMiza.pbm"
OUT = "hack/gen/misery_gfx.asm"
TILE0 = 0xA0
PAL = {2: (0x0F, 0x02, 0x30), 3: (0x1A, 0x0A, 0x10)}
# sheet colour -> (palette, index); (0,0,0) is transparent
COL = {(0, 0, 16): (2, 1), (16, 0, 99): (2, 2), (239, 234, 226): (2, 3), (49, 90, 144): (2, 2),
       (66, 140, 53): (3, 1), (16, 86, 8): (3, 2), (156, 173, 193): (3, 3), (70, 70, 70): (3, 3),
       (123, 111, 115): (3, 3), (152, 119, 90): (3, 2)}
# sprite id: source rect (all multiples of 8)
SPRITES = {
    1: (0, 0, 16, 16),      # idle
    2: (16, 0, 32, 16),     # blink
    3: (64, 0, 80, 16),     # cast (arms up)
    4: (80, 0, 96, 16),     # charge flash A
    6: (16, 48, 32, 64),                                               # orb (CS 248)
    9: (48, 48, 64, 64),    # teleport sparkle (CS 249)
    10: (16, 32, 32, 48), 12: (32, 32, 48, 48),                        # lightning ball (CS 250)
    13: (80, 32, 96, 64),                                              # lightning bolt (CS 251)
    16: (48, 32, 64, 48),                                              # bat orbiting (CS 252 frame 0)
    17: (112, 32, 128, 48), 18: (128, 32, 144, 48),                    # bat flying
}
# per-sprite colour overrides: the bolt is drawn white (dark navy in the sheet, unseen here)
OVERRIDE = {13: {(0, 0, 16): (2, 3)}}
# one palette only (halves their sprite width: the 8-sprites-per-scanline budget with
# several orbs/bats on a row): nearest of palette 2's black / navy / white
SINGLE = (6, 9, 10, 12, 16, 17, 18)
PAL2_RGB = {(0, 0, 16): 1, (16, 0, 99): 2, (239, 234, 226): 3}
# mirrored copies (no new tiles): id -> (source id, 0x40 h-flip | 0x80 v-flip)
MIRRORS = {7: (6, 0x40), 8: (6, 0x80), 11: (10, 0x40), 14: (13, 0x40), 19: (17, 0x40)}
# anim id: (frame duration, sprite ids). Sprite 0 = nothing drawn.
ANIMS = {
    0x01: (12, [1, 1, 1, 1, 1, 1, 1, 2]),   # hover, blinking
    0x02: (1, [4, 1]),                      # charging: white flash (user: no second flash frame)
    0x03: (255, [3]),                       # casting
    0x04: (255, [15]),                      # vanished: one transparent tile (MM4 deletes objects drawing nothing)
    0x05: (2, [6, 7, 8]),                   # orb
    0x06: (255, [9]),                       # sparkle
    0x07: (3, [10, 11]),                    # lightning ball drifting
    0x08: (2, [11, 12]),                    # lightning ball about to strike
    0x09: (1, [13, 14]),                    # lightning bolt
    0x0A: (255, [20]),                      # falling block (CS 279)
    0x0B: (255, [16]),                      # bat orbiting
    0x0C: (4, [17, 18]),                    # bat flying at Quote
}
DEFS, OSETS, ANIMT = 0xB800, 0xBC00, 0xBE00   # pointer tables (lo; hi at +$200 / +$100)
DATA = 0xA000                                  # bank $57 data at $A000

def chr_tile(px):
    lo = bytes(sum(((px[y][x] & 1) << (7 - x)) for x in range(8)) for y in range(8))
    hi = bytes(sum((((px[y][x] >> 1) & 1) << (7 - x)) for x in range(8)) for y in range(8))
    return lo + hi

def build():
    im = Image.open(SHEET).convert("RGB")
    tiles, tid, sprites = [], {}, {}
    for sid, (x0, y0, x1, y1) in SPRITES.items():
        w,h=x1-x0,y1-y0
        small_bat=sid in (16,17,18)
        if small_bat:w=h=8
        pieces = []
        for ty in range(0, h, 8):
            for tx in range(0, w, 8):
                for pal in (2, 3):
                    px = [[0] * 8 for _ in range(8)]
                    for y in range(8):
                        for x in range(8):
                            c = im.getpixel((x0+(tx+x)*2+1,y0+(ty+y)*2+1)) if small_bat else im.getpixel((x0+tx+x,y0+ty+y))
                            if c == (0, 0, 0): continue
                            ov = OVERRIDE.get(sid, {})
                            if sid in SINGLE:
                                ov = {c: (2, PAL2_RGB[min(PAL2_RGB, key=lambda k: sum((a - b) ** 2 for a, b in zip(k, c if sum(c) > 120 or c == (0, 0, 16) else (16, 0, 99))))])}
                            p, i = ov[c] if c in ov else COL[c] if c in COL else COL[min(COL, key=lambda k: sum((a - b) ** 2 for a, b in zip(k, c)))]
                            if p == pal: px[y][x] = i
                    if not any(v for row in px for v in row): continue
                    t = chr_tile(px)
                    if t not in tid: tid[t] = len(tiles); tiles.append(t)
                    pieces.append((TILE0 + tid[t], pal, ty - h // 2, tx - w // 2))
        # Optimize scanline pressure before sprite count. Shift both palette
        # grids together: extra transparent padding can replace four sprites on
        # a crowded row with three, preserving every source pixel and colour.
        pixels={pal:{} for pal in (2,3)}
        for t,pal,dy,dx in pieces:
            raw=tiles[t-TILE0]
            for y in range(8):
                for x in range(8):
                    v=(raw[y]>>(7-x)&1)|((raw[y+8]>>(7-x)&1)<<1)
                    if v:pixels[pal][dx+x,dy+y]=v
        candidates=[]
        for oy in range(8):
            layout=[]
            for pal,px in pixels.items():
                if not px:continue
                _,ox=min((len({((x-ox)//8,(y-oy)//8) for x,y in px}),ox) for ox in range(8))
                for bx,by in sorted({((x-ox)//8,(y-oy)//8) for x,y in px}):
                    layout.append((pal,oy+by*8,ox+bx*8))
            peak=max(sum(dy<=y<dy+8 for _,dy,_ in layout) for y in range(-24,24))
            candidates.append((peak,len(layout),layout))
        _,_,layout=min(candidates,key=lambda v:v[:2])
        packed=[]
        for pal,dy,dx in layout:
            tile=chr_tile([[pixels[pal].get((dx+x,dy+y),0) for x in range(8)] for y in range(8)])
            if tile not in tid:tid[tile]=len(tiles);tiles.append(tile)
            packed.append((TILE0+tid[tile],pal,dy,dx))
        sprites[sid]=sorted(packed,key=lambda p:(p[2],p[3],p[1]))
    blank = bytes(16)                          # sprite 15: an invisible tile
    if blank not in tid: tid[blank] = len(tiles); tiles.append(blank)
    sprites[15] = [(TILE0 + tid[blank], 2, -8, -8)]
    # sprite 20: the falling block (CS 279 is a tileset block): a 32x32 stone block from 4
    # tiles - corner, top edge, side edge, face - mirrored into place (palette 3 greys/greens)
    def T(rows):
        return chr_tile([[int(c) for c in r] for r in rows])
    corner = T(["22222222", "21111111", "21333333", "21333333", "21333333", "21333333", "21333333", "21333333"])
    top = T(["22222222", "11111111", "33333333", "33333333", "33333333", "33333333", "33333333", "33333333"])
    side = T(["21333333"] * 8)
    face = T(["33333333", "33333333", "33333333", "33333233", "33333333", "33333333", "32333333", "33333333"])
    ids = {}
    for name, t in (("c", corner), ("t", top), ("s", side), ("f", face)):
        if t not in tid: tid[t] = len(tiles); tiles.append(t)
        ids[name] = TILE0 + tid[t]
    pcs = []
    for ty in range(4):
        for tx in range(4):
            edge_y, edge_x = ty in (0, 3), tx in (0, 3)
            name = "c" if edge_y and edge_x else "t" if edge_y else "s" if edge_x else "f"
            flip = (0x40 if tx == 3 else 0) | (0x80 if ty == 3 else 0)
            pcs.append((ids[name], 3 | flip, ty * 8 - 16, tx * 8 - 16))
    sprites[20] = pcs
    for sid, (src, fl) in MIRRORS.items():
        mir = []
        for t, p, dy, dx in sprites[src]:
            h = 8 * (1 + max((abs(q[2]) for q in sprites[src]), default=0) // 8)
            mir.append((t, p ^ fl, (-dy - 8) if fl & 0x80 else dy, (-dx - 8) if fl & 0x40 else dx))
        sprites[sid] = mir
    used=sorted({t for pcs in sprites.values() for t,_,_,_ in pcs})
    remap={t:TILE0+i for i,t in enumerate(used)}
    tiles=[tiles[t-TILE0] for t in used]
    sprites={sid:[(remap[t],p,y,x) for t,p,y,x in pcs] for sid,pcs in sprites.items()}
    assert len(tiles)<=0x60,len(tiles)
    return tiles,sprites

def emit(tiles, sprites):
    L = ["; generated by tools/misery2chr.py from CSE2's NpcMiza.pbm - do not edit", "",
         "bank $55", "org $8000", f"; {len(tiles)} sprite tiles (to $A0+)"]
    blob = b"".join(tiles)
    for i in range(0, len(blob), 16):
        L.append("  db " + ", ".join(f"${v:02X}" for v in blob[i:i + 16]))
    data, ptrs = [], {}
    def put(lo, idx, b):
        ptrs[(lo, idx)] = DATA + len(data); data.extend(b)
    for sid, pcs in sprites.items():
        os_ = 2 * sid
        put(OSETS, os_, [v & 255 for t, p, dy, dx in pcs for v in (dy, dx)])            # as drawn: left
        put(OSETS, os_ + 1, [v & 255 for t, p, dy, dx in pcs for v in (dy, -dx - 8)])   # facing right
        put(DEFS, sid, [len(pcs) - 1, os_] + [v for t, p, dy, dx in pcs for v in (t, p)])
    for aid, (dur, frames) in ANIMS.items():
        put(ANIMT, aid, [len(frames) - 1, dur] + frames)
    assert DATA + len(data) <= 0xB800
    # Undefined animation pointers historically read $FF in the expanded ROM.
    # Explicitly retain the high-byte table's padding when later banks are emitted;
    # xkas otherwise extends the file with zeros and native intro anims delete her.
    L += ["", "bank $57", "org $BF00", "  fill $0100,$FF", f"org ${DATA:04X}"]
    for i in range(0, len(data), 16):
        L.append("  db " + ", ".join(f"${v:02X}" for v in data[i:i + 16]))
    hi = {DEFS: 0xBA00, OSETS: 0xBD00, ANIMT: 0xBF00}
    for (lo, idx), a in sorted(ptrs.items()):
        L += [f"org ${lo + idx:04X}", f"  db ${a & 255:02X}", f"org ${hi[lo] + idx:04X}", f"  db ${a >> 8:02X}"]
    L += ["", f"define MISERY_TILES ${len(tiles):02X}",
          f"define MISERY_PAGES ${(len(tiles)+15)//16:02X}",
          "; sprite palettes 2-3 for the arena (room sprite set $2E's first 8 bytes)",
          "define MISERY_PAL2 " + ", ".join(f"${v:02X}" for v in (0x0F,) + PAL[2]),
          "define MISERY_PAL3 " + ", ".join(f"${v:02X}" for v in (0x0F,) + PAL[3])]
    open(OUT, "w").write("\n".join(L) + "\n")

def preview(tiles, sprites, path):
    import plains2chr as P
    rgb = {p: [(0, 0, 0)] + [tuple(P.NES[c]) for c in PAL[p]] for p in PAL}
    out = Image.new("RGB", (len(sprites) * 36, 44), (40, 80, 40))
    for k, (sid, pcs) in enumerate(sprites.items()):
        for t, p, dy, dx in pcs:
            raw = tiles[t - TILE0]
            for y in range(8):
                for x in range(8):
                    v = ((raw[y] >> (7 - x)) & 1) | (((raw[y + 8] >> (7 - x)) & 1) << 1)
                    xx = 7 - x if p & 0x40 else x
                    yy = 7 - y if p & 0x80 else y
                    if v: out.putpixel((k * 36 + 18 + dx + xx, 20 + dy + yy), rgb[p & 3][v])
    out.resize((out.width * 4, out.height * 4), Image.NEAREST).save(path)

if __name__ == "__main__":
    tiles, sprites = build()
    emit(tiles, sprites)
    if len(sys.argv) > 1: preview(tiles, sprites, sys.argv[1])
    print(f"Misery: {len(tiles)} tiles, pieces per sprite {[len(p) for p in sprites.values()]}")
