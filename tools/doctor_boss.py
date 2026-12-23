"""Compile the Balcony boss from the supplied NpcDr frames."""
import numpy as np
from PIL import Image
from egg_corridor import SOURCE
from misery_stage import encode
from source_palette import DOCTOR, best
from doctor_sprites import sprite_choices, pack_poses, vertical_choices, fit_tiles


def doctor_boss(emit):
    sheet = Image.open(SOURCE.parent/'Npc/NpcDr.pbm').convert('RGB')
    sym = Image.open(SOURCE.parent/'Npc/NpcSym.pbm').convert('RGB')
    # The lower rows of the cap's shadow colour are the first form's face.
    face = np.array(sheet)
    rows = face[13:22]
    rows[(rows==(0x99,0x61,0x72)).all(axis=2)] = (0xb7,0x78,0x62)
    sheet = Image.fromarray(face)
    colors = [[c for p in pair for c in p.nes] for pair in DOCTOR]
    emit(0x4F,0xB9F8,colors[1])                 # Doctor_BeastPal
    emit(41,0xBD66,colors[0]+[0x5A,96,0x92,0x1A,255])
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
        def quantize(rgb):
            pal,px = best(DOCTOR[phase],rgb,(0,1))
            pal += 2
            tile,flip = min((v.tobytes(),flag) for v,flag in
                            [(px,0),(px[:,::-1],64),(px[::-1],128),(px[::-1,::-1],192)])
            return tile, pal | flip

        def frame(i,left,top,w,h,src=None):
            rgb = np.array((src or sheet).crop((left,top,left+w,top+h)),int)
            frames[i] = sprite_choices(rgb,quantize,h//2) + vertical_choices(rgb,quantize,h//2)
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
