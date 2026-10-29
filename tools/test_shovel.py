"""CPU checks of the initial Shovel Knight AI integration, with native stand-in art."""
import os,re,sys
sys.path.insert(0,os.path.dirname(__file__))
from cpu6502 import CPU
rom=open('build/mm4quote.nes','rb').read()[16:]
sym={m[2]:int(m[1],16) for m in re.finditer(r'base \$([0-9a-f]+); ([\w.]+):',open('build/mm4quote.sym').read())}
fails=0

def check(name,ok):
 global fails
 print(('PASS ' if ok else 'FAIL ')+name);fails+=not ok

def setup(hp=28):
 c=CPU(banks=(0x3A,0x4D),rom=rom);k=23;c.x=k
 for a,v in {0x300:0x7E,0x330:216,0x348:22,0x378:176,0x450:hp,0x528:0x90}.items():c.ram[a+k]=v
 c.ram[0x330]=64;c.ram[0x348]=22;c.ram[0xbf]=28
 c.call(sym['Shovel_Init']);return c

def tick(c,n=1):
 for _ in range(n):c.x=23;c.call(sym['Shovel_Tick'])

check('object $7E dispatches to the expansion AI bank',rom[0x3A*8192+0x631]==0x4D)
check('initial dispatch pointer resolves to Shovel_Init',rom[0x3A*8192+0x701]|rom[0x3A*8192+0x7D1]<<8==sym['Shovel_Init'])
check('every transition-table target is valid bank-$4D code',all(0xA000 <= (rom[0x4D*8192+(sym['Shovel_NextLo']&8191)+i]|rom[0x4D*8192+(sym['Shovel_NextHi']&8191)+i]<<8)<sym['Shovel_CodeEnd'] for i in range(11)))
c=setup();check('init keeps native object HP and arena page',c.ram[0x467]==28 and c.ram[0x35F]==22)
tick(c,60);check('walk ends in a 24-frame swing tell',c.ram[0x497]==1 and c.ram[0x47F]==24)
tick(c,24);check('swing lasts twelve frames',c.ram[0x497]==2 and c.ram[0x47F]==12)
tick(c,12);check('swing recovery lasts thirty frames',c.ram[0x497]==3 and c.ram[0x47F]==30)
tick(c,30);check('drop has a 24-frame tell',c.ram[0x497]==4 and c.ram[0x47F]==24)
tick(c,24);check('drop launch locks Quote X',c.ram[0x497]==5 and c.ram[0x4AF]==64)
c.ram[0x330]=210
rows=[]
for _ in range(140):
 tick(c);rows.append((c.ram[0x497],c.ram[0x38F],c.ram[0x347],c.ram[0x4AF]))
 if c.ram[0x497]!=5:break
check('jump rises and lands at the saved arena floor',min(r[1] for r in rows)<140 and rows[-1][1]==176 and rows[-1][0]==6)
check('target stays locked when Quote moves',all(r[3]==64 for r in rows))
tick(c,36);check('landing leads to a 24-frame dash tell',c.ram[0x497]==7 and c.ram[0x47F]==24)
tick(c,24);check('dash lasts 52 frames',c.ram[0x497]==8 and c.ram[0x47F]==52)
tick(c,52);check('dash respects arena limits and enters recovery',24<=c.ram[0x347]<=232 and c.ram[0x497]==9)
tick(c,36);check('cycle restarts after dash recovery',c.ram[0x497]==0)
c=setup(13);tick(c,60+24+12+30+24)
for _ in range(140):
 tick(c)
 if c.ram[0x497]!=5:break
check('below half HP the first landing has a bounce tell',c.ram[0x497]==10 and c.ram[0x47F]==12)
tick(c,12)
for _ in range(140):
 tick(c)
 if c.ram[0x497]!=5:break
check('the second landing recovers rather than bouncing forever',c.ram[0x497]==6 and c.ram[0x4DF]==0)
c=setup();c.ram[0xbf]=0;tick(c,60)
check('intro waits for native HP bar fill',c.ram[0x47F]==60)
c.ram[0xbf]=28;tick(c);c.ram[0xbf]=12;tick(c)
check('HP damage after intro does not freeze AI',c.ram[0x47F]==58)
for x,player,want in ((230,250,232),(26,0,24)):
 c=setup();c.ram[0x347]=x;c.ram[0x330]=player;c.x=23;c.call(sym['Shovel_Face']);tick(c,60)
 check(f'arena edge {want} clamps without wrapping pages',c.ram[0x347]==want and c.ram[0x35F]==22)
c=setup(14);tick(c,60+24+12+30)
check('exactly half HP still requests only one drop',c.ram[0x4DF]==0)
c=setup();c.sram[:]=bytes((i*7)&255 for i in range(8192));before=bytes(c.sram);tick(c,1000)
check('a complete AI run never writes battery RAM/song data',bytes(c.sram)==before)
print('all passed' if not fails else f'{fails} FAILED');sys.exit(bool(fails))
