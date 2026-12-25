"""Mesen fixtures for the expanded Grasstown roster, not a full-route playthrough.
Native checkpoint loader loads the actual regular/Kulala CHR; isolated actors are
seeded into a cleared ordinary slot. Player HP is held during AI observations.
Mannan retaliation and Kulala awakening use real Polar Star hits, not HP writes.
"""
import sys,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesen import Run
from grasstown_enemies import IDS,placements,screen_room,KULALA_ROOMS
import re
CUT = int(re.search(r'define CUT_BOSSES\s+\$([0-9A-Fa-f]+)', open('hack/stage_select.asm').read())[1], 16)  # $A9 at a new game: the cut bosses
R=Path('build/mm4quote.nes').read_bytes();fail=0;S=8

def check(n,v,d=''):
 global fail
 print(('PASS ' if v else 'FAIL ')+n+' '+str(d),flush=True);fail+=not v

def actor(name,tmp):
 data=bytearray(R)
 if name=='kulala':
  data[16+0x28*8192+0x1915]=0x63
  for b in (0x3E,0x7E,0xFE):data[16+b*8192+0x8B7:16+b*8192+0x8BB]=bytes([15,3,0,0])
 path=Path(tmp)/(name+'.nes');path.write_bytes(data)
 q=Run(str(path)).start_stage('toad',checkpoint=2)
 if name=='kulala':
  q.steps.insert(-1,'{"write",816,184}')
  for slot in range(8,24):q.write(0x300+slot,0)
 q.write(0xA0,0).write(0x6005,0).write(0x6030,0)
 t,anim,y=(0x7B,0x30,120) if name=='hanging' else (0x7A,0x21,120) if name=='jelly' else (0x7A,0x22,80) if name=='kulala' else (0x7A,0x20,144)
 for a in (0x558,0x540,0x570,0x588,0x5A0,0x5B8,0x468,0x480,0x498,0x4B0,0x4C8,0x4E0,0x4F8,0x510,0x318,0x360,0x390,0x3A8,0x3C0,0x3D8,0x3F0):q.write(a+S,0)
 for a,v in ((0x300,t),(0x558,anim),(0x450,8),(0x330,184),(0x348,15 if name=='kulala' else 26),(0x378,y),(0x408,0xCB),(0x528,0x90),(0x438,255)):
  q.write(a+S,v)
 return q

records=placements();check('all seven Cave Story species in stage',set(IDS.values())==set(e[3] for e in records))
check('Kulala in both of MM4\'s Escaroo rooms (screens 18, 21)',sorted(e[0] for e in records if e[3]==IDS['kulala'])==[18,21])
check('checkpoint/gate approaches clear',all(e[0] not in (0,8,9,16,17,19,26,27,28) for e in records))
check('Kulala rooms have no incompatible actors',all(e[3]==IDS['kulala'] for e in records if screen_room(e[0]) in KULALA_ROOMS))
with tempfile.TemporaryDirectory(prefix='grasstown-roster-') as tmp:
 for name in (sys.argv[1:] or ('mannan','jelly','hanging','kulala')):
  q=actor(name,tmp)
  if name=='hanging':q.write(0x330,184)
  q.wait(2).chr('tiles',0x1A00,0x1FFF)
  for i in range(480):
   q.write(0xB0,0x9C)
   # Under the bat (CS: |dx|<8, 0..96 below) it wakes, then drops once |dx|>20.
   if name=='hanging' and i==60:q.write(0x330,128)
   # Aim fixture: hold Mega Man in this chamber's open left air lane. Damage,
   # projectiles, hit immunity and Kulala movement remain real.
   if name=='kulala' and i>=12:q.write(0x330,128).write(0x378,64).write(0x30,0)
   # These two enemies react to damage, not player proximity.
   if name in ('mannan','kulala') and i<180:q.hold(1,*(['right','b'] if i%12<2 else []))
   else:q.wait(1)
   if name=='mannan':q.read('projectile'+str(i),0x317,0x347,0x35F,0x38F)
   q.read('f'+str(i),0x308,0x488,0x338,0x350,0x380,0x458,0x560,0x410,0xA9,*range(0x300,0x318))
   if i in (1,80,160,260,420):q.snap(str(i))
  z=q.go();rows=[z.reads.get('f'+str(i),[]) for i in range(480)];good=[a for a in rows if len(a)==33 and a[0] in (0x7A,0x7B)]
  check(name+' emulator and ordinary enemy lifecycle',z.code==0 and not z.timeout and len(good)>(100 if name=='mannan' else 400) and all(len(a)==33 and a[8]==CUT and 0x77 not in a[9:] for a in rows),len(good))
  states={a[1] for a in good};anims={a[6] for a in good}
  if name=='mannan':
   check('Mannan real shots trigger retaliating animation',0x55 in anims and any(a[5]<100 for a in good),sorted(anims))
   check('Mannan actually spawns its projectile',any(a[9:].count(0x7B)>0 for a in rows))
   shots=[z.reads.get('projectile'+str(i),[]) for i in range(480)];shots=[a for a in shots if len(a)==4 and a[0]==0x7B]
   check('Mannan projectile travels horizontally',bool(shots) and len({(a[1],a[2]) for a in shots})>12)
  elif name=='kulala':
   check('Kulala actual shot wakes dormant enemy (CS acts 0,10,11,12)',0 in states and {10,11,12}<=states and any(a[5]<50 for a in good),sorted(states))
   check('Kulala hurt shell (act 20) blocks shots then recovers',any(a[1]==20 and not a[7]&64 for a in good) and any(a[1]==10 and a[7]&64 for a in good))
   check('Kulala contracts, pulses and rises',bool(good) and max(a[4] for a in good)-min(a[4] for a in good)>12 and {0x58,0x59,0x5A,0x5B}<=anims,(sorted(anims),min((a[4] for a in good),default=-1),max((a[4] for a in good),default=-1)))
  elif name=='jelly':check('Jelly pulse and drift states (CS acts 10,11,12) move vertically',{10,11,12}<=states and max(a[4] for a in good)-min(a[4] for a in good)>12,(sorted(states),min((a[4] for a in good),default=-1),max((a[4] for a in good),default=-1)))
  else:check('Hanging bat wakes, drops and chases (CS acts 3,4,5)',{3,4,5}<=states and max(a[4] for a in good)-min(a[4] for a in good)>24,sorted(states))
  b=0x63 if name=='kulala' else 0x62;expected=R[16+b*8192:16+b*8192+1536]
  check(name+' exact source-derived CHR loaded',z.chr.get('tiles')==expected)
  Path('build/shovel-enemies/'+name+'-grass-trace.json').write_text(json.dumps(rows));z.save_grid('build/shovel-enemies/'+name+'-grass.png',cols=5)
print('all passed' if not fail else str(fail)+' FAILED',flush=True);raise SystemExit(bool(fail))
