"""Mesen verification of the first Shovel Knight AI prototype.
Approved sprites stream atomically; player HP/weapon supplies are fixtures.
Player HP/weapon supplies are test fixtures; boss damage and clear paths are real.
"""
import os,sys
sys.path.insert(0,os.path.dirname(__file__))
import mesen
import json
from mesen import Run

fails=0
mesen.LUA_HEAD=mesen.LUA_HEAD.replace('local steps, i, left, pad', 'local shovelSeen,shovelLast,shovelStable={},-1,0\nlocal steps, i, left, pad')
mesen.LUA_HEAD=mesen.LUA_HEAD.replace('elseif s[1] == "write" then', '''elseif s[1] == "shovelHP" then
      emu.write(0x450+rd(0x146),s[2],emu.memType.nesDebug); i=i+1
    elseif s[1] == "shovelFight" then
      if left < 0 then left=s[2]; t=0 end
      local k=rd(0x146)
      local dx=rd(0x330+k)-rd(0x330)
      pad={}
      if dx<0 then pad.left=true else pad.right=true end
      if math.abs(dx)<32 and rd(0x378+k)<rd(0x378)-20 then pad.up=true end
      pad.b=(t % 12)<2
      emu.write(0xB0,0x9C,emu.memType.nesDebug)
      emu.write(0x6005,2,emu.memType.nesDebug)
      emu.write(0x6030+s[3],2,emu.memType.nesDebug)
      if s[3]==6 then emu.write(0x6008,20,emu.memType.nesDebug) end
      t=t+1;left=left-1
      if rd(0x450+k)==0 or rd(0x300+k)~=0x7E or left<=0 then
        print("READ combatEnd "..rd(0x450+k))
        print("READ combatMeta "..k..","..t..","..rd(0x300+k)..","..rd(0xBF)..","..rd(0xF0)..","..rd(0xF1)..","..rd(0x30))
        pad={};left=-1;i=i+1
      else return end
    elseif s[1] == "shovelInspect" then
      local p=rd(0x60A8)
      if p==shovelLast then shovelStable=shovelStable+1 else shovelStable=0;shovelLast=p end
      if p<14 and shovelStable>=2 and not shovelSeen[p] and rd(0x317)==0x7E then
        shovelSeen[p]=true
        local tag="pose"..p
        print("READ "..tag.." "..rd(0x60AC)..","..rd(0x56F))
        local bytes={}
        local base=0x1A00+rd(0x60AC)*0x300
        for a=base,base+767 do bytes[#bytes+1]=string.format("%02x",emu.read(a,emu.memType.nesChrRam)) end
        print("CHR "..tag.." "..table.concat(bytes))
        local o={}
        for a=0x200,0x2FF do o[#o+1]=tostring(rd(a)) end
        print("READ oam"..p.." "..table.concat(o,","))
        print("SNAP "..tag.." "..hex(emu.takeScreenshot()))
      end
      i=i+1
    elseif s[1] == "shovelTouch" then
      local found=false
      local k=rd(0x146)
      if s[2]=="tip" then
        for child=8,22 do
          if rd(0x300+child)==0x7F and (rd(0x480+k)==2 or rd(0x480+k)==8) then
            local dir=rd(0x420+k)==1 and 1 or -1
            emu.write(0x330,(rd(0x330+child)+dir*8)&255,emu.memType.nesDebug)
            emu.write(0x348,rd(0x348+child),emu.memType.nesDebug)
            emu.write(0x378,rd(0x378+child)-4,emu.memType.nesDebug)
            found=true;break
          end
        end
      elseif rd(0x480+k)==0 or rd(0x480+k)==3 then
        emu.write(0x330,rd(0x330+k),emu.memType.nesDebug)
        emu.write(0x348,rd(0x348+k),emu.memType.nesDebug)
        emu.write(0x378,rd(0x378+k),emu.memType.nesDebug)
        found=true
      end
      if found then
        print("READ contactSetup "..rd(0x330)..","..rd(0x378)..","..rd(0x480+k))
        i=i+1
      else
        if left<0 then left=1800 end
        left=left-1
        if left<=0 then print("TIMEOUT contact setup");emu.stop(3);return end
        return
      end
      left=-1
    elseif s[1] == "write" then''')

def check(n,ok,d=''):
 global fails
 print(('PASS ' if ok else 'FAIL ')+n+(' '+str(d) if d else ''),flush=True);fails+=not ok

def movement(low=False):
 r=Run().goto_boss('drill')
 if low:r.steps.append('{"shovelHP",13}')
 # The real spawner uses slot 23 in this room; verify its type at every sample.
 for f in range(1000):
  r.write(0xB0,0x9C).wait(1).read(f'f{f}',0x317,0x347,0x35F,0x38F,0x497,0x47F,0x4DF,0x467)
  if f in (80,130,210,270,350,440,650):r.snap(f'move{f}')
 res=r.go();rows=[res.reads.get(f'f{f}',[]) for f in range(1000)]
 check(('low' if low else 'full')+' HP movement script completed',res.code==0 and not res.timeout,res.timeout)
 valid=all(len(v)==8 and v[0]==0x7E for v in rows)
 check('native boss object remains active',valid)
 states={v[4] for v in rows if len(v)==8}
 check('swing, drop, dash and recovery states execute',set(range(10))<=states,sorted(states))
 check('low-HP bounce is conditional',(10 in states)==low,sorted(states))
 arena_page=22   # Drill Man's own stage (tools/drill_reskin.py): 23 screens, arena last
 check('movement stays inside the arena',valid and all(24<=v[1]<=232 and v[2]==arena_page and 80<=v[3]<=176 for v in rows))
 if valid:
  check('movement does not change native boss HP',all(v[7]==(13 if low else 28) for v in rows))
 res.save_grid('build/shots/shovel_ai_'+('low' if low else 'full')+'.png',cols=4)

def weapon(w):
 r=Run().goto_boss('drill').write(0xA0,w)
 if w in (6,10):
  # A controller-driven pursuit fixture, not a stationary damage-rate test.
  # Missile/Blade can miss a boss who jumps behind the initial firing position.
  r.steps.append('{"shovelFight",5400,'+str(w)+'}')
 else:
  for f in range(1800):
   r.write(0xB0,0x9C).write(0x6005,2).write(0x6030+w,2)
   if w==7:r.write(0x6009,100)
   held=(f%150<130) if w in (7,11) else (f%12<2)
   r.hold(1,'b') if held else r.wait(1)
   r.read(f'h{f}',0xBF,0xA9)
 r.wait(2400).read('reward',0xA9,0x6074).read('endMeta',0xF0,0xF1,0x30,0x317,0x467,0xBF).snap(f'weapon-{w}')
 res=r.go();hp=(res.reads.get('combatEnd',[28]) if w in (6,10) else [res.reads.get(f'h{f}',[28])[0]&31 for f in range(1800)])
 if w in (6,10):print('Fixture diagnostic',res.reads.get('combatMeta'),res.reads.get('endMeta'),flush=True)
 check(f'weapon {w}: real fight script completed',res.code==0 and not res.timeout,res.timeout)
 check(f'weapon {w}: damages the boss',min(hp)<28,min(hp))
 end=res.reads.get('reward',[])
 check(f'weapon {w}: defeat awards the Drill clear bit and Whimsical Star',len(end)==2 and end[0]&4 and end[1]&2,end)
 res.save_grid(f'build/shots/shovel_weapon_{w}.png',cols=1)

def graphics():
 r=Run().goto_boss('drill')
 for f in range(1800):
  r.write(0xB0,0x9C).wait(1)
  r.steps.append('{"shovelInspect"}')
 r.chr('palette',0x10,0x1F,'nesPaletteRam')
 res=r.go();check('sprite inspection completes in Mesen',res.code==0 and not res.timeout,res.timeout)
 rom=open('build/mm4quote.nes','rb').read()[16:]
 def rd(bank,a):return rom[bank*8192+(a&8191)]
 for pose in range(14):
  got=res.reads.get('pose'+str(pose),[])
  check(f'pose {pose}: visible in the real fight',len(got)==2,got)
  if len(got)!=2:continue
  base=0x8850
  addr=rd(0x4E,base+pose)|rd(0x4E,base+14+pose)<<8
  n=rd(0x4E,base+28+pose)*64
  expected=rom[0x4E*8192+(addr&8191):][:n]
  check(f'pose {pose}: complete CHR before display',res.chr.get('pose'+str(pose),b'')[:n]==expected)
  check(f'pose {pose}: correct buffer-specific animation',got[1]==1+2*pose+got[0])
  oam=res.reads.get('oam'+str(pose),[]);tile0=0xA0+48*got[0]
  count=sum(oam[i]<240 and tile0<=oam[i+1]<tile0+48 for i in range(0,len(oam),4))
  check(f'pose {pose}: all metasprite pieces reach OAM',count==rd(0x4E,base+42+pose),(count,rd(0x4E,base+42+pose)))
 pal=res.chr.get('palette',b'')
 check('body and accent palettes match approved NES colours',pal[9:12]==bytes([15,28,44]) and pal[13:16]==bytes([15,48,39]),pal.hex())
 res.save_grid('build/shots/shovel_actual_poses.png',cols=4)


def contact():
 for which,want in [('tip',24),('body',20)]:
  r=Run().goto_boss('drill').write(0xB0,0x9C)
  r.steps.append('{"shovelTouch","'+which+'"}')
  r.until(0x30,6,limit=60,what='native contact hurt').read('hit',0xB0,0x6073,0x6076).snap('contact-'+which)
  res=r.go()
  check(which+': real native collision/hurt executes',res.code==0 and not res.timeout,res.timeout)
  got=res.reads.get('hit',[])
  check(which+': correct base damage with no reserve/star',len(got)==3 and got==[0x80|want,0,0],got)
  res.save_grid('build/shots/shovel_contact_'+which+'.png',cols=1)


args=sys.argv[1:] or ['moves','0','4','5','6','7','10','11']
for arg in args:
 if arg=='moves':movement();movement(True)
 elif arg=='graphics':graphics()
 elif arg=='contact':contact()
 else:weapon(int(arg))
print('all passed' if not fails else f'{fails} FAILED',flush=True)
sys.exit(bool(fails))
