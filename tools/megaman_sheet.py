# Mega Man's sprites from the user's sprite sheet -> hack/gen/megaman_gfx.asm, megaman_shots.asm
#
#   MEGAMAN_SHEET=/path/to/sheet.png python3 -I tools/megaman_sheet.py [preview.png]
#
# The sheet is the user's own file and is never committed: without MEGAMAN_SHEET the committed
# hack/gen/megaman_gfx.asm is kept. Regenerating also needs build/vanilla.nes (VANILLA=1
# ./build.sh): Rush Marine's Mega Man is MM4's art with the new helmet drawn in.
#
# What it writes (docs/MEGAMAN_SPRITES.md):
#   bank $00        the player's tiles, only in slots that nothing but the replaced poses uses
#   bank $0D $AAA0  new sprite and offset lists for the same MM4 sprite ids (over filler bytes).
#                   Animation ids stay MM4's. The game swaps an animation for its shooting or
#                   throwing twin (+1, +2) without starting it again: twins have equal lengths
#   bank $54 $B600  the shots' tiles that share the player's slots (hack/shot_tiles.asm)
#   bank $0B, $37   the same teleport beam for the cutscenes and MM4's other users of its tiles
#   bank $06 $8F00  the ending's Mega Man without his helmet (sheet frames with the hair)
# tools/megaman_layout.txt says which 8x8 pieces make up each frame. It holds coordinates into the
# sheet only; every frame is checked here to come out pixel for pixel.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "hack", "gen", "megaman_gfx.asm")
LAYOUT = os.path.join(ROOT, "tools", "megaman_layout.txt")

BLACK, CYAN, BLUE, WHITE, SKIN = 1, 2, 3, 4, 5
# Sheet rectangles (x, y, w, h); every frame faces right. The names are the MM4 sprite ids.
BOX = {
    "01": (82, 71, 27, 23), "02": (138, 71, 26, 23), "03": (112, 70, 23, 24),    # walk + shoot
    "04": (200, 33, 19, 30), "05": (228, 33, 19, 30), "06": (251, 36, 22, 23),   # climb, ladder top
    "07": (82, 40, 24, 23), "08": (138, 40, 19, 23), "09": (111, 39, 15, 24),    # walk
    "0A": (58, 8, 19, 24), "0B": (109, 8, 19, 24), "0C": (57, 39, 19, 24),       # stand, blink, inch step
    "HB": (86, 8, 19, 24),                                                      # eyes half shut
    "0D": (277, 35, 24, 28), "0F": (165, 33, 24, 30),                           # hurt, jump
    "10": (50, 70, 27, 24), "11": (169, 64, 29, 30), "1A": (234, 64, 25, 30),    # shoot: stand, jump, ladder
    "18": (23, 102, 25, 24), "1F": (51, 96, 27, 30), "19": (339, 104, 23, 30),   # throw: stand, jump, ladder
    "1B": (24, 45, 30, 20),                                                     # slide
    "B0": (1, 5, 7, 26), "B1": (11, 12, 17, 20), "B2": (32, 7, 19, 25),          # teleport beam
}
FLOOR = 12           # the floor is at y+12 (MM4's terrain probe)
# MM4 sprite id -> (frame, frame of the face, left edge, top edge), facing right, relative to the
# player's position. Heads sit where MM4's do; standing and walking feet are on the floor line.
POSE = {0x01: ("01", "0A", -9, -11), 0x02: ("02", "0A", -8, -11), 0x03: ("03", "0A", -5, -12),
        0x04: ("04", None, -9, -13), 0x05: ("05", None, -10, -13), 0x06: ("06", None, -11, -5),
        0x07: ("07", "0A", -9, -11), 0x08: ("08", "0A", -8, -11), 0x09: ("09", "0A", -5, -12),
        0x0A: ("0A", "0A", -11, -12), 0x0B: ("0A", "0B", -11, -12), 0x0C: ("0C", "0A", -11, -12),
        0x0D: ("0D", "0D", -12, -12), 0x0F: ("0F", "0F", -13, -12), 0x10: ("10", "0A", -9, -12),
        0x11: ("11", "0F", -13, -12), 0x18: ("18", "0A", -9, -12), 0x19: ("19", "1A", -9, -13),
        0x1A: ("1A", "1A", -9, -13), 0x1B: ("1B", "0F", -14, -8), 0x1F: ("1F", "0F", -13, -12),
        0x12: ("B0", None, -4, -14), 0x13: ("B2", None, -10, -13), 0x14: ("B1", None, -9, -8),
        0xA8: ("0A", "HB", -11, -12)}                       # new id: the half-shut eyes
ALIAS = {0x5B: 0x0A, 0x5C: 0x0A, 0x5D: 0x0F, 0x5E: 0x11}    # MM4's own Wire poses (no longer reached)
# Tile slots of bank $00 that only these poses use. Kept: $28/$29 (bubbles), $39/$49/$65 (charge
# shot; the first two are the new pellet's), $48/$58/$67-$69 (hit burst), $60-$66 (explosions), $6F (blank),
# $6C/$78/$79 (dust, already the sheet's), $7D (MM4's pellet: another sprite uses it), $7E-$8F (items, energy bars).
# $00 stays the face: Rush Marine's Mega Man uses it.
SLOTS = [t for t in range(0x01, 0x78) if t not in
         (0x28, 0x29, 0x39, 0x48, 0x49, 0x58, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6C, 0x6F)]
# The buster's shots. Sheet rectangles; colours as on the sheet but for one stray skin pixel inside F1's blue.
SHOT = {"P1": (171, 171, 5, 4), "P2": (180, 171, 6, 4), "P3": (189, 171, 7, 4), "H1": (169, 193, 19, 9), "H2": (190, 193, 23, 9),
        "E": (172, 214, 9, 17), "R": (200, 213, 20, 20), "D": (227, 210, 28, 24),
        "F1": (164, 239, 30, 22), "F2": (197, 240, 32, 20), "F3": (234, 238, 32, 24)}
# MM4 sprite id -> (frame, left edge): x against the shot's own position, which its hit box is centred on.
# A shot starts at Mega Man's muzzle and only then lets its tail grow back over its position.
SHOT_POSE = {0xA9: ("P1", 0), 0xAA: ("P2", -2), 0x20: ("P3", -4),
             0xAB: ("H1", -2), 0xAC: ("H1", -7), 0x32: ("H1", -11), 0x33: ("H2", -15),
             0x31: ("E", 2), 0xAD: ("R", 2), 0xAE: ("D", 2), 0x34: ("F1", -12), 0x35: ("F2", -20),
             0x36: ("F3", -24), 0x37: ("F1", -22), 0xB0: ("F2", -24)}
PELLET_SLOTS = (0x39, 0x49)                                 # and one of SLOTS
# There is no room for all of it next to the player's tiles, so sprite tiles $40-$7F have copies in CHR-RAM
# (1 KB units 16-22) with shots over tiles that cannot be on the screen then: the half charge over the throwing
# arms (other weapons only), a full charge's frame over the teleport beam. hack/shot_tiles.asm picks the copy.
THROW, BEAMS = {"18", "19", "1F"}, {"B0", "B1", "B2"}
COPIES = (None, "E", "R", "D", "F1", "F2", "F3")
COPY_DATA, COPY_END = 0xB600, 0xBE00                        # bank $54
FACE_SLOT, SWEAT_SLOTS = 0x00, (0x7A, 0x7B, 0x7C)
SWEAT = ((285, 69), (310, 69), (334, 69))                   # three stages of one drop, 6x6
HAIR = {"70": (289, 8, 19, 24), "71": (315, 8, 19, 24)}     # the ending: standing without the helmet
ENDING_PAGE = 6 * 0x2000 + 0xF00 - 0xE00                    # sprite tiles $E0-$EF there (bank $06)
ENDING_PAGE2 = 2 * 0x2000 + 0x1700 - 0xF00                  # $F0-$FF (bank $02; only the ending loads it)
ENDING_SLOTS = [0xE0, 0xE1, 0xE2, 0xE3, 0xE4, 0xE5, 0xEC, 0xED, 0xEE, 0xEF, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF]
DATA, DATA_END = 0xAAA0, 0xB800                             # bank $0D: MM4's filler


def colour(p):
    r, g, b, a = p
    if a < 128: return 0
    if max(r, g, b) < 40: return BLACK
    if r < 40: return CYAN if g > 200 else BLUE
    return WHITE if min(r, g, b) > 240 else SKIN


class Sheet:
    def __init__(self, path):
        from PIL import Image
        self.im = Image.open(path).convert("RGBA")
        if self.im.size != (380, 264): sys.exit(f"{path}: not the expected 380x264 sheet")

    def crop(self, x, y, w, h):
        return {(i, j): c for j in range(h) for i in range(w) if (c := colour(self.im.getpixel((x + i, y + j))))}

    def frame(self, name): return self.crop(*BOX[name])


def face(name, n):
    """(x, y, {pixel: colour}) of the 8x8 face sprite: white and skin, and the black inside it
    (eyes, mouth), which has to stay black when a charge flash recolours the body's outline."""
    f = [p for p, c in n.items() if c >= WHITE]
    if not f or name[0] == "B": return None
    x0, x1 = min(p[0] for p in f), max(p[0] for p in f)
    y0, y1 = min(p[1] for p in f), max(p[1] for p in f)
    assert x1 - x0 < 8 and y1 - y0 < 8, name
    on = lambda x, y: n.get((x, y), 0) >= WHITE
    d = {p: n[p] for p in f}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if n.get((x, y)) == BLACK and (
                    (any(on(i, y) for i in range(x0, x)) and any(on(i, y) for i in range(x + 1, x1 + 1))) or
                    (any(on(x, j) for j in range(y0, y)) and any(on(x, j) for j in range(y + 1, y1 + 1)))):
                d[(x, y)] = BLACK
    if y1 - y0 == 6 and x1 - x0 == 7:                       # open mouth, down to the chin
        for i, j in ((3, 5), (4, 5), (5, 5), (6, 5), (3, 6), (4, 6), (5, 6)): d[(x0 + i, y0 + j)] = BLACK
    if name == "0D": d.update({(16, 6): BLACK, (16, 8): BLACK, (12, 6): BLACK})     # frown
    assert all(n[p] == c for p, c in d.items()), name
    return x0, y0, d


def planes(px, pal):
    """8x8 {(x, y): value 1-3} -> 16 bytes, mirrored: MM4's data faces left"""
    lo, hi = [0] * 8, [0] * 8
    for (x, y), c in px.items():
        v = pal[c]
        lo[y] |= (v & 1) << x; hi[y] |= (v >> 1) << x
    return bytes(lo + hi)


BODY = {BLACK: 1, CYAN: 2, BLUE: 3}
FACE = {BLACK: 1, WHITE: 2, SKIN: 3}
BEAM = {WHITE: 2, CYAN: 3, BLUE: 1, BLACK: 1, SKIN: 2}      # one palette: its three tones in order


def flip(px, f):
    return {(7 - x if f & 1 else x, 7 - y if f & 2 else y): c for (x, y), c in px.items()}


def read_layout():
    pieces, frames, cover = [], {}, {}
    for line in open(LAYOUT):
        w = line.split()
        if not w or w[0] == "#": continue
        if w[0] == "T": pieces.append((w[1], int(w[2]), int(w[3]), int(w[4], 16)))
        elif w[0] == "S": cover.setdefault(w[1], []).append((int(w[2]), [tuple(map(int, e.split(","))) for e in w[3:]]))
        else: frames[w[1]] = [tuple(map(int, e.split(","))) for e in w[2:]]
    return pieces, frames, cover


def main():
    sheet = os.environ.get("MEGAMAN_SHEET")
    if not sheet:
        if not os.path.exists(OUT): sys.exit("MEGAMAN_SHEET is needed: no committed " + OUT)
        print("megaman_sheet: MEGAMAN_SHEET not set, committed data kept"); return
    s = Sheet(sheet)
    van = open(os.path.join(ROOT, "build", "vanilla.nes"), "rb").read()[16:]
    pieces, frames, cover = read_layout()
    art = {}                                                # frame -> body pixels as palette values
    faces = {}
    for name in BOX:
        n = s.frame(name); fc = face(name, n)
        if fc: faces[name] = fc
        inside = fc[2] if fc else {}
        art[name] = {p: (BEAM if name[0] == "B" else BODY)[c] for p, c in n.items() if p not in inside}
    # the blinking faces lie over the standing body, which has holes where its own eyes are
    for name in ("0B", "HB"):
        n = s.frame(name)
        faces[name][2].update({p: BLACK for p in faces["0A"][2] if n.get(p) == BLACK})
        assert set(faces["0A"][2]) <= set(faces[name][2]), name
    # --- tiles
    tiles, chr_ = [], {}
    users = [{n for n, l in frames.items() if any(e[0] == i for e in l)} for i in range(len(pieces))]
    throw = [i for i, u in enumerate(users) if u <= THROW]; beam = [i for i, u in enumerate(users) if u <= BEAMS]
    window = [t for t in SLOTS if t >= 0x40]                # the slots that have copies
    own = {i: window.pop() for i in beam + throw}; spare = window.pop()
    slot = iter([t for t in SLOTS if t not in own.values() and t != spare])
    for i, (name, x, y, mask) in enumerate(pieces):
        px = {(i, j): v for j in range(8) for i in range(8)
              if mask >> (j * 8 + i) & 1 and (v := art[name].get((x + i, y + j)))}
        t = own[i] if i in own else next(slot); tiles.append((t, px)); chr_[t] = planes(px, {1: 1, 2: 2, 3: 3})
    fslot = {}
    for name in ("0A", "0B", "HB", "0D", "0F", "1A"):
        t = FACE_SLOT if name == "0A" else next(slot)
        x0, y0, d = faces[name]
        fslot[name] = t; chr_[t] = planes({(x - x0, y - y0): c for (x, y), c in d.items()}, FACE)
    for t, (x, y) in zip(SWEAT_SLOTS, SWEAT):
        old = [(i, j) for j in range(8) for i in range(8) if van[t * 16 + 8 + j] >> (7 - i) & 1]
        ox, oy = 7 - max(i for i, _ in old), min(j for _, j in old)
        n = s.crop(x, y, 6, 6); ny = min(j for _, j in n)
        chr_[t] = planes({(min(i + ox, 7), j - ny + oy): c for (i, j), c in n.items()}, FACE)
    shots, copies = shot_tiles(s, cover, chr_, (*PELLET_SLOTS, next(slot)), [own[i] for i in throw] + [spare], [own[i] for i in beam])
    left = len(list(slot))
    # --- sprite lists: [(tile, attribute, x, y)] facing right
    comp = {}
    for sid, (body, fc, ox, oy) in POSE.items():
        l = []
        if fc:
            x0, y0, _ = faces[body]              # this pose's own face position
            l.append((fslot[fc], 1, ox + x0, oy + y0))
        for i, f, x, y in frames[body]: l.append((tiles[i][0], f << 6, ox + x, oy + y))
        comp[sid] = l
        shown = {}
        for t, a, x, y in reversed(l):
            for j in range(8):
                for i in range(8):
                    v = chr_[t][j] >> i & 1 | (chr_[t][j + 8] >> i & 1) << 1
                    if v: shown[(x + (7 - i if a & 0x40 else i) - ox, y + (7 - j if a & 0x80 else j) - oy)] = (a & 1, v)
        # compare with the whole sheet frame, not with the pieces it was built from
        full = s.frame(fc if body == "0A" else body)
        tone = {(0, 1): BLACK, (0, 2): CYAN, (0, 3): BLUE, (1, 1): BLACK, (1, 2): WHITE, (1, 3): SKIN}
        shown = {p: v[1] if body[0] == "B" else tone[v] for p, v in shown.items()}
        want = {p: BEAM[c] for p, c in full.items()} if body[0] == "B" else full
        assert shown == want, (hex(sid), {p: (shown.get(p), want.get(p)) for p in set(shown) | set(want) if shown.get(p) != want.get(p)})
    marine(van, chr_, faces, fslot, s)
    lists = {0x0D: Lists(van, 0x0D, DATA, DATA_END, {*POSE, *SHOT_POSE, *ALIAS}), 0x0B: Lists(van, 0x0B, 0xB39E, 0xB800),
             0x37: Lists(van, 0x37, 0xB537, 0xB7F8)}
    p = lists[0x0D]
    for sid, l in comp.items(): p.sprite(sid, l)
    for sid, src in ALIAS.items(): p.alias(sid, src)
    # standing: MM4's 99-frame cycle (90 open, 9 shut) with the eyes going through half shut. Its
    # twins get as many steps: the game keeps the step when it swaps them
    p.anim((0x00, 0x01), 2, [0x0A] * 30 + [0xA8, 0x0B, 0xA8])
    p.anim((0x02,), 2, [0x10] * 33); p.anim((0x03,), 2, [0x18] * 33)
    for sid, (name, x0) in SHOT_POSE.items(): p.sprite(sid, [(t, a, x + x0, y - (SHOT[name][3] + 1) // 2) for t, a, x, y in shots[name]])
    # shots: 128 frames, longer than any flight, so the start is not seen again
    p.anim((0x18,), 1, [0xA9, 0xAA] + [0x20] * 62)
    p.anim((0x21,), 1, [0xAB, 0xAC] + [0x33, 0x32] * 31)
    p.anim((0x22,), 1, [0x32, 0x33])                        # also a shot that bounced off
    # its six steps set the shot's speed ($3A:88BD). Steps 64 on, while somebody beams in or out (the beam
    # needs its tiles): the half charge
    p.anim((0x20,), 1, FULL_START + [0x32] * 58 + [0xAB, 0xAB, 0xAB, 0xAC, 0x32, 0x33], last=5)
    # flying; steps 64 on as above
    p.anim((0x23,), 1, (FULL_FLY * 22)[:64] + [0x32, 0x33] * 32)
    twins(p, van)
    for sid, src in ((0x73, 0x12), (0x74, 0x13), (0x75, 0x14)): lists[0x0B].sprite(sid, comp[src])
    # bank $37 has no free offset sets, but its three beam sprites can be served by theirs plus the
    # tail of set $2F, whose other sprites use only its first entry. Entries other sprites share stay:
    # a piece of the beam's plain middle goes there.
    b0, b2, b1 = ([(t, a | 2, x, y) for t, a, x, y in comp[i]] for i in (0x12, 0x13, 0x14))
    lists[0x37].sprite(0xFA, [(b0[1][0], 2, -4, -12), (b0[1][0], 2, -4, -4)] + b0, 0x59, 2)
    lists[0x37].sprite(0xFC, [(next(t for t, a, x, y in b1 if (x, y) == (-4, 0)), 2, -4, -4)] + b1, 0x2F, 1)
    lists[0x37].sprite(0xFB, b2, 0x5B)
    for sid, src in ((0xFA, 0x12), (0xFB, 0x13), (0xFC, 0x14)):
        look = lambda l: {q: v[1] for q, v in pixels(chr_, van, l).items()}
        assert look(lists[0x37].made[sid]) == look(comp[src]), hex(sid)
    ending(van, s, chr_, comp[0x0A], frames["0A"], lists[0x0B])
    emit(chr_, lists, left, len(comp), copies, van)


FULL_START, FULL_FLY = [0x31, 0xAD, 0xAD, 0xAE, 0x34, 0x35], [0x36, 0x37, 0xB0]


def shot_tiles(s, cover, chr_, pellet, half, full):
    """-> {frame: [(tile, attribute, x, y)]} from its top left corner, and {copy: {slot: 16 bytes}}.
    White is a layer of its own in front where blue is drawn: body palette 0, face palette 1."""
    def flips(t, f): return tuple(r[::-1] if f & 1 else r for r in (t[::-1] if f & 2 else t))
    def merge(a, b):                                        # None = covered by the layer in front: any colour
        o = tuple(tuple(v if u is None else u for u, v in zip(p, q)) for p, q in zip(a, b))
        return o if all(v is None or u == v for p, q in zip(o, b) for u, v in zip(p, q)) else None
    def bits(t): return planes({(x, y): v for y, r in enumerate(t) for x, v in enumerate(r) if v}, {1: 1, 2: 2, 3: 3})
    made, out = {}, {}                                      # group -> tiles, frame -> [(group, tile, attr, x, y)]
    for name, box in SHOT.items():
        n = s.crop(*box); blue = any(c in (CYAN, BLUE) for c in n.values())
        if blue: n = {p: BLUE if c == SKIN else c for p, c in n.items()}
        group = name[0] if name[0] in "PH" else name; pool = made.setdefault(group, []); l = []
        for pal, at in sorted(cover[name], reverse=True):
            tone = FACE if pal else BODY
            for x, y in at:
                t = tuple(tuple((c := n.get((x + i, y + j))) and (tone[c] if c in tone else None if not pal else 0) or (None if c and not pal and c not in tone else 0)
                                for i in range(8)) for j in range(8))
                for k, f in ((k, f) for k in range(len(pool)) for f in range(4)):
                    if m := merge(pool[k], flips(t, f)): pool[k] = m; break
                else: pool.append(t); k, f = len(pool) - 1, 0
                l.append((group, k, pal | f << 6, x, y))
        # Front first (white before the blue under it), the half charge's lower row last: on lines with more
        # than 8 sprites the PPU then drops the tail, or nothing that shows, not pieces from the middle
        l.sort(key=lambda e: (e[4] == 4 and group == "H", -e[3] - (7.5 if blue and e[2] & 3 else 0)))
        out[name] = (l, n)
    room = {"P": pellet, "H": half}
    for g, pool in made.items(): assert len(pool) <= len(room.get(g, full)), (g, len(pool))
    where = lambda g, k: room.get(g, full)[k]
    for k, t in enumerate(made["P"]): chr_[pellet[k]] = bits(t)
    copies = {c: {where(g, k): bits(t) for g in ("H", c) if g for k, t in enumerate(made[g])} for c in COPIES}
    shots = {}
    for name, (l, n) in out.items():
        shots[name] = [(where(g, k), a, x, y) for g, k, a, x, y in l]
        look = {**chr_, **copies[name if name in copies else None]}
        tone = {(0, 2): CYAN, (0, 3): BLUE, (1, 2): WHITE, (1, 3): SKIN}
        shown = {p: tone[v[:2]] for p, v in pixels(look, None, shots[name]).items()}
        assert shown == n, (name, {p: (shown.get(p), n.get(p)) for p in set(shown) | set(n) if shown.get(p) != n.get(p)})
    print("  shots: " + ", ".join(f"{n} {len(l)} sprites" for n, l in shots.items()) + "; tiles " + ", ".join(f"{g} {len(t)}" for g, t in made.items()))
    return shots, copies


def twins(p, van):
    """The game swaps animation n for n+1 (shooting) and n+2 (throwing) and back with $33 and keeps the
    step it is at ($0540, checked for equality only): a shorter twin would run past its end."""
    def steps(i):
        a = p.ptr.get(0xBE00 + i, p.rd(0xBE00 + i)) | p.ptr.get(0xBF00 + i, p.rd(0xBF00 + i)) << 8
        return (p.data[a - p.at] if a >= p.at else p.rd(a)) & 0x7F
    for a in (0x01, 0x04, 0x07, 0x0A, 0x0D, 0x14): assert steps(a) == steps(a + 1), (hex(a), steps(a), steps(a + 1))


def pixels(chr_, van, l, where=lambda t: t):
    """what a sprite list shows, facing right: {(x, y): (palette, value, tile slot, x and y in it)}"""
    d = {}
    for t, a, x, y in reversed(l):
        w = where(t); b = chr_[w] if w in chr_ else van[w * 16:w * 16 + 16]
        for j in range(8):
            for i in range(8):
                v = b[j] >> i & 1 | (b[j + 8] >> i & 1) << 1
                if v: d[(x + (7 - i if a & 0x40 else i), y + (7 - j if a & 0x80 else j))] = (a & 3, v, w, i, j)
    return d


def marine(van, chr_, faces, fslot, s):
    """Rush Marine's Mega Man (sprites $3D-$47) is MM4's own art in bank $00 $8B00-$8DFF around the
    player's face tile. The helmets differ in a few pixels: draw the new ones into those tiles."""
    import mm4spr as M
    M.rom = van; m = M.Mapper(0x0C, 0x0D)
    get = lambda i: [(t, a, -x - 8, y) for (t, a), (y, x) in zip(*M.sprite(m, i)[2:])]
    where = lambda t: 0xC0 + t - 0x10 if 0x10 <= t < 0x30 else 0xB0 + t - 0x90 if t >= 0x90 else t
    ox, oy = POSE[0x0A][2:]
    looks = {}                                              # face tile -> its place, old and new head
    for t, sid, name in ((0x00, 0x0A, "0A"), (0xD0, 0x0B, "0B")):
        f = faces[name]; n = s.frame(name); fx, fy = f[0] + ox, f[1] + oy
        old = {p: v[:2] for p, v in pixels({}, van, get(sid)).items()}
        new = {(x + ox, y + oy): (1, FACE[c]) if (x, y) in f[2] else (0, BODY[c]) for (x, y), c in n.items()}
        # the helmet down to the shoulders, and all of the 8x8 face
        diff = {q: new[q] for q in new if old.get(q) != new[q]
                and (q[1] < -2 or (0 <= q[0] - fx < 8 and 0 <= q[1] - fy < 8))}
        face_at = [(-x - 8, y) for (t_, a), (y, x) in zip(*M.sprite(m, sid)[2:]) if a & 3 == 1]
        assert face_at == [(fx, fy)], (name, face_at, fx, fy)
        looks[t] = (fx, fy, old, diff)
    chr_[0xD0] = chr_[fslot["0B"]]
    edits, want = {}, {}
    for i in range(0x3D, 0x48):
        l = get(i); was = pixels({}, van, l, where)
        (ft, x, y), = [(where(t), x, y) for t, a, x, y in l if where(t) in looks]
        fx, fy, old, diff = looks[ft]; dx, dy = x - fx, y - fy
        want[i] = {p: v[:2] for p, v in was.items()}
        for q, v in diff.items():
            p = (q[0] + dx, q[1] + dy)
            if p not in was or was[p][:2] != old.get(q): continue           # the canopy is in front there
            want[i][p] = v
            if v[0] == 1: continue                                          # drawn by the face tile
            for t, a, x, y in l:                                            # front-most body tile there
                if a & 3 or not (0 <= p[0] - x < 8 and 0 <= p[1] - y < 8): continue
                e = (where(t), 7 - (p[0] - x) if a & 0x40 else p[0] - x, 7 - (p[1] - y) if a & 0x80 else p[1] - y)
                assert edits.setdefault(e, v[1]) == v[1], (hex(i), q); break
            else: raise AssertionError((hex(i), q))
    for (t, x, y), v in edits.items():
        assert 0xB0 <= t < 0xE0, hex(t)
        b = bytearray(chr_.get(t, van[t * 16:t * 16 + 16]))
        b[y] = b[y] & ~(1 << x) | (v & 1) << x; b[y + 8] = b[y + 8] & ~(1 << x) | (v >> 1) << x
        chr_[t] = bytes(b)
    for i in want:                                                          # nothing else may change
        l = get(i); now = {p: v[:2] for p, v in pixels(chr_, van, l, where).items()}
        odd = {p: (now.get(p), want[i].get(p)) for p in set(now) | set(want[i]) if now.get(p) != want[i].get(p)}
        assert not odd, (hex(i), odd)
    print(f"  Rush Marine: {len(edits)} helmet pixels in tiles " + " ".join(f"${t:02X}" for t in sorted({e[0] for e in edits})))


def ending(van, s, chr_, stand, stand_layout, p):
    """Bank $0B sprites $70/$71 (on the train, hair in the wind) and $72 (jumping off)."""
    slots = iter(ENDING_SLOTS); made = {}
    def tile(px):
        b = planes(px, FACE)
        if b not in made:
            t = made[b] = next(slots); chr_[((ENDING_PAGE if t < 0xF0 else ENDING_PAGE2) >> 4) + t] = b
        return made[b]
    ox, oy = POSE[0x0A][2:]
    body = [q for q, (i, f, x, y) in zip(stand[1:], stand_layout) if y >= 5]    # the stand without its helmet
    for name, wins in (("70", ((3, 0), (11, 0), (3, 8), (11, 8))), ("71", ((2, 0), (10, 0), (18, 0), (3, 8), (11, 8)))):
        n = s.crop(*HAIR[name]); head = {(x, y): c for (x, y), c in n.items() if y < 10 or (y < 12 and 8 <= x < 15)}
        l = []
        for x0, y0 in wins:
            l.append((tile({(x - x0, y - y0): c for (x, y), c in head.items() if 0 <= x - x0 < 8 and 0 <= y - y0 < 8}),
                      1, ox + x0, oy + y0))
        l += body
        where = lambda t: t + ((ENDING_PAGE if t < 0xF0 else ENDING_PAGE2) >> 4) if t >= 0xE0 else t
        shown = {(x - ox, y - oy): {(1, 2): WHITE, (1, 3): SKIN, (0, 2): CYAN, (0, 3): BLUE}.get(v[:2], BLACK)
                 for (x, y), v in pixels(chr_, van, l, where).items()}
        assert shown == n, (name, {q: (shown.get(q), n.get(q)) for q in set(shown) | set(n) if shown.get(q) != n.get(q)})
        p.sprite(int(name, 16), l)
    # $72: the sheet has no jump without the helmet, so MM4's stays, its body in tiles of its own
    import mm4spr as M
    M.rom = van; own = {}
    l = []
    for (t, a), (y, x) in zip(*M.sprite(M.Mapper(0x0A, 0x0B), 0x72)[2:]):
        if t < 0x80:
            if t not in own:
                own[t] = next(slots)
                chr_[((ENDING_PAGE if own[t] < 0xF0 else ENDING_PAGE2) >> 4) + own[t]] = van[t * 16:t * 16 + 16]
            t = own[t]
        l.append((t, a, -x - 8, y))
    p.sprite(0x72, l)


class Lists:
    """sprite, offset and animation lists added to a bank's filler bytes, with their table entries"""
    def __init__(self, van, bank, at, end, replaced=()):
        self.bank, self.at, self.end, self.data, self.ptr, self.sets, self.made = bank, at, end, bytearray(), {}, {}, {}
        self.rd = rd = lambda a: van[(bank - (a < 0xA000)) * 0x2000 + (a & 0x1FFF)]
        used = set()                                        # offset sets of every sprite the tables list and keep
        for i in range(1, 256):
            for lo in (0xB800, 0xB900):
                if lo == 0xB800 and i in replaced: continue
                a = rd(lo + i) | rd(lo + 0x200 + i) << 8
                if 0x8000 <= a < at: used |= {rd(a + 1), rd(a + 1) + 1}
        self.free = iter([k for k in (*range(0x60, 0xFE, 2), *(range(2, 0x60, 2) if replaced else ())) if not used & {k, k + 1}])

    def put(self, b):
        a = self.at + len(self.data); self.data += bytes(b)
        assert a + len(b) <= self.end, (hex(self.bank), hex(a + len(b))); return a

    def entry(self, lo, i, a): self.ptr[lo + i] = a & 255; self.ptr[lo + i + (0x200 if lo == 0xB800 else 0x100)] = a >> 8

    def sprite(self, sid, l, k=None, shared=0):
        """k: use this offset set, whose first `shared` entries other sprites keep using"""
        self.made[sid] = l
        r = tuple(v & 255 for _, _, x, y in l for v in (y, x)); lf = tuple(v & 255 for _, _, x, y in l for v in (y, -x - 8))
        if (lf, r) not in self.sets:
            if k is None: k = next(self.free)
            self.sets[(lf, r)] = k
            for q, v in ((k, lf), (k + 1, r)):
                o = self.rd(0xBC00 + q) | self.rd(0xBD00 + q) << 8
                assert all(self.rd(o + i) == v[i] for i in range(2 * shared)), (hex(sid), hex(q))
            self.entry(0xBC00, k, self.put(lf)); self.entry(0xBC00, k + 1, self.put(r))
        self.entry(0xB800, sid, self.put([len(l) - 1, self.sets[(lf, r)]] + [v for t, a, _, _ in l for v in (t, a)]))

    def alias(self, sid, src):
        for t in (0xB800, 0xBA00): self.ptr[t + sid] = self.ptr[t + src]

    def anim(self, ids, dur, frames, last=None):            # last: the step it starts again after, if not the final one
        a = self.put([len(frames) - 1 if last is None else last, dur] + frames)
        for i in ids: self.entry(0xBE00, i, a)


def emit(chr_, lists, left, poses, copies, van):
    db = lambda b: "  db " + ",".join(f"${v:02X}" for v in b)
    o = ["; generated by tools/megaman_sheet.py from the user's Mega Man sprite sheet - do not edit"]
    last = bank = None
    for t in sorted(chr_):
        if t >> 9 != bank: bank = t >> 9; o.append(f"bank ${bank:02X}")
        if t != last: o.append(f"org ${0x8000 + (t & 0x1FF) * 16:04X}")
        o.append(db(chr_[t])); last = t + 1
    for bank, p in lists.items():
        o += ["", f"bank ${bank:02X}", f"org ${p.at:04X}"]
        for i in range(0, len(p.data), 16): o.append(db(p.data[i:i + 16]))
        last = None
        for a in sorted(p.ptr):
            if a != last: o.append(f"org ${a:04X}")
            o.append(f"  db ${p.ptr[a]:02X}"); last = a + 1
    with open(OUT, "w") as f: f.write("\n".join(o) + "\n")
    # included by hack/shot_tiles.asm: for each copy a count, then slot (from $40) and tile
    b = b"".join(bytes([len(c)]) + b"".join(bytes([t - 0x40]) + v for t, v in c.items()) for c in copies.values())
    assert COPY_DATA + len(b) <= COPY_END and all(0x40 <= t < 0x80 for c in copies.values() for t in c)
    q = ["; generated by tools/megaman_sheet.py from the user's Mega Man sprite sheet - do not edit", "bank $54", f"org ${COPY_DATA:04X}", "Shot_Copies:"] + [db(b[i:i + 16]) for i in range(0, len(b), 16)]
    units = {sid: 16 + COPIES.index(SHOT_POSE[sid][0]) for sid in FULL_START + FULL_FLY}
    assert len(COPIES) == 7                                 # shot_tiles.asm
    q += ["Shot_StartUnits:", db(bytes(units[i] for i in FULL_START)),
          "Shot_FlyUnits:", db(bytes(units[i] for i in (FULL_FLY * 22)[:64]))]
    with open(OUT.replace("megaman_gfx", "megaman_shots"), "w") as f: f.write("\n".join(q) + "\n")
    print(f"megaman_sheet: {len(chr_)} tiles ({left} player slots left), {poses} poses, lists: "
          + ", ".join(f"bank ${b:02X} {len(p.data)} bytes" for b, p in lists.items()))


if __name__ == "__main__": main()
