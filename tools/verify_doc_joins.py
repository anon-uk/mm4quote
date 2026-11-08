"""Mesen: every join of Doc Robot's stage (tools/doc_mm3_stage.py: MM3's Doc Robot stages joined
at shutter doors) opens, carries Quote into the next stage, and swaps the tiles behind a black pan.
Fixtures (stated; they prove the doors and transitions, not the terrain in between):
  - a ROM copy whose checkpoint 1 is the first screen of the room that ends in the door
    (the fixed-bank checkpoint table at $C8E3 and Plains_Start's room immediate patched);
  - Quote's HP held; he is carried right 3 px a frame in the middle of the open, spike-free 3-cell column span nearest row 6
    of each column (read from the ROM's own stage banks), then set on the door's floor and
    walks into the door by himself.
Checks: the room ($2B) advances, Quote reaches the next screen alive (state $30 never 7/10),
the background palette is all black while the camera pans into another stage and not black after
it (a door within one stage, Shadow -> its corridor, pans normally).
The corridor -> arena door is checked from the real checkpoint 2. Also Gemini's climb out of its
flooded screen: a vertical room change between data banks, by input after a carry (see climb()).
    python3 -I tools/verify_doc_joins.py
"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
import mesen

B = 8192
ROMP = Path("build/mm4quote.nes")
STAGE = json.load(open("hack/gen/docrobot_stage.json"))
SYM = {l.split(";")[1].strip().rstrip(":"): int(l.split()[1][1:-1], 16)
       for l in Path("build/mm4quote.sym").read_text().splitlines() if l.startswith("base $")}

def room_first_screens():
    out, s = [], 0
    for _, scr in STAGE["rooms"]:
        out.append(s); s += len(scr)
    return out

def collision(rom, screen):
    d = rom[16 + (0x73 + screen // 4) * B:16 + (0x74 + screen // 4) * B]
    sid = d[0x1500 + screen]
    g = [[0] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            blk = d[0x900 + sid * 64 + (y // 2) * 8 + x // 2]
            m = d[0x500 + blk * 4 + (y % 2) * 2 + x % 2]
            g[y][x] = d[0x400 + m] & 0xF0
    return g

def patched(screen, room):
    r = bytearray(ROMP.read_bytes())
    for fixed in (0x3E, 0x7E):
        o = 16 + fixed * B + 0x08E3
        r[o], r[o + 1] = screen, room
    o = 16 + 0x50 * B + (SYM["Plains_Start.megaMid"] - 0x8000)
    assert r[o] == 0xA9, hex(r[o])
    r[o + 1] = room
    p = Path(f"build/docrobot/joins/cp_{screen}.nes"); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(r)
    return str(p)

def main():
    fails = []
    def check(ok, msg):
        print("PASS" if ok else "FAIL", msg)
        if not ok: fails.append(msg)

    firsts = room_first_screens()
    rom = ROMP.read_bytes()
    for k, door in enumerate(STAGE["doors"]):
        out, inn, rows = door["out"], door["inn"], door["rows"]
        room = max(r for r, s0 in enumerate(firsts) if s0 <= out)
        start = firsts[room]
        path = patched(start, room) if start else str(ROMP)
        run = mesen.Run(path).start_stage("skull", checkpoint=1 if start else 0)
        x = start * 256 + 128
        target = out * 256 + 200
        grids = {}
        prev = 6
        while x < target:
            x = min(target, x + 3)
            s = x >> 8
            if s not in grids: grids[s] = collision(rom, s)
            g = grids[s]; c = (x & 255) >> 4
            ok = lambda rr: all(g[k2][c] == 0 for k2 in (rr - 1, rr, rr + 1)) and all(g[k2][c] != 0x30 for k2 in (rr - 2, rr + 2) if 0 <= k2 < 16)
            ok2 = lambda rr: all(g[k2][c] == 0 for k2 in (rr - 1, rr)) and all(g[k2][c] != 0x30 for k2 in (rr - 2, rr + 1) if 0 <= k2 < 16)
            cands = [r2 for r2 in range(1, 14) if ok(r2)] or [r2 for r2 in range(1, 15) if ok2(r2)]
            row = min(cands, key=lambda r2: abs(r2 - prev)) if cands else prev
            prev = row
            run.write(0xB0, 0x9C).write(0x330, x & 255).write(0x348, x >> 8).write(0x378, row * 16 + 8).write(0x3F0, 0).write(0x3D8, 0)
            run.hold(1, "right")
        run.write(0x378, (rows[-1] + 1) * 16 - 12)
        for f in range(240):
            run.write(0xB0, 0x9C).hold(1, "right").read(f"r{f}", 0x2B, 0xF9, 0x330, 0x348, 0x30)
            if f % 4 == 0: run.chr(f"p{f}", 0, 15, "nesPaletteRam")
        run.snap("arrived")
        res = run.go(timeout=500)
        rd = [res.reads[f"r{f}"] for f in range(240)]
        pals = [res.chr[f"p{f}"] for f in range(0, 240, 4)]
        advanced = any((v[0] & 15) == (room + 1) & 15 for v in rd)
        arrived = rd[-1][3] >= inn
        alive = all(v[4] not in (7, 10) for v in rd)
        black = any(all(b == 0x0F for b in p) for p in pals)
        lit = not all(b == 0x0F for b in pals[-1])
        check(advanced and arrived and alive, f"join {k} ({STAGE['rooms'][room][0]} -> {STAGE['rooms'][room + 1][0]}): door opens, room advances, Quote reaches screen {inn} alive")
        same = STAGE["rooms"][room][0] == STAGE["rooms"][room + 1][0]
        if same: check(not black, f"join {k}: same stage's tiles, no black pan (an ordinary MM4 door)")
        else: check(black and lit, f"join {k}: background black during the pan, lit after")
        if os.environ.get("JOINS_DEBUG"): print([tuple(v) for v in rd[::12]])
        res.save_grid(f"build/docrobot/joins/join_{k}.png", cols=1)
    climb(check, rom)
    sys.exit(1 if fails else 0)

def climb(check, rom):
    """Gemini's climb out of its flooded screen (a vertical room change between data banks):
    from the real checkpoint 1, carried (fixture) to the water tunnel of the screen before it, then
    by input only: swim through the tunnel (jump taps), MM4 pans into the one-screen room, swim up
    and left onto the ladder, climb into the room above"""
    firsts = room_first_screens()
    r1 = next(r for r, (n, _) in enumerate(STAGE["rooms"]) if n == "gemini")
    one = next(r for r, (n, scr) in enumerate(STAGE["rooms"]) if n == "gemini" and len(scr) == 1)
    s_tunnel, s_ladder = firsts[one] - 1, firsts[one]
    run = mesen.Run().start_stage("skull", checkpoint=1)
    x, target, prev = firsts[r1] * 256 + 128, s_tunnel * 256 + 176, 6
    while x < target:
        x = min(target, x + 3); g = collision(rom, x >> 8); c = (x & 255) >> 4
        ok3 = lambda rr: all(g[k][c] in (0, 0x60) for k in (rr - 1, rr, rr + 1)) and all(g[k][c] != 0x30 for k in (rr - 2, rr + 2) if 0 <= k < 16)
        ok2 = lambda rr: all(g[k][c] in (0, 0x60) for k in (rr - 1, rr)) and all(g[k][c] != 0x30 for k in (rr - 2, rr + 1) if 0 <= k < 16)
        cands = [k for k in range(1, 14) if ok3(k)] or [k for k in range(1, 15) if ok2(k)]
        row = min(cands, key=lambda k: abs(k - prev)) if cands else prev; prev = row
        run.write(0xB0, 0x9C).write(0x330, x & 255).write(0x348, x >> 8).write(0x378, row * 16 + 8).write(0x3F0, 0).write(0x3D8, 0).hold(1, "right")
    run.write(0x378, 11 * 16 + 4)
    for k in range(400):
        pads = (("right", "a") if k % 20 < 2 else ("right",)) if k < 160 else ("up", "left", "a") if k % 24 < 12 else ("up", "left")
        run.write(0xB0, 0x9C).hold(1, *pads).read(f"w{k}", 0x2B, 0xF9, 0x330, 0x348, 0x378, 0x30)
    run.snap("climbed")
    res = run.go(timeout=500)
    rd = [res.reads[f"w{k}"] for k in range(400)]
    ladder = any(v[5] == 3 for v in rd)
    up = any((v[0] & 15) == one + 1 and v[1] == s_ladder + 1 for v in rd)
    alive = all(v[5] not in (7, 10) for v in rd)
    check(ladder and up and alive, f"Gemini's climb: through the tunnel into room {one}, onto the ladder, up into room {one + 1} "
          f"(screen {s_ladder + 1}, a vertical change between data banks), alive")
    res.save_grid("build/docrobot/joins/climb.png", cols=1)

if __name__ == "__main__":
    main()
