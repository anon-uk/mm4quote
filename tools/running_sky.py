"""Arrange the supplied Running Sky NSF for MM4's four-channel driver.
RUNNING_SKY_NSF supplies the untracked source; retain generated data otherwise.
The two native pulses retain melody/countermelody, the dedicated N163 voice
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
 def voices(self):
  count=(self.nr[127]>>4&7)+1;notes=[]
  for i in range(count):
   a=0x78-i*8;r=self.nr
   freq=r[a]|r[a+2]<<8|(r[a+4]&3)<<16
   length=256-(r[a+4]&0xFC);vol=r[a+7]&15
   notes.append((nsf.CPU_HZ*freq/(15*65536*length*count) if freq else 0,vol,0))
  return notes

def sample(path,frames=9000):
 n=nsf.NSF(path);assert n.expansion==0x10 and n.songs==1
 c=Player(n);c.a=0;c.x=0;c.call(n.init,limit=5000000)
 writes=[];voices=[]
 for f in range(frames):
  i=len(c.apu);c.call(n.play,limit=2000000)
  writes.append(([(a,v) for _,a,v in c.apu[i:]],[]));voices.append(c.voices())
 states=nsf.channel_states(writes)
 for s,v in zip(states,voices):
  s['bass']=v[0]
  for i,note in enumerate(v):s['n'+str(i)]=note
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
 # Source attacks and offbeat echoes follow a six-frame musical grid.
 grid=6;intro=round(intro/grid)*grid;end=round(end/grid)*grid
 tempo=round(6*256/(grid*n.speed/1000000*60))
 styles={};blob=[];starts=[];report={}
 for name,kind in [('p1','pulse'),('p2','pulse'),('bass','tri'),('noise','noise')]:
  events=[];last=None
  values=[s[name] for s in states]
  pitches=[16-v[0] if name=='noise' else round(69+12*math.log2(v[0]/440)) if v[0]>0 else 0 for v in values]
  # Replace isolated attack scoops with the pitch that settles immediately
  # afterwards. Do not turn source slides into a run of false semitone notes.
  if kind=='pulse':
   for f in range(len(pitches)-2):
    if values[f][1] and pitches[f]!=pitches[f+1] and pitches[f+1]==pitches[f+2] and values[f+1][1]:
     pitches[f]=pitches[f+1]
  for a in range(0,end,grid):
   # Later sample wins equal-volume ties: avoid choosing an attack transient.
   offset=max(range(grid),key=lambda j:(values[a+j][1],j))
   v=values[a+offset];pitch=pitches[a+offset] if v[1] else 0
   if not pitch:last=None;continue
   if kind=='pulse':
    # The source swaps foreground/background between the two pulses.
    # Preserve that contrast instead of flattening every accent to one level.
    volume=max(8,min(13,round(v[1]*0.9))) if v[1]>=8 else max(1,round(v[1]*0.65))
    style=(name,volume,v[2])
    styles[style]=(7,volume,0x18,v[2]<<6)
   elif kind=='tri':
    style=('bass',);styles[style]=(6,0xF0)
   else:
    # Quiet hats/echoes must not become full-volume sustained noise.
    volume=max(1,round(v[1]*0.55))
    style=('noise',volume);styles[style]=(7,volume)
   current=(pitch,style)
   # Keep same-pitch retriggers when the source envelope attacks again.
   restrike=a>0 and values[a][1]>values[a-1][1]+2
   if events and last==current and not restrike and events[-1][0]+events[-1][1]==a//grid*6:events[-1][1]+=6
   else:events.append([a//grid*6,6,pitch,style])
   last=current
  if kind=='noise':
   # MM4's noise instrument sustains after its initial decay. Explicitly mute
   # between short hits instead of relying on rests to close that envelope.
   styles['noise-off']=(7,0)
   hits=[]
   for start,length,pitch,style in events:
    hit=min(length,3)
    hits.append([start,hit,pitch,style])
    if length>hit:hits.append([start+hit,length-hit,None,'noise-off'])
   events=hits
  setup=([8,0x11,6,0xE0] if kind=='pulse' else [8,0x12,6,0x40] if kind=='noise' else [])+[4,0]+([5,tempo>>8,tempo&255,10,0] if name=='p1' else [8,0] if name=='bass' else [])
  raw,loop=encode_channel(kind,setup,events,styles,intro=intro//grid,loop=(end-intro)//grid)
  start=0xE000+len(blob);starts.append(start);encoded=[];skip=False
  for item in raw+[0x16,('J',loop),0]:
   if skip:skip=False;continue
   if isinstance(item,tuple):target=start+item[1];encoded.extend([target>>8,target&255]);skip=True
   else:encoded.append(item)
  blob+=encoded;report[name]=len(events)
 print('Channel events',report,'bytes',len(blob),flush=True)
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
