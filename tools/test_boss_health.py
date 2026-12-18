"""31-HP boss entry and bar contracts on assembled code, including repeat entry."""
import os,re,sys
sys.path.insert(0,os.path.dirname(__file__))
from cpu6502 import CPU,ROM
sym={m[2]:int(m[1],16) for m in re.finditer(r'base \$([0-9a-f]+); ([\w.]+):',open('build/mm4quote.sym').read())}
fails=0

def check(name,ok,detail=''):
 global fails
 print(('PASS ' if ok else 'FAIL ')+name+(f' ({detail})' if detail else ''))
 fails+=not ok

for slot in (15,22,23):
 c=CPU(banks=(0x3C,0x35));c.x=slot
 c.ram[0xF5],c.ram[0xF6]=0x3C,0x35
 c.ram[0x450+slot]=28
 c.call(0xFDC5)
 check(f'common boss entry slot {slot}: real HP 31 and native intro state',
       c.ram[0x450+slot]==31 and c.ram[0x146]==slot and c.ram[0x30]==9)
 check(f'common entry slot {slot}: X and bank mappings preserved',c.x==slot and c.banks==[0x3C,0x35])
 c.ram[0x450+slot]=7
 c.call(0xFDB7)
 check(f'already-entered boss slot {slot} is not healed by repeat calls',c.ram[0x450+slot]==7)

for bank,addr in ((0x35,0xA0C3),(0x35,0xA50A),(0x35,0xA86A),(0x35,0xAAE7),
                  (0x35,0xACF2),(0x35,0xB516),(0x38,0xB86E),
                  (0x3D,0xB206),(0x3D,0xB6F0),(0x3D,0xBAED)):
 o=bank*8192+(addr&8191)
 check(f'full-bar exit ${bank:02X}:${addr:04X} compares 31',ROM[o:o+2]==bytes((0xC9,31)))
for addr in (0xA892,0xAC41,0xB2D7):
 o=0x35*8192+(addr&8191)
 check(f'native phase/refight reset ${addr:04X} loads 31',ROM[o:o+2]==bytes((0xA9,31)))
o=0x27*8192+(sym['Core_Scale31']&8191);scale=list(ROM[o:o+32])
check('bar spans all five-bit values without wrapping or hiding live HP',
      scale[0]==0 and all(1<=v<=28 for v in scale[1:]) and scale==sorted(scale))
check('half health has half a bar, and only 31 has a full bar',scale[15]<=14<=scale[16] and scale[31]==28 and scale[30]<28,scale)
check('Misery native intro padding survives adding later banks',ROM[0x57*8192+0x1F0D:0x58*8192]==b'\xff'*243)
print('all passed' if not fails else f'{fails} FAILED')
sys.exit(bool(fails))
