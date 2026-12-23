"""Mesen Grasstown checkpoint/priority/rain/CHR/music checks; initialization fixtures.
Does not establish a controller-only continuous full-stage route.
"""
import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from pathlib import Path
import grasstown_reskin as stage
from mesen import Run
from grasstown_enemies import PALS,IDS
fails=0
def check(name,ok,detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ')+name+(f' ({detail})' if detail else ''),flush=True)
    fails+=not ok
r=Path('build/mm4quote.nes').read_bytes()[16:];v=stage.vanilla()
b=r[0x21*8192:0x22*8192];vb=v[0x21*8192:0x22*8192]
def controls(data):
    return [data[0x400+int(m)]&0xFC for sc in range(29) for m in stage.vanilla_grid(data,sc)[0].flat]
check('every cell preserves all native collision/control bits',controls(b)==controls(vb))
check('native room links, doors, checkpoint setup and wind/current code retained',
      b[0x1530:0x1560]==vb[0x1530:0x1560] and
      r[0x3E*8192+0x8B3:0x3E*8192+0x8BB]==v[0x3E*8192+0x8B3:0x3E*8192+0x8BB] and
      r[0x3C*8192+0x12C5:0x3C*8192+0x13A0]==v[0x3C*8192+0x12C5:0x3C*8192+0x13A0])
ids=[b[0x1280+i] for i in range(128) if b[0x1100+i]!=255]
check('MM4 stage enemies/subbosses replaced, health and Misery retained',set(ids)=={*IDS.values(),0x5B,0x79},ids)
check('only stage-1 default player priority changes',r[0x3E*8192+0x86B:0x3E*8192+0x87B]==bytes([0 if i==1 else x for i,x in enumerate(v[0x3E*8192+0x86B:0x3E*8192+0x87B])]))
bg=r[0x58*8192:0x58*8192+4096];spr=r[0x62*8192:0x62*8192+1536]
check('midstage overlay reloads matching Grasstown slice',r[0x28*8192+0x1D8A:0x28*8192+0x1D8E]==bytes((0x58,5,0x88,8)))
for cp in (0,1,2):
    q=Run().start_stage('toad',checkpoint=cp).wait(20)
    q.read('start',0x22,0x2B,0x30,0xB0,0x528,0x330,0x348,0x378)
    q.chr('bg',0,0xFFF).chr('enemy',0x1A00,0x1FFF).read('song',0xD9,*range(0x754,0x758))
    q.read('enemy_pals',*range(0x618,0x620))
    q.read('oam0',*range(0x200,0x300)).read('rain0',0x7FF3,0x7FF4,0x7FF0).chr('water0',0xF20,0xFFF).snap('landed')
    # Keep Quote on the safe arrival platform for the menu test. Walking right
    # here steps into the opening pit, so an idle menu-close wait would test death.
    q.wait(10).read('oam1',*range(0x200,0x300)).read('rain1',0x7FF3,0x7FF4,0x7FF0).chr('water1',0xF20,0xFFF)
    q.chr('rainchr',0x2000,0x3FFF).snap('weather')
    q.tap('start',after=80).tap('start',after=150)
    q.read('end_room',0x2B).chr('restored_bg',0,0xFFF).chr('restored_enemy',0x1A00,0x1FFF).snap('after-menu')
    res=q.go();s=res.reads.get('start',[])
    check(f'checkpoint {cp}: Mesen completes and Quote lands alive',res.code==0 and not res.timeout and len(s)==8 and s[0]==1 and s[2]==0 and s[3]&31==28,s)
    # $F2-$FF are the moving water (grasstown_fx.asm), rewritten every few frames
    check(f'checkpoint {cp}: exact background, no sewer overlay',res.chr.get('bg',b'')[:0xF20]==bg[:0xF20])
    check(f'checkpoint {cp}: exact enemy/rain CHR',res.chr.get('enemy')==spr)
    end_room=res.reads.get('end_room',[s[1]])[0]&15
    # CP1 can descend naturally into room8 during this observation. Its frog
    # set intentionally differs; shared actors/rain use identical tile indices.
    set_id=b[0x1560+end_room]
    expected_bank={0x5B:0x63,0x5C:0x62,0x5F:0x5E}.get(set_id,0x62) if end_room!=(s[1]&15) else 0x62
    expected=r[expected_bank*8192:expected_bank*8192+1536]
    check(f'checkpoint {cp}: menu/native transition preserves correct background and enemy set',res.chr.get('restored_bg',b'')[:0xF20]==bg[:0xF20] and res.chr.get('restored_enemy')==expected, (s[1]&15,end_room,hex(expected_bank)))
    check(f'checkpoint {cp}: enemy palettes survive graphics setup',res.reads.get('enemy_pals')==[15,*PALS[2],15,*PALS[3]],res.reads.get('enemy_pals'))
    o=res.reads.get('oam0',[])
    pieces=[o[i:i+4] for i in range(0,len(o),4) if o[i]<239 and (o[i+2]&3)<2 and len(s)==8 and abs(o[i]-s[7])<20]
    check(f'checkpoint {cp}: visible foreground Quote sprites',pieces and all(not(p[2]&0x20) for p in pieces),pieces[:8])
    # background rain: R0 cycles through four streaked copies (CHR units 8-15, bank $7A)
    r0,r1=res.reads.get('rain0',[]),res.reads.get('rain1',[])
    if cp==0:
        ok=len(r0)==3==len(r1) and all(x[1] in (2,3) and x[0] in (8,10,12,14) for x in (r0,r1)) and r0[0]!=r1[0]
    else:
        ok=len(r0)==3==len(r1) and r0[1]==r1[1]==0 and r1[2]==0
    check(f'checkpoint {cp}: background rain cycles outdoors, none underground',ok,(r0,r1))
    check(f'checkpoint {cp}: rain copies loaded intact',res.chr.get('rainchr')==r[0x7A*8192:0x7B*8192])
    w0,w1=res.chr.get('water0'),res.chr.get('water1')
    steps=[stage.B.chr_bytes([t.tobytes() for t in stage.water_tiles(k)]) for k in range(16)]
    def pairs_ok(w):  # 32 bytes a frame: each pattern pair is one of the drawn steps
        return bool(w) and all(w[32*j:32*j+32] in [bytes(st[32*j:32*j+32]) for st in steps] for j in range(7))
    # (every water screen: tools/verify_grasstown_water.py)
    check(f'checkpoint {cp}: water patterns are drawn steps and move',pairs_ok(w0) and pairs_ok(w1) and w0!=w1,(pairs_ok(w0),pairs_ok(w1)))
    song=res.reads.get('song',[])
    check(f'checkpoint {cp}: approved stage song',len(song)==5 and song[0]==1 and all(0xF0<=x<=0xFF for x in song[1:]),song)
    res.save_grid(f'build/shots/grasstown-checkpoint{cp}.png',cols=2)
# the pause menu at each rain phase: its pattern upload must reach the stage set, never a
# rain copy (Split_ScreenOff), and the rain resumes after
for off in range(4):
    q=Run().start_stage('toad',checkpoint=0).wait(40+off).tap('start',after=80).tap('start',after=150)
    q.chr('bg',0,0xFFF).chr('rainchr',0x2000,0x3FFF).read('rain',0x7FF3,0x7FF4)
    res=q.go();x=res.reads.get('rain',[])
    check(f'pause at rain phase {off}: stage patterns and rain copies intact, rain resumes',
          res.code==0 and res.chr.get('bg',b'')[:0xF20]==bg[:0xF20] and res.chr.get('rainchr')==r[0x7A*8192:0x7B*8192] and len(x)==2 and x[1]>0,x)
# Eyes of Flame (song $11) now plays from the MM11 converter data at $Exxx-$Fxxx (verify_bossmusic checks its content)
q=Run().goto_boss('toad').wait(30).chr('bg',0,0xFFF).read('boss',0x317,0xBF,0xD9,*range(0x754,0x758)).snap('arena')
res=q.go();s=res.reads.get('boss',[])
check('native boss access, living 31-HP Misery, Eyes of Flame',res.code==0 and not res.timeout and len(s)==7 and s[0]==0x8D and s[1]&31==31 and s[2]==0x11 and all(0x80<=p for p in s[3:]),s)
check('arena keeps exact Grasstown background',res.chr.get('bg',b'')[:0xF20]==bg[:0xF20])
res.save_grid('build/shots/grasstown-arena.png',cols=1)
print('all passed' if not fails else f'{fails} FAILED',flush=True)
sys.exit(bool(fails))
