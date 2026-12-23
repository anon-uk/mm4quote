"""Stage-local NPC pattern sets. Animation numbers correspond to doctor_actors.asm."""
from pathlib import Path
from math import cos, sin, tau
import numpy as np
from PIL import Image
from misery_stage import encode
from source_palette import ACTORS
from layered_sprites import Pose, convert, reduce_tiles

# CHR sources in free PRG ranges. The arena overlays replace these on entry.
SETS = {13: (0x42,0x90), 14: (0x41,0x9A), 15: (0x5B,0x8A)}
SETS = {stage: (*place,sum(ACTORS[stage].nes,[])) for stage,place in SETS.items()}
LIMIT = {13: 96, 14: 86, 15: 96}            # Balcony: $F6-$FE are the sun
# animation, sheet, x, y, w, h, frames, delay, height of the object's position in the picture (None: the middle)
ANIMATIONS = {
    13: [*((0x80+i,'Red',16*i,0,16,16,1,4,None) for i in range(3)), *((0x83+i,'Sym',144+16*i,112,16,24,1,4,16) for i in range(3)),
         (0x86,'Red',104,0,8,16,3,13,None), (0x87,'Red',96,0,8,16,1,4,None), (0x88,'Red',32,32,16,16,4,2,None)],
    14: [(0x8E,'Ravil',4,0,32,40,1,4,32), (0x8F,'Ravil',244,0,32,40,1,4,32), (0x9B,'Sym',208,104,16,16,3,3,None),
         *((0x89+i,'Ravil',24*i,120,24,24,1,4,16) for i in range(5))],
    15: [(0x90,'Hell',0,0,16,16,2,4,None), (0x91,'Hell',32,0,24,16,1,4,None), (0x92,'Hell',104,0,24,16,1,4,None),
         (0x9C,'Hell',80,0,24,16,1,4,None), (0x9D,'Hell',128,0,24,16,1,4,None), (0x93,'Hell',0,32,24,24,1,4,16),
         (0x94,'Hell',48,32,24,24,1,4,16), (0x95,'Hell',72,32,24,24,1,4,16), (0x96,'Sym',0,160,16,16,1,4,None),
         (0x97,'Sym',272,216,24,24,1,4,None), (0x98,'Hell',0,80,32,40,1,4,None), (0x99,'Hell',64,80,32,40,1,4,None),
         (0x9A,'rock',16,0,16,16,1,4,None)],
}


def actor_art(stage):
    """[(animation, delay, [(picture, anchor), ...])]"""
    root, out = Path('CSE2/game_english/data'), []
    for key,name,x,y,w,h,count,delay,anchor in ANIMATIONS[stage]:
        sheet = np.array(Image.open(root/('Stage/PrtHell.pbm' if name == 'rock' else f'Npc/Npc{name}.pbm')).convert('RGB'),int)
        out.append((key,delay,[(sheet[y:y+h,x+w*i:x+w*(i+1)],anchor or h//2) for i in range(count)]))
    return out


def actor_sprites(stage):
    """(tiles, [Pose, ...]) in the order of actor_art"""
    art = [f for _,_,frames in actor_art(stage) for f in frames]
    known, poses = [[] for _ in art], None
    for _ in range(2):
        for i,(rgb,anchor) in enumerate(art):
            tiles = {t for j,parts in enumerate(known) if j != i for t,*_ in parts}
            known[i] = convert(rgb,ACTORS[stage],cost=6000,anchor=anchor,known=tiles,new=3000)[0]
    poses = [Pose(rgb,parts,ACTORS[stage],anchor) for (rgb,anchor),parts in zip(art,known)]
    reduce_tiles(poses,LIMIT[stage])
    return list(dict.fromkeys(t for p in poses for t,*_ in p.parts)), poses


def build_actors(emit, bank):
    # ActNpc268 fires at -8 +/- 16 (256 units per circle). Convert
    # GetSin/GetCos * 5 to 8.8 velocity with the 50 -> 60 Hz factor.
    angles = [tau*i/256 for i in range(-24,9)]
    for axis,fn in enumerate((cos,sin)):
        speeds = [round(int(fn(a)*256)*5*5/12) for a in angles]
        for byte in range(2):
            emit(0x5C,0xBF00+33*(axis*2+byte),[(v>>(8*byte))&255 for v in speeds])
    ids = iter([*range(0x4A,0x50),*range(0x65,0x80),*range(0x33,0x38)])
    for stage,(prg,page,pal) in SETS.items():
        patterns,poses = actor_sprites(stage)
        number = {t: 160+i for i,t in enumerate(patterns)}
        frames = iter(poses)
        for key,delay,pictures in actor_art(stage):
            sids = []
            for _ in pictures:
                sids.append(next(ids)); bank.sprite(sids[-1],next(frames).parts,number)
            bank.animation(key,delay,sids)
        print('Doctor',stage,'NPC tiles',len(patterns),'sprites',[len(p.parts) for p in poses])
        patterns = [encode(np.frombuffer(t,'u1').reshape(8,8)) for t in patterns]
        data = b''.join(patterns)
        if stage == 14:
            # Reserve $F6..$FE for the single screen-space sun.
            assert len(patterns)<=86
            disk = Image.open('CSE2/game_english/data/bkFog.pbm').convert('RGB')
            pixels = np.asarray(disk.crop((73,49,105,81)).resize((24,24))).mean(2)
            assert pal[-1] == 0x37                     # the moon's cream: colour 3 of sprite palette 3 (Balcony_Sun)
            disk_tiles = (pixels>190).astype('u1')*3
            data = data.ljust(86*16,b'\0') + b''.join(
                encode(disk_tiles[y:y+8,x:x+8]) for y in range(0,24,8) for x in range(0,24,8))
        emit(prg,page*256,data)
    print('Doctor NPC sprite tables: bytes left',bank.left())
