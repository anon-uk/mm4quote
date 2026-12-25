"""Mesen: Doc Robot's four stages (tools/doc_mm3_stages.py: MM3's Doc Robot stages in MM4 stages
0, 4, 5, 7): every MM3 shutter (an MM4 door) opens and carries Quote into the next room, and each
chain stage's arena moves on to the next stage (hack/docrobot_stages.asm).
Fixtures (stated; they prove the doors and the chain, not the terrain in between, which
tools/test_doc_reach.py covers statically):
  - doors: a ROM copy whose checkpoint 1 is the first screen of the room that ends in the door
    (the fixed-bank checkpoint table at $C8A7 + stage * 8, patched); Quote's HP held; he is
    carried right 1 px a frame in the open, spike-free 2-cell span nearest his last row
    (read from the ROM's own stage bank), then set on the door's floor and walks into the door
    by himself;
  - chain: each stage started at its checkpoint 2 (MM3's boss corridor); input only (right).
  - booster: carried to the floor under Needle's high ladder, then input only.
Checks: doors: the room ($2B) advances and Quote reaches the next screen alive (state $30 never
7/10). Chain: the stage ($22) becomes the next one, Quote lands in its opening (room 0) alive,
$60DB set on reaching stage 7.
    python3 -I tools/verify_doc_joins.py [doors|chain|booster] [needle gemini spark shadow]
"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
import mesen

B = 8192
ROMP = Path("build/mm4quote.nes")
STAGES = json.load(open("hack/gen/docrobot_stages.json"))
FIXTURE = {0: "bright", 4: "ring", 5: "dust", 7: "skull"}     # mesen.start_stage names (emu.CUT)

def collision(rom, bank, screen):
    d = rom[16 + bank * B:16 + (bank + 1) * B]
    sid = d[0x1500 + screen]
    g = [[0] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            blk = d[0x900 + sid * 64 + (y // 2) * 8 + x // 2]
            m = d[0x500 + blk * 4 + (y % 2) * 2 + x % 2]
            g[y][x] = d[0x400 + m] & 0xF0
    return g

def patched(slot, screen, room):
    r = bytearray(ROMP.read_bytes())
    for fixed in (0x3E, 0x7E, 0xFE):
        o = 16 + fixed * B + 0x08A7 + slot * 8 + 4
        r[o], r[o + 1] = screen, room
    p = Path(f"build/docrobot/joins/cp_{slot}_{screen}.nes"); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(r)
    return str(p)

def doors(check, names):
    rom = ROMP.read_bytes()
    for name in names:
        v = STAGES[name]
        firsts = [s0 for _, s0, _ in v["rooms"]]
        for k, door in enumerate(v["doors"]):
            out, inn, rows = door["out"], door["inn"], door["rows"]
            room = max(r for r, s0 in enumerate(firsts) if s0 <= out)
            start = firsts[room]
            run = mesen.Run(patched(v["slot"], start, room)).start_stage(FIXTURE[v["slot"]], checkpoint=1)
            x, target, prev, grids = start * 256 + 128, out * 256 + 200, 6, {}
            while x < target:
                x = min(target, x + 1)                  # (MM4's camera keeps up with 1-2 px a frame)
                s = x >> 8
                if s not in grids: grids[s] = collision(rom, v["bank"], s)
                g = grids[s]; c = (x & 255) >> 4
                ok = lambda rr: all(g[k2][c] in (0, 0x60) for k2 in (rr - 1, rr, rr + 1)) and all(g[k2][c] != 0x30 for k2 in (rr - 2, rr + 2) if 0 <= k2 < 16)
                ok2 = lambda rr: all(g[k2][c] in (0, 0x60) for k2 in (rr - 1, rr)) and all(g[k2][c] != 0x30 for k2 in (rr - 2, rr + 1) if 0 <= k2 < 16)
                cands = [r2 for r2 in range(1, 15) if ok2(r2)]     # (2 cells: MM4's camera stalled with Quote held a row high)
                row = min(cands, key=lambda r2: abs(r2 - prev)) if cands else prev
                prev = row
                run.write(0xB0, 0x9C).write(0x330, x & 255).write(0x348, x >> 8).write(0x378, row * 16 + 3).write(0x3F0, 0).write(0x3D8, 0)
                run.hold(1, "right")
            run.write(0x378, (rows[-1] + 1) * 16 - 12)
            for f in range(240):
                run.write(0xB0, 0x9C).hold(1, "right").read(f"r{f}", 0x2B, 0xF9, 0x330, 0x348, 0x30, 0x22, 0xFC, 0x378)
            run.snap("arrived")
            res = run.go(timeout=500)
            rd = [res.reads[f"r{f}"] for f in range(240)]
            advanced = any((q[0] & 15) == (room + 1) & 15 for q in rd)
            warp = v["slot"] != 7 and room + 1 == v["arena"]     # a chain arena: the next stage
            arrived = rd[-1][5] != v["slot"] if warp else rd[-1][3] >= inn
            alive = all(q[4] != 7 and (q[4] != 10 or q[5] != v["slot"]) for q in rd)   # (10: the next stage's teleport-in)
            if os.environ.get("JOINS_DEBUG"): print([tuple(q) for q in rd[::20]])
            check(advanced and arrived and alive, f"{name} door {k} (screen {out} -> {inn}, rows {rows}): opens, room {room} -> {room + 1}, "
                  + (f"the arena moves on to stage {rd[-1][5]}" if warp else f"Quote alive on screen {rd[-1][3]}"))
            res.save_grid(f"build/docrobot/joins/{name}_door{k}.png", cols=1)

def chain(check, names):
    order = ["needle", "gemini", "spark", "shadow"]
    for name in names:
        if name == "shadow": continue                  # its arena is Doc Robot's fight (verify_docrobot.py boss)
        v, nxt = STAGES[name], STAGES[order[order.index(name) + 1]]
        run = mesen.Run().start_stage(FIXTURE[v["slot"]], checkpoint=2).wait(10).write(0xB0, 0x9C).press("right")
        run.until(0x22, nxt["slot"], 1500, "the next stage")     # right held until then, then no input
        for k in range(70):
            run.write(0xB0, 0x9C).wait(10).read(f"r{k}", 0x22, 0x2B, 0x30, 0x60DB)
        run.snap("next")
        res = run.go(timeout=500)
        rd = [res.reads[f"r{k}"] for k in range(70)]
        if os.environ.get("JOINS_DEBUG"): print([tuple(q) for q in rd[::5]])
        warped = [k for k, q in enumerate(rd) if q[0] == nxt["slot"]]
        landed = warped and rd[-1][0] == nxt["slot"] and rd[-1][1] & 15 == 0 and rd[-1][2] == 0
        flag = rd[-1][3] == (1 if nxt["slot"] == 7 else 0)
        check(bool(landed) and flag, f"chain {name} -> {order[order.index(name) + 1]}: arena reached from checkpoint 2, "
              f"stage {v['slot']} -> {nxt['slot']}, Quote standing in its opening ($60DB {rd[-1][3]})")
        res.save_grid(f"build/docrobot/joins/chain_{name}.png", cols=1)

def booster(check):
    """Needle's ladder that ends 6 cells above the floor (MM3 screen 5: a Rush Coil spot; Quote's
    Booster 2.0 is this hack's Rush): carried (fixture) from the room's checkpoint to the floor
    under the ladder, then input only: jump, boost up, grab the ladder, climb into the room above."""
    v, rom = STAGES["needle"], ROMP.read_bytes()
    firsts = [s0 for _, s0, _ in v["rooms"]]
    room = max(r for r, s0 in enumerate(firsts) if s0 <= 5)
    run = mesen.Run(patched(0, firsts[room], room)).start_stage("bright", checkpoint=1)
    x, target, prev = firsts[room] * 256 + 128, 5 * 256 + 13 * 16 + 8, 6
    while x < target:
        x = min(target, x + 1); g = collision(rom, v["bank"], x >> 8); c = (x & 255) >> 4
        ok2 = lambda rr: all(g[k][c] in (0, 0x60) for k in (rr - 1, rr)) and all(g[k][c] != 0x30 for k in (rr - 2, rr + 1) if 0 <= k < 16)
        cands = [k for k in range(1, 15) if ok2(k)]
        row = min(cands, key=lambda k: (abs(k - prev), -k)) if cands else prev; prev = row
        run.write(0xB0, 0x9C).write(0x330, x & 255).write(0x348, x >> 8).write(0x378, row * 16 + 3).write(0x3F0, 0).write(0x3D8, 0).hold(1)
    run.write(0x378, 11 * 16 + 3).wait(20).snap("under")
    run.hold(14, "a").hold(1).hold(40, "up", "a")
    for k in range(240):
        run.hold(1, "up").read(f"w{k}", 0x2B, 0x30, 0x378, 0x348, 0x609D)
    run.snap("climbed")
    res = run.go(timeout=500)
    rd = [res.reads[f"w{k}"] for k in range(240)]
    if os.environ.get("JOINS_DEBUG"): print([tuple(q) for q in rd[::12]])
    ladder = any(q[1] == 3 for q in rd)
    up = any((q[0] & 15) == room + 1 for q in rd)
    check(ladder and up and all(q[1] != 7 for q in rd), f"Booster: jump + boost up onto needle's high ladder (screen 5), climb into room {room + 1}")
    res.save_grid("build/docrobot/joins/booster.png", cols=1)

def main():
    fails = []
    def check(ok, msg):
        print("PASS" if ok else "FAIL", msg, flush=True)
        if not ok: fails.append(msg)
    args = sys.argv[1:]
    cases = [a for a in args if a in ("doors", "chain", "booster")] or ["doors", "chain", "booster"]
    names = [a for a in args if a in STAGES] or list(STAGES)
    if "doors" in cases: doors(check, names)
    if "chain" in cases: chain(check, names)
    if "booster" in cases: booster(check)
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
