"""Review-only NES colour study; does not change ROM/build inputs.
Usage: python3 -I tools/shovel_preview.py SOURCE.png OUTPUT.png
The user-supplied sheet and generated previews stay in ignored build/.
Five-colour detail study using two NES palettes and masked accent pieces.
Counts include both layers; this is not yet an in-game sprite-budget guarantee.
"""
import argparse
from PIL import Image, ImageDraw

TRANSPARENT = {(0,255,0),(0,128,128)}
PALETTES = [((0,0,0),(0,102,120),(56,180,204)),
            ((0,0,0),(236,238,236),(212,136,32))]
NES_CODES = ('$0F','$1C','$2C'), ('$0F','$30','$27')
CELLS = [('Stand',(2,2,36,34)),('Walk A',(2,104,42,138)),
         ('Walk B',(44,104,84,138)),('Jump',(2,175,33,209)),
         ('Fall',(2,211,37,245)),
         ('Shovel drop',(2,539,26,572))]


def distance(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def convert(cell, max_width=32):
    src = cell.convert('RGB')
    mask=Image.new('1',src.size)
    mask.putdata([src.getpixel((x,y)) not in TRANSPARENT for y in range(src.height) for x in range(src.width)])
    src=src.crop(mask.getbbox())
    if max_width and src.width>max_width:
        src=src.resize((max_width,src.height),Image.Resampling.NEAREST)
    out = Image.new('RGBA',src.size)
    # Preserve defining white visor/shovel highlights instead of letting a whole
    # tile's majority blue or horn colour recolour those pixels. Accent pieces
    # contain only white/orange pixels; blue pieces retain outline and shading.
    layers = [Image.new('L',src.size),Image.new('L',src.size)]
    for y in range(src.height):
        for x in range(src.width):
            c=src.getpixel((x,y))
            if c in TRANSPARENT: continue
            r,g,b=c
            if r>180 and g>180 and b>180:
                pal,index=1,2
            elif r>180 and r>g*1.25 and b<160:
                pal,index=1,3
            elif b>190 and g>140 and r<150:
                pal,index=0,3
            elif g>80 and b>80 and b>r*1.1:
                pal,index=0,2
            elif min(c)>90:
                pal,index=0,2
            else:
                pal,index=0,1
            layers[pal].putpixel((x,y),index)
            out.putpixel((x,y),PALETTES[pal][index-1]+(255,))
    # Search grid alignment per eight-pixel band. A horn tile containing only
    # outline/white/orange can use the accent palette alone, including outline;
    # allocate two masked pieces only where a tile really mixes both palettes.
    def tile_cost(tx,ty):
        ps=set();black=False
        for y in range(max(0,ty),min(ty+8,src.height)):
            for x in range(max(0,tx),min(tx+8,src.width)):
                if layers[1].getpixel((x,y)):ps.add(1)
                v=layers[0].getpixel((x,y))
                if v==1:black=True
                elif v:ps.add(0)
        return len(ps) or int(black)
    candidates=[]
    for yoff in range(8):
        pieces=[]
        for ty in range(-yoff,src.height,8):
            bands=[]
            for xoff in range(8):
                row=[(tx,ty,tile_cost(tx,ty)) for tx in range(-xoff,src.width,8)]
                row=[p for p in row if p[2]]
                bands.append(row)
            pieces+=min(bands,key=lambda row:sum(n for x,y,n in row))
        peak=max(sum(n for tx,ty,n in pieces if ty<=y<ty+8) for y in range(src.height))
        candidates.append((peak,sum(n for x,y,n in pieces)))
    peak,count=min(candidates)
    return out,peak,count


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source');ap.add_argument('output');a=ap.parse_args()
    sheet=Image.open(a.source)
    canvas=Image.new('RGB',(1020,300),(32,38,52));d=ImageDraw.Draw(canvas)
    d.text((14,10),'Shovel Knight - NES detail study (5x; source-derived, two masked layers)',fill='white')
    for i,(name,box) in enumerate(CELLS):
        frame,peak,count=convert(sheet.crop(box))
        canvas.paste(frame.resize((frame.width*5,frame.height*5),Image.Resampling.NEAREST),(i*170+5,54),frame.resize((frame.width*5,frame.height*5),Image.Resampling.NEAREST))
        d.text((i*170+6,32),name,fill='white')
        d.text((i*170+6,233),f'{count} pieces; peak {peak}/row',fill='white')
        print(name, 'size',frame.size,'pieces',count,'peak',peak)
    for i,pal in enumerate(PALETTES):
        d.text((14+i*500,266),'Palette '+str(i)+': '+' / '.join(NES_CODES[i]),fill='white')
        for j,c in enumerate(pal):d.rectangle((280+i*500+j*20,265,296+i*500+j*20,282),fill=c)
    canvas.save(a.output)

if __name__=='__main__':main()
