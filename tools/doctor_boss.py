"""The Balcony boss: both forms of the Doctor from NpcDr.pbm, as layered sprites on paged tiles.

Emits sprite tables in bank $57 (animations $50-$6F, hack/doctor_boss.asm), the palettes and the tile pages.
"""
import numpy as np
from PIL import Image
from egg_corridor import SOURCE
from source_palette import DOCTOR
from layered_sprites import convert_all, Pose, paged
from boss_pages import SpriteBank, numbers
import boss_pages

NULL = 0xBF                                 # a clear tile: the renderer deletes an object without sprites (teleport)


def art():
    """{frame: picture} of each form"""
    dr, sym = (np.array(Image.open(SOURCE.parent/f'Npc/{n}.pbm').convert('RGB'),int) for n in ('NpcDr','NpcSym'))
    crop = lambda s,x,y,w,h: s[y:y+h,x:x+w]
    first = {i: crop(dr,u,0,24,32) for i,u in enumerate([0,24,48,72,96,120,144,264])}
    first.update({8: crop(dr,288,0,16,16), 9: crop(dr,304,16,16,16)})
    second = {11+i: crop(dr,i*40,64,40,48) for i in range(8)}
    second.update({19+i: crop(dr,u,v,16,16) for i,(u,v) in enumerate([(232,0),(248,0),(248,16)])})
    for form,(a,b) in ((first,(10,22)),(second,(24,27))):    # ActNpc257, the Red Crystal
        form[a], form[b] = crop(sym,176,32,8,16), crop(sym,184,32,8,16)
    return first, second


GROUPS = [[(0,1,2,3),(4,5,6,7)], [(11,12),(13,16),(14,15),(17,18)]]      # poses per page
SEQUENCE = {10:[10,22], 11:[11,12], 14:[14,15], 17:[17,18], 19:[19,20,21], 24:[24,27]}
DELAY = {11:24, 14:5, 17:2}


def compile_form(form, frames):
    """{frame: Pose}, fixed tiles, tiles of each page"""
    colours = DOCTOR[form]
    poses = {}
    for group in GROUPS[form]:
        parts = convert_all([frames[i] for i in group],colours,new=2500,cost=10000,low=(24,7))
        poses.update({i: Pose(frames[i],p,colours,backdrop=0) for i,p in zip(group,parts)})
    rest = [i for i in frames if i not in poses]
    parts = convert_all([frames[i] for i in rest],colours,new=2500,cost=5000)
    poses.update({i: Pose(frames[i],p,colours,backdrop=0) for i,p in zip(rest,parts)})
    fixed,pages = paged([[poses[i] for i in g] for g in GROUPS[form]],[poses[i] for i in rest],room=31)
    return poses, fixed, pages


def doctor_boss(emit, store):
    emit(0x4F,0xB9F8,sum(DOCTOR[1].nes,[]))                 # Doctor_BeastPal
    bank = SpriteBank(emit,0x57,[[0xB410,0xB800],[0xB300,0xB400],[0xB880,0xBA00],[0xBA80,0xBC00],
                                 [0xBC80,0xBD00],[0xBD80,0xBE00],[0xBE70,0xBF00],[0xBF70,0xC000]])
    for form,frames in enumerate(art()):
        poses,fixed,pages = compile_form(form,frames)
        blank = bytes(64)
        fixed = fixed+[blank]*(32-len(fixed))
        on = []
        for g,(group,tiles) in enumerate(zip(GROUPS[form],pages)):
            for i in group: on.append((i,poses[i].parts,numbers(fixed,tiles),g))
        on += [(i,p.parts,numbers(fixed),None) for i,p in poses.items() if all(i not in g for g in GROUPS[form])]
        # Crop toward the centre as each form disappears
        first = 11 if form else 0
        for step in range(1,2+form):
            on.append((22+form*2+step,[q for q in poses[first].parts if abs(q[2]+4) < (24 if form else 16)-8*step],
                       numbers(fixed,pages[0]),0))
        animations = [[] for _ in pages]
        for i,parts,ids,g in on:
            assert parts, i
            bank.sprite(0x20+i,parts,ids)
            bank.animation(0x50+i,DELAY.get(i,4),[0x20+n for n in SEQUENCE.get(i,[i])])
            if g is not None: animations[g].append(0x50+i)
        if form == 0:
            bank.sprite(0x3F,[(blank,2,0,0)],{blank: NULL})
            bank.animation(0x6F,4,[0x3F])
            bank.animation(0x6E,2,[0x27,0x3F]); animations[1].append(0x6E)
            emit(41,0xBD66,sum(DOCTOR[0].nes,[])+[0x5A,32,0x92,0x1A,255])   # the arena's sprite set: the fixed tiles
            emit(0x5A,0xB200,b''.join(boss_pages.encode(np.frombuffer(t,'u1').reshape(8,8)) for t in fixed))
        store.load(f'DOCTOR{form+1}',0xC0 if form else 0xBC,fixed if form else (0x5A,0,0x92),pages,
                   10 if form else 8,boss_pages.DOCTOR,animations)
        print('Doctor',form+1,'fixed',len(set(fixed)),'pages',[len(p) for p in pages],
              'sprites',[len(poses[i].parts) for g in GROUPS[form] for i in g])
    print('Doctor sprite tables: bytes left',bank.left())
