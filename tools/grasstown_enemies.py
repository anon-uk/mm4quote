"""Grasstown enemy art/spawns from CSE2 NpcWeed and NpcAct020/100.

Types $7A/$7B replace cut Dust projectiles; map IDs $89/$8D/$8F were empty.
Critters and frogs share $7A with their spawn animation selecting the species.
Tiles $A0-$FE are stage-only; $FF is rain. Arena reloads Misery's own tiles.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
from PIL import Image
import numpy as np
from misery2chr import chr_tile
from plains2chr import NES

IDS = {'critter':0x89,'bat':0x8D,'frog':0x8F,'mannan':0x8A,'jelly':0x8B,'hanging':0x8C,'kulala':0x8E}
REGULAR_ROOMS={0,1,2,10}
KULALA_ROOM=3
def screen_room(sc):
    # Main-route native room mapping. Side rooms4/5 share layouts/links, so
    # summing low-nibble room lengths incorrectly shifts all later rooms.
    if not 0<=sc<=28:raise ValueError(sc)
    if sc<8:return 0
    if sc==8:return 1
    if sc<15:return 2
    if sc<22:return sc-12
    if sc<26:return 10
    return 11 if sc<28 else 12

PALS = {2: (0x0F,0x11,0x30), 3: (0x0F,0x1B,0x30)}

def placements():
    from grasstown_reskin import vanilla, bank, vanilla_grid
    b=bank(vanilla(),0x21); out=[]
    safe={0,8,9,16,17,19,26,27,28}  # checkpoint 1 lands at screen 19, x128
    for sc in range(28):
        if sc in safe: continue
        _,c=vanilla_grid(b,sc)
        wide=[]
        for y in range(4,14):
            for x in range(3,13):
                if all(c[y,x+d]==1 and c[y-1,x+d] in (0,8,10,12) and
                       c[y-2,x+d] in (0,8,10,12) for d in (-1,0,1)):
                    wide.append((y,x))
        if wide:
            y,x=min(wide,key=lambda q:abs(q[1]-10)+abs(q[0]-10)*0.2)
            frog=sc in (18,21)
            out.append((sc,x*16+8,y*16-(16 if frog else 8),IDS['frog' if frog else 'critter']))
        if sc in (2,5,10,12,14,19,22,24):
            lanes=[(y,x) for y in range(4,10) for x in range(5,13)
                   if all(c[y+dy,x+dx] in (0,8,10,12) for dy in (-1,0,1) for dx in (-1,0,1))]
            if lanes:
                y,x=min(lanes,key=lambda q:abs(q[1]-10)+abs(q[0]-6))
                out.append((sc,x*16+8,y*16+8,IDS['bat']))
    # Mannans occupy broad ground; jellyfish/hanging bats use open flight lanes.
    out=[e for e in out if screen_room(e[0])!=KULALA_ROOM]
    for i,e in enumerate(out):
        sc,x,y,t=e
        if sc in (3,11,25) and t==IDS['critter']:out[i]=(sc,x,y-8,IDS['mannan'])
        if sc in (5,12) and t==IDS['bat']:out[i]=(sc,x,y,IDS['jelly'])
        if sc in (2,14) and t==IDS['bat']:out[i]=(sc,x,y,IDS['hanging'])
    # Native room3 is a one-screen vertical chamber, safely before checkpoint1.
    out.append((15,152,80,IDS['kulala']))
    return out

def build():
    im=Image.open('CSE2/game_english/data/Npc/NpcWeed.pbm').convert('RGB')
    tiles=[]; sprites={}; anims={}; cache={}
    def sprite(sid,rect,pal):
        x0,y0,x1,y1=rect; w,h=x1-x0,y1-y0; pieces=[]
        for ty in range(0,h,8):
            for tx in range(0,w,8):
                px=[]
                for y in range(8):
                    row=[]
                    for x in range(8):
                        c=im.getpixel((x0+tx+x,y0+ty+y))
                        if c==(0,0,0):row.append(0);continue
                        # Preserve black outlines as opaque colour 1, then body/white.
                        row.append(1 if max(c)<100 else 3 if min(c)>140 else 2)
                    px.append(row)
                if not any(map(any,px)):continue
                t=chr_tile(px)
                if t not in cache:cache[t]=len(tiles);tiles.append(t)
                pieces.append((0xA0+cache[t],pal,ty-h//2,tx-w//2))
        sprites[sid]=pieces
    # Flying Critter: asleep, alert, jump, three flutter frames (ActNpc028).
    for i in range(6):
        col=i if i<5 else 3
        sprite(1+i,(col*16,48,col*16+16,64),3)
    for i in range(4):sprite(7+i,(32+i*16,80,48+i*16,96),2)
    for i in range(3):sprite(11+i,(i*32,112,i*32+32,144),3)
    for aid,sids,dur in ((1,[1],255),(2,[2],255),(3,[3],255),(4,[4,5,6],2),
                          (5,[7,8,9],2),(6,[10],255),(7,[11],255),
                          (8,[11,12],4),(9,[13],255)):
        anims[aid]=(dur,sids)
    for i in range(2):sprite(14+i,(i*16,80,i*16+16,96),2)
    for i in range(4):sprite(16+i,(208+i*16,64,224+i*16,80),2)
    for i in range(3):sprite(20+i,(96+i*24,64,120+i*24,96),3)
    sprite(23,(192,96,208,120),3)
    for i in range(5):sprite(24+i,(272,i*24,320,i*24+24),2)
    for aid,sids,dur in ((0x10,[14,15],40),(0x11,[7,8,9],2),
                        (0x12,[16],255),(0x13,[16,17,18],6),(0x14,[19],255),
                        (0x15,[20],255),(0x16,[21],24),(0x17,[20],255),
                        (0x18,[23],4),(0x19,[28],255),(0x1A,[24],255),
                        (0x1B,[24,25,26],6),(0x1C,[27],255)):
        anims[aid]=(dur,sids)
    rain=chr_tile([[3 if x==6-y//2 and y<6 else 0 for x in range(8)] for y in range(8)])
    common=list(range(1,11))+list(range(14,20))
    groups={'frog':common+[11,12,13], 'regular':common+[20,21,23], 'kulala':list(range(24,29))}
    sets={};packed={}
    for group,sids in groups.items():
        local=[];ids={}
        for sid in sids:
            pcs=[]
            for t,p,y,x in sprites[sid]:
                raw=tiles[t-0xA0]
                if raw not in ids:ids[raw]=len(local);local.append(raw)
                pcs.append((0xA0+ids[raw],p,y,x))
            if sid in packed:assert packed[sid]==pcs
            packed[sid]=pcs
        print('Grasstown',group,len(local),'patterns')
        assert len(local)<=95,(group,len(local))
        sets[group]=local+[bytes(16)]*(95-len(local))+[rain]
    return sets,packed,anims

def emit():
    sets,sprites,anims=build();L=['; generated by tools/grasstown_enemies.py']
    def db(b):
        for i in range(0,len(b),16):L.append('  db '+','.join(f'${v&255:02X}' for v in b[i:i+16]))
    for group,b in [('frog',0x5E),('regular',0x62),('kulala',0x63)]:
        L += [f'bank ${b:02X}','org $8000'];db(b''.join(sets[group]))
    L+=['bank $5D','org $BF00','  fill $0100,$FF','org $A000'];data=[];ptr=[]
    def put(lo,hi,idx,b):
        ptr.append((lo+idx,hi+idx,0xA000+len(data)));data.extend(b)
    for sid,pcs in sprites.items():
        put(0xBC00,0xBD00,sid*2,[v for t,p,y,x in pcs for v in (y,x)])
        put(0xBC00,0xBD00,sid*2+1,[v for t,p,y,x in pcs for v in (y,-x-8)])
        put(0xB800,0xBA00,sid,[len(pcs)-1,sid*2]+[v for t,p,y,x in pcs for v in (t,p)])
    for aid,(dur,sids) in anims.items():put(0xBE00,0xBF00,aid,[len(sids)-1,dur]+sids)
    assert len(data)<0x800,hex(len(data))
    db(data)
    for lo,hi,a in ptr:L.extend([f'org ${lo:04X}',f'  db ${a&255:02X}',f'org ${hi:04X}',f'  db ${a>>8:02X}'])
    L+=['bank $29','org $B85F','  db $D0','org $B8BF','  db $B7','org $B7D0']
    db([0x0F,*PALS[2],0x0F,*PALS[3],0x5E,96,0x80,0x1A,0xFF])
    L+=['org $B85B','  db $C1,$C7','org $B8BB','  db $B7,$B7','org $B7C1'];db([0xFF,0x63,96,0x80,0x1A,0xFF])
    L+=['org $B7C7'];db([0xFF,0x62,96,0x80,0x1A,0xFF])
    Path('hack/gen/grasstown_enemies.asm').write_text('\n'.join(L)+'\n')
    print('Grasstown enemies:',len(placements()),'spawns, 96 tiles including weather')

if __name__=='__main__':emit()
