"""Source-pitch, tempo, loop and storage checks through MM4's real audio driver."""
import os,sys,math
sys.path.insert(0,os.path.dirname(__file__))
from pathlib import Path
import on_to_grasstown as G
from apu_render import run_driver,notes

fails=0
def check(name,ok,detail=''):
 global fails
 print(('PASS ' if ok else 'FAIL ')+name+(f' ({detail})' if detail else ''),flush=True)
 fails+=not ok

org,blob,starts=G.build();rom=Path('build/mm4quote.nes').read_bytes()[16:]
check('song data matches generated source in its own bank',rom[G.BANK*8192:G.BANK*8192+len(blob)]==blob)
check('four channels remain entirely inside the reserved virtual window',len(blob)<=4096 and all(0xF000<=p<0x10000 for p in starts))
check('Toad stage header selects the four Grasstown channels',rom[0x1E*8192+(G.HEADER&8191):0x1E*8192+(G.HEADER&8191)+9]==bytes([0]+[v for p in starts for v in (p>>8,p&255)]))
check('original introduction and loop boundaries preserved',org['loop']==(256,1024))
pf=run_driver(G.TRACK,6600,'build/mm4quote.nes')
channels=[notes(pf,k) for k in range(3)]
tempo=round(G.STEP*256/(org['wait']*60/1000));fstep=G.STEP*256/tempo
check('tempo differs from the original by less than one percent',abs(fstep-org['wait']*60/1000)<0.01*org['wait']*60/1000,(fstep,org['wait']*60/1000))
def midi(ch,frame):
 p,v=channels[ch][round(frame)]
 if p<8 or not v:return None
 return round(69+12*math.log2((1789773/((32 if ch==2 else 16)*(p+1)))/440))
for ch,spec in enumerate(G.arrangement(org)[:3]):
 ev=[(s,t,p,sty) for s,t,p,sty in spec['events'] if t>=G.STEP and p is not None]
 hit=sum(midi(ch,(s+t/2)/G.STEP*fstep)==p for s,t,p,sty in ev)
 check(f'channel {ch}: arrangement notes play at their source-derived pitches',hit>=len(ev)*0.97,(hit,len(ev)))
loop_frames=(org['loop'][1]-org['loop'][0])*fstep
# Compare sustained bass note midpoints on both sides of the actual loop jump.
ev=[(s,t,p) for s,t,p,sty in G.arrangement(org)[2]['events'] if 300*G.STEP<=s<400*G.STEP]
repeat=sum(midi(2,(s+t/2)/G.STEP*fstep)==p==midi(2,(s+t/2)/G.STEP*fstep+loop_frames) for s,t,p in ev)
check('bass repeats the source loop without detuning or losing synchronization',repeat==len(ev),(repeat,len(ev)))
check('noise percussion is active',sum(a==0x400E for w in pf for _,a,_ in w)>300)
if '--baseline' in sys.argv:
 old=sys.argv[sys.argv.index('--baseline')+1]
 a=run_driver(3,180,old);b=run_driver(3,180,'build/mm4quote.nes')
 check('Strike the Earth driver output stays identical',[[x[1:] for x in f] for f in a]==[[x[1:] for x in f] for f in b])
print('all passed' if not fails else f'{fails} FAILED',flush=True)
sys.exit(bool(fails))
