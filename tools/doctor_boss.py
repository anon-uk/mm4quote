"""Compile the Balcony boss from the supplied NpcDr frames."""
import numpy as np
from PIL import Image
from egg_corridor import SOURCE
from misery_stage import encode
from doctor_sprites import sprite_choices, pack_poses, vertical_choices, fit_tiles


def doctor_boss(emit):
    sheet = Image.open(SOURCE.parent/'Npc/NpcDr.pbm').convert('RGB')
    sym = Image.open(SOURCE.parent/'Npc/NpcSym.pbm').convert('RGB')
    colors = [15,15,0x36,0x30,15,15,0x16,0x26]
    emit(41,0xBD66,colors+[0x5A,96,0x92,0x1A,255])
    # Free space between the bank's existing actors and pointer tables.
    pools = [[0xB410,0xB800],[0xB300,0xB400],[0xB880,0xBA00],[0xBA80,0xBC00]]
    offsets = {}

    def put(table,index,values):
        data = bytes(v & 255 for v in values)
        if data not in offsets:
            pool = next(p for p in pools if p[0]+len(data)<=p[1])
            offsets[data] = pool[0]
            emit(0x57,pool[0],data)
            pool[0] += len(data)
        addr = offsets[data]
        emit(0x57,table+index,[addr&255])
        emit(0x57,table+index+(512 if table==0xB800 else 256),[addr>>8])

    for phase in range(2):
        frames = {}
        def quantize(rgb,attack):
            r,g,b = rgb.transpose(2,0,1)
            # Keep dark outlines distinct from transparent pixels. Separate
            # the lab coat and face highlights from crimson skin and shots.
            red = (r > 90) & (g < 145)
            if attack or (phase and red.any() and not (g > 190).any()):
                pal = 3
                px = np.where(r>175,3,np.where(r>110,2,1))
            else:
                pal = 2
                px = np.where(g>190,3,np.where(r>145,2,1))
            px = np.where(r+g+b==0,0,px).astype('u1')
            tile,flip = min((v.tobytes(),flag) for v,flag in
                            [(px,0),(px[:,::-1],64),(px[::-1],128),(px[::-1,::-1],192)])
            return tile, pal | flip

        def frame(i,left,top,w,h,src=None):
            rgb = np.array((src or sheet).crop((left,top,left+w,top+h)),int)
            def tile(sub):
                return quantize(sub,i in (8,9,10,18,19,20,21,22,24,27))
            frames[i] = sprite_choices(rgb,tile,h//2) + vertical_choices(rgb,tile,h//2)
        if phase:
            for i in range(1,9):
                frame(10+i,(i-1)*40,64,40,48)
            for i,(u,v) in enumerate([(232,0),(248,0),(248,16)]):
                frame(19+i,u,v,16,16)
            # ActNpc257 Red Crystal (NpcSym 176,32 and 184,32, 8x16) for Phase 2 -> anim $68
            frame(24,176,32,8,16,src=sym)
            frame(27,184,32,8,16,src=sym)
            protected = (24,27)
        else:
            for i,u in enumerate([0,24,48,72,96,120,144,264]):
                frame(i,u,0,24,32)
            frame(8,288,0,16,16)
            frame(9,304,16,16,16)
            # ActNpc257 Red Crystal (NpcSym 176,32 and 184,32, 8x16) for Phase 1 -> anim $5A
            frame(10,176,32,8,16,src=sym)
            frame(22,184,32,8,16,src=sym)
            protected = (10,22)
        frames = dict(zip(frames,pack_poses(list(frames.values()))))
        chosen,ids = fit_tiles(frames,95,protected=protected)
        print('Doctor',phase+1,len(chosen),'tiles')
        emit(0x48 if phase else 0x5A,0xAA00 if phase else 0xB200,b''.join(encode(np.frombuffer(t,'u1').reshape(8,8)) for t in chosen))
        # Tile FF stays clear in both windows. The renderer deletes actors
        # with null frames, so keep one transparent sprite during teleport.
        emit(0x48 if phase else 0x5A,0xAFF0 if phase else 0xB7F0,bytes(16))
        if phase == 0:
            put(0xBC00,0x7E,[0,0])
            put(0xBC00,0x7F,[0,0])
            put(0xB800,0x3F,[0,0x7E,255,2])
            put(0xBE00,0x6F,[0,4,0x3F])
            put(0xBE00,0x6E,[1,2,0x27,0x3F])
        # Crop toward the centre as each form disappears.
        for step in range(1,2+phase):
            frames[22+phase*2+step] = [
                piece for piece in frames[11 if phase else 0]
                if abs(piece[2]+4) < (24 if phase else 16)-8*step]
        for i,parts in frames.items():
            assert parts, i
            sid = 0x20+i
            for flip in range(2):
                put(0xBC00,2*sid+flip,[v for t,p,y,x in parts for v in (y,-8-x if flip else x)])
            put(0xB800,sid,[len(parts)-1,2*sid]+[v for t,p,y,x in parts for v in (160+ids[t],p)])
            seq = {10:[10,22],11:[11,12],14:[14,15],17:[17,18],19:[19,20,21],24:[24,27]}.get(i,[i])
            delay = {11:24,14:5,17:2}.get(i,4)
            put(0xBE00,0x50+i,[len(seq)-1,delay]+[0x20+n for n in seq])
