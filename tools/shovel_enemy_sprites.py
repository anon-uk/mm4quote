"""Inspect/convert the supplied Shovel Knight enemy sheets; no ROM changes.

python3 -I tools/shovel_enemy_sprites.py path/to/Enemy-sprites.zip
Source ZIP/sheets stay outside Git. Outputs are generated under build/.
"""
import argparse,json,zipfile,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from io import BytesIO
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plains2chr import NES
from misery2chr import chr_tile

PALETTES={'beeto':(0x0F,0x16,0x26),'blorb':(0x0F,0x1A,0x2A),
          'divedrake':(0x0F,0x1A,0x2A),'boneclang':(0x0F,0x17,0x37)}

def runs(values):
    start=None
    for i,v in enumerate([*values,False]):
        if v and start is None:start=i
        if not v and start is not None:yield start,i;start=None

def convert(blob,name):
    source=np.array(Image.open(BytesIO(blob)).convert('RGB'),dtype=np.int32)
    occupied=np.any(source!=(0,128,128),axis=2)
    tiles=[];cache={};frames=[];pictures=[]
    for row,(y0,y1) in enumerate(runs(occupied.any(1))):
        for x0,x1 in runs(occupied[y0:y1].any(0)):
            # User selected the green Blorb row; blue and fire are excluded.
            if name=='blorb' and row!=2:continue
            rgb=source[y0:y1,x0:x1]
            if name in ('beeto','boneclang'):rgb=rgb[:,::-1]
            transparent=np.all(rgb==(0,255,0),axis=2)|np.all(rgb==(0,128,128),axis=2)
            colors=np.array([NES[c] for c in PALETTES[name]],np.int32)
            q=(((rgb[:,:,None]-colors)**2).sum(3).argmin(2)+1).astype(np.uint8)
            q[transparent]=0
            h,w=q.shape; padded=np.zeros(((h+7)//8*8,(w+7)//8*8),np.uint8);padded[:h,:w]=q
            pcs=[]
            for y in range(0,padded.shape[0],8):
                for x in range(0,padded.shape[1],8):
                    tile=padded[y:y+8,x:x+8]
                    if not tile.any():continue
                    encoded=chr_tile(tile.tolist())
                    if encoded not in cache:cache[encoded]=len(tiles);tiles.append(encoded)
                    pcs.append({'tile':cache[encoded],'x':x-w//2,'y':y-h//2})
            frame={'source':[x0,y0,x1,y1],'row':row,'size':[w,h],'pieces':pcs}
            frames.append(frame)
            out=np.zeros((h,w,4),np.uint8);out[:,:,:3]=np.array([(0,0,0),*colors.tolist()],np.uint8)[q];out[:,:,3]=np.where(q>0,255,0)
            pictures.append(Image.fromarray(out))
    return tiles,frames,pictures

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('zip',type=Path);p.add_argument('--out',type=Path,default=Path('build/shovel-enemies/nes'));a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    report={};board=Image.new('RGB',(960,4*190),'#171a20');draw=ImageDraw.Draw(board)
    with zipfile.ZipFile(a.zip) as z:
        for row,name in enumerate(PALETTES):
            matches=[n for n in z.namelist() if not n.startswith('__MACOSX/') and n.lower().endswith('.png') and name in n.lower()]
            if len(matches)!=1:raise ValueError(f'Expected exactly one {name} sheet')
            tiles,frames,pics=convert(z.read(matches[0]),name)
            (a.out/(name+'.chr')).write_bytes(b''.join(tiles))
            report[name]={'palette':PALETTES[name],'pattern_count':len(tiles),'frame_count':len(frames),'frames':frames}
            draw.text((12,row*190+8),f'{name}: {len(frames)} source frames / {len(tiles)} unique NES patterns (draft palettes)',fill='white')
            for i,im in enumerate(pics[:6]):
                x=12+i*155;y=row*190+48
                board.paste(im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST),(x,y),im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST))
    board.save(a.out/'sprite-review.png');(a.out/'sprites.json').write_text(json.dumps(report,indent=2)+'\n')
    for name,r in report.items():print(name,r['frame_count'],'frames',r['pattern_count'],'patterns')
    print('Draft sprite conversion only; AI, tile streaming and stage placements are not integrated.')
if __name__=='__main__':main()
