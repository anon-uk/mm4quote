# 6502 interpreter (all official opcodes) for testing hack code against the
# built ROM, with MMC3 PRG banking ($8000/$A000 switchable, $C000/$E000 fixed),
# battery PRG-RAM at $6000-$7FFF and a log of APU register writes.
import os
def _load(path):
    # generators import this before the first build exists (tools/running_sky.py via
    # nsf.py in build.sh): an absent ROM only matters to callers that run it
    return open(path, "rb").read()[16:] if os.path.exists(path) else b""
ROM = _load(os.environ.get("ROM", "build/mm4quote.nes"))
VANILLA = _load("build/vanilla.nes")

C, Z, I, D, B_, U, V, N = 1, 2, 4, 8, 16, 32, 64, 128

class CPU:
    def __init__(self, banks=(0x3C, 0x3D), rom=None):
        self.rom = rom or ROM
        self.ram = bytearray(0x800)
        self.sram = bytearray(0x2000)       # battery PRG-RAM $6000-$7FFF
        self.banks = list(banks)            # $8000 / $A000; $C000=$3E, $E000=$3F
        self.sel = 0
        self.a = self.x = self.y = 0
        self.sp = 0xFD
        self.c = self.z = self.n = self.v = 0
        self.d = 0
        self.stubs = {}                     # address -> python function(cpu), acts as JSR target
        self.apu = []                       # (cycle-ish step, address, value)
        self.steps = 0

    # --- memory ---
    def rd(self, a):
        a &= 0xFFFF
        if a < 0x2000: return self.ram[a & 0x7FF]
        if 0x6000 <= a < 0x8000: return self.sram[a - 0x6000]
        if a == 0x4015: return next((v & 0x1F for _, r, v in reversed(self.apu) if r == 0x4015), 0)     # looping channels stay on
        if a < 0x8000: return 0
        b = {0x8000: self.banks[0], 0xA000: self.banks[1], 0xC000: 0x3E, 0xE000: 0x3F}[a & 0xE000]
        return self.rom[b * 0x2000 + (a & 0x1FFF)]
    def wr(self, a, v):
        a &= 0xFFFF; v &= 0xFF
        if a < 0x2000: self.ram[a & 0x7FF] = v
        elif 0x4000 <= a < 0x4018: self.apu.append((self.steps, a, v))
        elif 0x6000 <= a < 0x8000: self.sram[a - 0x6000] = v
        elif 0x8000 <= a < 0xA000:                  # MMC3 bank select / data
            if a & 1 == 0: self.sel = v & 7
            elif self.sel in (6, 7): self.banks[self.sel - 6] = v
    def push(self, v): self.ram[0x100 + self.sp] = v & 0xFF; self.sp = (self.sp - 1) & 0xFF
    def pull(self): self.sp = (self.sp + 1) & 0xFF; return self.ram[0x100 + self.sp]

    # --- flags ---
    def nz(self, v): v &= 0xFF; self.z = int(v == 0); self.n = v >> 7; return v
    def flags(self): return self.c | self.z << 1 | self.d << 3 | 0x30 | self.v << 6 | self.n << 7
    def setflags(self, p): self.c, self.z, self.d, self.v, self.n = p & 1, p >> 1 & 1, p >> 3 & 1, p >> 6 & 1, p >> 7 & 1

    def call(self, addr, limit=200000):
        """JSR addr and run until it returns."""
        self.push(0xFF); self.push(0xFE)       # return to $FFFF marker
        self.pc = addr
        for _ in range(limit):
            if self.pc == 0xFFFF: return
            if self.pc in self.stubs:
                self.stubs[self.pc](self); self.rts(); continue
            self.step()
        raise RuntimeError("runaway at %04X" % self.pc)

    def rts(self):
        lo = self.pull(); hi = self.pull(); self.pc = ((hi << 8 | lo) + 1) & 0xFFFF

    def adc(self, m):
        r = self.a + m + self.c
        self.v = int(((self.a ^ r) & (m ^ r) & 0x80) != 0)
        self.c = int(r > 0xFF); self.a = self.nz(r)
    def cmp(self, r, m):
        self.c = int(r >= m); self.nz(r - m)

    # --- decode ---
    def addr(self, mode):
        pc = self.pc
        b1 = self.rd(pc + 1); w = b1 | self.rd(pc + 2) << 8
        if mode == "imm": return pc + 1, 2
        if mode == "zp": return b1, 2
        if mode == "zpx": return (b1 + self.x) & 0xFF, 2
        if mode == "zpy": return (b1 + self.y) & 0xFF, 2
        if mode in ("abs", "ind"): return w, 3
        if mode == "absx": return (w + self.x) & 0xFFFF, 3
        if mode == "absy": return (w + self.y) & 0xFFFF, 3
        if mode == "indx":
            p = (b1 + self.x) & 0xFF
            return self.ram[p] | self.ram[(p + 1) & 0xFF] << 8, 2
        if mode == "indy":
            return ((self.ram[b1] | self.ram[(b1 + 1) & 0xFF] << 8) + self.y) & 0xFFFF, 2
        raise ValueError(mode)

    def step(self):
        self.steps += 1
        op = self.rd(self.pc)
        e = OPS.get(op)
        if e is None:
            raise NotImplementedError("opcode %02X at %04X" % (op, self.pc))
        name, mode = e
        if mode in ("imp", "acc"):
            size, a = 1, None
        elif mode == "rel":
            b1 = self.rd(self.pc + 1)
            target = (self.pc + 2 + (b1 - 256 if b1 > 127 else b1)) & 0xFFFF
            cond = {"BPL": not self.n, "BMI": self.n, "BVC": not self.v, "BVS": self.v,
                    "BCC": not self.c, "BCS": self.c, "BNE": not self.z, "BEQ": self.z}[name]
            self.pc = target if cond else self.pc + 2
            return
        else:
            a, size = self.addr(mode)
        pc0 = self.pc
        self.pc = (self.pc + size) & 0xFFFF
        f = getattr(self, "op_" + name)
        f(a, mode, pc0)

    # --- instructions ---
    def m(self, a): return self.rd(a)
    def op_LDA(self, a, mode, pc): self.a = self.nz(self.m(a))
    def op_LDX(self, a, mode, pc): self.x = self.nz(self.m(a))
    def op_LDY(self, a, mode, pc): self.y = self.nz(self.m(a))
    def op_STA(self, a, mode, pc): self.wr(a, self.a)
    def op_STX(self, a, mode, pc): self.wr(a, self.x)
    def op_STY(self, a, mode, pc): self.wr(a, self.y)
    def op_ADC(self, a, mode, pc): self.adc(self.m(a))
    def op_SBC(self, a, mode, pc): self.adc(self.m(a) ^ 0xFF)
    def op_AND(self, a, mode, pc): self.a = self.nz(self.a & self.m(a))
    def op_ORA(self, a, mode, pc): self.a = self.nz(self.a | self.m(a))
    def op_EOR(self, a, mode, pc): self.a = self.nz(self.a ^ self.m(a))
    def op_CMP(self, a, mode, pc): self.cmp(self.a, self.m(a))
    def op_CPX(self, a, mode, pc): self.cmp(self.x, self.m(a))
    def op_CPY(self, a, mode, pc): self.cmp(self.y, self.m(a))
    def op_BIT(self, a, mode, pc):
        m = self.m(a); self.z = int((self.a & m) == 0); self.n = m >> 7; self.v = (m >> 6) & 1
    def _rmw(self, a, mode, fn):
        if mode == "acc": self.a = fn(self.a)
        else: self.wr(a, fn(self.rd(a)))
    def op_ASL(self, a, mode, pc):
        def f(v): self.c = v >> 7; return self.nz(v << 1)
        self._rmw(a, mode, f)
    def op_LSR(self, a, mode, pc):
        def f(v): self.c = v & 1; return self.nz(v >> 1)
        self._rmw(a, mode, f)
    def op_ROL(self, a, mode, pc):
        def f(v): r = (v << 1) | self.c; self.c = v >> 7; return self.nz(r)
        self._rmw(a, mode, f)
    def op_ROR(self, a, mode, pc):
        def f(v): r = (v >> 1) | (self.c << 7); self.c = v & 1; return self.nz(r)
        self._rmw(a, mode, f)
    def op_INC(self, a, mode, pc): self.wr(a, self.nz(self.rd(a) + 1))
    def op_DEC(self, a, mode, pc): self.wr(a, self.nz(self.rd(a) - 1))
    def op_INX(self, a, mode, pc): self.x = self.nz(self.x + 1)
    def op_INY(self, a, mode, pc): self.y = self.nz(self.y + 1)
    def op_DEX(self, a, mode, pc): self.x = self.nz(self.x - 1)
    def op_DEY(self, a, mode, pc): self.y = self.nz(self.y - 1)
    def op_TAX(self, a, mode, pc): self.x = self.nz(self.a)
    def op_TAY(self, a, mode, pc): self.y = self.nz(self.a)
    def op_TXA(self, a, mode, pc): self.a = self.nz(self.x)
    def op_TYA(self, a, mode, pc): self.a = self.nz(self.y)
    def op_TSX(self, a, mode, pc): self.x = self.nz(self.sp)
    def op_TXS(self, a, mode, pc): self.sp = self.x
    def op_PHA(self, a, mode, pc): self.push(self.a)
    def op_PLA(self, a, mode, pc): self.a = self.nz(self.pull())
    def op_PHP(self, a, mode, pc): self.push(self.flags())
    def op_PLP(self, a, mode, pc): self.setflags(self.pull())
    def op_CLC(self, a, mode, pc): self.c = 0
    def op_SEC(self, a, mode, pc): self.c = 1
    def op_CLD(self, a, mode, pc): self.d = 0
    def op_SED(self, a, mode, pc): self.d = 1
    def op_CLV(self, a, mode, pc): self.v = 0
    def op_CLI(self, a, mode, pc): pass
    def op_SEI(self, a, mode, pc): pass
    def op_NOP(self, a, mode, pc): pass
    def op_JMP(self, a, mode, pc):
        w = self.rd(pc + 1) | self.rd(pc + 2) << 8
        if mode == "ind":
            w = self.rd(w) | self.rd((w & 0xFF00) | ((w + 1) & 0xFF)) << 8
        self.pc = w
    def op_JSR(self, a, mode, pc):
        ret = pc + 2; self.push(ret >> 8); self.push(ret & 0xFF)
        self.pc = self.rd(pc + 1) | self.rd(pc + 2) << 8
    def op_RTS(self, a, mode, pc): self.rts()
    def op_RTI(self, a, mode, pc):
        self.setflags(self.pull()); lo = self.pull(); hi = self.pull(); self.pc = hi << 8 | lo
    def op_BRK(self, a, mode, pc): raise RuntimeError("BRK at %04X" % pc)

OPS = {}
def _def(name, mode, *codes):
    for c in codes: OPS[c] = (name, mode)
for name, base in (("ORA", 0x00), ("AND", 0x20), ("EOR", 0x40), ("ADC", 0x60), ("STA", 0x80), ("LDA", 0xA0), ("CMP", 0xC0), ("SBC", 0xE0)):
    for off, mode in ((0x01, "indx"), (0x05, "zp"), (0x09, "imm"), (0x0D, "abs"), (0x11, "indy"), (0x15, "zpx"), (0x19, "absy"), (0x1D, "absx")):
        if name == "STA" and mode == "imm": continue
        OPS[base + off] = (name, mode)
for name, base in (("ASL", 0x00), ("ROL", 0x20), ("LSR", 0x40), ("ROR", 0x60)):
    _def(name, "acc", base + 0x0A); _def(name, "zp", base + 0x06); _def(name, "abs", base + 0x0E)
    _def(name, "zpx", base + 0x16); _def(name, "absx", base + 0x1E)
_def("INC", "zp", 0xE6); _def("INC", "abs", 0xEE); _def("INC", "zpx", 0xF6); _def("INC", "absx", 0xFE)
_def("DEC", "zp", 0xC6); _def("DEC", "abs", 0xCE); _def("DEC", "zpx", 0xD6); _def("DEC", "absx", 0xDE)
_def("LDX", "imm", 0xA2); _def("LDX", "zp", 0xA6); _def("LDX", "abs", 0xAE); _def("LDX", "zpy", 0xB6); _def("LDX", "absy", 0xBE)
_def("LDY", "imm", 0xA0); _def("LDY", "zp", 0xA4); _def("LDY", "abs", 0xAC); _def("LDY", "zpx", 0xB4); _def("LDY", "absx", 0xBC)
_def("STX", "zp", 0x86); _def("STX", "abs", 0x8E); _def("STX", "zpy", 0x96)
_def("STY", "zp", 0x84); _def("STY", "abs", 0x8C); _def("STY", "zpx", 0x94)
_def("CPX", "imm", 0xE0); _def("CPX", "zp", 0xE4); _def("CPX", "abs", 0xEC)
_def("CPY", "imm", 0xC0); _def("CPY", "zp", 0xC4); _def("CPY", "abs", 0xCC)
_def("BIT", "zp", 0x24); _def("BIT", "abs", 0x2C)
for nm, c in (("BPL", 0x10), ("BMI", 0x30), ("BVC", 0x50), ("BVS", 0x70), ("BCC", 0x90), ("BCS", 0xB0), ("BNE", 0xD0), ("BEQ", 0xF0)):
    _def(nm, "rel", c)
for nm, c in (("TAX", 0xAA), ("TAY", 0xA8), ("TXA", 0x8A), ("TYA", 0x98), ("TSX", 0xBA), ("TXS", 0x9A), ("PHA", 0x48), ("PLA", 0x68),
              ("PHP", 0x08), ("PLP", 0x28), ("CLC", 0x18), ("SEC", 0x38), ("CLD", 0xD8), ("SED", 0xF8), ("CLV", 0xB8), ("CLI", 0x58),
              ("SEI", 0x78), ("NOP", 0xEA), ("INX", 0xE8), ("INY", 0xC8), ("DEX", 0xCA), ("DEY", 0x88), ("RTS", 0x60), ("RTI", 0x40), ("BRK", 0x00)):
    _def(nm, "imp", c)
_def("JMP", "abs", 0x4C); _def("JMP", "ind", 0x6C); _def("JSR", "abs", 0x20)
