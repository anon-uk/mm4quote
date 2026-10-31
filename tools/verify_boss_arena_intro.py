"""Mesen real corridor/doors: approved intro CHR, native entrance, combat handoff.
Checkpoint initialization and held player HP are fixtures; entrances and HP fill
are native. Exact frame/timing/offset equivalence is checked by test_spritebank.
"""
import sys,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesen import Run
R=Path('build/mm4quote.nes').read_bytes();fails=0
MISERY_TILES=int(re.search(r'define MISERY_TILES \$([0-9A-F]+)',Path('hack/gen/misery_gfx.asm').read_text())[1],16)

def check(n,v,d=''):
 global fails
 print(('PASS ' if v else 'FAIL ')+n+' '+str(d),flush=True);fails+=not v
for stage,anim,tilebank,offset,pages,boss in [('drill',0x46,0x54,0,6,0x7E),('toad',0x45,0x55,0,5,0x8D)]:
 q=Run().start_stage(stage,checkpoint=2).hold(370,'right')
 q.read('intro',0x317,0x56F,0x557,0xBF).chr('intro',0x1A00,0x1A00+pages*256-1).chr('palette',24,31,'nesPaletteRam').snap('entrance')
 for f in range(320):
  q.write(0xB0,0x9C).wait(1).read('f'+str(f),0x317,0x56F,0xBF,0x30)
 q.chr('combat',0x1A00,0x1A00+MISERY_TILES*16-1).snap('combat')
 z=q.go();check(stage+' entrance script completes',z.code==0 and not z.timeout,z.timeout)
 a=z.reads.get('intro',[]);check(stage+' native arena actor uses select animation',len(a)==4 and a[0]==0xB8 and a[1]==anim,a)
 count=MISERY_TILES*16 if stage=='toad' else pages*256
 expected=R[16+tilebank*8192+offset:16+tilebank*8192+offset+count]
 check(stage+' entrance uses exact intended-size CHR',z.chr.get('intro',b'')[:count]==expected,[(i,a,b) for i,(a,b) in enumerate(zip(z.chr.get('intro',b''),expected)) if a!=b][:8])
 pal=bytes([15,15,0x1C,0x2C,15,15,0x30,0x27]) if stage=='drill' else bytes([15,15,2,0x30,15,0x1A,0x0A,0x10])
 check(stage+' entrance colours match select',z.chr.get('palette')==pal,list(z.chr.get('palette',b'')))
 rows=[z.reads.get('f'+str(i),[]) for i in range(320)]
 check(stage+' native bar reaches31 and hands off to living combat boss',any(len(a)==4 and a[0]==boss and a[2]&31==31 and a[3]==0 for a in rows))
 if stage=='toad':
  expected=R[16+0x55*8192:16+0x55*8192+MISERY_TILES*16];check('Misery combat CHR restored exactly',z.chr.get('combat')==expected)
 z.save_grid('build/shovel-enemies/'+stage+'-arena-verified.png',cols=2)
print('all passed' if not fails else str(fails)+' FAILED',flush=True);raise SystemExit(bool(fails))
