# Tests of the Phase 4 Polar Star routines on the real ROM bytes (tools/cpu6502.py).
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM

SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
QLV, QAIM, QSAVE = 0x6005, 0x05D3, 0x05D4
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def player(c, x=0x80, y=0x90, facing=1, state=0):
    c.ram[0x330], c.ram[0x348], c.ram[0x378], c.ram[0x390] = x, 1, y, 0
    c.ram[0x31] = facing
    c.ram[0x528] = 0x80 | (0x40 if facing == 1 else 0)
    c.ram[0x30] = state

def fire(c, pad_new=0x40, pad_held=0x40, level=0):
    c.ram[0x14], c.ram[0x16] = pad_new, pad_held
    c.sram[0x05] = level
    c.x = 0
    c.sounds = []
    c.call(SYM["Quote_Fire"])

def new_cpu():
    c = CPU(banks=(0x3C, 0x27))
    c.stubs[SYM["Sound_Play"]] = lambda c: c.sounds.append(c.a)
    return c

def shot(c, s):
    r = c.ram
    return dict(type=r[0x300 + s], dir=r[0x420 + s], anim=r[0x558 + s], life=r[0x480 + s],
                x=r[0x330 + s] | r[0x348 + s] << 8, y=r[0x378 + s],
                hs=r[0x3C0 + s] << 8 | r[0x3A8 + s], vs=r[0x3F0 + s] << 8 | r[0x3D8 + s])

# forward, facing right
c = new_cpu(); player(c)
fire(c)
s = shot(c, 1)
check("B fires a type-2 shot in slot 1", s["type"] == 2, s)
check("forward: dir right, 6.67 px/f, Lv1 anim $44, life 10", (s["dir"], s["hs"], s["vs"], s["anim"], s["life"]) == (1, 0x6AB, 0, 0x44, 10))
check("forward spawn at x+6, y+7", (s["x"], s["y"]) == (0x180 + 6, 0x90 + 7), (hex(s["x"]), hex(s["y"])))
check("plays MM4's buster sound", c.sounds == [0x21], c.sounds)
# facing left
c = new_cpu(); player(c, facing=2); fire(c)
s = shot(c, 1)
check("facing left: dir left, spawn x-6 (borrow into screen)", s["dir"] == 2 and s["x"] == 0x180 - 6, hex(s["x"]))
c = new_cpu(); player(c, x=0x02, facing=2); fire(c)
check("left spawn across a screen edge", shot(c, 1)["x"] == 0x102 - 6, hex(shot(c, 1)["x"]))
# up
c = new_cpu(); player(c); fire(c, pad_held=0x48)
s = shot(c, 1)
check("Up+B: dir up, vertical speed, anim $45, spawn x+1 y-4",
      (s["dir"], s["hs"], s["vs"], s["anim"], s["x"], s["y"]) == (8, 0, 0x6AB, 0x45, 0x181, 0x90 - 4), s)
# down on the ground -> forward; in the air -> down
c = new_cpu(); player(c, state=0); fire(c, pad_held=0x44)
check("Down+B on the ground fires forward", shot(c, 1)["dir"] == 1)
c = new_cpu(); player(c, state=1, facing=2); fire(c, pad_held=0x44)
s = shot(c, 1)
check("Down+B in the air: dir down, spawn x-1 y+12", (s["dir"], s["x"], s["y"]) == (4, 0x17F, 0x90 + 12), s)
# ladder (state 3) can't aim
c = new_cpu(); player(c, state=3); fire(c, pad_held=0x48)
check("on a ladder Up+B fires forward", shot(c, 1)["dir"] == 1)
# hold B: no autofire
c = new_cpu(); player(c); fire(c, pad_new=0, pad_held=0x40)
check("holding B does not fire", c.ram[0x301] == 0)
# 2-shot cap
c = new_cpu(); player(c)
for _ in range(4):
    fire(c)
alive = sum(1 for s in (1, 2, 3) if c.ram[0x300 + s])
check("at most 2 shots on screen", alive == 2, alive)
# levels
for lv, anim, life, snd in ((1, 0x46, 14, 0x21), (2, 0x48, 19, 0x3D)):
    c = new_cpu(); player(c); fire(c, level=lv)
    s = shot(c, 1)
    check(f"Lv{lv+1}: anim ${anim:02X}, life {life}, sound ${snd:02X}", (s["anim"], s["life"], c.sounds) == (anim, life, [snd]), s)

# --- shot AI: lifetime and range ---
for lv, frames_ in ((0, 10), (1, 14), (2, 19)):
    c = new_cpu(); player(c); fire(c, level=lv)
    c.stubs[0x884B] = lambda c: None
    x0 = shot(c, 1)["x"]
    n = 0
    while c.ram[0x301] and n < 40:
        c.x = 1
        c.call(SYM["Quote_ShotAI"])
        n += 1
    travelled = (c.ram[0x331] | c.ram[0x349] << 8) - x0
    check(f"Lv{lv+1} shot lives {frames_} frames (~{frames_ * 6.67:.0f} px)", n == frames_, (n, travelled))
c = new_cpu(); player(c, state=1); fire(c, pad_held=0x44)
c.stubs[0x884B] = lambda c: None
y0 = c.ram[0x379]
for _ in range(3):
    c.x = 1; c.call(SYM["Quote_ShotAI"])
check("down shot moves down ~20 px in 3 frames", 19 <= c.ram[0x379] - y0 <= 21, c.ram[0x379] - y0)
c = new_cpu(); player(c); fire(c, pad_held=0x48)
c.stubs[0x884B] = lambda c: None
y0 = c.ram[0x379]
for _ in range(3):
    c.x = 1; c.call(SYM["Quote_ShotAI"])
check("up shot moves up ~20 px in 3 frames", 19 <= y0 - c.ram[0x379] <= 21, y0 - c.ram[0x379])

# --- damage scaling (bank $3A, buster damage table bank $20 at $A000) ---
dmg = {t: ROM[0x20 * 0x2000 + 0x1700 + t] for t in range(256)}
etype = next(t for t, d in dmg.items() if d == 1)
for weapon, lv, want in ((0, 0, 1), (0, 1, 2), (0, 2, 4), (3, 2, None)):
    c = CPU(banks=(0x3A, 0x20 + weapon))
    c.ram[0xA0], c.sram[0x05], c.y = weapon, lv, etype
    c.call(SYM["Quote_ShotDamage"])
    base = ROM[(0x20 + weapon) * 0x2000 + 0x1700 + etype]
    exp = want if want is not None else base
    check(f"damage weapon {weapon} Lv{lv+1}: {exp}", c.ram[0x12] == exp and c.a == exp, c.ram[0x12])
zero = next(t for t, d in dmg.items() if d == 0)
c = CPU(banks=(0x3A, 0x20)); c.sram[0x05], c.y = 2, zero
c.call(SYM["Quote_ShotDamage"])
check("zero damage stays 0 (shot is deflected)", c.ram[0x12] == 0 and c.z == 1)

# --- aim poses ---
def aim(c, held, state=0, moving=False):
    c.ram[0x16], c.ram[0x30] = held, state
    c.ram[0x5D0] = 0x40 if moving else 0
    c.x = 0
    c.call(SYM["Quote_AimPose"])
    return c.ram[0x558]
c = CPU(banks=(0x3C, 0x3D)); c.ram[0x558] = 0x01
check("Up standing -> anim $40", aim(c, 0x08) == 0x40)
check("Up walking -> anim $41", aim(c, 0x08, moving=True) == 0x41)
check("Up in the air -> anim $42", aim(c, 0x08, state=1) == 0x42)
check("Down in the air -> anim $43", aim(c, 0x04, state=1) == 0x43)
check("Down on the ground -> no aim pose", aim(c, 0x04, state=0) == 0x01 and c.ram[QAIM] == 0, hex(c.ram[0x558]))
c = CPU(banks=(0x3C, 0x3D)); c.ram[0x558] = 0x04
aim(c, 0x08)
check("release restores MM4's anim", aim(c, 0x00) == 0x04, hex(c.ram[0x558]))
c = CPU(banks=(0x3C, 0x3D)); c.ram[0x558] = 0x04
aim(c, 0x08); c.ram[0x558] = 0x07          # MM4 switched to its jump anim meanwhile
aim(c, 0x08)
check("anim MM4 sets while aiming is the one restored", aim(c, 0x00) == 0x07, hex(c.ram[0x558]))

print(f"\n{'all passed' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
