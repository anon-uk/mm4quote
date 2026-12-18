"""Reference recordings of Mega Man 3's eight Robot Master fights (build/mm3/mm3.nes, Mesen),
for Doc Robot's paired MM3 weapons: the weapons' sprites (OAM, CHR, palettes) and their
movement as the original game runs it. Route: stage select -> stage; $6F (furthest
checkpoint screen) = the stage's second checkpoint ($AAF8+1 of the stage bank), then a pit
death respawns there; walk right (HP $A2 held, jumping when stuck) until a Robot Master's
main routine (or any $C0+ routine in the boss slot $1F) runs; then stand, firing every 30 frames, and record. Fixtures are those
writes only. Writes build/mm3/bosses/<name>.json and .png.
    python3 -I tools/mm3_boss_probe.py [name ...]
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import mesen, mm3spr

# name: (stage, cursor moves from the centre, the boss's main routine index)
BOSSES = {"needle": (0, ("up", "right"), 0xC0), "magnet": (1, ("down",), 0xC1),
          "gemini": (2, ("down", "left"), 0xD6), "hard": (3, ("left",), 0xD0),
          "top": (4, ("right",), 0xC2), "snake": (5, ("up",), 0xD4),
          "spark": (6, ("up", "left"), 0xD2), "shadow": (7, ("down", "right"), 0xC3)}
WALK, FIGHT = 2400, 1200
CHR_ONLY = "--chr" in sys.argv          # quick: sprite CHR/palette 100 frames into the fight
WALK_LUA = r"""elseif s[1] == "walk3" then
      if left < 0 then left = s[2]; lastx = -1; stuck = 0; t = 0 end
      local x = rd(0x380) * 256 + rd(0x360)
      if x == lastx then stuck = stuck + 1 else stuck = 0 end
      lastx = x; t = t + 1
      emu.write(0xA2, 0x9C, emu.memType.nesDebug)
      local boss = false
      for k = 0x10, 0x1F do
        if rd(0x300 + k) >= 0x80 and (rd(0x320 + k) == s[3] or (k == 0x1F and rd(0x320 + k) >= 0xC0)) then boss = true end
      end
      left = left - 1
      if boss and t > 30 then print("BOSS_AT " .. t); left, pad, i = -1, {}, i + 1
      elseif left <= 0 then print("TIMEOUT walk"); emu.stop(3) return
      else
        pad = {right = true}
        if stuck > 6 and (t // 16) % 2 == 1 then pad.a = true end
        return
      end
    elseif s[1] == "write" then"""

def probe(name):
    st, moves, main = BOSSES[name]
    cp2 = mm3spr.MM3().rd(st, 0xAAF9)
    r = object.__new__(mesen.Run); r.rom = os.path.abspath(str(mm3spr.ROM)); r.steps = []
    r.wait(400)
    for _ in range(2): r.hold(6, "start").wait(120)
    for mv in moves: r.hold(6, mv).wait(20)
    r.hold(6, "start").wait(800)            # (Hard Man's stage loads slower than 500)
    r.write(0x6F, cp2)
    for _ in range(6): r.write(0x3C0, 0xF0).write(0x3E0, 1).wait(1)
    r.wait(320)
    r.steps.append(f'{{"walk3",{WALK},{main}}}')
    for f in range(101 if CHR_ONLY else FIGHT):
        r.write(0xA2, 0x9C)
        r.hold(1, "b") if f % 30 < 2 else r.wait(1)
        if f % 2 == 0:
            r.read(f"o{f}", *[a + k for a in (0x300, 0x320, 0x5C0, 0x360, 0x3C0, 0x4A0) for k in range(0x10, 0x20)])
        if f % 10 == 0:
            r.read(f"m{f}", *range(0x200, 0x300))
        if f % 100 == 0:
            r.chr(f"c{f}", 0x1000, 0x1FFF, "nesPpuMemory").chr(f"p{f}", 0, 31, "nesPaletteRam").snap(f"s{f}")
    saved = mesen.LUA_HEAD
    mesen.LUA_HEAD = saved.replace('elseif s[1] == "write" then', WALK_LUA, 1)
    try:
        res = r.go(timeout=900)
    finally:
        mesen.LUA_HEAD = saved
    out = dict(name=name, stage=st, timeout=res.timeout, boss_at=[l for l in res.log.splitlines() if l.startswith("BOSS_AT")],
               objects={f: res.reads.get(f"o{f}") for f in range(0, FIGHT, 2)},
               oam={f: res.reads.get(f"m{f}") for f in range(0, FIGHT, 10)},
               chr={f: res.chr[f"c{f}"].hex() for f in range(0, FIGHT, 100) if f"c{f}" in res.chr},
               pal={f: res.chr[f"p{f}"].hex() for f in range(0, FIGHT, 100) if f"p{f}" in res.chr})
    os.makedirs("build/mm3/bosses", exist_ok=True)
    if CHR_ONLY:
        json.dump(dict(chr=out["chr"], pal=out["pal"], boss_at=out["boss_at"]), open(f"build/mm3/bosses/{name}_chr.json", "w"))
        if res.shots: res.save_grid(f"build/mm3/bosses/{name}_chr.png", cols=2)
        print(name, "chr", res.timeout, out["boss_at"], sum(bytes.fromhex(out["chr"].get(0, ""))), flush=True)
        return
    json.dump(out, open(f"build/mm3/bosses/{name}.json", "w"))
    if res.shots: res.save_grid(f"build/mm3/bosses/{name}.png", cols=4)
    mains = sorted({v[16 + k] for v in out["objects"].values() if v for k in range(16) if v[k] >= 0x80})
    print(name, "timeout", res.timeout, out["boss_at"], "main ids", [hex(x) for x in mains], flush=True)

for n in ([a for a in sys.argv[1:] if a != "--chr"] or BOSSES):
    probe(n)
