"""Phase 9 checks on assembled ROM code: lifecycle, damage, refill and dispatch."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM, VANILLA

SYM = {m[2]: int(m[1], 16) for m in re.finditer(
    r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
RVER, MASK, CAP, HP, FLAGS, MAX, STARS, STATE = range(0x6070, 0x6078)
SAVE = 0x6080
fails = 0


def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))
    fails += not ok


def cpu(mask=0):
    c = CPU(banks=(0x49, 0x27))
    c.ram[0xF5], c.ram[0xF6] = c.banks
    c.ram[0xA9], c.ram[0xB0], c.ram[0xA0] = mask, 0x9C, 0
    c.sounds = []
    c.stubs[SYM["Sound_Play"]] = lambda c: c.sounds.append(c.a)
    c.call(SYM["Reward_Reconcile"])
    return c


def rd(c, a):
    return c.sram[a - 0x6000]


def put(c, a, v):
    c.sram[a - 0x6000] = v


# four bosses (user, 2026-10-30): Bright/Ring/Dust/Dive cut and give nothing; two each:
# Toad missile+capsule, Drill star+capsule, Pharaoh capsule+missile, Skull barrier+capsule
def caps(mask):
    return 4 * (mask & 0x8E).bit_count()


def capacity(mask):
    return 10 + 5 * (mask & 0x0A).bit_count()


bad = []
for mask in range(256):
    c = cpu(mask)
    want = (caps(mask), caps(mask), capacity(mask), bool(mask & 0x80) + 2 * bool(mask & 4), 3 if mask & 4 else 0)
    got = tuple(rd(c, a) for a in (CAP, HP, MAX, FLAGS, STARS))
    if got != want:
        bad.append((mask, got, want))
check("all 256 cleared-boss combinations give the intended upgrades", not bad, bad[:3])

c = cpu(255)
put(c, HP, 3); put(c, STARS, 1)
for _ in range(5):
    c.call(SYM["Reward_Reconcile"])
check("rechecking cleared bosses cannot duplicate or refill consumed upgrades", (rd(c, CAP), rd(c, HP), rd(c, MAX), rd(c, STARS)) == (16, 3, 20, 1))
c.ram[0xA9] = 0
c.call(SYM["Reward_Reconcile"])
check("removing progression clamps reserve and removes passive equipment", tuple(rd(c, a) for a in (CAP, HP, MAX, FLAGS, STARS)) == (0, 0, 10, 0, 0))

c = cpu(255)
put(c, HP, 5); put(c, STARS, 2)
c.call(SYM["Reward_Save"])
put(c, HP, 0); put(c, STARS, 0)
c.call(SYM["Reward_Load"])
check("reward save/load retains current reserve and star count", (rd(c, HP), rd(c, STARS)) == (5, 2))
put(c, SAVE + 1, 255); put(c, SAVE + 2, 255)
c.call(SYM["Reward_Load"])
check("corrupt saved counts clamp to earned capacity", (rd(c, HP), rd(c, STARS)) == (16, 3))
put(c, SAVE, 0)
c.call(SYM["Reward_Load"])
check("legacy save migration derives earned upgrades from existing boss bits", (rd(c, HP), rd(c, MAX), rd(c, STARS)) == (16, 20, 3))
c.call(SYM["Reward_New"])
check("new game clears live upgrades without deleting existing saved rewards", tuple(rd(c, a) for a in (MASK, CAP, HP, FLAGS, MAX, STARS)) == (0, 0, 0, 0, 10, 0) and rd(c, SAVE + 1) == 255)

contact_table = bytearray(VANILLA[0x3A * 0x2000 + 0x413:0x3A * 0x2000 + 0x513])
contact_table[0x7F] = 4  # approved Shovel Knight tip; every other native type unchanged
# Misery (hack/misery.asm, Toad's slot) on the cut bosses' types: bat 2, ball 3, bolt 4,
# block 4, orb 3, sparkle 0, Misery 4
for t, v in ((0x75, 2), (0x76, 3), (0x7C, 4), (0x7D, 4), (0x8B, 3), (0x8C, 0), (0x8D, 4)):
    contact_table[t] = v
for t in (0x7A,0x7B): contact_table[t] = 2  # Grasstown enemies
contact_table[0x71] = 4  # Doc Robot (Skull's slot), hack/docrobot.asm
contact_table[0xCF] = 4  # his paired MM3 weapons (hack/docrobot_mm3.asm)
# his copies of reused projectile types carry their originals' vanilla contact damage
for old, new in {0x76: 0x17, 0x7A: 0x47, 0x7B: 0x55, 0x7D: 0x6F, 0x7F: 0x79, 0x8C: 0x8F}.items():
    contact_table[new] = VANILLA[0x3A * 0x2000 + 0x0413 + old]
copied = ROM[0x49 * 0x2000 + (SYM["Reward_ContactDamage"] & 0x1FFF):][:256]
check("contact damage matches vanilla except the shovel tip, Misery, Grasstown and Doc Robot types", copied == contact_table)
enemy = next(i for i, v in enumerate(contact_table) if v == 4)


def hit(c, hp, reserve, stars=0):
    c.ram[0xB0] = 0x80 | hp
    put(c, HP, reserve); put(c, STARS, stars)
    c.ram[0x5D5], c.ram[0x600] = enemy, 0
    c.x = 0x12
    c.call(SYM["Reward_Contact"])
    return c.ram[0xB0] & 31, rd(c, HP), rd(c, STARS), c.ram[0x0F]


c = cpu(1)
check("a 4-damage contact consumes reserve before base HP", hit(c, 28, 4) == (28, 0, 0, 1))
check("partial reserve spills only the remaining damage into base HP", hit(c, 28, 2) == (26, 0, 0, 1))
check("one remaining HP plus sufficient reserve survives", hit(c, 1, 4) == (1, 0, 0, 1))
check("exactly exhausting both health pools takes the original fatal path", hit(c, 2, 2)[3] == 2)
check("star absorbs the whole contact without consuming reserve/HP", hit(c, 2, 2, 1) == (2, 2, 0, 1))
check("contact handler preserves the colliding object's X index", c.x == 0x12)

for mask, loss in ((0, 5), (128, 3)):
    c = cpu(mask)
    put(c, 0x6005, 2); put(c, 0x6006, 10)
    c.ram[0x5D5] = 5
    c.call(SYM["Quote_LoseExp"])
    check(f"EXP loss with boss mask {mask:02X}: {loss} (odd damage rounds up with barrier)", rd(c, 0x6006) == 10 - loss)
c = cpu(4)
put(c, STARS, 0); put(c, 0x6005, 2); put(c, 0x6006, 9)
c.a = 1
c.call(SYM["Quote_AddExp"])
check("collecting EXP to a full Lv3 bar restores one star", rd(c, STARS) == 1 and rd(c, 0x6006) == 10)
for _ in range(5):
    c.a = 1; c.call(SYM["Quote_AddExp"])
check("star recharge caps at three", rd(c, STARS) == 3)

for kind, amount in ((0x1A, 10), (0x1B, 2)):
    c = cpu(255)
    c.ram[0xB0], c.ram[0x5D5] = 0x9B, kind
    put(c, HP, 0)
    c.call(SYM["Reward_Health"])
    check(f"health pickup {kind:02X} fills base then reserve", (c.ram[0xB0] & 31, rd(c, HP)) == (28, amount - 1))
c = cpu(255)
put(c, HP, 15); c.ram[0x5D5] = 0x1A
c.call(SYM["Reward_Health"])
check("health pickup never exceeds reserve capacity", rd(c, HP) == 16)

c = cpu(255)
put(c, HP, 2)
c.ram[0x30] = 0x0A
c.call(SYM["Reward_Frame"])
check("ordinary teleports do not grant free reserve health", rd(c, HP) == 2)
c.ram[0x30] = 7
c.call(SYM["Reward_Frame"])
c.ram[0x30] = 0x0A
c.call(SYM["Reward_Frame"])
check("death followed by respawn refills reserve but does not restore spent stars", (rd(c, HP), rd(c, STARS)) == (16, 0))

check("MM4's 1-up graphics remain byte-identical", ROM[0x850:0x880] == VANILLA[0x850:0x880])

# Exercise public dispatch from real caller bank pairs, including nested EXP loss.
c = cpu(255)
c.banks = [0x3A, 0x3B]; c.ram[0xF5], c.ram[0xF6] = c.banks
put(c, STARS, 0); c.ram[0x5D5] = enemy
c.a = 15; c.x = 8
c.call(SYM["Quote_FarCall"])
check("nested contact/EXP far calls restore both original banks", c.banks == [0x3A, 0x3B] and c.x == 8)

c = cpu(255)
c.stubs[0xFF15] = lambda c: None
c.ram[0xA2], c.ram[0xB0] = 2, 0x9A
put(c, HP, 1)
c.call(SYM["Reward_Tank"])
check("E-tank refills base and reserve while spending exactly one tank", (c.ram[0xA2], c.ram[0xB0], rd(c, HP), c.ram[0x0F]) == (1, 0x9C, 16, 1))
c.call(SYM["Reward_Tank"])
check("E-tank is not consumed when both health pools are full", c.ram[0xA2] == 1 and c.ram[0x0F] == 0)

check("new bank-$49 dispatch table has no unresolved targets", all(
    ROM[0x49 * 0x2000 + 0x800 + 3 * i] == 0x4C and
    ROM[0x49 * 0x2000 + 0x801 + 3 * i:0x49 * 0x2000 + 0x803 + 3 * i] != b"\0\0"
    for i in range(9)))
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(bool(fails))
