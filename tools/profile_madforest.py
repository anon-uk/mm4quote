"""Mad Forest CPU profile in Mesen: cycles a frame spent in CV3's engine (CB_Frame, bank $41)
and in the CV3 sprite draw (CB_Draw, bank $45), and MM4's whole frame (NMI to the scheduler's first idle loop, $FEBB),
while Mega Man walks right from a start point (kept alive: this measures load, not play).
A frame has 29780 CPU cycles; more than that in a frame's work means a lag frame.
Usage: python3 -I tools/profile_madforest.py [checkpoint 0-2] [frames] [--rom=PATH] [--route=N: start after N steps of the protected route]   (Mesen)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from mesen import Run


def sym(name):
    m = re.search(rf"base \$([0-9a-f]+); {name}:", (ROOT / "build/mm4quote.sym").read_text())
    return int(m.group(1), 16)


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    cp = int(args[0]) if args else 2
    frames = int(args[1]) if len(args) > 1 else 300
    a = {k: sym(k) for k in ("CB_Frame", "MF_CBFrameRet", "CB_Draw", "Core_CBDrawRet", "CV3R_Frame", "CB_Proxies")}
    lua = f"""
local cyc = function() return emu.getState()["cpu.cycleCount"] end
local rdb = function(x) return emu.read(x, emu.memType.nesDebug) end
local nmi0, f0, d0, fsum, dsum, on, last, calls = 0, 0, 0, 0, 0, false, 0, 0
emu.addEventCallback(function()
  local c = cyc()
  f0, d0, v0, p0 = 0, 0, 0, 0     -- a call interrupted by the NMI is not timed
  if on and rdb(0x300) == 1 and rdb(0x7D69) == rdb(0x7D60) then print(string.format("PROF %d %d %d %d %d", last - nmi0, fsum, dsum, rdb(0x7D60), calls)) end
  on = rdb(0x7D60) < 10 and rdb(0x22) == 6
  nmi0, fsum, dsum, calls = c, 0, 0, 0
end, emu.eventType.nmi)
emu.addMemoryCallback(function() if on and rdb(0xF5) == 0x41 then f0 = cyc() end end, emu.callbackType.exec, {a['CB_Frame']})
emu.addMemoryCallback(function() if on and f0 > 0 and rdb(0xF5) == 0x41 then fsum = fsum + cyc() - f0; print("CALLF " .. (cyc() - f0)); f0 = 0 end end, emu.callbackType.exec, {a['MF_CBFrameRet']})
local v0, p0 = 0, 0
emu.addMemoryCallback(function() if on and rdb(0xF6) == 0x7C then v0 = cyc() end end, emu.callbackType.exec, {a['CV3R_Frame']})
emu.addMemoryCallback(function() if on and rdb(0xF5) == 0x41 and v0 > 0 then print("CALLV " .. (cyc() - v0)); v0 = 0; p0 = cyc() end end, emu.callbackType.exec, {a['CB_Proxies']})
emu.addMemoryCallback(function() if on and rdb(0xF5) == 0x41 and p0 > 0 then print("CALLP " .. (cyc() - p0)); p0 = 0 end end, emu.callbackType.exec, {a['MF_CBFrameRet']})
emu.addMemoryCallback(function() if on and rdb(0xF5) == 0x45 then d0 = cyc() end end, emu.callbackType.exec, {a['CB_Draw']})
emu.addMemoryCallback(function() if on and d0 > 0 then dsum = dsum + cyc() - d0; print("CALLD " .. (cyc() - d0)); d0 = 0 end end, emu.callbackType.exec, {a['Core_CBDrawRet']})
emu.addMemoryCallback(function() if calls == 0 then last = cyc() end; calls = calls + 1 end, emu.callbackType.exec, 0xFEBB)   -- MM4's scheduler idles: all tasks wait
emu.addMemoryCallback(function() if on then print("CALLN " .. (cyc() - nmi0)) end end, emu.callbackType.exec, 0xC126)
"""
    route = next((int(x.split("=", 1)[1]) for x in sys.argv if x.startswith("--route=")), None)
    if route is not None:               # the protected route (verify_madforest_route) up to mark N
        sys.argv.append("--protect")
        import verify_madforest_route as V
        V.ROUTE = V.ROUTE[:route]
        runs, _, _ = V.generate()
        cp = 0
    r = Run(rom=next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--rom=")), "build/mm4quote.nes"), zero_ram=True, fresh_save=True).start_stage("dive", checkpoint=cp)
    r.prefix.append(lua)
    if route is not None:
        for n, b in runs:
            for _ in range(n):
                r.write(0x3C, 0x10).write(0xB0, 0x9C).hold(1, *b)
    for i in range(frames):
        r.write(0x3C, 0x10).write(0xB0, 0x9C).hold(1, "right", "b") if i % 8 < 2 else \
            r.write(0x3C, 0x10).write(0xB0, 0x9C).hold(1, "right")
    res = r.go(timeout=600)
    rows = [r for r in [tuple(int(v) for v in l.split()[1:]) for l in res.log.splitlines() if l.startswith("PROF ")]]
    rows = rows[-frames:]                # the walk at the end
    if not rows:
        sys.exit("no profile rows (Mesen stopped?)")
    busy = sorted(r[0] for r in rows)
    f = sorted(r[1] for r in rows)
    d = sorted(r[2] for r in rows)
    pct = lambda v, q: v[min(len(v) - 1, int(len(v) * q))]
    print(f"checkpoint {cp}, {len(rows)} frames (cycles: median / 90% / max)")
    print(f"  MM4 frame work (NMI -> scheduler idle): {pct(busy, .5)} / {pct(busy, .9)} / {busy[-1]}")
    print(f"  CV3 engine (CB_Frame):              {pct(f, .5)} / {pct(f, .9)} / {f[-1]}")
    print(f"  CV3 sprites (CB_Draw):              {pct(d, .5)} / {pct(d, .9)} / {d[-1]}")
    cf = sorted([int(l.split()[1]) for l in res.log.splitlines() if l.startswith("CALLF ")][-frames:])
    cd = sorted([int(l.split()[1]) for l in res.log.splitlines() if l.startswith("CALLD ")][-frames:])
    cv = sorted([int(l.split()[1]) for l in res.log.splitlines() if l.startswith("CALLV ")][-frames:])
    cp_ = sorted([int(l.split()[1]) for l in res.log.splitlines() if l.startswith("CALLP ")][-frames:])
    cn = sorted([int(l.split()[1]) for l in res.log.splitlines() if l.startswith("CALLN ")][-frames:])
    if cn:
        print(f"  NMI handler: {pct(cn, .5)} / {pct(cn, .9)} / {cn[-1]}")
    if cv and cp_:
        print(f"  of CB_Frame: CV3's objects {pct(cv, .5)} / {pct(cv, .9)} / {cv[-1]}, proxies {pct(cp_, .5)} / {pct(cp_, .9)} / {cp_[-1]}")
    if cf and cd:
        print(f"  per call: CB_Frame {pct(cf, .5)} / {pct(cf, .9)} / {cf[-1]}, CB_Draw {pct(cd, .5)} / {pct(cd, .9)} / {cd[-1]}")
    lag = sum(1 for r in rows if r[4] == 0)
    print(f"  lag frames (no idle between two NMIs): {lag} of {len(rows)}")


if __name__ == "__main__":
    main()
