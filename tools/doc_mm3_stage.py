"""Doc Robot's stage (stage 7, Skull Man's slot): Mega Man 3's four Doc Robot stages in one,
joined at shutter doors (user, 2026-11-08: "how about having it so it's all the doc robot stages
in one, seamlessly connecting one another"; chose excerpts of MM3's own layouts joined at
shutters, order Needle -> Gemini -> Spark -> Shadow, "the connection points between stages need
to make sense"). Replaces the medley of MM4 stage excerpts (tools/docrobot_stage.py).

Source: build/mm3/mm3.nes (tools/mm3_rom.sh; tools/mm3stage.py reads it). Every screen is MM3's
own (metatiles, CHR, palettes, collision); MM4 holds 40 screens / 10 rooms in this engine, so
each stage contributes the stretch that ends at its own boss shutter:
  Needle  MM3 screens 21-28 (its ground run to its shutter)                    room 0
  Gemini  15-26 (the cavern run; up to the corridor that ends at a wall)       rooms 1-2
  Spark   17-23 (the run to its shutter)                                       room 3
  Shadow  17-23 and its boss corridor 24                                       rooms 4-5
  Doc Robot's arena: Skull Man's arena geometry (MM4, the boss AI's) in Shadow's tiles  room 6
Checkpoints: Gemini's start and the boss corridor (DOC_CP* defines, hack/gen/docrobot_stage_defs.asm).
Joins: each stage ends in a shutter door (MM4's own boss shutter: metatile $FF, collision $50,
its tiles 1-4 of every section's CHR) in its last column, at the corridor's height (Gemini's corridor ends at a wall: the
door is cut into it at floor level). MM4's door carries Quote 64 px past the far side's door
frame (Skull's own doors open onto a solid column), so the next stage keeps a solid frame at
column 0 and its columns 1-3 are opened at the door's rows. Cells changed this way are drawn
with that stage's own metatiles: the one its MM3 stage uses most often for the same collision
class, solid neighbours and wall-pattern parity.
MM3's mid-stage Doc Robot boss rooms keep their art but their shutters are opened (no boss).
Quote has no slide: MM3's one-cell-tall passages on the route get one more row (CARVE); MM3
exits that would now lead off the map are sealed (SEAL).
Engine (hack/docrobot.asm, unchanged rules): room r's data is bank $73 + r (collision), screen
s renders from bank $73 + s / 4; each bank therefore holds every section its room and its
4-screen block touch. Each section's BG tiles and palettes load as a scene
(Doc_LoadScene, bank $7D) at the stage start and when a door is passed; the pan is black.
Output: hack/gen/docrobot_stage.asm (same labels as before), build/docrobot/stage.json.
    python3 -I tools/doc_mm3_stage.py [preview out.png]
Without build/mm3/mm3.nes the committed output is kept.
"""
import collections, json, os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import mm3stage as M

OUT = Path("hack/gen/docrobot_stage.asm")
JSON = Path("hack/gen/docrobot_stage.json")       # doors/rooms/CHR for tools/test_docrobot.py
B = 8192
# (section, MM3 screens, MM4 room flags): $20 continue right, $80/$A0 enter up (then up/right),
# $30 single-screen boss rooms (corridor, arena); low nibble = screens - 1 (added below)
# (Needle's screens 17-20, floating platforms over pits and the climb out of them, were cut:
# Mesen, the stage started on a ledge over a pit)
# $10 locks the camera on the room's first screen (vanilla gives it only to the single-screen boss
# corridor and arena; Mesen: a 7-screen $30 room never scrolled), so stage joins are $20 rooms;
# MM4's door works on the door metatile either way
# A screen the route leaves vertically is a room of its own (one screen, MM3's own room there):
# MM4 takes a vertical room change only with the camera on the room's last screen, and a longer
# room lets the camera follow Quote back left (Mesen: Gemini 23's ladder wrapped Quote around the
# screen instead of moving up)
ROOMS = [("needle", list(range(21, 29)), 0x20),
         ("gemini", list(range(15, 23)), 0x20), ("gemini", [23], 0x20), ("gemini", [24, 25, 26], 0xA0),
         ("spark", list(range(17, 24)), 0x20),
         ("shadow", list(range(17, 24)), 0x20), ("shadow", [24], 0x30),
         ("arena", [None], 0x30)]
# rooms entered through a door: a new stage, or a $30 boss room (the corridor, the arena)
DOOR_ROOMS = tuple(r for r in range(1, len(ROOMS)) if ROOMS[r][0] != ROOMS[r - 1][0] or ROOMS[r][2] & 0x10)
CHECKPOINTS = (1, next(r for r in range(len(ROOMS)) if ROOMS[r][0] == "shadow" and ROOMS[r][2] & 0x10))
CORRIDOR = {"needle": 29, "gemini": 29, "spark": 24, "shadow": 24}   # MM3 boss corridors (shutters)
ARENA_SKIN = "shadow"
SEAL = {("gemini", 26): {13: range(12, 16)}}
# MM3 passages one cell tall that Mega Man slides through (Quote has no slide): one row more,
# so the route stays open; and a step where MM3's route needs more than a jump. (x, y, MM4 collision)
CARVE = {("gemini", 22): [(14, 10, 0x60), (15, 10, 0x60)],      # the underwater tunnel to 23
         ("gemini", 23): [(0, 10, 0x60), (1, 10, 0x60)],
         ("spark", 20): [(10, 6, 0x00), (11, 6, 0x00)],           # the gap in the corridor
         ("gemini", 18): [(4, 8, 0x00)]}                          # a step into the 4-cell block
                                                                   # after the boss room (Rush height)
# Scene CHR: (bank, $A000-window offset) for each section's background tiles
CHR_AT = {"needle": (0x4D, 0x0600), "gemini": (0x5A, 0x0200), "spark": (0x4C, 0x0100), "shadow": (0x57, 0x0300)}
CHR_LIMIT = {0x4D: 0x2000, 0x5A: 0x1800, 0x4C: 0x1800, 0x57: 0x1400}
QUOTE_SPRITES = [0x00, 0xA0, 0x80, 0x10, 0x04, 0x10, 0x93, 0x19]   # Quote, weapons (vanilla scenes)
DOC_SPRITES = [0x51, 80, 0x80, 0x1A]                            # Doc Robot tiles $A0-$EF
DOC_PALS = [15, 15, 0x27, 0x15, 15, 15, 0x30, 0x37]             # Doc Robot body / face
SPR_PALS = [15, 15, 0x27, 0x15, 15, 15, 0x30, 0x37]

def mm4_col(a):
    """MM3 collision nibble -> MM4 collision"""
    c = a & 0xF0
    # $50 spikes; $80 water (Gemini's pools); $60 Gemini's ceiling crystals: drawn, passable
    return {0x00: 0x00, 0x10: 0x10, 0x20: 0x20, 0x40: 0x40, 0x50: 0x30, 0x60: 0x00, 0x80: 0x60}.get(c, 0x10)

def kind(c): return "S" if c in (0x10, 0x50) else "L" if c == 0x20 else "T" if c == 0x40 else "X" if c == 0x30 else "A"

class Section:
    def __init__(self, name):
        self.name = name
        self.st = M.Stage(M.DOC_STAGES[name])
        self.keys = self.learn()
    def learn(self):
        st = self.st; keys = [collections.defaultdict(collections.Counter) for _ in range(4)]
        n = sum(c for _, _, c in st.rooms())
        for s in range(n):
            g = st.grid(s)
            K = np.vectorize(lambda m: kind(mm4_col(st.attr(m))))(g)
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

def skull_arena():
    """Skull Man's arena (screen 26 of bank $27, vanilla) as MM4 collision"""
    import grasstown_reskin as G
    bk = G.bank(G.vanilla(), 0x27); rd = lambda a: bk[a & 0x1FFF]
    sid = rd(0xB500 + 26); a = np.zeros((16, 16), int)
    for i in range(64):
        blk = rd(0xA900 + sid * 64 + i)
        for k in range(4):
            a[(i >> 3) * 2 + (k >> 1), (i & 7) * 2 + (k & 1)] = rd(0xA400 + rd(0xA500 + blk * 4 + k)) & 0xF0
    return a

OPENED = []                   # (screen, rows) of opened mid-stage shutters, for the report

def build():
    secs = {n: Section(n) for n in ("needle", "gemini", "spark", "shadow")}
    # global screens: (section, MM3 screen or None, MM3 metatile grid, MM4 collision grid)
    screens, room_of = [], []
    for r, (sec, scr, _) in enumerate(ROOMS):
        for s in scr:
            if s is None:
                col = skull_arena(); mt = np.full((16, 16), -1, int)
                screens.append(dict(sec=ARENA_SKIN, mm3=None, mt=mt, col=col))
            else:
                st = secs[sec].st; g = st.grid(s)
                col = np.vectorize(lambda m: mm4_col(st.attr(m)))(g)
                screens.append(dict(sec=sec, mm3=s, mt=g.copy(), col=col))
            room_of.append(r)
    assert len(screens) <= 40 and len(ROOMS) <= 10, (len(screens), len(ROOMS))
    # joins: the last screen of a room before a door-entered room
    doors = []
    for r in range(1, len(ROOMS)):
        if r not in DOOR_ROOMS: continue
        last = max(i for i, rr in enumerate(room_of) if rr == r - 1); first = last + 1
        A, Bs = screens[last], screens[first]
        c14 = A["col"][:, 14]
        open_rows = [y for y in range(1, 15) if c14[y] in (0x00, 0x20, 0x40)]
        # the lowest open run with solid ground under it, at most 4 rows (MM4's door height)
        runs, cur = [], []
        for y in open_rows:
            if cur and y != cur[-1] + 1: runs.append(cur); cur = []
            cur.append(y)
        if cur: runs.append(cur)
        floored = [rn for rn in runs if rn[-1] + 1 < 16 and A["col"][rn[-1] + 1, 14] == 0x10]
        run = (floored or runs)[-1][-4:] if (floored or runs) else None
        if run is None or len(run) < 2:
            # a corridor ending at a wall (Gemini): the door goes in at the floor of the
            # corridor that reaches the right edge (column 13)
            c13 = A["col"][:, 13]
            ys = [y for y in range(1, 15) if c13[y] == 0 and c13[y + 1] in (0x10, 0x40)]
            assert ys, f"no corridor at the end of room {r - 1}"
            run = list(range(ys[-1] - 3, ys[-1] + 1))
        while len(run) < 4: run = [run[0] - 1] + run          # MM4's doors are 4 cells tall
        doors.append(dict(room=r, out=last, inn=first, rows=run))
        for y in range(16):                     # outgoing: shutter at the door rows, wall elsewhere
            A["col"][y, 15] = 0x50 if y in run else (A["col"][y, 15] if A["col"][y, 15] == 0x10 else 0x10)
            if y in run:
                for x in (13, 14):
                    if A["col"][y, x] == 0x10: A["col"][y, x] = 0x00
        for y in run:                           # incoming: frame at column 0, open columns 1-3
            Bs["col"][y, 0] = 0x10
            for x in (1, 2, 3):
                if Bs["col"][y, x] not in (0x00, 0x20, 0x40): Bs["col"][y, x] = 0x00
    # MM3's mid-stage Doc Robot rooms are closed by shutters (solid cells MM3's engine opens when
    # the fight starts): wherever two screens of one horizontal room don't connect, the rows open
    # on both inner sides are such a shutter and are opened (these rooms have no boss here)
    passable = (0x00, 0x20, 0x40, 0x60)
    for i in range(len(screens) - 1):
        if room_of[i] != room_of[i + 1] or ROOMS[room_of[i]][1][0] is None: continue
        A, Bs = screens[i]["col"], screens[i + 1]["col"]
        if any(A[y, 15] in passable and Bs[y, 0] in passable for y in range(16)): continue
        rows = [y for y in range(1, 15) if A[y, 14] in passable and Bs[y, 1] in passable]
        assert rows, f"screens {i}|{i + 1} do not connect"
        for y in rows: A[y, 15] = Bs[y, 0] = 0x00
        OPENED.append((i, rows))
    # MM3 exits that now lead nowhere: Gemini's ladder down out of its last screen (to its
    # flooded corridor) becomes floor
    for sc in screens:
        for x, ys in SEAL.get((sc["sec"], sc["mm3"]), {}).items():
            for y in ys: sc["col"][y, x] = 0x10
        for x, y, v in CARVE.get((sc["sec"], sc["mm3"]), []):
            sc["col"][y, x] = v
    # metatiles: native where the collision is unchanged, else picked by context
    for sc in screens:
        sec = secs[sc["sec"]]; st = sec.st
        C = sc["col"]
        K = np.vectorize(kind)(C)
        for y in range(16):
            for x in range(16):
                if C[y, x] == 0x50: continue
                m = sc["mt"][y, x]
                if m >= 0 and mm4_col(st.attr(m)) == C[y, x]: continue
                nb = tuple((K[y + dy, x + dx] if 0 <= y + dy < 16 and 0 <= x + dx < 16 else "S") == "S"
                           for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
                sc["mt"][y, x] = sec.pick(K[y, x], nb, y, x)
    return secs, screens, room_of, doors

def mm4_door():
    """MM4's boss shutter (Skull Man's stage metatile $FF, BG CHR bank $17) -> 4 tile pixel blobs"""
    import grasstown_reskin as G
    rom = G.vanilla(); bk = G.bank(rom, 0x27); chrb = G.bank(rom, 0x17)
    out = []
    for q in range(4):
        t = bk[q * 0x100 + 0xFF]
        src = chrb[t * 16:t * 16 + 16]
        out.append(np.array([[((src[y] >> (7 - x)) & 1) | (((src[y + 8] >> (7 - x)) & 1) << 1) for x in range(8)]
                             for y in range(8)], np.uint8).tobytes())
    return out

def shutter(sec):
    """the MM3 metatile of this stage's boss shutter: its corridor's left column, middle row"""
    st = sec.st; g = st.grid(CORRIDOR[sec.name])
    for y in (10, 9, 11, 8):
        if mm4_col(st.attr(g[y, 0])) == 0x10: return g[y, 0]
    return g[10, 0]

def emit(secs, screens, room_of, doors):
    import plains_build as PB
    import grasstown_reskin as G
    vb = G.bank(G.vanilla(), 0x27)
    L = ["; generated by tools/doc_mm3_stage.py: MM3's four Doc Robot stages joined at shutters"]
    def db(raw):
        for i in range(0, len(raw), 16): L.append("  db " + ",".join(f"${v & 255:02X}" for v in raw[i:i + 16]))
    # per-section CHR (tile 0 blank: an opened door is cleared to tile 0) and metatile tiles
    # tiles 1-4 of every section: MM4's own boss shutter (Skull's door metatile $FF), so the door
    # metatile is the same in every bank (MM4's door code needs metatile $FF; a bank can hold two
    # sections' screens)
    door_px = mm4_door()
    sec_tiles = {}
    for name, sec in secs.items():
        pats, pid = [bytes(64)] + door_px, {bytes(64): 0}
        sec_tiles[name] = (pats, pid)
    def tile_id(name, t):
        sec = secs[name]; pats, pid = sec_tiles[name]
        px = sec.st.tile(t).tobytes()
        if px not in pid: pid[px] = len(pats); pats.append(px)
        return pid[px]
    # global room tables
    flags = [f | (len(scr) - 1) for _, scr, f in ROOMS] + [0] * (16 - len(ROOMS))
    report = []
    for b in range(10):
        bank = 0x73 + b
        d = bytearray(vb[:0x1800])
        want = set(i for i, rr in enumerate(room_of) if rr == b) | set(range(4 * b, 4 * b + 4))
        want = sorted(i for i in want if i < len(screens))
        mts, mid, blocks, bid, lays, lid, which = [None] * 256, {}, [], {}, [], {}, {}
        nxt = 0
        door_m = None
        for si in want:
            sc = screens[si]; name = sc["sec"]; st = secs[name].st
            grid = np.zeros((16, 16), int)
            for y in range(16):
                for x in range(16):
                    if sc["col"][y, x] == 0x50:
                        mts[0xFF] = (1, 2, 3, 4, 0x50); grid[y, x] = 0xFF; continue
                    m = sc["mt"][y, x]
                    e = tuple(tile_id(name, t) for t in st.mtiles(m)) + (int(sc["col"][y, x]) | (st.attr(m) & 3),)
                    e = (name,) + e
                    if e not in mid:
                        while mts[nxt] is not None: nxt += 1
                        mid[e] = nxt; mts[nxt] = e[1:]
                    grid[y, x] = mid[e]
            lay = []
            for br in range(8):
                for bc in range(8):
                    b4 = tuple(int(grid[br * 2 + k // 2, bc * 2 + k % 2]) for k in range(4))
                    if b4 not in bid: bid[b4] = len(blocks); blocks.append(b4)
                    lay.append(bid[b4])
            lay = tuple(lay)
            if lay not in lid: lid[lay] = len(lays); lays.append(lay)
            which[si] = lid[lay]
        assert nxt < 0xFF and len(blocks) <= 256 and len(lays) <= 48, (bank, nxt, len(blocks), len(lays))
        mts = [m or (0, 0, 0, 0, 0) for m in mts]
        for q in range(5): d[q * 0x100:(q + 1) * 0x100] = bytes(m[q] for m in mts)
        d[0x500:0x900] = bytes(v for b4 in blocks for v in b4) + bytes(4 * (256 - len(blocks)))
        for i, l in enumerate(lays): d[0x900 + i * 64:0x940 + i * 64] = bytes(l)
        # enemies: only the boss trigger in the arena (native map event $79: slot 23, type $71)
        recs = [(len(screens) - 1, 216, 0, 0x79)]
        for k in range(4): d[0x1100 + k * 128:0x1180 + k * 128] = bytes([e[k] for e in recs] + [255] * (128 - len(recs)))
        d[0x1300:0x1330] = bytes(sum(e[0] < sc for e in recs) for sc in range(48))
        d[0x1500:0x1530] = bytes(which.get(i, 0) for i in range(48))
        d[0x1530:0x1540] = bytes(flags)
        d[0x1540:0x1550] = bytes([255] * 16)
        d[0x1550:0x1560] = bytes([1] * 16)
        d[0x1560:0x1570] = bytes(16)
        # this room's section palette as sets 0 and 1 (no palette cycling)
        rname = ROOMS[b][0] if b < len(ROOMS) else "shadow"
        rsec = secs[ARENA_SKIN if rname == "arena" else rname]
        pal = rsec.st.palette(room_mm3(rsec, ROOMS[b][1] if b < len(ROOMS) else [None]))
        d[0x1590:0x15B8] = (bytes(pal) + bytes(4)) * 2
        L += [f"bank ${bank:02X}", "org $A000"]; db(list(d))
        report.append(dict(bank=hex(bank), screens=want, metatiles=nxt, blocks=len(blocks), layouts=len(lays)))
    # scene descriptors (Doc_LoadScene): palettes 2/3, BG tiles, Quote's sprite pages, Doc Robot's
    descs = []
    for r in range(10):
        name = ROOMS[r][0] if r < len(ROOMS) else "shadow"
        sec = ARENA_SKIN if name == "arena" else name
        cb, off = CHR_AT[sec]
        n = len(sec_tiles[sec][0])
        cmd = [cb, 0, 0x80 + (off >> 8), 0x00] + QUOTE_SPRITES        # all 256 tiles (padded blank)
        if name == "arena": cmd += DOC_SPRITES
        descs.append(bytes((DOC_PALS if name == "arena" else SPR_PALS) + cmd + [255]))
    L += ["bank $7D", "org $8600"]
    for i, dd in enumerate(descs): L.append(f"Doc_Scene{i}:"); db(list(dd))
    L += ["org $8580", "Doc_SceneLo:", "  db " + ",".join(f"Doc_Scene{i}" for i in range(10)),
          "Doc_SceneHi:", "  db " + ",".join(f"Doc_Scene{i}>>8" for i in range(10))]
    # the CHR
    for sec, (cb, off) in CHR_AT.items():
        pats = sec_tiles[sec][0]
        assert len(pats) <= 256, (sec, len(pats))
        assert off + 256 * 16 <= CHR_LIMIT[cb], (sec, hex(off + 256 * 16))
        L += [f"bank ${cb:02X}", f"org ${0xA000 + off:04X}"]
        db(list(PB.chr_bytes(pats)) + [0] * (16 * (256 - len(pats))))   # the whole table: no stale tiles
        report.append(dict(section=sec, tiles=len(pats), chr=f"${cb:02X}:${0xA000 + off:04X}"))
    L.append("define DOC_ROOM_SCENES " + ",".join(str(1 + ["needle", "gemini", "spark", "shadow", "arena"].index(ROOMS[r][0] if r < len(ROOMS) else "arena")) for r in range(10)))
    OUT.write_text("\n".join(L) + "\n")
    first = lambda r: min(i for i, rr in enumerate(room_of) if rr == r)
    Path("hack/gen/docrobot_stage_defs.asm").write_text("\n".join([
        "; generated by tools/doc_mm3_stage.py: Doc Robot stage checkpoints (screen, room)",
        f"define DOC_CP1_SCREEN {first(CHECKPOINTS[0])}", f"define DOC_CP1_ROOM {CHECKPOINTS[0]}",
        f"define DOC_CP2_SCREEN {first(CHECKPOINTS[1])}", f"define DOC_CP2_ROOM {CHECKPOINTS[1]}"]) + "\n")
    JSON.write_text(json.dumps(dict(doors=doors, rooms=[[n, s] for n, s, _ in ROOMS], screens=len(screens),
                                    flags=[f | (len(scr) - 1) for _, scr, f in ROOMS], opened=OPENED,
                                    chr={k: [v[0], v[1], len(sec_tiles[k][0])] for k, v in CHR_AT.items()}), default=int) + "\n")
    Path("build/docrobot").mkdir(parents=True, exist_ok=True)
    Path("build/docrobot/stage.json").write_text(json.dumps(dict(banks=report, doors=doors, rooms=[(n, s) for n, s, _ in ROOMS]), indent=1, default=str))
    for x in report: print("  ", x)
    print("Doc Robot stage (MM3 Doc Robot stages):", len(screens), "screens,", len(ROOMS), "rooms,", len(doors), "doors")

def room_mm3(sec, scr):
    """the MM3 room (for its palette) of the first MM3 screen of a list"""
    s = next((x for x in scr if x is not None), CORRIDOR[sec.name])
    for r, (f, s0, n) in enumerate(sec.st.rooms()):
        if s0 <= s < s0 + n: return r
    return 0

def preview(path):
    from PIL import Image
    import plains2chr as P
    secs, screens, room_of, doors = build()
    W = 16 * 256; H = ((len(screens) + 15) // 16) * 256
    img = Image.new("RGB", (W, H), (40, 0, 40))
    for i, sc in enumerate(screens):
        sec = secs[sc["sec"]]; st = sec.st
        pal = st.palette(room_mm3(sec, [sc["mm3"]]))
        im = np.zeros((256, 256, 3), np.uint8)
        for y in range(16):
            for x in range(16):
                if sc["col"][y, x] == 0x50: m = shutter(sec)
                else: m = sc["mt"][y, x]
                p = st.attr(m) & 3
                cols = np.array([P.NES[pal[0]]] + [P.NES[pal[p * 4 + k]] for k in (1, 2, 3)], np.uint8)
                im[y * 16:y * 16 + 16, x * 16:x * 16 + 16] = cols[st.pix(m)]
        img.paste(Image.fromarray(im), ((i % 16) * 256, (i // 16) * 256))
    img.save(path)
    print("preview", path, "doors", [(d["out"], d["inn"], d["rows"]) for d in doors])

if __name__ == "__main__":
    if not M.available():
        print("Doc Robot stage: MM3 ROM absent; keeping committed", OUT); sys.exit(0)
    if len(sys.argv) >= 3 and sys.argv[1] == "preview":
        preview(sys.argv[2])
    else:
        emit(*build())
