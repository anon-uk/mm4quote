"""Reproduce the approved Plains art without emitting assembly or modifying a ROM.

Run from the repository root. Requires the two committed assets/plains references
and build/vanilla.nes. Output includes the atlas consumed by plains_waterfalls.py.
The detailed art is not packed into the runtime stage yet; see PLAINS_SCENERY.md.
"""
import sys, argparse, json, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import drill_reskin as D
import plains_art_scenery as S
import plains_build as B
import plains2chr as P

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out',type=Path,default=Path('build/plains-art'))
args=parser.parse_args()
OUT=args.out
OUT.mkdir(parents=True,exist_ok=True)
PALS = {
 'out': [(0x30,0x3C,0x21),(0x0A,0x1C,0x21),(0x07,0x17,0x27),(0x1A,0x07,0x27)],
 'cave': [(0x2C,0x1C,0x0C),(0x30,0x17,0x0C),(0x30,0x17,0x07),(0x1A,0x07,0x17)]}
NES = np.array(P.NES,np.int32)
kit=P.load_kit(); bank=D.vanilla(); els=S.elements()
old_big,old_teal=S.BIG_X,S.TEAL_X
# Regenerate the exact selected white/pale-cyan/blue cloud image from the
# committed source. No uploaded or ignored intermediate PNG is required.
t=np.array(Image.open(S.KIT).convert('RGBA')).astype(np.int32)
cloud_indices=S.strip(t,0,96,256,S.CLOUD)
cloud_indices=S.scaled(S.scaled(cloud_indices,128,48),256,96)
cloud=NES[np.array([0x21,0x30,0x3C,0x21])[cloud_indices]].astype(np.uint8)


def quant(rgb,pal):
 cols=NES[[0x0F,*pal]]
 return ((rgb.astype(np.int32)[:,:,None]-cols)**2).sum(3).argmin(2).astype(np.uint8)


def source_cell(k,pal):
 rgba=kit[k]
 q=quant(rgba[:,:,:3],pal)
 if pal in ((0x1A,0x07,0x27),(0x1A,0x07,0x17)):
  rgb=rgba[:,:,:3]
  q=np.zeros((16,16),np.uint8)
  green=(rgb[:,:,1]>rgb[:,:,0]+40)&(rgb[:,:,1]>90)
  q[green]=1
  q[(rgb[:,:,0]>40)&(rgb[:,:,0]<120)&(rgb[:,:,1]<90)]=2
  q[(rgb[:,:,0]>120)&(rgb[:,:,1]>70)&(rgb[:,:,1]<170)]=3
 return q,rgba[:,:,3]>0


def scene(room,tower):
 blocked={c for sc in range(*[D.ROOMS[room][0],D.ROOMS[room][1]+1])
          for r,c in zip(*np.where(D.classify(*D.vanilla_grid(bank,sc),True)=='H'))}
 # Keep green pines out of ladder sight lines. Gold ladder bars then share the
 # exact sky/cloud or teal/sky palette of the pixels visible between the bars.
 S.BIG_X = (112,) if 2 in blocked and 13 in blocked else ((64,160) if 13 in blocked else ((112,208) if 2 in blocked else (64,192)))
 S.TEAL_X=(96,)
 rgb=np.array(S.render(*S.compose(els,tower)))
 rgb[:96]=cloud
 rgb[96:112]=NES[0x21]
 return rgb


def dirt(k,pal):
 q,_=source_cell(k,pal)
 return q


screens=[]; ladder_checks=0; spikes_up=spikes_down=0
for sc in range(23):
 room=D.screen_room(sc);tset=D.SETS[room];pals=PALS[tset]
 mt,co=D.vanilla_grid(bank,sc);g=D.classify(mt,co,tset=='out')
 bg=np.zeros((256,256,3),np.uint8)
 if tset=='out':bg[:240]=scene(room,sc%2==0);bg[240:]=bg[224:240]
 else:
  a,pa=S.cave();bg=np.array(S.render(a,pa,B.PALS['cave']))
 img=np.zeros((256,256),np.uint8);pal=np.zeros((16,16),np.uint8)
 solid=lambda r,c: not(0<=r<16 and 0<=c<16) or g[r,c] in '#BDEF'
 for r in range(16):
  for c in range(16):
   sl=(slice(r*16,r*16+16),slice(c*16,c*16+16));ch=g[r,c];rgb=bg[sl]
   if ch=='.':
    p=0 if tset=='cave' or r<7 else 1;q=quant(rgb,pals[p])
   elif ch in '#B':
    top=r>0 and not solid(r-1,c)
    p=3 if top else 2
    patch=(((12,15),(13,15),(12,15),(9,15)),
           ((9,15),(10,15),(16,14),(13,15)),
           ((13,15),(12,15),(10,15),(9,15)),
           ((16,14),(13,15),(9,15),(10,15)))
    ground_key=patch[r%4][c%4]
    q=dirt(ground_key,pals[p])
    if top:
     # Paint actual soil first, then lay the source grass/root silhouette on it.
     # Both the cap and the earth below have identical black/$07/$27 soil colours.
     if not solid(r,c-1):k=(9,14)
     elif not solid(r,c+1):k=(12,14)
     else:k=[(10,14),(11,14),(19,14),(10,14),(20,14),(11,14)][c%6]
     raw=kit[k][:,:,:3]
     green=(raw[:,:,1]>raw[:,:,0]+40)&(raw[:,:,1]>90)
     # Retain the complete source grass cap. Fine blade shadows and taller
     # clumps add detail without replacing the actual turf with scattered weeds.
     q[green]=1
     # Source black pixels bordering roots are shadows, not a solid brown strip.
     neighbor=np.zeros((16,16),bool)
     for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):
      neighbor|=np.roll(np.roll(green,dy,axis=0),dx,axis=1)
     shadows=np.all(raw==0,axis=2)&neighbor
     q[shadows]=0
     # Fine blade separation comes from the original plant's opaque outlines.
     leaf=kit[[(1,15),(2,15),(3,15)][c%3]]
     fine=np.all(leaf[6:12,:,:3]==0,axis=2)&(leaf[6:12,:,3]>0)
     fine[:2]=False
     surface=q[:6]
     surface[(surface==1)&fine]=0
     soil_pixels=~(green|shadows)
     original=NES[[0x0F,*pals[2]]][dirt(ground_key,pals[2])]
     actual=NES[[0x0F,*pals[p]]][q]
     assert np.array_equal(actual[soil_pixels],original[soil_pixels]),(sc,r,c,'soil transition')
    else:
     if not solid(r,c-1):q=dirt((7,14),pals[p])
     if not solid(r,c+1):q=dirt((8,14),pals[p])
     if not solid(r+1,c):q=dirt((6,14),pals[p])
   elif ch=='H':
    p=2 if tset=='cave' else (0 if r<7 else 1)
    q=quant(rgb,pals[p]);bars,opaque=source_cell((5,14),pals[p])
    if tset=='out':
     # Cool metal highlights share the exact cloud/forest palette; the gaps
     # retain all selected cloud shades and the complete backdrop.
     bars=np.where(kit[(5,14)][:,:,0]>120,1 if p==0 else 2,0).astype(np.uint8)
    q[opaque]=bars[opaque]
    # A transparent pixel must retain its actual backdrop colour, not a black fill.
    rendered=NES[[0x0F,*pals[p]]][q]
    assert np.array_equal(rendered[~opaque],rgb[~opaque]),(sc,r,c,'ladder backdrop')
    ladder_checks+=1
   elif ch=='^':
    p=2 if tset=='cave' else 0;q,_=source_cell((22,15),pals[p])
    down=r>0 and solid(r-1,c) and r<15 and not solid(r+1,c)
    if down:q=np.flipud(q);spikes_down+=1
    else:spikes_up+=1
   elif ch in 'DEF':
    # Preserve every native MM4 gate pixel. Only replace the native colours:
    # black, highlight, midtone, shade -> black, tan, medium brown, dark brown.
    p=2
    native=B.door_art()[{'F':0xFD,'E':0xFE,'D':0xFF}[ch]][1]
    q=np.choose(native,[0,3,2,1]).astype(np.uint8)
   else:raise ValueError(ch)
   img[sl]=q;pal[r,c]=p
 screens.append(dict(img=img,pal=pal,coll=g,set=tset))
# Sparse small source tufts sit on exposed grass. They share the existing
# backdrop palette, or a grass palette only over genuinely black cave air.
# This prevents rectangular colour patches behind the blades.
decor_masks=[np.zeros((256,256),bool) for _ in screens]
for sc,scr in enumerate(screens):
 g=scr['coll'];pals=PALS[scr['set']]
 for r in range(1,15):
  for c in range(1,15):
   if g[r,c] not in '#B' or g[r-1,c]!='.' or (c+sc)%2!=1:continue
   above=(slice((r-1)*16,r*16),slice(c*16,(c+1)*16))
   previous=NES[[0x0F,*pals[int(scr['pal'][r-1,c])]]][scr['img'][above]]
   if scr['set']=='out':
    if r-1<7:continue
    p=1
   else:
    if np.any(previous):continue
    p=3
   keys=[(1,15),(2,15),(3,15),(14,13),(15,13)]
   q=quant(previous,pals[p]);mask=np.zeros((16,16),bool)
   for dx in (0,8):
    src=kit[keys[(c+sc+dx//8)%len(keys)]].astype(np.uint8)
    src=np.array(Image.fromarray(src).resize((8,8),Image.Resampling.NEAREST))
    opaque=src[:,:,3]>0
    material=quant(src[:,:,:3],pals[p])
    # A yellow-green source blade is foliage, even if nearest RGB happens to
    # prefer the soil/teal highlight in this palette.
    rgb=src[:,:,:3].astype(np.int32)
    foliage=(rgb[:,:,1]>rgb[:,:,0]+40)&(rgb[:,:,1]>90)
    material[foliage]=1
    local=q[8:16,dx:dx+8];local[opaque]=material[opaque]
    mask[8:16,dx:dx+8]=opaque
   # Transparent pixels retain exactly the prior scenery, including all colours.
   current=NES[[0x0F,*pals[p]]][q]
   assert np.array_equal(current[~mask],previous[~mask]),(sc,r,c,'grass backdrop')
   scr['img'][above]=q;scr['pal'][r-1,c]=p;decor_masks[sc][above]=mask
S.BIG_X,S.TEAL_X=old_big,old_teal

def render(s):return S.render(s['img'][:240],s['pal'][:15],PALS[s['set']])

atlas=Image.new('RGB',(6*260,4*262),'#202329');draw=ImageDraw.Draw(atlas)
for i,s in enumerate(screens):
 x,y=i%6*260,i//6*262;draw.text((x+3,y+3),f'Screen {i} / {s["set"]}',fill='white');atlas.paste(render(s),(x,y+20))
atlas.save(OUT/'atlas.png')
selected=[('Opening: restored turf, blades and matching soil',0),('Cave: white floor spikes, textured ceiling',5),('Ceiling hazards face downward',8),('Ladders show their backdrop',10),('Former brown block section: continuous terrain',18),('Boss corridor: native MM4 gate, brown tint',21)]
board=Image.new('RGB',(1024,3*510),'#171a20');draw=ImageDraw.Draw(board)
for i,(title,sc) in enumerate(selected):
 x,y=i%2*512,i//2*510;draw.text((x+6,y+6),title,fill='white');board.paste(render(screens[sc]).resize((512,480),Image.Resampling.NEAREST),(x,y+26))
board.save(OUT/'review.png')
print('Preview only. ROM and assembly unchanged.')
print('Exact backdrop retained in',ladder_checks,'ladder cells; spikes up/down',spikes_up,spikes_down)
old=B.PALS;B.PALS=PALS
print('Global raw budgets:',B.budgets(screens))
for room,(a,b) in enumerate(D.ROOMS):
 print('room',room,B.budgets(screens[a:b+1]))
B.PALS=old

for rooms in ((0,1,2,5,6),(7,8,9)):
 B.PALS=PALS
 print('outdoor group',rooms,B.budgets([s for i,s in enumerate(screens) if D.screen_room(i) in rooms]))
 B.PALS=old

# Standalone selected-cloud and native-gate comparison for art review.
assert np.array_equal(np.array(render(screens[0]))[:96],cloud)
Image.fromarray(cloud).resize((768,288),Image.Resampling.NEAREST).save(OUT/'clouds.png')
orig_palette=[int(v) for v in bank[0x1590:0x15A0]]
comparison=Image.new('RGB',(384,552),'#171a20');cd=ImageDraw.Draw(comparison)
for i,(title,mt) in enumerate([('Cap ($FD)',0xFD),('Frame ($FE)',0xFE),('Gate ($FF)',0xFF)]):
 p,q=B.door_art()[mt]
 before=NES[np.array(orig_palette)[p*4+q]]
 after=NES[[0x0F,0x07,0x17,0x27]][np.choose(q,[0,3,2,1])]
 y=i*184;cd.text((4,y+3),title,fill='white')
 cd.text((4,y+20),'Normal MM4',fill='white');cd.text((196,y+20),'Brown tint',fill='white')
 comparison.paste(Image.fromarray(before.astype(np.uint8)).resize((144,144),Image.Resampling.NEAREST),(16,y+36))
 comparison.paste(Image.fromarray(after.astype(np.uint8)).resize((144,144),Image.Resampling.NEAREST),(208,y+36))
comparison.save(OUT/'native-gate-colours.png')
print('Selected cloud pixels match exactly; all three native gate patterns retain exact geometry.')

# Save editable indexed art and measured packing requirements for integration.
# These values describe the approved preview, not the current game's CHR sets.
np.savez_compressed(OUT/'art-data.npz',
 images=np.stack([s['img'] for s in screens]),
 palettes=np.stack([s['pal'] for s in screens]),
 collision=np.stack([s['coll'] for s in screens]),
 sets=np.array([s['set'] for s in screens]))
old=B.PALS;B.PALS=PALS
report={'status':'Approved art preview; not packed into game/ROM',
        'screen_count':len(screens),'ladder_cells_checked':ladder_checks,
        'floor_spikes':spikes_up,'ceiling_spikes':spikes_down,
        'palettes':PALS,'budgets':B.budgets(screens),
        'rooms':[{'room':i,'screens':[a,b],'budgets':B.budgets(screens[a:b+1])}
                 for i,(a,b) in enumerate(D.ROOMS)],
        'screen_rgb_sha256':[hashlib.sha256(np.array(render(s)).tobytes()).hexdigest()
                            for s in screens]}
B.PALS=old
(OUT/'art-report.json').write_text(json.dumps(report,indent=2)+'\n')
print('Saved indexed art and packing report:',OUT)
