"""On to Grasstown on the built ROM: storage, tempo, and every note of CSE2's Weed.org heard (song_checks.py)."""
import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from pathlib import Path
import on_to_grasstown as G
from apu_render import run_driver
import song_checks

fails=0
def check(name,ok,detail=''):
 global fails
 print(('PASS ' if ok else 'FAIL ')+name+(f' ({detail})' if detail else ''),flush=True)
 fails+=not ok

org,blob,starts=G.build();rom=Path('build/mm4quote.nes').read_bytes()[16:]
check('song data matches generated source in its own bank',rom[G.BANK*8192:G.BANK*8192+len(blob)]==blob)
row=G.BASS_AT;b=bytes(G.dmc_bass.stream(G.bass(org),org['loop'][1]*G.STEP,org['loop'][0]*G.STEP,row[1]))
check('bass stream is in its bank',rom[row[0]*8192+(row[1]&8191):][:len(b)]==b)
check('four channels remain entirely inside the reserved virtual window',len(blob)<=4096 and all(0xF000<=p<0x10000 for p in starts))
check('Toad stage header selects the four Grasstown channels',rom[0x1E*8192+(G.HEADER&8191):0x1E*8192+(G.HEADER&8191)+9]==bytes([0]+[v for p in starts for v in (p>>8,p&255)]))
check('original introduction and loop boundaries preserved',org['loop']==(256,1024))
tempo=G.tempo(org);fstep=G.STEP*256/tempo
check('tempo differs from the original by less than one percent',abs(fstep-org['wait']*60/1000)<0.01*org['wait']*60/1000,(fstep,org['wait']*60/1000))
SECTIONS=(('intro',0,256),('theme',256,384),('theme2',384,512),('answer',512,640),('answer2',640,768),('pads',768,896),('end',896,1024))
song_checks.run(check,G,'build/mm4quote.nes',1,fstep,SECTIONS,{None:.9})
if '--baseline' in sys.argv:
 old=sys.argv[sys.argv.index('--baseline')+1]
 a=run_driver(3,180,old);b=run_driver(3,180,'build/mm4quote.nes')
 check('Strike the Earth driver output stays identical',[[x[1:] for x in f] for f in a]==[[x[1:] for x in f] for f in b])
print('all passed' if not fails else f'{fails} FAILED',flush=True)
sys.exit(bool(fails))
