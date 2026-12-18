"""Fire Mario (SMB3) as Pharaoh Man's replacement boss (user, 2026-11-07: "it'll be fireball
mario"): sprites from SMB3's own data (SMB3_DIR, a captainsouthbird/smb3 checkout):
  - Mario's frames: PRG029 SPPF_Table (six 8x16 sprites per frame, $F1 = none) from the
    1 KB CHR page Player_PUpRootPage[Fire] $54 + Player_FramePageOff[frame];
  - Fire Mario's colours: PRG008 PowerUp_Palettes[2] = $27 $36 $16;
  - his fireball: PRG007 PlayerFireball_Pats $65/$67 (8x16, from the level sprite page $04 at
    $1400) with PlayerFireball_FlipBits (frames 3-4 flipped both ways), sprite palette 1
    ($17 $27 $36), a frame every 4 ticks.
Writes hack/gen/mario_gfx.asm:
  bank $55 $8400: tiles (after Misery's at $8000), loaded to sprite tiles $A0+ by the boss
          room's overlay set (Pharaoh's room 9 -> set $2C, bank $29, record rewritten in mario.asm);
  bank $55 $A800-$BFFF: sprites, offset sets and animations (MM4's format, tools/mm4spr.py),
          the sprite bank of type $84 (Mario and his fireballs).
SMB3 draws Mario facing left unflipped, as MM4 does. Feet 16 px below the object (vanilla Pharaoh stands at y 176 on the floor at 192).
Without SMB3_DIR the committed output is kept.
    python3 -I tools/mario2chr.py [preview.png]
"""
import os, re, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np

SMB3 = Path(os.environ.get("SMB3_DIR", "build/references/smb3"))
OUT = Path("hack/gen/mario_gfx.asm")
TILE_BANK, TILE_SRC, TILE0 = 0x55, 0x84, 0xA0     # $55:$8400 -> sprite tiles $A0+
TILE_LIMIT = 64
SPRITE_BANK = 0x55
MARIO_PAL = (0x0F, 0x27, 0x36, 0x16)               # sprite palette 2 (PowerUp_Palettes[2])
SMALL_PAL = (0x0F, 0x16, 0x36, 0x0F)               # palette 2 while small (PowerUp_Palettes[0])
FIRE_PAL = (0x0F, 0x17, 0x27, 0x36)                # sprite palette 3 (SMB3 sprite palette 1)
FEET = 16                                  # vanilla Pharaoh: y 176 on the floor at 192
# animations (id: (duration, [frames])); frames are SMB3 Player_Frame ids or "fb0".."fb3"
ANIMS = {
    # MM4 never draws animation id 0 (Obj_Draw returns, and the hurt-blink timer $05B8 stops:
    # Mesen, Mario stayed invulnerable after one hit), so Mario uses Pharaoh Man's own ids
    # $39-$3C (also what MM4's spawner sets before Mario_Init runs) and $3D-$40
    0x39: (8, [0x0E]),                       # standing (PF_WALKBIG_BASE+2, feet together)
    0x3A: (4, [0x10, 0x11]),                 # throwing a fireball (PF_THROWONGROUND_BASE $10/$11)
    0x3B: (8, [0x4F]),                       # jump (PF_JUMPBIG)
    0x3C: (8, [0x06]),                       # falling (PF_FALLBIG)
    0x3D: (6, [0x0C, 0x0D, 0x0E, 0x0D]),     # walking (PF_WALKBIG_BASE $0C-$0E)
    0x3E: (3, [0x0C, 0x0D, 0x0E, 0x0D]),     # running (SMB3: faster ticks at speed)
    0x3F: (8, [0x30]),                       # skid (PF_SKID_BIG)
    0x40: (4, ["fb0", "fb1", "fb2", "fb3"]), # fireball (PlayerFireball_Pats, every 4 ticks)
    0x47: (8, [0x06, 0x06, 0x06, 0x0E, 0x0E, 0x0E]),  # arena entrance (native $B8's anim $47)
    # Small Mario (user, 2026-11-07: his bar refills once as Small Mario): SMB3's small frames
    # (root page $50), drawn in sprite palette 2 recoloured to Mario's own $16 $36 $0F at runtime
    0x41: (8, ["s3E"]),                      # standing (PF_WALKSMALL_BASE)
    0x42: (6, ["s3E", "s3F"]),               # walking (PF_WALKSMALL_BASE $3E-$3F)
    0x43: (8, ["s40"]),                      # jump / fall (PF_JUMPFALLSMALL)
    0x48: (4, [0x0E, "s3E"]),                # shrinking / growing: SMB3's big/small flicker
}

def chr_page(n):
    from PIL import Image
    im = Image.open(SMB3 / f"CHR/chr{n:03d}.pcx"); px = im.load()
    return [np.array([[px[(t % 16) * 8 + x, (t // 16) * 8 + y] & 3 for x in range(8)] for y in range(8)], np.uint8)
            for t in range(64)]

def smb3_tables():
    src = (SMB3 / "PRG/prg029.asm").read_text()
    pf = {int(m.group(1), 16): [int(x, 16) for x in re.findall(r"\$([0-9A-F]{2})", m.group(2).split(";")[0])]
          for m in re.finditer(r"^PF([0-9A-F]{2}):?\s*\.byte(.*)$", src, re.M)}
    body = src.split("Player_FramePageOff:")[1].split("PRG029_CE88")[0]
    off = [int(x) for l in body.splitlines() for x in re.findall(r"\b\d+\b", l.split(";")[0])]
    return pf, off

def frames():
    """-> {key: [(8x8 pixel array, palette, dy, dx)]} facing left"""
    pf, off = smb3_tables()
    out = {}
    for _, (_, fr) in ANIMS.items():
        for f in fr:
            if f in out or (isinstance(f, str) and not f.startswith("s")): continue
            small = isinstance(f, str)                   # "s3E": Small Mario's frame $3E
            n = int(f[1:], 16) if small else f
            pg = chr_page((0x50 if small else 0x54) + off[n])   # Player_PUpRootPage Small / Fire
            f_ = n
            sprs = []
            for i, p in enumerate(pf[f_]):
                if p == 0xF1: continue
                t = p & 0x3E
                col, row = i % 3, i // 3
                for half in (0, 1):
                    sprs.append((pg[t + half], 2, row * 16 + half * 8 - 32 + FEET, col * 8 - 8))
            out[f] = sprs
    fb = chr_page(0x04)
    for k, (p, flip) in enumerate(((0x65, 0), (0x67, 0), (0x65, 3), (0x67, 3))):
        t = (p & 0xFE) - 0x40                   # an 8x16 sprite: the ball straddles its halves
        top, bot = fb[t], fb[t + 1]
        if flip & 1: top, bot = top[:, ::-1], bot[:, ::-1]
        if flip & 2: top, bot = bot[::-1, :], top[::-1, :]
        out[f"fb{k}"] = [(top, 3, -8, -4), (bot, 3, 0, -4)]
    return out

def build():
    fr = frames()
    tiles, tid = [], {}
    def T(px):
        """tile id and flip attr bits for pixel array px (dedup with flips)"""
        for fl, v in ((0, px), (0x40, px[:, ::-1]), (0x80, px[::-1, :]), (0xC0, px[::-1, ::-1])):
            k = v.tobytes()
            if k in tid: return tid[k], fl
        tid[px.tobytes()] = TILE0 + len(tiles); tiles.append(px)
        return TILE0 + len(tiles) - 1, 0
    data, ptr = bytearray(), []
    def put(lo, hi, i, raw):
        ptr.append((lo + i, hi + i, 0xB800 + len(data))); data.extend(raw)
    sids, state = {}, {"sid": 1, "oset": 0}
    def frame_sid(key):
        if key in sids: return sids[key]
        conv, offs = [], [bytearray(), bytearray()]
        for px, pal, dy, dx in fr[key]:
            if not px.any(): continue
            t, fl = T(px)
            conv += [t, fl | pal]
            offs[0] += bytes([dy & 255, dx & 255])
            offs[1] += bytes([dy & 255, (-dx - 8) & 255])        # facing right: mirrored
        sid, oset = state["sid"], state["oset"]
        put(0xBC00, 0xBD00, oset, bytes(offs[0])); put(0xBC00, 0xBD00, oset + 1, bytes(offs[1]))
        put(0xB800, 0xBA00, sid, bytes([len(conv) // 2 - 1, oset]) + bytes(conv))
        sids[key] = sid; state["sid"] += 1; state["oset"] += 2
        return sid
    for aid, (dur, keys) in ANIMS.items():
        f = [frame_sid(k) for k in keys]
        put(0xBE00, 0xBF00, aid, bytes([len(f) - 1, dur]) + bytes(f))
    assert len(tiles) <= TILE_LIMIT, len(tiles)
    assert len(data) < 0x1000, len(data)
    return tiles, data, ptr

def chr_bytes(tiles):
    out = bytearray()
    for t in tiles:
        out += bytes(int("".join(str(v & 1) for v in row), 2) for row in t)
        out += bytes(int("".join(str(v >> 1) for v in row), 2) for row in t)
    return bytes(out)

def emit(tiles, data, ptr):
    L = ["; generated by tools/mario2chr.py from SMB3 (captainsouthbird/smb3 CHR/PRG) - do not edit",
         f"; {len(tiles)} tiles at ${TILE_BANK:02X}:${TILE_SRC:02X}00 (sprite tiles ${TILE0:02X}+), sprite bank ${SPRITE_BANK:02X}"]
    def at(addr, raw):
        L.append(f"org ${addr:04X}")
        for i in range(0, len(raw), 16):
            L.append("  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]))
    L.append(f"bank ${TILE_BANK:02X}")
    at(TILE_SRC << 8, chr_bytes(tiles))
    L.append(f"bank ${SPRITE_BANK:02X}")
    at(0xA800, bytes(data))
    for lo, hi, a in ptr:
        a -= 0x1000
        at(lo, [a & 255]); at(hi, [a >> 8])
    L += ["", f"define MARIO_NTILES {len(tiles)}", f"define MARIO_TILEBANK ${TILE_BANK:02X}",
          f"define MARIO_TILESRC ${TILE_SRC:02X}", f"define MARIO_SPRBANK ${SPRITE_BANK:02X}",
          "define MARIO_PAL " + ",".join(f"${v:02X}" for v in MARIO_PAL),
          "define MARIO_FIREPAL " + ",".join(f"${v:02X}" for v in FIRE_PAL)]
    L += ["define MARIO_PAL_LO " + ",".join(f"${v:02X}" for v in MARIO_PAL[1:]),
          "define MARIO_SMALLPAL_LO " + ",".join(f"${v:02X}" for v in SMALL_PAL[1:])]
    OUT.write_text("\n".join(L) + "\n")

def preview(path):
    from PIL import Image
    sys.path.insert(0, "tools")
    import plains2chr as P
    fr = frames()
    keys = [0x0E, 0x0C, 0x0D, 0x4F, 0x06, 0x10, 0x11, 0x30, "fb0", "fb1", "fb2", "fb3"]
    im = Image.new("RGB", (len(keys) * 40, 48), (90, 140, 220)); px = im.load()
    pals = {2: MARIO_PAL, 3: FIRE_PAL}
    for k, key in enumerate(keys):
        for t, pal, dy, dx in fr[key]:
            for y in range(8):
                for x in range(8):
                    v = t[y][x]
                    if v: px[k * 40 + 20 + dx + x, 32 + dy + y] = tuple(P.NES[pals[pal][v]])
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(path)

if __name__ == "__main__":
    if not SMB3.is_dir():
        print("Mario: SMB3_DIR absent; keeping committed", OUT); sys.exit(0)
    tiles, data, ptr = build()
    emit(tiles, data, ptr)
    if len(sys.argv) > 1: preview(sys.argv[1])
    print(f"Mario: {len(tiles)} tiles, {len(data)} metadata bytes")
