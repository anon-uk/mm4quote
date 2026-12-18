# Battery save: reset hook, save at stage select, continue / new game at the title.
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
c.sram[5], c.sram[6], c.sram[0x10] = 0x77, 0x88, 0x55          # garbage from an uninitialised battery
c.call(SYM["Quote_Reset"])
check("first boot: save RAM enabled ($A001=$80), level/EXP cleared, no save",
      (0xA001, 0x80) in c.mmc and (c.sram[0], c.sram[5], c.sram[6], c.sram[0x10]) == (0xC4, 0, 0, 0))
c.sram[5], c.sram[6] = 2, 4
c.call(SYM["Quote_Reset"])
check("later boots keep level and EXP", (c.sram[5], c.sram[6]) == (2, 4))
check("RESET calls the hook after MM4's RAM clear and bank setup ($FE7F), MM4's own $FE02 back",
      ROM[0x3F * B + 0x1E7F: 0x3F * B + 0x1E82] == bytes([0x20, SYM["Quote_ResetHook"] & 0xFF, SYM["Quote_ResetHook"] >> 8])
      and ROM[0x3F * B + 0x1E02: 0x3F * B + 0x1E07] == bytes([0xA9, 0x08, 0x8D, 0x00, 0x20]))

# --- save at stage select ---
c = cpu()
c.ram[0xA1], c.ram[0xA2], c.ram[0xA9], c.ram[0xAA] = 3, 2, 0x0F, 0
for i in range(16): c.ram[0xB0 + i] = 0x80 | i
c.sram[5], c.sram[6] = 1, 7
c.x = 0x42
c.a = 3; c.call(SYM["Quote_FarCall"])
want = bytes([3, 2, 0x7F, 0]   # $A9 0x0F + the cut bosses $71 (rewards.asm)
             + [0 if i in (8, 9) else 0x80 | i for i in range(16)] + [1, 7])   # 8, 9: not in the arsenal
check("stage pick saves lives, E-tanks, bosses, items, level, EXP", bytes(c.sram[0x11:0x27]) == want and c.sram[0x10] == 1)
check("confirm sound still plays, X and bank $39/$3D kept", c.sounds == [0x2A] and c.x == 0x42 and c.banks == [0x39, 0x3D] and c.ram[0xF6] == 0x3D,
      (c.sounds, c.x, c.banks))
check("stage-select hook in place", ROM[0x39 * B + 0xE9: 0x39 * B + 0xEE] == bytes([0xA9, 0x03, 0x20, SYM["Quote_FarCall"] & 0xFF, SYM["Quote_FarCall"] >> 8]))
check("title hook in place", ROM[0x39 * B + 0x8C: 0x39 * B + 0x91] == bytes([0xA9, 0x04, 0x20, SYM["Quote_FarCall"] & 0xFF, SYM["Quote_FarCall"] >> 8]))
saved = bytes(c.sram)

# --- title ---
def title(cursor, b_held=False, have_save=True):
    c = cpu()
    c.sram[:] = saved
    if not have_save: c.sram[0x10] = 0
    c.ram[0x200], c.ram[0x16] = cursor, 0x40 if b_held else 0
    c.ram[0xA1] = 2; c.sram[5], c.sram[6] = 2, 9                  # current (unsaved) state
    c.a = 4; c.call(SYM["Quote_FarCall"])
    return c
c = title(0xB7)
check("CONTINUE with a save: loads it and heads to stage select", (c.ram[0xA1], c.ram[0xA9], c.ram[0xB5], c.sram[5], c.sram[6], c.ram[0x200]) == (3, 0x7F, 0x85, 1, 7, 0x97))
check("title confirm sound plays", c.sounds == [0x2A])
c = title(0xB7, have_save=False)
check("CONTINUE without a save: new game at Lv1", (c.ram[0xA9], c.sram[5], c.sram[6], c.ram[0x200]) == (0, 0, 0, 0x97))
c = title(0x97)
check("PRESS START: new game at Lv1, save kept", (c.ram[0xA9], c.sram[5], c.sram[6], c.sram[0x10]) == (0, 0, 0, 1))
c = title(0xA7)
check("PASS WORD: Lv1, nothing loaded", (c.ram[0xA9], c.sram[5], c.sram[6], c.ram[0x200]) == (0, 0, 0, 0xA7))
check("title cursor has 3 positions (wraps at $C7)", ROM[0x39 * B + 0x68] == 0xC7)
t31 = lambda a: ROM[0x31 * B + (a - 0xA000)]
text = []
for blk, ks in ((0x5D, (3,)), (0x5E, (2, 3)), (0x5F, (2,))):
    for k in ks:
        mt = t31(0xA500 + blk * 4 + k)
        text += [t31(0xA200 + mt), t31(0xA300 + mt)]
font = {0x0C: "C", 0x18: "O", 0x17: "N", 0x1D: "T", 0x12: "I", 0x1E: "U", 0x0E: "E"}
check("title map spells CONTINUE under PASS WORD", "".join(font.get(x, "?") for x in text) == "CONTINUE", text)

# --- Phase 7: per-weapon level/EXP and the full arsenal ---
def bank27():
    c = cpu((0x3C, 0x27)); return c
c = bank27()
c.sram[5], c.sram[6], c.sram[7] = 1, 5, 0          # Polar Star Lv2, 5 EXP, equipped
c.ram[0xA0] = 3
c.call(SYM["Quote_SyncWeapon"])
check("switching weapons files the old weapon's level/EXP", (c.sram[0x30], c.sram[0x40]) == (1, 5))
check("the new weapon starts with its own (Lv1, 0)", (c.sram[5], c.sram[6], c.sram[7]) == (0, 0, 3))
c.a = 4; c.call(SYM["Quote_AddExp"])
check("EXP goes to the equipped weapon", (c.sram[5], c.sram[6], c.sram[0x40]) == (0, 4, 5))
c.ram[0xA0] = 0
c.call(SYM["Quote_SyncWeapon"])
check("switching back restores the Polar Star's Lv2 / 5 EXP", (c.sram[5], c.sram[6], c.sram[0x33], c.sram[0x43]) == (1, 5, 0, 4))
c = cpu()
c.sram[0x30:0x40] = bytes([2] + [1] * 15); c.sram[0x40:0x50] = bytes(range(16)); c.sram[7] = 0; c.sram[5], c.sram[6] = 2, 0
for i in range(16): c.ram[0xB0 + i] = 0x9C if i in (0, 9, 10) else 0
c.a = 3; c.call(SYM["Quote_FarCall"])
check("stage pick: Quote owns the arsenal's weapon slots (full energy)", all(c.ram[0xB0 + i] == 0x9C for i in (4, 5, 6, 7, 10, 11)))
check("stage pick: slots 8 and 9 not owned", c.ram[0xB8] == 0 and c.ram[0xB9] == 0)
check("stage pick: Rush, Wire, Balloon as MM4 left them", [c.ram[0xB0 + i] for i in (1, 2, 3, 12, 13)] == [0] * 5)
check("save keeps every weapon's level and EXP", bytes(c.sram[0x50:0x70]) == bytes([2] + [1] * 15) + bytes(range(16)))
saved2 = bytes(c.sram)
c = cpu(); c.sram[:] = saved2; c.sram[0x30:0x50] = bytes(32); c.ram[0x200] = 0xB7
c.a = 4; c.call(SYM["Quote_FarCall"])
check("CONTINUE restores every weapon's level/EXP, Polar Star equipped", bytes(c.sram[0x30:0x40]) == bytes([2] + [1] * 15) and (c.sram[5], c.sram[7]) == (2, 0))
c = cpu(); c.sram[:] = saved2; c.ram[0x200] = 0x97
c.a = 4; c.call(SYM["Quote_FarCall"])
check("new game: every weapon back to Lv1", bytes(c.sram[0x30:0x50]) == bytes(32) and c.sram[5] == 0)

print(f"\n{'all passed' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
