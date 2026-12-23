"""Pack the CSE2 ending island into MM4's fortress intermission page 2."""
from pathlib import Path
from PIL import Image
import numpy as np
from misery_stage import encode
from nes_palette import NES


def build_map(emit, rom):
    sheet = Image.open(Path('CSE2/game_english/data/Npc/NpcIsland.pbm')).convert('RGB')
    canvas = Image.new('RGB', (256, 256), (37, 70, 128))
    canvas.paste(sheet.crop((0, 0, 160, 16)).resize((256, 32), 0), (0, 12))
    canvas.paste(sheet.crop((0, 24, 160, 80)).resize((256, 56), 0), (0, 184))
    island = sheet.crop((160, 0, 196, 24)).resize((252, 168), 0)
    canvas.paste(island, (2, 40), island.convert('L').point(lambda v: 255 if v else 0))
    palettes = [[15, 0x11, 0x22, 0x32], [15, 0x11, 1, 0x22],
                [15, 0x11, 1, 0x1A], [15, 0x11, 1, 0x13]]
    # Keep the native route animation, including the flash and sprite palettes.
    for address in (0x880E, 0x882E):
        emit(0x39, address, sum(palettes, []))
        emit(0x39, address+29, [0x30])
    colors = np.array(NES)[palettes]
    image = np.array(canvas, int)
    image[(image == [37,70,128]).all(2)] = NES[0x11]
    image[(image == [12,53,107]).all(2)] = NES[1]
    image[(image == [109,99,148]).all(2)] = NES[0x22]
    image[(image == [73,79,128]).all(2)] = NES[0x13]
    image[(image == [38,60,109]).all(2)] = NES[1]
    patterns, metas, blocks, layout = {}, {}, {}, []
    stage = rom[0x32*8192:0x33*8192]
    shared = set(stage[0x900:0x980])
    used = {m for b in shared for m in stage[1280+4*b:1284+4*b]}
    free = iter(sorted(set(range(256))-used))
    for y in range(0,256,32):
        for x in range(0,256,32):
            block = []
            for dy, dx in ((0,0),(0,16),(16,0),(16,16)):
                rgb = image[y+dy:y+dy+16,x+dx:x+dx+16]
                dist = ((rgb[:,:,None,None,:]-colors)**2).sum(4)
                p = dist.min(3).sum((0,1)).argmin()
                pix = dist[:,:,p].argmin(2)
                tiles = []
                for j,i in ((0,0),(0,8),(8,0),(8,8)):
                    tile = encode(pix[j:j+8,i:i+8])
                    tiles.append(patterns.setdefault(tile,len(patterns)))
                key = (*tiles, int(p))
                if key not in metas:
                    metas[key] = next(free)
                block.append(metas[key])
            layout.append(blocks.setdefault(tuple(block),max(shared)+1+len(blocks)))
    assert len(patterns)<=256 and max(layout)<256
    emit(0x19,0xB000,b''.join(patterns))
    for meta,idx in metas.items():
        for i,v in enumerate(meta):
            emit(0x32,0xA000+256*i+idx,[v])
    for block,idx in blocks.items():
        emit(0x32,0xA500+4*idx,block)
    emit(0x32,0xA980,layout)
