"""Mesen controller-only stage audit with a reactive player and recorded pad inputs.

The driver reads collision/actor state and presses buttons. It never writes game RAM.
Outputs are kept under build; a fresh ROM filename isolates existing save files.
"""
import json
import argparse
import hashlib
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesen
from mesen import Run
from check_plains_art import decode_screen
import plains_build as B

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--trace-collision',action='store_true')
args=parser.parse_args()
rom = Path('build/mm4quote.nes').read_bytes()
rooms = [i for i, (_, _, wins) in enumerate(B.ROUTE) for _ in wins]
sets = [t for _, t, wins in B.ROUTE for _ in wins]
banks = {'out': B.OUT_BANK, 'cave': B.CAVE_BANK, 'chr': B.CHR_BANK}
collision = [decode_screen(rom, i, room, sets[i], banks)[1] for i, room in enumerate(rooms)]
grids = '{' + ','.join('"' + ''.join(str(int(c)//16) for c in grid.ravel()) + '"' for grid in collision) + '}'
mesen.LUA_HEAD = mesen.LUA_HEAD.replace('local steps, i, left, pad', '''
local grids=GRIDS
local ticks,lastRoom,roomTicks=0,-1,0
local visited,seenActors={},{}
local ePhase=0
local previousX,blocked,airTicks,groundTicks=-1,0,0,0
local lastA=false
local recover=0
local previousY,idleTicks=-1,0
local recorded={}
local function tile(x,y)
  local page=math.floor(x/256)
  local cx=math.floor((x%256)/16)
  local cy=math.floor(y/16)
  if page<0 or page>=#grids or cy<0 or cy>14 then return 1 end
  return tonumber(grids[page+1]:sub(cy*16+cx+1,cy*16+cx+1))
end
local function record(p)
  local mask=(p.a and 128 or 0)+(p.b and 64 or 0)+(p.up and 8 or 0)+(p.down and 4 or 0)+(p.left and 2 or 0)+(p.right and 1 or 0)
  local last=recorded[#recorded]
  if last and last[2]==mask then last[1]=last[1]+1 else recorded[#recorded+1]={1,mask} end
end
local function finish()
  for _,v in ipairs(recorded) do print("PAD "..v[1].." "..v[2]) end
  local rs,es={},{}
  for r=0,9 do if visited[r] then rs[#rs+1]=r end end
  for a=0,255 do if seenActors[a] then es[#es+1]=a end end
  print("READ visited "..table.concat(rs,","))
  print("READ actors "..table.concat(es,","))
end
local steps, i, left, pad'''.replace('GRIDS', grids))
mesen.LUA_HEAD = mesen.LUA_HEAD.replace('    elseif s[1] == "write" then', '''
    elseif s[1]=="drive" then
      ticks=ticks+1
      local room=rd(0x2B)&15
      local page=rd(0x348)
      local px,y=rd(0x330),rd(0x378)
      local x=page*256+px
      local state=rd(0x30)
      if room~=lastRoom then
        print("ROOM "..room.." frame "..ticks.." HP "..(rd(0xB0)&31))
        roomTicks=0;lastRoom=room;visited[room]=true
        if room==4 then ePhase=0 end
      end
      roomTicks=roomTicks+1
      if roomTicks==100 then print("SNAP room"..room.." "..hex(emu.takeScreenshot())) end
      for k=8,23 do if (rd(0x528+k)&128)~=0 then seenActors[rd(0x300+k)]=true end end
      if x==previousX and y==previousY then idleTicks=idleTicks+1 else idleTicks=0 end
      previousY=y
      if room==1 and page==12 and y>200 then print("READ edge"..ticks.." "..px..","..y..","..rd(0x2D)..","..rd(0x2E)..","..rd(0xF9)..","..rd(0xFC)) end
      if state==7 or (idleTicks>360 and room~=9) or ticks>s[2] or (room==9 and (rd(0xBF)&31)==28 and state==0) then
        print("READ end "..room..","..page..","..px..","..y..","..state..","..(rd(0xB0)&31)..","..(rd(0xBF)&31))
        print("SNAP end "..hex(emu.takeScreenshot()))
        finish();pad={};i=i+1
      else
        if x==previousX then blocked=blocked+1 else blocked=0 end
        previousX=x
        if state==0 then groundTicks=groundTicks+1;airTicks=0 else groundTicks=0;airTicks=airTicks+1 end
        pad={b=(ticks%12)<3}
        local exits={[0]=2264,[3]=5288,[5]=7368}
        local exit=exits[room]
        if room==9 then
          pad={}
        elseif room==2 then
          if px<124 then pad.right=true elseif px>132 then pad.left=true end
        elseif room==4 then
          if ePhase==0 and page==21 and state==0 and y<=105 then ePhase=1 end
          if ePhase==1 and px<=45 then ePhase=2 end
          if ePhase==1 then pad.left=true else pad.up=true end
        elseif room==6 then
          pad.up=true
        elseif room==1 and page==12 then
          if px<232 then pad.right=true elseif px>238 then pad.left=true end
        elseif exit and math.abs(x-exit)<8 then
          pad.up=true
          if state~=3 then
            if state==0 then pad.a=not lastA
            elseif airTicks%20==10 then pad.a=false
            else pad.a=true end
          end
        elseif state==3 then
          pad.up=true
        else
          pad.right=true
          if exit and x>exit then pad.right=nil;pad.left=true end
          local floor=tile(x+24,y+14)
          local wall=tile(x+16,y-4)==1 or tile(x+16,y+4)==1
          local enemy=false
          for k=8,23 do
            if (rd(0x528+k)&128)~=0 and rd(0x300+k)<0x80 then
              local dx=rd(0x348+k)*256+rd(0x330+k)-x
              if dx>0 and dx<64 then enemy=true end
            end
          end
          if room<8 and not (room==7 and page>=35) then
            if state==0 and not lastA and (wall or floor==0 or floor==3 or enemy) then pad.a=true end
            if state==1 then
              if airTicks>=30 and airTicks%20==10 then
                pad.a=false
              elseif airTicks>30 then
                pad.a=true
                if blocked>6 or wall then pad.up=true end
              else pad.a=lastA end
            end
          end
        end
        if recover>0 then
          pad.a=nil;pad.up=nil;recover=recover-1
        elseif blocked>120 and state==1 and room~=2 and room~=4 and room~=6 and room~=9 then
          recover=30;blocked=0;pad.a=nil;pad.up=nil
        end
        lastA=pad.a or false
        record(pad)
        return
      end
    elseif s[1] == "write" then''')
if args.trace_collision:
    mesen.LUA_HEAD=mesen.LUA_HEAD.replace('local rd = function(a) return emu.read(a, emu.memType.nesDebug) end', '''local rd = function(a) return emu.read(a, emu.memType.nesDebug) end
local traceCount=0
emu.addMemoryCallback(function(address,value)
 if (rd(0x2B)&15)==3 and rd(0x348)==16 and rd(0x330)>=80 and rd(0x330)<=100 and rd(0x378)>=120 and rd(0x378)<=160 and traceCount<40 then
  traceCount=traceCount+1
  print("READ probe"..traceCount.." "..address..","..value..","..rd(0xF4)..","..rd(0xF6)..","..rd(0x11)..","..rd(0x12)..","..rd(0x13)..","..rd(0x29)..","..rd(0x03))
 end
end,emu.callbackType.read,0xA400,0xA4FF)''')
    mesen.LUA_HEAD=mesen.LUA_HEAD.replace('if state==7 or (idleTicks>360','if traceCount>=40 or state==7 or (idleTicks>360')
with tempfile.NamedTemporaryFile(dir='build', prefix='plains-audit-', suffix='.nes') as f:
    f.write(rom)
    f.flush()
    r = Run(f.name).start_stage('drill')
    r.steps.append('{"drive",12000}')
    r.read('motion',0x390,0x609C,0x609D,0x3D8,0x3F0,0xF4,0xF6,0x41,0x45,0x46,0x47,0x48)
    result = r.go(timeout=1200)
print('\n'.join(line for line in result.log.splitlines() if line.startswith(('ROOM ', 'READ end', 'READ visited', 'READ actors'))), flush=True)
result.save_grid('build/shots/plains-driven-route.png', cols=4)
segments = []
for line in result.log.splitlines():
    if line.startswith('PAD '):
        _, length, mask = line.split()
        mask = int(mask)
        buttons = [k for k, b in {'a':128,'b':64,'up':8,'down':4,'left':2,'right':1}.items() if mask & b]
        segments.append([int(length), buttons])
end = result.reads.get('end', [])
complete = result.code==0 and not result.timeout and result.reads.get('visited')==list(range(10)) and len(end)==7 and end[0]==9 and end[4]==0 and end[5]>0 and end[6]==28
Path('build/plains-mesen-driven-input.json').write_text(json.dumps({'complete':complete,'rom_sha256':hashlib.sha256(rom).hexdigest(),'segments':segments,'reads':result.reads},indent=1))
print('COMPLETE' if complete else 'BLOCKED', end, result.timeout, flush=True)
sys.exit(0 if complete else 1)
