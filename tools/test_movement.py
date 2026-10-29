# Frame-by-frame tests of the Phase 3 routines on the real ROM bytes.
# MM4's collision routines are replaced by simple stand-ins (flat floor, no walls
# unless a test asks for one), so this checks Quote's maths, not MM4's terrain code.
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU

SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
QX_LO, QX_HI = 0x05D0, 0x05D1
FLOOR_Y = 0xB0
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def speed(c):
    v = c.ram[QX_HI] << 8 | c.ram[QX_LO]
    return v - 0x10000 if v & 0x8000 else v

def yspeed(c):
    v = c.ram[0x3F0] << 8 | c.ram[0x3D8]
    return v - 0x10000 if v & 0x8000 else v

def new_cpu(state=0, water=False, wall=False):
    c = CPU()
    c.ram[0x30] = state
    c.ram[0x31] = 1
    c.ram[0x44] = 0x60 if water else 0
    c.ram[0x99] = 0x40
    c.ram[0x378] = FLOOR_Y
    c.xpos = 0x80 * 256
    def move_h(c):                                  # Obj_MoveHorizontal stand-in
        d = c.ram[0x3C0] << 8 | c.ram[0x3A8]
        c.xpos += d if c.ram[0x420] & 1 else -d
        c.c = int(wall)
    def move_v(c):                                  # Obj_MoveVertical stand-in
        ys = yspeed(c) - c.ram[0x99]                # gravity, positive = up
        c.ram[0x3F0], c.ram[0x3D8] = (ys >> 8) & 0xFF, ys & 0xFF
        y = (c.ram[0x378] << 8 | c.ram[0x360]) - ys
        if y >= FLOOR_Y << 8:
            y = FLOOR_Y << 8
            c.ram[0x3F0], c.ram[0x3D8] = 0xFF, 0x00 # landed: MM4's ground speed
            c.c = 1
        else:
            c.c = 0
        c.ram[0x378], c.ram[0x360] = y >> 8, y & 0xFF
    c.stubs[SYM["Obj_MoveHorizontal"]] = move_h
    c.stubs[0xF0F8] = move_v
    c.sounds = []
    c.stubs[SYM["Sound_Play"]] = lambda c: c.sounds.append(c.a)
    def far(c):                                     # Quote_FarCall 14 -> booster.asm in bank $47
        assert c.a == 0x0E, c.a
        regs, banks = (c.a, c.x, c.y), list(c.banks)
        c.banks = [0x47, 0x27]
        c.call(SYM["Quote_Booster46"])
        c.banks = banks
        c.a, c.x, c.y = regs
    c.stubs[SYM["Quote_FarCall"]] = far
    return c

def frames(c, n, pad=0, routine="Quote_MoveX"):
    out = []
    for _ in range(n):
        c.ram[0x16] = pad
        c.x = 0
        c.call(SYM[routine])
        out.append(speed(c))
    return out

# --- ground run ---
c = new_cpu()
s = frames(c, 30, pad=0x01)
check("ground accel step is $1E", s[0] == 0x1E, hex(s[0]))
check("ground top speed ~ $0152 (overshoot < one step)", 0x152 <= max(s) < 0x152 + 0x1E, hex(max(s)))
check("reaches top speed in ~12 frames (CS: ~10 @50fps)", s.index(max(s)) <= 13, s.index(max(s)))
check("faces right, sprite flip set", c.ram[0x31] == 1 and c.ram[0x528] & 0x40)
s2 = frames(c, 30, pad=0)
check("friction stops exactly at 0", s2[-1] == 0, hex(s2[-1]))
stop = next(i for i, v in enumerate(s2) if v == 0)
check("stops in ~20 frames (CS: 17 @50fps)", 15 <= stop <= 22, stop)
s3 = frames(c, 30, pad=0x02)
check("left top speed mirrors right", -0x152 - 0x1E < min(s3) <= -0x152, hex(min(s3) & 0xFFFF))
check("faces left, sprite flip clear", c.ram[0x31] == 2 and not c.ram[0x528] & 0x40)
# turn around: hold right while moving left -> decelerates through 0 with the same accel
s4 = frames(c, 40, pad=0x01)
check("turnaround reaches right top speed", max(s4) >= 0x152, hex(max(s4)))
check("facing flips immediately on turnaround", c.ram[0x31] == 1)

# --- air: lower accel, no friction ---
c = new_cpu(state=1)
s = frames(c, 5, pad=0x01)
check("air accel step is $0B", s[0] == 0x0B, hex(s[0]))
s = frames(c, 10, pad=0)
check("no friction in the air", s[-1] == s[0], f"{s[0]:#x} -> {s[-1]:#x}")

# --- wall stops momentum ---
c = new_cpu(wall=True)
s = frames(c, 3, pad=0x01)
check("hitting a wall zeroes speed", s[-1] == 0)

# --- ladder/other states drop momentum ---
c = new_cpu()
frames(c, 10, pad=0x01)
c.ram[0x30] = 3
check("ladder state clears speed", frames(c, 1)[0] == 0)

# --- water halves things ---
c = new_cpu(water=True)
s = frames(c, 40, pad=0x01)
check("water accel $0F", s[0] == 0x0F, hex(s[0]))
check("water top speed ~ $A9", 0xA9 <= max(s) < 0xA9 + 0x0F, hex(max(s)))

# --- jump arc ---
def jump(hold, water=False, n=120):
    c = new_cpu(state=1, water=water)
    c.call(SYM["Quote_Jump"])
    v0 = yspeed(c)
    top = FLOOR_Y
    for i in range(n):
        c.ram[0x16] = 0x80 if hold else 0
        c.call(SYM["Quote_Fall"])
        top = min(top, c.ram[0x378])
        if c.c and i > 2:
            break
    return v0, FLOOR_Y - top, i, yspeed(c), c

v0, h, t, _, c = jump(True)
check("jump impulse $02.15", v0 == 0x215, hex(v0))
check("held jump height ~50 px (same as Mega Man)", 47 <= h <= 52, h)
check("airtime held ~ 60-75 frames", 55 <= t <= 80, t)
_, h2, t2, _, _ = jump(False)
check("tapped jump is much lower (~20 px)", 17 <= h2 <= 23, h2)

# max fall
c = new_cpu(state=1)
c.ram[0x378] = 0x10
for _ in range(60):
    c.ram[0x16] = 0
    c.call(SYM["Quote_Fall"])
check("max fall clamps at -2.5 px/f", yspeed(c) == -0x280, hex(yspeed(c) & 0xFFFF))
check("gravity register restored for enemies", c.ram[0x99] == 0x40)

v0w, hw, _, _, _ = jump(True, water=True)
check("water jump impulse $01.0B", v0w == 0x10B, hex(v0w))

# --- Booster 2.0 (booster.asm, CSE2 MyChar.cpp at 60 fps) ---
QBSW, QBCNT, QFR = 0x10C, 0x10D, 0x5DF
def air(c, n, new=0, held=0, state=1):
    rows = []
    for i in range(n):
        c.ram[QFR] = (c.ram[QFR] + 1) & 0xFF        # (the HUD's frame counter)
        c.ram[0x30], c.ram[0x14], c.ram[0x16] = state, new if i == 0 else 0, held
        c.x = 0
        c.call(SYM["Quote_Fall"])
        rows.append((speed(c), yspeed(c), c.sram[QBSW], c.sram[QBCNT]))
    return rows
def booster(held, n=70, y=0x60):
    c = new_cpu(state=0)
    c.ram[0x31] = 2 if held & 0x02 else 1           # facing (MM4's d-pad code sets it)
    air(c, 1, state=0)                              # on the ground: fuel full
    c.ram[0x378] = y                                # (in mid-air: no landing)
    c.call(SYM["Quote_Jump"])
    return c, air(c, n, new=0x80, held=0x80 | held)
c, r = booster(0x01)
check("Booster right: 2.5 px/f ($0280) at once, level flight (no gravity)", r[0][0] == 0x280 and r[0][2] == 1 and {x[1] for x in r[:59]} == {0}, r[:2])
check("Booster: 60 frames of fuel (50 Cave Story frames)", [x[3] for x in r[:2]] == [59, 58] and next(i for i, x in enumerate(r) if x[2] == 0) == 60, [x[3] for x in r[58:62]])
check("Booster right: out of fuel, x speed halves and gravity returns", r[60][0] == 0x140 and r[61][1] < 0, r[59:62])
check("Booster: its sound on starting, then every 4 frames", c.sounds[0] == 0x2A and 14 <= len(c.sounds) <= 17, len(c.sounds))
c, r = booster(0x02)
check("Booster left: -2.5 px/f", r[0][0] == -0x280, hex(r[0][0] & 0xFFFF))
c, r = booster(0x00, n=40, y=0xB0)
check("Booster up (no direction): 2.5 px/f up, no gravity, kept at the top speed", r[0][1] == 0x280 and r[30][1] == 0x280, (r[0], r[30]))
c, r = booster(0x08, n=40, y=0xB0)
check("Booster up (Up held): the same", r[0][1] == 0x280 and r[0][2] == 2)
c, r = booster(0x04, n=21, y=0x20)
check("Booster down: 2.5 px/f down, no force", r[0][1] == -0x280 and r[20][1] == -0x280 and r[0][2] == 3, (r[0], r[20]))
c = new_cpu(state=0); air(c, 1, state=0); c.ram[0x378] = 0x60
c.call(SYM["Quote_Jump"])
r = air(c, 1, new=0x80, held=0x80) + air(c, 1, held=0x80)
c2 = new_cpu(state=0); c2.ram[QFR] = 5; c2.ram[0x30], c2.ram[0x14], c2.ram[0x16] = 0, 0x80, 0x80
c2.x = 0; c2.call(SYM["Quote_Fall"])                # the ground state's own call, this frame
c2.ram[0x30] = 1; c2.ram[0x378] = 0x60; c2.call(SYM["Quote_Jump"]); c2.x = 0; c2.call(SYM["Quote_Fall"])
check("the jump's own A press doesn't boost", c2.sram[QBSW] == 0 and yspeed(c2) > 0x100, (c2.sram[QBSW], hex(yspeed(c2))))
c, r = booster(0x01, n=10)
air(c, 1, state=0)
check("Booster: back on the ground, fuel full again", c.sram[QBCNT] == 60 and c.sram[QBSW] == 0)
c, r = booster(0x00, n=10)
r = air(c, 1, held=0)
check("Booster up: A let go, the up speed halves", r[0][1] < 0x150 and r[0][2] == 0, r[0])

# --- fixed-bank hooks ---
c = CPU()
for x, y, expect_quote in ((0, 0, True), (0, 1, True), (0, 2, False), (5, 0, False)):
    c.x, c.y = x, y
    c.call(SYM["Quote_HProbePtr"])
    p = c.ram[0x5A] | c.ram[0x5B] << 8
    orig = c.rd(0xD808 + y) | c.rd(0xD848 + y) << 8
    want = (SYM["Quote_HSet0"] if y == 0 else SYM["Quote_HSet1"]) if expect_quote else orig
    check(f"wall probe X={x} Y={y} -> {'Quote' if expect_quote else 'MM4'} set", p == want, f"{p:#x}")
c.ram[0x00], c.y, c.ram[0x378] = 0x14, 0, 0x80
c.call(SYM["Quote_OverlapBox"])
check("contact box: height 20->16, width 16->13, centre y+4",
      (c.ram[0], c.ram[1], c.ram[2]) == (0x10, 0x0D, 0x84), (hex(c.ram[0]), hex(c.ram[1]), hex(c.ram[2])))

print(f"\n{'all passed' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
