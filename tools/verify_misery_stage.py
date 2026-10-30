"""Mesen checks for Misery's Grasstown stage art and unchanged native route data.

Checkpoints use the existing stage-initialization fixture (0/1/2). Opening motion
uses controller input only. Boss access uses goto_boss's documented checkpoint/HP
fixture. These checks do not prove a continuous full-stage playthrough.
Optional --baseline ROM compares ground motion per game update with a prior hack.
Video frames can repeat under load, so update counters, not video indices, align it.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
from mesen import Run
import misery_stage as stage

fails = 0

def check(name, ok, detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + (f' ({detail})' if detail else ''), flush=True)
    fails += not ok

rom = Path('build/mm4quote.nes').read_bytes()[16:]
van = stage.vanilla()
a,b=rom[0x21*8192:0x22*8192],van[0x21*8192:0x22*8192]
check('all 256 metatile collision/control bits match native Toad stage',
      all((a[0x400+m]&0xFC)==(b[0x400+m]&0xFC) for m in range(256)))
check('native blocks, all screens, room links, enemies, doors and room setup unchanged', a[0x500:0x1590]==b[0x500:0x1590])
check('native palette-animation descriptors retained for water/current palette',
      all(a[0x1590+rec*20+18]==b[0x1590+rec*20+18] for rec in range(3)))
check('checkpoint table remains native for stage 1',
      rom[0x3E*8192+0x8A7+8:0x3E*8192+0x8A7+16] == van[0x3E*8192+0x8A7+8:0x3E*8192+0x8A7+16])
expected_chr=rom[stage.BANK*8192:stage.BANK*8192+4096]
check('stage 1 has its own 4 KB CHR load',rom[0x28*8192+0x1909:0x28*8192+0x190D]==bytes((stage.BANK,0x10,0x80,0)))
# Preserve every native pixel and palette selector for hazardous/special metatiles.
_,_,_,keep=stage.build()
check('native hazard/door graphics remain exact after CHR relocation',
      all(a[q*256+m]==b[q*256+m] and expected_chr[b[q*256+m]*16:b[q*256+m]*16+16] ==
          van[0x10*8192+0x1000+b[q*256+m]*16:0x10*8192+0x1000+b[q*256+m]*16+16]
          for m in keep for q in range(4)))

for checkpoint in (0,1,2):
    r=Run().start_stage('toad',checkpoint=checkpoint).wait(20)
    r.read('start',0x22,0x2B,0x30,0xB0,0x330,0x348,0x378).chr('bg',0,0xFFF)
    r.read('music',0xD9,*range(0x754,0x758))
    r.read('palette',*range(0x600,0x610)).snap(f'checkpoint{checkpoint}')
    r.hold(40,'right').hold(20,'right','a').read('end',0x30,0x330,0x348).snap('moving')
    res=r.go()
    check(f'checkpoint {checkpoint}: Mesen script completes',res.code==0 and not res.timeout,res.timeout)
    start=res.reads.get('start',[])
    check(f'checkpoint {checkpoint}: Quote lands alive in stage 1',len(start)==7 and start[0]==1 and start[2]==0 and start[3]&31==28,start)
    live=res.chr.get('bg',b'')
    overlay=van[0x15*8192+0x1000:0x15*8192+0x1500]
    expected = expected_chr[:0x800]+overlay+expected_chr[0xD00:] if checkpoint==1 else expected_chr
    check(f'checkpoint {checkpoint}: terrain CHR and native overlay load exactly',live==expected)
    pal=res.reads.get('palette',[])
    check(f'checkpoint {checkpoint}: new terrain colours survive native room setup',
          len(pal)==16 and all(tuple(pal[k*4:k*4+4])==v for k,v in stage.PALS.items()),pal)
    end=res.reads.get('end',[])
    check(f'checkpoint {checkpoint}: controller input advances Quote',len(end)==3 and (end[2]*256+end[1]) > (start[5]*256+start[4]),end)
    song=res.reads.get('music',[])
    check(f'checkpoint {checkpoint}: On to Grasstown is playing',len(song)==5 and song[0]==1 and all(0xF0<=p<=0xFF for p in song[1:]),song)
    res.save_grid(f'build/shots/misery-stage-checkpoint{checkpoint}.png',cols=2)

r=Run().goto_boss('toad').until(0x317,0x8D,limit=1200,what='Misery spawns').wait(20).read('boss',0x2B,0x317,0xBF).chr('bg',0,0xFFF).read('music',0xD9,*range(0x754,0x758)).snap('Misery arena')
res=r.go()
check('native boss corridor reaches living Misery',res.code==0 and not res.timeout and res.reads.get('boss',[0,0,0])[1]==0x8D and res.reads.get('boss',[0,0,0])[2]&31==31,res.reads.get('boss'))
check('arena retains Grasstown background CHR without overwriting Misery sprites',res.chr.get('bg')==expected_chr)
song=res.reads.get('music',[])
check('Misery arena switches to the boss theme in RAM',len(song)==5 and song[0]==0x11 and all(0x61<=p<=0x75 for p in song[1:]),song)
res.save_grid('build/shots/misery-stage-arena.png',cols=1)

if '--baseline' in sys.argv:
    baseline=sys.argv[sys.argv.index('--baseline')+1]
    positions=[]
    for path in (baseline,'build/mm4quote.nes'):
        r=Run(path).start_stage('toad').wait(10).read('clock',0x5DF)
        for f in range(100):
            r.hold(1,'right').read(f'm{f}',0x5DF,0x330,0x348,0x378,0x30)
        res=r.go()
        check(f'opening replay completes: {path}',res.code==0 and not res.timeout)
        ticks={}
        for f in range(100):
            row=res.reads.get(f'm{f}',[])
            if len(row)==5:
                tick=(row[0]-res.reads['clock'][0])&255
                ticks.setdefault(tick,row[1:])
        positions.append(ticks)
    comparisons=[(positions[0].get(k),positions[1].get(k)) for k in range(1,61)]
    mismatches=[(k+1,a,b) for k,(a,b) in enumerate(comparisons) if a is None or a!=b]
    check('60 opening game updates match prior ground motion/state exactly',not mismatches,mismatches[:3])

print('all passed' if not fails else f'{fails} FAILED',flush=True)
sys.exit(bool(fails))
