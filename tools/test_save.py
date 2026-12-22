# Battery save (hack/core.asm): reset hook, save at stage select, continue / new game at the title.
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM
SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1
B = 0x2000
hdr = open("build/mm4quote.nes", "rb").read()[:16]
check("NES 2.0 header: MMC3, battery-backed 8 KB PRG-RAM, 32 KB CHR-RAM", hdr[6] & 0x02 and hdr[6] >> 4 == 4 and hdr[7] & 0x0C == 0x08 and hdr[10] == 0x70 and hdr[11] == 0x09, hdr[6:12].hex())

def cpu(banks=(0x39, 0x3D)):
    c = CPU(banks=banks)
    c.sounds = []
    c.stubs[SYM["Sound_Play"]] = lambda c: c.sounds.append(c.a)
    c.ram[0xF5], c.ram[0xF6] = banks
    c.mmc = []
    w = c.wr
    def wr(a, v):
        if 0xA000 <= a < 0xC000: c.mmc.append((a, v & 0xFF))
        w(a, v)
    c.wr = wr
    return c

# --- reset ---
c = cpu()
c.sram[0], c.sram[0x10] = 0xC4, 0x55                          # Quote's old layout / garbage
c.call(SYM["Quote_Reset"])
check("first boot: save RAM enabled ($A001=$80), marker $C5, no save",
      (0xA001, 0x80) in c.mmc and (c.sram[0], c.sram[0x10]) == (0xC5, 0))
c.sram[0x10] = 1
c.call(SYM["Quote_Reset"])
check("later boots keep the save", c.sram[0x10] == 1)
check("boss theme copied to battery RAM at reset", bytes(c.sram[0x100:0x110]) == ROM[0x42 * B: 0x42 * B + 16])
check("RESET calls the hook after MM4's RAM clear and bank setup ($FE7F), MM4's own $FE02 back",
      ROM[0x3F * B + 0x1E7F: 0x3F * B + 0x1E82] == bytes([0x20, SYM["Quote_ResetHook"] & 0xFF, SYM["Quote_ResetHook"] >> 8])
      and ROM[0x3F * B + 0x1E02: 0x3F * B + 0x1E07] == bytes([0xA9, 0x08, 0x8D, 0x00, 0x20]))

# --- save at stage select ---
c = cpu()
c.ram[0xA1], c.ram[0xA2], c.ram[0xA9], c.ram[0xAA] = 3, 2, 0x7F, 1
for i in range(16): c.ram[0xB0 + i] = 0x80 | i
c.x = 0x42
c.a = 2; c.call(SYM["Quote_FarCall"])
want = bytes([3, 2, 0x7F, 1] + [0x80 | i for i in range(16)])
check("stage pick saves lives, E-tanks, bosses, fortress, weapons/items", bytes(c.sram[0x11:0x25]) == want and c.sram[0x10] == 1, bytes(c.sram[0x11:0x25]).hex())
check("MM4's weapons/items untouched by saving", [c.ram[0xB0 + i] for i in range(16)] == [0x80 | i for i in range(16)])
check("confirm sound still plays, X and bank $39/$3D kept", c.sounds == [0x2A] and c.x == 0x42 and c.banks == [0x39, 0x3D] and c.ram[0xF6] == 0x3D,
      (c.sounds, c.x, c.banks))
check("stage-select hook in place", ROM[0x39 * B + 0xE9: 0x39 * B + 0xEE] == bytes([0xA9, 0x02, 0x20, SYM["Quote_FarCall"] & 0xFF, SYM["Quote_FarCall"] >> 8]))
check("title hook in place", ROM[0x39 * B + 0x8C: 0x39 * B + 0x91] == bytes([0xA9, 0x03, 0x20, SYM["Quote_FarCall"] & 0xFF, SYM["Quote_FarCall"] >> 8]))
saved = bytes(c.sram)

# --- title ---
def title(cursor, b_held=False, have_save=True):
    c = cpu()
    c.sram[:] = saved
    if not have_save: c.sram[0x10] = 0
    c.ram[0x200], c.ram[0x16] = cursor, 0x40 if b_held else 0
    c.ram[0xA1] = 2                                               # current (unsaved) state
    c.a = 3; c.call(SYM["Quote_FarCall"])
    return c
c = title(0xB7)
check("CONTINUE with a save: loads it and heads to stage select", (c.ram[0xA1], c.ram[0xA2], c.ram[0xA9], c.ram[0xAA], c.ram[0xB5], c.ram[0x200]) == (3, 2, 0x7F, 1, 0x85, 0x97))
check("title confirm sound plays", c.sounds == [0x2A])
c = title(0xB7, have_save=False)
check("CONTINUE without a save: new game", (c.ram[0xA1], c.ram[0xA9], c.ram[0x200]) == (2, 0, 0x97))
c = title(0x97)
check("PRESS START: new game, save kept", (c.ram[0xA1], c.ram[0xA9], c.sram[0x10]) == (2, 0, 1))
c = title(0xA7)
check("PASS WORD: nothing loaded", (c.ram[0xA1], c.ram[0xA9], c.ram[0x200]) == (2, 0, 0xA7))
c = cpu()
c.ram[0xB7], c.sram[0x3C] = 0x81, 3
c.sram[0xE7] = 3
c.a = 2; c.call(SYM["Quote_FarCall"])
c.ram[0xB7], c.sram[0x3C], c.ram[0x200] = 0, 0, 0xB7
c.sram[0xE7] = 0
c.a = 3; c.call(SYM["Quote_FarCall"])
check("CONTINUE restores a partial Vampire Killer energy unit", (c.ram[0xB7], c.sram[0x3C]) == (0x81, 3))
check("CONTINUE restores three spent Wire uses", c.sram[0xE7] == 3)
check("old saves restore an unused Vampire Killer energy unit", title(0xB7).sram[0x3C] == 0)
c.ram[0x200] = 0x97
c.a = 3; c.call(SYM["Quote_FarCall"])
check("PRESS START resets spent cracks for a new game", c.sram[0x3C] == 0)
check("PRESS START resets Wire uses", c.sram[0xE7] == 0)
check("title cursor has 3 positions (wraps at $C7)", ROM[0x39 * B + 0x68] == 0xC7)
t31 = lambda a: ROM[0x31 * B + (a - 0xA000)]
text = []
for blk, ks in ((0x5D, (3,)), (0x5E, (2, 3)), (0x5F, (2,))):
    for k in ks:
        mt = t31(0xA500 + blk * 4 + k)
        text += [t31(0xA200 + mt), t31(0xA300 + mt)]
font = {0x0C: "C", 0x18: "O", 0x17: "N", 0x1D: "T", 0x12: "I", 0x1E: "U", 0x0E: "E"}
check("title map spells CONTINUE under PASS WORD", "".join(font.get(x, "?") for x in text) == "CONTINUE", text)

print(f"\n{'all passed' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
