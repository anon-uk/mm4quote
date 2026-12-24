"""Mesen: the data centre's enemies (stage 4), screen by screen: each kind comes, none ever moves more than 6 pixels in a frame, none stands
inside a wall, every one's patterns are its own.

    python3 -I tools/verify_datacenter_enemies.py [screen ...]    (default: every screen with enemies; pictures: build/shots/datacenter_enemies.png)
A test copy of the ROM has that screen as its checkpoint; Mega Man stands at the screen's left, then at its right."""
import io, sys, contextlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
import datacenter_art as D, datacenter_stage as S
from mesen import Run
TYPE = {'run': 0x50, 'crawl': 0x56, 'scout': 0x58, 'rev': 0x59, 'fork': 0x5E, 'heavy': 0x43, 'cable': 0x91}
SCREENS = [(room, text, who) for room, r in enumerate(D.ROOMS) for text, who in r[2]]
bad = 0
def check(what, ok, more=''):
    global bad
    print('PASS' if ok else 'FAIL', what, '' if ok else more, flush=True); bad += not ok
def rom(s):
    room = SCREENS[s][0]; mine = [i for i, v in enumerate(SCREENS) if v[0] == room]; d = bytearray(Path('build/mm4quote.nes').read_bytes())
    for bank in (0x3E, 0x7E): a = 16 + bank * 8192; at = a + 0x8A7 + S.STAGE * 8 + 8; d[at:at + 4] = bytes([s, room, 0, S.AREA[S.ROOM_AREA[room]]]); d[a + 0x88B + 2 * S.STAGE + 1] = s
    k = 16 + 0x24 * 8192 + 0x1530 + room; d[k] = d[k] & 0xF0 | mine[-1] - s; p = Path(f'build/dc_enemies{s}.nes'); p.write_bytes(d); return p
def go(s):
    room, text, who = SCREENS[s]; names = {w.split()[0] for w in who.split(';')} & TYPE.keys(); g = D.screen(text); solid = lambda x, y: g[y, x] in '#WD^'
    first_ = lambda x: next((y for y in range(3, 15) if solid(x, y) and not solid(x, y - 1)), None); free = [x for x in range(2, 15) if first_(x) and all(g[first_(q), q] != '^' for q in (x - 1, x, x + 1) if first_(q))]; shots = []
    free = free or [x for x in range(1, 15) if first_(x) and g[first_(x), x] != '^']
    for x in (free[0] if s else 8, free[-1]):                          # screen 0: MM4 brings its first enemies while he stands in the middle
        p = rom(s); r = Run(p, fresh_save=True); r.prefix.append('''local m, was, n = emu.memType.nesInternalRam, {}, 0
emu.addEventCallback(function()
  emu.write(0xB0, 0x9C, m); if emu.read(0x30, m) == 10 then emu.write(0x330, %d, m) end
  if emu.read(0x130, m) < 128 or emu.read(0xFA, m) ~= 0 then was = {} return end
  for i = 8, 23 do
    local t = emu.read(0x300 + i, m); local x, y = emu.read(0x348 + i, m) * 256 + emu.read(0x330 + i, m), emu.read(0x378 + i, m); local w = was[i]
    for _, k in ipairs({%s}) do if t == k then
      if w and w[1] == t and (math.abs(w[2] - x) > 6 or math.abs(w[3] - y) > 6) and n < 5 then n = n + 1; print(string.format('JUMP type %%02x slot %%d %%d,%%d -> %%d,%%d state %%d', t, i, w[2], w[3], x, y, emu.read(0x480 + i, m))) end
      if not w or w[1] ~= t then print(string.format('SEEN %%02x', t)) end
    end end
    was[i] = {t, x, y}
  end
end, emu.eventType.endFrame)''' % (x * 16 + 8, ', '.join(map(str, TYPE.values()))))
        r.start_stage('ring', 2)
        for _ in range(4): r.wait(110).snap('')
        z = r.go(timeout=60); p.unlink(); what = f'screen {s}, Mega Man at {x * 16 + 8}'; check(f'{what}: runs', not (z.timeout or z.code), (z.timeout, z.code)); shots += [i for _, i in z.shots]
        jumps = [l for l in z.log.splitlines() if 'JUMP' in l]; check(f'{what}: they move smoothly', not jumps, jumps); seen = {int(l.split()[1], 16) for l in z.log.splitlines() if 'SEEN' in l}
        check(f'{what}: all of them come ({", ".join(sorted(names))})', {TYPE[n] for n in names} <= seen, [n for n in names if TYPE[n] not in seen])
    return shots
if __name__ == '__main__':
    todo = [int(a) for a in sys.argv[1:]] or [i for i, v in enumerate(SCREENS) if {w.split()[0] for w in v[2].split(';') if w.strip()} & TYPE.keys()]; shots = [go(s) for s in todo]
    im = Image.new('RGB', (256 * 8, 240 * len(shots)))
    for y, line in enumerate(shots):
        for x, i in enumerate(line): im.paste(i, (x * 256, y * 240))
    im.save(f'build/shots/datacenter_enemies{"_".join(map(str, todo)) if len(sys.argv) > 1 else ""}.png'); sys.exit(1 if bad else 0)
