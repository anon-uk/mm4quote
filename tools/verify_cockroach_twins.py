"""Mesen: the bosses of Dr. Cossack's stages (user, 2026-12-26: "the cockroach fight in that one cossack stage doesn't work").

The Twins ($22 = 10): from the door on; shots are put on whichever is there (their health is cut to 2 after a while): the first one explodes, the
second comes, explodes, and the stage ends. Pictures: build/shots/cockroach_twins.png

    python3 -I tools/verify_cockroach_twins.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run
bad = 0
def check(what, ok, more=''):
    global bad
    print('PASS' if ok else 'FAIL', what, '' if ok else more, flush=True); bad += not ok
d = bytearray(Path('build/mm4quote.nes').read_bytes())
for bank in (0x3E, 0x7E, 0xFE): a = 16 + bank * 8192 + 0x8A7 + 10 * 8 + 4; d[a:a + 4] = bytes([15, 3, 0, 0x50])      # its checkpoint: the screen before the boss
p = Path('build/cockroach.nes'); p.write_bytes(d); r = Run(p, fresh_save=True)
r.prefix.append('''local m, n, low, once = emu.memType.nesInternalRam, 0, 0, {}
local function say(k) if not once[k] then once[k] = true; print('SAY ' .. k .. ' ' .. n) end end
emu.addEventCallback(function() n = n + 1; emu.write(0xB0, 0x9C, m); emu.write(0x3C, 40, m); if emu.read(0x22, m) == 11 or once.second_dies and emu.read(0x30, m) >= 8 then say('stage_over') end
  if emu.read(0x2B, m) ~= 0x34 or emu.read(0x30, m) ~= 0 then return end
  for k = 0x317, 0x308, -1 do local y = emu.read(k, m)
    if y == 0x9E or y == 0xA2 then say(y == 0x9E and 'first' or 'second')
      if emu.read(k + 0x150, m) > 2 then low = low + 1; if low > 150 then emu.write(k + 0x150, 2, m); low = 0 end end
      for i = 1, 4 do if emu.read(0x300 + i, m) ~= 0 then emu.write(0x330 + i, emu.read(k + 0x30, m), m); emu.write(0x378 + i, emu.read(k + 0x78, m), m) end end end end
  for k = 0x317, 0x308, -1 do local y = emu.read(k, m); if y == 0xAB then say('first_explodes') elseif y == 0xAF then say('second_dies') end end      -- (hack/boss_health.asm)
end, emu.eventType.endFrame)''')
r.start_stage('ring', 1, stage=10).hold(200, 'right').wait(330)
for k in range(48): r.hold(3, 'b').wait(12).hold(3, 'b').wait(12).snap('')
z = r.go(timeout=80); p.unlink(); said = [l.split()[1] for l in z.log.splitlines() if l.startswith('SAY')]; z.save_grid('build/shots/cockroach_twins.png', 8)
check('the fight runs', not z.timeout and not z.code, (z.timeout, z.code))
for k in ('first', 'first_explodes', 'second', 'second_dies', 'stage_over'): check(k, k in said, said)
check('in this order', said == ['first', 'first_explodes', 'second', 'second_dies', 'stage_over'], said); sys.exit(1 if bad else 0)
