"""Medley loader, room seams and native Mega Man palette regression checks.

Runs assembled code with the project's CPU interpreter. Runtime playability is
checked separately in Mesen; this does not substitute for a continuous route.
"""
import os
import re
import sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM, VANILLA
from megaman_stage import SOURCES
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
    c.call(SYM['Mega_LoadFar'],limit=300000)
    assert c.banks==[0x50,0x30],(scene,c.banks)
    assert [c.ram[0xF5],c.ram[0xF6]]==[0x50,0x30]
    assert c.x==scene+11,('caller object index',scene,c.x)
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
    c.call(SYM['Mega_RenderBank'])
    room=screen//2 if screen<16 else screen-8
    assert c.banks==[0x38,0x73+room],(screen,c.banks)
    assert c.y==screen and c.ram[0xF4]==0x73+room
print('PASS all eighteen render screens map independently of the previous room')
for stage,bank,want in ((0,0x20,0x20),(1,0x21,0x21),(2,0x22,0x64)):
    c=CPU(banks=(0x38,bank));c.ram[0xF5]=0x38;c.ram[0xF6]=bank
    c.ram[0x22]=stage;c.y=3
    c.call(SYM['Mega_RenderBank'])
    assert c.banks==[0x38,want] and c.y==3
print('PASS original stage banking and Plains room mapping remain intact')

for scene in range(8):
    d=ROM[(0x73+scene)*B:(0x74+scene)*B]
    landings=[208,128,208,208,208,208,128,208,192]
    for screen,cols in ((scene*2,range(4)),(scene*2+1,range(12,16))):
        sid=d[0x1500+screen]
        for y in range(15):
            for x in cols:
                block=d[0x900+sid*64+(y//2)*8+x//2]
                tile=d[0x500+block*4+(y%2)*2+x%2]
                floor=landings[scene]
                if screen%2:
                    target=landings[scene+1]
                    floor=target+(15-x)*16 if target<160 else target
                assert d[0x400+tile]&0xFC==(16 if y*16>=floor else 0),(scene,x,y,floor)
print('PASS every room pan has aligned 64-pixel landings and stairs to high platforms')

source=mm4spr.Mapper(0x0C,0x0D)
def rd(a):return ROM[0x51*B+(a&8191)]
skin=body=0
for aid,native in {1:0,2:4,3:7,4:2,5:0x10,6:8,7:0x18,8:0x1A,9:0x1B}.items():
    _,hdr,_,frames=mm4spr.anim(source,native)
    p=rd(0xBE00+aid)|rd(0xBF00+aid)<<8
    for i,f in enumerate(frames):
        original=mm4spr.sprite(source,f,bool(hdr&128))[2]
        sid=rd(p+2+i);sp=rd(0xB800+sid)|rd(0xBA00+sid)<<8
        for j,(_,attr) in enumerate(original):
            converted=rd(sp+3+j*2)
            assert converted&3==2|(attr&1),(aid,f,j,attr,converted)
            skin+=bool(attr&1);body+=not bool(attr&1)
assert skin and body
print('PASS native skin and armour palettes preserved in every boss animation')
assert ROM[0x3F*B+0xFA:0x3F*B+0x100]==VANILLA[0x3F*B+0xFA:0x3F*B+0x100]
print('PASS fixed code following reclaimed unused sprite entries is intact')
