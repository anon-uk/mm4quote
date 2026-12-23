"""Doctor stages: NES palettes and the source shades each colour stands for.

Each sheet has about 16 colours. A palette is three NES colours, each with the source shades it replaces; a tile takes the
palette whose shades are nearest to its own (CIELAB), a pixel the slot of its nearest shade. Matching plain RGB distance
against the NES colours turned khaki metal grey and navy rock bright blue. NES colours were chosen against Mesen's palette.
"""
import numpy as np
from nes_palette import lab


class Palette:
    """'08=2d2515,5a4625 18=... 37=...': slots 1-3 in order; '0=...' lists source shades drawn in black (slot 0)."""
    def __init__(self, text):
        self.codes, slots, shades = [], [], []
        for part in text.split():
            code, colors = part.split('=')
            if code != '0':
                self.codes.append(int(code,16))
            for c in filter(None,colors.split(',')):
                slots.append(0 if code == '0' else len(self.codes))
                shades.append([int(c[i:i+2],16) for i in (0,2,4)])
        assert len(self.codes) == 3, text
        self.slots, self.shades = np.array(slots), lab(shades) if shades else None
        self.hex = ''.join(f'{c:02X}' for c in self.codes)
        self.nes = [15,*self.codes]

    def match(self, rgb):
        """(error over the pixels that are not black, slot of every pixel; black stays 0)"""
        mask = np.asarray(rgb).max(axis=2) > 0
        d = ((lab(rgb)[:,:,None]-self.shades)**2).sum(axis=3)
        return d.min(axis=2)[mask].sum(), np.where(mask, self.slots[d.argmin(axis=2)], 0).astype('u1')


def best(palettes, rgb, options):
    """(palette number, slots) of the nearest palette among options"""
    found = [(palettes[p].match(rgb),p) for p in options]
    (_,pixels),p = min(found, key=lambda f: f[0][0])
    return p, pixels


# Background: terrain, detail, backdrop, hazards. Slot 1 of the backdrop's palette is the relief behind the rooms
# (Egg Corridor and Last Cave: palette 2, Sanctuary: palette 0). The Balcony's 2 and 3 are its sky (doctor_fortress.py).
BACKGROUND = {
    12: ('0=000010 08=2d2515,5a4625 18=857246 37=b09e67,dcca88',
         '0=000010 00=355246,577065,798e84 10=9caca3,becac2 20=deeae1',
         '08= 00= 10=',
         '07=5a4625 16=ff3a0c 37=b09e67,dcca88,deeae1'),
    13: ('0=08102b,000019 01=10203e 0C=183151,204164 00=295276',
         '0=000019 0C=3f5a67,204164 00=7e8794 10=bdb5c1',
         '08= 0C= 00=',
         '0=08102b,183151 06=900000 16=ff0000 27='),
    14: ('0=000010,0c2046 0C=364866,606f86 10=8a97a6,b4bec6 20=dee6e6',
         '0=000010 2D=3e4646 18=737356,a9a067,52ad52 38=ccc98a,eff3ad',
         '00= 10= 38=', '2D= 00= 10='),
    15: ('0=000010 07=4a2519,853d21 17=c15529,d57936 27=ea9d44,ffc152',
         '0=000010 07=523e42 00=7c6e54,a88d69 37=d3ab7e,ffffff',
         '06=853d21 16=ff1d00 37=ffc152,ffffff', '00= 10= 30='),
}
BACKGROUND = {stage: [Palette(p) for p in texts] for stage,texts in BACKGROUND.items()}

# Layered sprites (layered_sprites.py): palettes 2 and 3 as three NES colours each, besides black, white and cream, which
# palette 1 always has. pin = source shades whose nearest NES colour is not the one wanted. The energy bar uses palette 2.
def layered(two, three, pins, clear=True):
    from layered_sprites import Colours
    pin = {shade: int(code,16) for part in pins.split() for code,shades in [part.split('=')] for shade in shades.split(',')}
    return Colours(two,three,pin,clear)


BALLOS_P1 = layered((0x07,0x17,0x22),(0x16,0x1A,0x27),'07=9c523e')
# The stone head: navy shadow in dark grey, dull brown in grey; phase 4 has wounds where the teeth and eye had blue.
STONE = ('2D=251d42,191331,332845,3a2e46,27202d,403447,130f29,0c0a21 00=4e3f4a,694d44,604846')
BALLOS_P2 = layered((0x16,0x22,0x00),(0x2D,0x17,0x27),STONE)
BALLOS_P4 = layered((0x16,0x06,0x00),(0x2D,0x17,0x27),STONE)
# The Doctor; black is drawn (the Balcony is grey)
SUIT = '17=b77862 06=954331,720f00,840000,9c0c04 37=daad94 10=cca5aa 00=996172 05=671d3a 0F=2d0000 16=ff0000'
DOCTOR = [layered((0x16,0x06,0x00),(0x05,0x10,0x17),SUIT,False), layered((0x05,0x00,0x10),(0x06,0x16,0x17),SUIT,False)]
# Egg Corridor: teal beasts and critters; olive and yellow for the bombs, spikes; red mouths, tips and flames.
EGGS = layered((0x0C,0x1C,0x2B),(0x16,0x18,0x38),
    '1C=256b63,356b5f 2B=3abd9c 18=5a4625,857246 0F=2d2515 38=b09e67,bfc556,ffff5f 37=808080,bfb7a2,feefc5 '
    '16=800000,840000,a93a00,f36b6b,ff3a0c,ff4200 30=90a0f3')
TWINS = layered((0x07,0x17,0x00),(0x06,0x27,0x2A),
    '17=a98467 07=845246,673531 00=738488,4a4e63 37=c1bda9 06=881900,ff0000 27=fb6b00,f36b6b 2A=6bff00 0F=150410 30=fffff3')
OGRE = layered((0x06,0x16,0x26),(0x0C,0x1C,0x00),'16=e22900 06=881d10 0C=002d31 1C=296f5a 0F=000010 30=fffbe6 37=94908c')
ACTORS = {
    13: layered((0x06,0x16,0x27),(0x00,0x10,0x2D),'16=e22900,ff0000 06=881d10,840000'),
    14: layered((0x0B,0x10,0x30),(0x06,0x16,0x37),'37=a9946f,c5b79f 0B=0c422d,5a6b4e 16=fb3a52,ad2329 06=5f0c00 0F=00250c'),
    15: layered((0x17,0x27,0x38),(0x16,0x22,0x00),'38=ffde00 17=98523a,d57936,c15529 27=e6985a,ea9d44 22=848cca 37=ffc152 00=42293a,675567'),
}
