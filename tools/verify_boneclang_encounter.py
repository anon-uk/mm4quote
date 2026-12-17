"""Real Boneclang approach/slash contact in Mesen, with a source-CHR corridor fixture.
Only initial actor setup is seeded; no health, enemy-state or position writes
occur during observation. This tests encounter function, not original-game fidelity.
"""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_shovel_stage_enemies import fixture
fails=0
def check(n,v,d=''):
 global fails
 print(('PASS ' if v else 'FAIL ')+n+' '+str(d),flush=True);fails+=not v
with tempfile.TemporaryDirectory() as tmp:
 q=fixture('boneclang',tmp)
 for f in range(360):
  q.wait(1).read(str(f),0x308,0x488,0x338,0x330,0xB0,0x410,0x560)
  if f in (0,80,116,122,160):q.snap(str(f))
 z=q.go();rows=[z.reads.get(str(i),[]) for i in range(360)]
 check('encounter completes',z.code==0 and not z.timeout,z.timeout)
 first=next((a for a in rows if len(a)==7 and a[1]==2),None)
 check('walks into actual melee reach before slashing',first is not None and abs(first[2]-first[3])<24,first)
 hits=[(i,rows[i-1],a) for i,a in enumerate(rows) if i>0 and len(a)==7 and len(rows[i-1])==7 and a[4]&31<rows[i-1][4]&31]
 check('slash actually damages Quote with real collision',bool(hits) and any(a[1]==2 and (prev[4]&31)-(a[4]&31)==2 for _,prev,a in hits),hits[:2])
 check('approach covers ground',first is not None and 184-first[2]>=30,first)
 check('wind-up and damaging slash use distinct intended animations',
       any(len(a)==7 and a[1]==1 and a[6]==0x26 for a in rows) and
       any(len(a)==7 and a[1]==2 and a[6]==0x24 for a in rows))
 check('wide slash contact box ends with the attack',
       all(a[5]==(0xC2 if a[1]==2 else 0xCD) for a in rows if len(a)==7 and a[1] in (1,2,3)))   # $CD: tall shootable body
 check('stays an ordinary living enemy',all(len(a)==7 and a[0]==0x7A for a in rows))
 z.save_grid('build/shovel-enemies/boneclang-encounter.png',cols=5)
print('all passed' if not fails else str(fails)+' FAILED');raise SystemExit(bool(fails))
