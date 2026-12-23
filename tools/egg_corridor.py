"""Convert the ruined Egg Corridor from CSE2 to the Doctor 1 stage bank."""
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from misery_stage import encode
from nes_palette import NES
from source_palette import BACKGROUND, EGGS, TWINS, best
from layered_sprites import Pose, canonical, convert, convert_all, reduce_tiles

SOURCE = Path('CSE2/game_english/data/Stage')


def representatives(values, groups, vectors, limit):
    """Weighted farthest-first packing. Different collision signatures never merge."""
    counts = Counter(values)
    keys = list(counts)
    weights = np.array([counts[k] for k in keys])
    distances = np.full(len(keys), np.inf)
    chosen = []
    assignment = np.zeros(len(keys), dtype=int)
    for i in range(min(limit,len(keys))):
        best = int(np.argmax(weights*distances))
        chosen.append(keys[best])
        delta = ((vectors-vectors[best])**2).sum(axis=1)
        improved = (groups==groups[best]) & (delta<distances)
        assignment[improved] = i
        distances[improved] = delta[improved]
        distances[best] = 0
    assert np.isfinite(distances).all()
    return chosen, dict(zip(keys,assignment))


EGG_WALL = (3,4,5,6,7,19,20,21,22,23,24,27,35,37,38,39)


def cave_wall(name):
    # Match the source texture's seams. Keep the relief in the darkest
    # two colours so the foreground remains readable on a composite display.
    art = Image.open(SOURCE.parent / f'bk{name}.pbm').convert('L').resize((64,64))
    light = np.asarray(art)
    pixels = (light > np.percentile(light, 60)).astype('u1')
    return pixels.reshape(4,16,4,16).transpose(0,2,1,3).reshape(-1,16,16)


def build_corridor(emit, stage, chrdata, palettes):
    raw = (SOURCE/'Eggs2.pxm').read_bytes()
    assert raw[:8] == b'PXM\x10,\x01\x10\x00'
    source = np.frombuffer(raw[8:],dtype=np.uint8).reshape(16,300)
    attr = (SOURCE/'Eggs.pxa').read_bytes()
    # Remove the solid ceiling row to fit the 240-line display. The bottom
    # floor occupies the last visible row. Keep the original boss airlock.
    grid = np.ones((16,22*16),dtype=np.uint8)
    grid[:15,:300] = source[1:]
    grid[:,0] = 1
    # Clear narrow overhangs and bridge climbs beyond a normal jump.
    for left,right,top,bottom in [(127,131,2,6),(170,176,7,10),
                                   (201,205,3,8),(216,221,2,6),(241,243,3,6)]:
        grid[top:bottom,left:right] = 0
    for left,right,top in [(36,37,12),(38,39,10),(111,112,6),(173,175,10),(182,183,10),(270,271,11),(272,272,9),(239,240,7)]:
        grid[top:14,left:right+1] = 1
        grid[top,left:right+1] = 0x21
    grid[5,189] = 0    # floor spike under a hanging one: only a 3 px window got between them (2026-12-22)
    # Descending approach to the two native shutters at floor y=$C0.
    for x in range(292,303):
        floor = min(12, 9+(x-292)//2)
        grid[5:floor,x] = 0
        grid[floor:,x] = 1
        grid[floor,x] = 0x21
    grid[8:12,303] = 255
    grid[:,304:] = 1
    grid[4:12,304:320] = 0
    grid[8:12,319] = 255
    grid[1:12,320:] = 0
    grid[12,298:] = 0x21
    # Broken egg shell, behind the fight. All 29 tiles are background.
    grid[7,325:330] = np.arange(0x5A,0x5F)
    for y in range(4):
        grid[8+y,325:331] = np.arange(0x6A,0x70)+16*y
    grid[11,330] = 0  # $9F is a spike, outside the shell.
    assert all(attr[t] in (0,1,0x40) for t in grid[7:12,325:331].flat)
    for x in (303,319):
        grid[4:8,x] = 1
        grid[7,x] = 0x21
    art = np.array(Image.open(SOURCE/'PrtEggs.pbm').convert('RGB'),dtype=int)
    shell = set(grid[7:12,325:331].flat) - {0}
    table = bytearray(stage[:1280])
    tiles = {}
    ids = EGG_WALL
    assert set(ids).isdisjoint(grid.flat)
    wall = dict(zip(ids,cave_wall('Green')))
    # Only open blocks vary. Repeating the top left quadrant in mixed
    # blocks avoids duplicating edge variants in the 416-entry table.
    open_blocks = (grid.reshape(8,2,-1,2)==0).all(axis=(1,3))
    for y,x in zip(*np.where(grid==0)):
        period = 4 if open_blocks[y//2,x//2] else 2
        grid[y,x] = ids[4*(y%period)+x%period]
    for m in sorted(set(grid.flat)):
        m = int(m)
        if m==255:
            continue
        kind = 0 if m in wall else {0:0,1:0,0x40:0,0x41:1,0x42:3}[attr[m]]
        y,x = divmod(m,16)
        rgb = art[16*y:16*y+16,16*x:16*x+16]
        # The red digits on the plates share the spikes' palette.
        pal,pixels = best(BACKGROUND[12], rgb, [3] if kind==3 else [1,3] if m in shell else [0,1,3])
        if m in wall:
            pal,pixels = 2,wall[m]
        table[1024+m] = 16*kind+pal
        for q in range(4):
            r,c = q//2*8,q%2*8
            tiles[m,q] = bytes(pixels[r:r+8,c:c+8].astype('u1'))
    reserved = {stage[255+256*q] for q in range(4)}
    # Ridged shutter halves. The native door animation erases these rows.
    shutter = np.array([[int(c) for c in row] for row in (
        "13333333","13222222","13111111","13222222",
        "13222222","13111111","13222222","10000000")])
    for t,half in zip(sorted(reserved), (shutter, shutter[:,::-1])):
        chrdata[t*16:t*16+16] = encode(half)
    slots = sorted(set(range(256))-reserved)
    patterns = list(tiles.values())
    vectors = np.array([list(t) for t in dict.fromkeys(patterns)],dtype=int)
    groups = np.zeros(len(vectors),int)
    protected = {t for (m,q),t in tiles.items() if m in wall or m in shell or m%16 in (12,13) or attr[m]==0x42}
    for i,t in enumerate(dict.fromkeys(patterns)):
        if t in protected:
            groups[i]=i+1
    chosen,ids = representatives(patterns,groups,vectors,len(slots))
    for t,data in zip(slots,chosen):
        chrdata[t*16:t*16+16] = encode(np.frombuffer(data,dtype='u1').reshape(8,8))
    for (m,q),data in tiles.items():
        table[m+256*q] = slots[ids[data]]
    blocks = [tuple(int(t) for t in grid[y:y+2,x:x+2].flat)
              for page in range(22) for y in range(0,16,2)
              for x in range(16*page,16*page+16,2)]
    # Each map byte indexes one of two block tables. A separate ninth
    # bit per block keeps every source tile in its original position.
    unique = list(dict.fromkeys(blocks))
    assert len(unique)<=416
    ids = {block:i for i,block in enumerate(unique)}
    layout = [ids[b] for b in blocks]
    assert all(unique[i]==b for i,b in zip(layout,blocks))
    emit(44,0xA000,table+bytes(m for b in unique[:256] for m in b))
    emit(44,0xA900,[i&255 for i in layout])
    emit(44,0xAE80,bytes(m for b in unique[256:] for m in b))
    emit(44,0xB400,np.packbits(np.array(layout)>=256,bitorder='little'))
    # What an opening shutter shows, bottom row first, then the palettes: the backdrop (see doctor_fortress.py)
    door = [EGG_WALL[4*(y%4)+303%4] for y in (11,10,9,8)]
    emit(44,0xB572,door)
    emit(44,0xB578,[(table[1024+m]&3)<<(2 if i%2 else 6) for i,m in enumerate(door)])
    emit(44,0xB530,[0x22,0x30,0x30])
    emit(44,0xB540,[255]*16)
    emit(44,0xB550,[0,0,1])
    emit(44,0xB560,[0,0,0x42])
    emit(62,0xC90B,[8,0,0,0])


def encounters(emit, bank):
    import struct
    # Map id $89 already routes through the shared Cave Story object bank.
    # The low nibble stores the species until Egg_InitActor centers the sprite.
    types = [200,203,204,205,206,208,210,201]
    records = []
    for x,y,flag,event,npc,bits in struct.iter_unpack('<6H',(SOURCE/'Eggs2.pxe').read_bytes()[8:]):
        if npc in types:
            tag = types.index(npc)
            if bits & 0x1000:
                tag |= 8
            records.append((x//16,16*(x%16)+tag,y*16-8,0x89))
    records.sort()
    records.extend([(20,184,135,108)])
    assert len(records)<128
    for i in range(4):
        emit(44,0xB100+i*128,[e[i] for e in records]+[255]*(128-len(records)))
    emit(44,0xB300,[sum(e[0]<s for e in records) for s in range(48)])

    chosen, poses, _ = egg_sprites()
    ids = {t: 160+i for i,t in enumerate(chosen)}
    for i,parts in poses.items():
        bank.sprite(0x38+i,parts,ids)
    for i,frames in enumerate([[0],[1],[3],[4],[5],[6,7],[8,9],[2],[10],[11],[12],[13],[14],[15],[16],[17]]):
        bank.animation(0x60+i,2,[0x38+f for f in frames])
    print('Eggs sprites',len(chosen),'bytes left',bank.left())
    emit(0x42,0x9800,b''.join(encode(np.frombuffer(t,'u1').reshape(8,8)) for t in chosen))
    emit(40,0xBA6C,sum(EGGS.nes,[]))
    emit(40,0xBA80,[0x42,6,0x98,0x1A,255])


def egg_art():
    """ActNpc200/203/204/205/206/208/210, left-facing: {frame: picture}. 5 is the bomb, 11-15 its countdown."""
    eggs,sym,spikes = (np.array(Image.open(p).convert('RGB'),int) for p in
                       (SOURCE.parent/'Npc/NpcEggs2.pbm',SOURCE.parent/'Npc/NpcSym.pbm',SOURCE/'PrtEggs.pbm'))
    places = [(0,0,40,40),(0,80,16,16),(32,80,16,16),(240,80,16,16),(112,80,16,32),(80,80,40,40),(248,80,24,24),(272,80,24,24),
              (0,112,16,16),(16,112,16,16),(184,216,16,24),*((16*i,144,16,16) for i in range(5)),(200,0,40,40),(160,0,40,40)]
    return {i: (spikes if i in (3,4) else sym if 10 <= i <= 15 else eggs)[y:y+h,x:x+w] for i,(x,y,w,h) in enumerate(places)}


def egg_sprites(limit=96):
    """(tiles, {frame: sprites}, {frame: Pose})"""
    art = egg_art()
    # One bubble for the five numbers; each number is one sprite in front of it, black (palette 1) or red (3)
    paper = (0xff,0xff,0xf3)
    bubble = art[11].copy(); bubble[4:12,6:14] = paper
    order = [i for i in art if not 11 <= i <= 15]
    poses = {i: Pose(art[i],p,EGGS) for i,p in zip(order,convert_all([art[i] for i in order],EGGS,cost=6000))}
    bubble = convert(bubble,EGGS,cost=6000)[0]
    for i in range(11,16):
        ink = (art[i][4:12,6:14] != paper).any(2)
        red = (art[i][4:12,6:14][ink][:,0] > 0x40).any()
        tile,flip = canonical(ink.astype('u1'))
        poses[i] = Pose(art[i],[(tile,(3 if red else 1) | flip,4-8,6-8),*bubble],EGGS)
    reduce_tiles([poses[i] for i in sorted(poses)],limit)
    chosen = list(dict.fromkeys(t for i in sorted(poses) for t,*_ in poses[i].parts))
    out = {i: poses[i].parts for i in sorted(poses)}
    for i in range(11,16):
        out[i] = [(t,p,y-20,x+16) for t,p,y,x in out[i]]+out[5]
    return chosen, out, poses


def twin_art():
    """The four heads (closed, wide open, hurt, half open), the two bodies on the same 40x48 canvas, the fire ball"""
    arr = np.array(Image.open(SOURCE.parent/'Npc/NpcTwinD.pbm').convert('RGB'),int)
    sym = np.array(Image.open(SOURCE.parent/'Npc/NpcSym.pbm').convert('RGB'),int)
    heads, bodies = [], []
    for u in (0,80,120,40):
        canvas = np.zeros((48,40,3),int); canvas[:32] = arr[80:112,u:u+40]; heads.append(canvas)
    # BossTwinD.cpp: the head's top left corner is (-4,-4) from the body's
    for u in (0,80):
        canvas = np.zeros((48,40,3),int); canvas[4:44,4:40] = arr[:40,u:u+36]
        canvas[np.all([h.max(2) > 0 for h in heads],0)] = 0         # always behind the head
        bodies.append(canvas)
    return heads, bodies, sym[220:236,184:200]


def twin_sprites(limit=96):
    """(tiles, [dragon with head h and body b, 2*h+b], fire): both dragons are up at once, so all of it has to be loaded"""
    heads,bodies,fire = twin_art()
    whole = []
    for h in heads:
        for b in bodies:
            canvas = b.copy(); canvas[h.max(2) > 0] = h[h.max(2) > 0]
            whole.append(canvas)
    whole = [Pose(a,p,TWINS) for a,p in zip(whole,convert_all(whole,TWINS,cost=9000,new=3000,passes=3))]
    fp = Pose(fire,convert(fire,TWINS,cost=6000)[0],TWINS)
    reduce_tiles([*whole,fp],limit)
    return list(dict.fromkeys(t for p in [*whole,fp] for t,*_ in p.parts)), whole, fp


def twin_dragons(emit, bank):
    """NpcTwinD: a pose is a head's sprites in front of a body's (hack/twin_dragons.asm, animations $70-$74)."""
    chosen,whole,fire = twin_sprites()
    ids = {t: 160+i for i,t in enumerate(chosen)}
    for i,pose in enumerate(whole):
        bank.sprite(0x50+i,pose.parts,ids)
    for i in range(4):
        bank.animation(0x70+i,6,[0x50+2*i,0x51+2*i])
    bank.sprite(0x58,fire.parts,ids)
    bank.animation(0x74,2,[0x58])
    print('Twins sprites',len(chosen),[len(p.parts) for p in whole],'bytes left',bank.left())
    emit(0x55,0x8B00,b''.join(encode(np.frombuffer(t,'u1').reshape(8,8)) for t in chosen))
    emit(41,0xBD51,[*sum(TWINS.nes,[]),0x55,len(chosen),0x8B,0x1A,255])
    for i, (center, radius) in enumerate([(128,88),(111,62)]):
        angle = np.arange(256)*np.pi/128
        emit(0x56, 0xAC00+i*256, np.rint(center+radius*(np.cos(angle) if not i else np.sin(angle))).astype('u1'))
