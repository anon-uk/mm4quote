"""Controller-only Cossack 2 route to the ceiling corridor exit, verified in Mesen.
Fixture: stage 9 and all eight bosses cleared, set before stage initialization.
No post-initialization position, HP, fuel, enemy or progress writes.
This does not verify the full stage or its later Balrog section.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

# Equip Blade through the menu, then use the previously verified opening ascent.
ROUTE = [(6,['start']),(80,[])]
ROUTE += [(n,p) for _ in range(5) for n,p in [(6,['right']),(12,[])]]
ROUTE += [(6,['start']),(120,[])]
ROUTE += [(14,['a']),(1,[]),(13,['a','up']),(1,[]),
          (18,['a','left']),(18,['left']),(6,['left']),
          (10,['a']),(1,[]),(45,['a','up']),(220,['up'])]
# Clear the two upper-room enemies with upward/horizontal Blade throws.
ROUTE += [(2,['b','up']),(10,[]),(8,['a']),(2,['a','b']),
          (18,['a']),(40,[]),(4,[]),(70,['a','up']),
          (220,['up']),(60,['up'])]
# Cross the ceiling corridor above the spike pit toward the horizontal section.
ROUTE += [(20,['a']),(3,[]),(60,['a','right']),(45,['right'])]

r = Run().start_stage('bright', stage=9)
# Insert before the wait for teleport/landing, alongside the existing stage fixture.
r.steps.insert(-2, '{"write",169,255}')
r.wait(2)
for i,(n,pad) in enumerate(ROUTE):
    r.hold(n,*pad)
    if i in (24,34):
        r.snap(f'route-{i}')
r.read('end',0x330,0x348,0x378,0xB0,0x6073,0x6076,0xA0,0xA9)
r.snap('ceiling-corridor-exit')
res = r.go()
checks = [
    ('script completed',res.code==0 and not res.timeout),
    ('reached the ceiling corridor right-hand exit',len(v:=res.reads.get('end',[]))==8 and (v[0]|v[1]<<8)>=750),
    ('kept full base health, reserve and three stars',len(v)==8 and v[3:6]==[0x9C,16,3]),
    ('used Blade with the earned boss rewards',len(v)==8 and v[6:]==[10,255]),
]
for name,ok in checks:print(('PASS ' if ok else 'FAIL ')+name,flush=True)
print('Endpoint:',v,flush=True)
res.save_grid('build/shots/cossack2_upper_route.png',cols=2)
passed=all(ok for _,ok in checks)
print('all passed' if passed else 'FAILED',flush=True)
sys.exit(not passed)
