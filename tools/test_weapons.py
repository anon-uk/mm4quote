# Tests of the Phase 8 weapon routines on the real ROM bytes (tools/cpu6502.py).
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM

SYM = {m.group(2): int(m.group(1), 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}
QLV = 0x6005
BOSSES = {"ring": 0x75, "dive": 0x7C, "skull": 0x71, "pharaoh": 0x84,
          "bright": 0x8B, "toad": 0x8D, "drill": 0x7E, "dust": 0x79}
# $A0 of the Cave Story weapons (hack/weapons.asm) and CSE2 Bullet.cpp gBulTbl damage, Lv1-3
# (Missile: its explosion)
CS = {0: (1, 2, 4), 4: (4, 6, 8), 5: (2, 3, 3), 6: (1, 1, 1), 7: (1, 2, 2), 10: (15, 6, 1), 11: (4, 8, 12)}
SLOTS = [0, 4, 5, 6, 7, 10, 11]
MM4 = [1, 2, 3, 12, 13]                       # Rush Coil / Marine / Jet, Wire, Balloon
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def buster(t): return ROM[0x20 * 0x2000 + 0x1700 + t]

def hit(weapon, lv, etype, anim=0x68, ram={}):
    """the shot in slot 2 (anim: the Missile Launcher's explosion by default) hits"""
    c = CPU(banks=(0x3A, 0x20))
    for a, v in ram.items(): c.ram[a] = v
    c.ram[0xF5], c.ram[0xF6] = 0x3A, 0x20         # what Obj_UpdateAll has mapped
    c.ram[0xA0], c.sram[QLV - 0x6000], c.y, c.x = weapon, lv, etype, 0x17
    c.ram[0x10], c.ram[0x558 + 2] = 2, anim
    c.call(SYM["Quote_ShotDamage"])
    return c

# every weapon reads the buster's damage table; Rush/Wire/Balloon keep their own
banks = []
for w in range(14):
    c = CPU(banks=(0x3A, 0x20)); c.ram[0x11] = w
    c.call(SYM["Quote_DamageBank"]); banks.append(c.a)
check("the buster and boss slots 4-11 use the buster's damage table", [banks[w] for w in [0] + list(range(4, 12))] == [0x20] * 9, [hex(b) for b in banks])
check("Rush, Wire and Balloon keep their tables", [banks[w] for w in MM4] == [0x20 + w for w in MM4], [hex(b) for b in banks])

# No weaknesses on the four retained bosses. Cut boss types now represent
# Misery's nonshootable attacks, so they must not be treated as live bosses.
for w, dmg in CS.items():
    for lv in range(3):
        spur = {"anim": 0xBB + 2 * lv, "ram": {0x482: 4 * (lv + 1)}} if w == 11 else {}   # the Spur: its laser, level 1-3
        got = {b: hit(w, lv, BOSSES[b], **spur).ram[0x12] for b in ("toad","drill","pharaoh","skull")}
        want = dmg[lv] * buster(BOSSES["toad"])
        check(f"weapon {w} Lv{lv + 1}: {want} damage to every boss", set(got.values()) == {want}, got)
        check(f"weapon {w} Lv{lv+1}: Misery's orb/ball/bolt/block pass shots through",
              all(hit(w,lv,t,**spur).ram[0x12]==0 for t in (0x8B,0x8C,0x76,0x7C,0x7D)))

for anim in (0x59, 0x5D, 0x60):
    c = hit(6, 1, BOSSES["toad"], anim)
    check(f"the missile itself (anim ${anim:02X}) does no damage: it explodes", c.ram[0x12] == 0 and c.z == 1, c.ram[0x12])
c = hit(4, 2, BOSSES["toad"])
check("result returned in A with X kept", c.a == c.ram[0x12] and c.x == 0x17 and c.z == 0, (c.a, c.x))
check("MM4's buster table only says hurt (1) or bounce (0)",
      {buster(t) for t in range(256)} == {0, 1})
zero = next(t for t in range(256) if buster(t) == 0)
c = hit(5, 0, zero)
check("can't-be-hurt enemies stay 0 (shot bounces)", c.ram[0x12] == 0 and c.z == 1)
c = hit(12, 0, BOSSES["ring"])
check("non-Cave-Story weapons keep MM4's value", c.ram[0x12] == buster(BOSSES["ring"]), c.ram[0x12])
c = hit(1, 2, BOSSES["ring"])
check("Rush slots aren't scaled", c.ram[0x12] == buster(BOSSES["ring"]), c.ram[0x12])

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
check("Cave Story weapons vanish instead of bouncing off", all(skip[w] for w in [0] + list(range(4, 12))), skip)
check("Rush/Wire still bounce, Balloon as before", [skip[w] for w in MM4] == [0, 0, 0, 0, 1], skip)

# Quote_PageBank/Src = what MM4's graphics sets $30-$3B load into PPU $1900, seen from $8000
def gfx_set(n):
    r = lambda a: ROM[0x28 * 0x2000 + (a & 0x1FFF)]
    p = r(0xB800 + n) | r(0xB870 + n) << 8
    bank, pages, src, ppu = (r(p + 1 + k) for k in range(4))
    return (bank + 1, src - 0x20) if src >= 0xA0 else (bank, src)
want = [gfx_set(0x30 + w) for w in range(12)]
want[2] = (0, 0x8A)                                     # Rush Jet is not streamed; its graphics set is Balrog's
got = [(ROM[0x27 * 0x2000 + (SYM["Quote_PageBank"] & 0x1FFF) + 2 * w], ROM[0x27 * 0x2000 + (SYM["Quote_PageSrc"] & 0x1FFF) + 2 * w]) for w in range(12)]
check("Rush Coil / Marine's graphics sets are MM4's; Rush Jet's ($32) is Balrog's page", [gfx_set(0x31 + k) for k in range(3)] == [(0, 0x89), (0x48, 0x8B), (0, 0x8B)],
      [gfx_set(0x31 + k) for k in range(3)])

# Rush Coil / Jet / Marine ($A0 1-3) retain their native MM4 fire routines.
VAN = open("build/vanilla.nes", "rb").read()[16:]
b3c = lambda rom, a: rom[0x3C * 0x2000 + (a & 0x1FFF)]
fire = lambda rom, w: b3c(rom, 0x91EB + w) | b3c(rom, 0x91F9 + w) << 8
check("Rush fires as in MM4", [fire(ROM, w) for w in (1, 2, 3)] == [fire(VAN, w) for w in (1, 2, 3)] == [0x8DD5] * 3)
check("weapons 4-6 fire through the Cave Story trampoline", fire(ROM, 4) == fire(ROM, 5) == fire(ROM, 6) == SYM["Quote_CSFireTramp"])
check("Rush's hit-test counts are MM4's, Coil / Marine's palettes too; Jet's is Balrog's (0F 30 27)",
      ROM[0x3F * 0x2000 + 0x1ABF: 0x3F * 0x2000 + 0x1AC2] == VAN[0x3F * 0x2000 + 0x1ABF: 0x3F * 0x2000 + 0x1AC2] and
      ROM[0x3C * 0x2000 + 0x1B08: 0x3C * 0x2000 + 0x1B0C] == VAN[0x3C * 0x2000 + 0x1B08: 0x3C * 0x2000 + 0x1B0C] and
      ROM[0x3C * 0x2000 + 0x1B10: 0x3C * 0x2000 + 0x1B14] == VAN[0x3C * 0x2000 + 0x1B10: 0x3C * 0x2000 + 0x1B14] and
      ROM[0x3C * 0x2000 + 0x1B0C: 0x3C * 0x2000 + 0x1B0F] == bytes([0x0F, 0x30, 0x27]))
check("weapon 5's Up+B anim special is off (CMP #$05 -> CMP #$FF, opcode kept)",
      (b3c(ROM, 0x82B1), b3c(ROM, 0x82B2), b3c(VAN, 0x82B2)) == (0xC9, 0xFF, 0x05))
check("Cave Story slots 4-6 hit-test slots 1-4", ROM[0x3F * 0x2000 + 0x1AC2: 0x3F * 0x2000 + 0x1AC5] == bytes([4, 4, 4]))
check("weapon tile page table matches MM4's graphics sets", got == want, [(hex(a), hex(b)) for a, b in got])

# Down+A quick switch: next owned weapon among 0 and 4-11, wrapping; Rush etc. left alone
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
    a = switch(a, set(range(1, 14)) - {8, 9}).ram[0xA0]; seq.append(a)
check("Down+A cycles Polar Star -> 4 ... 11 -> Polar Star, past Rush and the empty slots",
      seq == [4, 5, 6, 7, 10, 11, 0, 4, 5, 6], seq)
check("weapons Quote doesn't own are skipped", switch(4, {7}).ram[0xA0] == 7 and switch(7, {7}).ram[0xA0] == 0)
check("not from Rush/Wire/Balloon", all(switch(w, set(range(1, 14))).ram[0xA0] == w for w in MM4))
c = switch(0, set(range(1, 14)))
pal = bytes(ROM[0x3C * 0x2000 + 0x1B04 + 16: 0x3C * 0x2000 + 0x1B04 + 19])
c.stubs[SYM["Obj_Delete"]] = lambda c: c.ram.__setitem__(0x300 + c.x, 0)
def objs_after(a0):
    c = CPU(banks=(0x3C, 0x27)); c.ram[0xA0] = a0
    for w in range(1, 12): c.ram[0xB0 + w] = 0x9C
    for k in range(1, 5): c.ram[0x300 + k] = 0x02
    c.stubs[SYM["Sound_Play"]] = lambda c: None
    c.stubs[SYM["Quote_SyncWeapon"]] = lambda c: None
    c.stubs[SYM["Obj_Delete"]] = lambda c: c.ram.__setitem__(0x300 + c.x, 0)
    c.call(SYM["Quote_QuickSwitch"])
    return list(c.ram[0x301:0x305])
check("switching away from an MM4 weapon clears slots 1-4, as MM4's menu", objs_after(8) == [0, 0, 0, 0], objs_after(8))
check("Cave Story weapons' bullets keep flying", objs_after(4) == [2, 2, 2, 2] and objs_after(5) == [2, 2, 2, 2])
check("switch loads the weapon's palette and asks for its tiles",
      bytes(c.ram[0x611:0x614]) == pal and bytes(c.ram[0x631:0x634]) == pal and c.ram[0x5E2] == 0xFF and c.x == 0)

# --- Missile Launcher ($A0 = 6, hack/missile.asm): Cave Story's numbers at 60 fps ---
AMMO, QARG = 0x6008, 0x5D5
def mcpu(lv, ammo=10):
    c = CPU(banks=(0x46, 0x27))
    c.ram[0xA0], c.sram[QLV - 0x6000], c.sram[0x07], c.sram[AMMO - 0x6000] = 6, lv, 6, ammo
    c.sram[0x30 + 6] = lv
    c.ram[0x330], c.ram[0x348], c.ram[0x378], c.ram[0x31], c.ram[0x30] = 0x40, 0, 0x80, 1, 0
    c.ram[0xB6] = 0x9C
    c.sounds = []
    c.stubs[SYM["Sound_Play"]] = lambda c: c.sounds.append(c.a)
    for t in ("Terrain_ProbeHorizontal", "Terrain_ProbeVertical"):
        c.stubs[SYM[t]] = lambda c: c.ram.__setitem__(0x10, 0)      # open air
    return c
def fire(c, held=0):
    c.ram[0x14], c.ram[0x16], c.x, c.ram[0x5FD] = 0x40, 0x40 | held, 0, 0     # (cooldown over)
    c.call(SYM["Quote_MissileFire"])
def missiles(c, anims=range(0x59, 0x61)):
    return [s for s in range(1, 5) if c.ram[0x300 + s] and c.ram[0x558 + s] in anims]
def ai(c, s):
    c.x = s
    c.call(SYM["Quote_MissileAI"])
for lv in range(3):
    c = mcpu(lv); fire(c)
    got = missiles(c)
    check(f"missile Lv{lv + 1}: B fires {3 if lv == 2 else 1}, 1 ammo used",
          len(got) == (3 if lv == 2 else 1) and c.sram[AMMO - 0x6000] == 9 and 0x21 in c.sounds, (got, c.sram[AMMO - 0x6000]))
    fire(c); fire(c)
    check(f"missile Lv{lv + 1}: at most {[1, 2, 4][lv]} out" + (" (Lv3: a 2nd volley while 3 are out, as Cave Story, in the 4 slots)" if lv == 2 else ""),
          len(missiles(c)) == [1, 2, 4][lv], len(missiles(c)))
# Lv1 flight forward: +0x80/512 px/f^2 x 25/36 = $2C/256, at most 0xA00 x 5/6 = $042B; life 50 x 6/5
c = mcpu(0); fire(c); s = missiles(c)[0]
x0 = (c.ram[0x348 + s] << 16) | (c.ram[0x330 + s] << 8) | c.ram[0x318 + s]
v, x, ok, frames = 0, x0, True, 0
while c.ram[0x300 + s]:
    c.ram[0x348 + s], c.ram[0x330 + s] = 0, 0x40     # kept on screen (only the speed is checked)
    x = (0 << 16) | (0x40 << 8) | c.ram[0x318 + s]
    ai(c, s); frames += 1
    if not c.ram[0x300 + s]: break
    v = min(v + 0x2C, 0x042B)
    sp = c.ram[0x3C0 + s] << 8 | c.ram[0x3A8 + s]
    pos = (c.ram[0x348 + s] << 16) | (c.ram[0x330 + s] << 8) | c.ram[0x318 + s]
    ok &= sp == v and pos == x + v and c.ram[0x3D8 + s] == c.ram[0x3F0 + s] == 0
check("missile Lv1: speeds up $2C/256 px/f^2 to $042B, moving by it, straight", ok, (hex(v), hex(sp)))
check("missile Lv1: 60 frames, then gone without exploding", frames == 61 and not missiles(c, range(0x68, 0x6A)), frames)
for lv, life in ((1, 84), (2, 108)):
    c = mcpu(lv); fire(c); s = missiles(c)[0]; frames = 0
    while c.ram[0x300 + s] and frames < 200:
        c.ram[0x348 + s], c.ram[0x330 + s], c.ram[0x378 + s] = 0, 0x80, 0x80
        ai(c, s); frames += 1
    check(f"missile Lv{lv + 1}: {life} frames", frames == life + 1, frames)
# Lv3 volley: Shoot.cpp offsets (facing right: (+6,+1), (0,-8), (-4,-1) from Quote's centre,
# 4 px below MM4's origin), the three accelerations in turn, drifting away from the centre line
c = mcpu(2); fire(c)
spots = sorted(((c.ram[0x330 + s] - 0x40, c.ram[0x378 + s] - 0x84, c.ram[0x4C8 + s], c.ram[0x3F0 + s] >> 7) for s in missiles(c)))
check("missile Lv3: three from Shoot.cpp's spots", [(dx, dy) for dx, dy, _, _ in spots] == [(-4, -1), (0, -8), (6, 1)], spots)
check("missile Lv3: accelerations 0x80, 0x40, 0x33 x 25/36 in turn", sorted(a for _, _, a, _ in spots) == [0x12, 0x16, 0x2C], spots)
check("missile Lv3: drifts away from Quote's centre line (below: down)", [up for _, _, _, up in spots] == [1, 1, 0], spots)
# up / down (down only in the air)
c = mcpu(0); fire(c, held=0x08); s = missiles(c)[0]
check("missile up: from (+1,-8), anim up", (c.ram[0x330 + s] - 0x40, c.ram[0x378 + s] - 0x84, c.ram[0x558 + s]) == (1, -8, 0x5A))
c = mcpu(1); c.ram[0x30] = 1; fire(c, held=0x04); s = missiles(c)[0]
check("missile down (in the air): from (+1,+8), fat Lv2 anim down", (c.ram[0x330 + s] - 0x40, c.ram[0x378 + s] - 0x84, c.ram[0x558 + s]) == (1, 8, 0x60))
# out of ammo: Cave Story's click, nothing fired
c = mcpu(0, ammo=0); fire(c)
check("missile: no ammo, no missile (a click)", missiles(c) == [] and c.sounds == [0x29], c.sounds)
# a wall ahead: explodes there
c = mcpu(0); fire(c); s = missiles(c)[0]
c.stubs[SYM["Terrain_ProbeHorizontal"]] = lambda c: c.ram.__setitem__(0x10, 0x10)
ai(c, s)
check("missile: a wall ahead -> explosion", c.ram[0x558 + s] == 0x68 and c.ram[0x450 + s] == 100 and c.ram[0x408 + s] == 3)
# explosion: Cave Story frames 11/16/6 = 13/19/7 here; smoke 2 per 3rd Cave Story frame
for lv, want, puffs in ((0, 13, 8), (1, 19, 12), (2, 7, 4)):
    c = mcpu(lv); fire(c); s = missiles(c)[0]
    c.y = s; c.x = 0x17; c.call(SYM["Quote_MisBoom"])
    frames, hits = 0, 0
    while c.ram[0x300 + s] and frames < 40:
        ai(c, s); frames += 1
        hits += c.ram[0x300 + s] != 0 and c.ram[0x528 + s] >> 7
    smoke = [k for k in range(8, 24) if c.ram[0x300 + k] == 2 and 0x64 <= c.ram[0x558 + k] <= 0x69]
    check(f"explosion Lv{lv + 1}: {want} frames, {puffs} smoke puffs", (frames, len(smoke)) == (want, puffs), (frames, len(smoke)))
    check(f"explosion Lv{lv + 1}: can hurt on 5 of every 6 frames (Cave Story's)", hits == want - 1 - (want - 1) // 6, hits)
# pickups: weapon energy = missiles with a Cave Story weapon equipped (3 large, 1 small, at most 10)
def pickup(a0, kind, ammo):
    c = mcpu(0, ammo); c.ram[0xA0], c.ram[QARG] = a0, kind
    c.call(SYM["Quote_MisPickup"]); return c.ram[0x0F], c.sram[AMMO - 0x6000]
check("pickup: large capsule = 3 missiles, small = 1, at most 10, any Cave Story weapon",
      [pickup(0, 0x1C, 2), pickup(6, 0x1D, 2), pickup(4, 0x1C, 9)] == [(1, 5), (1, 3), (1, 10)])
check("pickup: with Rush/Wire/Balloon equipped MM4 refills them", [pickup(w, 0x1C, 2) for w in (1, 12)] == [(0, 2), (0, 2)])

# --- Bubbler ($A0 = 7, hack/bubbler.asm) ---
BAMMO = 0x6009
def bcpu(lv, ammo=100):
    c = mcpu(lv); c.ram[0xA0], c.sram[0x07], c.sram[BAMMO - 0x6000] = 7, 7, ammo
    c.sram[0x30 + 7] = lv
    c.stubs[SYM["Obj_Delete"]] = lambda c: c.ram.__setitem__(0x300 + c.x, 0)
    return c
def bframe(c, new=0, held=0):
    """one frame of Player_FireWeapon with the Bubbler"""
    c.ram[0x14], c.ram[0x16], c.x = new, held, 0
    c.call(SYM["Quote_BubFire"])
    c.ram[0x5FD] = max(0, c.ram[0x5FD] - 1)          # (the HUD's cooldown count)
def bubbles(c, anims=range(0x6A, 0x6D)): return missiles(c, anims)
def bai(c, s):
    c.x = s; c.call(SYM["Quote_BubAI"])
# Lv1: one per press, at most 4, 1 ammo each
c = bcpu(0)
for k in range(6):
    bframe(c, new=0x40, held=0x40)
    for _ in range(5): bframe(c)
check("Bubbler Lv1: one per press, at most 4 out, 1 ammo each", (len(bubbles(c)), c.sram[BAMMO - 0x6000]) == (4, 96), (len(bubbles(c)), c.sram[BAMMO - 0x6000]))
# Lv1 recharge: +1 every 21 Cave Story frames (25.2 here) while B isn't pressed (and fewer than 4 out)
c = bcpu(0, ammo=50)
for _ in range(252): bframe(c)
check("Bubbler Lv1: +1 ammo every 21 Cave Story frames (10 in 252 frames)", c.sram[BAMMO - 0x6000] == 60, c.sram[BAMMO - 0x6000])
# Lv2/3: B held fires every 7 Cave Story frames (8.4 here); released: +1 every 2 Cave Story frames
for lv in (1, 2):
    c = bcpu(lv); shots = []
    bframe(c)                                            # B released first (rensha = 6)
    for f in range(43):
        before = len(bubbles(c)); bframe(c, held=0x40)
        if len(bubbles(c)) > before: shots.append(f)
        for s_ in bubbles(c): c.ram[0x300 + s_] = 0        # (cleared: only the rate is checked)
    check(f"Bubbler Lv{lv + 1}: holding B fires at once, then every 7 Cave Story frames (8-9 frames)",
          shots[0] <= 1 and all(d in (8, 9) for d in (b - a for a, b in zip(shots, shots[1:]))) and len(shots) == 6, shots)
    c = bcpu(lv, ammo=10)
    for _ in range(60): bframe(c)
    check(f"Bubbler Lv{lv + 1}: released, +1 ammo every 2 Cave Story frames (25 in 60 frames)", c.sram[BAMMO - 0x6000] == 35, c.sram[BAMMO - 0x6000])
c = bcpu(0, ammo=0); bframe(c, new=0x40, held=0x40)
check("Bubbler: no ammo, no bubble (a click)", bubbles(c) == [] and 0x29 in c.sounds)
# Lv1 flight: 2.5 px/f, slowing $0F/256 a frame (0x2A x 25/36), 49 frames; gone on any wall
c = bcpu(0); bframe(c, new=0x40, held=0x40); s = bubbles(c)[0]
v, ok, n = 0x0280, True, 0
while c.ram[0x300 + s] and n < 80:
    c.ram[0x348 + s], c.ram[0x330 + s] = 0, 0x80
    bai(c, s); n += 1
    if c.ram[0x300 + s]:
        v -= 0x0F
        sp = (c.ram[0x3C0 + s] << 8 | c.ram[0x3A8 + s]) - (0x10000 if c.ram[0x3C0 + s] > 127 else 0)
        ok &= sp == v
check("Bubbler Lv1: 2.5 px/f slowing $0F/256 each frame, 49 frames", ok and n == 50, (n, v, sp))
c = bcpu(0); bframe(c, new=0x40, held=0x40); s = bubbles(c)[0]
c.stubs[SYM["Terrain_ProbeVertical"]] = lambda c: c.ram.__setitem__(0x10, 0x10)
bai(c, s)
check("Bubbler Lv1: gone on touching a wall (floor/ceiling)", c.ram[0x300 + s] == 0)
c = bcpu(0); bframe(c, new=0x40, held=0x40); s = bubbles(c)[0]
c.stubs[SYM["Terrain_ProbeHorizontal"]] = lambda c: c.ram.__setitem__(0x10, 0x10)
bai(c, s)
check("Bubbler Lv1: gone on touching a wall (side)", c.ram[0x300 + s] == 0)
# Lv2: 73 frames, random sideways drift within +/-0.42 px/f, a wall behind or to the side doesn't stop it
drift = set()
for k in range(12):
    c = bcpu(1); c.ram[0x5F8], c.ram[0x5F9] = (k * 37 + 1) & 0xFF, k
    bframe(c)
    while not bubbles(c): bframe(c, held=0x40)
    s = bubbles(c)[0]
    drift.add(c.ram[0x3F0 + s] << 8 | c.ram[0x3D8 + s])
signed = sorted(d - 0x10000 if d > 0x7FFF else d for d in drift)
check("Bubbler Lv2: sideways speed random within +/-0.42 px/f", signed[0] < 0 < signed[-1] and -107 <= signed[0] and signed[-1] <= 107, signed)
c = bcpu(1); bframe(c)
while not bubbles(c): bframe(c, held=0x40)
s = bubbles(c)[0]; n = 0
c.stubs[SYM["Terrain_ProbeVertical"]] = lambda c: c.ram.__setitem__(0x10, 0x10)
while c.ram[0x300 + s] and n < 100:
    c.ram[0x348 + s], c.ram[0x330 + s], c.ram[0x378 + s] = 0, 0x80, 0x80
    bai(c, s); n += 1
check("Bubbler Lv2: 73 frames; a wall to the side doesn't stop it", n == 74, n)
# Lv3: pulled towards Quote; B released -> a spine the way he aims, 38 frames, 3 damage
c = bcpu(2); bframe(c)
while not bubbles(c): bframe(c, held=0x40)
s = bubbles(c)[0]
c.ram[0x330 + s], c.ram[0x378 + s] = 0x20, 0x84            # left of Quote (x $40), level with his centre
xv = [c.ram[0x3C0 + s] << 8 | c.ram[0x3A8 + s]]
c.ram[0x16] = 0x40; bai(c, s); xv.append(c.ram[0x3C0 + s] << 8 | c.ram[0x3A8 + s])
check("Bubbler Lv3: pulled towards Quote by $0B/256 a frame", (xv[1] - xv[0]) & 0xFFFF == 0x0B, [hex(v) for v in xv])
c.ram[0x16], c.ram[0x31] = 0, 1; bai(c, s)
check("Bubbler Lv3: B released -> a spine going the way Quote faces", (c.ram[0x558 + s], c.ram[0x510 + s]) == (0xA1, 2), (hex(c.ram[0x558 + s]), c.ram[0x510 + s]))
sp = c.ram[0x3C0 + s] << 8 | c.ram[0x3A8 + s]
check("spine: 4.17-6.67 px/f (Random(10,16)/2 x 5/6)", 0x042B <= sp <= 0x06AB, hex(sp))
n = 0
while c.ram[0x300 + s] and n < 60:
    c.ram[0x348 + s], c.ram[0x330 + s] = 0, 0x80
    bai(c, s); n += 1
check("spine: 38 frames (gone on the 39th)", n == 39, n)
check("Bubbler damage: 1/2/2, spines 3 (gBulTbl)", [hit(7, lv, BOSSES["ring"], 0x6A + lv).ram[0x12] for lv in range(3)] + [hit(7, 2, BOSSES["ring"], 0xA1).ram[0x12]] ==
      [d * buster(BOSSES["ring"]) for d in (1, 2, 2, 3)])

# --- Blade ($A0 = 10, hack/blade.asm) ---
def blcpu(lv):
    c = mcpu(lv); c.ram[0xA0], c.sram[0x07] = 10, 10
    c.sram[0x30 + 10] = lv
    c.stubs[SYM["Obj_Delete"]] = lambda c: c.ram.__setitem__(0x300 + c.x, 0)
    return c
def blfire(c, held=0):
    c.ram[0x14], c.ram[0x16], c.x, c.ram[0x5FD] = 0x40, 0x40 | held, 0, 0
    c.call(SYM["Quote_BladeFire"])
def blai(c, s): c.x = s; c.call(SYM["Quote_BladeAI"])
BLADES, EDGES = range(0xA3, 0xA6), (0xA6, 0xA7)
for lv in range(3):
    c = blcpu(lv); blfire(c); got = missiles(c, BLADES)
    blfire(c)
    check(f"Blade Lv{lv + 1}: one at a time", len(missiles(c, BLADES)) == 1 == len(got))
    s = got[0]
    check(f"Blade Lv{lv + 1}: thrown from behind Quote (facing right: -6, -3 from his centre)",
          (c.ram[0x330 + s] - 0x40, c.ram[0x378 + s] - 0x84) == (-6, -3), (c.ram[0x330 + s] - 0x40, c.ram[0x378 + s] - 0x84))
# Lv1/2: 3.33 px/f (0x800 x 5/6), from the 2nd frame; 36 / 22 frames; 15 / 6 damage, 1 / 3 hits
for lv, life, hits in ((0, 36, 0), (1, 22, 3)):
    c = blcpu(lv); blfire(c); s = missiles(c, BLADES)[0]; n = 0; xs = []
    while c.ram[0x300 + s] and n < 60:
        c.ram[0x348 + s], c.ram[0x330 + s] = 0, 0x40
        before = 0x4000 | c.ram[0x318 + s]
        blai(c, s); n += 1
        if c.ram[0x300 + s]: xs.append((c.ram[0x330 + s] << 8 | c.ram[0x318 + s]) - before)
    check(f"Blade Lv{lv + 1}: 3.33 px/f after a still first frame, {life} frames, {hits or 1} hit(s)",
          n == life + 1 and xs[0] == 0 and set(xs[1:]) == {0x0355} and c.ram[0x450 + s] == hits, (n, [hex(v) for v in xs[:3]]))
check("Blade damage: Lv1 15, Lv2 6 (gBulTbl)", [hit(10, lv, BOSSES["ring"], 0xA3 + lv).ram[0x12] for lv in (0, 1)] == [15 * buster(BOSSES["ring"]), 6 * buster(BOSSES["ring"])])
# Lv3: slashes every 4 Cave Story frames while flying, left/right in turn; stops on its first hit
c = blcpu(2); blfire(c); s = missiles(c, BLADES)[0]; spawned = []; n = 0
while c.ram[0x300 + s] and n < 60:
    c.ram[0x348 + s], c.ram[0x330 + s] = 0, 0x80
    before = set(missiles(c, EDGES)); blai(c, s); n += 1
    for e in set(missiles(c, EDGES)) - before:
        spawned.append((n, c.ram[0x510 + e])); c.ram[0x300 + e] = 0        # (cleared: slots stay free)
gaps = [b - a for (a, _), (b, _) in zip(spawned, spawned[1:])]
check("Blade Lv3: a slash every 4 Cave Story frames (4-5 frames), left then right", all(g in (4, 5) for g in gaps) and [d for _, d in spawned[:2]] == [0, 2], (spawned[:4], gaps))
check("Blade Lv3: gone after count1 > 30 (2 a slash frame): 24 Cave Story frames, ~29 here", 27 <= n <= 30, n)
c = blcpu(2); blfire(c); s = missiles(c, BLADES)[0]
c.ram[0x450 + s] = 99                                    # it hit something
blai(c, s)
check("Blade Lv3: its first hit stops it", (c.ram[0x4E0 + s], c.ram[0x3A8 + s], c.ram[0x3C0 + s]) == (1, 0, 0))
c.y = s; c.call(SYM["Quote_BladeDamage"])
check("Blade Lv3: stopped, it does no damage", c.a == 0)
n = 0
while c.ram[0x300 + s] and n < 100:
    blai(c, s); n += 1
    for e in missiles(c, EDGES): c.ram[0x300 + e] = 0
check("Blade Lv3: stopped for 50 Cave Story frames (~61 here)", 59 <= n <= 63, n)
# slash: 5 frames x 3 Cave Story frames (~18 here), damage 2 on its 2nd frame else 1, Cave Story frames only
c = blcpu(2); blfire(c); s = missiles(c, BLADES)[0]
c.ram[0x0A], c.ram[0x0B] = 0, 0
c.x = s; c.ram[0x03] = 0; c.call(SYM["Quote_EdgeSpawn"])
e = [k for k in missiles(c, EDGES)][0]
check("slash: starts 12 px up, 16 px back (+16 for a left one)", (c.ram[0x330 + e] - c.ram[0x330 + s], c.ram[0x378 + s] - c.ram[0x378 + e]) == (16, 12))
dmg, n = [], 0
while c.ram[0x300 + e] and n < 40:
    c.ram[0x348 + e], c.ram[0x330 + e], c.ram[0x378 + e] = 0, 0x80, 0x80
    blai(c, e); n += 1
    if c.ram[0x300 + e]:
        c.y = e; c.call(SYM["Quote_BladeDamage"]); dmg.append(c.a)
check("slash: 5 frames of 3 Cave Story frames (~18 here)", 17 <= n <= 19, n)
check("slash: 2 damage on its 2nd frame, else 1, none between Cave Story frames", set(dmg) == {0, 1, 2} and dmg.count(0) <= n // 5 + 1, dmg)

# --- Spur ($A0 = 11, hack/spur.asm) ---
QEXP, SPUR_LV = 0x6006, 0x6030 + 11
HEADS, PARTS = range(0xBB, 0xC1), range(0xAD, 0xB8)
def spcpu(lv=0, exp=0):
    c = blcpu(0); c.ram[0xA0], c.sram[0x07] = 11, 11
    c.sram[QLV - 0x6000], c.sram[QEXP - 0x6000], c.sram[SPUR_LV - 0x6000] = lv, exp, lv
    c.sram[0x95] = 0
    c.stubs[0xFCCF] = lambda c: c.ram.__setitem__(0x300 + c.y, 0)
    return c
def spframe(c, new=0, held=0):
    c.ram[0x14], c.ram[0x16], c.x, c.ram[0x5FD] = new, held, 0, 0
    c.call(SYM["Quote_SpurFire"])
def spai(c):
    for s in range(1, 24):
        if c.ram[0x300 + s] == 2 and c.ram[0x558 + s] in range(0xAD, 0xC1):
            c.x = s; c.call(SYM["Quote_SpurAI"])
# charging: +2 EXP per Cave Story frame: Lv2 after 20 (24 here), Lv3 after 30 more (36), full after 100 more (120)
c = spcpu(); ups = []
for f in range(1, 200):
    lv = c.sram[QLV - 0x6000]
    spframe(c, 0x40 if f == 1 else 0, 0x40)
    if c.sram[QLV - 0x6000] != lv: ups.append(f)
    if c.sram[QLV - 0x6000] == 2 and c.sram[QEXP - 0x6000] == 200 and len(ups) == 2: ups.append(f); break
check("Spur: held B charges Lv2 / Lv3 / full after 24 / 60 / 180 frames (20 / 50 / 150 Cave Story)",
      [abs(a - b) <= 1 for a, b in zip(ups, (24, 60, 180))] == [True] * 3, ups)
check("Spur: MM4's tick at Lv2, Lv3 and full, no other sound while charging", c.sounds.count(0x29) == 3, c.sounds)
lv1 = [s for s in range(1, 5) if c.ram[0x300 + s] and c.ram[0x558 + s] == 0x48]
check("Spur Lv1: the first press fired the Polar Star's Lv3 shot", len(lv1) == 1, lv1)
for s in lv1: c.ram[0x300 + s] = 0
spframe(c, 0, 0)
heads = missiles(c, HEADS)
check("Spur: letting go at full fires the level 3 laser (bullet 39), the level back to 1 with 0 EXP",
      len(heads) == 1 and c.ram[0x4E0 + heads[0]] == 3 and c.ram[0x480 + heads[0]] == 12 and (c.sram[QLV - 0x6000], c.sram[QEXP - 0x6000]) == (0, 0),
      (heads, [c.ram[0x4E0 + s] for s in heads]))
for lv, exp, want, anim in ((1, 0, 1, 0xBB), (2, 0, 2, 0xBD), (2, 199, 2, 0xBD)):
    c = spcpu(lv, exp); c.sram[0x95] = 1
    spframe(c, 0, 0); h = missiles(c, HEADS)
    check(f"Spur: let go at Lv{lv + 1} ({exp} EXP): laser level {want}, {4 * want} hits",
          len(h) == 1 and (c.ram[0x4E0 + h[0]], c.ram[0x480 + h[0]], c.ram[0x558 + h[0]]) == (want, 4 * want, anim), [(c.ram[0x4E0 + s], c.ram[0x480 + s], hex(c.ram[0x558 + s])) for s in h])
    parts = [s for s in range(1, 24) if c.ram[0x300 + s] and c.ram[0x558 + s] in PARTS]
    check(f"Spur level {want}: 3 hit boxes in shot slots, 3 trail sprites in 8-23", sorted(parts)[:3] == [s for s in range(1, 5) if s != h[0]] and len(parts) == 6, parts)
    c.sram[0x95] = 1; spframe(c, 0x40, 0x40); spframe(c, 0, 0)
    check(f"Spur level {want}: nothing more fires while it is out", len(missiles(c, HEADS)) == 1 and not missiles(c, range(0x44, 0x4A)))
# the laser: 6.67 px/f after a still first frame, 36 frames; offsets (+6, +3) facing right
c = spcpu(2); c.ram[0x330], c.ram[0xFC] = 0x88, 0x80                # (the screen: x $80-$17F)
c.sram[0x95] = 1; spframe(c, 0, 0); s = missiles(c, HEADS)[0]
check("Spur: the laser starts 6 px ahead, 3 down from Quote's centre", (c.ram[0x330 + s] - 0x88, c.ram[0x378 + s] - 0x84) == (6, 3), (c.ram[0x330 + s], c.ram[0x378 + s]))
xs, n, shown = [], 0, []
while c.ram[0x300 + s] and n < 130:
    x0 = c.ram[0x348 + s] << 16 | c.ram[0x330 + s] << 8 | c.ram[0x318 + s]
    spai(c); n += 1
    if c.ram[0x528 + s] & 0x80: xs.append((c.ram[0x348 + s] << 16 | c.ram[0x330 + s] << 8 | c.ram[0x318 + s]) - x0)
    shown.append(sum(1 for k in range(3, 6) if c.ram[0x528 + c.sram[0xA0 + k]] & 0x80))
check("Spur: 6.67 px/f (0x1000) from its 2nd frame, 36 frames (30 Cave Story)", xs[0] == 0 and set(xs[1:]) == {0x06AB} and len(xs) == 36, (len(xs), [hex(v) for v in xs[:3]]))
check("Spur: the trail lasts 26 frames longer than the head, its 3 sprites shown along the way",
      60 <= n <= 64 and max(shown) == 3 and shown[-2] <= 1, (n, shown))
check("Spur: the trail over, every part is gone", not [k for k in range(1, 24) if c.ram[0x300 + k] and c.ram[0x558 + k] in range(0xAD, 0xC1)])
# the trail's boxes sit on what is inside it; damage: head = its hits left, trail 3 / 6 / 11
c = spcpu(2, 200); c.sram[0x95] = 1; spframe(c, 0, 0); s = missiles(c, HEADS)[0]
for k in range(20): spai(c)
e = 12
c.ram[0x300 + e], c.ram[0x528 + e], c.ram[0x408 + e] = 1, 0x80, 0
c.ram[0x330 + e], c.ram[0x348 + e], c.ram[0x378 + e] = 0x70, 0, c.ram[0x378 + s] + 8
spai(c)
boxes = [c.sram[0xA0 + k] for k in range(3)]
on = [b for b in boxes if c.ram[0x528 + b] & 0x80]
check("Spur: a hit box is put on an enemy 8 px off the line, inside the trail", len(on) == 1 and (c.ram[0x330 + on[0]], c.ram[0x378 + on[0]]) == (0x70, c.ram[0x378 + e]), (on, boxes))
c.ram[0x378 + e] += 20; spai(c)
check("Spur: ... and none when it is 28 px off", not [b for b in boxes if c.ram[0x528 + b] & 0x80])
c.y = boxes[0]; c.call(SYM["Quote_SpurDamage"]); tail = c.a
dmg = []
for k in range(13):
    c.y = s; c.call(SYM["Quote_SpurDamage"]); dmg.append(c.a)
check("Spur damage: level 3's trail 11, its head 12, 11, ... 1 (its hits left), then 0", tail == 11 and dmg == list(range(12, 0, -1)) + [0], (tail, dmg))
spai(c)
check("Spur: out of hits, the head goes (hidden, no hits) and its trail lives on", c.ram[0x300 + s] and not c.ram[0x528 + s] & 0x80)

# every shown weapon object is drawn relative to the camera: $0528 bit 4 (MM4's Obj_Draw
# treats it as screen-fixed otherwise, so it slid while the screen scrolled; user 2026-10-29)
def shown_flags(c):
    return [c.ram[0x528 + s] for s in range(1, 24) if c.ram[0x300 + s] == 2 and c.ram[0x528 + s] & 0x80]
c = mcpu(2); fire(c); m = shown_flags(c)
c2 = bcpu(0); bframe(c2, new=0x40, held=0x40); b = shown_flags(c2)
c3 = blcpu(0); blfire(c3); bl = shown_flags(c3)
c4 = spcpu(2); c4.sram[0x95] = 1; spframe(c4, 0, 0)
for _ in range(10): spai(c4)
sp = shown_flags(c4)
check("Missile, Bubbler, Blade, Spur objects are on the map (bit 4), not screen-fixed",
      all(f & 0x10 for f in m + b + bl + sp) and m and b and bl and sp, [hex(f) for f in m + b + bl + sp])

# xkas assembles an undefined label as $0000 without a word: the bank $46 jump table
# must point at real routines
tbl = SYM["Quote46_Table"]
ends = sorted(v for k, v in SYM.items() if v > tbl and v < 0xA000 and "." not in k)
targets = []
for k in range(32):
    o = 0x46 * 0x2000 + (tbl & 0x1FFF) + 3 * k
    if ROM[o] != 0x4C: break
    targets.append(ROM[o + 1] | ROM[o + 2] << 8)
names = {v: k for k, v in SYM.items() if "." not in k}
check("bank $46 jump table: every entry is a routine", targets and all(t in names and t >= 0x8000 for t in targets),
      [names.get(t, hex(t)) for t in targets])

# ... and the same anywhere: no JSR/JMP $0000 the hack added (a label it couldn't resolve)
VANROM = open("build/vanilla.nes", "rb").read()[16:]
bad0 = [f"${b:02X}:{0x8000 + (i % 0x2000) if b % 2 == 0 else 0xA000 + (i % 0x2000):04X}"
        for i in range(0, 0x80000 - 2) for b in [i // 0x2000]
        if ROM[i] in (0x20, 0x4C) and ROM[i + 1] == 0 and ROM[i + 2] == 0
        and (i >= len(VANROM) or VANROM[i:i + 3] != ROM[i:i + 3]) and (b >= 0x40 or b in (0x27, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F))
        and not (b == 0x27 and i % 0x2000 < 0x1700)]     # (bank $27 below $B700: Doc Shadow's stage data, tools/doc_mm3_stages.py)
check("no JSR/JMP $0000 added anywhere (xkas's unresolved labels)", not bad0, bad0[:8])

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
