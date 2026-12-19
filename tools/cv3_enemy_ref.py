"""Castlevania III reference reader for the Mad Forest enemy port (Claude, 2026-12-19).
Reads bytes straight from the disassembly listings (CV3_DIR) and draws CV3 metasprites with
the exact sprite CHR banks a Forest room uses. Exploration/reference only: no ROM output.

  python3 -I tools/cv3_enemy_ref.py sheet OUT.png "LABEL ROOM TYPE KIND VALUE" ...
      ROOM = blk_lo,blk_fr (e.g. 0,0); TYPE = CV3 obj_type (hex, 08 or 12);
      KIND a = animation-table index (opcode 13 / sub_8259), s = static sprite id
      (opcode set_obj_type_and_anim). Example (all Forest enemies):
      see docs/HANDOFF_ANTIGRAVITY_CV3_ENEMIES.md, section 3.
"""
import os, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

CV3_DIR = Path(os.environ.get("CV3_DIR", "build/references/NES-Games-Disassembly/Castlevania 3"))
CON = {}
for l in open(CV3_DIR / "bank_val.inc"):
    x = re.match(r"\s*(\w+)\s*=\s*\$([0-9A-Fa-f]+)", l)
    if x: CON[x.group(1)] = int(x.group(2), 16)

def ev(s):
    tot = 0
    for part in s.strip().split("+"):
        part = part.strip()
        if part.startswith("$"): tot += int(part[1:], 16)
        elif part in CON: tot += CON[part]
        elif re.fullmatch(r"\d+", part): tot += int(part)
        else: raise ValueError(part)
    return tot

_c = {}
def mem(fn):
    """{cpu address: byte} of one listing file (the hex column; multi-value .byte lines are
    only listed with their first byte, so those are taken from the operands)"""
    if fn in _c: return _c[fn]
    m = {}
    for l in open(CV3_DIR / fn):
        x = re.search(r"0x[0-9A-F]{6} [0-9A-F]{2}:([0-9A-F]{4}): ((?:[0-9A-F]{2} )+)", l)
        if not x: continue
        a = int(x.group(1), 16); hb = [int(b, 16) for b in x.group(2).split()]
        y = re.search(r"\.byte\s+([^;]+)", l)
        if y and len(y.group(1).split(",")) > len(hb):
            try: hb = [ev(v) & 0xFF for v in y.group(1).split(",")]
            except ValueError: pass
        for i, b in enumerate(hb): m[a + i] = b
    _c[fn] = m
    return m

def w(m, a): return m[a] | m[a + 1] << 8

CHR = None
def tile(bank, t):
    global CHR
    if CHR is None: CHR = (CV3_DIR / "CHR_ROM.chr").read_bytes()
    r = CHR[bank * 1024 + t * 16: bank * 1024 + t * 16 + 16]
    return np.array([[((r[y] >> (7 - x)) & 1) | (((r[y + 8] >> (7 - x)) & 1) << 1) for x in range(8)]
                     for y in range(8)], np.uint8)

def anim_entries(typ):
    """bank_FF tbl_EFB4_animation_data[obj_type]: (first sprite id, timer, 2 * frame count)"""
    FF = mem("bank_FF.asm"); p = w(FF, 0xEFB4 + typ); out = []
    for i in range(64):
        a = p + 3 * i
        if a + 2 not in FF: break
        out.append((FF[a], FF[a + 1], FF[a + 2]))
    return out

def sprite(typ, sid):
    """bank_9A tbl_823E_sprite_data[obj_type] -> sprite sid: [(dy, tile, attr, dx)], facing left"""
    S = mem("bank_9A.asm"); p = w(S, w(S, 0x823E + typ) + sid)
    n = S[p]; i = p + 1; out = []; attr = 0
    for _ in range(n):
        y = S[i]; t = S[i + 1]; i += 2
        if not y & 1: attr = S[i]; i += 1
        x = S[i]; i += 1
        out.append(((y - 256 if y >= 128 else y) >> 1, t, attr, x - 256 if x >= 128 else x))
    return out

# Forest of Madness (blk_id_hi 2) sprite CHR, from bank_80: $5122/$5123 = tables $8314..$8324
# (per sub-level blk_id_lo, room blk_id_fr), $5125 ($4E) = 3rd byte of the bg tables $81B7..,
# $5126 ($4C) = 2nd byte ($4D in every Forest room), $5124 = $40 and $5127 = $43 (bank_80 $90CF),
# $5120/$5121 = the player ($00/$01 for Trevor). 8x16 sprite tile t uses slot
# ((t & $FE) >> 6) + 4 * (t & 1).
ROOMS = {(0, 0): (0x08, 0x0F, 0x36), (0, 1): (0x0C, 0x13, 0x36), (1, 0): (0x0C, 0x0D, 0x36),
         (2, 0): (0x0A, 0x13, 0x36), (2, 1): (0x0A, 0x7B, 0x36), (3, 0): (0x0A, 0x13, 0x36),
         (3, 1): (0x0C, 0x0D, 0x36), (3, 2): (0x08, 0x19, 0x36), (4, 0): (0x1C, 0x13, 0x4C),
         (4, 1): (0x0C, 0x13, 0x36)}
def banks(room):
    b2, b3, b5 = ROOMS[room]; return [0x00, 0x01, b2, b3, 0x40, b5, 0x4D, 0x43]

PAL = [(0, 0, 0), (90, 90, 90), (170, 170, 170), (255, 255, 255)]
TINT = [(1, .6, .6), (.6, 1, .6), (.6, .6, 1), (1, 1, .5)]   # CV3 palette 0-3 (not real colours)
def draw(img, ox, oy, spr, bk):
    for dy, t, a, dx in spr:
        b = bk[((t & 0xFE) >> 6) + 4 * (t & 1)]; T = (t & 0xFE) % 64
        h = [tile(b, T), tile(b, T + 1)]
        if a & 0x80: h = [np.flipud(h[1]), np.flipud(h[0])]
        for k, px in enumerate(h):
            if a & 0x40: px = np.fliplr(px)
            for yy in range(8):
                for xx in range(8):
                    c = px[yy, xx]
                    if c:
                        X = ox + dx + xx; Y = oy + dy + 8 * k + yy
                        if 0 <= X < img.width and 0 <= Y < img.height:
                            img.putpixel((X, Y), tuple(int(v * f) for v, f in zip(PAL[c], TINT[a & 3])))

def sheet(out, items):
    W = 64; rows = []
    for lab, room, typ, kind, val in (i.split() for i in items):
        room = tuple(int(v) for v in room.split(",")); typ = int(typ, 16); val = int(val, 16)
        if kind == "a":
            b, tm, c = anim_entries(typ)[val]; fr = [b + k for k in range(0, c, 2)]
        else: fr = [val]
        rows.append((lab, room, typ, fr))
    img = Image.new("RGB", (80 + W * max(len(r[3]) for r in rows), W * len(rows)), (40, 60, 90))
    d = ImageDraw.Draw(img)
    for r, (lab, room, typ, fr) in enumerate(rows):
        d.text((2, r * W + 2), lab, fill=(255, 255, 0)); d.text((2, r * W + 16), str(room), fill=(200, 200, 0))
        for k, sid in enumerate(fr):
            draw(img, 80 + k * W + W // 2, r * W + W // 2, sprite(typ, sid), banks(room))
            d.text((80 + k * W, r * W + 52), hex(sid), fill=(150, 150, 150))
    img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(out)

if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "sheet":
        sheet(sys.argv[2], sys.argv[3:])
    else:
        print(__doc__)
