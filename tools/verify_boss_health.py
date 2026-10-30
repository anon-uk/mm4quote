"""Mesen: each kept boss enters at 31 actual HP and takes normal weapon damage.

Uses existing goto_boss checkpoint/HP fixture; Misery uses boss_pin at shot height.
This verifies health and collision, not natural full-stage traversal or difficulty.
"""
import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from mesen import Run
from emu import KEPT
fails=0
def check(name,ok,detail=''):
 global fails
 print(('PASS ' if ok else 'FAIL ')+name+(f' ({detail})' if detail else ''),flush=True)
 fails+=not ok

for stage in sys.argv[1:] or KEPT:
 r=Run().goto_boss(stage).wait(30).read('full',0xBF,0x467,0x317,0x30)
 for f in range(900):
  r.write(0xB0,0x9C).write(0x6005,2).write(0x6030,2).boss_pin(stage)
  r.hold(1,'b') if f%12<2 else r.wait(1)
  r.read(f'h{f}',0xBF,0x467,0x317)
 res=r.go()
 check(f'{stage}: Mesen reaches fight',res.code==0 and not res.timeout,res.timeout)
 full=res.reads.get('full',[])
 check(f'{stage}: bar and real object HP both start at 31',len(full)==4 and full[0]&31==31 and full[1]==31 and full[3]==0,full)
 rows=[res.reads.get(f'h{f}',[]) for f in range(900)]
 live=[v for v in rows if len(v)==3 and len(full)==4 and v[2]==full[2]]
 hits=[a[1]-b[1] for a,b in zip(live,live[1:]) if b[1]<a[1]]
 check(f'{stage}: real collisions subtract normal 4-HP Polar Star damage',bool(hits) and all(d==4 for d in hits[:-1]) and 0<hits[-1]<=4,hits)
 check(f'{stage}: active boss bar follows real HP without five-bit wrapping',bool(live) and all(v[0]&31==v[1] for v in live))
print('all passed' if not fails else f'{fails} FAILED',flush=True)
sys.exit(bool(fails))
