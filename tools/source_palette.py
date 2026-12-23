"""Doctor stages: NES palettes and the source shades each colour stands for.

Each sheet has about 16 colours. A palette is three NES colours, each with the source shades it replaces; a tile takes the
palette whose shades are nearest to its own (CIELAB), a pixel the slot of its nearest shade. Matching plain RGB distance
against the NES colours turned khaki metal grey and navy rock bright blue. NES colours were chosen against Mesen's palette.
"""
import numpy as np


def lab(rgb):
    c = np.asarray(rgb,float)/255
    c = np.where(c > .04045, ((c+.055)/1.055)**2.4, c/12.92)
    x = c @ np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]).T / np.array([.9505,1,1.089])
    f = np.where(x > .008856, np.cbrt(x), 7.787*x+16/116)
    return np.stack([116*f[...,1]-16, 500*(f[...,0]-f[...,1]), 200*(f[...,1]-f[...,2])], -1)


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

# Sprite palettes 2 and 3. Egg Corridor: teal dragons and critters; yellow beetles, khaki traps and flames.
EGGS = [Palette('0C=044246,000010,800000 1C=256b63,356b5f,3abd9c 30=bfb7a2,feefc5,ff4200'),
        Palette('06=5a4625,2d2515,000010,840000,a93a00,ff0000,ff3a0c,f36b6b 18=808c4e,857246 38=b09e67,ffff5f,dcca88,bfc556,fffff3,90a0f3')]
TWINS = [Palette('17=673531,845246 00=738488,4a4e63 37=a98467,c1bda9'),
         Palette('16=881900,fb6b00,845246 00=738488,4a4e63 37=a98467,c1bda9,ffffff,fffff3')]
# Ballos: the humanoid, then the stone head (gold on brown; eyes, teeth, wounds, bats and spikes).
BALLOS_P1 = [Palette('1A=299400,194e15 22=849cff 30=ffffff,fefefe'),
             Palette('07=9c523e,000010,194e15 27=ff9815,ffe229,ff3e25,ff0000 30=ffffff,fefefe')]
BALLOS_P2 = [Palette('07=251d42,4e3f4a,000010 17=845a3e,c8832c 27=ffa525,fcd79b'),
             Palette('06=000010,4e0000,9c0c04,853d21,4a2519,802500 16=8c0000,ff0000,d57936,c15529,ff1d00,ffa525,ffc152 30=849cff,ffffff,fefefe,ffca94')]
# The Doctor: palettes 2 and 3 of each form (hack/doctor_boss.asm loads the second pair with the beast's tiles).
# Near-black belongs to the first of a pair only, so that a dark tile never turns red.
DOCTOR_RED = '06=671d3a,9c0c04,840000,720f00 16=ff0000,954331,b77862 36=cca5aa,daad94,ffeae2,ffffff,fffff3,996172'
DOCTOR = [[Palette('0F=2d0000,000010 36=cca5aa 30=ffeae2,ffffff,fffff3'), Palette(DOCTOR_RED)],
          [Palette('0F=2d0000,000010 17=954331,996172,daad94 36=b77862,cca5aa,ffeae2,ffffff'),
           Palette(DOCTOR_RED.replace(',954331,b77862',''))]]
ACTORS = {
    13: ('06=881d10,000010 16=e22900,ff0000,ffad4e 30=fffbe6,94908c', '00=675567,42293a 10=8c8194,b1adc1 30=fffff3'),
    14: ('0B=0c422d,00250c,5a6b4e 37=a9946f,c5b79f 30=ffffff,e2dbcf', '06=5f0c00,00250c 16=fb3a52,ad2329,ff0000,ea7321 30=ffffff,c5b79f,fffff3'),
    15: ('0=000010 17=98523a,195a00,853d21,c15529 27=e6985a,d57936,ea9d44 38=ffde00,ffc152', '0=000010,42293a 27=e6985a,98523a,ff0000 22=675567,848cca,8c8194,b1adc1 30=ffffff,fffff3'),
}
ACTORS = {stage: [Palette(p) for p in texts] for stage,texts in ACTORS.items()}
