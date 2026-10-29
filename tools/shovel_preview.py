"""Review-only NES colour study; does not change ROM/build inputs.
Usage: python3 -I tools/shovel_preview.py SOURCE.png OUTPUT.png
The user-supplied sheet and generated previews stay in ignored build/.
Each 8x8 sprite selects one of two 3-colour palettes, without overlay sprites.
"""
import argparse
from PIL import Image, ImageDraw

TRANSPARENT = {(0,255,0),(0,128,128)}
PALETTES = [((0,0,0),(0,102,120),(56,180,204)),
            ((0,0,0),(236,238,236),(212,136,32))]
NES_CODES = ('$0F','$1C','$2C'), ('$0F','$30','$27')
CELLS = [('Stand',(2,2,36,34)),('Walk A',(2,104,42,138)),
         ('Walk B',(44,104,84,138)),('Jump',(2,508,25,537)),
         ('Shovel drop',(2,539,26,572))]


def distance(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def convert(cell):
    src = cell.convert('RGB')
    mask=Image.new('1',src.size)
    mask.putdata([src.getpixel((x,y)) not in TRANSPARENT for y in range(src.height) for x in range(src.width)])
    src=src.crop(mask.getbbox())
    if src.width>32:
        src=src.resize((32,src.height),Image.Resampling.NEAREST)
    out = Image.new('RGBA',src.size)
    pieces = []
    for ty in range(0,src.height,8):
        for tx in range(0,src.width,8):
            pts = [(x,y,src.getpixel((x,y)))
                   for y in range(ty,min(ty+8,src.height))
                   for x in range(tx,min(tx+8,src.width))
                   if src.getpixel((x,y)) not in TRANSPARENT]
            if not pts: continue
            pal = min(range(2),key=lambda p:sum(min(distance(c,k) for k in PALETTES[p]) for x,y,c in pts))
            pieces.append((tx,ty,pal))
            for x,y,c in pts:
                k=min(PALETTES[pal],key=lambda k:distance(c,k))
                out.putpixel((x,y),k+(255,))
    peak=max(sum(ty<=y<ty+8 for tx,ty,pal in pieces) for y in range(src.height))
    return out,peak,len(pieces)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source');ap.add_argument('output');a=ap.parse_args()
    sheet=Image.open(a.source)
    canvas=Image.new('RGB',(850,300),(32,38,52));d=ImageDraw.Draw(canvas)
    d.text((14,10),'Shovel Knight - NES colour study (5x; source-derived, no ROM changes)',fill='white')
    for i,(name,box) in enumerate(CELLS):
        frame,peak,count=convert(sheet.crop(box))
        canvas.paste(frame.resize((frame.width*5,frame.height*5),Image.Resampling.NEAREST),(i*170+5,54),frame.resize((frame.width*5,frame.height*5),Image.Resampling.NEAREST))
        d.text((i*170+6,32),name,fill='white')
        d.text((i*170+6,233),f'{count} pieces; peak {peak}/row',fill='white')
        print(name, 'size',frame.size,'pieces',count,'peak',peak)
    for i,pal in enumerate(PALETTES):
        d.text((14+i*400,266),'Palette '+str(i)+': '+' / '.join(NES_CODES[i]),fill='white')
        for j,c in enumerate(pal):d.rectangle((280+i*400+j*20,265,296+i*400+j*20,282),fill=c)
    canvas.save(a.output)

if __name__=='__main__':main()
