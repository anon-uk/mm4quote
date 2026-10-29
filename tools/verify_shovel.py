"""Mesen verification of the first Shovel Knight AI prototype.
Native Drill graphics are stand-ins, not the completed approved sprite conversion.
Player HP/weapon supplies are test fixtures; boss damage and clear paths are real.
"""
import os,sys
sys.path.insert(0,os.path.dirname(__file__))
import mesen
from mesen import Run
fails=0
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
 check('movement stays inside the arena',valid and all(24<=v[1]<=232 and v[2]==22 and 80<=v[3]<=176 for v in rows))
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

args=sys.argv[1:] or ['moves','0','4','5','6','7','10','11']
for arg in args:
 if arg=='moves':movement();movement(True)
 else:weapon(int(arg))
print('all passed' if not fails else f'{fails} FAILED',flush=True)
sys.exit(bool(fails))
