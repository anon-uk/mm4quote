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
        assert c.ppu[0x1A00:0x1F00]==ROM[0x51*B:0x51*B+1280]     # Doc Robot $A0-$EF; $F0-$FF: the patterns'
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
import mm3spr, docrobot2chr as D, docrobot_post as POST, docrobot_native as N
# Doc Robot (tools/docrobot2chr.py): body pieces on boss palette 2, skull face on 3; with the
# MM3 ROM present (tools/mm3_rom.sh) every piece of his own animations matches MM3's own
# frame and palette split.
mm3=mm3spr.MM3() if mm3spr.available() else None
face=body=0
for aid,(dur,items) in D.OWN.items():
    want=[]
    if items==['blank']:continue
    for it in items:want+=[0x03] if it=='tank' else D.POSES[it] if isinstance(it,str) else [it]
    p=rd(0xBE00+aid)|rd(0xBF00+aid)<<8
    assert rd(p)+1==len(want) and rd(p+1)==dur,(hex(aid),rd(p),rd(p+1))
    for i,f in enumerate(want):
        sid=rd(p+2+i);sp=rd(0xB800+sid)|rd(0xBA00+sid)<<8
        attrs=[rd(sp+3+j*2) for j in range(rd(sp)+1)]
        assert all(a&3 in (2,3) for a in attrs),(hex(aid),i,attrs)
        if mm3:
            src=[a&3 for t,a,dy,dx in mm3.frame(f)]
            assert [3 if v==1 else 2 for v in src]==[a&3 for a in attrs][:len(src)],(hex(aid),i)
        face+=sum(a&3==3 for a in attrs);body+=sum(a&3==2 for a in attrs)
assert face and body
print('PASS Doc Robot body and face palettes in every own animation'+(' (matches MM3)' if mm3 else ''))
# Native MM4 body animations $00-$6F: count, duration and every reachable frame byte copied
# (frames past the count included: Skull Man's jump uses them), each frame a Doc Robot pose.
m0f=mm4spr.Mapper(0x0E,0x0F)
ptrs=sorted({m0f.b1(0xBE00+a)|m0f.b1(0xBF00+a)<<8 for a in range(0x70)})
for aid in range(0x70):
    if aid==0x4B:continue
    q,hdr,dur,native=mm4spr.anim(m0f,aid)
    nxt=min([x for x in ptrs if x>q],default=q+2+len(native))
    n=max(len(native),min(nxt-q-2,32))
    p=rd(0xBE00+aid)|rd(0xBF00+aid)<<8
    assert rd(p)==hdr&0x7F and rd(p+1)==dur,(hex(aid),rd(p),hdr,rd(p+1),dur)
    raw=m0f.rd(q+2,n)
    assert all((rd(p+2+i)==0)==(raw[i]==0) for i in range(n)),hex(aid)
print('PASS native boss animations keep MM4 counts, durations and reachable frames')
assert ROM[0x3F*B+0xFA:0x3F*B+0x100]==VANILLA[0x3F*B+0xFA:0x3F*B+0x100]
print('PASS fixed code following reclaimed unused sprite entries is intact')

for stage,checkpoint,buttons,want_cp,want_room in ((7,0,0,0,0),(7,0,32,2,8),(7,1,0,1,4),(7,2,0,2,8),(0,0,0,0,0)):
    c=CPU(banks=(0x50,0x27));c.ram[0x22]=stage;c.ram[0x1F]=checkpoint;c.ram[0x16]=buttons
    c.stubs[0xC457]=lambda cpu:None
    c.call(SYM['Plains_Start'])
    assert c.ram[0x1F]==want_cp and c.ram[0x2B]==want_room,(stage,checkpoint,buttons)
print('PASS opening-room default, Select hallway shortcut and existing checkpoints')

# Native patterns: bank DOC_AI holds bank $38's $A800-$BFFF as assembled, except the ten
# spawn immediates of reused types; each remapped type's table entries are its original's.
ai,b38=POST.DOC_AI*B,0x38*B
diff=[a for a in range(0x0800,0x2000) if ROM[ai+a]!=ROM[b38+a]]
assert sorted(0xA000+a-1 for a in diff)==sorted(POST.PATCHES),[hex(0xA000+a) for a in diff]
assert all(ROM[ai+(a&8191)+1]==POST.TYPE_MAP[ROM[b38+(a&8191)+1]] for a in POST.PATCHES)
print('PASS native boss code copied exactly, only the reused projectile types remapped')
def tb(bank,addr):return ROM[bank*B+(addr&8191)]
def vb(bank,addr):return VANILLA[bank*B+(addr&8191)]
def dffa(r,t):a=0xDFFA+t;return r[(0x3E if a<0xE000 else 0x3F)*B+(a&8191)]
for old,new in POST.TYPE_MAP.items():
    assert tb(0x3A,0x85B3+new)==POST.DOC_AI
    assert (tb(0x3A,0x8683+new),tb(0x3A,0x8753+new))==(vb(0x3A,0x8683+old),vb(0x3A,0x8753+old))
    assert tb(0x3A,0x8413+new)==vb(0x3A,0x8413+old)==tb(0x49,0x9E00+new)
    assert tb(0x3A,0x84E3+new)==vb(0x3A,0x84E3+old) and tb(0x20,0xB700+new)==vb(0x20,0xB700+old)
    assert dffa(ROM,new)==0x0F
print('PASS Doc Robot projectile types carry their originals\' vanilla table entries')
assert tb(0x3A,0x85B3+0x71)==POST.DOC_AI and (tb(0x3A,0x8683+0x71)|tb(0x3A,0x8753+0x71)<<8)==SYM['Doc_Init']
for k,(name,hub,entry,_,_) in enumerate(N.PATTERNS):
    assert tb(POST.DOC_AI,SYM['Doc_HubLo']+k)|tb(POST.DOC_AI,SYM['Doc_HubHi']+k)<<8==hub
    assert tb(POST.DOC_AI,SYM['Doc_EntryLo']+k)|tb(POST.DOC_AI,SYM['Doc_EntryHi']+k)<<8==entry[0]
    assert 0xA800<=hub<0xC000 and 0xA800<=entry[0]<0xC000
    assert SYM['Doc_CodeEnd']<=0xA780 and SYM['Doc_HubLo']>=SYM['Doc_CodeEnd']
print('PASS scheduler: Doc Robot runs from the copy bank; hubs and entries inside the native code')
# paired MM3 weapons: type $CF in the copy bank, init MM3_Init, contact 4, sprite bank $51; each
# pattern's kind matches docrobot_mm3weapons.py and its jump tables resolve inside the bank
import json
W=json.load(open('hack/gen/docrobot_mm3_weapons.json'))
assert tb(0x3A,0x85B3+0xCF)==POST.DOC_AI and (tb(0x3A,0x8683+0xCF)|tb(0x3A,0x8753+0xCF)<<8)==SYM['MM3_Init']
assert tb(0x3A,0x8413+0xCF)==4==tb(0x49,0x9E00+0xCF) and dffa(ROM,0xCF)==0x51
for k,(name,*_) in enumerate(N.PATTERNS):
    w=[w for w in W if w['pattern']==name][0]
    assert tb(POST.DOC_AI,SYM['Doc_PartKind']+k)==w['kind'],name
for lo,hi in (('MM3_SetLo','MM3_SetHi'),('MM3_TickLo','MM3_TickHi')):     # the MM3 half: bank $50 $9200+
    for k in range(8):
        a=tb(0x50,SYM[lo]+k)|tb(0x50,SYM[hi]+k)<<8
        assert 0x9200<=a<SYM['M3_End'],(lo,k,hex(a))
assert [tb(0x50,0x9200+3*k) for k in range(4)]==[0x4C]*4 and SYM['M3_End']<=0xA000
assert [tb(0x50,0x9201+3*k)|tb(0x50,0x9202+3*k)<<8 for k in range(4)]==[SYM[n] for n in ('M3_FireOne','M3_Tick','M3M_Frame','M3M_Start')]
# move-turn scripts: each starts inside M3_Script and ends with op 0 after whole ops
lens={0:1,1:2,2:4,3:5,4:1}
for k in range(8):
    p=SYM['M3_Script']+tb(0x50,SYM['M3_ScriptAt']+k); ops=[]
    while True:
        op=tb(0x50,p); assert op in lens,(k,op); ops.append(op)
        if op==0: break
        p+=lens[op]
    assert p<SYM['M3_End'] and len(ops)>2,(k,ops)
assert 0xCF in [tb(POST.DOC_AI,SYM['Doc_ProjTypes']+i) for i in range(SYM['Doc_ProjTypesEnd']-SYM['Doc_ProjTypes'])]
print('PASS paired MM3 weapons and move turns: type $CF tables, pattern kinds, bank $50 jump tables and scripts')

for hp,used,state,damage,want in ((3,0,2,12,2),(10,0,2,12,6),(3,1,2,12,6),(20,1,3,8,0)):   # after armour: half
    c=CPU(banks=(0x46,0x27));c.x=23;c.ram[0x22]=7;c.ram[0x317]=0x71
    c.ram[0x467]=hp;c.sram[0xBD]=used;c.sram[0xB4]=state;c.ram[0x12]=damage
    c.call(SYM['Doc_HealGuard']);assert c.ram[0x12]==want,(hp,used,state,damage,c.ram[0x12])
print('PASS first lethal hit survives for E-tank; immune while drinking; later lethal damage is allowed')
got=[]
c=CPU(banks=(0x46,0x27));c.x=23;c.ram[0x22]=7;c.ram[0x317]=0x71;c.ram[0x467]=31;c.sram[0xBD]=1;c.sram[0xB4]=2
for dmg in (1,1,1,1,3,3,255):
    c.ram[0x12]=dmg;c.call(SYM['Doc_HealGuard']);got.append(c.ram[0x12])
assert got==[0,1,0,1,1,2,127],got
print('PASS armour halves every hit, carrying the odd half point (no damage lost)')
# Both text records and entrance animation/sprite bank select Doc Robot.
def rb(bank,address):return ROM[bank*B+(address&8191)]
assert rb(0x39,0x945E)==0xDD and rb(0x3F,0xE0D7)==0x51
p=rb(0x51,0xBE4B)|rb(0x51,0xBF4B)<<8
assert rb(0x51,p)==5 and rb(0x51,p+1)==8     # six entrance frames of 8, as MM4's $44-$4B
font=lambda t:bytes(0x9A if c==' ' else ord(c)-0x41+0x80 for c in t)
assert bytes(rb(0x39,a) for a in range(0x94C5,0x94CE))==font('DOC ROBOT')
print('PASS Doc Robot entrance type, animation and text wiring')
