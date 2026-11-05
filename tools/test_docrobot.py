"""Medley loader, room seams and Doc Robot palette regression checks.

Runs assembled code with the project's CPU interpreter. Runtime playability is
checked separately in Mesen; this does not substitute for a continuous route.
"""
import os
import re
import sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM, VANILLA
from docrobot_stage import SOURCES
import mm4spr

SYM={m[2]:int(m[1],16) for m in re.finditer(r'base \$([0-9a-f]+); ([\w.]+):',Path('build/mm4quote.sym').read_text())}
B=8192

class GraphicsCPU(CPU):
    def __init__(self):
        super().__init__(banks=(0x50,0x30))
        self.ram[0xF5],self.ram[0xF6]=self.banks
        self.ppu=bytearray(0x4000)
        self.ppu_addr=self.latch=self.ctrl=0
    def wr(self,a,v):
        if a==0x2000:self.ctrl=v
        elif a==0x2006:
            if self.latch:self.ppu_addr=(self.ppu_addr&0xFF00)|v
            else:self.ppu_addr=(self.ppu_addr&255)|(v<<8)
            self.latch^=1
        elif a==0x2007:
            self.ppu[self.ppu_addr&0x3FFF]=v
            self.ppu_addr=(self.ppu_addr+(32 if self.ctrl&4 else 1))&0x3FFF
        else:super().wr(a,v)
    def rd(self,a):
        if a==0x2002:self.latch=0;return 0
        return super().rd(a)

def native_graphics(stage,room):
    out=bytearray(0x2000)
    def descriptor(bank,index,hi,tiles):
        base=bank*B
        p=VANILLA[base+0x1800+index]|VANILLA[base+hi+index]<<8
        p=base+(p&8191)
        p+=1 if VANILLA[p]&128 else 8
        while VANILLA[p]!=255:
            source,n,src,dst=VANILLA[p:p+4]
            length=n*(16 if tiles else 256)
            off=source*B+(src-0x80)*256
            # The shared player pages in bank 0 are intentionally Quote's CHR;
            # stage backgrounds and native enemy source banks stay vanilla.
            data=ROM if source==0 or dst==0x19 else VANILLA
            out[dst*256:dst*256+length]=data[off:off+length]
            p+=4
    descriptor(0x28,stage,0x1870,False)
    overlay=VANILLA[(32+stage)*B+0x1560+room]
    if overlay:descriptor(0x29,overlay,0x1860,True)
    return out

for scene,(stage,room,_) in enumerate(SOURCES):
    c=GraphicsCPU()
    c.x=scene+11
    c.ram[0x22]=7;c.ram[0x2B]=scene;c.ram[0xFF]=0x88
    c.call(SYM['Doc_LoadFar'],limit=300000)
    assert c.banks==[0x50,0x30],(scene,c.banks)
    assert [c.ram[0xF5],c.ram[0xF6]]==[0x50,0x30]
    assert c.x==scene+11,('caller object index',scene,c.x)
    assert c.ram[0x5E2]==c.ram[0x5E3]==255 and c.ram[0x5E4]==0
    expected=native_graphics(stage,room if scene<8 else 0)
    assert c.ppu[:0x1000]==expected[:0x1000],('background',scene)
    if scene<8:
        assert c.ppu[0x1000:0x2000]==expected[0x1000:0x2000],('sprites',scene)
    else:
        assert c.ppu[0x1A00:0x2000]==ROM[0x51*B:0x51*B+1536]
    print('PASS scene',scene,'exact native CHR, correct transfer lengths, caller banks restored')

for screen in range(18):
    c=CPU(banks=(0x38,0x73));c.ram[0xF5]=0x38;c.ram[0xF6]=0x27
    c.ram[0x22]=7;c.ram[0x2B]=max(0,screen//2-1);c.y=screen
    c.call(SYM['Doc_RenderBank'])
    room=screen//2 if screen<16 else screen-8
    assert c.banks==[0x38,0x73+room],(screen,c.banks)
    assert c.y==screen and c.ram[0xF4]==0x73+room
print('PASS all eighteen render screens map independently of the previous room')
for stage,bank,want in ((0,0x20,0x20),(1,0x21,0x21),(2,0x22,0x64)):
    c=CPU(banks=(0x38,bank));c.ram[0xF5]=0x38;c.ram[0xF6]=bank
    c.ram[0x22]=stage;c.y=3
    c.call(SYM['Doc_RenderBank'])
    assert c.banks==[0x38,want] and c.y==3
print('PASS original stage banking and Plains room mapping remain intact')

def map_tile(d,screen,x,y):
    sid=d[0x1500+screen]
    block=d[0x900+sid*64+(y//2)*8+x//2]
    return d[0x500+block*4+(y%2)*2+x%2]
for scene,(stage,_,start) in enumerate(SOURCES[:8]):
    d=ROM[(0x73+scene)*B:(0x74+scene)*B]
    native=VANILLA[(32+stage)*B:(33+stage)*B]
    for k in range(2):
        screen=scene*2+k
        # Each pan has a flat, clear 64px landing, at exactly the same height.
        for x in (range(4) if k==0 else range(12,16)):
            for y in range(15):
                tile=map_tile(d,screen,x,y)
                assert d[0x400+tile]&0xFC==(16 if y>=12 else 0),(scene,k,x,y)
        # The playable middle remains byte-for-byte native metatile identities.
        for x in (range(8,16) if k==0 else range(8)):
            for y in range(15):
                assert map_tile(d,screen,x,y)==map_tile(native,start+k,x,y)
        heights=[]
        for x in range(8) if k==0 else range(8,16):
            heights.append(next(y*16 for y in range(15) if d[0x400+map_tile(d,screen,x,y)]&0x10))
        assert all(abs(a-b)<=32 for a,b in zip(heights,heights[1:])),(scene,k,heights)
print('PASS all joins have matching 192px floors, clear landings and bounded steps')
print('PASS native middle layouts retain original metatile identities')

def rd(a):return ROM[0x51*B+(a&8191)]
import mm3spr
# Doc Robot (tools/docrobot2chr.py): body pieces on boss palette 2, skull face on 3; with the
# MM3 ROM present (tools/mm3_rom.sh) every piece matches MM3's own frame and palette split.
mm3=mm3spr.MM3() if mm3spr.available() else None
face=body=0
for aid,native in {1:0x01,2:0x05,3:0x03,4:0x02,5:0x05,14:0x01}.items():
    p=rd(0xBE00+aid)|rd(0xBF00+aid)<<8
    n=rd(p)+1
    for i in range(n):
        sid=rd(p+2+i);sp=rd(0xB800+sid)|rd(0xBA00+sid)<<8
        cnt=rd(sp)+1
        attrs=[rd(sp+3+j*2) for j in range(cnt)]
        assert all(a&3 in (2,3) for a in attrs),(aid,i,attrs)
        if mm3:
            fr=mm3.anim(native)[1][i]
            src=[a&3 for t,a,dy,dx in mm3.frame(fr)]
            assert [3 if v==1 else 2 for v in src]==[a&3 for a in attrs][:len(src)],(aid,i)
        face+=sum(a&3==3 for a in attrs);body+=sum(a&3==2 for a in attrs)
assert face and body
print('PASS Doc Robot body and face palettes in every boss animation'+(' (matches MM3)' if mm3 else ''))
assert ROM[0x3F*B+0xFA:0x3F*B+0x100]==VANILLA[0x3F*B+0xFA:0x3F*B+0x100]
print('PASS fixed code following reclaimed unused sprite entries is intact')

# Native player kinematics, tested against fixed-point calculations.
for facing,sign in ((1,1),(2,-1)):
    c=CPU(banks=(0x7D,0x7D));c.x=23
    c.ram[0x347]=128;c.ram[0x437]=facing
    c.ram[0x3D7]=1;c.ram[0x3BF]=0x4C
    for t in range(1,41):
        c.call(SYM['Doc_MoveX'])
        assert (c.ram[0x347]<<8|c.ram[0x32F])==128*256+sign*t*0x14C
print('PASS boss native fractional walk in both directions')
c=CPU(banks=(0x7D,0x7D));c.x=23
c.ram[0x38F]=c.ram[0x4C7]=192;c.ram[0x407]=5
pos=192*256;v=5*256;apex=192
for t in range(1,50):
    if v or pos<192*256:
        pos-=v;v-=64
        if v<0 and pos>=192*256:pos=192*256;v=0
    c.call(SYM['Doc_Jump'])
    actual=c.ram[0x38F]*256+c.ram[0x377]
    assert actual==pos,(t,actual,pos)
    apex=min(apex,actual//256)
assert apex==139 and c.ram[0x407]==c.ram[0x3EF]==0
print('PASS boss jump follows native gravity and lands without snapping')
c.ram[0x557]=2;c.ram[0x56F]=3;c.ram[0x587]=7;c.a=3
c.call(SYM['Doc_Anim'])
assert c.ram[0x557]==2 and c.ram[0x587]==7
print('PASS repeated poses preserve animation frame and timer')

for hp,weapon,expected in ((31,0,[0]),(16,3,[3]),(15,0,[1,5]),(15,3,[3,7]),(1,8,[8,4]),(0,2,[])):
    c=CPU(banks=(0x7D,0x7D));c.x=23
    c.ram[0xBF]=hp;c.ram[0x4DF]=weapon
    fired=[]
    c.stubs[SYM['Doc_Spawn']]=lambda cpu:fired.append(cpu.ram[0x4DF])
    c.call(SYM['Doc_Fire'])
    assert fired==expected,(hp,weapon,fired)
    assert c.ram[0x4DF]==weapon and c.sp==0xFD
print('PASS half-health phase fires two distinct boss weapons and preserves attack state')

for stage,checkpoint,buttons,want_cp,want_room in ((7,0,0,2,8),(7,0,32,0,0),(7,1,0,1,4),(7,2,0,2,8),(0,0,0,0,0)):
    c=CPU(banks=(0x50,0x27));c.ram[0x22]=stage;c.ram[0x1F]=checkpoint;c.ram[0x16]=buttons
    c.stubs[0xC457]=lambda cpu:None
    c.call(SYM['Plains_Start'])
    assert c.ram[0x1F]==want_cp and c.ram[0x2B]==want_room,(stage,checkpoint,buttons)
print('PASS hallway default, Select full-stage bypass and existing checkpoints')
for facing,sign in ((1,1),(2,-1)):
    c=CPU(banks=(0x7D,0x7D));c.x=4;c.ram[0x334]=128;c.ram[0x424]=facing
    c.ram[0x3C4]=4;c.ram[0x3AC]=0x33
    for t in range(1,11):
        c.call(SYM['Doc_BusterStep'])
        assert c.ram[0x334]*256+c.ram[0x31C]==128*256+sign*t*0x433
print('PASS buster native fractional speed in both directions')
c=CPU(banks=(0x7D,0x7D));c.x=4;c.ram[0x514]=2;c.ram[0x46C]=120;c.ram[0x330]=100
c.call(SYM['Doc_ShotTick'])
assert c.ram[0x334]==100 and c.ram[0x37C]==64
c.ram[0x330]=180
for _ in range(10):c.call(SYM['Doc_ShotTick'])
assert c.ram[0x334]==100 and c.ram[0x37C]==64
for _ in range(8):c.call(SYM['Doc_ShotTick'])
assert c.ram[0x334]==100 and c.ram[0x37C]>64
print('PASS rain warns over a locked target before falling')

for boss,player in ((160,100),(100,160),(100,40),(100,240)):
    c=CPU(banks=(0x7D,0x7D));c.x=23;c.ram[0x347]=boss;c.ram[0x330]=player
    before=abs(boss-player);c.call(SYM['Doc_Spacing']);after=abs(c.ram[0x347]-player)
    assert after==before if 80<=before<144 else after>=before if before<80 else after<before
print('PASS spacing holds a firing band and retreats instead of crowding')
for hp,used,state,damage,want in ((3,0,0,12,2),(10,0,0,12,6),(3,1,0,12,6),(20,1,5,8,0)):   # after armour: half
    c=CPU(banks=(0x46,0x27));c.x=23;c.ram[0x22]=7;c.ram[0x317]=0x71
    c.ram[0x467]=hp;c.ram[0x4AF]=used;c.ram[0x497]=state;c.ram[0x12]=damage
    c.call(SYM['Doc_HealGuard']);assert c.ram[0x12]==want
print('PASS first lethal hit survives for E-tank; later lethal damage is allowed')
got=[]
c=CPU(banks=(0x46,0x27));c.x=23;c.ram[0x22]=7;c.ram[0x317]=0x71;c.ram[0x467]=31;c.ram[0x4AF]=1
for dmg in (1,1,1,1,3,3,255):
    c.ram[0x12]=dmg;c.call(SYM['Doc_HealGuard']);got.append(c.ram[0x12])
assert got==[0,1,0,1,1,2,127],got
print('PASS armour halves every hit, carrying the odd half point (no damage lost)')
c=CPU(banks=(0x7D,0x7D));c.x=23;c.ram[0x4C7]=c.ram[0x38F]=180
c.ram[0x467]=3;c.ram[0xBF]=3;c.ram[0x50F]=1
c.call(SYM['Doc_Tick'])
assert c.ram[0x4AF]==1 and c.ram[0x497]==5
for _ in range(59):c.call(SYM['Doc_Tick'])
assert c.ram[0x467]==31 and c.ram[0xBF]==31 and c.ram[0x497]==3
c.ram[0x467]=3;c.ram[0xBF]=3;c.call(SYM['Doc_Tick'])
assert c.ram[0x497]!=5 and c.ram[0x4AF]==1
print('PASS E-tank refills to full exactly once and leaves second phase latched')

c=CPU(banks=(0x7D,0x7D));c.x=23;c.ram[0xBF]=31;c.ram[0x527]=1;c.ram[0x4DF]=2
fired=[];c.stubs[SYM['Doc_Spawn']]=lambda cpu:fired.append(cpu.ram[0x4DF])
c.call(SYM['Doc_Fire']);assert fired==[2,6]
print('PASS paired weapons continue at full health after E-tank')
c=CPU(banks=(0x7D,0x7D));c.x=23
c.ram[0x317]=0x71;c.ram[0x467]=31;c.ram[0x4AF]=1;c.ram[0x50F]=1
c.ram[0x497]=2;c.ram[0x4DF]=3;c.ram[0x47F]=70;c.ram[0x437]=1
c.ram[0x347]=128;c.ram[0x4C7]=c.ram[0x38F]=180;c.ram[0x330]=0
for _ in range(10):c.call(SYM['Doc_Tick'])
assert c.ram[0x437]==1 and c.ram[0x347]>128
print('PASS committed attacks do not turn to chase the player')

expected=[0x21,0x21,0,0x21,0x1B,0x19,0x1A,0x21,0x17]
for weapon,want in enumerate(expected):
    c=CPU(banks=(0x7D,0x7D));c.x=23;c.ram[0x4DF]=weapon;heard=[]
    c.stubs[SYM['Sound_Play']]=lambda cpu:heard.append(cpu.a)
    c.call(SYM['Doc_ShotSfx']);assert heard==([want] if want else [])
c.ram[0x4DF]=0;c.ram[0x4F7]=1;heard.clear();c.call(SYM['Doc_ShotSfx']);assert heard==[0x3D]
print('PASS native weapon SFX and charged buster cue; silent launches never send music ID zero')
# Both text records and entrance animation/sprite bank select Doc Robot.
def rb(bank,address):return ROM[bank*B+(address&8191)]
assert rb(0x39,0x945E)==0xDD and rb(0x3F,0xE0D7)==0x51
p=rb(0x51,0xBE4B)|rb(0x51,0xBF4B)<<8
assert rb(0x51,p)==5 and rb(0x51,p+1)==8     # six entrance frames of 8, as MM4's $44-$4B
font=lambda t:bytes(0x9A if c==' ' else ord(c)-0x41+0x80 for c in t)
assert bytes(rb(0x39,a) for a in range(0x94C5,0x94CE))==font('DOC ROBOT')
print('PASS Doc Robot entrance type, animation and text wiring')
