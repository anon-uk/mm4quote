"""Reads every sprite of the four Doctor stages back from the ROM (sprite tables, tile pages, palettes) and compares it
with its source picture. Catches overwritten data, wrong page numbers and tiles missing from a page.

python3 -I tools/test_boss_pages.py [rom] [--png out.png]     (--png: source | ROM of every pose, 3x)
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from layered_sprites import LAB, SHARED
from nes_palette import MESEN, lab
import ballos_sprites, doctor_actors, doctor_boss, doctor_fortress, egg_corridor

args = sys.argv[1:] if __name__ == '__main__' else []
png = args.pop(args.index('--png')+1) if '--png' in args else None
args = [a for a in args if a != '--png']
rom = Path(args[0] if args else 'build/mm4quote.nes').read_bytes()[16:]
at = lambda bank,address,n=1: rom[bank*8192+(address & 0x1FFF):][:n]


def chr_tiles(bank, address, n):
    data = np.frombuffer(at(bank,address,16*n),'u1').reshape(-1,2,8)
    return (np.unpackbits(data[:,0,:,None],axis=2)+2*np.unpackbits(data[:,1,:,None],axis=2)).astype(int)


class Pages:
    """hack/boss_pages.asm as the ROM has it"""
    def __init__(self):
        text = Path('hack/gen/boss_pages.asm').read_text()
        self.names = {w[1][6:]: int(w[2][1:],16) for w in map(str.split,text.splitlines()) if w and w[0] == 'define'}
        units, self.data = (bytes(int(v[1:],16) for l in part.splitlines() if l.startswith('  db') for v in l.split()[1].split(','))
                            for part in text.split('Page_Units:')[1].split('Page_Data:'))
        assert 0 < (k := at(0x4B,0xBB20,504).find(units)) <= 504-64, 'Page_Units is not where Shot_Reset copies it from'
        self.units = at(0x4B,0xBB20+k,64)
        assert at(0x4B,0xBE00,len(self.data)) == self.data, 'Page_Data is not in the ROM as generated'

    def get(self, name):
        """type, unit table, fixed tiles, {unit: tiles}"""
        d = self.data[self.names[name]:]
        fixed, units, i = chr_tiles(d[2],d[3]+256*d[4],32), {}, 5
        while d[i]:
            place = d[i+2]+256*d[i+3]           # (Page_Load copies 64 tiles; past $9FFF is not the page any more)
            units[d[i]] = chr_tiles(d[i+1],place,min(64,(0xA000-place)//16)); i += 4
        return d[0], d[1], fixed, units


def sprites(bank, animation, frame, flip=0):
    """[(tile, attributes, y, x)] of a frame"""
    table = lambda base,i,hi: at(bank,base+i)[0]+256*at(bank,base+hi+i)[0]
    read = lambda p,n: at(bank if p >= 0xA000 else bank-1,p,n)
    a = table(0xBE00,animation,0x100)
    sid = read(a+2+frame,1)[0]
    s = table(0xB800,sid,0x200)
    n,o = read(s,2); parts = read(s+2,2*n+2)
    xy = read(table(0xBC00,o+flip,0x100),2*n+2)
    sign = lambda v: v-256 if v > 127 else v
    return [(parts[2*i],parts[2*i+1] ^ (64*flip),sign(xy[2*i]),sign(xy[2*i+1])) for i in range(n+1)]


def frames(bank, animation):
    p = at(bank,0xBE00+animation)[0]+256*at(bank,0xBF00+animation)[0]
    return (at(bank if p >= 0xA000 else bank-1,p)[0] & 0x7F)+1


def draw(parts, tiles, palettes, back, size=80):
    out = np.full((size,size,3),back,'u1')
    for tile,attr,y,x in reversed(parts):
        t = tiles[tile-0xA0][::-1 if attr & 128 else 1,::-1 if attr & 64 else 1]
        for j,i in zip(*np.nonzero(t)):
            out[size//2+y+j,size//2+x+i] = MESEN[palettes[attr & 3][t[j,i]-1] & 63]
    return out


def canvas(rgb, anchor, back, size=80):
    out = np.full((size,size,3),back,'u1'); h,w = rgb.shape[:2]
    y,x = size//2-anchor,size//2-w//2; solid = rgb.max(2) > 0
    out[y:y+h,x:x+w][solid] = rgb[solid]
    return out


def palettes(data):
    return {1: SHARED if isinstance(SHARED,(list,tuple)) and len(SHARED) == 3 else (0x0F,0x30,0x37), 2: tuple(data[1:4]), 3: tuple(data[5:8])}


rows, worst = [], {}
pages = Pages()


def check(name, bank, animation, frame, tiles, pal, rgb, anchor=None, back=0, most=8, average=14):
    for flip in (0,1):
        parts = sprites(bank,animation,frame,flip)
        got = draw(parts,tiles,pal,back); want = canvas(rgb,rgb.shape[0]//2 if anchor is None else anchor,back)
        if flip: got = got[:,::-1]
        error = np.sqrt(((lab(got)-lab(want))**2).sum(-1))
        shape = (want != back).any(2)
        away = ((got != back).any(2) & ~shape).sum()
        lines = np.zeros(300,int)
        for _,_,y,_ in parts: lines[y+128:y+136] += 1
        mean = error[shape].mean()
        worst.setdefault(name,[]).append((mean,lines.max(),len(parts)))
        if not flip: rows.append((name,want,got))
        assert mean < average*3, (name,hex(animation),frame,'flip',flip,'mean colour error',round(mean,1))
        assert away <= shape.sum()*.12+4, (name,hex(animation),frame,'flip',flip,'pixels outside the picture',int(away))
        assert lines.max() <= most, (name,hex(animation),frame,'sprites on a line',int(lines.max()))


def paged(name, bank, pal, poses, back=0, most=8):
    """poses: [(animation, frame, picture, anchor)]"""
    kind,table,fixed,units = pages.get(name)
    for animation,frame,rgb,anchor in poses:
        unit = pages.units[table+(animation & 31)]
        page = units.get(unit,np.zeros((64,8,8),int))
        check(name,bank,animation,frame,np.concatenate([fixed,page]),pal,rgb,anchor,back,most)


def main():
    # Stage 12: ruined Egg Corridor and the Twin Dragons
    overlay = at(40,0xBA6C,24)
    art = egg_corridor.egg_art()
    tiles = chr_tiles(overlay[20],overlay[22]*256,96)
    frames = [[0],[1],[3],[4],[5],[6,7],[8,9],[2],[10],None,None,None,None,None,[16],[17]]
    for i,seq in enumerate(frames):
        for k,f in enumerate(seq or []):
            check('Egg Corridor',0x5D,0x60+i,k,tiles,palettes(overlay),art[f])
    overlay = at(41,0xBD51,13)
    tiles = chr_tiles(overlay[8],overlay[10]*256,96)
    heads,bodies,fire = egg_corridor.twin_art()
    for i,h in enumerate(heads):
        for k,b in enumerate(bodies):
            whole = b.copy(); whole[h.max(2) > 0] = h[h.max(2) > 0]
            check('Twin Dragons',0x53,0x70+i,k,tiles,palettes(overlay),whole)
    # Stages 13-15: the actors
    for stage,(bank,page,pal) in doctor_actors.SETS.items():
        tiles = chr_tiles(bank,page*256,96)
        for animation,_,pictures in doctor_actors.actor_art(stage):
            for k,(rgb,anchor) in enumerate(pictures):
                check(f'Stage {stage}',0x5D,animation,k,tiles,palettes(pal),rgb,anchor)
    # The Red Ogre
    overlay = at(41,0xBD27,13); art = doctor_fortress.ogre_art()
    paged('OGRE',0x53,palettes(overlay),[(0x75,0,art[0],17),(0x75,1,art[1],17),*((0x75+i,0,art[i],17 if i < 5 else 21) for i in range(1,8)),
                                         *((0x7E,i,art[8+i],None) for i in range(3))])
    # The Doctor
    first,second = doctor_boss.art()
    overlay = at(41,0xBD66,8)
    paged('DOCTOR1',0x57,palettes(overlay),[(0x50+i,0,a,None) for i,a in first.items() if i != 22],back=0x66)
    paged('DOCTOR2',0x57,palettes(at(0x4F,0xB9F8,8)),[(0x50+i,0,a,None) for i,a in second.items() if i != 27],back=0x66)
    # Ballos
    first,second = ballos_sprites.art()
    pal = palettes(at(41,0xB8D8,8))
    seqs = [(a,k,f) for a,(_,seq) in ballos_sprites.ANIMATIONS.items() for k,f in enumerate(seq)]
    paged('BALLOS1',0x4A,pal,[(a,k,first[f],None) for a,k,f in seqs if f < 16])
    code = at(0x79,0xAD00,0x300)
    k = code.find(bytes([0x0F,0x16,0x22,0x00,0x0F])); assert k > 0
    stone,wounds = palettes(code[k:k+8]),palettes(code[k+8:k+12]+code[k+4:k+8])
    wounded = ballos_sprites.P2_PAGES[1]
    for group,pal in ((lambda f: f not in wounded,stone),(lambda f: f in wounded,wounds)):
        paged('BALLOS2',0x4A,pal,[(a,k,second[f],None) for a,k,f in seqs if f >= 16 and group(f)])

    for name,values in worst.items():
        print(f'{name}: {len(values)//2} poses, worst colour error {max(v[0] for v in values):.1f}, '
              f'at most {max(v[1] for v in values)} sprites on a line, {max(v[2] for v in values)} in all')
    if png:
        from PIL import Image
        cells = [np.concatenate([a[8:72,8:72],b[8:72,8:72]],1) for _,a,b in rows]
        cells += [cells[0]*0]*(-len(cells) % 8)
        Image.fromarray(np.concatenate([np.concatenate(cells[i:i+8],1) for i in range(0,len(cells),8)])).resize((2048*3//2,len(cells)//8*64*3),0).save(png)
    print('boss pages: OK')


if __name__ == '__main__':
    main()
