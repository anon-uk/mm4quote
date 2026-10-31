"""Source-pixel and hardware-budget contracts for Misery's NES sprite packing."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from PIL import Image
import misery2chr as M
T,S=M.build();source=Image.open(M.SHEET).convert('RGB');fails=0

def check(n,v):
 global fails
 print(('PASS ' if v else 'FAIL ')+n);fails+=not v

def raster(pcs):
 out={}
 for tile,p,dy,dx in pcs:
  raw=T[tile-M.TILE0]
  for y in range(8):
   for x in range(8):
    v=(raw[y]>>(7-x)&1)|((raw[y+8]>>(7-x)&1)<<1)
    if v:out[dx+(7-x if p&64 else x),dy+(7-y if p&128 else y)]=(p&3,v)
 return out
for sid in (1,2,3,4):
 x0,y0,x1,y1=M.SPRITES[sid];want={}
 for y in range(y1-y0):
  for x in range(x1-x0):
   rgb=source.getpixel((x0+x,y0+y))
   if rgb==(0,0,0):continue
   want[x-(x1-x0)//2,y-(y1-y0)//2]=M.COL.get(rgb,M.COL[min(M.COL,key=lambda c:sum((a-b)**2 for a,b in zip(c,rgb)))])
 check(f'body pose {sid}: every source pixel/colour preserved',raster(S[sid])==want)
for sid in (1,2):check(f'idle pose {sid} uses at most3 sprites on any row',max(sum(y<=line<y+8 for _,_,y,_ in S[sid]) for line in range(-24,24))<=3)
for sid in (16,17,18):check(f'bat/ring pose {sid}: one8x8 NES sprite',len(S[sid])==1 and len(raster(S[sid]))>8)
check('mirrored flying bat preserves compact pixels',raster(S[19])=={(-x-1,y):v for (x,y),v in raster(S[17]).items()})
check('invisible pose has one real transparent tile',len(S[15])==1 and not raster(S[15]))
check('complete set fits96-tile arena allocation',len(T)<=96)
print('all passed' if not fails else str(fails)+' FAILED');raise SystemExit(bool(fails))
