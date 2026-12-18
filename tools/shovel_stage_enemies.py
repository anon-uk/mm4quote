"""Build Plains actors: always refresh spawns; regenerate art only with its ZIP."""
import os,sys,json,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shovel_enemy_sprites import convert,PALETTES
from misery2chr import chr_tile
import drill_reskin as D
import numpy as np
OUT=Path('hack/gen/shovel_enemies.asm')
IDS={'beeto':0x8A,'blorb':0x8B,'divedrake':0x8C,'boneclang':0x8E}
# Map IDs, not runtime object types. Only real C1 pickups and the B8 boss
# entrance survive. 5C/6B/72 are hostile objects8E/A1/B0, not pickups.
PRESERVED_MAP_IDS=frozenset((0x56,0x5A,0x7C,0x79))
# (2026-12-17, user: placement should "match the real Plains") by habitat, as on the source
# map: Beetos in twos on the open fields, Divedrakes over open sky from mid-stage on (variant
# 0 across, 1 up/down, 2 follower), Blorbs and Boneclangs in the caves.
PLAN={1:['beeto','beeto'],3:['beeto','beeto'],4:['beeto','beeto'],
      5:['blorb','blorb'],6:['blorb'],7:['blorb','boneclang'],8:[],                     # the spike-pit gauntlet: a hit there is a fall
      9:['boneclang','blorb'],
      12:['beeto','beeto'],13:['beeto'],14:['beeto'],15:['beeto','beeto'],16:['beeto'],
      17:['beeto'],18:['beeto','beeto'],19:['beeto']}
DRAKE_VARIANT={12:0,13:1,14:2,16:0,17:2,19:1}

def pack_frame(tiles,frame,patterns,cache,shift=(0,0)):
 """Reuse exact patterns across shifted grids without increasing row pressure."""
 pixels={}
 for piece in frame['pieces']:
  tile=tiles[piece['tile']]
  for y in range(8):
   for x in range(8):
    value=(tile[y]>>(7-x)&1)|((tile[y+8]>>(7-x)&1)<<1)
    if value:pixels[piece['x']+x+shift[0],piece['y']+y+shift[1]]=value
 def peak(coords):
  return max(sum(dy<=y<dy+8 for dx,dy in coords) for y in range(-64,64))
 limit=peak([(p['x']+shift[0],p['y']+shift[1]) for p in frame['pieces']])
 choices=[]
 for oy in range(8):
  for ox in range(8):
   coords=sorted({(ox+(x-ox)//8*8,oy+(y-oy)//8*8) for x,y in pixels},key=lambda p:(p[1],p[0]))
   row_peak=peak(coords)
   if row_peak>limit:continue
   raw=[chr_tile([[pixels.get((dx+x,dy+y),0) for x in range(8)] for y in range(8)]) for dx,dy in coords]
   choices.append((len(set(raw)-cache.keys()),len(coords),row_peak,oy,ox,coords,raw))
 *_,coords,raw=min(choices,key=lambda c:c[:5])
 packed=[]
 for (dx,dy),tile in zip(coords,raw):
  if tile not in cache:cache[tile]=len(patterns);patterns.append(tile)
  packed.append((0xA0+cache[tile],dy,dx))
 return packed

def placements():
 b=D.vanilla();records=[]
 for i in range(128):
  e=tuple(b[a+i] for a in (0x1100,0x1180,0x1200,0x1280))
  if e[0]==255:break
  if e[3] in PRESERVED_MAP_IDS:records.append(e)
 for sc,names in PLAN.items():
  mt,co=D.vanilla_grid(b,sc);g=D.classify(mt,co,D.screen_room(sc) not in D.CAVE_ROOMS)
  candidates=[(y,x) for y in range(4,14) for x in range(3,13)
              if all(g[y,x+d] in '#B' and g[y-1,x+d]=='.' and g[y-2,x+d]=='.' for d in (-1,0,1))]
  taken=[]
  for name in names:
   free=[q for q in candidates if all(abs(q[1]-t[1])>=5 or abs(q[0]-t[0])>=3 for t in taken)]
   if not free:break
   y,x=min(free,key=lambda q:abs(q[1]-(9 if not taken else 4 if taken[0][1]>=8 else 13))+abs(q[0]-10)*.2)
   taken.append((y,x))
   records.append((sc,x*16+8,y*16-(16 if name=='boneclang' else 8),IDS[name]))
  if sc in DRAKE_VARIANT:
   air=[(y,x) for y in range(4,8) for x in range(5,12) if all(g[y+dy,x+dx]=='.' for dy in (-1,0,1) for dx in (-1,0,1))]
   if air:
    y,x=air[len(air)//2];records.append((sc,x*16+8+DRAKE_VARIANT[sc],y*16+8,IDS['divedrake']))
 return sorted(records)

def placement_asm():
 """Independent of source art: replace all four arrays and every spawn index."""
 records=placements()
 assert len(records)<=128
 lines=['org $B100']
 def db(values):
  for i in range(0,len(values),16):
   lines.append('  db '+','.join(f'${v&255:02X}' for v in values[i:i+16]))
 for k in range(4):db([e[k] for e in records]+[255]*(128-len(records)))
 lines.append('org $B300')
 db([sum(e[0]<sc for e in records) for sc in range(48)])
 return '\n'.join(lines)+'\n'

def refresh_placements():
 # This generated section is the final section in bank22. Retain all committed
 # CHR/poses/palettes when the untracked source ZIP is unavailable.
 text=OUT.read_text()
 marker='org $B100\n'
 assert text.count(marker)==1, 'expected one final spawn section'
 prefix,tail=text.split(marker)
 assert 'org $B300\n' in tail and 'bank $' not in tail
 OUT.write_text(prefix+placement_asm())
 print(len(placements()),'stage records (placements regenerated without source art)')

def build(source):
 sprites={};alltiles={};sid=0x20
 with zipfile.ZipFile(source) as z:
  for name in IDS:
   file=next(n for n in z.namelist() if not n.startswith('__MACOSX/') and name in n.lower() and n.endswith('.png'))
   tiles,frames,_=convert(z.read(file),name);sprites[name]=(tiles,frames)
 selected={'blorb':[0,1,2,3],'beeto':[0,1,2],'divedrake':[0,1,2,6],'boneclang':[1,2,7,9,10]}
 maps={};frame_ids={};sets={}
 for group,names in [('out',('blorb','beeto','divedrake')),('cave',('blorb','boneclang'))]:
  cache={};data=[]
  for name in names:
   tiles,frames=sprites[name]
   for index in selected[name]:
    if (name,index) not in frame_ids:frame_ids[name,index]=sid;sid+=1
    # Attack cells are48x37, with the body eight pixels right of their centre.
    # Keep its root/feet aligned with the32x32 walk cell instead of recentering.
    shift=(-8,-3) if name=='boneclang' and index in (9,10) else (0,0)
    pieces=[(tile,3 if name in ('blorb','divedrake') else 2,y,x)
            for tile,y,x in pack_frame(tiles,frames[index],data,cache,shift)]
    key=frame_ids[name,index]
    if key in maps:assert maps[key]==pieces,'shared Blorb CHR must have same slots'
    maps[key]=pieces
  assert len(data)<=96,(group,len(data));sets[group]=b''.join(data)+bytes((96-len(data))*16)
  print(group,len(data),'enemy patterns')
 L=['; generated by tools/shovel_stage_enemies.py; source ZIP not committed']
 def db(values):
  for i in range(0,len(values),16):L.append('  db '+','.join(f'${v&255:02X}' for v in values[i:i+16]))
 L+=['bank $60','org $8000'];db(list(sets['out']));L+=['org $9000'];db(list(sets['cave']))
 L+=['bank $5D','org $A800'];data=[];ptr=[]
 def put(lo,hi,i,values):ptr.append((lo+i,hi+i,0xA800+len(data)));data.extend(values)
 for sid,pcs in maps.items():
  put(0xBC00,0xBD00,sid*2,[v for t,p,y,x in pcs for v in (y,x)])
  put(0xBC00,0xBD00,sid*2+1,[v for t,p,y,x in pcs for v in (y,-x-8)])
  put(0xB800,0xBA00,sid,[len(pcs)-1,sid*2]+[v for t,p,y,x in pcs for v in (t,p)])
 anims={0x20:(6,'beeto',[0,1,2,1]),0x21:(8,'blorb',[0,1,2,3]),0x22:(8,'boneclang',[1,2]),0x23:(5,'blorb',[2,3]),0x24:(255,'boneclang',[10]),0x25:(255,'boneclang',[7]),0x26:(255,'boneclang',[9]),0x30:(5,'divedrake',[0,1,2]),0x31:(255,'divedrake',[6])}
 for aid,(dur,name,indices) in anims.items():put(0xBE00,0xBF00,aid,[len(indices)-1,dur]+[frame_ids[name,i] for i in indices])
 assert 0xA800+len(data)<0xB800;db(data)
 for lo,hi,a in ptr:L += [f'org ${lo:04X}',f'  db ${a&255:02X}',f'org ${hi:04X}',f'  db ${a>>8:02X}']
 red=[15,*PALETTES['beeto'],15,*PALETTES['blorb']];bone=[15,*PALETTES['boneclang'],15,*PALETTES['blorb']]
 L+=['bank $29','org $B85D','  db $E0,$F0','org $B8BD','  db $B7,$B7','org $B7E0'];db(red+[0x60,96,0x80,0x1A,255]);L+=['org $B7F0'];db(bone+[0x60,96,0x90,0x1A,255])
 L+=['bank $28','org $B922'];db(red);L+=['org $B932'];db([4,1,0x93,0x19,0x60,6,0x80,0x1A,255]);L+=['org $BC55'];db(red+[0x60,6,0x80,0x1A,255])
 L+=['bank $22','org $B560'];db([0x5E if r in D.CAVE_ROOMS else D.vanilla()[0x1560+r] if r==9 else 0x5D for r in range(16)])
 OUT.write_text('\n'.join(L)+'\n'+placement_asm());print(len(placements()),'stage records')

EXTRA=Path('hack/gen/shovel_enemies_extra.asm')
FLIP_FRAMES={0x24:0x30,0x25:0x31,0x26:0x32}   # Beeto walk frames -> upside down
FLIP_ANIM=0x27                                  # flipped Beeto tumbling (Shovel Knight's hit reaction)
EXTRA_DATA=0xAC10                               # free bank $5D space after the Plains poses

def bank5d_image(text):
 """Bytes the committed generated file places in bank $5D (address -> value)."""
 image={};bank=None;pc=None
 for line in text.splitlines():
  s=line.split(';')[0].strip()
  if s.startswith('bank '):bank=int(s[6:],16);continue
  if s.startswith('org '):pc=int(s[5:],16);continue
  if bank==0x5D and s.startswith('db '):
   for v in s[3:].split(','):image[pc]=int(v.strip()[1:],16);pc+=1
 return image

def flip_extras():
 """Vertically flipped Beeto frames, derived from the committed CHR metadata
 (no source art needed): same tiles with OAM V-flip, rows mirrored in the box."""
 img=bank5d_image(OUT.read_text());get=lambda a:img[a]
 L=['; generated by tools/shovel_stage_enemies.py from shovel_enemies.asm: upside-down Beeto','bank $5D'];data=[];ptr=[]
 for src,dst in FLIP_FRAMES.items():
  p=get(0xBA00+src)<<8|get(0xB800+src);n=get(p)+1;pos=get(p+1)
  pieces=[(get(p+2+2*k),get(p+3+2*k)) for k in range(n)]
  newpos=0x60+(dst-0x30)*2
  for face in (0,1):
   q=get(0xBD00+pos+face)<<8|get(0xBC00+pos+face)
   yx=[(get(q+2*k),get(q+2*k+1)) for k in range(n)]
   ys=[(y^0x80)-0x80 for y,x in yx];lo,hi=min(ys),max(ys)
   vals=[v for (y,x),sy in zip(yx,ys) for v in ((lo+hi-sy)&255,x)]
   ptr.append((0xBC00+newpos+face,0xBD00+newpos+face,EXTRA_DATA+len(data)));data+=vals
  ptr.append((0xB800+dst,0xBA00+dst,EXTRA_DATA+len(data)))
  data+=[n-1,newpos]+[v for t,a in pieces for v in (t,a|0x80)]
 ptr.append((0xBE00+FLIP_ANIM,0xBF00+FLIP_ANIM,EXTRA_DATA+len(data)));data+=[2,4,0x30,0x31,0x32]
 assert EXTRA_DATA>max(a for a in img if a<0xB800) and EXTRA_DATA+len(data)<0xB800
 for a,_,_ in ptr:assert a not in img,hex(a)
 L.append(f'org ${EXTRA_DATA:04X}')
 for i in range(0,len(data),16):L.append('  db '+','.join(f'${v&255:02X}' for v in data[i:i+16]))
 for lo,hi,a in ptr:L+=[f'org ${lo:04X}',f'  db ${a&255:02X}',f'org ${hi:04X}',f'  db ${a>>8:02X}']
 EXTRA.write_text('\n'.join(L)+'\n')

if __name__=='__main__':
 source=os.environ.get('SHOVEL_ENEMY_ZIP')
 if source:build(source)
 elif not OUT.exists():raise SystemExit('SHOVEL_ENEMY_ZIP is required for first generation')
 else:print('Shovel enemy art: using committed generated data')
 refresh_placements()
 flip_extras()
