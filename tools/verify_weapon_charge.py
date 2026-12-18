"""The buster's charge sound and flash on the charging weapons (user, 2026-12-18), in Mesen 2:
Mario's Fire Flower (slot 11) and Doc Robot's weapon (slot 13), each held 130 frames on a
new game (hack/weapons_mm.asm Wpn_ChargeFx, a copy of MM4's buster tick $3C:8073).
Checks per weapon: MM4's sound queue ($DC-$E3, index $DA) gets $22 when the count reaches
50 and $27 at 100 and every 8 frames after (as the buster); Mega Man's colours ($0611-13)
flash while charging and are his weapon colours again after the release; the release fires
the charged shot (Mario: MM4's full Pharaoh Shot, anim $49; Doc: two weapons).
Fixture (RAM write, not play): every weapon owned and full.
    python3 -I tools/verify_weapon_charge.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

N = 130
fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok: fails.append(name)


for name, moves in (("Mario (slot 11)", ("down", "down", "down", "down")),
                    ("Doc Robot (slot 13)", ("right", "down"))):
    r = Run(fresh_save=True).start_stage("pharaoh")
    for a in range(0xB1, 0xBE):
        r.write(a, 0x9C)
    r.hold(6, "start").wait(40)
    for m in moves:
        r.hold(6, m).wait(8)
    r.hold(6, "start").wait(60)
    r.read("before", 0xA0, 0x611, 0x612, 0x613, 0xBB, 0xBD)
    for f in range(N):
        r.hold(1, "b").read(f"f{f}", 0x6034, 0x611, 0x612, 0x613, 0xDA, *range(0xDC, 0xE4))
    r.wait(2).read("after", 0x6034, 0x611, 0x612, 0x613, 0x301, 0x302, 0x303,
                   0x559, 0x55A, 0x55B, 0x511, 0x512, 0x513, 0xBB, 0xBD)
    r.snap("released")
    res = r.go(timeout=300)
    if res.timeout or res.code:
        check(name + ": Mesen run", False, f"ended early ({res.timeout or res.code})"); continue
    m = res.reads
    a0, *pal0 = m["before"][:4]
    want = 11 if "Mario" in name else 13
    check(name + ": selected", a0 == want, f"$A0 {a0}")
    sounds, flash, prev = [], 0, m["before"]
    da = m["f0"][4]
    for f in range(N):
        v = m[f"f{f}"]
        if v[4] != da:                                  # a sound queued this frame
            sounds.append((f, v[0], v[5 + (v[4] - 1) % 8]))
            da = v[4]
        if list(v[1:4]) != pal0: flash += 1
    s22 = [(c, s) for f, c, s in sounds if s == 0x22]
    s27 = [c for f, c, s in sounds if s == 0x27]
    f27 = [f for f, c, s in sounds if s == 0x27]
    check(name + ": charge sound $22 once, at 50 frames", s22 == [(50, 0x22)],
          f"queued {[(f, c, hex(s)) for f, c, s in sounds]}")
    check(name + ": full-charge sound $27 at 100, then every 8 frames",
          len(f27) >= 3 and all(b - a == 8 for a, b in zip(f27, f27[1:])) and f27[0] == 99,
          f"$27 on frames {f27}")
    check(name + ": Mega Man flashes while charging", flash >= 30, f"{flash} frames in other colours")
    after = m["after"]
    check(name + ": colours back, count cleared after the release",
          list(after[1:4]) == pal0 and after[0] == 0, f"colours {after[1:4]} (weapon's {pal0}), count {after[0]}")
    if want == 11:
        anims = after[7:10]
        check(name + ": release fires the full Pharaoh Shot (anim $49)",
              0x49 in [anims[i] for i in range(3) if after[4 + i] == 0x0C],
              f"types {[hex(t) for t in after[4:7]]} anims {[hex(x) for x in anims]}")
    else:
        kinds = [after[10 + i] for i in range(3) if after[4 + i] == 0x0E]
        spent = (m["before"][5] & 0x7F) - (after[14] & 0x7F)
        check(name + ": release fires two weapons (3 energy with the press's)",
              spent == 3 and len(kinds) >= 2, f"shots {kinds}, energy spent {spent}")
    res.save_grid(f"build/shots/verify_weapon_charge_{want}.png", cols=1)
print("screenshots: build/shots/verify_weapon_charge_{11,13}.png")
sys.exit(1 if fails else 0)
