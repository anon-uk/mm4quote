"""Mesen enemy behavior/collision checks with documented isolation fixtures.

Checkpoint 2 initializes the actual stage CHR. Then one genuine new enemy is
placed on its broad floor (no other spawns), with Mega Man's HP held during motion.
Tests native spawner initialization, AI state/movement and weapon death/drop paths;
these fixtures do not establish natural encounters or full-stage traversal.
"""
import os,sys,tempfile
from pathlib import Path
sys.path.insert(0,os.path.dirname(__file__))
from mesen import Run
import re
CUT = int(re.search(r'define CUT_BOSSES\s+\$([0-9A-Fa-f]+)', open('hack/stage_select.asm').read())[1], 16)  # $A9 at a new game: the cut bosses
fails=0
def check(name,ok,detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ')+name+(f' ({detail})' if detail else ''),flush=True)
    fails+=not ok

S=8
# Frog-only fixture loads its actual room set on the safe checkpoint corridor.
_fixture=tempfile.TemporaryDirectory(prefix='grasstown-frog-')
_frog=Path(_fixture.name)/'frog.nes';_data=bytearray(Path('build/mm4quote.nes').read_bytes())
_data[16+0x28*8192+0x1915]=0x5E
_data[16+0x29*8192+0x17C8]=0x5E
_frog.write_bytes(_data)
def enemy(kind):
    r=Run(str(_frog) if kind=='frog' else 'build/mm4quote.nes').start_stage('toad',checkpoint=2)
    # Normal type dispatcher initializes the real AI and animation; only initial
    # position/type/HP are supplied, using native object field layout.
    for base in (0x558,0x540,0x570,0x5A0,0x588,0x5B8,0x468,0x480,0x498,0x4B0,0x4C8,0x4E0,0x4F8,0x510,0x318,0x360,0x390):r.write(base+S,0)
    t,anim,hp,y=(0x7B,5,4,100) if kind=='bat' else (0x7A,7,10,144) if kind=='frog' else (0x7A,1,5,152)
    for base,val in ((0x300,t),(0x558,anim),(0x450,hp),(0x378,y),(0x330,128 if kind=='bat' else 152),
                     (0x348,26),(0x408,0xCB if kind=='frog' else 0xC1),(0x528,0x90),(0x438,0xFF)):
        r.write(base+S,val)
    return r

for kind in (sys.argv[1:] or ('critter','bat','frog')):
    r=enemy(kind)
    # Bat starts right above Mega Man (CS dive: |dx|<8, 0..96 below).
    for f in range(360):
        r.write(0xB0,0x9C).wait(1).read(f'f{f}',0x308,0x488,0x378+S,0x330+S,0x450+S,0x558+S,0xA9)
        if f in (0,45,100,180,270):r.snap(str(f))
    z=r.go();rows=[z.reads.get(f'f{f}',[]) for f in range(360)]
    check(f'{kind}: script completes',z.code==0 and not z.timeout,z.timeout)
    good=[a for a in rows if len(a)==7 and a[0] in (0x7A,0x7B)]
    states=sorted({a[1] for a in good})
    check(f'{kind}: actual AI runs, no boss-death object',len(good)>120 and all(len(a)==7 and a[0]!=0x77 and a[6]==CUT for a in rows),(states,len(good),[(f,a) for f,a in enumerate(rows) if len(a)!=7 or a[0] not in (0x7A,0x7B)][:3]))
    import json
    open(f'build/grasstown-{kind}-trace.json','w').write(json.dumps(rows))
    check(f'{kind}: source attack states execute',({1,3} if kind=='bat' else {1,2,10} if kind=='frog' else {1,2,3,4})<=set(states),states)
    check(f'{kind}: moves vertically and remains in stage',good and max(a[2] for a in good)-min(a[2] for a in good)>12 and all(16<=a[2]<224 for a in good),(min((a[2] for a in good),default=0),max((a[2] for a in good),default=0)))
    z.save_grid(f'build/shots/grasstown-{kind}.png',cols=5)

# Real Lv1 Polar Star collisions, held standing AI (fixture, not combat skill).
r=enemy('critter').write(0x6005,0).write(0x6030,0).write(0xA0,0)
for f in range(150):
    r.write(0x330+S,152).write(0x348+S,26).write(0x378+S,152).write(0xB0,0x9C)  # held in the shot lane
    r.hold(1,'right','b') if f%12<2 else r.wait(1)
    r.read(f'h{f}',0x308,0x458,0x317,0xA9)
z=r.go();rows=[z.reads.get(f'h{f}',[]) for f in range(150)]
check('real weapon hits destroy a stage enemy through ordinary death',z.code==0 and not z.timeout and any(len(a)==4 and a[1]==0 and a[0]!=0x7A for a in rows),rows[-1])
check('stage enemy death never grants a boss clear',all(len(a)==4 and a[0]!=0x77 and a[3]==CUT for a in rows))
print('all passed' if not fails else f'{fails} FAILED',flush=True)
sys.exit(bool(fails))
