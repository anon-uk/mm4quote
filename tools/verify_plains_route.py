"""Continuous Plains opening -> Shovel Knight in Mesen, using controller inputs.

Default fixture: HP held at 28 during travel/combat. --survival removes every HP
write. The native stage-start harness initializes the game, then no player/enemy
position, checkpoints, AI, weapon, level, ammo or Booster fuel is written. Quote
uses the starting Polar Star, real collisions, enemies, ladders and both doors.
--clear continues through a real fight and checks the native clear/reward path.

This establishes one automated route, not human difficulty, Divedrake fidelity,
other weapons/routes, or fortress coverage. Each run uses a fresh ROM filename to
isolate battery saves. Logs, screenshots and the actual route inputs go in build.
"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import mesen

# Counters here choose controller input only; they never replace game state.
STATE = """local routeTick=0;local routeRoom=-1;local phase=0;local age=0
local lastPg=-1;local jumpAge=100;local fightTick=0;local routeInputs={}
"""
HANDLER = r'''

    elseif s[1]=="plainsRoute" then
      local r=rd(0x2B)&15;local pg=rd(0x348);local x=rd(0x330);local y=rd(0x378);local st=rd(0x30)
      local f=routeTick
      if r==3 and pg==5 and f%20==0 then print("READ cave"..f.." "..x..","..y..","..st..","..phase..","..age..","..rd(0x5D0)..","..rd(0x5D1)) end
      -- Audit live attackers independently of the generator's map-ID allowlist.
      -- Pickups/entrance effects have neither contact nor shootable flags.
      for slot=8,23 do
        local kind=rd(0x300+slot)
        local flags=rd(0x408+slot)
        if kind~=0 and kind~=0x9D and (rd(0x528+slot)&128)~=0 and (flags&192)~=0 and
           kind~=0x7A and kind~=0x7B and kind~=0x7E and kind~=0x7F then
          print("READ nativeHostiles "..kind..","..r..","..pg..","..slot)
          print("TIMEOUT unconverted hostile actor")
          print("SNAP native-hostile "..hex(emu.takeScreenshot()))
          emu.stop(3);return
        end
      end
      if pg~=lastPg then
        phase=0;age=0;lastPg=pg
        print("READ screen"..pg.." "..f..","..r..","..x..","..y)
      end
      local vx=rd(0x5D1)*256+rd(0x5D0);if vx>=32768 then vx=vx-65536 end;vx=vx/256
      local function steer(target)
        local err=target-x-vx*5
        local p={};if err>2 then p.right=true elseif err< -2 then p.left=true end;return p
      end
      if routeRoom~=r then
        print("READ room"..r.." "..f..","..pg..","..x..","..y..","..(rd(0xB0)&31))
      end
      if routeRoom~=r or f%300==0 then
        print("READ t"..f.." "..r..","..pg..","..x..","..y..","..st..","..(rd(0xB0)&31)..","..rd(0x609D)..","..phase)
        if routeRoom~=r then print("SNAP room"..r.." "..hex(emu.takeScreenshot())) end
        routeRoom=r
      end
      if st==7 or f>=12000 then
        print("READ routeFailed "..r..","..pg..","..x..","..y..","..st..","..(rd(0xB0)&31)..","..phase..","..age)
        print("TIMEOUT "..(st==7 and "route death" or "route frame limit"))
        print("SNAP failed "..hex(emu.takeScreenshot()))
        emu.stop(3);return
      end
      if r==9 then
        print("READ nativeHostiles 0")
        print("READ routeEnd "..r..","..pg..","..x..","..y..","..st..","..(rd(0xB0)&31))
        for _,segment in ipairs(routeInputs) do print("PAD "..segment[1].." "..segment[2]) end
        print("SNAP doors "..hex(emu.takeScreenshot()));pad={};i=i+1
      else
        pad={right=true}
        -- Aim with momentum braking before grabbing the opening ladder.
        if r==0 then
          if pg==1 and x>185 then
            local vx=rd(0x5D1)*256+rd(0x5D0);if vx>=32768 then vx=vx-65536 end
            local err=216-x-vx/256*5
            pad={up=true};if err>2 then pad.right=true elseif err< -2 then pad.left=true end
          end
          if st==0 or st==1 then pad.a=f%50<35 end
        elseif r==1 then
          if x>100 and st==3 then pad={up=true}
          elseif x>46 then pad={left=true,a=f%50<35}
          else pad={up=true,a=f%50<35} end
        elseif r==2 then
          if st==3 and pg==3 then pad={up=true}
          elseif pg==4 and x>=210 then pad={down=true}
          elseif st==0 or st==1 then pad.a=f%50<35 end
        -- Upper cave: land before crossing spikes; use the left shaft and
        -- Booster flight below the overhang before dropping to the next screen.
        elseif r==3 then
          if pg==5 then
            if phase==0 then
              if st==3 then pad={down=true}
              else
                pad=steer(72);pad.a=age%50<35
                age=age+1
                if x<85 and st==0 then phase=1;age=0 end
              end
            elseif phase==1 then
              pad=steer(56)
              if y>152 then phase=2 end
            elseif phase==2 then
              -- The upper landing refills the native60-frame fuel supply.
              -- Fly below its underside, above the lower spike beds.
              pad={right=true,a=true}
              if x>188 then phase=4 end
            else pad=steer(200) end
          else
            if phase==0 then
              pad=steer(200)
              if st==0 then phase=1;age=0 end
            else pad=steer(48);pad.a=age%50<35;age=age+1 end
          end
        -- Lower cave: short jumps under the spike ceiling, then the tall
        -- stair jump and the real exit ladder.
        elseif r==4 then
          if pg==7 then
            if x>202 and st==0 then jumpAge=0 end
            pad.a=jumpAge<12;jumpAge=jumpAge+1
            if x>228 then pad.a=f%50<35 end
          elseif pg==8 then
            local nearGap=(x>44 and x<95) or (x>140 and x<191)
            if nearGap and st==0 then jumpAge=0 end
            pad.a=jumpAge<12;jumpAge=jumpAge+1
            if x>228 then pad.a=f%50<35 end
          else
            pad.a=f%50<35
            if x>185 then pad=steer(216);pad.up=true;pad.a=f%50<35 end
          end
        elseif r==5 then
          -- Rest on the real platforms, then generate fresh jump/boost presses.
          -- Absolute-clock jumps can step off the bottom ledge onto spikes.
          if phase==0 then
            pad={up=true}
            if st==0 then phase=1 end
          elseif phase==1 then
            pad=steer(192)
            if st==0 and math.abs(x-192)<6 and math.abs(vx)<0.5 then phase=2;age=0;pad={} end
          elseif phase==2 then
            pad=steer(144);pad.a=age<25 or age>28
            if age>28 then pad.up=true end
            age=age+1
            if st==0 and y<=136 and x<156 then phase=3;age=-6;pad={} end
          elseif phase==3 then
            if age<0 then pad=steer(144);age=age+1
            else
              pad=steer(80);pad.a=age<25 or age>28
              if age>28 then pad.up=true end
              age=age+1
              if st==0 and y<=88 and x<92 then phase=4;pad={} end
            end
          else
            pad=steer(40);pad.up=true
            if st==3 then pad={up=true} end
          end
        elseif r>=6 then
          if st==3 then pad={up=true}
          elseif st==0 or st==1 then pad.a=f%50<35 end
        end
        pad.b=f%8<2
        if routeProtect then emu.write(0xB0,0x9C,emu.memType.nesDebug) end
        local mask=(pad.a and 128 or 0)+(pad.b and 64 or 0)+(pad.up and 8 or 0)+(pad.down and 4 or 0)+(pad.left and 2 or 0)+(pad.right and 1 or 0)
        local tail=routeInputs[#routeInputs]
        if tail and tail[2]==mask then tail[1]=tail[1]+1 else routeInputs[#routeInputs+1]={1,mask} end
        routeTick=f+1;return
      end
    elseif s[1]=="plainsFight" then
      local hp=rd(0xBF)&31
      if hp==0 or rd(0x317)~=0x7E then
        print("READ fightEnd "..fightTick..","..hp)
        pad={};i=i+1
      elseif fightTick>=6000 or rd(0x30)==7 then
        print("TIMEOUT "..(rd(0x30)==7 and "fight death" or "fight frame limit"))
        emu.stop(3);return
      else
        local dx=rd(0x347)-rd(0x330)
        pad={b=fightTick%12<2}
        if dx<0 then pad.left=true else pad.right=true end
        if math.abs(dx)<32 and rd(0x38F)<rd(0x378)-20 then pad.up=true end
        if routeProtect then emu.write(0xB0,0x9C,emu.memType.nesDebug) end
        fightTick=fightTick+1;return
      end
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--survival', action='store_true', help='disable all health writes')
    parser.add_argument('--clear', action='store_true', help='continue through Shovel Knight and rewards')
    parser.add_argument('--out', type=Path, help='optional screenshot grid path')
    args = parser.parse_args()
    rom = (ROOT / 'build/mm4quote.nes').read_bytes()
    sha1 = hashlib.sha1(rom).hexdigest()
    print('ROM SHA1 ' + sha1, flush=True)
    print('Fixture: ' + ('no health writes' if args.survival else 'health held at 28'), flush=True)
    original = mesen.LUA_HEAD
    head = original.replace('    elseif s[1] == "write" then', HANDLER + '    elseif s[1] == "write" then')
    # The common boss-door helper normally holds HP too. Gate its write in the
    # same way as the route/combat handlers, including --survival door traversal.
    head = head.replace('emu.write(0xB0, 0x9C, emu.memType.nesDebug)',
                        'if routeProtect then emu.write(0xB0, 0x9C, emu.memType.nesDebug) end')
    mesen.LUA_HEAD = ('local routeProtect=' + str(not args.survival).lower() + '\n' + STATE + head)
    try:
        with tempfile.TemporaryDirectory(prefix='plains-route-') as tmp:
            path = Path(tmp) / (Path(tmp).name + '.nes')
            path.write_bytes(rom)
            q = mesen.Run(str(path)).start_stage('drill').snap('opening')
            q.steps.append('{"plainsRoute"}')
            q.steps.append('{"boss",3000,"continuous Shovel Knight access",31}')
            q.read('arena', 0x22, 0x2B, 0x348, 0x30, 0xB0, 0x317, 0xBF, 0xA0).snap('arena')
            if args.clear:
                q.steps.append('{"plainsFight"}')
                q.wait(2400).read('reward', 0xA9, 0x6074).snap('reward')
            z = q.go(timeout=600)
    finally:
        mesen.LUA_HEAD = original

    passed = []
    def check(label, ok, detail=''):
        passed.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + label + (': ' + str(detail) if detail != '' else ''), flush=True)

    check('no unconverted hostile actors during traversal', z.reads.get('nativeHostiles') == [0], z.reads.get('nativeHostiles'))
    check('continuous route completes', z.code == 0 and not z.timeout, z.timeout or z.code)
    rooms = [int(k[4:]) for k in z.reads if k.startswith('room')]
    check('all ten native rooms first reached in order', rooms == list(range(10)), rooms)
    screens = {int(k[6:]) for k in z.reads if k.startswith('screen')}
    arena = z.reads.get('arena', [])
    if len(arena) == 8:
        screens.add(arena[2])
    check('all 23 native screens visited', screens == set(range(23)), sorted(screens))
    check('both doors lead to living 31-HP Shovel Knight',
          len(arena) == 8 and arena[0] == 2 and arena[1] & 15 == 9 and arena[2:4] == [22, 0] and
          1 <= (arena[4] & 31) <= 28 and arena[5] == 0x7E and arena[6] & 31 == 31, arena)
    check('starting Polar Star retained without weapon/level/ammo writes', len(arena) == 8 and arena[7] == 0)
    if args.clear:
        check('controller fight defeats Shovel Knight', len(z.reads.get('fightEnd', [])) == 2 and z.reads['fightEnd'][1] == 0,
              z.reads.get('fightEnd'))
        reward = z.reads.get('reward', [])
        check('native defeat awards Drill clear bit and Whimsical Star',
              len(reward) == 2 and reward[0] & 4 and reward[1] & 2, reward)

    suffix = ('-survival' if args.survival else '-protected') + ('-clear' if args.clear else '')
    out = ROOT / ('build/plains-route' + suffix)
    out.with_suffix('.log').write_text(z.log + ('\nSTDERR\n' + z.stderr if z.stderr else ''))
    if z.code != 0 and z.stderr:
        print(z.stderr, flush=True)
    segments = [[int(parts[1]), int(parts[2])] for line in z.log.splitlines()
                if line.startswith('PAD ') for parts in [line.split()]]
    out.with_suffix('.json').write_text(json.dumps(dict(
        rom_sha1=sha1, health_protected=not args.survival, clear=args.clear,
        passed=all(passed), emulator_exit=z.code, timeout=z.timeout,
        reads=z.reads, route_inputs=segments,
        input_format='[video frames, controller mask]; A=128 B=64 up=8 down=4 left=2 right=1',
    ), indent=2) + '\n')
    z.save_grid(str(args.out or out.with_suffix('.png')), cols=4)
    print('all passed' if all(passed) else 'FAILED', flush=True)
    return 0 if all(passed) else 1


if __name__ == '__main__':
    raise SystemExit(main())
