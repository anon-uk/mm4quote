"""Animated-art preview over the approved Plains atlas; no ROM writes.

Use four repeating 8x8 water patterns, leaving irregular fringes and the sky
opening static. Only exact source-pattern matches become animated tiles.
"""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
import plains2chr as P
import plains_art_scenery as S
import plains_build as B
import drill_reskin as D

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--atlas',type=Path,default=Path('build/plains-art/atlas.png'))
parser.add_argument('--out',type=Path,default=Path('build/plains-waterfalls'))
args=parser.parse_args()
OUT=args.out;OUT.mkdir(parents=True,exist_ok=True)
ATLAS=args.atlas
NES=np.array(P.NES,np.uint8)
PAL=NES[[0x0F,0x2C,0x1C,0x0C]]
water_colors={(0,64,88):3,(0,136,148):2,(0,232,228):1}
m=P.load_map()
# This original, unobstructed 16x16 patch repeats throughout the source fall.
source=m[1136:1152,3120:3136]
texture=np.zeros((16,16),np.uint8)
for c,v in water_colors.items():texture[np.all(source==c,axis=2)]=v
assert np.all(texture>0),'water source must not contain black/sky/foreground'

# Semantic masks reproduce the placement in S.cave. The blue/white source sky
# opening is deliberately excluded even when its NES colour equals a water colour.
mask=np.zeros((256,256),bool)
crop=m[1088:1232,2912:3056]
for c in water_colors:mask[32:176,64:208]|=np.all(crop==c,axis=2)
kit=np.array(Image.open(P.KIT).convert('RGBA')).astype(np.int32)
for y in range(0,256,16):
 for x,tx in ((0,0),(16,1),(32,3),(224,6),(240,2)):
  ty=13 if y%32==0 else 14
  q=kit[ty*16:ty*16+16,tx*16:tx*16+16]
  for c in water_colors:
   mask[y:y+16,x:x+16]|=(np.abs(q[:,:,:3]-c).sum(2)<=8)&(q[:,:,3]>0)

atlas=Image.open(ATLAS).convert('RGB')
base=[];locations={}
for sc in range(23):
 x,y=sc%6*260,sc//6*262+20
 rgb=np.array(atlas.crop((x,y,x+256,y+240)))
 base.append(rgb)
 if D.screen_room(sc) not in D.CAVE_ROOMS:continue
 sites=[]
 for y in range(0,240,8):
  for x in range(0,256,8):
   if not mask[y:y+8,x:x+8].all():continue
   q=texture[y%16:y%16+8,x%16:x%16+8]
   if np.array_equal(rgb[y:y+8,x:x+8],PAL[q]):
    sites.append((x,y,(y//8%2)*2+x//8%2))
 locations[sc]=sites
assert all(locations[sc] for sc in locations),'every cave screen should have flowing water'

frames=[];chr_data=bytearray()
for phase in range(8):
 # Positive roll moves the existing ripples downward, 2 pixels per phase.
 tex=np.roll(texture,phase*2,axis=0)
 pats=[tex[y:y+8,x:x+8].tobytes() for y,x in ((0,0),(0,8),(8,0),(8,8))]
 raw=B.chr_bytes(pats);assert len(raw)==64
 chr_data+=raw
 images=[q.copy() for q in base]
 for sc,sites in locations.items():
  allowed=np.zeros((240,256),bool)
  for x,y,pid in sites:
   q=tex[y%16:y%16+8,x%16:x%16+8]
   images[sc][y:y+8,x:x+8]=PAL[q]
   allowed[y:y+8,x:x+8]=True
  assert np.array_equal(images[sc][~allowed],base[sc][~allowed]),(sc,phase,'non-water changed')
  if phase==0:assert np.array_equal(images[sc],base[sc]),(sc,'approved first frame changed')
  assert np.any(images[sc]!=base[sc]) if phase else True
 frames.append(images)
 assert np.array_equal(tex[2:],np.roll(texture,(phase-1)*2,axis=0)[:-2]),'flow direction'
assert np.array_equal(np.roll(texture,16,axis=0),texture),'loop closure'
assert len(chr_data)==512
(OUT/'waterfall_chr.bin').write_bytes(chr_data)

# All GIF frames share one palette; stationary scenery must not flicker through
# independent palette quantization. Encode and decode to check the final artifact.
def gif(path,images):
 colors=sorted(set(tuple(int(v) for v in c) for im in images for c in np.unique(np.array(im).reshape(-1,3),axis=0)))
 assert len(colors)<=256
 flat=[v for c in colors for v in c];palette=flat+[0]*(768-len(flat))
 color_codes=np.array([(r<<16)|(g<<8)|b for r,g,b in colors],np.uint32)
 indexed=[]
 for im in images:
  rgb=np.array(im,dtype=np.uint32)
  codes=(rgb[:,:,0]<<16)|(rgb[:,:,1]<<8)|rgb[:,:,2]
  indices=np.searchsorted(color_codes,codes).astype(np.uint8)
  frame=Image.frombytes('P',im.size,indices.tobytes());frame.putpalette(palette)
  indexed.append(frame)
 duration=[80,80,90,80,80,90,80,80] # approximately five 60-Hz game frames per phase
 indexed[0].save(path,save_all=True,append_images=indexed[1:],duration=duration,loop=0,disposal=1,optimize=False)
 with Image.open(path) as check:
  assert check.n_frames==8
  for i,want in enumerate(images):
   check.seek(i);assert np.array_equal(np.array(check.convert('RGB')),np.array(want)),(path,i,'GIF changed colours')

for sc in locations:
 ims=[Image.fromarray(f[sc]).resize((512,480),Image.Resampling.NEAREST) for f in frames]
 gif(OUT/f'screen-{sc:02}.gif',ims)

review=[]
for i,f in enumerate(frames):
 board=Image.new('RGB',(1024,514),'#171a20');draw=ImageDraw.Draw(board)
 for col,sc in enumerate((5,8)):
  draw.text((col*512+8,8),f'Cave screen {sc}: downward-flowing background water',fill='white')
  board.paste(Image.fromarray(f[sc]).resize((512,480),Image.Resampling.NEAREST),(col*512,30))
 review.append(board)
gif(OUT/'animated-preview.gif',review)
review[0].save(OUT/'still.png')
# Contact sheet exposes the motion for clients that only display a GIF's first frame.
sheet=Image.new('RGB',(4*256,2*260),'#171a20');draw=ImageDraw.Draw(sheet)
for i,f in enumerate(frames):
 x,y=i%4*256,i//4*260;draw.text((x+5,y+3),f'Phase {i+1}',fill='white');sheet.paste(Image.fromarray(f[5]),(x,y+20))
sheet.save(OUT/'phases.png')
report={'snapshot':str(ATLAS),'snapshot_sha256':hashlib.sha256(ATLAS.read_bytes()).hexdigest(),
 'phase_count':8,'game_frames_per_phase':5,'pixels_down_per_phase':2,
 'animated_patterns':4,'chr_bytes_per_phase':64,'chr_total_bytes':len(chr_data),
 'animated_tiles_per_screen':{str(k):len(v) for k,v in locations.items()},
 'tile_locations':locations,'source_patch':[3120,1136,3136,1152],
 'checks':['phase zero equals approved art','only waterfall tiles change','downward flow','seamless loop','GIF round-trip exact colours'],
 'status':'Art preview and CHR-frame data only; not integrated into game code/ROM.'}
(OUT/'animation.json').write_text(json.dumps(report,indent=2)+'\n')
(OUT/'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>Background waterfalls</title>
<style>body{background:#171a20;color:#eee;font:17px system-ui;margin:2em auto;max-width:1100px}img{max-width:100%;image-rendering:pixelated}a{color:#9cf}</style>
<h1>Background waterfalls — animated art preview</h1><p>Downward flow inside the approved cave art. This is not an emulator recording.</p>
<img src="animated-preview.gif" alt="Animated waterfalls in two cave sections"><p><a href="animation.json">Animation data and checks</a></p>''')
print('PASS: approved first frame, fixed scenery/openings/foreground, downward loop, exact GIF colours')
print('Waterfall tiles by screen:',{k:len(v) for k,v in locations.items()})
print('8 phases, four CHR patterns, 64 bytes per phase; ROM unchanged.')
print(OUT/'animated-preview.gif')
