"""Stage-local NPC pattern sets. Animation numbers correspond to doctor_actors.asm."""
from pathlib import Path
from math import cos, sin, tau
import numpy as np
from PIL import Image
from misery_stage import encode
from nes_palette import NES

# CHR sources in free PRG ranges. The arena overlays replace these on entry.
SETS = {
    13: (0x42,0x90,[15,6,0x16,0x30,15,0,0x10,0x30]),
    14: (0x41,0x9A,[15,7,0x27,0x30,15,6,0x16,0x30]),
    15: (0x5B,0x8A,[15,7,0x28,0x30,15,0,0x11,0x30]),
}


def build_actors(emit):
    pools = [[0xAC94,0xAD00,bytearray()], [0xB890,0xBA00,bytearray()], [0xBA90,0xBC00,bytearray()],
             [0xBEA0,0xBF00,bytearray()], [0xBFA0,0xC000,bytearray()], [0xB7D4,0xB800,bytearray()]]
    # ActNpc268 fires at -8 +/- 16 (256 units per circle). Convert
    # GetSin/GetCos * 5 to 8.8 velocity with the 50 -> 60 Hz factor.
    angles = [tau*i/256 for i in range(-24,9)]
    for axis,fn in enumerate((cos,sin)):
        speeds = [round(int(fn(a)*256)*5*5/12) for a in angles]
        for byte in range(2):
            emit(0x5C,0xBF00+33*(axis*2+byte),[(v>>(8*byte))&255 for v in speeds])
    records = {}
    ids = iter([*range(0x4A,0x50),*range(0x65,0x80),*range(0x33,0x38)])
    sheets = {}

    def put(table,index,values):
        raw = bytes(v & 255 for v in values)
        if raw not in records:
            for start,end,data in pools:
                if start+len(data)+len(raw)<=end:
                    records[raw] = start+len(data)
                    data.extend(raw)
                    break
            else:
                raise ValueError('Doctor actor metadata overflow')
        addr = records[raw]
        emit(0x5D,table+index,[addr&255])
        emit(0x5D,table+index+(512 if table==0xB800 else 256),[addr>>8])

    def animation(key,sheet,x,y,w,h,count=1,delay=4,anchor=None):
        if sheet not in sheets:
            root = Path('CSE2/game_english/data')
            path = root/'Stage/PrtHell.pbm' if sheet == 'rock' else root/f'Npc/Npc{sheet}.pbm'
            sheets[sheet] = np.array(Image.open(path).convert('RGB'),int)
        frames = []
        for i in range(count):
            frame = sheets[sheet][y:y+h,x+w*i:x+w*(i+1)]
            sid = next(ids)
            frames.append(sid)
            parts = []
            for dy in range(0,h,8):
                for dx in range(0,w,8):
                    rgb = frame[dy:dy+8,dx:dx+8]
                    if not rgb.any() and w != 32:
                        continue
                    mask = rgb.max(axis=2)>0
                    dist = ((rgb[:,:,None,None,:]-colors)**2).sum(axis=4)
                    p = dist[mask].min(2).sum(0).argmin()
                    pixels = np.where(mask,dist[:,:,p].argmin(2)+1,0)
                    tile = encode(pixels)
                    idx = patterns.setdefault(tile,len(patterns))
                    parts.append((160+idx,2+p,dy-(anchor or h//2),dx-w//2))
            assert parts, (sheet,key)
            for flip in range(2):
                put(0xBC00,sid*2+flip,[v for _,_,a,b in parts for v in (a,-8-b if flip else b)])
            put(0xB800,sid,[len(parts)-1,2*sid]+[v for t,p,_,_ in parts for v in (t,p)])
        put(0xBE00,key,[count-1,delay,*frames])

    for stage,(bank,page,pal) in SETS.items():
        colors = np.array([NES[c] for c in pal],int).reshape(2,4,3)[:,1:]
        patterns = {}
        if stage == 13:
            for i in range(3):
                animation(0x80+i,'Red',16*i,0,16,16)
                animation(0x83+i,'Sym',144+16*i,112,16,24,anchor=16)
            animation(0x86,'Red',104,0,8,16,3,13)
            animation(0x87,'Red',96,0,8,16)
            animation(0x88,'Red',32,32,16,16,4,2)
        elif stage == 14:
            animation(0x8E,'Ravil',4,0,32,40,anchor=32)
            animation(0x8F,'Ravil',244,0,32,40,anchor=32)
            animation(0x9B,'Sym',208,104,16,16,3,3)
            for i in range(5):
                animation(0x89+i,'Ravil',24*i,120,24,24,anchor=16)
        else:
            animation(0x90,'Hell',0,0,16,16,2)
            animation(0x91,'Hell',32,0,24,16)
            animation(0x92,'Hell',104,0,24,16)
            animation(0x9C,'Hell',80,0,24,16)
            animation(0x9D,'Hell',128,0,24,16)
            animation(0x93,'Hell',0,32,24,24,anchor=16)
            animation(0x94,'Hell',48,32,24,24,anchor=16)
            animation(0x95,'Hell',72,32,24,24,anchor=16)
            animation(0x96,'Sym',0,160,16,16)
            animation(0x97,'Sym',272,216,24,24)
            animation(0x98,'Hell',0,80,32,40)
            animation(0x99,'Hell',64,80,32,40)
            animation(0x9A,'rock',16,0,16,16)
        print('Doctor',stage,'NPC tiles',len(patterns))
        assert len(patterns)<=96
        data = b''.join(patterns)
        if stage == 14:
            # Reserve $F6..$FE for the single screen-space sun.
            assert len(patterns)<=86
            disk = Image.open('CSE2/game_english/data/bkFog.pbm').convert('RGB')
            pixels = np.asarray(disk.crop((73,49,105,81)).resize((24,24))).mean(2)
            disk_tiles = (pixels>190).astype('u1')*3
            data = data.ljust(86*16,b'\0') + b''.join(
                encode(disk_tiles[y:y+8,x:x+8]) for y in range(0,24,8) for x in range(0,24,8))
        emit(bank,page*256,data.ljust(1536,b'\0'))
    for start,end,data in pools:
        emit(0x5D,start,data)
