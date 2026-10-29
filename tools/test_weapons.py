# Tests of the Phase 8 weapon routines on the real ROM bytes (tools/cpu6502.py).
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM

SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
QLV = 0x6005
BOSSES = {"ring": 0x75, "dive": 0x7C, "skull": 0x71, "pharaoh": 0x84,
          "bright": 0x8B, "toad": 0x8D, "drill": 0x7E, "dust": 0x79}
# CSE2 Bullet.cpp gBulTbl damage, Lv1-3, in $A0 order (missiles: their explosions)
CS = [(1, 2, 4), (4, 6, 8), (2, 3, 3), (1, 1, 1), (1, 2, 2), (15, 6, 1), (2, 2, 2), (4, 4, 1), (4, 8, 12)]
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def buster(t): return ROM[0x20 * 0x2000 + 0x1700 + t]

def hit(weapon, lv, etype):
    c = CPU(banks=(0x3A, 0x20))
    c.ram[0xF5], c.ram[0xF6] = 0x3A, 0x20         # what Obj_UpdateAll has mapped
    c.ram[0xA0], c.sram[QLV - 0x6000], c.y, c.x = weapon, lv, etype, 0x17
    c.call(SYM["Quote_ShotDamage"])
    return c

# every weapon reads the buster's damage table; Rush/Wire/Balloon keep their own
banks = []
for w in range(14):
    c = CPU(banks=(0x3A, 0x20)); c.ram[0x11] = w
    c.call(SYM["Quote_DamageBank"]); banks.append(c.a)
check("weapons 0-8 use the buster's damage table", banks[:9] == [0x20] * 9, [hex(b) for b in banks[:9]])
check("Rush, Wire and Balloon keep their tables", banks[9:] == [0x20 + w for w in range(9, 14)], [hex(b) for b in banks[9:]])

# no weaknesses: the same Cave Story damage on all 8 bosses
for w, dmg in enumerate(CS):
    for lv in range(3):
        got = {b: hit(w, lv, t).ram[0x12] for b, t in BOSSES.items()}
        want = dmg[lv] * buster(BOSSES["ring"])
        check(f"weapon {w} Lv{lv + 1}: {want} damage to every boss", set(got.values()) == {want}, got)

c = hit(1, 2, BOSSES["toad"])
check("result returned in A with X kept", c.a == c.ram[0x12] and c.x == 0x17 and c.z == 0, (c.a, c.x))
check("MM4's buster table only says hurt (1) or bounce (0)",
      {buster(t) for t in range(256)} == {0, 1})
zero = next(t for t in range(256) if buster(t) == 0)
c = hit(5, 0, zero)
check("can't-be-hurt enemies stay 0 (shot bounces)", c.ram[0x12] == 0 and c.z == 1)
c = hit(10, 0, BOSSES["ring"])
check("non-Cave-Story weapons keep MM4's value", c.ram[0x12] == buster(BOSSES["ring"]), c.ram[0x12])

# bullet life: hits until $0450,y runs out (called through the fixed-bank stub, as at $3A830C)
def shot_hit(c):
    c.call(SYM["Quote_ShotHitStub"])
    return c.ram[0x300 + 2] != 0

c = CPU(banks=(0x3A, 0x20)); c.ram[0xF5], c.ram[0xF6], c.ram[0x10], c.x = 0x3A, 0x20, 2, 0x17
c.ram[0x302] = 0x02
check("MM4 shots (life 0) are deleted on the first hit", not shot_hit(c))
c.ram[0x302], c.ram[0x452] = 0x02, 3
alive = [shot_hit(c) for _ in range(3)]
check("a 3-hit shot survives 2 hits and goes on the 3rd", alive == [True, True, False], alive)
check("far call puts the enemy's banks back and keeps X", c.banks == [0x3A, 0x20] and c.x == 0x17, (c.banks, c.x))

# shots that hit what they can't hurt: Cave Story's vanish, MM4's (Rush, Wire...) bounce
skip = {}
for w in range(14):
    c = CPU(banks=(0x3A, 0x20)); c.ram[0xA0] = w
    c.call(SYM["Quote_Deflect"]); skip[w] = c.c
check("Cave Story weapons vanish instead of bouncing off", all(skip[w] for w in range(9)), skip)
check("Rush/Wire still bounce, Balloon as before", [skip[w] for w in range(9, 14)] == [0, 0, 0, 0, 1], skip)

# Quote_PageBank/Src = what MM4's graphics sets $30-$38 load into PPU $1900, seen from $8000
def gfx_set(n):
    r = lambda a: ROM[0x28 * 0x2000 + (a & 0x1FFF)]
    p = r(0xB800 + n) | r(0xB870 + n) << 8
    bank, pages, src, ppu = (r(p + 1 + k) for k in range(4))
    return (bank + 1, src - 0x20) if src >= 0xA0 else (bank, src)
want = [gfx_set(0x30 + w) for w in range(9)]
got = [(ROM[0x27 * 0x2000 + (SYM["Quote_PageBank"] & 0x1FFF) + 2 * w], ROM[0x27 * 0x2000 + (SYM["Quote_PageSrc"] & 0x1FFF) + 2 * w]) for w in range(9)]
check("weapon tile page table matches MM4's graphics sets", got == want, [(hex(a), hex(b)) for a, b in got])

# Down+A quick switch: next owned weapon among 0-8, wrapping; Rush etc. left alone
def switch(a0, owned):
    c = CPU(banks=(0x3C, 0x27)); c.ram[0xA0] = a0
    for w in range(1, 14):
        c.ram[0xB0 + w] = 0x9C if w in owned else 0x1C
    c.stubs[SYM["Sound_Play"]] = lambda c: None
    c.stubs[SYM["Quote_SyncWeapon"]] = lambda c: None
    c.call(SYM["Quote_QuickSwitch"])
    return c
seq, a = [], 0
for _ in range(10):
    a = switch(a, set(range(1, 9))).ram[0xA0]; seq.append(a)
check("Down+A cycles Polar Star -> 1 ... 8 -> Polar Star", seq == [1, 2, 3, 4, 5, 6, 7, 8, 0, 1], seq)
check("weapons Quote doesn't own are skipped", switch(2, {5}).ram[0xA0] == 5 and switch(5, {5}).ram[0xA0] == 0)
check("not from Rush/Wire/Balloon", switch(10, set(range(1, 14))).ram[0xA0] == 10)
c = switch(1, set(range(1, 9)))
pal = bytes(ROM[0x3C * 0x2000 + 0x1B04 + 8: 0x3C * 0x2000 + 0x1B04 + 11])
c.stubs[SYM["Obj_Delete"]] = lambda c: c.ram.__setitem__(0x300 + c.x, 0)
def objs_after(a0):
    c = CPU(banks=(0x3C, 0x27)); c.ram[0xA0] = a0
    for w in range(1, 9): c.ram[0xB0 + w] = 0x9C
    for k in range(1, 5): c.ram[0x300 + k] = 0x02
    c.stubs[SYM["Sound_Play"]] = lambda c: None
    c.stubs[SYM["Quote_SyncWeapon"]] = lambda c: None
    c.stubs[SYM["Obj_Delete"]] = lambda c: c.ram.__setitem__(0x300 + c.x, 0)
    c.call(SYM["Quote_QuickSwitch"])
    return list(c.ram[0x301:0x305])
check("switching away from an MM4 weapon clears slots 1-4, as MM4's menu", objs_after(3) == [0, 0, 0, 0], objs_after(3))
check("Cave Story weapons' bullets keep flying", objs_after(1) == [2, 2, 2, 2] and objs_after(2) == [2, 2, 2, 2])
check("switch loads the weapon's palette and asks for its tiles",
      bytes(c.ram[0x611:0x614]) == pal and bytes(c.ram[0x631:0x634]) == pal and c.ram[0x5E2] == 0xFF and c.x == 0)

# xkas assembles an undefined label as $0000 without a word: the bank $46 jump table
# must point at real routines
tbl = SYM["Quote46_Table"]
ends = sorted(v for k, v in SYM.items() if v > tbl and v < 0xA000 and "." not in k)
targets = []
for k in range(16):
    o = 0x46 * 0x2000 + (tbl & 0x1FFF) + 3 * k
    if ROM[o] != 0x4C: break
    targets.append(ROM[o + 1] | ROM[o + 2] << 8)
names = {v: k for k, v in SYM.items() if "." not in k}
check("bank $46 jump table: every entry is a routine", targets and all(t in names and t > 0x8800 for t in targets),
      [names.get(t, hex(t)) for t in targets])

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
