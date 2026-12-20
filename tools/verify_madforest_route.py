"""Mad Forest (stage 6, hack/madforest_engine.asm): the whole CV3 Forest of Madness route in
Mesen with controller inputs only, R0 -> R9 -> Trevor's arena.

Covers: CV3 stairs (mount at both ends, also off-centre where MM4's ladder grab fires first, climbing both ways, stepping off, crossing floors),
the stair room transfers (up and down, camera screen offsets), the sub-level edge exits and
starts, MM4's boss door. No game state is written after the stage starts (no HP writes: the
stage has no enemies yet).

The inputs are found by a reactive player in cynes (exploration only: it walks to targets);
Mesen replays the recorded inputs from power-on and decides pass/fail against the
expectations below, which come from the CV3 data (tools/madforest_stage.py), not from cynes.
Usage: python3 -I tools/verify_madforest_route.py [--protect]   (Mesen, ~2-5 min)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import emu
import mesen

# command, then what must hold when it ends: (room, (x lo..hi or None), y or None, on stairs)
# x is the room-relative X; rooms: R0 (0,0) R1 (0,1) R2 (1,0) R3 (2,0) R4 (2,1) R5 (3,2)
# R6 (3,1) R7 (3,0) R8 (4,1) R9 (4,0) R10 arena
ROUTE = [
    ("x280", 0, (0x27E, 0x281), 0xB4, 0),
    ("u70", 0, (0x2C0, 0x2C0), 0x74, 0),          # up the first stairs, through the ledge
    ("x2E0", 0, None, 0x74, 0),
    ("u40", 0, None, None, 1),                     # second stairs, rising left
    ("u140", 1, (0x250, 0x250), 0xA4, 0),          # up out of R0 into R1, off at its top end
    ("x20", 1, None, 0x74, 0),
    ("u120", 2, (0x40, 0x40), 0xB4, 0),            # R1's stairs up -> sub-level 1 start
    ("x330", 2, None, 0xB4, 0), ("J30", 2, None, None, 0),
    ("x370", 2, None, 0xB4, 0), ("J30", 2, None, None, 0),
    ("x5E8", 2, None, 0xB4, 0),
    ("r40", 3, None, 0xB4, 0),                     # right edge -> sub-level 2 start
    ("xE0", 3, None, 0xB4, 0),
    ("u110", 3, None, None, 1),                    # up one stairs and straight onto the next
    ("u140", 4, (0x100, 0x100), 0x94, 0),          # up into R4, off at its top end
    ("x3AC", 4, (0x3AA, 0x3AE), 0xB4, 0),
    ("d30", 4, (0x3AA, 0x3AE), 0xB4, 0),          # Down on the stair-cut floor, out of reach: stays
    ("x3B6", 4, (0x3B4, 0x3B8), 0xB4, 0),          # 10 px short of the stair top (MM4 grabs first)
    ("d64", 3, None, None, 1),                     # down out of R4 into R3
    ("d48", 3, (0x360, 0x360), 0x54, 0),
    ("x3D0", 3, None, 0xB4, 0), ("x3E8", 3, None, 0xB4, 0),
    ("r40", 5, None, 0xB4, 0),                     # right edge -> sub-level 3 start
    ("xC0", 5, None, None, 0),
    ("d70", 6, None, None, 1),                     # down into R6
    ("d60", 6, (0x60, 0x60), 0x54, 0),
    ("x325", 6, None, 0xB4, 0), ("J60", 6, None, 0xB4, 0),
    ("x380", 6, None, 0xB4, 0),
    ("d80", 7, None, None, 1),                     # down into R7 (camera screen - 3)
    ("d60", 7, (0xE0, 0xE0), 0x54, 0),
    ("x12", 7, None, None, 0),
    ("l40", 8, None, 0x94, 0),                     # left edge -> sub-level 4 start
    ("x290", 8, None, None, 0), ("x283", 8, None, None, 0), ("K40", 8, None, None, 0),
    ("x1E0", 8, None, 0xB4, 0),
    ("x160", 8, None, 0xB4, 0),
    ("u70", 8, (0x120, 0x120), 0x74, 0),
    ("x80", 8, None, 0x74, 0),
    ("d70", 8, (0x40, 0x40), 0xB4, 0),
    ("xE0", 8, None, 0xB4, 0),
    ("d170", 9, (0x40, 0x40), 0x94, 0),            # down into R9, off at its bottom end
    ("x1D0", 9, None, 0xB4, 0),
    ("J40", None, None, None, 0),
    ("r400", 10, None, 0xB4, 0),                   # through the boss door: Trevor's arena
]
SNAPS = {4: "r1-top", 6: "r2-start", 15: "r4", 24: "r5", 33: "r8-start", 46: "arena"}


PROTECT = "--protect" in sys.argv


def generate():
    """cynes: walk the route reactively, recording the controller inputs"""
    g = emu.Game().start_stage("dive")
    runs = []
    hold_raw = g.hold

    def hold0(frames, *buttons):
        for _ in range(frames):
            if PROTECT:
                g.ram[0x3C] = 0x10
                g.ram[0xB0] = 0x9C
            hold_raw(1, *buttons)
        return g

    def hold(frames, *buttons):
        for _ in range(frames):
            hold0(1, *buttons)
            if runs and runs[-1][1] == buttons and len(runs) != (marks[-1] if marks else -1):
                runs[-1][0] += 1
            else:
                runs.append([1, buttons])
        return g
    g.hold = hold
    starts = [g.ram[0x2B] & 15]
    rs = None
    marks = []
    import json
    meta = json.loads((ROOT / "hack/gen/madforest_stage.json").read_text())
    rs = [r["start"] for r in meta["rooms"]]

    def rx():
        return g.x() - rs[g.ram[0x2B] & 15] * 256

    def walk_to(target, limit=900):
        stuck, last = 0, g.x()
        for t in range(limit):
            if abs(rx() - target) <= 1:
                return
            d = "right" if target > rx() else "left"
            fire = () if PROTECT or t % 8 >= 2 else ("b",)   # unprotected: the buster, 4 shots/s
            if stuck > 6 and (t // 16) % 2 == 0:
                hold(1, d, "a", *fire)
            else:
                hold(1, d, *fire)
            stuck, last = (stuck + 1 if g.x() == last else 0), g.x()
        raise RuntimeError(f"cynes: never reached {target:X} (at {rx():X})")
    for cmd, room, _, _, on in ROUTE:
        k, v = cmd[0], cmd[1:]
        if k == "x":
            walk_to(int(v, 16))
        elif k in "udlr":
            pad = {"u": "up", "d": "down", "l": "left", "r": "right"}[k]
            hold(int(v), pad)
            # enemies cost CPU time (lag frames) and knock Mega Man about: go on until the
            # expected room and stairs state hold (Mesen still checks the recorded inputs)
            for _ in range(400):
                if (room is None or g.ram[0x2B] & 15 == room) and (g.ram[0x30] == 3) == bool(on):
                    break
                hold(1, pad)
        elif k == "J":
            hold(int(v), "right", "a")
        elif k == "K":
            hold(int(v), "left", "a")
        marks.append(len(runs))
    return runs, marks, rs


def main():
    runs, marks, rs = generate()
    r = mesen.Run(zero_ram=True, fresh_save=True).start_stage("dive")
    regs = (0x2B, 0x348, 0x330, 0x378, 0x30, 0x6041, 0x22)
    j = 0
    for i, m in enumerate(marks):
        while j < m:
            if PROTECT:
                for _ in range(runs[j][0]):
                    r.write(0x3C, 0x10).write(0xB0, 0x9C).hold(1, *runs[j][1])
            else:
                r.hold(runs[j][0], *runs[j][1])
            j += 1
        r.read(f"w{i}", *regs)
        if i in SNAPS:
            r.snap(SNAPS[i])
    res = r.go(timeout=2400 if PROTECT else 900)
    res.save_grid(str(ROOT / "build/verify_madforest_route.png"), cols=3)
    bad = []
    for i, (cmd, room, xr, y, on) in enumerate(ROUTE):
        v = res.reads.get(f"w{i}")
        if v is None:
            bad.append(f"{i} {cmd}: no read (Mesen stopped)")
            break
        rm, pg, xl, yy, st, onv, stage = v
        x = pg * 256 + xl - rs[rm & 15] * 256
        line = f"{i:2} {cmd:5} room {rm & 15:2} x {x:04X} y {yy:02X} state {st} stairs {onv}"
        print(line)
        if st == 7:
            bad.append(line + ": dead")
        if room is not None and rm & 15 != room:
            bad.append(line + f": room {room} expected")
        if xr and not xr[0] <= x <= xr[1]:
            bad.append(line + f": x {xr[0]:X}-{xr[1]:X} expected")
        if y is not None and yy != y:
            bad.append(line + f": y {y:02X} expected")
        if (onv == 1) != bool(on) or (on and st != 3):
            bad.append(line + f": stairs {on} expected")
    if bad:
        print("FAIL\n" + "\n".join(bad))
        sys.exit(1)
    print("PASS: R0 -> R9 -> arena, every stairs/edge transfer" + (" (protected)" if PROTECT else " (unprotected)") + " (build/verify_madforest_route.png)")


if __name__ == "__main__":
    main()
