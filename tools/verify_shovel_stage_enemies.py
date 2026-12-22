"""Mesen stage-enemy behavior fixtures; not a complete stage traversal.
Native checkpoints load real CHR. Isolated actor state is seeded in slot8; Quote
health is held for motion observation. A separate fixture checks real weapon death.
"""
import sys,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesen import Run
from shovel_stage_enemies import placements,IDS
import re
CUT = int(re.search(r'define CUT_BOSSES\s+\$([0-9A-Fa-f]+)', open('hack/stage_select.asm').read())[1], 16)  # $A9 at a new game: the cut bosses
R=Path('build/mm4quote.nes').read_bytes();fail=0;S=8
# Divedrake variants live in spawn X&3: across, up/down, follower
DRAKE={'divedrake':0,'divedrake-updown':1,'divedrake-follow':2}
ACTORS=['beeto','blorb','boneclang',*DRAKE]

def check(n,v,detail=''):
 global fail
 print(('PASS ' if v else 'FAIL ')+n+' '+str(detail),flush=True);fail+=not v

def fixture(name,tmp):
 data=bytearray(R)
 if name=='boneclang':
  # Stage-entry graphics fixture supplies the real cave set on the safe corridor.
  for a in (0x1934,0x1C5F):data[16+0x28*8192+a]=0x90
  data[16+0x29*8192+0x17EA]=0x90
  colors=bytes([15,15,0x17,0x37,15,15,0x1A,0x2A])
  for a in (0x1922,0x1C55):data[16+0x28*8192+a:16+0x28*8192+a+8]=colors
  data[16+0x29*8192+0x17E0:16+0x29*8192+0x17E8]=colors
 path=Path(tmp)/(name+'.nes');path.write_bytes(data)
 q=Run(str(path)).start_stage('drill',checkpoint=2)
 t,anim,hp,y=(0x7B,0x30,2,96) if name.startswith('divedrake') else (0x7A,0x22,2,176) if name=='boneclang' else (0x7A,0x21,2,184) if name=='blorb' else (0x7A,0x20,16,184)
 x=184+DRAKE.get(name,0)
 for a in (0x558,0x540,0x570,0x588,0x5A0,0x5B8,0x468,0x480,0x498,0x4B0,0x4C8,0x4E0,0x4F8,0x510,0x318,0x360,0x390):q.write(a+S,0)
 for a,v in ((0x300,t),(0x558,anim),(0x450,hp),(0x330,x),(0x348,21),(0x378,y),(0x408,0xCB if name=='boneclang' or name.startswith('divedrake') else 0xC1),(0x528,0x90),(0x438,255)):
  q.write(a+S,v)
 return q

if __name__=='__main__':
 records=placements()
 data=R[16+0x22*8192:16+0x23*8192]
 actual=[tuple(data[a+i] for a in (0x1100,0x1180,0x1200,0x1280)) for i in range(128) if data[0x1100+i]!=255]
 check('ROM contains the exact new actor/pickup/boss placement list',actual==records)
 original=Path('build/vanilla.nes').read_bytes()
 vb=original[16+0x22*8192:16+0x23*8192]
 code=original[16+0x38*8192:16+0x39*8192]
 original_records=[tuple(vb[a+i] for a in (0x1100,0x1180,0x1200,0x1280)) for i in range(128) if vb[0x1100+i]!=255]
 original_items=[e for e in original_records if e[3]<0x90 and code[0x20F+e[3]] in (0xC1,0xB8)]
 check('every genuine vanilla pickup and the entrance trigger retained exactly',
       sorted(e for e in actual if e[3] not in IDS.values())==sorted(original_items))
 check('all four series enemies placed',set(IDS.values())<=set(e[3] for e in records))
 check('native boss and pickups retained, no native stage attackers',all(e[3] in IDS.values() or R[16+0x38*8192+0x20F+e[3]] in (0xC1,0xB8) for e in actual))
 for bank in (0x22,*range(0x64,0x6E)):
  d=R[16+bank*8192:16+(bank+1)*8192]
  check(f'bank {bank:02X}: exact filtered spawns and rebuilt indices',
        d[0x1100:0x1300]==data[0x1100:0x1300] and
        d[0x1300:0x1330]==bytes(sum(e[0]<sc for e in actual) for sc in range(48)))
 check('ladder arrivals, spike jumps, dirt ascent and boss hall stay clear',
       all(e[0] not in (0,2,5,8,10,11,16,21,22) for e in records if e[3] in IDS.values()))
 if sys.argv[1:]==['--static-only']:
  print('all passed' if not fail else str(fail)+' FAILED',flush=True);raise SystemExit(bool(fail))
 with tempfile.TemporaryDirectory(prefix='shovel-enemies-') as tmp:
  for name in (sys.argv[1:] or ACTORS):
   q=fixture(name,tmp).chr('tiles',0x1A00,0x1FFF)
   for i in range(420):
    q.write(0xB0,0x9C).wait(1).read('f'+str(i),0x308,0x488,0x338,0x350,0x380,0x458,0x560,0x428,0xA9)
    if i in (1,80,160,260,400):q.snap(str(i))
   z=q.go();rows=[z.reads.get('f'+str(i),[]) for i in range(420)];alive=[a for a in rows if len(a)==9 and a[0] in (0x7A,0x7B)]
   check(name+' runs and stays an ordinary enemy',z.code==0 and not z.timeout and len(alive)>200 and all(a and a[0]!=0x77 and a[-1]==CUT for a in rows),len(alive))
   states={a[1] for a in alive}
   want={'beeto':{0},'blorb':{0,1},'boneclang':{0,1,2,3,5}}.get(name,{0})
   check(name+' states',want<=states,sorted(states))
   if alive:
    xs=[a[3]*256+a[2] for a in alive];ys=[a[4] for a in alive]
    xr=max(xs)-min(xs);yr=max(ys)-min(ys)
    if name=='beeto':ok=xr>20
    elif name=='blorb':
     ground=[a[3]*256+a[2] for a in alive if a[1]==0]
     ok=yr>8 and max(ground)-min(ground)>8      # hops, and creeps between hops
    elif name=='boneclang':ok=xr>1 and {0x22,0x24}<={a[6] for a in alive}
    elif name=='divedrake':ok=xr>60 and yr<=14   # back and forth, gentle bob
    elif name=='divedrake-updown':ok=xr<=2 and yr>36
    else:ok=xr>8                                 # follows Quote
    check(name+' movement',ok,(xr,yr))
   off=0x1000 if name=='boneclang' else 0
   expected=R[16+0x60*8192+off:16+0x60*8192+off+1536]
   check(name+' correct sprite CHR',z.chr.get('tiles')==expected)
   Path('build/shovel-enemies/'+name+'-trace.json').write_text(json.dumps(rows))
   z.save_grid('build/shovel-enemies/'+name+'-mesen.png',cols=5)
  q=fixture('beeto',tmp)
  for i in range(240):
   q.write(0xB0,0x9C).write(0x3B0,0).hold(1,*(['right','b'] if i%12<2 else [])).read('d'+str(i),0x308,0x458,0xA9,0x488,0x410,0x380)
   if i in (40,60,80,100,120):q.snap('hit'+str(i))
  z=q.go();rows=[z.reads.get('d'+str(i),[]) for i in range(240)]
  flipped=[i for i,a in enumerate(rows) if a and a[0]==0x7A and a[3]==1]
  gone=[i for i,a in enumerate(rows) if a and a[0]!=0x7A]
  check('Polar Star flips Beeto (harmless, launched) before it pops',z.code==0 and not z.timeout and bool(flipped)
        and all(rows[i][4]==0x41 for i in flipped) and min(rows[i][5] for i in flipped)<rows[flipped[0]][5]-8,(flipped[:1],len(flipped)))
  check('flipped Beeto pops on landing, no boss reward',bool(gone) and bool(flipped) and gone[0]>flipped[0] and all(a and a[0]!=0x77 and a[2]==CUT for a in rows),gone[:1])
  z.save_grid('build/shovel-enemies/beeto-hit-mesen.png',cols=5)
  q=fixture('boneclang',tmp)
  for i in range(200):
   q.write(0xB0,0x9C).write(0x3B0,0).hold(1,*((['right','b'] if i%12<2 else ['right']) if 20<=i<80 else [])).read('b'+str(i),0x308,0x458,0x488,0x338)
  z=q.go();rows=[z.reads.get('b'+str(i),[]) for i in range(200)]
  hit=[i for i,a in enumerate(rows) if a and a[0]==0x7A and a[1]<2]
  check('shot Boneclang (1 of 2 HP) steps back',bool(hit) and any(a and a[2]==5 for a in rows[hit[0]:hit[0]+4]),hit[:1])
 print('all passed' if not fail else str(fail)+' FAILED',flush=True);raise SystemExit(bool(fail))
