"""Misery's shield (weapon slot 4, type $0F) carries through screen transitions (user,
2026-12-18), checked in Mesen 2: a vertical transition (Misery's stage, checkpoint 1, room
39 -> 72) and a door pan (Pharaoh's stage, checkpoint 2, room 40 -> 57). After each, the same shield object must
still exist, be drawn again ($0528 bit 2 off, bit 4 on) and sit on Mega Man.

The runs are planned in cynes (tools/emu.py) and replayed in Mesen with the same inputs
and RAM writes; Mesen's readings decide pass/fail. Fixtures (RAM writes, not play): all
weapons owned, Mega Man's health and Misery's weapon kept full.
    python3 -I tools/verify_shield_transitions.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from emu import Game
from mesen import Run

SHIELD = (0x301, 0x529, 0x331, 0x349, 0x379, 0x391, 0x330, 0x348, 0x378, 0x390, 0x2B)


def plan(stage, checkpoint, jump):
    ops, cyn = [], {}
    g = Game().start_stage(stage, checkpoint=checkpoint)

    def hold(n, *b):
        ops.append(("hold", n, b)); g.hold(n, *b)

    def write(a, v):
        ops.append(("write", a, v)); g.ram[a] = v

    def read(label, *addrs):
        ops.append(("read", label, addrs)); cyn[label] = [g.ram[a] for a in addrs]

    t92 = (g.ram[0x92] + 4) & 0xFF            # sync on MM4's frame counter (enemy RNG):
    ops.append(("until", 0x92, t92))           # Mesen's boot can run a frame apart
    while g.ram[0x92] != t92:
        g.hold(1)
    for a in range(0xB1, 0xBE):
        write(a, 0x9C)
    hold(6, "start"); hold(40); hold(6, "down"); hold(8); hold(6, "down"); hold(8); hold(6, "start"); hold(60)
    read("weapon", 0xA0, 0x2B)
    room, fired, f = g.ram[0x2B], False, 0
    while g.ram[0x2B] == room:
        write(0xB0, 0x9C); write(0xB4, 0x9C)
        f += 1
        assert f < 3000, "no transition"
        if not fired and g.ram[0x30] < 2 and g.ram[0x301] != 0x0F:
            hold(1, "b"); fired = True
            continue
        if jump and f % 25 < 12:
            hold(1, "right", "a")
        else:
            hold(1, "right")
        if fired and g.ram[0x301] == 0x0F:
            read("before", *SHIELD)
    ops.append(("snap", "during"))
    n = 0
    while g.ram[0x301] == 0x0F and not g.ram[0x529] & 0x04 and n < 200:  # (a door opens first)
        write(0xB0, 0x9C); hold(1); n += 1
    ops.append(("snap", "hidden"))
    n = 0
    while g.ram[0x301] == 0x0F and g.ram[0x529] & 0x04 and n < 400:   # the scroll / pan
        write(0xB0, 0x9C); hold(1); n += 1
    cyn["frames"] = [n]
    read("after", *SHIELD)
    ops.append(("snap", "after"))
    hold(16, *(("left",) if jump else ())); hold(4)
    read("moved", *SHIELD)
    ops.append(("snap", "moved"))
    return ops, cyn


def replay(stage, checkpoint, ops):
    r = Run(fresh_save=True, zero_ram=True)
    r.start_stage(stage, checkpoint=checkpoint)
    for op in ops:
        if op[0] == "hold": r.hold(op[1], *op[2])
        elif op[0] == "write": r.write(op[1], op[2])
        elif op[0] == "read": r.read(op[1], *op[2])
        elif op[0] == "until": r.until(op[1], op[2], 20, "frame counter sync")
        else: r.snap(op[1])
    return r.go()


fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok: fails.append(name)


for stage, checkpoint, kind, jump in (("toad", 1, "vertical", True), ("pharaoh", 2, "door", False)):
    ops, cyn = plan(stage, checkpoint, jump)
    res = replay(stage, checkpoint, ops)
    if res.timeout or res.code:
        check(kind, False, f"Mesen run ended early ({res.timeout or res.code})"); continue
    res.save_grid(f"build/shots/verify_shield_{kind}.png", cols=4)
    m = res.reads
    near = lambda a, b: a is not None and len(a) == len(b) and all(abs(x - y) <= 2 for x, y in zip(a, b))
    diff = [k for k in cyn if k != "frames" and not near(m.get(k), cyn[k])]     # (wind: a pixel)
    for k in diff[:3]: print("  ", k, "cynes", cyn[k], "mesen", m.get(k))
    check(f"{kind}: cynes/Mesen agree", not diff, f"{len(cyn)} readings" + (f", differ: {diff}" if diff else ""))
    b, a, mv = m["before"], m["after"], m["moved"]
    check(f"{kind}: weapon selected", m["weapon"][0] == 4, f"$A0 {m['weapon'][0]}")
    check(f"{kind}: shield out before", b[0] == 0x0F, f"slot 1 ${b[0]:02X}, room {b[10]}")
    check(f"{kind}: room changed", a[10] != m["weapon"][1], f"room {m['weapon'][1]} -> {a[10]} ({cyn['frames'][0]} frames hidden)")
    for lab, v in (("after", a), ("moved", mv)):
        dx = (v[3] << 8 | v[2]) - (v[7] << 8 | v[6])
        dy = (v[5] << 8 | v[4]) - (v[9] << 8 | v[8])
        check(f"{kind}: shield {lab}", v[0] == 0x0F and v[1] & 0x14 == 0x10 and abs(dx) <= 24 and abs(dy) <= 24,
              f"type ${v[0]:02X} $0528 ${v[1]:02X}, offset from Mega Man ({dx},{dy})")
    print(f"screenshots: build/shots/verify_shield_{kind}.png")
sys.exit(1 if fails else 0)
