"""Mesen checks for passive Booster controls and Cossack 2's opening ascent.

Only stage/checkpoint selection uses a fixture. All subsequent movement, fuel,
health and ladder transitions use controller input, with no RAM writes.
This does not establish a complete Cossack 2 or full-game route.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

fails = 0
STATE = (0x330, 0x348, 0x378, 0x30, 0xB0, 0x609C, 0x609D, 0xA0, 0x1F)


def check(name, ok, detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + (f' ({detail})' if detail else ''), flush=True)
    fails += not ok


def run(r, name):
    res = r.go()
    check(name + ': script completed', res.code == 0 and not res.timeout, res.timeout or res.code)
    return res


def opening():
    r = Run().start_stage('bright', stage=9).wait(2).read('start', *STATE)
    r.hold(14, 'a').read('jump', *STATE).wait(1)
    r.hold(13, 'a', 'up').read('rise', *STATE).snap('boost-through-gap')
    r.wait(1).read('released', *STATE)
    r.hold(18, 'a', 'left').read('side', *STATE).snap('cross-to-ledge')
    r.hold(18, 'left').read('landed', *STATE)
    r.hold(6, 'left').hold(10, 'a').wait(1).hold(45, 'a', 'up')
    r.read('ladder', *STATE).snap('catch-ladder')
    r.hold(220, 'up').read('upperRoom', *STATE).snap('upper-room')
    res = run(r, 'Cossack 2 opening ascent')
    v = res.reads
    check('Booster is available from stage entry without equipping an item', v.get('start', [])[5:8] == [0,60,0], v.get('start'))
    check('the first jump press does not consume Booster fuel', v.get('jump', [])[5:7] == [0,60], v.get('jump'))
    rise = v.get('rise', [])
    check('second A press boosts up through the centre gap', len(rise) == 9 and rise[2] <= 120 and rise[5:7] == [2,47], rise)
    check('releasing A stops the boost without replenishing fuel', v.get('released', [])[5:7] == [0,47], v.get('released'))
    side = v.get('side', [])
    check('a new A press changes direction in flight and uses the remaining fuel', len(side) == 9 and side[0] < 100 and side[5:7] == [1,29], side)
    landed = v.get('landed', [])
    check('the ledge supports Quote and refills fuel', len(landed) == 9 and landed[3] == 0 and landed[5:7] == [0,60], landed)
    ladder = v.get('ladder', [])
    check('a second ascent catches the native ladder', len(ladder) == 9 and ladder[3] == 3, ladder)
    end = v.get('upperRoom', [])
    check('the ladder leads to the next room with full health and Polar Star equipped',
          len(end) == 9 and end[1] == 1 and end[3] == 0 and end[4] == 0x9C and end[7:] == [0,0], end)
    res.save_grid('build/shots/booster_cossack2_opening.png', cols=2)


def fuel():
    # The opening's centre ceiling safely holds an upward boost in the air long
    # enough to spend all sixty fuel frames. No enemies are in this first room.
    r = Run().start_stage('bright', stage=9).hold(14,'a').wait(1)
    for f in range(62):
        r.hold(1,'a','up').read(f'f{f}', *STATE)
    r.wait(1).hold(1,'a','right').read('emptyRetry', *STATE)
    r.wait(100).read('refilled', *STATE).snap('fuel-refilled')
    res = run(r,'Booster fuel exhaustion')
    rows = [res.reads.get(f'f{f}', []) for f in range(62)]
    valid = all(len(v) == 9 for v in rows)
    check('fuel counts down once per boost frame for sixty frames', valid and [v[6] for v in rows[:60]] == list(range(59,-1,-1)))
    check('the next frame ends the boost when fuel is empty', valid and rows[60][5:7] == [0,0], rows[60])
    check('a new direction cannot restart an empty Booster', res.reads.get('emptyRetry', [])[5:7] == [0,0], res.reads.get('emptyRetry'))
    end = res.reads.get('refilled', [])
    check('landing restores fuel and leaves health intact', len(end)==9 and end[3:7] == [0,0x9C,0,60], end)


def right_and_down():
    r = Run().start_stage('bright', stage=9).hold(14,'a').wait(1)
    r.hold(13,'a','up').wait(1).hold(18,'a','right').read('right',*STATE)
    r.hold(18,'right').read('rightLedge',*STATE).snap('right-ledge')
    res = run(r,'rightward opening boost')
    right = res.reads.get('right', [])
    check('rightward boost clears the opposite side of the centre gap',
          len(right)==9 and right[0]>160 and right[5:7]==[1,29],right)
    landed = res.reads.get('rightLedge', [])
    check('the opposite ledge also refills fuel without damage',
          len(landed)==9 and landed[3:7]==[0,0x9C,0,60],landed)
    r = Run().start_stage('bright',stage=9).hold(14,'a').wait(1)
    r.hold(6,'a','up').wait(1).read('beforeDown',*STATE)
    r.hold(4,'a','down').read('down',*STATE).snap('downward-boost')
    r.wait(100).read('landed',*STATE)
    res = run(r,'downward boost')
    before,down = res.reads.get('beforeDown',[]),res.reads.get('down',[])
    check('Down+A in the air starts the downward boost',len(down)==9 and down[5:7]==[3,50],down)
    check('downward boost moves toward the floor',len(before)==len(down)==9 and down[2]>before[2]+4,(before,down))
    end = res.reads.get('landed',[])
    check('downward boost lands safely and restores fuel',len(end)==9 and end[3:7]==[0,0x9C,0,60],end)
    res.save_grid('build/shots/booster_down.png',cols=1)


opening()
fuel()
right_and_down()
print('all passed' if not fails else f'{fails} FAILED', flush=True)
sys.exit(bool(fails))
