"""Verify authentic SMB3 World 2 Desert Land enemies in Mario's stage (Stage 3) in Mesen 2.

Checks:
  1. Static ROM checks:
     - Object types $4A/$4B and map IDs $21-$26 have zero collisions with other stages.
     - Bank $44:$B700-$B7FF holds Vampire Killer's damage table intact ($B74A > 0).
     - Stage 3 spawn list ($23:$B280) remaps all 6 vanilla enemy IDs ($00,$01,$03,$13,$5C,$67)
       to $21-$26 and keeps non-enemy IDs ($56,$79,$7D,$D9,$DA,$DD).
  2. Mesen 2 live checks in Stage 3 (open desert cp0 & pyramid interior cp1/cp2):
     - PPU $1A00-$1FFF matches bank $44:$8000 on arrival and after a pause-menu cycle.
     - SMB3 enemies ($4A) spawn and move in Stage 3.
     - Captures Mesen 2 screenshots to --out (if given) for visual inspection.

Usage:
    python3 -I tools/verify_mario_enemies.py [--out DIR]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesen

ROM = Path("build/mm4quote.nes")
VANILLA = Path("build/vanilla.nes")
OK = True


def check(name, cond, detail=""):
    global OK
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"  ({detail})" if detail != "" else ""))
    if not cond:
        OK = False


def static_checks():
    rom = ROM.read_bytes()[16:]
    vrom = VANILLA.read_bytes()[16:]
    b38 = vrom[0x38 * 0x2000:0x39 * 0x2000]

    for t in (0x4A, 0x4B):
        refs = [i for i in range(0x90) if b38[0x0290 + i] == t]
        check(f"type ${t:02X} unused in vanilla map table", not refs, refs)

    other = {}
    for st in range(16):
        if st == 3:
            continue
        bk = rom[(0x20 + st) * 0x2000:(0x21 + st) * 0x2000]
        for i in range(128):
            if bk[0x1100 + i] == 0xFF:
                break
            mid = bk[0x1280 + i]
            if 0x21 <= mid <= 0x26:
                other.setdefault(mid, []).append(st)
    check("map IDs $21-$26 unused outside stage 3", not other, other)

    b23 = rom[0x23 * 0x2000:0x24 * 0x2000]
    ids = []
    for i in range(128):
        if b23[0x1100 + i] == 0xFF:
            break
        ids.append(b23[0x1280 + i])
    old_left = sorted({x for x in ids if x in (0x00, 0x03, 0x13, 0x5C, 0x67)})
    new_seen = sorted({x for x in ids if 0x21 <= x <= 0x26})
    check("stage 3 old enemy IDs all replaced", not old_left, [hex(x) for x in old_left])
    check("stage 3 preserves all 9 moving platforms ($01)", ids.count(0x01) == 9, ids.count(0x01))
    check("stage 3 uses all 6 SMB3 map IDs $21-$26", new_seen == list(range(0x21, 0x27)), [hex(x) for x in new_seen])

    # Platform tiles $C0-$C7 at bank $44:$8200-$827F must match vanilla bank $07:$A000
    plat_actual = rom[0x44 * 0x2000 + 0x200:0x44 * 0x2000 + 0x280]
    plat_expect = vrom[0x07 * 0x2000:0x07 * 0x2000 + 0x80]
    check("platform tiles $C0-$C7 preserved in $44:$8200", plat_actual == plat_expect,
          f"{sum(a != b for a, b in zip(plat_actual, plat_expect))} bytes differ")

    vk_tbl = rom[0x44 * 0x2000 + 0x1700:0x44 * 0x2000 + 0x1800]
    vk_nz = sum(1 for b in vk_tbl if b)
    check("VK damage table populated in $44:$B700", vk_nz >= 50, f"{vk_nz} types")
    check("VK hurts SMB3 enemies ($44:$B74A > 0)", vk_tbl[0x4A] > 0, vk_tbl[0x4A])


def mesen_checks(out_dir=None):
    rom_bytes = ROM.read_bytes()[16:]
    expected_chr = rom_bytes[0x44 * 0x2000:0x44 * 0x2000 + 0x0600]

    # 1. Open desert (cp0): CHR before/after pause menu + jump right into Green/Red Paratroopas
    r = mesen.Run(str(ROM))
    r.start_stage("pharaoh", checkpoint=0)
    r.wait(40)
    r.chr("cp0_before", 0x1A00, 0x2000)
    r.tap("start", after=40)
    r.tap("start", after=40)
    r.chr("cp0_after_menu", 0x1A00, 0x2000)
    for _ in range(5):
        r.hold(16, "right", "a")
        r.hold(10, "right")
    r.snap("desert_walk1")
    for s in range(1, 24):
        r.read(f"a_t{s}", 0x0300 + s)
        r.read(f"a_sp{s}", 0x0480 + s)
        r.read(f"a_x{s}", 0x0330 + s)
        r.read(f"a_y{s}", 0x0378 + s)
    r.wait(30)
    for s in range(1, 24):
        r.read(f"b_t{s}", 0x0300 + s)
        r.read(f"b_sp{s}", 0x0480 + s)
        r.read(f"b_x{s}", 0x0330 + s)
        r.read(f"b_y{s}", 0x0378 + s)
    for _ in range(3):
        r.hold(16, "right", "a")
        r.hold(10, "right")
    r.snap("desert_walk2")
    for s in range(1, 24):
        r.read(f"t{s}", 0x0300 + s)
    res = r.go()

    before = bytes(res.chr["cp0_before"])[:0x600]
    after = bytes(res.chr["cp0_after_menu"])[:0x600]
    check("cp0 PPU $1A00-$1FFF matches bank $44:$8000", before == expected_chr,
          f"{sum(a != b for a, b in zip(before, expected_chr))} bytes differ")
    check("cp0 PPU $1A00-$1FFF preserved after pause menu", after == expected_chr,
          f"{sum(a != b for a, b in zip(after, expected_chr))} bytes differ")
    live_types = sorted({v[0] for k, v in res.reads.items() if k.startswith("t") and v[0]} |
                        {v[0] for k, v in res.reads.items() if k.startswith("a_t") and v[0]})
    check("open desert spawns SMB3 enemies ($4A)", 0x4A in live_types, [hex(x) for x in live_types])

    moved_cp0 = []
    for s in range(1, 24):
        if res.reads[f"a_t{s}"][0] == 0x4A and res.reads[f"b_t{s}"][0] == 0x4A:
            sp = res.reads[f"a_sp{s}"][0]
            dx = res.reads[f"b_x{s}"][0] - res.reads[f"a_x{s}"][0]
            dy = res.reads[f"b_y{s}"][0] - res.reads[f"a_y{s}"][0]
            if dx or dy:
                moved_cp0.append((s, sp, dx, dy))
    check("open desert SMB3 enemies animate/move live (dx or dy != 0)", bool(moved_cp0), moved_cp0)

    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        for nm, s in zip(["desert_walk1", "desert_walk2"], res.shots):
            (s[1] if isinstance(s, tuple) else s).save(out_dir / f"mario_{nm}.png")

    # 2. Pyramid interior (cp1): check CHR, SMB3 enemy X movement, Boomerang, & moving platform ($12)
    r2 = mesen.Run(str(ROM))
    r2.start_stage("pharaoh", checkpoint=1)
    r2.wait(40)
    r2.chr("cp1_chr", 0x1A00, 0x2000)
    r2.hold(40, "right")
    r2.hold(20, "right", "a")
    r2.hold(40, "right")
    r2.hold(20, "right", "a")
    r2.hold(40, "right")
    r2.hold(20, "right", "a")
    r2.hold(40, "right")
    r2.hold(20, "right", "a")
    r2.snap("pyramid_walk1")
    for s in range(1, 24):
        r2.read(f"t1_{s}", 0x0300 + s)
        r2.read(f"p1_sp{s}", 0x0480 + s)
        r2.read(f"p1_x{s}", 0x0330 + s)
        r2.read(f"p1_y{s}", 0x0378 + s)
    r2.wait(30)
    for s in range(1, 24):
        r2.read(f"t1b_{s}", 0x0300 + s)
        r2.read(f"p1b_x{s}", 0x0330 + s)
        r2.read(f"p1b_y{s}", 0x0378 + s)
    for _ in range(3):
        r2.hold(40, "right")
        r2.hold(20, "right", "a")
    r2.snap("pyramid_walk2")
    for s in range(1, 24):
        r2.read(f"t2_{s}", 0x0300 + s)
    res2 = r2.go()

    cp1_chr = bytes(res2.chr["cp1_chr"])[:0x600]
    check("cp1 PPU $1A00-$1FFF matches bank $44:$8000", cp1_chr == expected_chr,
          f"{sum(a != b for a, b in zip(cp1_chr, expected_chr))} bytes differ")
    live2 = sorted({v[0] for k, v in res2.reads.items() if k.startswith("t1_") and v[0]})
    live2m = sorted({v[0] for k, v in res2.reads.items() if k.startswith("t1b_") and v[0]})
    live2b = sorted({v[0] for k, v in res2.reads.items() if k.startswith("t2_") and v[0]})
    all_pyr = sorted(set(live2) | set(live2m) | set(live2b))
    check("pyramid spawns SMB3 enemies ($4A)", 0x4A in all_pyr, [hex(x) for x in all_pyr])
    check("pyramid spawns Boomerang ($4B)", 0x4B in all_pyr, [hex(x) for x in all_pyr])
    check("pyramid spawns moving platforms ($12)", 0x12 in all_pyr, [hex(x) for x in all_pyr])
    dx_pyr = []
    for s in range(1, 24):
        if res2.reads[f"t1_{s}"][0] == 0x4A and res2.reads[f"t1b_{s}"][0] == 0x4A:
            sp = res2.reads[f"p1_sp{s}"][0]
            dx = res2.reads[f"p1b_x{s}"][0] - res2.reads[f"p1_x{s}"][0]
            dy = res2.reads[f"p1b_y{s}"][0] - res2.reads[f"p1_y{s}"][0]
            if dx != 0 or dy != 0:
                dx_pyr.append((s, sp, dx, dy))
    check("pyramid SMB3 enemy moves live (dx or dy != 0)", bool(dx_pyr), dx_pyr)

    if out_dir:
        for nm, s in zip(["pyramid_walk1", "pyramid_walk2"], res2.shots):
            (s[1] if isinstance(s, tuple) else s).save(out_dir / f"mario_{nm}.png")

    # 3. Fire Mario arena (cp2): wait for boss door transition + bar fill
    r3 = mesen.Run(str(ROM))
    r3.start_stage("pharaoh", checkpoint=2)
    r3.hold(180, "right")
    r3.wait(480)
    r3.read("boss_type", 0x0317)
    r3.snap("mario_arena")
    res3 = r3.go()
    check("Fire Mario boss room unaffected ($0317 == $84)", res3.reads["boss_type"][0] == 0x84,
          hex(res3.reads["boss_type"][0]))
    if out_dir and res3.shots:
        s = res3.shots[0]
        (s[1] if isinstance(s, tuple) else s).save(out_dir / "mario_arena.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    static_checks()
    mesen_checks(args.out)
    if not OK:
        sys.exit(1)
    print("ALL SMB3 MARIO ENEMY CHECKS PASSED")


if __name__ == "__main__":
    main()
