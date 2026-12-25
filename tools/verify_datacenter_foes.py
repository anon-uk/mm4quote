"""Mesen: what the data centre's enemies do (stage 4). Mega Man is held beside the enemy and fires; everything else is the game.

    python3 -I tools/verify_datacenter_foes.py [case ...]     cases: split charged crates conductor still moves grab places_a places_b places_c escape pause miss shoot twins fair
Pictures: build/shots/foes_CASE.png"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image
import verify_datacenter_enemies as V
from mesen import Run
import re
DCA = {k: int(v, 16) for k, v in re.findall(r'define DCA_(\w+) \$(\w+)', Path('hack/gen/datacenter_defs.asm').read_text())}
bad = 0
def check(what, ok, more=''):
    global bad
    print('PASS' if ok else 'FAIL', what, '' if ok else more, flush=True); bad += not ok
SCREEN = {name: next(i for i, v in enumerate(V.SCREENS) if any(w.split()[:1] == [name] for w in v[2].split(';'))) for name in V.TYPE}
def go(case, name, lua, play, block=5, screen=None):
    """lua: run every frame once the fight is on; t(i) type, o(a, i) a table's entry, find(type), at(x, y) puts Mega Man there, looking right"""
    p = V.rom(SCREEN[name] if screen is None else screen); q = Path(f'build/foe_{case}.nes'); p.rename(q); r = Run(q, fresh_save=True); r.prefix.append('''local m, n, once = emu.memType.nesInternalRam, 0, {}
local function o(a, i) return emu.read(a + i, m) end
local function t(i) return o(0x300, i) end
local function find(k, f) for i = 23, 8, -1 do if t(i) == k and (not f or f(i)) then return i end end end
local function count(k, f) local c = 0; for i = 8, 23 do if t(i) == k and (not f or f(i)) then c = c + 1 end end return c end
local function at(x, y) emu.write(0x330, x, m); emu.write(0x378, y, m); emu.write(0x3F0, 0, m); emu.write(0x3D8, 0, m); emu.write(0x420, 1, m); emu.write(0x528, o(0x528, 0) | 0x40, m) end
local function say(k, v) if not once[k] then once[k] = true; print('SAY ' .. k .. ' ' .. (v or '') .. ' at ' .. n) end end
emu.addEventCallback(function()
  emu.write(0xB0, 0x9C, m); if emu.read(0x30, m) == 10 then emu.write(0x330, %d, m); return end
  if menu then menu = menu + 1; PAD = (menu < 4 or menu > 120 and menu < 124) and {start = true} or nil; if menu == 90 then say('menu_y', o(0x378, 0)) end end   -- the pause menu, opened and closed
  if menu and menu < 200 or emu.read(0x130, m) < 128 or emu.read(0xFA, m) ~= 0 then return end
  if menu then menu = nil; last = nil; say('menu_closed') end; n = n + 1
  %s
end, emu.eventType.endFrame)''' % (block * 16 + 8, lua)); r.start_stage('ring', 2); play(r); z = r.go(timeout=70); q.unlink()
    im = [i for _, i in z.shots]
    if im:
        s = Image.new('RGB', (256 * 6, 240 * -(-len(im) // 6))); [s.paste(i, (k % 6 * 256, k // 6 * 240)) for k, i in enumerate(im)]; s.save(f'build/shots/foes_{case}.png')
    said = {l.split()[1]: l.split()[2:] for l in z.log.splitlines() if l.startswith('SAY')}; check(f'{case}: runs', not (z.timeout or z.code), (z.timeout, z.code)); return said
def fire(n, gap=14):
    def play(r):
        for k in range(n):
            r.hold(3, 'b').wait(gap)
            if k % 3 == 0: r.snap('')
    return play
def want(case, said, *names): [check(f'{case}: {v}', v in said, sorted(said)) for v in names]
def split():
    s = go('split', 'bug', f'''local b = find(0x50); if b and n > 60 then at(math.max(o(0x330, b) - 40, 20), o(0x378, b) - 3) end
  local c = count(0x50, function(i) return o(0x558, i) == {DCA['LING']} end); if c == 2 then say('two_small_ones') end; if once.two_small_ones and count(0x50) == 0 then say('both_gone') end''', fire(40), screen=9)
    want('split', s, 'two_small_ones')
def charged():
    s = go('charged', 'bug', f'''local b = find(0x50, function(i) return o(0x330, i) > 40 end); if b then say('bug') end; if n < 176 then at(40, 60) elseif b then at(math.max(o(0x330, b) - 40, 20), o(0x378, b) - 3) end      -- the shot before the charge goes past it
  if count(0x50, function(i) return o(0x558, i) == {DCA['LING']} end) > 0 then say('split') end; if once.bug and count(0x50) == 0 then say('gone') end''', lambda r: (r.wait(60), r.hold(120, 'b'), r.wait(40)), screen=5)
    want('charged', s, 'bug', 'gone'); check('charged: no small ones', 'split' not in s, s)
def crates():
    s = go('crates', 'dolly', '''local d = find(0x58); if d and n > 60 then local x = o(0x330, d) - 44; if x < 100 then x = 100 end; at(x, 178); say('crates_' .. o(0x4F8, d)); if o(0x408, d) == 0xCC then say('flat') end; if o(0x480, d) == 5 then say('races') end end
  if find(0x70, function(i) return o(0x510, i) == 0 end) then say('crate_flies') end; if once.flat and not d then say('gone') end''', fire(30))
    want('crates', s, 'crates_3', 'crates_2', 'crates_1', 'crate_flies', 'flat', 'gone')
def conductor():
    s = go('conductor', 'orch', '''local d = find(0x59); if d then say('conductor'); if count(0x5E) == 2 then say('two_workers') end
    local w = find(0x5E, function(i) return o(0x408, i) == 0x8E end); if w then say('wall') end; if count(0x5E, function(i) return o(0x480, i) == 1 end) > 0 then say('jump') end
    if n > 420 then at(math.max(o(0x330, d) - 50, 20), o(0x378, d) - 2) end
  elseif once.conductor then say('conductor_gone'); if count(0x5E, function(i) return o(0x480, i) == 2 end) > 0 then say('panic') end; if once.panic and count(0x5E) == 0 then say('workers_gone') end end''', lambda r: ([r.wait(60).snap('') for _ in range(7)], fire(12)(r), [r.wait(30).snap('') for _ in range(6)]), block=8)
    want('conductor', s, 'two_workers', 'wall', 'jump', 'conductor_gone', 'panic', 'workers_gone')
def still():
    s = go('still', 'capt', f'''local c = find(0x91); if c then local st = o(0x480, c); if o(0x4C8, c) == 4 then say('half_ticked') end; if st ~= 1 and o(0x558, c) == {int(DCA['CAPT0']) + 5} then say('five_ticks') end; if st == 1 and o(0x558, c) == {int(DCA['CAPT_SHUT'])} then say('all_nine') end; if st == 2 then say('shoots') end; if st == 1 then say('shut') end
    if once.shut and st == 1 then at(o(0x330, c) - 50, o(0x378, c) - 3) end elseif once.shut then say('gone') end''', lambda r: ([r.wait(35).snap('') for _ in range(6)], fire(20)(r)), block=5)
    want('still', s, 'half_ticked', 'five_ticks', 'all_nine', 'shut', 'gone'); check('still: it never shoots', 'shoots' not in s, s)
def moves():
    s = go('moves', 'capt', '''local c = find(0x91); if c then if o(0x480, c) == 2 then say('shoots') end; if o(0x480, c) == 1 and n > 200 then say('shut') end; local b = find(0x70, function(i) return o(0x510, i) == 2 end)
    if b then say('bolt'); if once.b and math.abs(once.b - o(0x378, b)) > 20 then say('bolt_flies') end; if not once.b then once.b = o(0x378, b) end end end''', lambda r: [r.hold(12, 'left').hold(12, 'right').snap('') for _ in range(18)], block=5)
    want('moves', s, 'shoots', 'bolt', 'bolt_flies'); check('moves: its eye stays open', 'shut' not in s, s)            # (he stood still while the screen came)
CURSOR = """PAD = nil; local c = find(0x91); local st = c and o(0x480, c); local x, y = o(0x330, 0), o(0x378, 0); local seen = c and o(0x558, c)
  if st == 1 then say('aims'); if find(0x70, function(i) return o(0x510, i) == 5 end) then say('corners') end end; if st == 2 then say('locks_on') end; if st == 3 then say('holds') end
  if st == 4 and seen == %(BUSY)d then say('hourglass') end; if st == 5 and seen == %(LOST)d then say('question_mark') end; if st == 0 and once.aims then say('waits_again') end
  if st == 3 then low = math.max(low or 0, y); high = math.min(high or 255, y); if last == 3 and math.abs(x - px) > 6 then say('jerks', x - px) end; if last == 3 and math.abs(o(0x378, c) + 15 - y) + math.abs(o(0x330, c) - x) > 6 then say('hand_off', x .. ',' .. y) end end
  if last == 3 and st ~= 3 then say('lets_go', x .. ',' .. y .. ',' .. high) end; if once.lets_go and o(0x30, 0) == 0 then say('lands') end; if c and o(0x408, c) & 0x80 > 0 then say('hurts') end
  """
def drag(case, more='', **k):
    """pictures at each change of the cursor's state too"""
    return go(case, 'cursor', CURSOR % dict(BUSY=int(DCA['CURSOR_BUSY']), LOST=int(DCA['CURSOR_LOST'])) + more + '; last = st; px = x', lambda r: [r.wait(14).snap('') for _ in range(36)], **{'screen': 12, 'block': 4, **k})
def grab():
    s = drag('grab'); want('grab', s, 'aims', 'corners', 'locks_on', 'holds', 'lets_go', 'hourglass', 'lands', 'waits_again'); check('grab: it hurts no one, he hangs right under the hand', not {'hurts', 'jerks', 'hand_off'} & s.keys(), s)
    x, y, high = map(int, s.get('lets_go', ['0,0,0'])[0].split(',')); check('grab: he was lifted and let go at one of the two places', high < 110 and min(abs(x - 24), abs(x - 56)) < 5, s.get('lets_go')); held(s, 'grab', 40, 219)
def held(s, case, a, b): t = int(s['lets_go'][2]) - int(s['holds'][1]) if {'lets_go', 'holds'} <= s.keys() else -1; check(f'{case}: held {t} frames', a <= t <= b)
PLACES = {1: (2, 128, 24), 3: (8, 216, 24), 9: (10, 216, 152), 11: (8, 176, 24), 12: (4, 24, 56), 14: (7, 208, 88), 17: (8, 104, 24)}      # screen: Mega Man's block, the two places
def places(some=PLACES):
    """every screen with a Cursor (1 11 14 17: one of the places is over the contacts)"""
    for k in some:
        s = drag(f'places{k}', screen=k, block=PLACES[k][0]); want(f'places{k}', s, 'holds', 'lets_go'); at = s.get('lets_go', ['0,0,0'])[0]
        check(f'places{k}: let go at one of the two, or at a wall before it: {at}', 16 <= int(at.split(',')[0]) <= 240 and not {'hurts', 'jerks', 'hand_off'} & s.keys(), s)
def places_a(): places((1, 3))
def places_b(): places((9, 11))
def places_c(): places((14, 17))
def escape():
    for case, press in (('jump', "{a = n % 4 < 2}"), ('wiggle', "n % 8 < 4 and {left = true} or {right = true}")):
        s = drag(case, f'if st == 3 then PAD = {press} end'); want(case, s, 'holds', 'lets_go', 'hourglass', 'lands'); held(s, case, 20, 45)
def pause():
    """the menu opened and closed while he hangs there"""
    s = drag('pause', "if st == 3 and y < 140 and not once.opens then say('opens'); menu = 1 end; if once.menu_closed and st == 3 then say('goes_on') end")
    want('pause', s, 'holds', 'menu_closed', 'goes_on', 'lets_go', 'lands'); check('pause: nothing jumps', not {'jerks', 'hand_off', 'hurts'} & s.keys(), s)
def miss():
    s = drag('miss', 'if st == 2 then PAD = {right = true} end'); want('miss', s, 'locks_on', 'question_mark', 'waits_again'); check('miss: it holds no one', 'holds' not in s or int(s['holds'][1]) > int(s['question_mark'][1]) + 100, s)
def shoot():
    s = drag('shoot', "if st == 4 then at(math.max(o(0x330, c) - 40, 20), o(0x378, c) - 2); PAD = {b = n % 16 < 3} end; if once.aims and not c then say('gone') end", block=2); want('shoot', s, 'gone')
    s = drag('dies', "if st == 3 and y < 130 then emu.write(0x300 + c, 0, m); say('killed') end; if once.killed and o(0x30, 0) == 0 then say('lands_free') end"); want('dies', s, 'holds', 'killed', 'lands_free')
NOTES = '''
  for i = 8, 23 do if t(i) == 0x70 and o(0x510, i) == 4 then local w, st = o(0x4F8, i), o(0x480, i); last = last or {}
    if st == 1 and last[i] == 0 then stops = (at_n == n and stops or 0) + 1; at_n = n; if stops == 6 then say('six_stop_at_once') end end
    if st == 2 and last[i] == 1 then order = (order or '') .. o(0x498, i); if #order == 6 then vol = (vol or 0) + 1; say('order_' .. vol, order); order = '' end end; last[i] = st elseif last then last[i] = nil end end
'''
def twins():
    s = go('twins', 'bal', NOTES + '''-- he falls in from the screen above
  if n == 20 then at(174, 200) end; came = came or (find(0x43) and n); if not came then return end; local n = n - came; local a, b = find(0x43, function(i) return o(0x510, i) == 0 end), find(0x43, function(i) return o(0x510, i) == 1 end)
  if a and b then if o(0x4B0, a) == 8 and o(0x408, a) == 0x13 then say('bar_fills') end; if o(0x4B0, a) == 16 and o(0x408, a) == 0xD3 and o(0x450, a) == 16 and o(0x450, b) == 16 then say('both_16') end
    if o(0x498, a) > o(0x498, b) + 60 then say('sides_changed') end; if o(0x3F0, a) == 3 and o(0x378, a) > 150 then say('swoops') end end
  if count(0x5E) == 2 then say('two_subagents') end
  if n > 1150 then local d = a or b; if d then at(math.max(o(0x330, d) - 40, 24), o(0x378, d) - 2) end end
  if b and not a then say('purple_gone'); f = f or {o(0x95, 0), o(0x4E0, b)}; if (o(0x95, 0) - f[1]) % 256 == 60 then say('phase', (o(0x4E0, b) - f[2]) % 256) end; if find(0x70, function(i) return o(0x510, i) == 3 end) then say('still_locked') end end
  if once.purple_gone and not b then say('orange_gone'); if not find(0x70, function(i) return o(0x510, i) == 3 end) then say('unlocked') end; if n % 400 == 0 then at(56, 170) end end
  if o(0x2B, 0) % 16 == 7 then say('next_room') end''', lambda r: ([r.wait(47).snap('') for _ in range(24)], [(r.hold(3, 'b').wait(9), k % 12 == 0 and r.snap('')) for k in range(150)], [r.hold(60, 'down').snap('') for _ in range(9)]), screen=14)
    want('twins', s, 'bar_fills', 'both_16', 'sides_changed', 'swoops', 'two_subagents', 'six_stop_at_once', 'order_1', 'order_2', 'purple_gone', 'still_locked', 'orange_gone', 'unlocked', 'next_room')
    check('twins: the notes drop in another order each time', s.get('order_1', [0])[0] != s.get('order_2', [0])[0], s); check('twins: the last one is half as fast again', 86 <= int(s.get('phase', [0])[0]) <= 94, s.get('phase'))
def fair():
    s = go('fair', 'bal', '''local h = {}; for i = 8, 23 do if t(i) == 0x43 then h[o(0x510, i)] = o(0x450, i) end end; for k = 0, 1 do if h[k] and h[k] < 16 then say('hit_' .. k) end end''',
           lambda r: [(r.hold(20, 'a').hold(3, 'a', 'b').wait(9).hold(3, 'b').wait(22), k % 3 == 0 and r.snap(''), k % 6 == 5 and r.hold(26, ('left', 'right')[k // 6 % 2])) for k in range(30)], block=8)
    want('fair', s, 'hit_0', 'hit_1')
CASES = {f.__name__: f for f in (split, charged, crates, conductor, still, moves, grab, places_a, places_b, places_c, escape, pause, miss, shoot, twins, fair)}
if __name__ == '__main__': [CASES[c]() for c in sys.argv[1:] or CASES]; sys.exit(1 if bad else 0)
