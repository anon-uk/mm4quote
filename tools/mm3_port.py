"""Port Mega Man 3's own object code (the user's reference disassembly,
build/references/megaman3-disassembly, tools/mm3_rom.sh) for Doc Robot's stages: extract the
routines the four stages' objects need by label closure, starting at their main routines.
Plan and design: docs/MM3_PORT_PLAN.md.
    python3 -I tools/mm3_port.py report          (closure, sizes, engine variables used)
"""
import collections, os, re, sys
from pathlib import Path

SRC = Path("build/references/megaman3-disassembly")
FILES = ["bank00.asm", "bank12.asm", "bank1A_1B.asm", "bank1C_1D.asm", "bank1E_1F.asm"]
ENTRIES = ["main_" + n for n in (
    "bikky bolton_and_nutton bubukan cannon doc_robot_intro elecn electric_gabyoall giant_met "
    "giant_springer gyoraibo hammer_joe hari_harry hologran item_pickup jamacy junk_block "
    "mechakkero metall_dx needle_press nitron parasyu peterchy potton spinning_wheel "
    "surprise_box trap_platform unknown_0C unknown_14 walking_bomb yambow").split()]
# engine routines the adapter replaces (not extracted): MM4 does these for the proxies
# (MM3's player/weapon geometry checks are kept: Quote and his shots are mirrored into MM3's
# slots 0-? so behaviours that watch them stay MM3's)
REPLACED = {"select_PRG_banks", "submit_sound_ID", "submit_sound_ID_D9", "update_CHR_banks",
            "check_player_hit", "check_weapon_hit", "process_sprites", "process_sprites_j"}
RAM_IMAGE = 0x7900              # MM3's object arrays $0300-$05FF, relocated (battery RAM, free)
RAM_PAGE1 = 0x7C00              # MM3's $0100-$01FF data (MM4's stack lives there)
P_ORG, Q_ORG = 0x8000, 0xA000   # MM3's 1C + fixed-bank helpers / 1D + bank 12 code
TERM = re.compile(r"^\s*(RTS|RTI|JMP)\b")
LABEL = re.compile(r"^([A-Za-z_]\w*):")
LOCAL = re.compile(r"^(\.\w+):")

class Block:
    def __init__(self, name, file, bank, lines):
        self.name, self.file, self.bank, self.lines = name, file, bank, lines
    def code(self):
        """the block's reachable lines: after an RTS/RTI/JMP only a local label (a branch
        target) continues it; unlabeled bytes there are another routine's data or code reached
        by raw address (see raw_refs)"""
        out, dead = [], False
        for l in self.lines[1:]:
            c = l.split(";")[0].rstrip(); t = c.strip()
            if not t: continue
            if LOCAL.match(t): dead = False
            if dead: continue
            out.append(c)
            if TERM.match(t): dead = True
        self.ends = dead
        return out
    def falls_through(self):
        body = self.code()
        if self.ends: return False
        last = body[-1].strip() if body else ""
        return not last.startswith(("db ", "dw "))
    def size(self):
        n = 0
        for c in self.code():
            c = c.strip()
            if not c or LOCAL.match(c): continue
            if c.startswith("db "): n += len(c[3:].split(","))
            elif c.startswith("dw "): n += 2 * len(c[3:].split(","))
            else:
                op = c.split()[0]
                arg = c[len(op):].strip()
                if not arg or arg == "A": n += 1
                elif arg.startswith("#") or op[0] == "B" and op not in ("BIT",): n += 2
                elif re.match(r"^\(\$[0-9A-F]{2}\)", arg) or re.match(r"^\$[0-9A-F]{2}(,[XY])?$", arg, re.I): n += 2
                else: n += 3
        return n

def parse():
    blocks, order = {}, []
    for f in FILES:
        bank, cur = None, None
        for l in (SRC / f).read_text().splitlines():
            m = re.match(r"^bank \$([0-9A-F]+)", l)
            if m: bank = int(m.group(1), 16)
            m = LABEL.match(l)
            if m:
                cur = Block(m.group(1), f, bank, [l]); blocks[cur.name] = cur; order.append(cur.name)
            elif cur is not None:
                if l.startswith(("bank ", "org ")): cur = None
                else: cur.lines.append(l)
    return blocks, order

def refs(block, blocks):
    out = set()
    for c in block.code():
        for w in re.findall(r"[A-Za-z_]\w*(?:\.\w+)?", c):
            base = w.split(".")[0]
            if base in blocks and base != block.name: out.add(base)
    return out

def closure(blocks, order):
    want, todo = [], list(ENTRIES)
    seen = set()
    while todo:
        n = todo.pop()
        if n in seen or n in REPLACED: continue
        seen.add(n); want.append(n)
        b = blocks[n]
        todo += sorted(refs(b, blocks))
        if b.falls_through():
            i = order.index(n)
            if i + 1 < len(order): todo.append(order[i + 1])
    return [n for n in order if n in seen]

def report():
    blocks, order = parse()
    names = closure(blocks, order)
    by = collections.Counter(); size = collections.Counter()
    zp = collections.Counter(); absr = collections.Counter()
    for n in names:
        b = blocks[n]; key = (b.file, b.bank)
        by[key] += 1; size[key] += b.size()
        for c in b.code():
            c = c.strip()
            if not c or c.startswith(("db ", "dw ")): continue
            for a in re.findall(r"(?<![#\w])\$([0-9A-F]{2})(?![0-9A-F])", c): zp[int(a, 16)] += 1
            for a in re.findall(r"(?<!#)\$([0-9A-F]{4})", c): absr[int(a, 16) >> 8] += 1
    raw = collections.Counter()
    for n in names:
        for c in blocks[n].code():
            if c.strip().startswith(("db ", "dw ")): continue
            for a in re.findall(r"(?<!#)\$([89A-F][0-9A-F]{3})", c): raw[(blocks[n].bank, a)] += 1
    print("raw ROM refs:", " ".join(f"{b:02X}:{a}" for b, a in sorted(raw)))
    for k in sorted(by): print(f"{k[0]:16} bank ${k[1]:02X}: {by[k]:4} blocks, ~{size[k]:5} bytes")
    print("total ~", sum(size.values()), "bytes in", len(names), "blocks")
    print("replaced, referenced:", sorted({r for n in names for r in refs(blocks[n], blocks) if r in REPLACED}))
    print("zero page used:", " ".join(f"{a:02X}" for a in sorted(zp)))
    print("absolute pages:", " ".join(f"{p:02X}:{absr[p]}" for p in sorted(absr)))

ADDR = re.compile(r";\s*\$([0-9A-F]{2})([0-9A-F]{4})\s*\|")

def address_index():
    """(bank, address) of every source line with an address comment -> (file, line, length)"""
    idx = {}
    for f in FILES:
        for i, l in enumerate((SRC / f).read_text().splitlines()):
            m = ADDR.search(l)
            if not m: continue
            c = l.split(";")[0].strip()
            n = len(c[3:].split(",")) if c.startswith("db ") else 1
            idx[(int(m.group(1), 16), int(m.group(2), 16))] = (f, i, n)
    return idx

def home(refbank, a):
    """the MM3 bank a raw address refers to from code in refbank (MM3's sprite-time mapping:
    1C at $8000, 1D or 12 at $A000, 1E/1F fixed); None: stage data, kept raw"""
    if a >= 0xE000: return 0x1F
    if a >= 0xC000: return 0x1E
    if a >= 0xA000: return refbank if refbank in (0x1D, 0x12) else None
    return 0x1C

def label_addresses():
    """bank -> sorted addresses of every label (from the next address comment after it)"""
    out = collections.defaultdict(set)
    for f in FILES:
        pending = False
        for l in (SRC / f).read_text().splitlines():
            if LABEL.match(l) or LOCAL.match(l.strip()): pending = True
            m = ADDR.search(l)
            if m and pending:
                out[int(m.group(1), 16)].add(int(m.group(2), 16)); pending = False
    return {k: sorted(v) for k, v in out.items()}

ROM3 = Path(os.environ.get("MM3_ROM", "build/mm3/mm3.nes"))
SPECIAL = {(0x1C, 0x8003): "MM3A_check_spinning"}     # JSR $8003: 1C's jump vector (Top Spin hits)

def emit():
    blocks, order = parse()
    names = closure(blocks, order)
    labs = label_addresses()
    rom = ROM3.read_bytes()[16:]
    refs_raw = collections.defaultdict(set)            # (home bank) -> addresses
    out = {"P": [], "Q": []}
    def place(bank): return "Q" if bank in (0x1D, 0x12) else "P"
    def rewrite(c, bank):
        t = c
        if t.lstrip().startswith(("db", "dw")): return t
        def ram(m):
            a = int(m.group(1), 16)
            if 0x0300 <= a < 0x0600: return f"${RAM_IMAGE + a - 0x0300:04X}"
            if 0x0100 <= a < 0x0200: return f"${RAM_PAGE1 + a - 0x0100:04X}"
            if a >= 0x8000:
                hb = home(bank, a)
                if hb is None: return m.group(0)
                if (hb, a) in SPECIAL: return SPECIAL[(hb, a)]
                refs_raw[hb].add(a)
                return f"m3r_{hb:02X}_{a:04X}"
            return m.group(0)
        t = re.sub(r"(?<!#)\$([0-9A-F]{4})\b", ram, t)
        def lab(m):
            w = m.group(0); base = w.split(".")[0]
            if base in REPLACED: return "MM3A_" + w
            if base in blocks: return "m3_" + w
            return w
        return re.sub(r"(?<![$#\w.])[A-Za-z_]\w*(?:\.\w+)?", lab, t)
    for n in names:
        b = blocks[n]
        dst = out[place(b.bank)]
        dst.append(f"m3_{n}:")
        dead = False
        for l in b.lines[1:]:
            c = l.split(";")[0].rstrip(); t = c.strip()
            if not t: continue
            if LOCAL.match(t): dead = False
            if dead: continue
            dst.append(rewrite(c, b.bank))
            if TERM.match(t): dead = True
    # tables reached by raw address: MM3's own bytes, from the address up to the next label
    for hb, addrs in sorted(refs_raw.items()):
        addrs = sorted(addrs); dst = out[place(hb) if hb != 0x1C else "P"]
        k = 0
        while k < len(addrs):
            a0 = addrs[k]
            end = next((x for x in labs[hb] if x > a0), (a0 | 0x1FFF) + 1)
            end = min(end, a0 + 256)
            group = [x for x in addrs[k:] if x < end]
            o = hb * 0x2000 + (a0 & 0x1FFF)
            data = rom[o:o + (end - a0)]
            cuts = sorted({x - a0 for x in group} | {len(data)})
            for c0, c1 in zip(cuts, cuts[1:]):
                dst.append(f"m3r_{hb:02X}_{a0 + c0:04X}:")
                for i in range(c0, c1, 16): dst.append("  db " + ",".join(f"${v:02X}" for v in data[i:min(i + 16, c1)]))
            k += len(group)
    return out, refs_raw

if __name__ == "__main__":
    if sys.argv[1:2] in ([], ["report"]): report()
    elif sys.argv[1] == "emit":
        out, refs_raw = emit()
        print({k: len(v) for k, v in out.items()}, {f"{k:02X}": len(v) for k, v in refs_raw.items()})
        defined = {l[:-1] for v in out.values() for l in v if l.endswith(":") and not l.startswith(" ")}
        used = collections.Counter()
        for v in out.values():
            for l in v:
                if l.startswith(" ") and not l.strip().startswith(("db", "dw")):
                    for w in re.findall(r"(?<![$#\w.])([A-Za-z_]\w*)(?:\.\w+)?", l.split(None, 1)[1] if len(l.split(None, 1)) > 1 else ""):
                        if w not in defined and w not in ("A", "X", "Y"): used[w] += 1
        print("undefined:", dict(used))
    else: sys.exit("usage: report|emit")
