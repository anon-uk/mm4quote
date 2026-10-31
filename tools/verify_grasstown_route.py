"""Continuous Grasstown route in Mesen, opening (default) or checkpoint 1 -> Misery.

Fixture: normal start_stage initialization, then Quote HP held at 28. Blade is
selected through the real menu (available from the start). No position,
checkpoint, movement, fuel or enemy writes during traversal. Native collisions,
wind/water, enemies, Booster and boss doors remain active. This establishes one
controller route with damage protection; it does not establish survival difficulty.
Waypoints use the native water-room platforms, full fuel at landings and momentum
braking. Button releases span multiple video frames to survive game slowdown.
Usage: python3 -I tools/verify_grasstown_route.py [0|1] [--survival]
--survival removes the health hold from both traversal and the boss-door walk.
"""
import os,sys
from pathlib import Path
sys.path.insert(0,os.path.dirname(__file__))
import mesen
mesen.LUA_HEAD='local routeRoom=-1; local routeTick=0; local routeWP=1; local routeTravel=false; local routeAge=0; local routeClock=-1; local waterWP=1; local waterTravel=false; local waterAge=0; local waterRetry=false\n'+mesen.LUA_HEAD
handler=r'''
    elseif s[1] == "grassRoute" then
      if left<0 then left=s[2] end
      local room=rd(0x2B)&15
      local pg,x,y,state=rd(0x348),rd(0x330),rd(0x378),rd(0x30)
      if room~=routeRoom then
        print("READ room"..room.." "..pg..","..x..","..y..","..state..","..rd(0x609D))
        print("SNAP room"..room.." "..hex(emu.takeScreenshot()))
        routeRoom=room
      end
      if state==7 then print("TIMEOUT route death");emu.stop(3);return end
      if room>=11 then left,pad,i=-1,{},i+1
      else
        local clock=rd(0x5DF)
        local advanced=routeClock~=clock
        if advanced then routeTick=routeTick+1;routeClock=clock end
        local f=routeTick
        pad={}
        if room==8 then
          -- Stay left of screen20's upper ledge; x72 can strand a different
          -- arrival timing on it. The native lower shaft is x32..95.
          if x>56 then pad.left=true elseif x<40 then pad.right=true end
        elseif room==9 then
          pad.right=true
          -- Generate a fresh jump press after landing, irrespective of the
          -- global clock phase, to cross the native narrow floor gap.
          if state==0 then
            if (rd(0x16)&0x80)==0 then pad.a=true end
          elseif state==1 then pad.a=true end
        elseif room==1 or room==3 then
          if x>84 then pad.left=true elseif x<72 then pad.right=true end
        elseif room==0 and pg==7 then
          if x<152 then pad.right=true elseif x>176 then pad.left=true end
        elseif room==2 then
          -- Wide waterfall ledges: walk, jump, or boost against the downcurrents.
          -- The last ledge leads into the native downshaft at screen 14.
          local points={{9,192,116,0},{10,224,116,0},{11,112,148,2},
            {11,208,116,2},{12,40,148,2},{12,176,116,2},{13,48,84,2},
            {13,176,180,0},{14,80,148,2}}
          local p=points[waterWP]
          if not p then
            local dx=(14-pg)*256+192-x
            if dx>6 then pad.right=true elseif dx< -6 then pad.left=true end
          else
            local dx=(p[1]-pg)*256+p[2]-x
            local vx=rd(0x5D1)*256+rd(0x5D0);if vx>=32768 then vx=vx-65536 end;vx=vx/256
            local error=dx-vx*(state==1 and 20 or 5)
            if error>2 then pad.right=true elseif error< -2 then pad.left=true end
            if not waterTravel then
              if state==0 and (rd(0x16)&0x80)==0 and rd(0x609D)==60 and math.abs(vx)<0.65 and math.abs(y-p[3])<=3 and math.abs(dx)<=8 then
                print("READ waterfall"..waterWP.." "..pg..","..x..","..y..","..rd(0x609D))
                waterWP=waterWP+1;waterTravel=true;waterAge=0
              end
            else
              if state==6 then waterRetry=true end
              if waterRetry then
                pad={}
                if state==0 and (rd(0x16)&0x80)==0 then waterRetry=false;waterAge=0 end
              else
              if advanced then waterAge=waterAge+1 end
              if p[4]==1 or (p[4]==2 and (waterAge<25 or waterAge>28)) then pad.a=true end
              if p[4]==2 and waterAge>28 then pad.up=true end
              if math.abs(dx)<8 or (p[4]==2 and rd(0x609C)~=0 and math.abs(dx)<36) then waterTravel=false;pad={} end
              end
            end
          end
        elseif room==10 then
          local points={{22,80,132},{22,144,100},{22,208,68},{23,32,68},{23,96,100},{23,160,68},{23,248,52},{24,64,100},{24,224,116},{25,32,100},{25,136,132},{25,232,148}}
          local p=points[routeWP]
          if not p then pad.right=true
          else
            local dx=(p[1]-pg)*256+p[2]-x
            local vx=(rd(0x5D1)*256+rd(0x5D0));if vx>=32768 then vx=vx-65536 end;vx=vx/256
            local error=dx-vx*(state==1 and 20 or 5)
            if error>2 then pad.right=true elseif error< -2 then pad.left=true end
            if not routeTravel then
              if state==0 and (rd(0x16)&0x80)==0 and rd(0x609D)==60 and math.abs(vx)<0.65 and math.abs(y-p[3])<=3 and math.abs(dx)<=8 then
                print("READ landing"..routeWP.." "..pg..","..x..","..y..","..rd(0x609D))
                routeWP=routeWP+1;routeTravel=true;routeAge=0
              elseif routeWP==1 and dx>12 then
                if f%42<32 then pad.up=true;pad.a=true end
              end
            else
              if advanced then routeAge=routeAge+1 end
              if not(routeWP==9 or routeWP==11) or (routeAge<25 or routeAge>28) then pad.a=true end
              if routeAge>28 and (routeWP==9 or routeWP==11 or rd(0x609C)==2) then pad.up=true end
              if math.abs(dx)<8 then routeTravel=false;pad={} end
            end
          end
        else
          pad.right=true
          if f%42<32 then pad.a=true end
        end
        if f%8<2 then pad.b=true end
        emu.write(0xB0,0x9C,emu.memType.nesDebug)
        left=left-1
        if left%600==0 then print("READ progress"..left.." "..room..","..pg..","..x..","..y..","..state..","..rd(0x609D)..","..routeWP..","..rd(0x609C)..","..rd(0x14)..","..rd(0x16)..","..waterWP..","..waterAge..","..(waterTravel and 1 or 0)..","..clock) end
        if left<=0 then print("TIMEOUT route limit");emu.stop(3);return end
        return
      end
'''
mesen.LUA_HEAD=mesen.LUA_HEAD.replace('    elseif s[1] == "write" then',handler+'    elseif s[1] == "write" then')
args=[a for a in sys.argv[1:] if a!='--survival']
cp=int(args[0]) if args else 0
if cp not in (0,1): raise SystemExit('checkpoint must be 0 or 1')
if '--survival' in sys.argv:
    mesen.LUA_HEAD=mesen.LUA_HEAD.replace('emu.write(0xB0,0x9C,emu.memType.nesDebug)','')
    mesen.LUA_HEAD=mesen.LUA_HEAD.replace('emu.write(0xB0, 0x9C, emu.memType.nesDebug)','')
q=mesen.Run().start_stage('toad',checkpoint=cp).wait(2)
q.tap('start',after=80)
for _ in range(5): q.tap('right',after=12)
q.tap('start',after=150).read('weapon',0xA0)
q.steps.append('{"grassRoute",12000}')
q.steps.append('{"boss",3000,"continuous Misery access",31}')
q.read('end',0x2B,0x348,0x330,0x378,0x30,0xB0,0x317,0xBF,0x22).snap('end')
z=q.go(timeout=600)

checks=[]
def check(name,ok,detail=''):
    checks.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ')+name+(f' ({detail})' if detail else ''),flush=True)
check('continuous controller route completes',z.code==0 and not z.timeout,z.timeout or z.code)
check('Blade selected through the actual menu',z.reads.get('weapon')==[10],z.reads.get('weapon'))
rooms={int(k[4:]) for k in z.reads if k.startswith('room')}
required={0,1,2,3,6,7,8,9,10,11} if cp==0 else {7,8,9,10,11}
check('native main-route rooms traversed' if cp==0 else 'checkpoint 1 to boss corridor traversed',required<=rooms,sorted(rooms))
landings=[z.reads.get(f'landing{k}',[]) for k in range(1,13)]
check('all twelve water/spike platform landings use normal full fuel',all(len(a)==4 and a[3]==60 for a in landings))
end=z.reads.get('end',[])
check('both native boss doors lead to living 31-HP Misery in stage 1',len(end)==9 and (end[0]&15)==12 and end[4]==0 and 1<=(end[5]&31)<=28 and end[6]==0x8D and (end[7]&31)==31 and end[8]==1,end)
if '--survival' in sys.argv:check('route survives without any health hold',z.code==0 and not z.timeout and len(end)==9 and (end[5]&31)>0,end[5]&31 if len(end)==9 else 'no arrival')
suffix='-survival' if '--survival' in sys.argv else ''
Path(f'build/grasstown-route-mesen-cp{cp}{suffix}.raw.log').write_text(z.log)
z.save_grid(f'build/shots/grasstown-route-cp{cp}{suffix}.png',cols=4)
print('all passed' if all(checks) else 'FAILED',flush=True)
sys.exit(0 if all(checks) else 1)
