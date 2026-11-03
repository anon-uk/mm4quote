"""Arrange the supplied Running Sky NSF for MM4's four-channel driver.
RUNNING_SKY_NSF supplies the untracked source; retain generated data otherwise.
The two native pulses retain melody/countermelody, N163's lowest active voice
supplies bass (the source triangle is a pitched kick), and native noise supplies
percussion. Extra N163 chord voices are omitted on the 2A03 target.
"""
import sys,os,math,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import nsf,music
from strike_the_earth import encode_channel
OUT=Path('hack/gen/music_running_sky.asm')
class Player(nsf.NSFCPU):
 def __init__(self,n):
  super().__init__(n);self.nr=bytearray(128);self.na=0
 def wr(self,a,v):
  if a==0xF800:self.na=v
  elif a==0x4800:
   self.nr[self.na&127]=v
   if self.na&128:self.na=128|((self.na+1)&127)
  else:super().wr(a,v)
 def rd(self,a):
  if a==0x4800:
   v=self.nr[self.na&127]
   if self.na&128:self.na=128|((self.na+1)&127)
   return v
  return super().rd(a)
 def bass(self):
  count=(self.nr[127]>>4&7)+1;notes=[]
  for i in range(count):
   a=0x78-i*8;r=self.nr
   freq=r[a]|r[a+2]<<8|(r[a+4]&3)<<16
   length=256-(r[a+4]&0xFC);vol=r[a+7]&15
   if vol and freq:notes.append((nsf.CPU_HZ*freq/(15*65536*length*count),vol,0))
  return min(notes,key=lambda n:n[0]) if notes else (0,0,0)
def sample(path,frames=9000):
 n=nsf.NSF(path);assert n.expansion==0x10 and n.songs==1
 c=Player(n);c.a=0;c.x=0;c.call(n.init,limit=5000000)
 writes=[];bass=[]
 for f in range(frames):
  i=len(c.apu);c.call(n.play,limit=2000000)
  writes.append(([(a,v) for _,a,v in c.apu[i:]],[]));bass.append(c.bass())
 states=nsf.channel_states(writes)
 for s,b in zip(states,bass):s['bass']=b
 return n,states

def main():
 src=os.environ.get('RUNNING_SKY_NSF')
 if not src:
  if not OUT.exists():raise SystemExit('Set RUNNING_SKY_NSF to the supplied Running Sky.nsf')
  print('Running Sky: retaining generated arrangement');return
 n,states=sample(src)
 # Match a complete eight-second phrase across all four parts to locate the
 # first repeated musical section; volume/duty included, phase accumulators excluded.
 def key(s):
  return tuple((round(69+12*math.log2(v[0]/440)) if v[0]>0 and v[1] else 0,v[1],v[2]) for v in (s['p1'],s['p2'],s['bass'],s['noise']))
 keys=[key(s) for s in states];span=448;seen={};match=None
 for i in range(len(keys)-span):
  k=tuple(keys[i:i+32])
  for old in seen.get(k,[]):
   if i-old>1000 and keys[old:old+span]==keys[i:i+span]:match=(old,i);break
  if match:break
  seen.setdefault(k,[]).append(i)
 assert match,'No validated repeating musical section in five minutes'
 intro,end=match;print('Running Sky source loop',intro,end,flush=True)
 # Source update rate is header-defined (56Hz here); grid is four source frames.
 grid=4;intro=round(intro/grid)*grid;end=round(end/grid)*grid
 tempo=round(6*256/(grid*n.speed/1000000*60))
 styles={'p1':(8,0x11,7,13,0x18,0x40,6,0xE0),'p2':(8,0x11,7,10,0x18,0x80,6,0xE0),'bass':(6,0xE0),'noise':(8,1,7,11,6,0x60)}
 blob=[];starts=[];report={}
 for name,kind in [('p1','pulse'),('p2','pulse'),('bass','tri'),('noise','noise')]:
  events=[];last=None
  for a in range(0,end,grid):
   values=[s[name] for s in states[a:a+grid]]
   v=max(values,key=lambda v:v[1])
   pitch=16-v[0] if name=='noise' else round(69+12*math.log2(v[0]/440)) if v[0]>0 else 0
   pitch=pitch if v[1] else 0
   if not pitch:last=None;continue
   # Envelopes do not create spurious notes; pitch changes remain on the grid.
   if events and last==pitch and events[-1][0]+events[-1][1]==a//grid*6:events[-1][1]+=6
   else:events.append([a//grid*6,6,pitch,name])
   last=pitch
  setup=[4,0]+([5,tempo>>8,tempo&255,10,0] if name=='p1' else [8,0] if name=='bass' else [])
  raw,loop=encode_channel(kind,setup,events,styles,intro=intro//grid,loop=(end-intro)//grid)
  start=0xE000+len(blob);starts.append(start);encoded=[];skip=False
  for item in raw+[0x16,('J',loop),0]:
   if skip:skip=False;continue
   if isinstance(item,tuple):target=start+item[1];encoded.extend([target>>8,target&255]);skip=True
   else:encoded.append(item)
  blob+=encoded;report[name]=len(events)
 assert len(blob)<=8192,len(blob)
 rom=Path('build/vanilla.nes').read_bytes()[16:];track=rom[0x3E*8192+0x85B+7];p=rom[0x1E*8192+0xA43+track*2]<<8|rom[0x1E*8192+0xA44+track*2]
 lines=['; generated from the untracked Running Sky NSF by tools/running_sky.py','bank $52','org $8000','RunningSky_Data:']
 def db(raw):
  for i in range(0,len(raw),16):lines.append('  db '+','.join(f'${v:02X}' for v in raw[i:i+16]))
 db(blob);lines+=['  warnpc $A001',f'bank ${0x1E if p<0xA000 else 0x1F:02X}',f'org ${p:04X}'];db([0]+[v for a in starts for v in (a>>8,a&255)])
 lines+=['define RUNNING_HEADER_HI $%02X'%(p>>8),'define RUNNING_HEADER_LO $%02X'%(p&255)]
 OUT.write_text('\n'.join(lines)+'\n')
 Path('build/running-sky').mkdir(exist_ok=True)
 Path('build/running-sky/arrangement.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(Path(src).read_bytes()).hexdigest(),source_speed_us=n.speed,intro_frames=intro,loop_end_frames=end,bytes=len(blob),track=track,header=p,events=report),indent=2))
 print('Running Sky:',len(blob),'bytes, track',track,'events',report)
if __name__=='__main__':main()
