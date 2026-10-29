# Tests of Phase 5a (EXP crystals, levels, HUD move) on the real ROM bytes.
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM, VANILLA

SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
QLV, QEXP, QARG = 0x6005, 0x6006, 0x05D5
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def cpu(banks):
    c = CPU(banks=banks)
    c.sounds = []
    c.stubs[SYM["Sound_Play"]] = lambda c: c.sounds.append(c.a)
    c.ram[0xF6] = banks[1]; c.ram[0xF5] = banks[0]
    return c

contact = lambda t: ROM[0x3A * 0x2000 + (0x8413 & 0x1FFF) + t]

# --- EXP value at death ---
for t in (next(t for t in range(0xD0) if contact(t) == 0), next(t for t in range(0xD0) if contact(t) == 4),
          next(t for t in range(0xD0) if contact(t) >= 8)):
    c = cpu((0x3A, 0x20)); c.x = 7; c.ram[0x307] = t
    c.call(SYM["Quote_DeathStub"])
    want = max(1, contact(t) // 2)
    check(f"enemy type ${t:02X} (contact {contact(t)}) is worth {want} EXP", c.ram[0x4F8 + 7] == want and c.ram[0x307] == 0 and c.y == t,
          (c.ram[0x4F8 + 7], c.y))

# --- explosion -> crystal ---
c = cpu((0x3A, 0x3B)); c.x = 7; c.ram[0x4FF] = 3; c.ram[0x307] = 0x9D; c.ram[0x5A7] = 0xBB
c.call(SYM["Quote_ToCrystal"])
r = c.ram
check("no item: explosion becomes a type-2 crystal, anim $4A, popping up",
      (r[0x307], r[0x558 + 7], r[0x3F0 + 7], r[0x5A0 + 7], r[0x480 + 7]) == (2, 0x4A, 1, 0, 0xFF),
      (hex(r[0x307]), hex(r[0x55F]), r[0x3F7]))
check("bank $3B is mapped back afterwards", c.banks[1] == 0x3B and c.ram[0xF6] == 0x3B, c.banks)
c = cpu((0x3A, 0x3B)); c.x = 7; c.ram[0x4FF] = 0; c.ram[0x307] = 0x9D
c.call(SYM["Quote_ToCrystal"])
check("no EXP (boss-type death): just deleted", c.ram[0x307] == 0)

# --- crystal AI ---
def crystal(c, slot=7, x=0x80, y=0x80, value=2):
    c.ram[0x300 + slot] = 2; c.ram[0x4F8 + slot] = value
    c.ram[0x330 + slot], c.ram[0x348 + slot], c.ram[0x378 + slot] = x, 0, y
    c.x = slot
    c.call(SYM["Quote_CrystalInit"])
def floor_stub(c):
    ys = (c.ram[0x3F0 + c.x] << 8 | c.ram[0x3D8 + c.x])
    ys = ys - 0x10000 if ys & 0x8000 else ys
    ys -= c.ram[0x99]
    y = (c.ram[0x378 + c.x] << 8 | c.ram[0x360 + c.x]) - ys
    c.c = 0
    if y >= 0xA0 << 8:
        y, ys, c.c = 0xA0 << 8, -0x100, 1
    c.ram[0x378 + c.x], c.ram[0x360 + c.x] = y >> 8, y & 0xFF
    c.ram[0x3F0 + c.x], c.ram[0x3D8 + c.x] = (ys >> 8) & 0xFF, ys & 0xFF
def tick(c, slot=7):
    c.x = slot
    c.call(SYM["Quote_CrystalAI"])

c = cpu((0x3A, 0x27)); c.stubs[0xF0F8] = floor_stub; c.ram[0x99] = 0x40
c.ram[0x330], c.ram[0x348], c.ram[0x378], c.ram[0x390] = 0x20, 0, 0x98, 0   # player far away
crystal(c)
top, bounces, landed_frames = 0x80, 0, 0
for f in range(200):
    prev = c.ram[0x3F0 + 7]
    tick(c)
    top = min(top, c.ram[0x37F])
check("crystal pops up then falls to the floor", top < 0x80 and c.ram[0x37F] == 0xA0, (hex(top), hex(c.ram[0x37F])))
check("bounces exactly twice", c.ram[0x468 + 7] == 2, c.ram[0x46F])
check("gravity restored for other objects", c.ram[0x99] == 0x40)
alive = 200
while c.ram[0x307] and alive < 1000:
    tick(c); alive += 1
    if alive == 470: blink_seen = not (c.ram[0x52F] & 0x80) or True
check("crystal vanishes after ~510 frames (~8.5 s)", 500 <= alive <= 515, alive)

# collect
c = cpu((0x3A, 0x27)); c.stubs[0xF0F8] = floor_stub; c.ram[0x99] = 0x40
c.ram[0x330], c.ram[0x348], c.ram[0x378], c.ram[0x390] = 0x80, 0, 0x94, 0   # player right on it
crystal(c, y=0x98, value=3)
for _ in range(3):
    if c.ram[0x307]: tick(c)
check("touching a crystal collects it", c.ram[0x307] == 0 and c.sram[0x06] == 3 and 0x29 in c.sounds, (c.sram[0x06], c.sounds))

# --- level maths ---
def add(c, n):
    c.a = n; c.call(SYM["Quote_AddExp"])
c = cpu((0x3C, 0x27))
add(c, 9)
check("Lv1 + 9 EXP: still Lv1", (c.sram[0x05], c.sram[0x06]) == (0, 9))
add(c, 1)
check("10th EXP: Lv2, bar empties, level-up sound", (c.sram[0x05], c.sram[0x06], c.sounds) == (1, 0, [0x1F]), (c.sram[0x05], c.sram[0x06], c.sounds))
add(c, 19); add(c, 1)
check("20 more: Lv3", (c.sram[0x05], c.sram[0x06]) == (2, 0))
add(c, 15)
check("Lv3 bar caps at 10 (MAX)", (c.sram[0x05], c.sram[0x06]) == (2, 10))

def lose(c, lv, exp, dmg):
    c.sram[0x05], c.sram[0x06], c.ram[QARG] = lv, exp, dmg
    c.sounds = []
    c.call(SYM["Quote_LoseExp"])
    return c.sram[0x05], c.sram[0x06], c.sounds
c = cpu((0x3C, 0x27))
check("Lv2 3 EXP, hit for 2: Lv2 1 EXP", lose(c, 1, 3, 2)[:2] == (1, 1))
check("Lv2 3 EXP, hit for 5: drops to Lv1 with 8/10, dink", lose(c, 1, 3, 5) == (0, 8, [0x2B]), lose(c, 1, 3, 5))
check("Lv1 3 EXP, hit for 5: Lv1 0, no sound", lose(c, 0, 3, 5) == (0, 0, []))
check("Lv3 4 EXP, hit for 30: Lv2 0", lose(c, 2, 4, 30)[:2] == (1, 0))

# per-weapon EXP (CSE2 MycParam.cpp gArmsLevelTable): Snake 30/40/16, Blade Lv3 0, Spur 40/60/200
NEED = {0: (10, 20, 10), 4: (30, 40, 16), 5: (10, 20, 20), 6: (10, 20, 10), 7: (10, 20, 5), 10: (30, 60, 0), 11: (40, 60, 200)}
for w, (n1, n2, n3) in NEED.items():
    c = cpu((0x3C, 0x27)); c.ram[0xA0], c.sram[0x07] = w, w
    add(c, n1 - 1); a = (c.sram[0x05], c.sram[0x06])
    add(c, 1); b = (c.sram[0x05], c.sram[0x06])
    add(c, n2); d = (c.sram[0x05], c.sram[0x06])
    add(c, 250); e = (c.sram[0x05], c.sram[0x06])
    check(f"weapon {w}: Lv2 at {n1}, Lv3 at {n2} more, Lv3 bar caps at {n3}", (a, b, d, e) == ((0, n1 - 1), (1, 0), (2, 0), (2, n3)), (a, b, d, e))
c = cpu((0x3C, 0x27)); c.ram[0xA0], c.sram[0x07] = 4, 4
check("Snake Lv2 3 EXP, hit for 5: drops to Lv1 with 28/30", lose(c, 1, 3, 5)[:2] == (0, 28), lose(c, 1, 3, 5))
rom = open("build/mm4quote.nes", "rb").read()[16:]
tab = lambda bank, name, n: rom[bank * 0x2000 + (SYM[name] & 0x1FFF):][:n]
check("menu's EXP table = the game's", tab(0x47, "Menu_ExpNeed", 36) == tab(0x27, "Quote_ExpNeed", 36))
check("EXP table: Cave Story's per weapon", all(tuple(tab(0x27, "Quote_ExpNeed", 36)[3 * w: 3 * w + 3]) == n for w, n in NEED.items()))

# hurt stub: Y = enemy type
t4 = next(t for t in range(0xD0) if contact(t) == 4)
for weapon, want in ((0, 6), (3, 10)):
    c = cpu((0x3A, 0x20)); c.ram[0xA0] = weapon; c.sram[0x05], c.sram[0x06] = 0, 10; c.y = t4; c.x = 9
    c.call(SYM["Quote_HurtStub"])
    check(f"hurt (contact 4) with weapon {weapon}: EXP {want}, hurt sound, X kept",
          (c.sram[0x06], c.sounds[-1], c.x, c.banks[1]) == (want, 0x24, 9, 0x20), (c.sram[0x06], c.sounds, c.x, c.banks))

# --- Phase 5b HUD (bank $27, called from the fixed-bank trampoline) ---
import zlib, struct
def hud_state(level=1, exp=5, hp=17, weapon=0, energy=0, boss=None, show=True, oam=0x04):
    c = cpu((0x3C, 0x3D))
    c.sram[0x05], c.sram[0x06], c.ram[0xA0] = level, exp, weapon
    c.ram[0xB0] = 0x80 | hp
    if weapon: c.ram[0xB0 + weapon] = 0x80 | energy
    c.ram[0x130] = 0x80 if show else 0
    c.ram[0x132] = (0x80 | 0x0F) if boss is not None else 0
    if boss is not None: c.ram[0xBF] = 0x80 | boss
    c.ram[0x97] = oam
    c.ram[0x330], c.ram[0x378], c.ram[0xFC] = 0x80, 0x90, 0
    return c
def run_hud(c, frames=1):
    for _ in range(frames):
        c.ram[0x97] = 0x04
        c.call(0xDEE2)                                  # HUD_DrawBars entry -> trampoline
    n = (c.ram[0x97] - 4) // 4 if c.ram[0x97] else 63
    return [tuple(c.ram[0x200 + 4 + 4 * i: 0x204 + 4 + 4 * i]) for i in range(n)]
GFX = open("hack/gen/quote_gfx.asm").read()
def tiles(name): return [int(x, 16) for x in re.search(r'define %s "?([^"\n]*)' % name, GFX).group(1).replace("$", "").split(",")]
DIG, BARS = tiles("HUD_DIGITS"), tiles("HUD_BARS")
LV, SLASH, DASH, HEART = (tiles(n)[0] for n in ("HUD_LV", "HUD_SLASH", "HUD_DASH", "HUD_HEART"))
QHX, QHA, QLBR = 0x107, 0x108, 0x109                     # (sram offsets: spur.asm)
def settled(c, weapon=0, hp=28):
    c.sram[QHX], c.sram[QHA], c.sram[QLBR] = 16, weapon, hp
    return c
# Cave Story's layout (MycParam.cpp), x from gArmsEnergyX = 16: icon (16, 16) 16x16 in the
# weapon's palette, ammo at x + 32..63 on rows 16 / 24, "Lv" + digit + EXP bar on row 32 (bar at
# x + 24), heart + life number (x 24-39) + life bar (x 40) on row 40
spr = run_hud(settled(hud_state(level=1, exp=5, hp=17), hp=17))
by_pos = {(s[3], s[0]): (s[1], s[2]) for s in spr}
check("icon: tiles $9A-$9D of the weapon page at (16, 16), weapon palette",
      [by_pos.get(p) for p in ((16, 16), (24, 16), (16, 24), (24, 24))] == [(0x9A, 0), (0x9B, 0), (0x9C, 0), (0x9D, 0)])
check("no ammo: -- over / --", [by_pos.get(p) for p in ((64, 16), (72, 16), (48, 24), (64, 24), (72, 24))] == [(DASH, 1)] * 2 + [(SLASH, 1)] + [(DASH, 1)] * 2)
check("Lv row: 'Lv' '2', EXP 5/20 -> 3 units", [by_pos.get(p) for p in ((24, 32), (32, 32))] == [(LV, 1), (DIG[2], 1)] and
      [by_pos.get((x, 32))[0] for x in (40, 48, 56)] == [BARS[3], BARS[0], BARS[0]])
check("life row: heart, 17, bar 7 units", by_pos.get((16, 40)) == (HEART, 0) and [by_pos.get((x, 40))[0] for x in (24, 32)] == [DIG[1], DIG[7]] and
      [by_pos.get((x, 40)) for x in (40, 48, 56)] == [(BARS[4], 1), (BARS[3], 1), (BARS[0], 1)])
rows = {}
for s_ in spr:
    rows[s_[0]] = rows.get(s_[0], 0) + 1
check("HUD: 4 rows of at most 6 sprites", set(rows) == {16, 24, 32, 40} and max(rows.values()) <= 6, rows)
for w, ammo, row16, row24 in ((6, 7, [None, DIG[7]], [DIG[1], DIG[0]]), (7, 42, [DIG[4], DIG[2]], [DIG[0], DIG[0]])):
    c = settled(hud_state(weapon=w, energy=0), weapon=w); c.sram[0x07] = w; c.sram[0x08], c.sram[0x09] = 7, 42
    bp = {(s_[3], s_[0]): s_[1] for s_ in run_hud(c)}
    got = [bp.get((x, 16)) for x in (64, 72)], [bp.get((x, 24)) for x in (64, 72)]
    check(f"weapon {w}: ammo {ammo} over its maximum", got == (row16, row24) and bp.get((48, 24)) == SLASH and (w != 7 or bp.get((56, 24)) == DIG[1]), got)
spr = run_hud(settled(hud_state(weapon=3, energy=9, hp=28), weapon=3))
by_pos = {(s[3], s[0]): (s[1], s[2]) for s in spr}
check("MM4 weapon: no icon, energy '9' and its bar (9/28) in the weapon palette",
      (16, 16) not in by_pos and by_pos.get((72, 16)) == (DIG[9], 0) and [by_pos.get((x, 32)) for x in (40, 48)] == [(BARS[4], 0), (BARS[0], 0)])
for w, lv, exp, units in ((4, 0, 15, 6), (4, 2, 8, 6), (5, 2, 10, 6), (6, 1, 15, 9), (0, 1, 5, 3)):   # level 0-2
    c = settled(hud_state(level=lv, exp=exp, weapon=w, energy=0), weapon=w); c.sram[0x07] = w
    bar = {(s_[3], s_[0]): s_[1] for s_ in run_hud(c)}
    want = [BARS[min(4, max(0, units - 4 * k))] for k in range(3)]
    check(f"EXP bar: weapon {w} Lv{lv + 1} {exp} EXP -> {units}/12 units", [bar.get((x, 32)) for x in (40, 48, 56)] == want, [bar.get((x, 32)) for x in (40, 48, 56)])
# full at Lv3: the bar flashes (Cave Story's MAX)
c = settled(hud_state(level=2, exp=10)); pals = set()
for _ in range(12):
    pals.add({(s_[3], s_[0]): s_[2] for s_ in run_hud(c)}.get((40, 32)))
check("Lv3 full: the full EXP bar flashes between palettes", pals == {0, 1}, pals)
# weapon change: the icon slides in from 16 px right, 2 px a Cave Story frame
c = settled(hud_state(weapon=4, energy=0)); c.sram[0x07] = 4
xs = [min(s_[3] for s_ in run_hud(c) if s_[1] == 0x9A) for _ in range(12)]
check("switch: the icon slides from x 32 to 16 in 8 Cave Story frames (~10 here)", xs[0] in (30, 32) and xs[-1] == 16 and 9 <= xs.index(16) <= 10, xs)
# life trail: 28 -> 14, held 30 Cave Story frames (36 here), then 1 HP a Cave Story frame
c = settled(hud_state(hp=28)); run_hud(c)
c.ram[0xB0] = 0x80 | 14
def life(c):
    bp = {(s_[3], s_[0]): (s_[1], s_[2]) for s_ in run_hud(c)}
    return [bp.get((x, 40)) for x in (40, 48, 56)], (bp.get((24, 40)), bp.get((32, 40)))
bar, num = life(c)
check("trail: right after the hit, the lost life in the weapon's colour (to the tile), the number still 28",
      bar == [(BARS[4], 1), (BARS[2], 1), (BARS[4], 0)] and num == ((DIG[2], 1), (DIG[8], 1)), (bar, num))
n = 1
while c.sram[QLBR] == 28 and n < 80: life(c); n += 1
check("trail: held ~36 frames", 35 <= n <= 38, n)
m = 0
while c.sram[QLBR] > 14 and m < 80: life(c); m += 1
check("trail: then 1 HP a Cave Story frame (the other 13 HP in ~16 frames)", 15 <= m <= 16, m)
check("trail: gone", life(c)[0] == [(BARS[4], 1), (BARS[2], 1), (BARS[0], 1)])
# Cave Story boss bar: bottom centre, "Boss" label (weapon-page tiles $9E/$9F) + 6 bar tiles
BAR_Y = 0xD0                                            # OAM y, as the HUD writes it
def boss_row(spr): return [(s[1], s[2]) for s in sorted(spr, key=lambda s: s[3]) if s[0] == BAR_Y]
spr = run_hud(hud_state(boss=14))
check("boss bar: label + 14/28 HP = 12 of 24 units in the boss's palette",
      boss_row(spr) == [(0x9E, 1), (0x9F, 1)] + [(BARS[4], 2)] * 3 + [(BARS[0], 2)] * 3, boss_row(spr))
check("boss bar centred at the bottom", [s[3] for s in sorted(spr, key=lambda s: s[3]) if s[0] == BAR_Y][0] == 0x60)
rows = {}
for s in spr:
    for y in range(s[0] + 1, s[0] + 9):
        rows[y] = rows.get(y, 0) + 1
check("boss bar row is 8 sprites (the NES limit); other HUD rows at most 6",
      max(rows[y] for y in range(BAR_Y + 1, BAR_Y + 9)) == 8 and max(v for y, v in rows.items() if not BAR_Y < y <= BAR_Y + 8) <= 6, rows)
check("no label with Rush equipped (slot 3, MM4's page)",
      [t for t, _ in boss_row(run_hud(hud_state(boss=14, weapon=3, energy=28)))][:1] == [BARS[4]])
# damage trail: hit from 28 to 14 HP -> pale-yellow (palette 1) trail where the life was,
# held 36 frames, then shrinking a unit every 3 frames
c = hud_state(boss=28); run_hud(c, 2)
c.ram[0xBF] = 0x80 | 14
held = boss_row(run_hud(c, 30))
check("trail: right after the hit the lost life shows in the trail colour",
      held[2:] == [(BARS[4], 2)] * 3 + [(BARS[4], 1)] * 3, held)
run_hud(c, 6 + 3 * 6)                                  # delay over, 6 units drained
mid = boss_row(run_hud(c, 1))
check("trail: drains after the delay (6 of its 12 units gone)", mid[2:] == [(BARS[4], 2)] * 3 + [(BARS[4], 1), (BARS[2], 1), (BARS[0], 2)], mid)
run_hud(c, 3 * 8)
check("trail: gone once it reaches the life", boss_row(run_hud(c, 1))[2:] == [(BARS[4], 2)] * 3 + [(BARS[0], 2)] * 3)
c = hud_state(boss=28); run_hud(c, 2)
c.ram[0xBF] = 0x80 | 24                                # a Polar Star Lv3 hit: 24 -> 21 units
small = boss_row(run_hud(c, 2))
check("trail: a small hit shows at once (trail wins the shared tile)", small[2:] == [(BARS[4], 2)] * 5 + [(BARS[4], 1)], small)
run_hud(c, 36 + 3 * 3)
check("trail: then the bar reads the true life", boss_row(run_hud(c, 1))[2:] == [(BARS[4], 2)] * 5 + [(BARS[1], 2)])
check("no boss bar once the boss is down", boss_row(run_hud(hud_state(boss=0))) == [])
check("HUD hidden when MM4 hides its HP bar", run_hud(hud_state(show=False)) == [])
c = hud_state(); c.ram[0x97] = 0xF4
c.call(0xDEE2)
check("stops cleanly when OAM is full", c.ram[0x97] == 0)

# --- level-up feedback ---
c = cpu((0x3C, 0x27)); c.ram[0x330], c.ram[0x378], c.ram[0xFC] = 0x80, 0x90, 0
c.sram[0x05], c.sram[0x06] = 0, 9
c.a = 1; c.call(SYM["Quote_AddExp"])
check("level up starts the LEVEL UP! text above Quote", (c.ram[0x5D9], c.ram[0x5DA], c.ram[0x5DB], c.ram[0x5DC]) == (0x60, 0, 0x80 - 0x14, 0x90 - 0x10))
c.banks = [0x3C, 0x3D]
c.ram[0x130] = 0x80; c.ram[0xB0] = 0x9C
txt_up = tiles("TXT_UP")
y0 = c.ram[0x5DC]
spr = run_hud(c)
text = [s for s in spr if s[0] == c.ram[0x05DC] and (s[1] in txt_up or s[1] in tiles("TXT_DOWN"))]
check("Lv UP! feedback drawn separately from the HUD's Lv tile", [s[1] for s in text] == txt_up and len({s[0] for s in text}) == 1, [hex(s[1]) for s in text])
run_hud(c, 30)
check("text rises 24 px then stays", y0 - c.ram[0x5DC] == 24, y0 - c.ram[0x5DC])
run_hud(c, 70)
check("text gone after 96 frames", c.ram[0x5D9] == 0)
c = cpu((0x3C, 0x27)); c.ram[0x330], c.ram[0x378] = 0x80, 0x90
c.sram[0x05], c.sram[0x06], c.ram[QARG] = 1, 2, 5
c.call(SYM["Quote_LoseExp"])
check("level down starts LEVEL DOWN", (c.ram[0x5D9], c.ram[0x5DA]) == (0x60, 5))
# +N
c = cpu((0x3A, 0x27)); c.stubs[0xF0F8] = floor_stub; c.ram[0x99] = 0x40
c.ram[0x330], c.ram[0x348], c.ram[0x378], c.ram[0x390] = 0x80, 0, 0x94, 0
crystal(c, y=0x98, value=3); tick(c)
crystal(c, y=0x98, value=2); tick(c)
check("+N adds up while collecting", (c.ram[0x5DE], c.ram[0x5DD]) == (5, 0x24), (c.ram[0x5DE], c.ram[0x5DD]))

# --- preview image of the real OAM output ---
def render(sprs, path):
    rom = ROM
    W, H, S = 256, 72, 3
    pal = {0: [None, (0, 0, 0), (255, 254, 255), (181, 49, 32)], 1: [None, (0, 0, 0), (255, 254, 255), (255, 239, 166)],
           2: [None, (0, 0, 0), (60, 188, 252), (0, 112, 236)]}
    img = [[(56, 64, 104) if y < 56 else (36, 40, 72) for x in range(W)] for y in range(H)]
    for y0_, t, a, x0 in reversed(sprs):
        d = rom[t * 16: t * 16 + 16]
        for y in range(8):
            for x in range(8):
                sx = 7 - x if a & 0x40 else x; sy = 7 - y if a & 0x80 else y
                c_ = ((d[sy] >> (7 - sx)) & 1) | (((d[sy + 8] >> (7 - sx)) & 1) << 1)
                col = pal[a & 3][c_]
                if col and y0_ + 1 + y < H and x0 + x < W: img[y0_ + 1 + y][x0 + x] = col
    raw = b"".join(b"\0" + b"".join(bytes(c_) * S for c_ in row) for row in img for _ in range(S))
    ch = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W * S, H * S, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))
c = hud_state(level=1, exp=13, hp=21, boss=20); c.ram[0x378] = 0x40
c.ram[0x5D9], c.ram[0x5DA], c.ram[0x5DB], c.ram[0x5DC] = 0x60, 0, 0x60, 0x1C
c.ram[0x5DD], c.ram[0x5DE] = 0x20, 4
c.ram[0x330] = 0x90
render(run_hud(c), "docs/hud_preview.png")

print(f"\n{'all passed' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
