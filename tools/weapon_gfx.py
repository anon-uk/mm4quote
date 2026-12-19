"""Art for the new boss weapons' objects. Writes hack/gen/weapon_gfx.asm:
  bank $79 $8000: Misery's weapon page (slot 4; weapon set $34 loads it to sprite tiles $90-$9F)
  bank $79 $8100: Doc Robot's weapon page (slot 13, set $3D): MM4's own tiles of the six
          weapons it fires at random, copied from build/vanilla.nes (without it the committed output is kept)
  bank $79 $8200: Vampire Killer's page (slot 7, weapon set entry $28:$BBF3): Castlevania III's
          chain / morning star whip tiles ($46-$53 of CHR bank $01; 8x16 halves, colours 2<->3
          swapped so Mega Man's VK palette $08/$37/$26 gives CV3's sprite palette 0 $08/$26/$37)
  bank $4A $A200-, $B800-$BFFF: the whip's sprites/anims (object type $07: sprite bank $4A)
  bank $78 $B000-$BFFF: sprites, offset sets and anims in MM4's format (tools/mm4spr.py)
          for object types $0E (bats, Doc's shots) and $0F (shield): sprite bank $78.
Misery's art (a ring of small circles around Mega Man, the bats):
Drawn by hand after Cave Story's Misery rings/bats (NpcMiza.pbm), shrunk to 8x8 so six
rings fit around Mega Man inside the 8-sprites-per-scanline budget.
Sprite palette 1 (Mega Man's face colours, the same for every weapon): 1 black, 2 white.
    python3 -I tools/weapon_gfx.py
"""
import math, os, sys

OUT = "hack/gen/weapon_gfx.asm"
CLEAN = "build/vanilla.nes"            # VANILLA=1 ./build.sh (tools/check.sh makes it)
ATTR = 0x01                         # sprite palette 1
TILES = {
    0x90: ["..2222..",              # ring (CS 252, orbiting)
           ".211112.",
           "21....12",
           "21....12",
           "21....12",
           "21....12",
           ".211112.",
           "..2222.."],
    0x91: ["2......2",              # bat, wings up (white outline: visible on dark rooms)
           "22....22",
           "212..212",
           "21122112",
           ".212212.",
           "..2112..",
           "...22...",
           "........"],
    0x92: ["........",              # bat, wings down
           "...22...",
           "..2112..",
           ".211112.",
           "21122112",
           "2.2112.2",
           "2..22..2",
           "........"],
    0x93: ["2..2...2",              # burst (a bat exploding), large
           ".2.2..2.",
           "..2112..",
           "22111122",
           "..2112..",
           ".2.21.2.",
           "2...2..2",
           "........"],
    0x94: ["........",              # burst, fading
           "..2..2..",
           "...22...",
           ".22..22.",
           "...22...",
           "..2..2..",
           "........",
           "........"],
}
RINGS, RADIUS, FRAMES = 6, 20, 8    # MM4's Skull Barrier: 4 skulls 27 px out
ANIM_SHIELD, ANIM_BAT, ANIM_BURST = 0x01, 0x02, 0x03
# Each bat fired takes a ring off (user, 2026-12-18): shields of 5..1 rings, anims $0C-$10,
# sprites $40 + 8*(5-n) + frame. Every cycle still turns one ring's spacing (360/n degrees),
# so fewer rings spin faster: 7.5 degrees a frame with six, 45 with one.
ANIM_RING = {n: 0x0C + 5 - n for n in range(5, 0, -1)}
DEFS, OSETS, ANIMT, DATA = 0xB800, 0xBC00, 0xBE00, 0xB000


def tile(rows):
    lo = bytes(sum(1 << (7 - x) for x, c in enumerate(r) if c in "13") for r in rows)
    hi = bytes(sum(1 << (7 - x) for x, c in enumerate(r) if c in "23") for r in rows)
    return lo + hi


def ring_sid(n, f):
    return 1 + f if n == RINGS else 0x40 + 8 * (5 - n) + f


def sprites():
    """sprite id -> [(tile, attr, dy, dx)] (top-left offsets from the object)."""
    out = {}
    for n in range(RINGS, 0, -1):
        for f in range(FRAMES):    # the ring turns one ring's spacing per cycle
            pcs = []
            for k in range(n):
                a = 2 * math.pi * (k / n + f / (n * FRAMES))
                pcs.append((0x90, ATTR, round(RADIUS * math.sin(a)) - 4, round(RADIUS * math.cos(a)) - 4))
            out[ring_sid(n, f)] = pcs
    out[0x10] = [(0x91, ATTR, -4, -4)]
    out[0x11] = [(0x92, ATTR, -4, -4)]
    out[0x12] = [(0x93, ATTR, -4, -4)]
    out[0x13] = [(0x94, ATTR, -4, -4)]
    return out


# --- Doc Robot: MM4's weapons. (weapon set's source page in banks 2/3, native tile) -> new tile
DOC_SRC = {"dive": 0xAE, "ring": 0xAC, "drill": 0xAA, "dust": 0xAD, "pharaoh": 0xAB, "skull": 0xAF}
DOC_TILES = [("dive", 0x90), ("dive", 0x91), ("ring", 0x94), ("drill", 0x90), ("drill", 0x91),
             ("drill", 0x92), ("drill", 0x93), ("drill", 0x9C), ("dust", 0x90), ("dust", 0x91),
             ("dust", 0x92), ("dust", 0x93), ("dust", 0x94), ("pharaoh", 0x9F), ("skull", 0x90)]
# native sprites (sprite bank $0D, tools/mm4spr.py) reused with their tiles remapped:
# kind -> (weapon, [native sprite ids]); sprite ids here start at $20
DOC_SPRITES = {"pharaoh": ("pharaoh", [0x77]), "ring": ("ring", [0x71]), "dive": ("dive", [0x6A]),
               "drill": ("drill", [0x74]), "dust": ("dust", [0x82]), "piece": ("dust", [0x83]),
               "skull": ("skull", [0x8A, 0x8B, 0x8C, 0x8D, 0x8E, 0x8F, 0x90, 0x91]),
               "boom": (None, [0x88, 0x89])}     # Dust Crusher's burst: common tiles $60+
DOC_ANIMS = {"pharaoh": (8, 0x04), "ring": (2, 0x05), "dive": (2, 0x06), "drill": (2, 0x07),
             "dust": (2, 0x08), "piece": (8, 0x09), "skull": (1, 0x0A), "boom": (4, 0x0B)}


def doc_tiles(rom):
    out = b""
    for w, t in DOC_TILES:
        o = 2 * 0x2000 + (DOC_SRC[w] * 0x100 - 0x8000) + (t - 0x90) * 16
        out += rom[o:o + 16]
    return out


def doc_sprites(rom):
    """sprite id -> pieces; anim id -> (duration, sprite ids)"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.environ["ROM"] = CLEAN
    import mm4spr
    m = mm4spr.Mapper(0x0C, 0x0D)
    remap = {(w, t): 0x90 + i for i, (w, t) in enumerate(DOC_TILES)}
    sprites, anims, sid = {}, {}, 0x20
    for kind, (w, natives) in DOC_SPRITES.items():
        ids = []
        for n in natives:
            _, _, tiles, offs = mm4spr.sprite(m, n)
            pcs = []
            for (t, a), (dy, dx) in zip(tiles, offs):
                if w is not None:
                    t = remap.get((w, t), remap.get((w, 0x90)))   # Skull's turning views: one skull
                pcs.append((t, a, dy, dx))
            sprites[sid] = pcs
            ids.append(sid)
            sid += 1
        dur, aid = DOC_ANIMS[kind]
        anims[aid] = (dur, ids)
    return sprites, anims


# --- Vampire Killer: CV3's whip (bank_9A sprite set 00, anims $2C/$2E/$30 chain, $32 morning
# star). Each 8x16 CV3 sprite is two 8x8 halves; $4C/$50/$52 have blank lower halves.
VK_TILES = {
    "46a": ["........", "........", "........", "...11...", ".11231..", "1322121.", "32111221", "21...111"],
    "46b": ["311..121", "1....121", ".....111", ".....131", ".....111", "....121.", "....121.", "...131.."],
    "48a": ["...111..", "..131...", ".121....", ".121....", "131.....", "111.....", "121.....", "1211...."],
    "48b": [".13211..", "..11311.", "1.311121", "31313121", "1223111.", "12331...", "313121..", "........"],
    "4Ca": ["11111...", "33332111", "11111323", ".....111", "........", "........", "........", "........"],
    "4Ea": ["311.....", "13211...", ".11121..", "....111.", ".....13.", "......11", "......12", "......13"],
    "4Eb": ["......11", "......12", "......12", ".....12.", "..22.12.", "132123..", "133221..", ".133...."],
    "50a": ["........", "........", ".3......", ".3313...", "33231...", "12331131", "31312121", "...3111."],
    "52a": ["........", "........", "........", "........", "........", "21312131", "21212121", "111.111."],
}
VK_T = {k: 0x90 + i for i, k in enumerate(VK_TILES)}
# CV3 pieces (dy, tile, dx) from Trevor's origin, facing left (the whip cracks to the left)
VK_FRAMES = {
    "up":    [(-16, "46a", 16), (-8, "46b", 16), (0, "48a", 16), (8, "48b", 16)],     # $2C
    "back":  [(-16, "4Ca", 8), (-14, "4Ea", 16), (-6, "4Eb", 16)],                     # $2E
    "chain": [(-8, "50a", -40), (-8, "52a", -32), (-8, "52a", -24)],                   # $30
    "star":  [(-8, "50a", -56)] + [(-8, "52a", x) for x in (-48, -40, -32, -24)],      # $32
    # the crack unfurling from the hand (user, 2026-12-19: "still somewhat animated"), tip first
    "chain1": [(-8, "50a", -24)],
    "chain2": [(-8, "50a", -32), (-8, "52a", -24)],
    "star1":  [(-8, "50a", -32), (-8, "52a", -24)],
    "star2":  [(-8, "50a", -48)] + [(-8, "52a", x) for x in (-40, -32, -24)],
}
VK_DY, VK_DX = 0, -4                # CV3 Trevor's origin -> Mega Man's (checked in Mesen)
VK_REACH = {"chain": 28, "star": 36}   # the object sits at the whip's middle (its hitbox)
VK_TIMING = (2, 2, 9)               # CV3 _off042_BE19_00 is 5/7/9 (wind-up behind, swing, extended);
                                    # the user had the swing-back removed (2026-12-19) but wants it
                                    # animated: the chain unfurls from the hand over 2 + 2 frames
VK_WIND = {"chain": ("chain1", "chain2"), "star": ("star1", "star2")}   # CV3: ("up", "back")
VK_ANIM = {"chain": 0x01, "star": 0x02}
VK_SID = 0x01                       # sprite bank $4A (the whip's AI bank; VK_DATA after its code)
VK_DATA = 0xA200


def vk_sprites():
    sprites, anims, sid = {}, {}, VK_SID
    for kind, reach in VK_REACH.items():
        ids = []
        for fr in VK_WIND[kind] + (kind,):
            sprites[sid] = [(VK_T[t], 0x00, dy + VK_DY, dx + VK_DX + reach) for dy, t, dx in VK_FRAMES[fr]]
            ids.append(sid)
            sid += 1
        # the spawn frame shows the first entry before the tick runs: one more wind-up entry
        anims[VK_ANIM[kind]] = (0, [ids[0]] + [i for i, n in zip(ids, VK_TIMING) for _ in range(n)])
    return sprites, anims


def tables(bank, start, limit, sprs, anims):
    """MM4 sprite/offset-set/anim data at start (below limit) + pointer table entries."""
    data, ptrs = [], {}

    def put(lo, idx, b):
        ptrs[(lo, idx)] = start + len(data)
        data.extend(b)
    for sid, pcs in sprs.items():
        os_ = 2 * sid
        put(OSETS, os_, [v & 255 for t, p, dy, dx in pcs for v in (dy, dx)])
        put(OSETS, os_ + 1, [v & 255 for t, p, dy, dx in pcs for v in (dy, -dx - 8)])
        put(DEFS, sid, [len(pcs) - 1, os_] + [v for t, p, dy, dx in pcs for v in (t, p)])
    for aid, (dur, frames) in anims.items():
        put(ANIMT, aid, [len(frames) - 1, dur] + frames)
    assert start + len(data) <= limit, hex(start + len(data))
    print(f"weapon_gfx: bank ${bank:02X} sprite data ${start:04X}-${start + len(data):04X} (limit ${limit:04X})")
    L = ["", f"bank ${bank:02X}", f"org ${start:04X}"]
    for i in range(0, len(data), 16):
        L.append("  db " + ", ".join(f"${v:02X}" for v in data[i:i + 16]))
    hi = {DEFS: 0xBA00, OSETS: 0xBD00, ANIMT: 0xBF00}
    for (lo, idx), a in sorted(ptrs.items()):
        L += [f"org ${lo + idx:04X}", f"  db ${a & 255:02X}",
              f"org ${hi[lo] + idx:04X}", f"  db ${a >> 8:02X}"]
    return L


ANIMS = {ANIM_SHIELD: (1, list(range(1, 1 + FRAMES))), ANIM_BAT: (4, [0x10, 0x11]), ANIM_BURST: (6, [0x12, 0x13]),
         **{a: (1, [ring_sid(n, f) for f in range(FRAMES)]) for n, a in ANIM_RING.items()}}


def emit():
    page = b"".join(tile(TILES.get(0x90 + i, ["........"] * 8)) for i in range(16))
    rom = open(CLEAN, "rb").read()[16:]
    page += doc_tiles(rom).ljust(256, b"\0")
    dspr, danim = doc_sprites(rom)
    page += b"".join(tile(r) for r in VK_TILES.values()).ljust(256, b"\0")
    L = ["; generated by tools/misery_weapon_gfx.py - do not edit", "",
         "bank $79", "org $8000"]
    for i in range(0, len(page), 16):
        L.append("  db " + ", ".join(f"${v:02X}" for v in page[i:i + 16]))
    L += tables(0x78, DATA, DEFS, {**sprites(), **dspr}, {**ANIMS, **danim})
    L += tables(0x4A, VK_DATA, DEFS, *vk_sprites())
    L += ["", f"define MS_ANIM_SHIELD ${ANIM_SHIELD:02X}", f"define MS_ANIM_BAT ${ANIM_BAT:02X}",
          f"define MS_ANIM_BURST ${ANIM_BURST:02X}",
          f"define MS_ANIM_RING5_PREV ${ANIM_RING[5] - 1:02X}", f"define MS_ANIM_RING1 ${ANIM_RING[1]:02X}"]
    L += [f"define VK_ANIM_{k.upper()} ${a:02X}" for k, a in VK_ANIM.items()]
    L += [f"define VK_REACH_{k.upper()} {r}" for k, r in VK_REACH.items()]
    L += [f"define VK_LIFE {sum(VK_TIMING) + (0 if VK_WIND["chain"] else 1)}", f"define VK_HIT {VK_TIMING[-1]}"]
    L += [f"define DOC_ANIM_{k.upper()} ${a:02X}" for k, (d, a) in DOC_ANIMS.items()]
    open(OUT, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    if not os.path.exists(CLEAN) and os.path.exists(OUT):
        print(f"weapon_gfx: no {CLEAN}; kept {OUT}")
    else:
        emit()
