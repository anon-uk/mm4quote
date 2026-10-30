"""Mesen: Misery portrait/name, her own intro poses/name, then stage landing.
Also checks Shovel Knight's intro type survives the shared selector change.
"""
import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from mesen import Run
import misery_intro as I
fails=0
def check(name,ok,detail=''):
 global fails
 print(('PASS ' if ok else 'FAIL ')+name+(f' ({detail})' if detail else ''),flush=True)
 fails+=not ok

def select():
 r=Run().wait(60*14)
 for _ in range(3):r.tap('start',after=90)
 return r

r=select().snap('stage select').chr('select_name',0x323,0x328,'nesNametableRam')
r.tap('down').tap('left').tap('start',after=0).until(0x300,0xDE,limit=1200,what='Misery intro')
for f in range(160):
 r.wait(1).read(f'f{f}',0x300,0x558,0x540)
 if f in (45,65,100,150):r.snap(f'Misery {f}')
 if f%8==0:r.read(f'o{f}',*range(0x200,0x300))
tiles,frames=I.build()
r.chr('pose',0x1A00,0x1A00+len(tiles)*16-1).chr('intro_name',0x24D,0x252,'nesNametableRam')
r.until(0x30,0x0A,limit=1200,what='Misery stage teleport').until(0x30,0,limit=1200,what='Misery stage landing')
r.read('stage',0x22,0x30,0xB0).snap('Grasstown stage')
res=r.go()
check('Misery selection-to-stage script completes',res.code==0 and not res.timeout,res.timeout)
expected=bytes(0x80+ord(c)-65 for c in 'MISERY')
check('stage select spells MISERY',res.chr.get('select_name')==expected,list(res.chr.get('select_name',b'')))
rows=[res.reads.get(f'f{f}',[]) for f in range(160)]
intro=[v for v in rows if len(v)==3 and v[0]==0xDE]
check('intro uses Misery type $DE and animation $45, not Toad Man',len(intro)>=100 and all(v[1]==0x45 for v in intro))
check('intro reaches the native final frame for name typing',{0,1,2,3,4,5}<={v[2] for v in intro},sorted({v[2] for v in intro}))
check('intro loads the generated 2x CSE2 pose tiles exactly',res.chr.get('pose')==b''.join(tiles))
check('intro types MISERY',res.chr.get('intro_name')==expected,list(res.chr.get('intro_name',b'')))
peak=0
for f in range(0,160,8):
 o=res.reads.get(f'o{f}',[])
 if len(o)!=256:continue
 ys=[o[i] for i in range(0,256,4) if o[i]<240]
 peak=max(peak,max((sum(y<line<=y+8 for y in ys) for line in range(240)),default=0))
check('intro stays within 8 sprites per scanline',0<peak<=8,peak)
check('intro leads to Toad-slot stage with Quote alive',res.reads.get('stage')==[1,0,0x9C],res.reads.get('stage'))
res.save_grid('build/shots/misery-select-intro.png',cols=3)
r=select().tap('down').tap('start',after=0).until(0x300,0xDF,limit=1200,what='Shovel intro').wait(60).read('type',0x300,0x558)
res=r.go()
check('Shovel Knight retains his own type $DF / animation $46',res.code==0 and not res.timeout and res.reads.get('type')==[0xDF,0x46],res.reads.get('type'))
print('all passed' if not fails else f'{fails} FAILED',flush=True)
sys.exit(bool(fails))
