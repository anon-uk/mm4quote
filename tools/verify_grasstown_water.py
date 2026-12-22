"""Grasstown's moving water (stage 1; user, 2026-12-22: "it's just the same water stacked on top of itself").
Static, from the ROM's own map: under water no cell starts with a surface pattern, no two rows of the canal are alike,
every canal surface, flow and fall is drawn with animated patterns, and collision codes are MM4's.
CPU: Grass_Tick's uploads are the drawings, step by step.
Mesen: starts on each of the 17 screens with water (checkpoint 1's page is changed in a copy of the ROM, a fixture; the
energy and height are held so that spikes and pits do not end the run) and reads the patterns while they move.
    python3 -I tools/verify_grasstown_water.py [--static] [--rom FILE] [--out DIR] [SCREEN...]
A run takes about 3 minutes; Mesen is locked per screen when MESEN_LOCK names a lock file."""
import fcntl, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grasstown_reskin as G, plains_build as B
A = sys.argv[1:]; opt = lambda n, d: A.pop(A.index(n) + 1) if n in A else d
PATH, OUT = opt("--rom", "build/mm4quote.nes"), opt("--out", None); only = [int(a) for a in A if a.isdigit()]
rom = open(PATH, "rb").read()[16:]; van = G.vanilla(); stage, vstage = G.bank(rom, G.STAGE_BANK), G.bank(van, G.STAGE_BANK)
fails = 0
def check(name, ok, info=""):
    global fails; fails += not ok; print(("PASS " if ok else "FAIL ") + name + (f" ({info})" if info else ""), flush=True)

grid = {s: G.vanilla_grid(stage, s)[0] for s in range(G.NSCREENS)}; WATER = (6, 8, 10, 12); cells = {}
for s in grid:
    vm, col = G.vanilla_grid(vstage, s); blank = G.vanilla_blank(van, vstage, vm)
    for r in range(15):
        for c in range(16):
            if col[r, c] in WATER and not (blank[r, c] and col[r, c] in (8, 10)):
                cells[s, r, c] = int(col[r, c]), tuple(stage[q * 256 + int(grid[s][r, c])] for q in range(4))
    if (G.vanilla_grid(stage, s)[1] != col).any(): check(f"screen {s}: collision codes are MM4's", False)
SCREENS = sorted({s for s, _, _ in cells})
top = {t for (s, r, c), (k, q) in cells.items() if k != 12 and (s, r - 1, c) not in cells for t in q[:2]}
bad = sorted({(s, r) for (s, r, c), (k, q) in cells.items() if (s, r - 1, c) in cells and set(q[:2]) & top})
check("no surface under water", not bad, "screen, row: " + str(bad) if bad else f"{len(cells)} water cells on {len(SCREENS)} screens")
bad = sorted({(s, r) for (s, r, c), (k, q) in cells.items() if k == 6 and cells.get((s, r - 1, c), (0, 0))[1] == q})
check("no two canal rows alike", not bad, "screen, row: " + str(bad) if bad else "")
still = sorted({(s, r) for (s, r, c), (k, q) in cells.items() if (k != 6 or (s, r - 1, c) not in cells) and min(q) < G.WATER_IDS})
check("surfaces, flows and falls are drawn with moving patterns", not still, "screen, row: " + str(still) if still else "")
check("canal only on the screens that animate it", {s for (s, r, c), (k, q) in cells.items() if k == 6} == set(G.POOL_SCREENS)
      and all(k == 6 for (s, r, c), (k, q) in cells.items() if s in G.POOL_SCREENS))
STEP = [bytes(B.chr_bytes([t.tobytes() for t in G.water_tiles(k)])) for k in range(16)]
pairs = lambda s: range(0, 3) if s in G.POOL_SCREENS else range(3, 7)

import cpu6502
c = cpu6502.CPU(banks=(0x50, 0x51), rom=rom); c.ram[0x22] = 1; c.ram[0x130] = 0x80
for s in (23, 11):
    c.ram[0xF9] = s; seen = {}; steps = []
    for f in range(330):
        c.ram[0x19] = c.ram[0x1A] = 0; c.call(0x8800)
        if not c.ram[0x19]: continue
        p = (c.ram[0x781] - 0x20) // 32; seen[p] = bytes(c.ram[0x783:0x7A3])
        if c.ram[0x780] != 0xF or p != max(pairs(s)): continue
        steps.append([k for k in range(16) if all(seen.get(q) == STEP[k][32 * q:32 * q + 32] for q in pairs(s))])
    n = 4 if s in G.POOL_SCREENS else 16
    check(f"uploads are the drawings in order, {'canal' if n == 4 else 'falls and flows'}",
          len(steps) > 30 and all(steps[1:]) and all((b[0] - a[0]) % n == 1 for a, b in zip(steps[1:], steps[2:])), f"{len(steps)} steps")

if "--static" not in A:
    from mesen import Run, ST_TELEPORT
    room = [r for r in range(16) for _ in range((vstage[0x1530 + r] & 15) + 1)]; data = open(PATH, "rb").read()
    at = 16 + 0x7E * 8192 + 0x8A7 + 1 * 8 + 1 * 4                    # $C8A7: stage * 8 + checkpoint * 4: page, room
    for s in only or SCREENS:
        p = f"build/_water{os.getpid()}.nes"; b = bytearray(data); b[at], b[at + 1] = s, room[s]; open(p, "wb").write(b)
        q = Run(rom=p, fresh_save=True); q.start_stage("toad", checkpoint=1); q.steps.pop(); q.wait(90)                  # not until he stands
        def hold(n):
            for _ in range(n): q.write(0xB0, 0x9C).write(0x378, 60).write(0x390, 0).wait(1)
        hold(30); q.read("at", 0xF9, 0x22, 0x30, 0x6051)
        for i in range(24): q.chr(f"w{i}", 0xF20, 0xFFF).snap(f"s{s}"); hold(4)
        q.read("end", 0xF9, 0x22, 0x30, 0x6051)
        with open(os.environ.get("MESEN_LOCK", os.devnull), "a") as lock:
            if "MESEN_LOCK" in os.environ: fcntl.flock(lock, fcntl.LOCK_EX)
            z = q.go(timeout=120)
        os.remove(p); a, e = z.reads.get("at", [0] * 4), z.reads.get("end", [0] * 4); w = [z.chr.get(f"w{i}", b"") for i in range(24)]
        seen = {j: {x[32 * j:32 * j + 32] for x in w} for j in pairs(s)}
        check(f"screen {s}: drawn, alive, and every moving pattern goes through its steps",
              z.code == 0 and not z.timeout and a[:2] == e[:2] == [s, 1] and e[2] != 7 and all(len(v) >= 3 and v <= {k[32 * j:32 * j + 32] for k in STEP} for j, v in seen.items()),
              f"screen {a[0]}, {[len(v) for v in seen.values()]} pictures of each pair")
        if OUT: os.makedirs(OUT, exist_ok=True); [im.save(f"{OUT}/s{s:02}_{i:02}.png") for i, (_, im) in enumerate(z.shots)]
print("FAIL" if fails else "PASS"); sys.exit(bool(fails))
