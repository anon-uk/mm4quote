"""Mesen: Fire Mario's SMB3 sound effects (tools/mario_sfx.py) play at their trigger points in
his fight: the power-down (pipe) when his first bar empties, the jump and fireball sounds while
he fights, the bump when a fireball hits a wall, the power-up when Small Mario's time runs out.
A sound counts as playing on a frame when MM4's driver's current sound effect is its
placeholder ($D1:$D0 at the placeholder's end byte, as recorded in $60D3/$60D4) and its stream
pointer ($60D1/$60D2) advances; each sound's stream must reach its end (not cut) at least once,
except the jump and fire, which Quote's buster (priority 8) may cut.
Fixtures (stated): Quote's HP is held full and his Polar Star at level 2 ($6005/$6030); Mario is pinned for 8 frames and his HP set to 3 so
Quote's first shots empty his bar; the MMZ3 boss theme keeps playing ($60B3 = 6) throughout.
Does not prove how the sounds sound (tools/test_mario_sfx.py checks the register output frame by
frame on the 6502 interpreter; WAVs: tools/mario_sfx.py wav DIR).
    python3 -I tools/verify_mario_sfx.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import mesen, cpu6502, mario_sfx as M

rom = open("build/mm4quote.nes", "rb").read()[16:]
ends, streams = {}, {}
for i, name in enumerate(M.SOUNDS):                 # each sound's placeholder end and stream
    c = cpu6502.CPU(banks=(0x1E, 0x1F), rom=rom)
    c.a = M.FIRST_ID + i; c.call(0x8003)
    ends[(c.sram[0xD4], c.sram[0xD3])] = name
    start = c.sram[0xD2] << 8 | c.sram[0xD1]
    n = len(M.json.load(open(M.JSON))[name])
    for _ in range(n): c.call(0x8000)
    streams[name] = (start, c.sram[0xD2] << 8 | c.sram[0xD1])   # first byte, end

N = 2400                                          # the grow is at ~1260: ~1100 frames of Fire Mario after
r = mesen.Run().goto_boss("pharaoh").write(0xA0, 0).wait(10).write(0x450 + 23, 3).write(0xBF, 3)
for f in range(N):
    r.write(0xB0, 0x9C).write(0x6005, 2).write(0x6030, 2)   # Quote's HP; Polar Star level 2
    if f < 8: r.boss_pin("pharaoh")
    (r.hold(1, "b") if (f < 8 and f % 12 < 2) else r.wait(1))
    r.read(f"s{f}", 0xD0, 0xD1, 0x60D1, 0x60D2, 0x60D3, 0x60D4, 0x60B3, 0x510 + 23)
res = r.go(timeout=600)
rows = [res.reads[f"s{f}"] for f in range(N)]
seen = {n: [] for n in M.SOUNDS}
done = {n: 0 for n in M.SOUNDS}
music_ok = all(row[6] == 6 for row in rows)
cur = None
for f, (d0, d1, p0, p1, e0, e1, _, form) in enumerate(rows):
    name = ends.get((d1, d0)) if d1 and (d1, d0) == (e1, e0) else None
    if name:
        if name != cur: seen[name].append(f)
        if (p1 << 8 | p0) == streams[name][1]: done[name] += 1
    cur = name
fails = []
def check(ok, msg):
    print("PASS" if ok else "FAIL", msg)
    if not ok: fails.append(msg)
check(music_ok, "the MMZ3 boss theme plays throughout ($60B3 = 6)")
for n in M.SOUNDS:
    check(bool(seen[n]), f"{n}: played {len(seen[n])} times (first at frames {seen[n][:5]})")
for n in ("pipe", "power", "bump"):
    check(done[n] > 0, f"{n}: its stream reached its end")
check(any(done[n] for n in ("jump", "fire")), "a jump or fire stream reached its end")
check(seen["pipe"] and seen["power"] and seen["pipe"][0] < seen["power"][0], "power-down before power-up")
sys.exit(1 if fails else 0)
