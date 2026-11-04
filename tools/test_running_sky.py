"""Check the NSF-derived opening motif in the assembled MM4 driver.

Source settled opening pitches: pulse1 B3 (59), pulse2 D4 (62), bass A1 (33).
Ignore driver initialization and check audible notes once the envelope opens.
"""
import json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from apu_render import run_driver,channel_states,CPU_HZ
states=channel_states(run_driver(6,480,'build/mm4quote.nes'))
report={}
for name,ch in [('lead',0),('countermelody',1),('bass',2)]:
    notes=[];previous=None
    for frame,s in enumerate(states):
        if ch<2:
            base=ch*4;period=s[base+2]|(s[base+3]&7)<<8
            volume=s[base]&15;frequency=CPU_HZ/(16*(period+1))
        else:
            period=s[10]|(s[11]&7)<<8
            volume=s[8]&127;frequency=CPU_HZ/(32*(period+1))
        pitch=round(69+12*math.log2(frequency/440)) if volume and period>=8 else 0
        key=(pitch,volume)
        if key!=previous:notes.append([frame,pitch,volume]);previous=key
    report[name]=notes
for name,expected in [('lead',59),('countermelody',62),('bass',33)]:
    first=next(p for f,p,v in report[name] if 20<=p<=100 and v>=4)
    assert first==expected,(name,first)
lead_levels={v for f,p,v in report['lead']}
assert any(1<=v<=4 for v in lead_levels) and max(lead_levels)>=10
assert any(a[1]==b[1] and a[2]!=b[2] for a,b in zip(report['lead'],report['lead'][1:]))
Path('build/running-sky/driver-check.json').write_text(json.dumps(report,indent=2))
print('PASS executed driver preserves NSF opening lead, countermelody, bass and echo dynamics')

noise=[s[12]&15 for s in states]
assert sum(noise)/len(noise)<3
assert noise.count(0)>len(noise)*0.4
print('PASS noise percussion has explicit silent gaps and restrained level')
