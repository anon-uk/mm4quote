"""Convert the ruined Egg Corridor from CSE2 to the Doctor 1 stage bank."""
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from misery_stage import encode
from nes_palette import NES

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
        options = [3] if kind==3 else [0,1,2]
        def quantize(p):
            colors = np.array([NES[c] for c in palettes[p]],int)
            errors = ((rgb[:,:,None,:]-colors)**2).sum(axis=3)
            return errors.min(axis=2).sum(),p,errors.argmin(axis=2)
        _,pal,pixels = min(map(quantize,options))
        if m in wall:
            pal,pixels = 2,wall[m]
        if m in shell:
            pal = 2
            pixels = np.digitize(rgb.mean(axis=2),[25,145,210])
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
    emit(44,0xB530,[0x22,0x30,0x30])
    emit(44,0xB540,[255]*16)
    emit(44,0xB550,[0,0,1])
    emit(44,0xB560,[0,0,0x42])
    emit(62,0xC90B,[8,0,0,0])


def encounters(emit):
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

    image = Image.open(SOURCE.parent/'Npc/NpcEggs2.pbm').convert('RGB')
    projectile = Image.open(SOURCE.parent/"Npc/NpcSym.pbm").convert("RGB")
    data = bytearray()
    def put(low,high,key,values):
        address = 0xAD00+len(data)
        emit(0x5D,low+key,[address&255])
        emit(0x5D,high+key,[address>>8])
        data.extend(v&255 for v in values)
    spikes = Image.open(SOURCE/"PrtEggs.pbm").convert("RGB")
    sprites = {}
    corr_pals = {
        2: np.array([NES[c] for c in (0x0F, 0x0C, 0x1C, 0x30)], dtype=int),
        3: np.array([NES[c] for c in (0x0F, 0x17, 0x27, 0x38)], dtype=int),
    }
    from doctor_sprites import sprite_choices, vertical_choices, pack_poses, fit_tiles
    poses = []
    def sprite(idx,left,top,w,h,pal):
        assert idx == len(poses)
        sheet = spikes if idx in (3,4) else projectile if 10<=idx<=15 else image
        cols = corr_pals[pal]
        def quantize(rgb):
            d = ((rgb[:,:,None,:]-cols[1:])**2).sum(axis=3).argmin(axis=2)+1
            px = np.where(rgb.max(2)==0,0,d).astype('u1')
            tile,flip = min((v.tobytes(),flag) for v,flag in
                            [(px,0),(px[:,::-1],64),(px[::-1],128),(px[::-1,::-1],192)])
            return tile,pal|flip
        rgb = np.array(sheet.crop((left,top,left+w,top+h)),int)
        poses.append(sprite_choices(rgb,quantize,h//2)+vertical_choices(rgb,quantize,h//2))

    def store_frame(idx,parts):
        pieces = [(160+ids[t],p,y,x) for t,p,y,x in parts]
        if 11<=idx<=15:
            pieces = [(t,p,y-20,x+16) for t,p,y,x in pieces]+sprites[5]
        sprites[idx]=pieces
        assert pieces,idx
        sid = 0x38+idx
        for flip in range(2):
            put(0xBC00,0xBD00,sid*2+flip,[v for t,p,y,x in pieces for v in (y,-8-x if flip else x)])
        put(0xB800,0xBA00,sid,[len(pieces)-1,2*sid]+[v for t,p,y,x in pieces for v in (t,p)])
    # ActNpc200/203/204/205/206/208/210, left-facing frames.
    for i,(x,y,w,h,p) in enumerate([
        (0,0,40,40,2),(0,80,16,16,2),(32,80,16,16,2),
        (240,80,16,16,3),(112,80,16,32,3),(80,80,40,40,3),
        (248,80,24,24,2),(272,80,24,24,2),(0,112,16,16,2),(16,112,16,16,2),
        (184,216,16,24,3)]):
        sprite(i,x,y,w,h,p)
    for i in range(5):
        sprite(11+i,16*i,144,16,16,3)
    sprite(16,200,0,40,40,2)
    sprite(17,160,0,40,40,2)
    packed = dict(enumerate(pack_poses(poses)))
    chosen,ids = fit_tiles(packed,96,range(10,16))
    patterns = [encode(np.frombuffer(t,'u1').reshape(8,8)) for t in chosen]
    for idx,parts in packed.items():
        store_frame(idx,parts)
    for i,frames in enumerate([[0],[1],[3],[4],[5],[6,7],[8,9],[2],[10],[11],[12],[13],[14],[15],[16],[17]]):
        put(0xBE00,0xBF00,0x60+i,[len(frames)-1,2]+[0x38+f for f in frames])
    print('Eggs sprites',len(patterns),len(data))
    assert len(data)<=0xB00 and len(patterns)<=96
    emit(0x5D,0xAD00,data)
    emit(0x42,0x9800,b''.join(patterns))
    emit(40,0xBA6C,[15,0x0C,0x1C,0x30,15,0x17,0x27,0x38])
    emit(40,0xBA80,[0x42,6,0x98,0x1A,255])


def twin_dragons(emit):
    """Pack 1:1 NpcTwinD composited head+body frames into one arena sprite set.

    Matches BossTwinD.cpp (head at body - 4, body - 8 -> top-left (-4, -4) relative
    to the 40x40 body) without overlapping duplicate OAM tiles between head and body.
    """
    arr = np.asarray(Image.open(SOURCE.parent/'Npc/NpcTwinD.pbm').convert('RGB'), dtype=int)
    patterns = {}
    data = bytearray()
    pal2 = np.array([NES[c] for c in (0x0F, 0x07, 0x17, 0x27)], dtype=int)
    pal3 = np.array([NES[c] for c in (0x0F, 0x16, 0x27, 0x37)], dtype=int)

    seen_rec = {}
    def put(table, key, values):
        raw = bytes(v & 255 for v in values)
        if raw in seen_rec:
            address = seen_rec[raw]
        else:
            address = 0xB340 + len(data)
            seen_rec[raw] = address
            data.extend(raw)
        emit(0x5D, table+key, [address & 255])
        emit(0x5D, table+key+(512 if table==0xB800 else 256), [address >> 8])

    def quant_tile(sub, force_pal=None):
        mask = sub.max(2) == 0
        if force_pal is not None:
            pidx = force_pal
        else:
            has_mouth = ((sub[:,:,0] > 180) & (sub[:,:,1] < 130)).any()
            pidx = 3 if has_mouth else 2
        cols = pal3 if pidx == 3 else pal2
        d = ((sub[:,:,None,:] - cols[1:])**2).sum(axis=3).argmin(axis=2) + 1
        px = np.where(mask, 0, d).astype(np.uint8)
        tile = encode(px)
        if tile not in patterns and len(patterns) == 96:
            tile = min(patterns, key=lambda other: sum((a^b).bit_count() for a,b in zip(tile,other)))
        return 160 + patterns.setdefault(tile, len(patterns)), pidx

    # 4 head poses (closed, wide open, hurt, half open) x 2 wing frames (up, down) on 40x48 canvas.
    # Head at (0, 0), body at (4, 4) -> exact BossTwinD.cpp (-4, -4) top-left alignment.
    for i, hu in enumerate([0, 80, 120, 40]):
        head = arr[80:112, hu:hu+40]
        hmask = head.max(2) > 0
        for j, bu in enumerate([0, 80]):
            body = arr[0:40, bu:bu+36]
            canvas = np.zeros((48, 40, 3), dtype=int)
            canvas[4:44, 4:40] = body
            canvas[0:32, 0:40][hmask] = head[hmask]
            parts = []
            for y in range(0, 48, 8):
                for x in range(0, 40, 8):
                    sub = canvas[y:y+8, x:x+8]
                    if (sub.max(2) > 0).any():
                        tid, pidx = quant_tile(sub)
                        parts.append((tid, pidx, y - 24, x - 20))
            sid = 0x50 + 2*i + j
            for flip in range(2):
                put(0xBC00, 2*sid+flip, [v for _,_,y,x in parts for v in (y, -8-x if flip else x)])
            put(0xB800, sid, [len(parts)-1, sid*2] + [v for t,p,_,_ in parts for v in (t, p)])
        put(0xBE00, 0x70+i, [1, 6, 0x50+2*i, 0x51+2*i])

    # Dragon flame from the same NPC sheet used by the corridor projectiles.
    sym = np.asarray(Image.open(SOURCE.parent/'Npc/NpcSym.pbm').convert('RGB'), dtype=int)
    flame_art = sym[216:240, 184:200]
    flame = []
    for y in range(0, 16, 8):
        for x in range(0, 16, 8):
            sub = flame_art[y+4:y+12, x:x+8]
            if (sub.max(2) > 0).any():
                tid, pidx = quant_tile(sub, force_pal=3)
                flame.append((tid, pidx, y - 8, x - 8))
    for flip in range(2):
        put(0xBC00, 0xB0+flip, [v for _,_,y,x in flame for v in (y, x)])
    put(0xB800, 0x58, [len(flame)-1, 0xB0] + [v for t,p,_,_ in flame for v in (t, p)])
    put(0xBE00, 0x74, [0, 2, 0x58])
    print('Twins sprites', len(patterns), len(data))
    assert len(data) <= 0x4C0 and len(patterns) <= 96, (len(patterns), len(data))
    emit(0x5D, 0xB340, data)
    emit(0x55, 0x8B00, b''.join(patterns))
    emit(41, 0xBD51, [15, 7, 0x17, 0x27, 15, 0x16, 0x27, 0x37, 0x55, len(patterns), 0x8B, 0x1A, 255])
    for i, (center, radius) in enumerate([(128,88),(111,62)]):
        angle = np.arange(256)*np.pi/128
        emit(0x56, 0xAC00+i*256, np.rint(center+radius*(np.cos(angle) if not i else np.sin(angle))).astype('u1'))
