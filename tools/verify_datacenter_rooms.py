"""Mesen: the data centre's rooms (stage 4). Every way from a room to the next (ladders, the drop, the door), and in every room a pause:
the whole picture (tiles, patterns, colours) must be the map's own, afterwards and after the menu.

    python3 -I tools/verify_datacenter_rooms.py [0 1 ... 9]      (default: all; pictures: build/shots/datacenter_rooms.png)
A test copy of the ROM has the room's last screen as its checkpoint; Mega Man is then put beside the exit and goes through it by controller."""
import io, sys, json, contextlib, pickle
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
import agents_art, datacenter_art as D, datacenter_stage as S
from mesen import Run
with contextlib.redirect_stdout(io.StringIO()): st = S.build()
G = [np.hstack([D.screen(t) for t, _ in r[2]]) for r in D.ROOMS]; HOW = [r[1] for r in D.ROOMS]; first = [sum(g.shape[1] // 16 for g in G[:i]) for i in range(len(G))]; names = list(D.AREAS)
bad = 0
def check(what, ok, more=''):
    global bad
    print('PASS' if ok else 'FAIL', what, '' if ok else more, flush=True); bad += not ok
def rom(room):
    """a copy whose checkpoint 2 is the last screen of this room"""
    d = bytearray(Path('build/mm4quote.nes').read_bytes()); s = first[room] + G[room].shape[1] // 16 - 1; rec = [s, room, 0, S.AREA[S.ROOM_AREA[room]]]
    for bank in (0x3E, 0x7E, 0xFE):
        a = 16 + bank * 8192; at = a + 0xC8A7 - 0xC000 + S.STAGE * 8 + 8; assert d[at:at + 2] == bytes((first[8], 8)), d[at:at + 4].hex(); d[at:at + 4] = bytes(rec); d[a + 0x88B + 2 * S.STAGE + 1] = s
    k = 16 + 0x24 * 8192 + 0xB530 - 0xA000 + room; d[k] &= 0xF0                 # and is one screen wide: MM4 counts a room's screens from the checkpoint
    p = Path(f'build/dc_room{room}.nes'); p.write_bytes(d); return p
def want(room, screen, came):
    """tiles of a screen 32 x 30, their patterns by number, its background colours"""
    g = np.array(st['screens'][screen], int); t = np.zeros((30, 32), int); pal = np.zeros((15, 16), int)
    if came and HOW[room - 1] == 'door': g[8:12, 0] = next(i for i, m in enumerate(st['mts']) if tuple(m[:4]) == (8, 9, 10, 11))     # shut behind him
    for y in range(15):
        for x in range(16): m = st['mts'][g[y, x]]; t[2 * y:2 * y + 2, 2 * x:2 * x + 2] = np.reshape(m[:4], (2, 2)); pal[y, x] = m[4] & 3
    a = S.ROOM_AREA[room]; pat = {}
    for k in ('all', a):
        for i, d in enumerate(st['parts'][k][1]): pat[st['parts'][k][0] + i] = d
    pat[0] = (bytes(16),); return t, pat, [c for p in D.AREAS[a] for c in p], pal
def same(what, z, n, room, screen):
    t, pat, colours, pal = want(room, screen, n in ('next', 'menu2')); nt, chr_ = z.chr[n + 'n'], z.chr[n + 't']; r = z.reads[n]
    check(f'{what}: in room {room}, screen {screen}', (r[0] & 15, r[1]) == (room, screen), r)
    base = 0x400 * (r[1] & 1 if r[2] == 0 else r[1] & 1); pages = [np.frombuffer(nt[k:k + 0x3C0], 'u1').reshape(30, 32) for k in (0, 0x400)]
    if room == 9:                                                       # an agent's own colours; the prompt's text
        own = [(v[0], v[1]) for v in agents_art.ROOM]; k = next((i for i, (a, b) in enumerate(own) if list(a) == r[4:7]), 0); colours = colours[:1] + list(own[k][0]) + colours[4:9] + list(own[k][1]) + colours[12:]; have_text = np.zeros((30, 32), bool); have_text[3:6, 9:23] = True
    else: have_text = np.zeros((30, 32), bool)
    diff = min(((p != t) for p in pages), key=lambda m: m.sum()); diff[:, 0] = False; diff &= ~have_text          # (the leftmost column is masked)
    k = int((pages[1] != t).sum() < (pages[0] != t).sum())
    check(f'{what}: every tile is the map\'s', not diff.any(), [(int(y), int(x)) for y, x in np.argwhere(diff)][:8] + [int(diff.sum())] + [(hex(pages[k][y, x]), hex(t[y, x])) for y, x in np.argwhere(diff)][:8])
    at = nt[k * 0x400 + 0x3C0:][:64]; have = np.array([[at[y // 2 * 8 + x // 2] >> (y % 2 * 4 + x % 2 * 2) & 3 for x in range(16)] for y in range(15)])
    check(f'{what}: every colour area is the map\'s', (have == pal).all(), [(int(y), int(x)) for y, x in np.argwhere(have != pal)][:8])
    wrong = [i for i in sorted(set(t.ravel())) if chr_[0x0000 + 16 * i:][:16] not in pat[i]]
    check(f'{what}: every pattern is the area\'s', not wrong, wrong[:10]); check(f'{what}: its colours', list(r[3:19]) == colours, [hex(v) for v in r[3:19]])
def look(r, n): return r.chr(n + 't', 0, 0xFFF).chr(n + 's', 0x1000, 0x1FFF).chr(n + 'n', 0, 0x7FF, 'nesNametableRam').read(n, 0x2B, 0xF9, 0xFC, *range(0x600, 0x610), 0x348, 0x330, 0x378, 0x30, 0xFA).snap(n)
def go(room):
    r = Run(rom(room), fresh_save=True); r.prefix.append('local hold, free = %s, %d; emu.addEvent' % ('true' if room < 7 else 'false', 72 if room == 3 else 0) + 'Callback(function() emu.write(0xB0, 0x9C, emu.memType.nesInternalRam); if free > 0 and emu.read(0x30, emu.memType.nesInternalRam) == 10 then emu.write(0x330, free, emu.memType.nesInternalRam) end; if hold then for i = 0x308, 0x316 do emu.write(i, 0, emu.memType.nesInternalRam) end end end, emu.eventType.endFrame)')
    r.prefix.append('''local shown, late, n = false, 0, 0                -- the interrupt is done with the PPU before the picture starts (line 261 is the last hidden one)
emu.addMemoryCallback(function(_, v) if v & 0x18 ~= 0 then shown = true end end, emu.callbackType.write, 0x2001, 0x2001)
emu.addMemoryCallback(function(_, v)
  if shown and emu.read(0x130, emu.memType.nesInternalRam) >= 128 then local s = emu.getState()["ppu.scanline"]; if s < 241 or s > 259 then n = n + 1; if n < 6 then print("LATE " .. s .. " frame " .. emu.getState()["frameCount"]) end end end
end, emu.callbackType.exec, 0xC0CF, 0xC0CF)''')
    r.start_stage('ring', 2).wait(60).until(0x30, 0); look(r, 'start'); r.tap('start', after=100).snap('menu').tap('start', after=130); look(r, 'menu1')
    g = G[room][:, -16:]; way = HOW[room]
    if way:
        def to(x, y, x0=128):                           # carried there 3 pixels a frame, so that the camera keeps up
            for v in list(range(x0, x, 3 if x > x0 else -3)) + [x] * 4: r.write(0x330, v).write(0x378, y).write(0x3F0, 0).wait(1)
        if way == 'up': x = next(x for x in range(16) if g[0, x] == 'H'); to(x * 16 + 8, 60); r.hold(110, 'up').wait(20).hold(130, 'up')
        elif way == 'down': x = next(x for x in range(16) if g[14, x] == 'H'); y = min(y for y in range(8, 15) if g[y, x] == 'H'); to(x * 16 + 8, y * 16 - 12); r.wait(10).hold(150, 'down')
        elif way == 'fall': x = next(x for x in range(16) if g[14, x] == '.'); to(x * 16 + 20, 180); r.wait(130)
        else: to(200, 170); r.wait(20).hold(300, 'right')
        r.wait(100)
        if room == 8: r.until(0x30, 0, limit=600).wait(5)       # (no pause while the agent's bar fills)
        look(r, 'next'); r.tap('start', after=100).tap('start', after=130); look(r, 'menu2')
    z = r.go(timeout=100); check(f'room {room}: runs', not (z.timeout or z.code), (z.timeout, z.code))
    if z.timeout or z.code: return z
    late = [l for l in z.log.splitlines() if 'LATE' in l]; check(f'room {room}: every frame\'s uploads fit into vertical blank', not late, late)
    s = first[room] + G[room].shape[1] // 16 - 1; same(f'{D.ROOMS[room][0]}, stage start', z, 'start', room, s); same(f'{D.ROOMS[room][0]}, after the menu', z, 'menu1', room, s)
    q = lambda a, b: [i for i in range(256) if z.chr[a + 's'][16 * i:][:16] != z.chr[b + 's'][16 * i:][:16]]; check('the sprites\' patterns after the menu', not q('start', 'menu1'), q('start', 'menu1'))
    if way: check('... and in the next room', not q('next', 'menu2'), q('next', 'menu2')); same(f'{D.ROOMS[room][0]} -> {D.ROOMS[room + 1][0]}', z, 'next', room + 1, s + 1); same(f'... after the menu', z, 'menu2', room + 1, s + 1)
    return z
if __name__ == '__main__':
    todo = [int(a) for a in sys.argv[1:]] or list(range(9)); shots = []
    for room in todo:
        z = go(room); shots += [i for n, i in z.shots]; Path(f'build/dc_room{room}.nes').unlink()
    im = Image.new('RGB', (256 * 5, 240 * (len(shots) + 4) // 5 + 240))
    for i, s in enumerate(shots): im.paste(s, (i % 5 * 256, i // 5 * 240))
    im.crop((0, 0, 1280, 240 * ((len(shots) + 4) // 5))).save(f'build/shots/datacenter_rooms{"" if len(todo) == 9 else "".join(map(str, todo))}.png')
    sys.exit(1 if bad else 0)
