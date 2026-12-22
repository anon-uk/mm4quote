"""Mega Man's sprites (tools/megaman_sheet.py, docs/MEGAMAN_SPRITES.md), played by controller in Mesen and compared with the sheet.

    MEGAMAN_SHEET=/path/to/sheet.png python3 -I tools/verify_megaman_sprites.py [case ...] [--rom ROM] [--keep FILE]

Every frame of every case, facing right and left:
  - the player's animation, frame number and tick are read from the game; the frame number must be inside the animation's list, move
    in the list's order and not stop
  - all the sprites of that frame's list are in the sprite table, at his place (none missing, none left over from the last pose)
  - tiles + list + sprite table, put together, are the sheet's frame pixel for pixel, face included; without MEGAMAN_SHEET: the pieces
    of tools/megaman_layout.txt in their places with the face at FACE_AT
  - the picture Mesen shows has those pixels in those colours (so nothing is dropped, covered or drawn with a wrong palette)
  - a shot starts at the height of the buster (hand) of the frame he is in, at its end and not inside him
Poses, lists and tiles are read from the ROM; the sheet's frames from megaman_sheet.py. The case "lists" needs no emulator.
--keep FILE pickles the logged frames (the scratch preview script uses them)."""
import collections, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import megaman_sheet as S
import mm4spr as M

arg = sys.argv[1:]
opt = lambda k, d=None: arg[arg.index(k) + 1] if k in arg else d
ROM, KEEP = opt("--rom", "build/mm4quote.nes"), opt("--keep")
rom = open(ROM, "rb").read()[16:]; M.rom = rom
SHEET = S.Sheet(os.environ["MEGAMAN_SHEET"]) if os.environ.get("MEGAMAN_SHEET") else None
PLAYER = M.Mapper(0x0C, 0x0D)
FACE_AT = {}                                                # filled in below: where each frame's face is
TONE = {(0, 1): S.BLACK, (0, 2): S.CYAN, (0, 3): S.BLUE, (1, 1): S.BLACK, (1, 2): S.WHITE, (1, 3): S.SKIN}
STATES = {0: "ground", 1: "air", 2: "slide", 3: "ladder"}

# ---------------------------------------------------------------- the ROM's own lists
def anim(a, m=PLAYER):
    _, flags, dur, frames = M.anim(m, a); return dur, frames, bool(flags & 0x80)

def entries(sid, right, m=PLAYER, alt=False):
    """[(tile, attribute, dx, dy)] in sprite table order, as Obj_Draw writes them ($3E:DDC3)"""
    lo, hi = (0xB900, 0xBB00) if alt else (0xB800, 0xBA00)
    p = m.b1(lo + sid) | m.b1(hi + sid) << 8; n = m.b1(p) + 1; k = m.b1(p + 1) + right
    o = m.b1(0xBC00 + k) | m.b1(0xBD00 + k) << 8
    return [(m.b1(p + 2 + 2 * i), m.b1(p + 3 + 2 * i) ^ (0x40 if right else 0), M.s8(m.b1(o + 2 * i + 1)), M.s8(m.b1(o + 2 * i))) for i in range(n)]

def compose(ent, chr_, base=0):
    """what the entries show: {(x, y): (palette, value)}; the first entry is in front. chr_: tile -> 16 bytes"""
    d = {}
    for t, a, x, y in reversed(ent):
        b = chr_(t)
        for j in range(8):
            for i in range(8):
                v = b[j] >> (7 - i) & 1 | (b[j + 8] >> (7 - i) & 1) << 1
                if v: d[(x + (7 - i if a & 0x40 else i), y + (7 - j if a & 0x80 else j))] = (a & 3, v)
    return d

romtile = lambda t: rom[t * 16:t * 16 + 16]
MENU = list(rom[0x3C * 0x2000 + 0x1B71:0x3C * 0x2000 + 0x1B80])                 # the pause menu's cursor positions -> weapon slots ($3C:$9B71)
def wanted(sid):
    """the sheet's frame of a sprite id, facing right from the player's position: {(x, y): colour}, or None"""
    sid = S.ALIAS.get(sid, sid) if sid not in S.POSE else sid
    if sid not in S.POSE or not SHEET: return None
    body, fc, ox, oy = S.POSE[sid]; n = SHEET.frame(fc if body == "0A" else body)
    return {(x + ox, y + oy): (S.BEAM[c] if body[0] == "B" else c) for (x, y), c in n.items()}

def tones(sid, d):
    beam = S.POSE.get(S.ALIAS.get(sid, sid), ("",))[0][:1] == "B"
    return {p: v[1] if beam else TONE.get(v) for p, v in d.items()}

mirror = lambda d: {(-1 - x, y): v for (x, y), v in d.items()}

# each frame's 8x8 face, from its own top left corner in the sheet (coordinates only; checked against the sheet when it is there)
FACE_AT.update({"01": (10, 6), "02": (9, 6), "03": (6, 6), "07": (10, 6), "08": (9, 6), "09": (6, 6), "0A": (8, 6), "0B": (8, 6), "0C": (8, 6),
                "HB": (8, 6), "0D": (9, 6), "0F": (10, 6), "10": (10, 6), "11": (10, 6), "1A": (10, 8), "18": (10, 6), "1F": (10, 6),
                "19": (10, 8), "1B": (8, 6)})

def placed(sid, right, pieces, frames):
    """without the sheet: where the layout puts the pieces and FACE_AT the face: [(flip bits, dx, dy)], facing `right`"""
    body, fc, ox, oy = S.POSE[S.ALIAS.get(sid, sid) if sid not in S.POSE else sid]
    l = [(0, ox + FACE_AT[body][0], oy + FACE_AT[body][1])] if fc else []
    l += [(f << 6, ox + x, oy + y) for i, f, x, y in frames[body]]
    return [(a ^ 0x40, x, y) if right else (a, -x - 8, y) for a, x, y in l]     # tiles are stored facing left

# ---------------------------------------------------------------- playing
LOG = r"""
verify = {on = false, seen = {}, n = 0, px = nil}
verify.names = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-./:;<=>?@[]^_{|}~"
emu.addEventCallback(function()
  if not verify.on then return end
  local V, rd, spr = verify, function(a) return emu.read(a, emu.memType.nesDebug) end, emu.memType.nesSpriteRam
  local st, sh, oam, pal, pic = {}, {}, {}, {}, {}
  for _, a in ipairs({0x30, 0x558, 0x540, 0x570, 0x528, 0x5B8, 0x6B, 0x330, 0xFC, 0x378, 0x390, 0xA0, 0xEA, 0x16}) do st[#st + 1] = string.format("%02x", rd(a)) end
  for k = 1, 3 do for _, a in ipairs({0x300, 0x558, 0x540, 0x528, 0x330, 0x378, 0x390, 0x5B8}) do st[#st + 1] = string.format("%02x", rd(a + k)) end end
  for a = 0, 255 do sh[#sh + 1] = string.format("%02x", rd(0x200 + a)); oam[#oam + 1] = string.format("%02x", emu.read(a, spr)) end
  for a = 0, 31 do pal[#pal + 1] = string.format("%02x", emu.read(a, emu.memType.nesPaletteRam)) end
  local x0, y0 = 0, 0
  if V.px then
    x0, y0 = V.px, V.py; local b = emu.getScreenBuffer()
    for y = y0, y0 + 63 do for x = x0, x0 + 63 do
      local c = "?"
      if x >= 0 and x < 256 and y >= 0 and y < 240 then
        local p = b[y * 256 + x + 1] & 0xFFFFFF; c = V.seen[p]
        if not c then V.n = V.n + 1; c = V.names:sub(V.n, V.n); V.seen[p] = c; print(string.format("COLOR %s %06x", c, p)) end
      end
      pic[#pic + 1] = c
    end end
  end
  V.px, V.py = ((rd(0x330) - rd(0xFC)) & 255) - 32, rd(0x378) - 32
  print("FRAME " .. V.on .. " " .. table.concat(st) .. " " .. table.concat(sh) .. " " .. table.concat(oam) .. " " .. table.concat(pal) .. " " .. x0 .. " " .. y0 .. " " .. table.concat(pic))
end, emu.eventType.endFrame)
"""
Frame = collections.namedtuple("Frame", "state anim idx tick flags blink stop x scroll y ypage weapon off pad objs shadow oam pal x0 y0 pic")
class Player:
    """the run: Cossack 2's first room (one screen, no enemies)"""
    def __init__(self):
        from mesen import Run
        self.r = Run(ROM, fresh_save=True, zero_ram=True); self.r.prefix.append(LOG); self.weapon = 0
    def log(self, name):
        self.r.chr(name, 0x1000, 0x1FFF); self.r.lua(f'verify.on = "{name}"; verify.px = nil')
    def stop(self): self.r.lua("verify.on = false")
    def do(self, frames, *buttons):
        """`frames` frames of these buttons, his energy kept full"""
        self.r.write(0xB0, 0x9C); self.r.hold(frames, *buttons)
    def place(self, x, y, side, hang=False):
        """fixture: put him there, turned to `side` by the pad; standing, or on the ladder (grabbed with Up)"""
        for k in (1, 2, 3): self.r.write(0x300 + k, 0)
        for a, v in ((0xB0, 0x9C), (0x3D8, 0), (0x3F0, 0), (0x3C, 0), (0x5B8, 0)): self.r.write(a, v)
        self.r.write(0x330, 100).write(0x378, 180).write(0x30, 0); self.do(4, side); self.do(16)
        self.r.write(0x330, x).write(0x378, y)
        if hang: self.r.write(0x30, 1); self.do(4, "up"); self.do(6)
        else: self.do(8)
    def select(self, w):
        """fixture: weapon slot w with full energy and the pause menu's cursor on it; then the menu, opened and closed"""
        if w == self.weapon: return
        self.weapon = w; self.r.write(0x138, MENU.index(w)).write(0xB0 + w, 0x9C); self.do(4)
        self.do(6, "start"); self.do(60); self.do(6, "start"); self.do(90)

CASES = collections.OrderedDict()
def case(name, needs=(), at=(100, 116, 180), sides=("right", "left"), weapon=0, shot=None, limit=0):
    """needs: sprite ids that have to turn up; at: where he starts (x facing right, x facing left, y);
    shot: None, or the (low, high) height of a shot's middle below the end of his arm in its first frame;
    limit: frames in which some of his sprites may be cut by the eight-sprites-a-line limit (as many as in MM4 itself)"""
    def add(f): CASES[name] = dict(play=f, needs=needs, at=at, sides=sides, weapon=weapon, shot=shot, limit=limit); return f
    return add
RUN, LEDGE = (48, 200, 180), (50, 50, 132)                  # Cossack 2's first room: the floor, the ledge under the open shaft
LADDER = (200, 200, 46)
BACK = {"right": "left", "left": "right"}
STEP = 8                                                    # frames: his first step takes 6
LEVEL, HAND = (-1.5, 1.5), (-2, 2)                         # px, middle of a shot below (+) or above (-) the buster's; the weapons' bigger shots

@case("teleport-in", needs=(0x12, 0x13, 0x14, 0x0A), sides=("right",))
def _(p, s): p.do(30)                                       # (the log starts before the landing: play())
@case("stand", needs=(0x0A, 0x0B))
def _(p, s): p.do(110)                                      # one round of 99 frames, with the blink
@case("walk", needs=(0x0C, 0x07, 0x08, 0x09, 0x0A), at=RUN)
def _(p, s): p.do(3, s); p.do(20); p.do(70, s); p.do(20)
@case("shoot-stand", needs=(0x10,), shot=LEVEL)
def _(p, s): p.do(3, "b"); p.do(40)
@case("shoot-blink", needs=(0x10, 0x0A))
def _(p, s):                                                # fire at every part of the standing animation, then walk off at once
    for k in range(5): p.do(4 + k * 21); p.do(3, "b"); p.do(4); p.do(12, BACK[s] if k & 1 else s); p.do(12)
@case("shoot-walk", needs=(0x01, 0x02, 0x03), at=RUN, shot=LEVEL)
def _(p, s): p.do(16, s); p.do(3, "b", s); p.do(18, s); p.do(3, "b", s); p.do(16, s); p.do(20)
@case("jump", needs=(0x0F,), at=LEDGE)
def _(p, s): p.do(20, "a"); p.do(40)
@case("shoot-jump", needs=(0x11, 0x0F), at=LEDGE, shot=LEVEL)
def _(p, s): p.do(8, "a"); p.do(3, "a", "b"); p.do(50)
@case("slide", needs=(0x1B,), at=RUN)
def _(p, s): p.do(2, "down"); p.do(3, "down", "a"); p.do(30, "down"); p.do(20)
@case("shoot-slide", needs=(0x1B,), at=RUN)
def _(p, s): p.do(2, "down"); p.do(3, "down", "a"); p.do(3, "down"); p.do(3, "down", "b"); p.do(24, "down"); p.do(30)
@case("charge", limit=11, needs=(0x0A, 0x10), shot=LEVEL)
def _(p, s): p.do(130, "b"); p.do(50)
@case("charge-half", needs=(0x0A, 0x10), shot=LEVEL)
def _(p, s): p.do(50, "b"); p.do(50)
@case("ladder", needs=(0x04, 0x05), at=LADDER)
def _(p, s): p.do(14, "up"); p.do(8); p.do(12, "down"); p.do(8)
@case("shoot-ladder", needs=(0x1A,), at=LADDER, shot=LEVEL)
def _(p, s): p.do(4, "up"); p.do(4); p.do(3, "b", s); p.do(30); p.do(3, "b", s); p.do(30)
@case("hurt", needs=(0x0D,))
def _(p, s):                                                # fixture: what the contact code ($3A:81EF) sets, without an enemy
    for a, v in ((0x468, 0), (0x480, 0), (0x32, 0), (0x33, 0), (0x540, 0), (0x570, 0), (0x558, 0x11), (0x30, 6)): p.r.write(a, v)
    p.do(60)
def throw(p, anim):                                         # fixture: what MM4's throwing weapons set ($3C:$8E8B); all of them are cut now
    for a, v in ((0x558, anim), (0x540, 0), (0x570, 0), (0x32, 0x10), (0x33, 2)): p.r.write(a, v)
@case("throw", needs=(0x18,))
def _(p, s): throw(p, 0x03); p.do(24)
@case("throw-jump", needs=(0x1F,), at=LEDGE)
def _(p, s): p.do(6, "a"); throw(p, 0x09); p.do(24)
@case("throw-ladder", needs=(0x19,), at=LADDER)
def _(p, s): p.do(4, "up"); throw(p, 0x0C); p.do(24)
UP = (128, 128, 180)                                        # under the opening between the ledges
for _w, _n, _p, _s in ((4, "misery", (0, 0, 0, 0), HAND), (7, "whip", (0x10, 0x03, 0x11, 0x1A), HAND), (9, "shovel", (0x0F, 0x0F, 0x0F, 0x0F), None),
                       (11, "mario", (0x18, 0x18, 0x1F, 0x19), HAND), (13, "doc", (0x10, 0x03, 0x11, 0x1A), HAND)):
    _p = [(k,) if k else () for k in _p]
    case(f"{_n}-stand", _p[0], weapon=_w, shot=_s)(lambda p, s: (p.do(3, "b"), p.do(70), p.do(14, s)))
    case(f"{_n}-walk", _p[1], RUN, weapon=_w, shot=_s)(lambda p, s: (p.do(14, s), p.do(3, "b", s), p.do(24, s), p.do(8)))
    case(f"{_n}-jump", _p[2], UP, weapon=_w, shot=_s)(lambda p, s: (p.do(3, "a"), p.do(3, "a", "b"), p.do(36)))
    case(f"{_n}-ladder", _p[3], LADDER, weapon=_w, shot=_s)(lambda p, s: (p.do(4, "up"), p.do(3), p.do(3, "b", s), p.do(26)))
@case("ladder-top", needs=(0x04, 0x05, 0x06, 0x0A), at=(40, 40, 46), sides=("right",))
def _(p, s): p.do(200, "up")                                # through the shaft into the room above, and onto its floor
@case("teleport-out", needs=(0x12, 0x13, 0x14), sides=("right",))
def _(p, s): p.r.write(0x30, 8); p.do(70)                   # fixture: the state the end of a stage sets

def play(names):
    """-> {(case, side): (frames, sprite patterns)}, colour letters; one Mesen run"""
    p = Player(); out = {}; colours = {}
    if "teleport-in" in names:
        r = p.r.start_stage; steps = p.r.steps; r("skull", stage=9)
        steps[-1:] = []; p.log("teleport-in:right"); p.r.until(0x30, 0, what="landing"); CASES["teleport-in"]["play"](p, "right"); p.stop()
    else: p.r.start_stage("skull", stage=9)
    p.r.wait(30)
    order = sorted((n for n in names if n != "teleport-in"), key=lambda n: (n in ("ladder-top", "teleport-out"), n == "teleport-out", CASES[n]["weapon"]))
    for n in order:
        c = CASES[n]; p.select(c["weapon"])
        for s in c["sides"]:
            x, xl, y = c["at"]; p.place(x if s == "right" else xl, y, s, hang=y == LADDER[2]); p.log(f"{n}:{s}"); p.do(2); c["play"](p, s); p.stop()
            p.do(4)
    z = p.r.go(timeout=300)
    if z.timeout or z.code: print(f"FAIL the run stopped: {z.timeout or z.code} {z.stderr[-300:]}")
    for l in z.log.splitlines():
        if l.startswith("COLOR "): _, c, v = l.split(); colours[c] = v
        if not l.startswith("FRAME "): continue
        _, name, st, sh, oam, pal, x0, y0, *pic = l.split(" "); st = bytes.fromhex(st)
        f = Frame(*st[:14], [st[14 + 8 * k:22 + 8 * k] for k in range(3)], bytes.fromhex(sh), bytes.fromhex(oam), bytes.fromhex(pal), int(x0), int(y0), pic[0] if pic else "")
        out.setdefault(tuple(name.split(":")), ([], z.chr[name]))[0].append(f)
    return out, colours

# ---------------------------------------------------------------- checking
def pixels(sid, right, tile):
    return compose(entries(sid, right), tile)

def frame_faults(sid, right, tile):
    """a sprite of the player's lists, put together from `tile`, against the sheet (or the layout)"""
    if sid not in S.POSE and sid not in S.ALIAS: return []
    d = pixels(sid, right, tile); want = wanted(sid)
    if want is not None:
        want = want if right else mirror(want); got = tones(sid, d); odd = [q for q in set(got) | set(want) if got.get(q) != want.get(q)]
        return [f"sprite ${sid:02X}: {len(odd)} pixels are not the sheet's, x {min(x for x, _ in odd)}..{max(x for x, _ in odd)} y {min(y for _, y in odd)}..{max(y for _, y in odd)}"] if odd else []
    if d != pixels(sid, right, romtile): return [f"sprite ${sid:02X}: its tiles are not the ROM's"]
    got = sorted((a & 0xC0, x, y) for t, a, x, y in entries(sid, right)); lay = sorted(placed(sid, right, *LAYOUT))
    return [f"sprite ${sid:02X}: pieces not where the layout has them: {sorted(set(got) ^ set(lay))[:4]}"] if got != lay else []

def reach(d, right):
    """the end of the arm: (x of the furthest column, middle of the rows of its last two columns)"""
    x = max(q[0] for q in d) if right else min(q[0] for q in d); rows = [q[1] for q in d if abs(q[0] - x) < 2]
    return x, (min(rows) + max(rows)) / 2

def find(shadow, exp, bx, by):
    """index in the sprite table of the run of entries `exp` drawn at (bx, by), or None"""
    want = [((by + y) & 255, t, a & 0xC3, (bx + x) & 255) for t, a, x, y in exp]
    have = [(shadow[i], shadow[i + 1], shadow[i + 2] & 0xC3, shadow[i + 3]) for i in range(0, 256, 4)]
    return next((k for k in range(65 - len(want)) if have[k:k + len(want)] == want), None), want, have

def check(name, side, frames, chr_, rgb):
    """-> (faults: {text: [frame numbers]}, sprite ids seen, shots: [(sprite id, height difference, gap)])"""
    bad = collections.OrderedDict(); seen = collections.Counter(); shots = []; done = {}; drawn = late = step = 0
    fault = lambda i, text: bad.setdefault(text, []).append(i)
    tile = lambda t: chr_[t * 16:t * 16 + 16]
    mine = {t for l in COMP.values() for t in l} & (set(S.SLOTS) | {0})
    same = 0
    for i, p in enumerate(frames):
        if p.state == 7: fault(i, "he died"); break
        q = frames[i - 1] if i else None
        if p.weapon != CASES[name]["weapon"]: fault(i, f"weapon slot {p.weapon} is on, not {CASES[name]['weapon']}")
        if not p.anim or p.flags & 4 or p.ypage: continue
        step = step + 1 if p.anim in (0x0D, 0x0E, 0x0F) and not p.stop else 0
        if step > STEP: fault(i, f"animation ${p.anim:02X}: the first step lasts more than {STEP} frames, he does not walk off")
        dur, lst, alt = anim(p.anim); at = p.idx & 0x7F
        # --- the frame counter: inside the list, in its order, not stopped
        if at >= len(lst): fault(i, f"animation ${p.anim:02X}: frame number past the end of its {len(lst)} frames"); continue
        if (p.tick & 0x7F) > dur: fault(i, f"animation ${p.anim:02X}: tick past the {dur + 1} of a frame, so it stands still")
        if q and q.anim == p.anim:
            nxt = (q.idx + 1) % len(lst)
            if at not in (q.idx, nxt, 0): fault(i, f"animation ${p.anim:02X}: frame {at} after frame {q.idx}")
            same = same + 1 if (q.idx, q.tick) == (p.idx, p.tick) and q.state != 3 else 0
            if same >= 4 and not p.stop and p.state != 3 and len(set(lst)) > 1 and p.anim not in (0x13, 0x32, 0x33) and not p.blink & 0x80: fault(i, f"animation ${p.anim:02X}: stopped at frame {at}")
        else: same = 0
        sid = lst[at]; right = bool(p.flags & 0x40)
        if not sid or p.anim == 0x33: continue                                    # ($33: READY)
        seen[sid] += 1
        # --- all of its sprites, where he is
        exp = entries(sid, right, alt=alt); bx, by = (p.x - p.scroll) & 255, p.y
        n = frames[i + 1] if i + 1 < len(frames) else None
        if not n: continue
        if any(a != b for k, (a, b) in enumerate(zip(p.shadow, n.oam)) if k & 3 != 2):       # the game had not finished this frame (lag)
            late += 1
            if late > 2: fault(i, "more than two frames running that the game did not finish")
            continue
        late = 0
        k, want, have = find(p.shadow, exp, bx, by)
        if p.blink and not p.blink & 0x80 and p.blink & 2: continue              # the flicker after a hit
        if k is None:
            lost = [w for w, e in zip(want, exp) if w not in have and by + e[3] >= 0]     # (above the screen Obj_Draw leaves them out)
            if not lost and min(by + e[3] for e in exp) < 0: continue
            fault(i, f"sprite ${sid:02X}: {len(lost)} of its {len(want)} sprites missing" if lost else f"sprite ${sid:02X}: sprites in another order"); continue
        drawn += 1
        rest = [h for j, h in enumerate(have) if not k <= j < k + len(want) and h[0] < 0xEF and h[1] in mine and not h[2] & 2]
        if rest: fault(i, f"sprite ${sid:02X}: {len(rest)} more sprites with his tiles, such as ${rest[0][1]:02X} at {rest[0][3]},{rest[0][0]}")
        # --- the frame itself
        if (sid, right) not in done: done[sid, right] = frame_faults(sid, right, tile)
        for t in done[sid, right]: fault(i, t)
        # --- what is on the screen: the next frame shows this sprite table
        if n.pic and not n.off:
            d = compose(exp, tile); front = compose([(h[1], h[2], h[3], h[0]) for h in have[:k] if h[0] < 0xEF], tile) if k else {}
            cut = crowded(have)
            for (x, y), v in d.items():
                sx, sy = bx + x, by + y
                if (sx, sy) in front or not (0 <= sx < 256 and sy < 239) or not (0 <= sx - n.x0 < 64 and 0 <= sy + 1 - n.y0 < 64): continue
                rgb[n.pal[0x10 + v[0] * 4 + v[1]]][n.pic[(sy + 1 - n.y0) * 64 + sx - n.x0]].append((name, side, i, sid, sy + 1 in cut and any(
                    k + e in cut[sy + 1] and ex <= x < ex + 8 and ey <= y < ey + 8 for e, (_, _, ex, ey) in enumerate(exp))))
        # --- shots
        for j, o in enumerate(p.objs):
            if not (o[0] and o[1]) or i == 0 or (q.objs[j][0] == o[0] and q.objs[j][1] and object_pixels(q.objs[j], tile)): continue
            d = object_pixels(o, tile)
            if not d: continue
            r = bool(p.flags & 0x40); x, y = reach(pixels(sid, right, romtile), r); ox, oy = (o[4] - p.x), (o[5] - p.y)
            ox = (ox + 128) % 256 - 128; ys = [c[1] + oy for c in d]; near = min(c[0] + ox for c in d) if r else max(c[0] + ox for c in d)
            if min(c[0] + ox for c in d) < -12 and max(c[0] + ox for c in d) > 12: shots.append((sid, o[0], o[1], None, None)); continue    # a shield around him
            dy = (min(ys) + max(ys)) / 2 - y; dy = min(dy, dy + p.y - q.y, key=abs)                     # (some are placed before he moves in that frame)
            shots.append((sid, o[0], o[1], dy, (near - x) if r else (x - near)))
    return bad, seen, shots, drawn

def crowded(have):
    """screen line -> the sprite table entries it leaves out: the hardware draws the first eight on a line"""
    on = collections.defaultdict(list)
    for j, h in enumerate(have):
        if h[0] < 0xEF:
            for y in range(h[0] + 1, h[0] + 9): on[y].append(j)
    return {y: set(l[8:]) for y, l in on.items() if len(l) > 8}

def object_pixels(o, tile):
    bank = rom[0x3E * 0x2000 + 0x1FFA + o[0]]; m = M.Mapper(bank - 1, bank)
    try: dur, lst, alt = anim(o[1], m); sid = lst[min(o[2] & 0x7F, len(lst) - 1)]
    except IndexError: return {}
    return compose(entries(sid, bool(o[3] & 0x40), m, alt), tile) if sid else {}

LAYOUT = S.read_layout()
COMP = {sid: [t for t, *_ in entries(sid, 1)] for sid in (*S.POSE, *S.ALIAS)}

# poses the game swaps by adding $33 (0, 1 shooting, 2 throwing) to $0558 without starting the animation again
SWAPS = ((0x00, 0x01), (0x01, 0x02), (0x04, 0x05), (0x07, 0x08, 0x09), (0x0A, 0x0B), (0x0D, 0x0E, 0x0F), (0x14, 0x15))

def static(sheet_only=False):
    """the lists and tiles in the ROM against the sheet, both ways round, no emulator: [fault]"""
    bad = []
    for sid in (*S.POSE, *S.ALIAS):
        for right in (True, False): bad += [f"{t} ({'right' if right else 'left'})" for t in frame_faults(sid, right, romtile)]
        a, b = pixels(sid, True, romtile), pixels(sid, False, romtile)
        if mirror(a) != b: bad.append(f"sprite ${sid:02X}: left is not the mirror image of right")
    if SHEET:
        for n in S.BOX:
            f = S.face(n, SHEET.frame(n))
            if (f and f[:2]) != FACE_AT.get(n): bad.append(f"frame {n}: FACE_AT is {FACE_AT.get(n)}, the sheet's face is at {f and f[:2]}")
    for group in SWAPS:
        n = [(len(anim(a)[1]), anim(a)[0]) for a in group]
        if len(set(n)) > 1: bad.append("animations " + "/".join(f"${a:02X}" for a in group) + " are swapped mid-way but differ: " + ", ".join(f"{c} frames of {d + 1}" for c, d in n))
    for a, b in ((0x03, 0x01), (0x09, 0x07), (0x0C, 0x0A)):                        # back from throwing: the tick is kept, the frame number is not
        if anim(a)[0] > anim(b)[0]: bad.append(f"animation ${a:02X} (throwing) has a longer frame than ${b:02X}, {anim(a)[0] + 1} and {anim(b)[0] + 1}: the tick it leaves is past the end")
    known = set(S.POSE) | set(S.ALIAS)
    for a in range(0x40):
        dur, lst, _ = anim(a)
        if len(lst) < 100 and known & set(lst) and any(f not in known and f not in (0x0E,) for f in lst): bad.append(f"animation ${a:02X}: a frame that is not in the layout: {[hex(f) for f in lst if f not in known]}")
    return bad

def report(title, bad):
    print(("FAIL " if bad else "PASS ") + title)
    for t, l in bad.items(): print(f"       {t}" + (f"  ({len(l)} frames, first {l[0]})" if l else ""))
    return bool(bad)

def main():
    skip = {opt("--rom"), KEEP, opt("--from"), "--rom", "--keep", "--from"}; names = [n for n in arg if n not in skip]
    odd = [n for n in names if n not in CASES and n != "lists"]
    if odd: sys.exit(f"no case {odd}; there are: lists {' '.join(CASES)}")
    print("compared with " + ("the sheet" if SHEET else "the layout data (MEGAMAN_SHEET is not set)")); fails = 0
    if not names or "lists" in names: fails += report("lists: every pose in the ROM, both ways round; swapped animations equally long", {t: [] for t in static()})
    play_names = [n for n in CASES if n in names or not names]
    if "--from" in arg: out, colours = pickle.load(open(opt("--from"), "rb"))
    elif play_names: out, colours = play(play_names)
    else: out, colours = {}, {}
    if KEEP: pickle.dump((out, colours), open(KEEP, "wb"))
    rgb = collections.defaultdict(lambda: collections.defaultdict(list)); res = []
    for n in play_names:
        for side in CASES[n]["sides"]:
            if (n, side) not in out:
                res.append((n, side, {"no frames: the run did not get there": []}, "", []))
                continue
            frames, chr_ = out[n, side]; bad, seen, shots, drawn = check(n, side, frames, chr_, rgb)
            if not drawn: bad["he was not on the screen"] = []
            gone = [f"${k:02X}" for k in CASES[n]["needs"] if not seen[k]]
            if gone: bad["pose never shown: " + " ".join(gone)] = []
            if CASES[n]["shot"]:
                lo, hi = CASES[n]["shot"]
                if not shots: bad["no shot"] = []
                for sid, kind, a, dy, gap in shots:
                    if dy is None: continue
                    if not lo <= dy <= hi: bad[f"shot ${a:02X} starts {abs(dy):g} px {'below' if dy > 0 else 'above'} the buster (sprite ${sid:02X})"] = []
                    if not -10 <= gap <= 8: bad[f"shot ${a:02X} starts {gap:g} px from the end of the arm (sprite ${sid:02X})"] = []
            res.append((n, side, bad, f"{drawn} frames drawn, poses {' '.join(f'{k:02X}' for k in sorted(seen))}", shots))
    # the screen: each palette entry must have shown as one colour everywhere (the usual one of its uses)
    where = {(n, s): b for n, s, b, _, _ in res}
    for v, l in rgb.items():
        good = max(l, key=lambda c: len(l[c]))
        for c, uses in l.items():
            if c == good: continue
            for (n, s, i, sid, limit), k in collections.Counter(uses).items():
                l = where[n, s].setdefault(f"sprite ${sid:02X}: parts not shown, more than eight sprites on their lines" if limit else f"sprite ${sid:02X}: pixels not on the screen as drawn (colour ${v:02X} shows as #{colours.get(c, c)})", [])
                if i not in l: l.append(i)
    notes = collections.defaultdict(list)
    for (n, s), bad in where.items():
        cut = [t for t in bad if t.endswith("sprites on their lines")]; k = sum(len(bad[t]) for t in cut)
        if 0 < k <= CASES[n]["limit"]: notes[n, s] = [f"{t} ({len(bad.pop(t))} frames; MM4 itself: {CASES[n]['limit']})" for t in cut]
    for n, side, bad, text, shots in res:
        fails += report(f"{n} {side}: {text}", bad)
        for t in notes[n, side]: print("       allowed: " + t)
        for (sid, kind, a, dy, gap), k in collections.Counter(shots).items():
            print(f"       shot type ${kind:02X} animation ${a:02X}: a shield around him" if dy is None else f"       shot type ${kind:02X} animation ${a:02X} from sprite ${sid:02X}: middle {dy:+g} px from the buster's, {gap:g} px in front of it")
    print(f"{fails} failed" if fails else "all passed"); return fails

if __name__ == "__main__": sys.exit(1 if main() else 0)
