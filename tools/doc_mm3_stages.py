"""Doc Robot's stage: Mega Man 3's four Doc Robot stages, complete, chained (user, 2026-11-08:
"can you not just straight up pull the stages from mega man 3?"; chose whole stages, with the
mid-bosses to be MM3's own Doc Robots). Replaces tools/doc_mm3_stage.py's excerpts.

Each MM3 Doc Robot stage becomes one MM4 stage, MM3's data copied as is (build/mm3/mm3.nes,
tools/mm3_rom.sh; format in tools/mm3stage.py): screens, 32x32 blocks, metatiles, room table,
palettes, checkpoints, and its BG CHR verbatim (MM3's two 2 KB BG banks = MM4's 256 BG tiles).
  MM4 stage 0 (Bright Man's, cut)  <- Doc Needle   (MM3 stage 8)
  MM4 stage 4 (Ring Man's, cut)    <- Doc Gemini   (MM3 stage 9)
  MM4 stage 5 (Dust Man's, cut)    <- Doc Spark    (MM3 stage 10)
  MM4 stage 7 (the Doc Robot slot) <- Doc Shadow   (MM3 stage 11): its arena holds the final
                                      Doc Robot (Skull Man's progress identity: clear, rewards)
Choosing Doc Robot starts the chain (hack/docrobot_stages.asm): Needle -> Gemini -> Spark ->
Shadow; entering a stage's end arena moves on to the next stage (MM4's own stage restart, no
life lost). MM3's arenas are empty for now (its end-of-stage Doc Robots are the next step).
Collision: MM3 $10 solid, $20 ladder, $40 ladder top, $50 spikes -> MM4 $30, $80 water ->
MM4 $60, Gemini's $60 web crystals passable (as in MM3: only $10 is solid there).
Shutters: where two rooms meet sideways and both edge columns are solid over 3+ rows that are
open on both inner sides and stand on floor, MM3 has a boss shutter;
it becomes MM4's boss door (metatile $FF, collision $50, drawn as the stage's own shutter
metatile) in the outgoing screen's last column, at the rows open on both sides; the incoming
column 0 stays a solid frame (MM4's door carries Quote past it).
Adaptations for Quote (no slide, no Rush) are listed in CARVE / SEAL and checked by
tools/test_doc_reach.py.
    python3 -I tools/doc_mm3_stages.py [preview DIR]
Without build/mm3/mm3.nes the committed output is kept.
"""
import collections, json, os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import mm3stage as M

OUT = Path("hack/gen/docrobot_stages.asm")
DEFS = Path("hack/gen/docrobot_stages_defs.asm")
JSON = Path("hack/gen/docrobot_stages.json")
B = 8192
# (name, MM3 stage, MM4 stage, MM4 stage bank, CHR (bank, $A000-window offset))
# (Doc Gemini, MM3 stage 9, and Doc Spark, 10, gave their room to the data centre, 2026-12-24: tools/datacenter_stage.py)
STAGES = [("needle", 8, 0, 0x20, (0x4D, 0x0600)), ("shadow", 11, 7, 0x27, (0x57, 0x0300))]
CHR_LIMIT = {0x4D: 0x2000, 0x5A: 0x1800, 0x4C: 0x1800, 0x57: 0x1400}
RUNNING_SKY = 0x06
DOC_SPRITES = [0x51, 80, 0x80, 0x1A]            # Doc Robot's tiles (tools/docrobot2chr.py)
DOC_PALS = [15, 15, 0x27, 0x15, 15, 15, 0x30, 0x37]   # sprite palettes 2/3: body, face              # stage music track (tools/running_sky.py replaces track $06)
# MM3 passages Mega Man slides through (Quote has no slide) get one more row; steps where MM3's
# route needs more than a jump: (MM3 screen, x, y, MM4 collision)
# (x and y may be ranges)
CARVE = {"gemini": [(22, range(14, 16), 10, 0x60), (23, range(0, 2), 10, 0x60), (18, 4, 8, 0x00),
                    (12, range(8, 10), 10, 0x00)],
         "needle": [(3, range(6, 14), 10, 0x00), (4, range(2, 4), 10, 0x00)],   # the slide corridor under the drop
         "spark": [(20, range(10, 12), 6, 0x00), (12, range(6, 8), 8, 0x00),   # (12: a slide gap under a pillar)
                   (8, range(0, 8), 10, 0x00), (9, range(2, 13), 8, 0x00)]}    # (8, 9: slide passages)
# MM3 metatile blocks copied as they are (art and collision): (from screen, x, y, w, h, [(to screen, x, y)])
# Needle's sky (MM3 screens 12-18) is a Rush Jet crossing with no floor; Quote's Booster (this
# hack's Rush) covers ~16 cells, so MM3's own floating girder (screen 13) is repeated across it
# with gaps a plain jump clears (5 cells).
def _girders():
    out, cur = [], 12 * 16 + 4                       # the first open cell past the floor (screen 12 col 3)
    keep = [13 * 16 + 12, 15 * 16 + 4, 18 * 16 + 10]  # MM3's own: screens 13, 15, 18
    while cur < keep[-1]:
        k = min(k for k in keep if k >= cur)
        if k - cur <= 5: cur = k + 2; continue
        out.append(((cur + 5) // 16, (cur + 5) % 16, 12)); cur += 7
    return out
# Shadow's pit (screens 8-11) is crossed on MM3's trap platforms (objects, type $5A, not ported):
# a static 2-cell platform (the tanks' top edge, screen 9) at each one's MM3 spawn point.
TRAPS = [(8, 48, 152), (8, 112, 136), (8, 152, 88), (8, 208, 72), (10, 48, 120), (10, 112, 120),
         (10, 176, 136), (10, 240, 184), (11, 48, 104), (11, 48, 152), (11, 112, 88), (11, 112, 136),
         (11, 176, 104)]     # (MM3 screen, x, y) from MM3's object list ($AB00-$AE00)
_traps = [(sc, x // 16 - 1, y // 16) for sc, x, y in TRAPS]
STAMP = {"needle": [(13, 12, 12, 2, 2, _girders())],
         "shadow": [(9, 0, 4, 1, 1, _traps), (9, 7, 4, 1, 1, [(sc, x + 1, y) for sc, x, y in _traps])]}
EGGS = {"gemini": 0x70}         # MM3's shootable egg blocks (cleared on hit): MM4 has no breakable
                                # tiles, so they start cleared
# collision only, MM3's art kept (cells MM3 draws as background): (screen, x, y, collision)
RECOLL = {"shadow": [(0, range(2, 14), 5, 0x00)]}   # MM3 drops Mega Man in below this invisible
                                                     # floor; MM4's teleport would stop on it
SEAL = {}

def mm4_col(a):
    c = a & 0xF0
    return {0x00: 0x00, 0x10: 0x10, 0x20: 0x20, 0x40: 0x40, 0x50: 0x30, 0x60: 0x00, 0x80: 0x60}.get(c, 0x10)
PASS = (0x00, 0x20, 0x40, 0x60)
def kind(c): return "S" if c in (0x10, 0x50) else "L" if c == 0x20 else "T" if c == 0x40 else "X" if c == 0x30 else "A"

class Stage:
    def __init__(self, name, n):
        self.name, self.st = name, M.Stage(n)
        st = self.st
        rooms = st.rooms()
        # rooms up to and including the arena (the last room of the main run: MM3's second
        # checkpoint is the boss corridor, the arena follows it)
        corridor = st.rd(0xAAF0 + 1)
        self.rooms = rooms[:corridor + 2]
        self.nscreens = sum(c for _, _, c in self.rooms)
        self.arena = len(self.rooms) - 1
        self.grids = [st.grid(s) for s in range(self.nscreens)]
        self.cols = [np.vectorize(lambda m: mm4_col(st.attr(m)))(g) for g in self.grids]
        self.room_of = [r for r, (_, s0, c) in enumerate(self.rooms) for _ in range(c)]
        self.keys = self.learn()
        self.doors, self.shutter_mt = [], None
    def learn(self):
        keys = [collections.defaultdict(collections.Counter) for _ in range(4)]
        for g, C in zip(self.grids, self.cols):
            K = np.vectorize(kind)(C)
            for y in range(1, 15):
                for x in range(1, 15):
                    nb = tuple(K[y + dy, x + dx] == "S" for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
                    m = g[y, x]; k = K[y, x]
                    keys[0][(k, nb, y & 1, x & 1)][m] += 1; keys[1][(k, nb)][m] += 1
                    keys[2][(k, nb[0], nb[1])][m] += 1; keys[3][(k,)][m] += 1
        return keys
    def pick(self, k, nb, y, x):
        for level, key in enumerate(((k, nb, y & 1, x & 1), (k, nb), (k, nb[0], nb[1]), (k,))):
            if self.keys[level].get(key): return self.keys[level][key].most_common(1)[0][0]
        raise SystemExit(f"{self.name}: no metatile for {k}")
    def adapt(self):
        for (fs, fx, fy, w, h, dests) in STAMP.get(self.name, []):
            for ds, dx, dy in dests:            # (a block may run into the next screen: rightward rooms)
                for yy in range(h):
                    for xx in range(w):
                        ts, tx = ds + (dx + xx) // 16, (dx + xx) % 16
                        self.grids[ts][dy + yy, tx] = self.grids[fs][fy + yy, fx + xx]
                        self.cols[ts][dy + yy, tx] = self.cols[fs][fy + yy, fx + xx]
        if self.name in EGGS:
            for g, C in zip(self.grids, self.cols):
                C[np.vectorize(lambda m: self.st.attr(m) & 0xF0)(g) == EGGS[self.name]] = 0x00
        rng = lambda v: v if isinstance(v, range) else (v,)
        self.keep = [np.zeros((16, 16), bool) for _ in self.grids]
        for table in (CARVE, RECOLL):
            for s, xs, ys, v in table.get(self.name, []):
                for y in rng(ys):
                    for x in rng(xs):
                        self.cols[s][y, x] = v
                        self.keep[s][y, x] = table is RECOLL
        for s, x, ys in SEAL.get(self.name, []):
            for y in ys: self.cols[s][y, x] = 0x10
        # shutters -> MM4 doors: sideways room boundaries that no row passes
        shut = collections.Counter()
        for r in range(1, len(self.rooms)):
            f, s0, _ = self.rooms[r]
            if f & 0xC0: continue                       # entered vertically
            A, Bc = self.cols[s0 - 1], self.cols[s0]
            # shutter rows: both edge columns solid, open on both inner sides; runs of 3+ cells
            # standing on floor (MM3's shutters may have open sky above them)
            sh = [y for y in range(1, 15) if A[y, 15] not in PASS and Bc[y, 0] not in PASS
                  and A[y, 14] in PASS and Bc[y, 1] in PASS]
            runs, cur = [], []
            for y in sh:
                if cur and y != cur[-1] + 1: runs.append(cur); cur = []
                cur.append(y)
            if cur: runs.append(cur)
            runs = [rn for rn in runs if len(rn) >= 3]
            floored = [rn for rn in runs if A[rn[-1] + 1, 14] not in PASS and Bc[rn[-1] + 1, 1] not in PASS]
            runs = floored or runs                   # (Gemini's arena is flooded: water under its door)
            if not runs:
                assert any(A[y, 15] in PASS and Bc[y, 0] in PASS for y in range(16)), (self.name, "closed boundary", s0)
                continue
            rows = runs[-1][-4:]
            while len(rows) < 4: rows = [rows[0] - 1] + rows     # MM4's doors are 4 cells tall
            for y in range(16):
                if y in rows:
                    for x in (0, 15):                    # MM3's shutter art (either side)
                        for g, C in ((self.grids[s0], Bc), (self.grids[s0 - 1], A)):
                            if mm4_col(self.st.attr(g[y, x])) == 0x10: shut[g[y, x]] += 1
                    A[y, 15] = 0x50
                    for x in (1, 2, 3):
                        if Bc[y, x] not in PASS: Bc[y, x] = 0x00
                    Bc[y, 0] = 0x10
                    if self.name == "shadow":
                        # The pan streams open brickwork. Shadow_Shutter closes it afterwards.
                        self.grids[s0][y, 0] = 0x33
            self.doors.append(dict(room=r, out=s0 - 1, inn=s0, rows=rows))
        self.shutter_mt = shut.most_common(1)[0][0] if shut else None
        # metatiles: native where the collision is unchanged, else by context
        for g, C, keep in zip(self.grids, self.cols, self.keep):
            K = np.vectorize(kind)(C)
            for y in range(16):
                for x in range(16):
                    if C[y, x] == 0x50 or keep[y, x]: continue
                    if mm4_col(self.st.attr(g[y, x])) == C[y, x]: continue
                    nb = tuple((K[y + dy, x + dx] if 0 <= y + dy < 16 and 0 <= x + dx < 16 else "S") == "S"
                               for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
                    g[y, x] = self.pick(K[y, x], nb, y, x)

def vanilla():
    return Path("build/vanilla.nes").read_bytes()[16:]

def build():
    out = []
    for name, n, slot, bank, chr_at in STAGES:
        s = Stage(name, n); s.adapt(); s.slot, s.bank, s.chr_at = slot, bank, chr_at
        out.append(s)
    return out

def emit(stages):
    import plains_build as PB
    V = vanilla()
    L = ["; generated by tools/doc_mm3_stages.py: MM3's Doc Needle and Doc Shadow stages (Gemini's and Spark's room now holds the data centre: tools/datacenter_stage.py)"]
    def db(raw):
        for i in range(0, len(raw), 16): L.append("  db " + ",".join(f"${v & 255:02X}" for v in raw[i:i + 16]))
    def at(addr, raw): L.append(f"org ${addr:04X}"); db(list(raw))
    info = {}
    for s in stages:
        st = s.st
        mts = [None] * 256
        cell = {}
        for g, C in zip(s.grids, s.cols):
            for y in range(16):
                for x in range(16):
                    m = int(g[y, x])
                    if C[y, x] == 0x50:
                        sm = s.shutter_mt if s.shutter_mt is not None else m
                        mts[0xFF] = tuple(st.mtiles(sm)) + (0x50 | (st.attr(sm) & 3),)
                        continue
                    e = tuple(st.mtiles(m)) + (int(C[y, x]) | (st.attr(m) & 3),)
                    if mts[m] is None or mts[m] == e: mts[m] = e; cell[(m, e)] = m
        # a metatile used with two collisions (an edited cell): give the variant a free id
        free = [i for i in range(255) if mts[i] is None]
        grids = []
        for g, C in zip(s.grids, s.cols):
            gg = np.zeros((16, 16), int)
            for y in range(16):
                for x in range(16):
                    m = int(g[y, x])
                    if C[y, x] == 0x50: gg[y, x] = 0xFF; continue
                    e = tuple(st.mtiles(m)) + (int(C[y, x]) | (st.attr(m) & 3),)
                    if mts[m] != e:
                        if (m, e) not in cell:
                            k = free.pop(0); mts[k] = e; cell[(m, e)] = k
                        gg[y, x] = cell[(m, e)]
                    else: gg[y, x] = m
            grids.append(gg)
        mts = [m or (0, 0, 0, 0, 0) for m in mts]
        blocks, bid, lays, lid, which = [], {}, [], {}, []
        for gg in grids:
            lay = []
            for br in range(8):
                for bc in range(8):
                    b4 = tuple(int(gg[br * 2 + k // 2, bc * 2 + k % 2]) for k in range(4))
                    if b4 not in bid: bid[b4] = len(blocks); blocks.append(b4)
                    lay.append(bid[b4])
            lay = tuple(lay)
            if lay not in lid: lid[lay] = len(lays); lays.append(lay)
            which.append(lid[lay])
        assert len(blocks) <= 256 and len(lays) <= 32 and s.nscreens <= 48 and len(s.rooms) <= 16, \
            (s.name, len(blocks), len(lays), s.nscreens, len(s.rooms))
        # palettes: MM3's sets used by these rooms, renumbered
        sets = []
        for r in range(len(s.rooms)):
            p = tuple(st.palette(r))
            if p not in sets: sets.append(p)
        assert len(sets) <= 4, (s.name, len(sets))
        L += ["", f"; {s.name}: MM4 stage {s.slot}", f"bank ${s.bank:02X}"]
        for q in range(5): at(0xA000 + q * 0x100, [m[q] for m in mts])
        at(0xA500, [v for b4 in blocks for v in b4] + [0] * (4 * (256 - len(blocks))))
        at(0xA900, [v for l in lays for v in l])
        # enemies: the final Doc Robot's trigger in Shadow's arena (map event $79: slot 23, type $71)
        arena_screen = sum(c for _, _, c in s.rooms[:s.arena])
        recs = [(arena_screen, 216, 0, 0x79)] if s.slot == 7 else []
        at(0xB100, b"".join(bytes([e[k] for e in recs] + [255] * (128 - len(recs))) for k in range(4)))
        at(0xB300, [sum(e[0] < sc for e in recs) for sc in range(48)])
        at(0xB500, which + [0] * (48 - len(which)))
        at(0xB530, [f | (c - 1) for f, _, c in s.rooms] + [0] * (16 - len(s.rooms)))
        at(0xB540, [255] * 16)
        at(0xB550, [sets.index(tuple(st.palette(r))) for r in range(len(s.rooms))] + [0] * (16 - len(s.rooms)))
        at(0xB560, [0x28 if (s.slot == 7 and r == s.arena) else 0 for r in range(16)])
        at(0xB590, [v for p in sets for v in list(p) + [0, 0, 0, 0]])
        # the BG CHR, verbatim (256 tiles)
        cb, off = s.chr_at
        o0, o1 = st.c0 * 0x400, st.c1 * 0x400
        chrb = st.chr[o0:o0 + 0x800] + st.chr[o1:o1 + 0x800]
        assert off + 0x1000 <= CHR_LIMIT[cb]
        L += [f"bank ${cb:02X}"]; at(0xA000 + off, chrb)
        info[s.name] = dict(slot=s.slot, bank=s.bank, rooms=[[f, s0, c] for f, s0, c in s.rooms], arena=s.arena,
                            doors=s.doors, checkpoints=[[st.rd(0xAAF8 + i), st.rd(0xAAF0 + i)] for i in (0, 1)],
                            chr=[cb, off], palettes=len(sets))
    # graphics: every bank-$28 entry that loaded these stages' vanilla BG now loads MM3's
    b28 = 0x28 * B
    L += ["", "bank $28"]
    for s in stages:
        p = V[b28 + 0x1800 + s.slot] | V[b28 + 0x1870 + s.slot] << 8
        e = V[b28 + (p & 0x1FFF) + 8:b28 + (p & 0x1FFF) + 12]
        # the stage set's entry and the pause-menu restores (same source, 8 or 16 pages)
        hits = [i for i in range(0x2000 - 4) if V[b28 + i] == e[0] and V[b28 + i + 2] == e[2] and V[b28 + i + 3] == 0
                and V[b28 + i + 1] in (8, 16)]
        assert hits, s.name
        cb, off = s.chr_at
        for i in hits:
            L += [f"org ${0xA000 + i:04X}", f"  db ${cb:02X}, ${V[b28 + i + 1]:02X}, ${0x80 + (off >> 8):02X}, $00"]
        info[s.name]["gfx_entries"] = [hex(0xA000 + i) for i in hits]
    # checkpoints (fixed bank $3E:$C8A7 + stage * 8: cp1 at +4, cp2 at +8; [screen, room, set, palette])
    L += ["", "bank $3E"]
    for s in stages:
        sets = []
        for r in range(len(s.rooms)):
            p = tuple(s.st.palette(r))
            if p not in sets: sets.append(p)
        row = []
        for i in (0, 1):
            scr, room = s.st.rd(0xAAF8 + i), s.st.rd(0xAAF0 + i)
            row += [scr, room, 0, sets.index(tuple(s.st.palette(room)))]
        L += [f"org ${0xC8A7 + s.slot * 8 + 4:04X}"]; db(row)
    # stage music: Running Sky everywhere in the chain
    for s in stages:
        L += [f"org ${0xC85B + s.slot:04X}", f"  db ${RUNNING_SKY:02X}"]
    # the arena's room set ($28, bank $29: only Skull's arena used it): Doc Robot's palettes and
    # tiles (bank $51, 80 tiles to sprite $A0+); its first load (16 tiles to $18xx) stays
    L += ["", "bank $29", "org $BB67"]
    db(DOC_PALS + [0x00, 0x10, 0x88, 0x18] + DOC_SPRITES + [0xFF])
    OUT.write_text("\n".join(L) + "\n")
    D = ["; generated by tools/doc_mm3_stages.py"]
    for s in stages:
        D.append(f"define DOC_{s.name.upper()}_ARENA {s.arena}")
    D.append("define DOC_CHAIN_STAGES " + ",".join(str(s.slot) for s in stages))
    D.append("define DOC_CHAIN_ARENAS " + ",".join(str(s.arena) for s in stages))
    DEFS.write_text("\n".join(D) + "\n")
    JSON.write_text(json.dumps(info, default=int, indent=1) + "\n")
    for s in stages:
        print(f"  {s.name}: MM4 stage {s.slot}, {s.nscreens} screens, {len(s.rooms)} rooms, doors {[(d['out'], d['rows']) for d in s.doors]}")

def preview(stages, d):
    from PIL import Image
    import plains2chr as P
    Path(d).mkdir(parents=True, exist_ok=True)
    for s in stages:
        st = s.st
        pos = st.layout()
        X0 = min(p[0] for p in pos.values() if True); Y0 = min(p[1] for p in pos.values())
        W = (max(p[0] for k, p in pos.items() if k < s.nscreens) - X0 + 1) * 256
        H = (max(p[1] for k, p in pos.items() if k < s.nscreens) - Y0 + 1) * 256
        img = Image.new("RGB", (W, H), (40, 0, 40))
        for sc in range(s.nscreens):
            pal = st.palette(s.room_of[sc])
            im = np.zeros((256, 256, 3), np.uint8)
            for y in range(16):
                for x in range(16):
                    m = s.shutter_mt if s.cols[sc][y, x] == 0x50 and s.shutter_mt is not None else s.grids[sc][y, x]
                    p = st.attr(m) & 3
                    cols = np.array([P.NES[pal[0]]] + [P.NES[pal[p * 4 + k]] for k in (1, 2, 3)], np.uint8)
                    im[y * 16:y * 16 + 16, x * 16:x * 16 + 16] = cols[st.pix(m)]
            img.paste(Image.fromarray(im), ((pos[sc][0] - X0) * 256, (pos[sc][1] - Y0) * 256))
        img.save(f"{d}/{s.name}.png")

if __name__ == "__main__":
    if not M.available():
        print("Doc Robot stages: MM3 ROM absent; keeping committed", OUT); sys.exit(0)
    stages = build()
    if len(sys.argv) >= 3 and sys.argv[1] == "preview": preview(stages, sys.argv[2])
    else: emit(stages)
