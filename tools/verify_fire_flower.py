"""Mesen: Mario's Fire Flower (slot 11) hurts what the buster hurts (user, 2026-12-26: "why is the fire flower so useless? it can't damage anything").
1. the tables in the ROM: no enemy that the buster hurts is proof against it, nor our own enemies ($7A/$7B) against any boss weapon;
2. played in Shovel Knight's and Misery's stage, tapped and charged: fireballs take 3 or more off, none glances off an enemy;
3. no fireball hangs in a wall or lives on off the screen (three at a time is all there are).
    python3 -I tools/verify_fire_flower.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from concurrent.futures import ThreadPoolExecutor
from mesen import Run
bad = 0
def check(what, ok, more=''):
    global bad
    print('PASS' if ok else 'FAIL', what, '' if ok else more, flush=True); bad += not ok
M = Path('build/mm4quote.nes').read_bytes()[16:]; table = lambda w: M[(0x20 + w) * 8192 + 0x1700:][:0xD0]
proof = [hex(t) for t in range(0x10, 0xD0) if table(0)[t] & 0x7F and not table(11)[t] & 0x7F and t != 0xAB]      # $AB: a beaten Cockroach Twin
check('what the buster hurts, Fire Flower hurts', not proof, proof)
check('every boss weapon hurts the enemies of Shovel Knight and Misery', all(table(w)[t] & 0x7F for w in (0, 4, 7, 8, 9, 11) for t in (0x7A, 0x7B)))
def play(stage, hold):
    r = Run(fresh_save=True).start_stage(stage)
    r.prefix.append('''local m = emu.memType.nesInternalRam; local n, hp, at, still, unseen = 0, {}, {}, {}, {}
emu.addEventCallback(function() n = n + 1; emu.write(0xB0, 0x9C, m); emu.write(0xBB, 0x9C, m); if emu.read(0x30, m) < 3 then emu.write(0x3C, 40, m) end
  if emu.read(0xA0, m) ~= 11 then return end
  for i = 0x308, 0x317 do local t, h = emu.read(i, m), emu.read(i + 0x150, m); if hp[i] and hp[i][1] == t and t > 0 and h < hp[i][2] then print('H ' .. t .. ' ' .. hp[i][2] - h) end; hp[i] = {t, h} end
  for i = 0x301, 0x303 do local t = emu.read(i, m)
    if t == 3 and at[i] and at[i][1] == 12 then print('G ' .. n) end
    local p = emu.read(i + 0x30, m) + 256 * emu.read(i + 0x78, m); if t == 12 and at[i] and at[i][2] == p then still[i] = (still[i] or 0) + 1 else still[i] = 0 end
    if t == 12 and emu.read(i + 0x228, m) < 128 then unseen[i] = (unseen[i] or 0) + 1 else unseen[i] = 0 end
    if still[i] == 4 then print('K ' .. n) end; if unseen[i] == 5 then print('U ' .. n) end; at[i] = {t, p} end
end, emu.eventType.endFrame)''')
    r.write(0xA0, 11).wait(10)
    for k in range(26): r.hold(20, 'right').hold(hold, 'right', 'b').hold(12, 'right').hold(16, 'right', 'a')
    return r.go(timeout=85)
JOBS = [('drill', 3), ('drill', 60), ('toad', 3), ('toad', 60)]
with ThreadPoolExecutor(4) as ex: runs = list(ex.map(lambda j: play(*j), JOBS))
for (stage, hold), z in zip(JOBS, runs):
    n = f"{stage}, {'charged' if hold > 30 else 'tapped'}"; L = [l.split() for l in z.log.splitlines()]; hits = [int(l[2]) for l in L if l and l[0] == 'H']; k = lambda c: [l for l in L if l and l[0] == c]
    check(f'{n}: it runs', not z.timeout and not z.code, (z.timeout, z.code)); check(f'{n}: {len(hits)} hits of 3 or more or to the end', hits and all(h >= 1 for h in hits) and max(hits) >= 3, hits)
    check(f'{n}: none glances off', not k('G'), k('G')); check(f'{n}: none hangs in a wall', not k('K'), k('K')); check(f'{n}: none lives on unseen', not k('U'), k('U'))
sys.exit(1 if bad else 0)
