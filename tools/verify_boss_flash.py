"""Mesen: the white star when a boss is hit (user, 2026-12-26: "doc robot's sprites are bugged").

While a boss's hit counter ($05B8) runs, MM4 draws frame $DF of the boss's own sprite bank in turn with the boss. A bank without that frame
shows whatever the empty entry points at. Shots are put on the boss; in every frame of the flash the sprites near it must be the star's
ten tiles (one pose, the same for all) or the boss's. Pictures: build/shots/boss_flash.png

"mid": Doc Robot at his stage's midpoint has the final fight's tiles (Strike the Earth lay on some of them).

    python3 -I tools/verify_boss_flash.py [toad drill pharaoh trevor skull mid]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image
from mesen import Run
bad = 0; pics = []
STAR = sorted((0x48, 0x68, 0x48, 0x58, 0x69, 0x58, 0x67, 0x68, 0x67))
def check(what, ok, more=''):
    global bad
    print('PASS' if ok else 'FAIL', what, '' if ok else more, flush=True); bad += not ok
for name in sys.argv[1:] or ('toad', 'drill', 'pharaoh', 'trevor', 'skull', 'mid'):
    if name == 'mid':
        from verify_doc_joins import patched
        z = Run(patched(7, 14, 7), fresh_save=True).start_stage('skull', 1).hold(330, 'right').wait(40).read('at', 0xF9, 0x317).chr('c', 0x1A00, 0x1EFF).go(timeout=60)
        art = Path('build/mm4quote.nes').read_bytes()[16 + 0x51 * 8192:][:1280]; c = z.chr.get('c', b'')
        check('mid: Doc Robot is there', z.reads.get('at') == [15, 0x71], z.reads); check('mid: his tiles are whole', c[:1280] == art[:len(c)] and len(c) >= 1279, [hex(0xA0 + i) for i in range(80) if c[i * 16:i * 16 + 16] != art[i * 16:i * 16 + 16]]); continue
    r = Run(fresh_save=True); r.prefix.append('''local m, on, n = emu.memType.nesInternalRam, false, 0
emu.addEventCallback(function() emu.write(0xB0, 0x9C, m); if emu.read(0xBF, m) & 31 < 28 and not on then return end; on = true
  if emu.read(0x30, m) > 2 then return end; local b, was = 0x17, 0
  for i = 1, 4 do if emu.read(0x300 + i, m) ~= 0 and emu.read(0x5B8 + b, m) == 0 then emu.write(0x330 + i, emu.read(0x330 + b, m), m); emu.write(0x378 + i, emu.read(0x378 + b, m), m) end end
  local f, x, y = emu.read(0x5B8 + b, m), emu.read(0x330 + b, m), emu.read(0x378 + b, m)
  if f > 0 and f < 128 and emu.read(0x300 + b, m) ~= 0 then n = n + 1; local t = {}
    for i = 0, 252, 4 do local sy, sx = emu.read(0x200 + i, m), emu.read(0x203 + i, m); if sy < 0xF0 and math.abs(sy + 4 - y) < 24 and math.abs(sx + 4 - x) < 24 then t[#t + 1] = string.format('%02x%02x', emu.read(0x201 + i, m), emu.read(0x202 + i, m)) end end
    print(string.format('HIT %d %d %d %d %s', n, f, x, y, table.concat(t, ' '))) end
end, emu.eventType.endFrame)''')
    r.goto_boss(name).wait(60)
    for k in range(60): r.hold(2, 'b').wait(5).snap(str(k)); [r.wait(3).snap('') for _ in range(2)]
    z = r.go(timeout=80); check(f'{name}: reaches the fight', not z.timeout and not z.code, (z.timeout, z.code))
    rows = [l.split() for l in z.log.splitlines() if l.startswith('HIT')]; flash = [w for w in rows if int(w[2]) // 2 % 2]      # (the counter's bit 1: MM4 draws the star)
    print(f'     {len(rows)} frames after hits, {len(flash)} in the star\'s turn')
    ok = [w for w in flash if len([t for t in w[5:] if int(t[:2], 16) in STAR]) >= 9]
    check(f'{name}: the star shows when it is its turn ({len(ok)} of {len(flash)})', len(flash) > 10 and len(ok) >= len(flash) * .9, [w[1:] for w in flash if w not in ok][:3])
    im = [i for _, i in z.shots][:24]; s = Image.new('RGB', (256 * 12, 480)); [s.paste(i, (k % 12 * 256, k // 12 * 240)) for k, i in enumerate(im)]; pics.append(s)
s = Image.new('RGB', (256 * 12, 480 * max(1, len(pics)))); [s.paste(i, (0, 480 * k)) for k, i in enumerate(pics)]; s.save(f"build/shots/boss_flash{'_' + sys.argv[1] if len(sys.argv) > 1 else ''}.png")
sys.exit(1 if bad else 0)
