"""Mesen: the Doctor stages' bosses on screen (hack/boss_pages.asm).

In every filmed frame, also after a visit to the pause menu: tiles $A0-$BF are the boss's, tiles $C0-$FF are one of his
pages as the ROM has it, and the sprites the PPU shows are a complete pose that belongs to that page. (A boss is not
drawn while he flashes or is off the screen; at least two frames in three have to show him.)
Pictures: build/doctor-sections/sprites_<boss>.png

python3 -I tools/verify_boss_sprites.py [ballos doctor ogre twins]     (needs build/mm4quote_wire.nes: tools/debug_rom.py --with-wire)
"""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).parent))
import numpy as np
from PIL import Image
from mesen import Run
from test_boss_pages import Pages, frames, sprites

OUT = Path('build/doctor-sections'); OUT.mkdir(parents=True,exist_ok=True)
PAGES = Pages()
SLOT = 0x17
BANK = {'BALLOS1': 0x4A, 'BALLOS2': 0x4A, 'DOCTOR1': 0x57, 'DOCTOR2': 0x57, 'OGRE': 0x53}
ANIMATIONS = {'BALLOS1': [*range(0x11,0x17),0x24], 'BALLOS2': range(0x1A,0x1E), 'DOCTOR1': range(0x50,0x58), 'DOCTOR2': [*range(0x5B,0x63)], 'OGRE': range(0x75,0x7E)}


class Film:
    def __init__(self, folder, name, buttons, checkpoint=None, wait=295):
        data = bytearray(Path('build/mm4quote_wire.nes').read_bytes())
        if checkpoint:
            for bank in (62, 126, 254):
                at = 16+bank*8192+checkpoint[0]; data[at:at+4] = bytes([*checkpoint[1],0,0])
        self.path = Path(folder)/f'{name}.nes'; self.path.write_bytes(data)
        self.name, self.n, self.what = name, 0, {}
        self.run = Run(str(self.path),fresh_save=True,zero_ram=True).wait(840)
        for _ in range(2): self.run.tap('start',after=90)
        self.run.wait(90).hold(4,*buttons)
        if checkpoint: self.run.write(0x1F,1)
        self.run.wait(wait)

    def shoot(self, what, count=6, gap=1, paged=None):
        for _ in range(count):
            tag = f'{self.n:03d}'; self.n += 1; self.what[tag] = what,paged
            self.run.write(0x3C,250).wait(gap).snap(tag).read(tag,0x22,0x0300+SLOT,0x0558+SLOT,0x72FB,0x72F9)
            self.run.chr(tag,0x1A00,0x1FFF,'nesPpuMemory').chr(tag+'oam',0,255,'nesSpriteRam')
        return self

    def pause(self, paged):
        self.run.tap('start',after=70)
        self.run.snap('menu')
        self.run.tap('start',after=70)
        return self.shoot('after the pause menu',3,1,paged)

    def end(self):
        result = self.result = self.run.go(timeout=110)
        assert not result.timeout,(self.name,result.timeout)
        w = 6; shots = result.shots
        sheet = Image.new('RGB',(w*256,240*-(-len(shots)//w)))
        for i,(_,im) in enumerate(shots): sheet.paste(im,(i%w*256,i//w*240))
        sheet.save(OUT/f'sprites_{self.name}.png')
        shown = {}
        for tag,(what,paged) in self.what.items():
            if not paged: continue
            stage,kind,animation,unit,loaded = result.reads[tag]
            want,table,fixed,units = PAGES.get(paged)
            assert kind == want == loaded,(self.name,tag,what,'object type',hex(kind),hex(loaded))
            ram = np.frombuffer(bytes(result.chr[tag]),'u1').reshape(-1,2,8)
            tiles = (np.unpackbits(ram[:,0,:,None],axis=2)+2*np.unpackbits(ram[:,1,:,None],axis=2)).astype(int)
            assert (tiles[:32] == fixed).all(),(self.name,tag,what,'fixed tiles')
            assert unit in units or unit == 7,(self.name,tag,what,'unit',unit)
            if unit in units: assert (tiles[32:32+len(units[unit])] == units[unit]).all(),(self.name,tag,what,'page',unit)
            oam = result.chr[tag+'oam']
            found = [a for a in ANIMATIONS[paged] if on_screen(BANK[paged],a,oam)]
            assert not found or unit in {PAGES.units[table+(a & 31)] for a in found},(self.name,tag,what,'page',unit,'under animation',[hex(a) for a in found])
            if animation != 0x6F: shown.setdefault(what,[]).append(bool(found))      # ($6F: the Doctor has vanished)
        for what,seen in shown.items():
            assert sum(seen)*3 >= len(seen)*2,(self.name,what,'drawn in',sum(seen),'of',len(seen),'frames')
        print(f'  PASS {self.name}: {len(self.what)} frames,',', '.join(f'{w} drawn in {sum(v)}/{len(v)}' for w,v in shown.items()))


def on_screen(bank, animation, oam):
    """Is a frame of this animation in the PPU's sprite list, whole (what is on the screen of it)?"""
    have = {(oam[i+1],oam[i+2] & 0xC3,oam[i],oam[i+3]) for i in range(0,256,4)}
    for frame in range(frames(bank,animation)):
        for flip in (0,1):
            parts = sprites(bank,animation,frame,flip)
            t0,a0,y0,x0 = parts[0]
            for t,a,y,x in have:
                if (t,a) != (t0,a0): continue
                rest = [(t2,a2,y+y2-y0,x+x2-x0) for t2,a2,y2,x2 in parts]
                rest = [p for p in rest if 0 <= p[2] < 0xE8 and 0 <= p[3] < 256]
                if len(rest) > len(parts)//2 and all(p in have for p in rest): return True
    return False


def ballos(folder):
    f = Film(folder,'ballos',('select','b','a'),(0x923,[19,1])); r = f.run.write(0x2D,0)
    for _ in range(6): r.write(0x3C,60).hold(26,'right','a').hold(39,'right')
    r.wait(262); f.shoot('phase 1',6,1,'BALLOS1'); r.wait(40); f.shoot('phase 1',6,1,'BALLOS1').pause('BALLOS1')
    for k in range(2,5):
        r.write(0x467,32).write(0x3C,250).wait(60); f.shoot(f'phase {k}',6,1,'BALLOS2'); r.wait(50); f.shoot(f'phase {k}',6,1,'BALLOS2')
    f.pause('BALLOS2').end()


def doctor(folder):
    f = Film(folder,'doctor',('b','a')); r = f.run.wait(32).hold(28,'right','a').hold(240,'right').wait(20)
    for _ in range(28): r.write(0x3C,60).hold(29,'right','a').hold(30,'right')
    r.hold(200,'right').write(0x330,40).wait(100); f.shoot('form 1',6,4,'DOCTOR1')
    f.pause('DOCTOR1'); r.until(0x56F,0x54,400,'wave'); f.shoot('wave',6,2,'DOCTOR1'); r.until(0x56F,0x6F,400,'vanish')
    r.until(0x56F,0x50,160,'land').hold(10,'left').hold(2,'right').write(0x467,1).tap('b',after=30); f.shoot('transformation',6,5)
    r.until(0xBF,31,200,'refill').wait(2); f.shoot('form 2',6,8,'DOCTOR2').shoot('form 2',12,9,'DOCTOR2').pause('DOCTOR2').shoot('form 2',12,12,'DOCTOR2').end()


def ogre(folder):
    f = Film(folder,'ogre',('select','a'),(0x913,[19,3])); r = f.run.write(0x2D,0).hold(460,'right').wait(210)
    f.shoot('Red Ogre',12,5,'OGRE').pause('OGRE').shoot('Red Ogre',12,9,'OGRE').end()


def twins(folder):
    """Two dragons, Mega Man and the bars are too many sprites: each dragon is whole or not there, in turns"""
    f = Film(folder,'twins',('a',),(0x90B,[18,0])); r = f.run
    r.write(0x3C,60).hold(12*40,'right').wait(200)
    f.shoot('Twin Dragons',12,5).shoot('Twin Dragons',12,17)
    for i in range(24):
        r.write(0x3C,250).wait(1 if i % 8 else 60).chr(f't{i}',0,255,'nesSpriteRam')
    f.end()
    whole = []
    for i in range(24):
        oam = f.result.chr[f't{i}']
        ids = [oam[k+1] for k in range(0,256,4) if oam[k] < 0xEF and oam[k+1] >= 0xA0]
        whole.append((sum(on_screen(0x53,a,oam) for a in range(0x70,0x74)),len(ids)))
    print('  twins: (whole dragons of different poses, sprites of the set) per frame',whole)


if __name__ == '__main__':
    with TemporaryDirectory() as folder:
        for name in sys.argv[1:] or ('ballos','doctor','ogre','twins'):
            globals()[name](folder)
    print('boss sprites: OK')
