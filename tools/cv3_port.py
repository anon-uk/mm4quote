"""Castlevania III's own enemy code for Mad Forest (stage 6), copied byte for byte (Claude,
2026-12-20; user: enemies "exactly like CV3"). Reads the CV3 disassembly listings (CV3_DIR) and
builds one 16 KB image for MM4 banks $7B ($8000) / $7C ($A000):

  * bank_96 (AI scripts, movement) stays at its own addresses;
  * the code the Forest needs from bank_94 (spawners), bank_88 (camera shift, off-screen
    removal), bank_8C (angle) and bank_FF (animation, slot helpers) is relocated into the parts
    of bank_96 the Forest never runs (closure walk below);
  * absolute RAM $0400-$07FF (CV3's object/spawner arrays) -> +$7500 ($7900-$7CFF);
  * calls to CV3 routines that cannot run on MM4 (sound, tile checks, score, CHR banks) go to
    a JMP table at SHIM_ORG, filled by hack/madforest_cv3.asm.

Zero page is swapped around each run by hack/madforest_cv3.asm (ZP list emitted here).
Output: hack/gen/cv3_ai.asm (+ defines). Without CV3_DIR the committed file is kept.

    python3 -I tools/cv3_port.py            build
    python3 -I tools/cv3_port.py report     closure / free space / external calls
"""
import collections, os, re, sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
CV3_DIR = Path(os.environ.get("CV3_DIR", "build/references/NES-Games-Disassembly/Castlevania 3"))
OUT = Path("hack/gen/cv3_ai.asm")

# ---------------------------------------------------------------------------------------------
# 6502 opcode table
T, LEN = {}, {"imp": 1, "acc": 1, "imm": 2, "zp": 2, "zpx": 2, "zpy": 2, "izx": 2, "izy": 2,
              "rel": 2, "abs": 3, "abx": 3, "aby": 3, "ind": 3}
def _a(m, codes):
    for mode, op in codes.items(): T[op] = (m, mode)
for m, b in [("ORA", 0), ("AND", 0x20), ("EOR", 0x40), ("ADC", 0x60), ("STA", 0x80), ("LDA", 0xA0),
             ("CMP", 0xC0), ("SBC", 0xE0)]:
    d = {"izx": b + 1, "zp": b + 5, "abs": b + 0xD, "izy": b + 0x11, "zpx": b + 0x15, "aby": b + 0x19,
         "abx": b + 0x1D}
    if m != "STA": d["imm"] = b + 9
    _a(m, d)
for m, b in [("ASL", 0), ("ROL", 0x20), ("LSR", 0x40), ("ROR", 0x60)]:
    _a(m, {"zp": b + 6, "acc": b + 0xA, "abs": b + 0xE, "zpx": b + 0x16, "abx": b + 0x1E})
_a("INC", {"zp": 0xE6, "abs": 0xEE, "zpx": 0xF6, "abx": 0xFE}); _a("DEC", {"zp": 0xC6, "abs": 0xCE, "zpx": 0xD6, "abx": 0xDE})
_a("LDX", {"imm": 0xA2, "zp": 0xA6, "abs": 0xAE, "zpy": 0xB6, "aby": 0xBE})
_a("LDY", {"imm": 0xA0, "zp": 0xA4, "abs": 0xAC, "zpx": 0xB4, "abx": 0xBC})
_a("STX", {"zp": 0x86, "abs": 0x8E, "zpy": 0x96}); _a("STY", {"zp": 0x84, "abs": 0x8C, "zpx": 0x94})
_a("CPX", {"imm": 0xE0, "zp": 0xE4, "abs": 0xEC}); _a("CPY", {"imm": 0xC0, "zp": 0xC4, "abs": 0xCC})
_a("BIT", {"zp": 0x24, "abs": 0x2C}); _a("JMP", {"abs": 0x4C, "ind": 0x6C}); _a("JSR", {"abs": 0x20})
for m, op in [("BPL", 0x10), ("BMI", 0x30), ("BVC", 0x50), ("BVS", 0x70), ("BCC", 0x90), ("BCS", 0xB0),
              ("BNE", 0xD0), ("BEQ", 0xF0)]: T[op] = (m, "rel")
for m, op in [("BRK", 0), ("RTI", 0x40), ("RTS", 0x60), ("PHP", 8), ("PLP", 0x28), ("PHA", 0x48),
              ("PLA", 0x68), ("DEY", 0x88), ("TAY", 0xA8), ("INY", 0xC8), ("INX", 0xE8), ("CLC", 0x18),
              ("SEC", 0x38), ("CLI", 0x58), ("SEI", 0x78), ("TYA", 0x98), ("CLV", 0xB8), ("CLD", 0xD8),
              ("SED", 0xF8), ("TXA", 0x8A), ("TXS", 0x9A), ("TAX", 0xAA), ("TSX", 0xBA), ("DEX", 0xCA),
              ("NOP", 0xEA)]: T[op] = (m, "imp")

# ---------------------------------------------------------------------------------------------
class Listing:
    """one bank file of the listing: bytes, instruction starts, data bytes, .word entries, labels"""
    LINE = re.compile(r"0x[0-9A-F]{6} [0-9A-F]{2}:([0-9A-F]{4}): ((?:[0-9A-F]{2} )+)\s+(\S+)(.*)")
    def __init__(self, fn):
        from cv3_enemy_ref import mem
        self.fn, self.M = fn, mem(fn)
        self.ins, self.data, self.words, self.labels, self.text = set(), set(), set(), {}, {}
        pend = []
        for l in open(CV3_DIR / fn):
            lab = re.match(r"^([A-Za-z_]\w*):", l)
            if lab: pend.append(lab.group(1)); continue
            x = self.LINE.search(l)
            if not x: continue
            a = int(x.group(1), 16); n = len(x.group(2).split()); op = x.group(3)
            for p in pend: self.labels.setdefault(a, p)
            pend = []
            self.text[a] = (op + x.group(4)).split(";")[0].strip()
            if op == ".byte":
                y = re.search(r"\.byte\s+([^;]+)", l)
                n = max(n, len(y.group(1).split(","))) if y else n
                self.data.update(range(a, a + n))
            elif op == ".word":
                self.data.update((a, a + 1)); self.words.add(a)
            elif op.startswith("."):
                self.data.update(range(a, a + n))
            else:
                self.ins.add(a)
        self.lab_sorted = sorted(self.labels)

    def w(self, a): return self.M[a] | self.M[a + 1] << 8

    def extent(self, a):
        """the labelled table containing a: (start, end) up to the next label or instruction"""
        import bisect
        i = bisect.bisect_right(self.lab_sorted, a) - 1
        s = self.lab_sorted[i] if i >= 0 else a
        e = a + 1
        while e < 0x10000 and e in self.M and e not in self.labels and e not in self.ins: e += 1
        return s, e

    def walk(self, entries, lo, hi, stop=()):
        seen, ext, dref = set(), collections.defaultdict(set), collections.defaultdict(set)
        stack = [(e, "entry") for e in entries]
        warn = []
        while stack:
            pc, why = stack.pop()
            while pc not in seen:
                if not (lo <= pc <= hi) or pc in stop: ext[pc].add(why); break
                if pc in self.data: warn.append((pc, why)); break
                seen.add(pc); op = self.M[pc]; m, mode = T[op]; n = LEN[mode]
                seen.update(range(pc + 1, pc + n))
                arg = self.M.get(pc + 1, 0) | ((self.M.get(pc + 2, 0) << 8) if n == 3 else 0)
                if mode in ("abs", "abx", "aby", "ind") and m not in ("JSR", "JMP") and arg >= 0x8000:
                    dref[arg].add(pc)
                if mode == "ind": dref[arg].add(pc)
                if m == "JSR":
                    if arg == 0xE86D:            # jump_to_pointers_after_JSR_A: a .word list follows
                        a = pc + 3
                        while a in self.words and lo <= self.w(a) <= hi:
                            seen.update((a, a + 1)); stack.append((self.w(a), why)); a += 2
                        ext[arg].add(why)
                        break
                    if not (lo <= arg <= hi) or arg in stop: ext[arg].add(why)
                    else: stack.append((arg, why))
                elif m == "JMP":
                    if mode == "ind": break
                    if not (lo <= arg <= hi) or arg in stop: ext[arg].add(why); break
                    pc = arg; continue
                elif mode == "rel":
                    off = self.M[pc + 1]; stack.append((pc + 2 + (off - 256 if off >= 128 else off), why))
                if m in ("RTS", "RTI", "BRK"): break
                pc += n
        return seen, ext, dref, warn

    def data_closure(self, drefs, lo, hi):
        """table extents for the data references, following .word pointers inside kept tables"""
        keep, todo, done = set(), list(drefs), set()
        while todo:
            a = todo.pop()
            if a in done or not (lo <= a <= hi): continue
            done.add(a)
            if a in self.ins: continue          # a reference into code (self-modifying? report)
            s, e = self.extent(a)
            for b in range(s, e):
                keep.add(b)
                if b in self.words:
                    v = self.w(b)
                    if lo <= v <= hi: todo.append(v); todo.append(v + 1)
        return keep

# ---------------------------------------------------------------------------------------------
# What the Forest runs
FOREST_SCRIPTS = [0x07, 0x08, 0x09, 0x0A, 0x63, 0x17, 0x0E, 0x12, 0x0C, 0x22, 0x04, 0x21, 0x1D,
                  0x57, 0x58, 0x59, 0x5A, 0x5B, 0x5C, 0x5D,
                  0x60,                     # Bone Pillar fireball (bank_94 $91E2)
                  0x18, 0x1A, 0x20, 0x23]   # deaths: bank_88 tbl_B6A1[obj - $40] (kill_enemy)
FOREST_SPAWNERS = [0x48, 0x18, 0x16, 0x17, 0x44, 0x19, 0x0B, 0x0E, 0x2D, 0x2E, 0x27, 0x13, 0x29, 0x42,
                   0x08]
# left out: $06 (CV3's Forest boss, R9; MM4's arena has Trevor), $09/$0A (R9's boss-room objects
# $13/$12, run by CV3's bank_92, not ported)
DROP_SPAWNERS = {0x06, 0x09, 0x0A}
# MM4 room -> CV3 (blk_id_lo, blk_id_fr); blk_id_hi = 2 (tools/madforest_stage.py ROOM_ORDER)
ROOM_ORDER = [(0, 0), (0, 1), (1, 0), (2, 0), (2, 1), (3, 2), (3, 1), (3, 0), (4, 1), (4, 0)]
# fixed-bank routines that only switch banks to call one routine: call it directly
REDIRECT = {0xE7EC: (96, 0x9FC9), 0xFF30: (0x8C, 0xBE8E), 0xE7C1: (88, 0xB68E)}   # E7C1 kill_enemy
# bank_94 spawner data tables: replaced by Forest-only tables built here (GEN)
GEN_REFS = {0x937F: ("tree", 0), 0x9380: ("tree", 1), 0xA03F: ("tpl", 0), 0xA040: ("tpl", 1),
            0xA13F: ("tpl", 0), 0xA140: ("tpl", 1), 0xA644: ("tpl", 0), 0xA645: ("tpl", 1),
            0xA744: ("tpl", 0), 0xA745: ("tpl", 1), 0x8325: ("tpl", 0)}

# bank_96 B53E (enemy killed): CV3's random heart/sub-weapon drops are left out (no CV3 items
# here): the walk stops at the drop and item-pickup code, and the drop branch is patched out
DROP_STOP = {0xB59C, 0xB593,
             0xB4B9, 0xB529}   # B4C4 for ids >= $68 / flag-2 objects: the bridge never damages them
PATCH96 = {0xB57F: 0xEA, 0xB580: 0xEA}   # BEQ enemy_drops_item -> NOP NOP

def script_ops(L, s):
    """a script's 4-byte ops: up to the next script, or the first byte that is not data"""
    starts = sorted(set(L.w(0xBEA1 + 2 * k) for k in range(0x80) if 0xBEA1 + 2 * k + 1 in L.M))
    p = L.w(0xBEA1 + 2 * s); nxt = min([x for x in starts if x > p] + [0xC000])
    a = p
    while a < nxt and all(b in L.data for b in range(a, a + 4)): a += 4
    return [L.M[b] for b in range(p, a, 4)], (p, a)

def closure(extra=()):
    B96, B94, B88, BFF, B8C = (Listing(f) for f in
                               ("bank_96.asm", "bank_94.asm", "bank_88.asm", "bank_FF.asm", "bank_8C.asm"))
    r = {}
    # bank_96: interpreter, movement, the scripts' opcode handlers
    ent, scripts, sdata = [0xBCF9, 0x8001, 0xB4C4], set(), set()   # + damage/death (bridge)
    todo = list(FOREST_SCRIPTS) + list(extra)
    while todo:
        s = todo.pop()
        if s in scripts: continue
        scripts.add(s)
        ops, (p, nxt) = script_ops(B96, s)
        sdata.update(range(p, nxt))
        for op in ops:
            ent.append(B96.w(0xBD4F + (0x100 if op & 0x80 else 0) + 2 * (op & 0x7F)))
    r[96] = (B96, B96.walk(ent, 0x8000, 0xBFFF, stop=DROP_STOP), sdata | set(range(0xBD4F, 0xBF4F)) | set(range(0xBEA1, 0xBFA1)))
    # bank_94: spawner columns, spawner handlers
    ent = [0x8047, 0x808A, 0x84EA]
    for s in FOREST_SPAWNERS:
        t = B94.w(0x8527 + 2 * s)
        for k in range(16):
            if t + 2 * k in B94.words and 0x8000 <= B94.w(t + 2 * k) < 0xC000: ent.append(B94.w(t + 2 * k))
            else: break
    r[94] = (B94, B94.walk(ent, 0x8000, 0xBFFF), set())
    r[88] = (B88, B88.walk([0xB906, 0xB730, 0xB857, 0xB68E], 0x8000, 0xBFFF), set())
    r[0x8C] = (B8C, B8C.walk([0xBE8E], 0x8000, 0xBFFF), set())
    ext, fdata = collections.defaultdict(set), set()
    for k, (L, (seen, e, d, wn), _) in r.items():
        for a, why in e.items():
            if a >= 0xC000: ext[a].update(f"{k:X}:{x}" for x in why)
        fdata.update(a for a in d if a >= 0xC000)
    stop = set(SHIMS) | set(REDIRECT)
    fent = [a for a in ext if a not in stop] + [0xFF0C]   # + the object loop's stun check
    seen, e, d, wn = BFF.walk(fent, 0xC000, 0xFFFF, stop=stop)
    for a in fdata: d[a].add(0)
    r[0xFF] = (BFF, (seen, e, d, wn), set())
    # kept code that gives an object a script by an immediate (projectiles, children): those
    # scripts run too; walk again until nothing new turns up
    new = set()
    for k, (L, (code, *_), _) in r.items():
        ins = sorted(a for a in code if a in L.ins)
        for i, a in enumerate(ins):
            if L.M.get(a) in (0x8D, 0x99, 0x9D) and L.w(a + 1) == 0x05EF:
                for b in reversed(ins[max(0, i - 4):i]):
                    if L.M[b] == 0xA9: new.add(L.M[b + 1]); break
                    if L.M[b] in (0xA5, 0xAD, 0xB1, 0xB5, 0xB9, 0xBD): break
    new.discard(0)
    if not new <= scripts:
        return closure(set(extra) | new)
    closure.scripts = scripts
    return r

# CV3 fixed-bank routines replaced by MM4-side code (hack/madforest_cv3.asm, JMP table SHIM_ORG)
SHIMS = {
    0xE25F: "CV3S_Sound",         # play_sound: A = CV3 sound id
    0xE2E6: "CV3S_Bank",          # prg_bankswitch (must not be reached)
    0xE611: "CV3S_Rts",
    0xE748: "CV3S_Rts",           # add_1_life
    0xE760: "CV3S_Rts",           # add_hearts
    0xE76C: "CV3S_Rts",
    0xE777: "CV3S_Rts",           # add_points
    0xE7AB: "CV3S_Rts",           # calculate_weapon_drop
    0xE7B6: "CV3S_Clc",           # stopwatch check (never: $AB = 0)
    0xE7CC: "CV3S_Rts",           # add_points_for_killing
    0xFF7A: "CV3S_Rts",           # bank_8A BBC1 (flag-2 objects' kill: not in the Forest)
    0xFFAA: "CV3S_Rts",           # bank_82 BD12 (item conversion: no CV3 items here)
    0xE7DC: "CV3S_Clc",           # killed by a sub-weapon? (no CV3 sub-weapons: never)
    0xE33C: "CV3S_Rts",           # write CHR banks $5120-$5125
    0xE730: "CV3S_Rts",           # sprite palette update (boss spawner only)
    0xFC16: "CV3S_Tile16",        # check_tile variants (CV3 level data -> MM4 collision)
    0xFC1E: "CV3S_Tile1E",
    0xFCDD: "CV3S_TileDD",
    0xFCED: "CV3S_TileED",
}

def report():
    r = closure()
    for k, (L, (seen, ext, dref, warn), extra) in r.items():
        keep = L.data_closure(dref, 0x8000 if k != 0xFF else 0xC000, 0xBFFF if k != 0xFF else 0xFFFF)
        print(f"bank_{k:02X}: code {len(seen)}  data {len(keep)}  ext {len(ext)}  warn {len(warn)}")
        for a in sorted(ext):
            if a >= 0xC000 or k == 0xFF: print(f"   ext {a:04X} {sorted(ext[a])[:3]} {'SHIM ' + SHIMS[a] if a in SHIMS else ''}")
        abs_odd = collections.Counter()
        for a in seen:
            if a in L.ins:
                m, mode = T[L.M[a]]
                if LEN[mode] == 3 and m not in ("JSR", "JMP"):
                    v = L.w(a + 1)
                    if v < 0x8000 and not (0x400 <= v < 0x800): abs_odd[f"{v:04X}"] += 1
        if abs_odd: print("   odd abs:", dict(abs_odd))
        if k == 96:
            used = seen | keep | extra
            free, s = [], None
            for a in range(0x8001, 0xC001):
                if a < 0xC000 and a not in used:
                    if s is None: s = a
                elif s is not None:
                    if a - s >= 32: free.append((s, a))
                    s = None
            print("   free:", sum(b - a for a, b in free), [(f"{a:04X}", b - a) for a, b in free if b - a >= 128])

if __name__ == "__main__":
    if not (CV3_DIR / "bank_96.asm").exists():
        print("cv3_port: no CV3_DIR, keeping", OUT); sys.exit(0)
    if sys.argv[1:2] == ["report"]: report()

# ---------------------------------------------------------------------------------------------
ASM_SIZE = 0x2C0          # hand-written runner + shims (hack/madforest_cv3.asm), in the $A000 half
ZP_MAX = 46               # zero-page bytes the unrolled swaps (CV3_ZPIn/Out) have room for
ZP_AT = {}

def runs(addrs):
    out, s, prev = [], None, None
    for a in sorted(addrs):
        if prev is None or a != prev + 1:
            if s is not None: out.append([s, prev + 1])
            s = a
        prev = a
    if s is not None: out.append([s, prev + 1])
    return out

def gen_spawn_data(B94):
    """Forest-only spawner tables: tree (blk_id_hi -> lo -> fr -> columns) and templates"""
    tpl_ids, rooms = {0: 0}, {}
    tpls = [[0, 0, 0, 0, 0]]
    for lo, fr in ROOM_ORDER:
        p = B94.w(B94.w(0x93B1 + 2 * lo) + 2 * fr)
        s, e = B94.extent(p)
        b = [B94.M[a] for a in range(s, e)]
        out = []
        for c in range(0, len(b), 2):
            t = b[c]
            if t == 0xFF: out.append(0xFF); break
            tp = B94.w(0xA03F + 2 * t) if t < 0x80 else B94.w(0xA13F + 2 * (t & 0x7F))
            tb = [B94.M[tp + i] for i in range(5)] if t else [0] * 5
            if tb[0] in DROP_SPAWNERS or tb[0] == 0: nt = 0
            else:
                if t not in tpl_ids: tpl_ids[t] = len(tpls); tpls.append(tb)
                nt = tpl_ids[t]
            out += [nt, 0]                      # candles left out (CV3 hearts/sub-weapons)
        rooms[(lo, fr)] = out
    return rooms, tpls

def build():
    r = closure()
    B96 = r[96][0]
    seen96, ext96, dref96, _ = r[96][1]
    keep = {k: L.data_closure({a: v for a, v in r[k][1][2].items() if not (k == 94 and a in GEN_REFS)},
                              0x8000 if k != 0xFF else 0xC000, 0xBFFF if k != 0xFF else 0xFFFF)
            for k, L in ((k, v[0]) for k, v in r.items())}
    used96 = seen96 | keep[96] | r[96][2]
    free = [f for f in runs(a for a in range(0x8001, 0xC000) if a not in used96) if f[1] - f[0] >= 6]
    img = bytearray(B96.M.get(0x8000 + i, 0) for i in range(0x4000))
    place = {}                                  # (bank, src) -> dst
    overwritten = set()

    def alloc(size, lo=0x8000, hi=0xC000):
        best = None
        for f in free:
            if f[1] - f[0] >= size and f[0] >= lo and f[1] <= hi and (best is None or f[1] - f[0] < best[1] - best[0]):
                best = f
        if best is None: raise SystemExit(f"cv3_port: no room for {size} bytes; holes " + " ".join(f"{a:04X}:{b-a}" for a, b in free if b - a >= 16))
        a = best[0]; best[0] += size
        overwritten.update(range(a, a + size))
        return a

    # the runner + shim table (bank $7C, $A000 half): the largest hole there, taken first
    shim_names = sorted(set(SHIMS.values()))
    big = max((f for f in free if f[0] >= 0xA000), key=lambda f: f[1] - f[0])
    asm_org = big[0]; shim_org = asm_org + ASM_SIZE
    big[0] += ASM_SIZE + 3 * len(shim_names)
    if big[0] > big[1]: raise SystemExit("cv3_port: no room for the runner")
    overwritten.update(range(asm_org, big[0]))
    shim_at = {n: shim_org + 3 * i for i, n in enumerate(shim_names)}

    # Forest spawner tables
    rooms, tpls = gen_spawn_data(r[94][0])
    blob, labels = [], {}
    def put(name, data):
        labels[name] = len(blob); blob.extend(data)
    for i, t in enumerate(tpls): put(f"t{i}", t)
    for key in ROOM_ORDER: put(f"c{key}", rooms[key])
    gen_size = 2 * len(tpls) + 6 + 10 + 2 * len(ROOM_ORDER) + len(blob)
    g0 = alloc(gen_size)
    # relocated pieces: code runs + kept data; runs joined by a branch stay together
    pieces = []
    for k in (94, 88, 0x8C, 0xFF):
        L, (seen, ext, dref, warn), _ = r[k]
        rs = []
        for a, b in runs(seen | keep[k]):        # data runs split at labels (tables move apart)
            cut = [a] + [x for x in range(a + 1, b) if x in L.labels and x not in seen and x - 1 not in seen] + [b]
            rs += [[cut[i], cut[i + 1]] for i in range(len(cut) - 1)]
        parent = list(range(len(rs)))
        def find(i):
            while parent[i] != i: i = parent[i]
            return i
        import bisect
        starts = [a for a, b in rs]
        def run_of(a):
            i = bisect.bisect_right(starts, a) - 1
            return i if i >= 0 and rs[i][0] <= a < rs[i][1] else None
        for a in seen:
            if a in L.ins and T[L.M[a]][1] == "rel":
                off = L.M[a + 1]; t = a + 2 + (off - 256 if off >= 128 else off)
                i, j = run_of(a), run_of(t)
                if j is None: raise SystemExit(f"cv3_port: bank {k:X} {a:04X} branches out of the copy")
                parent[find(i)] = find(j)
        groups = collections.defaultdict(list)
        for i in range(len(rs)): groups[find(i)].append(rs[i])
        for g in groups.values():
            pieces.append((k, min(a for a, b in g), max(b for a, b in g)))
    for k, s, e in sorted(pieces, key=lambda p: p[1] - p[2]):
        d = alloc(e - s)
        L = r[k][0]
        for i in range(e - s):
            place[(k, s + i)] = d + i
            img[d + i - 0x8000] = L.M.get(s + i, 0)

    tpl_tab = g0; tree = tpl_tab + 2 * len(tpls); lo_tab = tree + 6; fr_tab = lo_tab + 10
    data0 = fr_tab + 2 * len(ROOM_ORDER)
    gen = []
    for i in range(len(tpls)): gen += [(data0 + labels[f"t{i}"]) & 0xFF, (data0 + labels[f"t{i}"]) >> 8]
    gen += [lo_tab & 0xFF, lo_tab >> 8] * 3
    fr_of = {}
    for i, key in enumerate(ROOM_ORDER): fr_of[key] = fr_tab + 2 * i
    for lo in range(5):
        first = min((k for k in ROOM_ORDER if k[0] == lo), key=lambda k: k[1])
        a = fr_of[first] - 2 * first[1]        # fr indexes from the sub-level's room 0
        gen += [a & 0xFF, a >> 8]
    # the fr table must be laid out per sub-level in fr order: rebuild it that way
    order = sorted(ROOM_ORDER)
    fr_tab_bytes = []
    for i, key in enumerate(order): fr_of[key] = fr_tab + 2 * i
    gen = gen[:2 * len(tpls) + 6]
    for lo in range(5):
        a = fr_of[(lo, 0)]
        gen += [a & 0xFF, a >> 8]
    for key in order:
        a = data0 + labels[f"c{key}"]; gen += [a & 0xFF, a >> 8]
    gen += blob
    assert len(gen) == gen_size, (len(gen), gen_size)
    img[g0 - 0x8000:g0 - 0x8000 + gen_size] = bytes(gen)
    gen_at = {"tree": tree, "tpl": tpl_tab}

    def alloc_chain(items, size):               # code in pieces, each ending in a JMP to the next
        pieces = []
        while items:
            f = max(free, key=lambda f: f[1] - f[0])
            n = min(items, (f[1] - f[0] - 3) // size)
            if n <= 0: raise SystemExit("cv3_port: no room for the zero-page swaps")
            pieces.append((alloc(n * size + 3, f[0], f[1]), n)); items -= n
        return pieces
    ZP_AT['in'] = alloc_chain(ZP_MAX, 10)       # unrolled zero-page swaps (either half: both mapped)
    ZP_AT['out'] = alloc_chain(ZP_MAX, 10)

    # operand patching
    errs, zp = [], set()
    def resolve(k, v, where):
        if 0x0400 <= v < 0x0800: return v + 0x7500
        if v < 0x100: zp.add(v); return v
        if v >= 0xC000 or k == 0xFF and v >= 0x8000:
            if v in SHIMS: return shim_at[SHIMS[v]]
            if v in REDIRECT:
                kk, t = REDIRECT[v]
                return t if kk == 96 else place[(kk, t)]
            if (0xFF, v) in place: return place[(0xFF, v)]
            errs.append(f"{where}: ${v:04X} not copied"); return v
        if 0x8000 <= v < 0xC000:
            if k == 96:
                if v in overwritten: errs.append(f"{where}: ${v:04X} overwritten")
                return v
            if k == 94 and v in GEN_REFS:
                g, o = GEN_REFS[v]; return gen_at[g] + o
            if (k, v) in place: return place[(k, v)]
            errs.append(f"{where}: ${v:04X} not copied"); return v
        errs.append(f"{where}: ${v:04X} unexpected"); return v
    def patch_code(k, L, addrs, dst):
        for a in sorted(addrs):
            if a not in L.ins: continue
            m, mode = T[L.M[a]]; n = LEN[mode]
            if mode in ("zp", "zpx", "zpy", "izx", "izy"): zp.add(L.M[a + 1])
            if mode in ("izx", "izy"): zp.add((L.M[a + 1] + 1) & 0xFF)
            if n == 3:
                v = L.w(a + 1); nv = resolve(k, v, f"{k:X}:{a:04X} {L.text.get(a, '')}")
                o = dst(a) - 0x8000
                img[o + 1] = nv & 0xFF; img[o + 2] = nv >> 8
                if mode == "ind": zp.update((nv & 0xFF, (nv + 1) & 0xFF)) if nv < 0x100 else None
    patch_code(96, B96, seen96, lambda a: a)
    for a, v in PATCH96.items(): img[a - 0x8000] = v
    for k in (94, 88, 0x8C, 0xFF):
        L = r[k][0]
        patch_code(k, L, r[k][1][0], lambda a, k=k: place[(k, a)])
        for a in r[k][1][0] | keep[k]:
            if a in L.words and (k, a) in place:
                v = L.w(a); nv = v
                if (k, v) in place: nv = place[(k, v)]
                elif (k, v + 1) in place: nv = place[(k, v + 1)] - 1
                elif k == 0xFF and v >= 0xC000 or k != 0xFF and 0x8000 <= v < 0xC000:
                    errs.append(f"{k:X}:{a:04X} .word ${v:04X} not copied")
                o = place[(k, a)] - 0x8000
                img[o] = nv & 0xFF; img[o + 1] = nv >> 8
    for a in keep[96]:                           # bank_96's own pointer tables
        if a in B96.words and B96.w(a) in overwritten and not 0xBD4F <= a < 0xBFA1: errs.append(f"96:{a:04X} .word into overwritten")
    if errs:
        for e in sorted(set(errs)): print("  ", e)
        raise SystemExit(f"cv3_port: {len(set(errs))} unresolved references")
    left = sum(b - a for a, b in free)
    zp |= {0xF0, 0xF1, 0xF2, 0xF3}               # bank_94 $8047 clears $00F0-$00F3 (absolute,X)
    return img, asm_org, shim_org, shim_names, sorted(zp), left, place

# routines the runner (hack/madforest_cv3.asm) calls, by their CV3 address
ENTRIES = [(94, 0x8047), (94, 0x808A), (94, 0x84EA), (88, 0xB906), (88, 0xB730), (88, 0xB857),
           (0xFF, 0xEF75), (0xFF, 0xFF0C), (96, 0xBCF9), (96, 0x8001), (96, 0xB4C4)]
OUT_ROOMS = Path("hack/gen/cv3_rooms.asm")

def emit_rooms():
    """per MM4 room: CV3 blk_id_lo/fr, sprite CHR bytes $48/$49, CV3 collision bitmap (bank $41)"""
    import cv3_forest, cv3_enemy_ref
    f = cv3_forest.Forest()
    o = ["; Generated by tools/cv3_port.py: Mad Forest rooms for hack/madforest_cv3.asm. Do not edit.",
         "CB_RoomLo:", "  db " + ",".join(f"${lo:02X}" for lo, fr in ROOM_ORDER),
         "CB_RoomFr:", "  db " + ",".join(f"${fr:02X}" for lo, fr in ROOM_ORDER),
         "CB_Room48:", "  db " + ",".join(f"${cv3_enemy_ref.ROOMS[k][0]:02X}" for k in ROOM_ORDER),
         "CB_Room49:", "  db " + ",".join(f"${cv3_enemy_ref.ROOMS[k][1]:02X}" for k in ROOM_ORDER)]
    bpr, ptr, body = [], [], []
    for k in ROOM_ORDER:
        _, _, coll = f.room_tiles(k)
        rows, cols = coll.shape
        n = (cols + 7) // 8
        bpr.append(n); ptr.append(len(body))
        for y in range(rows):
            for b in range(n):
                v = 0
                for i in range(8):
                    x = b * 8 + i
                    if x < cols and coll[y, x]: v |= 0x80 >> i
                body.append(v)
        assert rows == 12 and set(coll.flatten().tolist()) <= {0, 6}, k
    o += ["CB_RoomBPR:   ; bitmap bytes a row (16 px cells, 8 a byte; CV3 type 6 = set)",
          "  db " + ",".join(str(n) for n in bpr),
          "CB_RoomBmpLo:", "  db " + ",".join(f"CB_Bmp+{p}" for p in ptr).replace("CB_Bmp+", "<CB_Bmp+") if False else "",
          ]
    o = o[:-2]
    o += ["CB_RoomBmp:"] + [f"  dw CB_Bmp+{p}" for p in ptr]
    o += ["CB_Bmp:"] + ["  db " + ",".join(f"${v:02X}" for v in body[i:i + 24]) for i in range(0, len(body), 24)]
    OUT_ROOMS.write_text("\n".join(o) + "\n")


OUT_BRIDGE = Path("hack/gen/cv3_bridge.asm")
# MM4 proxy object types (hack/madforest_enemies.asm), by CV3 damage class 1-6 (class = damage
# type >> 4; CV3 takes class * 4 of the player's 64 HP: bank_9C $8263 / $830C)
PROXY_TYPES = [0x37, 0x4E, 0x39, 0x3A, 0x3E, 0x5F]

def mm4_damage(cls):
    """CV3 damage class -> MM4 HP (28 for CV3's 64)"""
    return int(cls * 4 * 28 / 64 + 0.5)

def emit_bridge():
    """CV3 id -> MM4 hitbox byte of its proxy (bank_96 $B1FB/$B377 rules and sizes, Trevor's
    size $BB43/$BB4C as the player's); damage class -> proxy type"""
    B96 = Listing("bank_96.asm")
    rom = Path("build/vanilla.nes").read_bytes() if Path("build/vanilla.nes").exists() else None
    if rom is None: raise SystemExit("cv3_port: build/vanilla.nes needed (MM4 hitbox tables)")
    fixed = rom[-0x2000:]                                        # MM4 bank $3F ($E000)
    my, mx = fixed[0xF9B4 - 0xE000: 0xF9F4 - 0xE000], fixed[0xF9F4 - 0xE000: 0xFA34 - 0xE000]
    px, py = B96.M[0xBB43], B96.M[0xBB4C]
    tab = []
    for i in range(0x40, 0x90):
        if 0x68 <= i <= 0x70 or i >= 0x79 or i == 0x74:
            tab.append(0); continue                     # no contact check (or not a Forest object)
        dx, dy = B96.M[0xBBC8 + i] + px, B96.M[0xBC60 + i] + py
        idx = min(range(64), key=lambda k: (abs(mx[k] - dx) + abs(my[k] - dy), k))
        shoot = not (i == 0x47 or 0x71 <= i <= 0x8F) and i < 0x68
        tab.append(0x80 | (0x40 if shoot else 0) | idx)
    o = ["; Generated by tools/cv3_port.py: proxy hitboxes for hack/madforest_cv3.asm. Do not edit.",
         "; CB_HitTab: CV3 id $40-$8F -> MM4 $0408 (bit 7 hurts, bit 6 shootable, size index); 0 = none",
         "CB_HitTab:"]
    o += ["  db " + ",".join(f"${v:02X}" for v in tab[i:i + 16]) for i in range(0, len(tab), 16)]
    cls = [PROXY_TYPES[min(max(c, 1), 6) - 1] for c in range(16)]
    o += ["; CB_DmgType: CV3 damage class (damage type >> 4) -> proxy type", "CB_DmgType:",
          "  db " + ",".join(f"${v:02X}" for v in cls)]
    OUT_BRIDGE.write_text("\n".join(o) + "\n")
    d = ["; Generated by tools/cv3_port.py: proxy contact damage per CV3 damage class. Do not edit."]
    for n, t in enumerate(PROXY_TYPES):
        d.append(f"define CB_PROXY_DMG{n} {mm4_damage(n + 1)}   ; type ${t:02X}")
    OUT_BRIDGE.with_name("cv3_bridge_defs.asm").write_text("\n".join(d) + "\n")

def emit():
    img, asm_org, shim_org, shim_names, zp, left, place = build()
    o = ["; Generated by tools/cv3_port.py from the Castlevania III disassembly. Do not edit.",
         "; CV3 bank_96 + relocated bank_94/88/8C/FF parts for the Mad Forest enemies (banks $7B/$7C).",
         f"define CV3_ASM_ORG ${asm_org:04X}   ; {ASM_SIZE} bytes for hack/madforest_cv3.asm",
         f"define CV3_ASM_END ${asm_org + ASM_SIZE:04X}",
         "define CV3_ZP_COUNT " + str(len(zp)),
         f"; free bytes left: {left}"]
    for half, bank in ((0, 0x7B), (1, 0x7C)):
        o += [f"bank ${bank:02X}", f"org ${0x8000 + half * 0x2000:04X}"]
        for i in range(half * 0x2000, half * 0x2000 + 0x2000, 32):
            o.append("db " + ",".join(f"${b:02X}" for b in img[i:i + 32]))
    o += ["bank $7C", f"org ${shim_org:04X}"] + [f"  JMP {n}" for n in shim_names]
    o += ["", f"org ${asm_org:04X}", "CV3_ZP_List:"]
    o += ["  db " + ",".join(f"${z:02X}" for z in zp[i:i + 16]) for i in range(0, len(zp), 16)]
    # unrolled zero-page swaps (CPU time: 14 cycles a byte instead of 27 for the indexed loop)
    # MM4's bytes <-> $7D00+i (CB_ZPMM), CV3's <-> $7D30+i (CB_ZPCV)
    assert len(zp) <= ZP_MAX, len(zp)
    for name, what, mm_first in (("CV3_ZPIn", "MM4's zero page out, CV3's in", True),
                                 ("CV3_ZPOut", "CV3's zero page out, MM4's back", False)):
        todo = list(enumerate(zp))
        pieces = ZP_AT["in" if mm_first else "out"]
        for p_i, (addr, n) in enumerate(pieces):
            o += [f"bank ${0x7B if addr < 0xA000 else 0x7C:02X}", f"org ${addr:04X}"] + ([f"{name}:                       ; {what}"] if p_i == 0 else [f"{name}_{p_i}:"])
            for i, z in todo[:n]:
                a, b = (0x7D00 + i, 0x7D30 + i) if mm_first else (0x7D30 + i, 0x7D00 + i)
                o += [f"  LDA ${z:02X}", f"  STA ${a:04X}", f"  LDA ${b:04X}", f"  STA ${z:02X}"]
            todo = todo[n:]
            o.append(f"  JMP {name}_{p_i + 1}" if todo else "  RTS")
            if not todo: break
    for k, a in ENTRIES:
        o.append(f"define CV3_P_{a:04X} ${(a if k == 96 else place[(k, a)]):04X}")
    OUT.write_text("\n".join(o) + "\n")
    emit_rooms()
    emit_bridge()
    print(f"cv3_port: {OUT}, asm at ${asm_org:04X}, {len(zp)} zero-page bytes, {left} bytes free")
    return place

if __name__ == "__main__" and sys.argv[1:2] != ["report"] and (CV3_DIR / "bank_96.asm").exists():
    emit()
