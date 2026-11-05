"""Mesen medley preview checks. No cynes or Pillow dependency.

Usage: python3 -I tools/verify_docrobot.py startup|menu|route|boss|phase
Set MESEN to the Mesen executable when it is not in the default location.
Route is controller-driven with an explicit per-frame health fixture. Boss
uses Lv3 Polar Star and a health fixture to check real damage/death/rewards.
These fixtures do not establish natural-difficulty survival or full-game parity.
"""
import ast, pathlib, subprocess, re, sys, os
MESEN=os.environ.get('MESEN', '/Applications/Mesen.app/Contents/MacOS/Mesen' if sys.platform=='darwin' else str(pathlib.Path(__file__).resolve().parent/'mesen/Mesen'))
ROOT=pathlib.Path(__file__).resolve().parent.parent
tree=ast.parse((ROOT/'tools/mesen.py').read_text())
HEAD=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='LUA_HEAD' for t in n.targets))
def start(checkpoint=0):
    steps=['{"hold",840,{}}']
    def tap(b,after=30):steps.extend(['{"hold",6,{'+b+'=true}}','{"hold",'+str(after)+',{}}'])
    for _ in range(3):tap('start',90)
    tap('up');tap('right');tap('start',60)
    if checkpoint>=0:steps.append('{"write",31,'+str(checkpoint)+'}')
    if checkpoint==0:steps.append('{"input",{select=true}}')
    steps+=['{"until",48,10,1600,"teleport"}','{"until",48,0,1000,"landing"}']
    steps.append('{"input",{}}')
    return steps
def run(name,steps,extra='',timeout=60):
    head=HEAD.replace('STEPS','{'+',\n'.join(steps)+'}',1)
    head=head.replace('elseif s[1] == "write" then','elseif s[1] == "input" then pad=s[2];i=i+1\n    elseif s[1] == "write" then')
    if extra:head=head.replace('elseif s[1] == "write" then',extra+'\n    elseif s[1] == "write" then')
    out=ROOT/'build/docrobot/verification';out.mkdir(parents=True,exist_ok=True)
    lua=out/(name+'.lua');lua.write_text(head)
    env=dict(os.environ);xvfb=None
    if sys.platform!='darwin':   # Linux, as tools/mesen.py: system libstdc++ (Mesen 2.1.1's own clashes), its own HOME
        env.update(LD_PRELOAD='/usr/lib/x86_64-linux-gnu/libstdc++.so.6',HOME=os.path.dirname(MESEN))
    if sys.platform!='darwin' and not env.get('DISPLAY'):   # headless Linux: Mesen needs an X display
        env['DISPLAY']=':96';xvfb=subprocess.Popen(['Xvfb',':96','-screen','0','640x480x24'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        import time;time.sleep(0.5)
    try:p=subprocess.run([MESEN,'--testrunner','--timeout='+str(timeout),str(ROOT/'build/mm4quote.nes'),str(lua)],capture_output=True,text=True,timeout=timeout+10,env=env)
    finally:
        if xvfb:xvfb.terminate()
    (out/(name+'.log')).write_text(p.stdout+p.stderr)
    for label,data in re.findall(r'^SNAP (\S+) ([a-f0-9]+)$',p.stdout,re.M):(out/(name+'-'+label+'.png')).write_bytes(bytes.fromhex(data))
    print('\n'.join(l for l in p.stdout.splitlines() if not l.startswith(('SNAP ','CHR ','STATE '))))
    print('exit',p.returncode)
    return p

ROUTE = r"""elseif s[1] == "route" then
      if left<0 then left=s[2];t=0;lastx=-1;stuck=0 end
      local x=rd(0x348)*256+rd(0x330)
      if x==lastx then stuck=stuck+1 else stuck=0 end
      lastx=x
      pad={right=true,b=(t%12)<2}
      if left==s[2] then jumpLeft=0;jumpCooldown=0 end
      local function solid(wx,wy)
        if wy<0 or wy>=240 then return false end
        local screen=wx//256
        local room=screen<16 and screen//2 or screen-8
        if room<0 or room>9 then return true end
        local base=(0x73+room)*8192
        local function rom(a)return emu.read(base+a,emu.memType.nesPrgRom)end
        local col=(wx%256)//16;local row=wy//16
        local sid=rom(0x1500+screen)
        local block=rom(0x900+sid*64+(row//2)*8+col//2)
        local tile=rom(0x500+block*4+(row%2)*2+col%2)
        return (rom(0x400+tile)&0x10)~=0
      end
      if jumpLeft>0 then jumpLeft=jumpLeft-1;pad.a=true
      elseif jumpCooldown>0 then jumpCooldown=jumpCooldown-1
      elseif rd(0x30)==0 and (solid(x+12,rd(0x378)+4) or not solid(x+22,rd(0x378)+15) or stuck>10) then
        jumpLeft=28;jumpCooldown=8;pad.a=true
      end
      if t%120==0 then print("ROUTE "..t..","..rd(0x2B)..","..x..","..rd(0x378)..","..rd(0x30)..","..rd(0xB0)..","..rd(0x317)..","..rd(0xBF)..","..rd(0xF0)..","..rd(0xF1)) end
      if t%600==0 then print("SNAP route"..t.." "..hex(emu.takeScreenshot())) end
      t=t+1;left=left-1
      if rd(0x317)==0x71 and (rd(0xBF)&31)==31 then print('ROUTE_BOSS_READY '..t);left=0 end
      if (rd(0x2B)&15)==9 then pad={} end
      if left<=0 then pad={};left=-1;i=i+1 else return end"""
FIGHT = r"""elseif s[1] == "fight" then
      if left<0 then left=s[2];t=0;healing=false end
      if rd(0x497)==5 and not healing then print('ETANK_USE '..t);healing=true end
      if rd(0x497)~=5 then healing=false end
      local bx=rd(0x347);local px=rd(0x330);local dx=bx-px
      pad={b=(t%12)==1}
      if t%12==0 or math.abs(dx)>72 then
        if dx<0 then pad.left=true else pad.right=true end
      elseif math.abs(dx)<48 and t%12>2 then
        pad.left=(dx>0 and px>40) or px>220;pad.right=(dx<0 and px<220) or px<40
      end
      if (t%65)<22 then pad.a=true end
      if t%120==0 then print('FIGHT '..t..','..rd(0x317)..','..rd(0xBF)..','..rd(0x467)..','..rd(0x497)..','..rd(0x4df)..','..px..','..bx..','..rd(0x38f)..','..rd(0xB0)..','..rd(0x30)) end
      if t%600==0 then print("SNAP fight"..t.." "..hex(emu.takeScreenshot())) end
      t=t+1;left=left-1
      if left<=0 or rd(0x317)~=0x71 or rd(0x30)==7 then pad={};left=-1;i=i+1 else return end"""

def main():
    case=sys.argv[1] if len(sys.argv)>1 else 'startup'
    if case=='hallway':
        p=run('default-hallway',start(-1)+['{"snap","hallway"}','{"read","hallway",34,43,48,176,31,840}'])
        assert p.returncode==0 and 'READ hallway 7,40,0,156,2,16' in p.stdout
        print('PASS default entry spawns in hallway without checkpoint memory writes')
    elif case=='startup':
        for cp in range(3):
            p=run('checkpoint'+str(cp),start(cp)+['{"snap","landing"}','{"read","landing",34,43,48,176}'])
            assert p.returncode==0 and 'TIMEOUT' not in p.stdout
            assert re.search(r'READ landing 7,(32|36|40),0,156',p.stdout)
        print('PASS all three native checkpoints land alive')
    elif case=='menu':
        for cp in range(3):
            s=start(cp)+['{"chr","before",0,4095}','{"hold",6,{start=true}}','{"hold",90,{}}','{"snap","menu"}','{"hold",6,{start=true}}','{"hold",90,{}}','{"chr","after",0,4095}','{"snap","restored"}']
            p=run('menu'+str(cp),s)
            chunks=dict(re.findall(r'^CHR (\S+) ([0-9a-f]+)$',p.stdout,re.M))
            assert p.returncode==0 and chunks['before']==chunks['after']
        print('PASS menu restores exact background CHR at all three checkpoints')
    elif case=='route':
        handler=ROUTE.replace('pad={right=true,b=(t%12)<2}','pad={right=true,b=(t%12)<2}\n      emu.write(0xB0,0x9C,emu.memType.nesDebug)')
        p=run('route',start()+['{"route",8000}','{"snap","boss"}'],handler,200)
        assert p.returncode==0 and 'ROUTE_BOSS_READY' in p.stdout
        rows=[list(map(int,l[6:].split(','))) for l in p.stdout.splitlines() if l.startswith('ROUTE ')]
        assert not any(r[4]==7 for r in rows),'Route died despite health fixture'
        assert set(range(10)) <= {r[1]&15 for r in rows}
        print('PASS continuous opening-to-boss controller route with health protection')
    elif case=='sfx':
        global HEAD
        saved_head=HEAD
        HEAD="""emu.addMemoryCallback(function()
          local state=emu.getState()
          if state['cpu.x']==23 then print('BOSS_SFX '..state['cpu.a']) end
        end,emu.callbackType.exec,0xF6BE)
        """+HEAD
        steps=start(2)+['{"hold",300,{right=true}}','{"until",191,31,1200,"boss bar"}','{"hold",60,{}}','{"write",1247,0}','{"write",1175,2}','{"write",1151,24}','{"hold",3,{}}','{"write",1247,5}','{"write",1151,72}','{"hold",3,{}}','{"write",1247,1}','{"write",1175,1}','{"write",1151,1}','{"hold",45,{}}','{"write",1127,4}','{"write",191,4}','{"hold",80,{}}']
        p=run('sfx',steps)
        HEAD=saved_head
        ids=set(map(int,re.findall(r'BOSS_SFX (\d+)',p.stdout)))
        assert p.returncode==0 and {0x3D,0x19,0x23,0x29}<=ids and 0 not in ids
        print('PASS native charged shot, Ring, landing and refill SFX reach the sound queue')
    elif case=='presentation':
        steps=start(-1)
        steps.insert(7,'{"snap","select"}')
        pos=next(i for i,x in enumerate(steps) if '"until",48,10' in x)
        steps[pos:pos]=['{"hold",240,{}}','{"snap","intro-name"}']
        p=run('names',steps)
        assert p.returncode==0
        print('PASS select and entrance presentation captured through normal entry')
    elif case=='heal':
        steps=start(2)+['{"hold",300,{right=true}}','{"until",191,31,1200,"boss bar"}','{"hold",60,{}}','{"write",1127,4}','{"write",191,4}','{"hold",20,{}}','{"snap","tank"}','{"read","drinking",1199,1175,1391}','{"hold",60,{}}','{"read","full",1127,191,1199,1319}','{"write",1127,4}','{"write",191,4}','{"hold",3,{}}','{"read","spent",1199,1175}']
        p=run('etank',steps)
        assert p.returncode==0 and 'READ drinking 1,5,14' in p.stdout
        assert 'READ full 31,31,1,1' in p.stdout
        match=re.search(r'READ spent 1,(\d+)',p.stdout)
        assert match and int(match[1])!=5
        print('PASS visible E-tank heals full once and phase two remains latched')
    elif case=='phase':
        # Deterministic combat fixture: enter normally, then set health and
        # one volley timer to inspect simultaneously live enemy projectiles.
        handler="""elseif s[1]=='pair' then
          local kinds={}
          for slot=4,22 do
            if rd(0x300+slot)==0xCF then table.insert(kinds,rd(0x510+slot)) end
          end
          table.sort(kinds)
          print('PAIR '..table.concat(kinds,','));i=i+1"""
        steps=start(2)+['{"hold",300,{right=true}}','{"until",191,31,1200,"boss bar"}','{"hold",60,{}}','{"write",1127,15}','{"write",191,15}','{"write",1247,6}','{"write",1175,2}','{"write",1151,72}','{"hold",3,{}}','{"pair"}','{"snap","phase2"}']
        p=run('phase2',steps,handler)
        match=re.search(r'^PAIR ([0-9,]+)$',p.stdout,re.M)
        assert p.returncode==0 and match and {2,6}<=set(map(int,match[1].split(',')))
        print('PASS simultaneous Rain and Dust projectiles at 15 HP')
    elif case=='boss':
        handler=FIGHT.replace('if (t%65)<22 then pad.a=true end','if (t%65)<22 then pad.a=true end\n      emu.write(0xB0,0x9C,emu.memType.nesDebug)')
        s=start(2)+['{"hold",300,{right=true}}','{"until",191,31,1200,"boss bar"}','{"hold",60,{}}','{"write",24581,2}','{"write",24624,2}','{"fight",30000}','{"hold",900,{}}']
        for _ in range(6):s+=['{"hold",6,{a=true,start=true}}','{"hold",120,{}}']
        s+=['{"snap","clear"}','{"read","clear",169,24689,24692}']
        p=run('boss',s,handler,720)
        m=re.search(r'READ clear (\d+),(\d+),(\d+)',p.stdout)
        assert p.returncode==0 and m
        mask,saved,flags=map(int,m.groups())
        assert mask&128 and saved&128 and flags&1
        assert p.stdout.count('ETANK_USE ')==1
        print('PASS real weapon damage, native death, stage completion, save and barrier reward')
    else:raise SystemExit('Choose startup, menu, route or boss')
if __name__=='__main__':main()
