"""Make a source-derived NES-colour boss motion mockup, not emulator footage.
Usage: python3 -I tools/shovel_motion_preview.py SOURCE.png OUTPUT.gif
Does not modify ROM/build inputs; source and outputs belong in ignored build/.
"""
import argparse
import sys
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shovel_preview import convert, CELLS

FLOOR=192
COLORS=[(0,0,0),(0,30,116),(8,76,196),(0,102,120),
        (56,180,204),(236,238,236),(212,136,32)]
BLACK,NAVY,BLUE,TEAL,CYAN,WHITE,ORANGE=COLORS


def drop_ready_pose(sheet):
    # User-selected raised-shovel stance. Only the oversized blade head is
    # reduced; the helmet, horns, body, hands and shaft keep their source scale.
    cell=sheet.crop((2,3142,56,3178)).convert('RGB')
    head=cell.crop((0,0,18,22)).resize((10,12),Image.Resampling.NEAREST)
    cell.paste((0,255,0),(0,0,18,22))
    cell.paste(head,(7,10))       # preserve the connection at the shaft end
    return convert(cell,max_width=None)[0]


def load_poses(sheet):
    poses={n:convert(sheet.crop(box))[0] for n,box in CELLS}
    poses['Drop ready']=drop_ready_pose(sheet)
    # Keep extended shovel reach: compact only the standing/body poses. These
    # attack cells are a motion study; sprite packing remains integration work.
    for name,box in [('Raise',(170,575,224,610)),
                     ('Swing high',(114,575,168,610)),
                     ('Swing',(58,575,112,610)),
                     ('Swing low',(2,575,56,610)),
                     ('Dash stance',(128,104,168,138)),
                     ('Dash ready',(170,104,210,138)),
                     ('Dash',(212,104,252,138))]:
        poses[name]=convert(sheet.crop(box),max_width=None)[0]
    return poses


def build(sheet):
    poses=load_poses(sheet)
    states=[]
    def section(n,label,pose,x0,x1=None,y=None,face=1,hp=28,target=None):
        x1=x0 if x1 is None else x1
        for t in range(n):
            f=t/(n-1) if n>1 else 1
            p=pose(t) if callable(pose) else pose
            states.append(dict(label=label,pose=p,x=round(x0+(x1-x0)*f),
                               y=round(y(t) if y else FLOOR),face=face,hp=hp,target=target))
    walk=lambda t:('Walk A','Stand','Walk B','Stand')[(t//7)%4]
    section(60,'WALK',walk,64,124)
    section(24,'TELL: SHOVEL RAISED','Raise',124)
    section(12,'SHOVEL SWING',lambda t:('Swing high','Swing','Swing low')[min(2,t//4)],124)
    section(30,'RECOVERY - OPEN TO ATTACK','Stand',124)
    def jump(x0,x1,hp=28,label='SHOVEL DROP'):
        def pose(t):return 'Jump' if t<21 else 'Fall' if t<26 else 'Shovel drop'
        # Locked landing point; the descent never homes toward a moving target.
        section(48,label,pose,x0,x1,y=lambda t:FLOOR-64*4*(t/47)*(1-t/47),
                face=1 if x1>x0 else -1,hp=hp,target=x1)
    section(24,'TELL: PREPARE SHOVEL DROP','Drop ready',124,target=192)
    jump(124,192)
    section(36,'LANDING RECOVERY','Stand',192,face=-1)
    section(12,'TELL: LOW DASH STANCE','Dash stance',192,face=-1)
    section(12,'TELL: DASH READY','Dash ready',192,face=-1)
    section(52,'DASH','Dash',192,64,face=-1)
    section(36,'DASH RECOVERY','Stand',64)
    section(24,'LOW HP: TWO SHOVEL DROPS','Drop ready',64,hp=12,target=180)
    jump(64,180,hp=12,label='FIRST DROP - TARGET LOCKED')
    section(12,'BOUNCE: NEXT TARGET','Drop ready',180,hp=12,face=-1,target=64)
    jump(180,64,hp=12,label='SECOND DROP - TARGET LOCKED')
    section(36,'DOUBLE-DROP RECOVERY','Stand',64,hp=12)
    section(36,'LOOP: WALK / SWING / DROP / DASH','Stand',64,hp=12)
    frames=[]
    palette=Image.new('P',(1,1))
    palette.putpalette([c for rgb in COLORS for c in rgb]+[0]*(768-len(COLORS)*3))
    for i,s in enumerate(states):
        if i%3:continue
        im=Image.new('RGB',(256,240),BLACK);d=ImageDraw.Draw(im);d.fontmode='1'
        d.text((8,5),'SHOVEL KNIGHT - MOTION MOCKUP',fill=WHITE)
        d.text((8,18),'HP',fill=WHITE)
        d.rectangle((27,18,140,25),outline=WHITE)
        d.rectangle((29,20,29+round(109*s['hp']/28),23),fill=CYAN)
        # Neutral stage-sized demonstration arena, not a changed MM4 layout.
        d.rectangle((8,35,247,FLOOR-1),outline=BLUE)
        for x in range(8,248,16):
            d.rectangle((x,FLOOR,x+15,FLOOR+15),fill=BLUE,outline=CYAN)
            d.line((x+2,FLOOR+13,x+13,FLOOR+13),fill=NAVY)
        if s['target'] is not None:
            x=s['target'];d.line((x-4,FLOOR-2,x+4,FLOOR-2),fill=ORANGE,width=1)
        sprite=poses[s['pose']]
        if s['face']<0:sprite=ImageOps.mirror(sprite)
        im.paste(sprite,(s['x']-sprite.width//2,s['y']-sprite.height),sprite)
        if 'DASH'==s['label']:
            for k in range(3):
                x=s['x']+s['face']*(-19-k*5)
                d.line((x,FLOOR-2,x+3,FLOOR-2),fill=WHITE)
        d.text((8,211),s['label'],fill=ORANGE if 'TELL' in s['label'] else WHITE)
        d.text((8,225),'ART PREVIEW - NOT EMULATOR FOOTAGE',fill=CYAN)
        im=im.quantize(palette=palette,dither=Image.Dither.NONE)
        frames.append(im.resize((768,720),Image.Resampling.NEAREST))
    return frames,states


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source');ap.add_argument('output');a=ap.parse_args()
    frames,states=build(Image.open(a.source))
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    frames[0].save(out,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=2,optimize=False)
    out.with_suffix('.json').write_text(json.dumps(states,indent=2))
    phases={s['label'] for s in states}
    print(f'{out}: {len(frames)} source frames; {len(frames)*0.05:.2f}s; {len(phases)} phases; {out.stat().st_size} bytes')
    # Contact sheet for review; it is not a performance or collision test.
    ids=[next(i for i,s in enumerate(states) if s['pose']==p)//3
         for p in ('Drop ready','Shovel drop','Jump','Dash stance','Dash ready','Dash')]
    contact=Image.new('RGB',(768,480))
    for n,k in enumerate(ids):contact.paste(frames[k].resize((256,240),Image.Resampling.NEAREST),((n%3)*256,(n//3)*240))
    contact.save(out.with_suffix('.png'))

if __name__=='__main__':main()
