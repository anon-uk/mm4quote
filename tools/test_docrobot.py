"""Doc Robot's stages (MM3's four Doc Robot stages chained, tools/doc_mm3_stages.py): graphics,
shutters, checkpoints, the chain, and Doc Robot regression checks.

Runs assembled code with the project's CPU interpreter. Runtime playability is
checked separately in Mesen; this does not substitute for a continuous route.
"""
import os
import re
import sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU, ROM, VANILLA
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

import json
import mm3stage
STAGES=json.load(open('hack/gen/docrobot_stages.json'))
CHAIN=[(n,STAGES[n]) for n in ('needle','shadow')]      # 4 is the data centre now, 5 has no stage
assert [v['slot'] for _,v in CHAIN]==[0,7]
# graphics: each chain stage's set loads its MM3 BG CHR (256 tiles), the same as MM3's own two
# 2 KB BG banks when the MM3 ROM is present (tools/mm3_rom.sh)
for name,v in CHAIN:
    cb,off=v['chr']
    for e in v['gfx_entries']:
        a=0x28*B+(int(e,16)&8191)
        assert ROM[a]==cb and ROM[a+2]==0x80+(off>>8) and ROM[a+3]==0 and ROM[a+1] in (8,16),(name,e,ROM[a:a+4].hex())
    if mm3stage.available():
        st=mm3stage.Stage(mm3stage.DOC_STAGES[name])
        assert ROM[cb*B+off:cb*B+off+0x1000]==st.chr[st.c0*0x400:st.c0*0x400+0x800]+st.chr[st.c1*0x400:st.c1*0x400+0x800],name
    assert ROM[0x3E*B+0x085B+v['slot']]==0x06,(name,'Running Sky')
    print('PASS',name,'(stage',v['slot'],'): MM3 BG CHR loaded by',len(v['gfx_entries']),'graphics entries'+(', identical to MM3' if mm3stage.available() else '')+'; Running Sky')
rec=ROM[0x29*B+0x1B67:0x29*B+0x1B67+17]
assert list(rec[:8])==[15,15,0x27,0x15,15,15,0x30,0x37] and list(rec[12:])==[0x51,80,0x80,0x1A,0xFF],rec.hex()
print("PASS Doc Shadow's arena (room set $28) loads Doc Robot's palettes and 80 tiles")

def cell(bank,screen,x,y):
    d=ROM[bank*B:(bank+1)*B]
    sid=d[0x1500+screen]
    block=d[0x900+sid*64+(y//2)*8+x//2]
    m=d[0x500+block*4+(y%2)*2+x%2]
    return m,d[0x400+m]&0xF0
for name,v in CHAIN:
    for door in v['doors']:
        o,i,rows=door['out'],door['inn'],door['rows']
        assert len(rows)==4 and rows==list(range(rows[0],rows[0]+4))
        for y in rows:
            assert cell(v['bank'],o,15,y)==(0xFF,0x50),(name,door,y)
            assert cell(v['bank'],i,0,y)[1]==0x10,(name,door,'frame',y)
            for x in (1,2,3): assert cell(v['bank'],i,x,y)[1] in (0,0x20,0x40,0x60),(name,door,'landing',x,y)
    print('PASS',name,len(v['doors']),"shutters: MM4 doors ($FF/$50, 4 cells) in MM3's shutter places, a solid frame and an open landing beyond")
    for k in (0,1):
        scr,room=v['checkpoints'][k]
        row=ROM[0x3E*B+0x08A7+v['slot']*8+4+k*4:][:2]
        assert list(row)==[scr,room],(name,k,row.hex())
print("PASS checkpoint rows: MM3's own two checkpoints per stage")

# one stage (user, 2026-12-17): choosing Doc Robot starts Doc Shadow's stage itself; checkpoints, the Select test shortcut
# and the chain's own arrival at stage 7 are kept; the checkpoint's room comes from the table
cp=lambda n,k: STAGES[n]['checkpoints'][k][1]
for stage,checkpoint,buttons,chain,want in ((7,0,0,0,(7,0,0)),(7,0,32,0,(7,2,cp('shadow',1))),(7,1,0,0,(7,1,cp('shadow',0))),
        (7,0,0,1,(7,0,0)),(0,1,0,0,(0,1,cp('needle',0)))):
    c=CPU(banks=(0x50,0x27));c.ram[0x22]=stage;c.ram[0x1F]=checkpoint;c.ram[0x16]=buttons;c.sram[0xDB]=chain
    c.ram[0x2B]=0x99
    c.stubs[0xC457]=lambda cpu:None
    c.call(SYM['Plains_Start'])
    assert (c.ram[0x22],c.ram[0x1F],c.ram[0x2B])==want,(stage,checkpoint,buttons,chain,(c.ram[0x22],c.ram[0x1F],c.ram[0x2B]))
c=CPU(banks=(0x50,0x21));c.ram[0x22]=1;c.ram[0x1F]=1;c.ram[0x2B]=0x99;c.stubs[0xC457]=lambda cpu:None
c.call(SYM['Plains_Start']);assert c.ram[0x2B]==0x99
print('PASS Doc Robot starts at Doc Shadow (one stage); checkpoints, Select shortcut, chain arrival; native stages untouched')
for (name,v),nxt in zip(CHAIN,(7,None)):
    for room,fc,state,fire in ((v['arena'],0,0,True),(v['arena'],1,0,False),(v['arena'],0,3,False),(v['arena']-1,0,0,False)):
        c=CPU(banks=(0x50,v['bank']));c.ram[0x22]=v['slot'];c.ram[0x2B]=0x20|room;c.ram[0xFC]=fc;c.ram[0x30]=state;c.sram[0xDB]=0
        c.call(SYM['DocChain_Tick'])
        if fire and nxt is not None:
            assert (c.ram[0x22],c.ram[0x30],c.ram[0x1F],c.ram[0x133],c.ram[0x134],c.sram[0xDB])==(nxt,0x11,0,1,0,int(nxt==7)),(name,room)
        else:
            assert c.ram[0x22]==v['slot'] and c.ram[0x30]==state,(name,room,fc,state)
print("PASS the chain: a stage's arena, the door's pan over, Quote standing -> the next stage (MM4's restart);"
      " Doc Shadow's arena stays (Doc Robot's fight)")
c=CPU(banks=(0x39,0x27));c.sram[0xDB]=1;c.ram[0xA9]=0
c.stubs[0x8495]=lambda cpu:None
c.call(SYM['Shovel_SelectPre']);assert c.sram[0xDB]==0 and c.ram[0xA9]&0x21==0x21 and c.ram[0xA9]&0x50==0      # Bright and Dust are cut; Ring's slot is the data centre
print('PASS the stage select starts the chain over')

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
code=bytearray(VANILLA[0x3F*B+0xFA:0x3F*B+0x100]);code[3]=0xFF                      # hack/datacenter.asm: stage 4 is an ordinary one
assert ROM[0x3F*B+0xFA:0x3F*B+0x100]==bytes(code)
print('PASS fixed code following reclaimed unused sprite entries is intact')



# Native patterns: bank DOC_AI holds bank $38's $A800-$BFFF as assembled, with remapped
# spawns, corrected landing probes and Skull muzzle offsets; each remapped type's table entries are its original's.
ai,b38=POST.DOC_AI*B,0x38*B
diff=[a for a in range(0x0800,0x2000) if ROM[ai+a]!=ROM[b38+a]]
offsets = {0xA9AC: 0x3D}
for addr in (0xAAEB, 0xAB3D, 0xADA6, 0xB137, 0xB18B, 0xB266, 0xB3FB, 0xB5BE, 0xB7BA):
    offsets[addr+1] = 8
assert all(ROM[ai+(a&8191)] == v for a,v in offsets.items())
assert {0xA000+a for a in diff} == {a+1 for a in POST.PATCHES} | set(offsets)
assert all(ROM[ai+(a&8191)+1]==POST.TYPE_MAP[ROM[b38+(a&8191)+1]] for a in POST.PATCHES)
print('PASS native boss code copied exactly, projectile, landing and muzzle patches verified')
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

# Rain Flush uses the same native routine in both rooms. The hit that
# spends half an armour point must still interrupt before damage.
for room in (15, 22):
    for timer, cancel in ((0, True), (0x78, True), (0x77, False)):
        c = CPU(banks=(0x46, 0x27))
        c.x = 23
        c.sram[0xB4:0xB9] = bytes([2, 0, 1, 0xDA, 0xB7])
        c.sram[0xDE] = 1
        for a, value in [(0x22, 7), (0x317, 0x71), (0xF9, room), (0x467, 31),
                         (0x12, 1), (0x497, timer), (0x145, 23), (0x13A, timer)]:
            c.ram[a] = value
        c.call(SYM['Doc_HealGuard'])
        assert c.sram[0xB7] == (0x47 if cancel else 0xDA)
        assert c.ram[0x13A] == c.ram[0x497] == (0 if cancel else timer)
print("PASS midpoint and final Rain Flush interrupt timing")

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
