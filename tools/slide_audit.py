# Find 1-metatile-high (16 px) horizontal passages in every stage: the spots
# Mega Man can only get through by sliding. Uses the same lookups as the
# terrain probe at $3ED2FC:
#   stage bank = $20 + stage id ($22)
#   $B500[screen]          -> screen id (stage screen list)
#   $A900 + id*$40         -> 8x8 grid of 32x32 blocks
#   $A500 + block*4        -> 2x2 metatiles (TL, TR, BL, BR)
#   $A400[metatile] & $10  -> solid
import sys
rom = open("build/vanilla.nes", "rb").read()[16:]
def rd(bank, addr, n=1):
    o = bank * 0x2000 + (addr & 0x1FFF)
    return rom[o:o + n]

def screen_grid(bank, sid):
    g = [[False] * 16 for _ in range(16)]
    layout = rd(bank, 0xA900 + sid * 0x40, 0x40)
    for i, blk in enumerate(layout):
        by, bx = (i >> 3) * 2, (i & 7) * 2
        mts = rd(bank, 0xA500 + blk * 4, 4)
        for k, mt in enumerate(mts):
            g[by + (k >> 1)][bx + (k & 1)] = bool(rd(bank, 0xA400 + mt)[0] & 0x10)
    return g

def screen_list(bank):
    out = []
    for v in rd(bank, 0xB500, 0x40):
        if v >= 0x30:
            break
        out.append(v)
    return out

total = 0
for stage in range(16):
    bank = 0x20 + stage
    seen = set()
    for pos, sid in enumerate(screen_list(bank)):
        if sid in seen:
            continue
        seen.add(sid)
        g = screen_grid(bank, sid)
        for y in range(1, 14):
            run = []
            for x in range(16 + 1):
                ok = x < 16 and not g[y][x] and g[y - 1][x] and g[y + 1][x]
                if ok:
                    run.append(x)
                elif len(run) >= 2:
                    edge = " (touches screen edge)" if run[0] == 0 or run[-1] == 15 else ""
                    print(f"stage {stage:02X} screen#{pos:02X} (id {sid:02X}) row {y:2d} cols {run[0]:2d}-{run[-1]:2d}  "
                          f"px x={run[0]*16}-{run[-1]*16+15} y={y*16}-{y*16+15}{edge}")
                    total += 1
                    run = []
                else:
                    run = []
print(f"{total} one-tile-high passages (>= 2 tiles long)")
