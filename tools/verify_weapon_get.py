"""Weapon get screen for the four new bosses (user, 2026-12-18: "do the weapon get screen"),
in Mesen 2: after each boss, "YOU GOT" + the weapon's name (hack/weapons_mm.asm WGet_*),
and RUSH MARINE / RUSH JET after Misery / Shovel Knight as in MM4. The text line ($218F)
is read from the nametable every 10 frames.

Fixtures (RAM writes, not play): in the boss room, the boss is held still (Misery hovering
low, Mario standing in his "Fire again" form, where MM4's own defeat applies, Doc Robot put
48 px in front of Mega Man) with 1 HP and the buster shoots it.
    python3 -I tools/verify_weapon_get.py [toad drill pharaoh skull]
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run


def enc(t):
    return [0x9A if c == " " else 0x9C if c == "." else 0x80 + ord(c) - 65 for c in t]


CASES = {                      # stage name: (weapon slot, weapon name, Rush item or None)
    "toad": (4, "BLACK WIND", "RUSH MARINE"),
    "drill": (9, "SHOVEL DROP", "RUSH JET"),
    "pharaoh": (11, "FIRE FLOWER", None),
    "skull": (13, "D.SPIN", None),
    "dive": (7, "VAMPIRE KILLER", None),       # Trevor Belmont (stage 6)
}
B = 23                         # the boss's slot
fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok: fails.append(name)


for name in sys.argv[1:] or list(CASES):
    slot, weapon, rush = CASES[name]
    r = Run(fresh_save=True).goto_boss(name)
    r.boss_pin(name)
    if name == "pharaoh":
        r.write(0x510 + B, 2)
    r.write(0x450 + B, 1)
    for k in range(40):
        if name == "pharaoh" and k < 6:         # Mario keeps hopping out of the pin
            r.boss_pin(name).write(0x510 + B, 2).write(0x450 + B, 1)
        if name == "skull" and k < 12:          # Doc Robot jumps over the shots: in front
            r.write(0x450 + B, 1).write(0x378 + B, 180).write(0x330 + B, 89)  # of Mega Man (x 41)
        r.write(0xB0, 0x9C).hold(2, "b").wait(6)
    r.until(0xB0 + slot, 0x9C, 3000, f"{name}: weapon granted")
    for i in range(110):
        r.wait(10).chr(f"line{i}", 0x18F, 0x19C, "nesNametableRam")
        if i in (25, 100):
            r.snap(f"{name}{i}")
    res = r.go(timeout=900)
    if res.timeout or res.code:
        check(name, False, f"Mesen run ended early ({res.timeout or res.code})"); continue
    res.save_grid(f"build/shots/verify_weapon_get_{name}.png", cols=2)
    lines = [list(res.chr[f"line{i}"]) for i in range(110)]
    want = enc(weapon)
    got = next((i for i, l in enumerate(lines) if l[:len(want)] == want), None)
    check(f"{name}: YOU GOT {weapon}", got is not None, f"at {got * 10 + 10 if got is not None else '-'} frames after the grant")
    if rush:
        w = enc(rush)
        got_r = next((i for i, l in enumerate(lines) if l[:len(w)] == w), None)
        check(f"{name}: then {rush}", got_r is not None and got is not None and got_r > got,
              f"at {got_r * 10 + 10 if got_r is not None else '-'} frames")
    print(f"screenshots: build/shots/verify_weapon_get_{name}.png")
sys.exit(1 if fails else 0)
