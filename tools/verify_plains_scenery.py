"""Plains scenery: independent ROM decode, route contract, and bounded Mesen checks.

Cave transitions use a checkpoint fixture at a real ladder. This is a graphics
regression suite, not a controller-only opening-to-clear playthrough.
"""
import argparse
import hashlib
import sys
import re
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drill_reskin as stage
import plains_build as B
import plains_runtime_art as art
import plains2chr as P
from mesen import Run

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / 'build/mm4quote.nes'
OUT = ROOT / 'build/plains-review'
fails = 0


def check(label, ok, detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + label + (f': {detail}' if detail else ''), flush=True)
    fails += not ok


def decode(rom, screen, cave):
    """Read ROM tables/CHR directly, without using the stage encoder."""
    def bank(n):
        return rom[16 + n * 8192:16 + (n + 1) * 8192]
    room=stage.screen_room(screen)
    data, patterns=bank(0x64+room),bank(0x6E+room//2)
    pal = np.frombuffer(data[0x15A4:0x15B4], np.uint8).copy()
    pal[::4] = pal[0]
    colours = np.array(P.NES, np.uint8)[pal].reshape(4, 4, 3)
    base=4096*(room%2)
    def unpack(patterns):
        tiles = []
        for i in range(256):
            raw = patterns[base + i * 16:base + i * 16 + 16]
            tiles.append(np.array([[((raw[y] >> (7 - x)) & 1) |
                                    (((raw[y + 8] >> (7 - x)) & 1) << 1)
                                   for x in range(8)] for y in range(8)]))
        return tiles
    tiles = unpack(patterns)
    # sky/ground split (hack/plains_split.asm): metatile rows above the room's split row
    # use the sky set (bank $73 + room / 2), read here from the ROM's Plains_SplitRow
    split = bank(0x50)[0x0C20 + room]
    sky = unpack(bank(0x73 + room // 2)) if split else tiles
    image = np.zeros((256, 256, 3), np.uint8)
    control = bytearray()
    layout = data[0x1500 + screen]
    for r in range(16):
        for c in range(16):
            block = data[0x900 + layout * 64 + (r // 2) * 8 + c // 2]
            mt = data[0x500 + block * 4 + (r % 2) * 2 + c % 2]
            attr = data[0x400 + mt]
            control.append(attr & 0xFC)
            for q in range(4):
                tid = data[q * 256 + mt]
                y, x = r * 16 + q // 2 * 8, c * 16 + q % 2 * 8
                image[y:y + 8, x:x + 8] = colours[attr & 3][(sky if r < split else tiles)[tid]]
    return image, bytes(control)


def static(rom):
    B.COLL["B"] = 0x10
    packed=np.load(OUT.parent/'plains-art/runtime-art.npz')
    source=np.load(OUT.parent/'plains-art/art-data.npz')
    screens=[dict(img=packed['images'][i],pal=packed['palettes'][i],set=str(source['sets'][i])) for i in range(23)]
    control = b''
    atlas = Image.new('RGB', (6 * 256, 4 * 240), '#222222')
    for i, s in enumerate(screens):
        cave = s['set'] == 'cave'
        actual, bits = decode(rom, i, cave)
        cols=np.array(P.NES,np.uint8)[np.array([[15,*p] for p in art.PALS[s['set']]])]
        expected=np.empty_like(actual)
        for r in range(16):
            for c in range(16):expected[r*16:r*16+16,c*16:c*16+16]=cols[s['pal'][r,c]][s['img'][r*16:r*16+16,c*16:c*16+16]]
        check(f'screen {i:02}: every background pixel survives ROM packing', np.array_equal(actual, expected))
        control += bits
        atlas.paste(Image.fromarray(actual[:240]), (i % 6 * 256, i // 6 * 240))
    atlas.save(OUT / 'rom-atlas.png')
    check('all 23 screens retain the previous route/control bits',
          hashlib.sha256(control).hexdigest() == 'cf44166e6860a6bcb2657f4e391b0899db87e4952bead51b276bd91bdaab3109')
    data = rom[16 + 0x22 * 8192:16 + 0x23 * 8192]
    # Golden contract from the accepted pre-scenery ROM, independent of the generator.
    routing = data[0x1530:0x1560] + data[0x1570:0x1590]
    routing += rom[16 + 0x3E * 8192 + 0x8BB:16 + 0x3E * 8192 + 0x8C3]
    check('room links, gates and checkpoints retained (enemy conversion checked separately)',
          hashlib.sha256(routing).hexdigest() == '98261363822258e6b88593e1833643bd53d5d39edddf8a61bb601e73cfaf9cfd')
    check('outdoor palette is restored after the cave', data[0x1590:0x15A0] == data[0x15B8:0x15C8])
    for room in range(10):
        base=16+(0x64+room)*8192
        d=rom[base:base+8192]
        check(f'room {room}: native links, gates and converted spawns',d[0x1100:0x1500]==data[0x1100:0x1500] and d[0x1530:0x1550]==data[0x1530:0x1550] and d[0x1560:0x1590]==data[0x1560:0x1590])


def visible_palette(raw):
    # MM4 leaves unused $3F04/$3F08/$3F0C storage at the boot colour. Rendering
    # colour 0 uses $3F00 for every background palette; check that colour and
    # all twelve visible nonzero entries, as the independent decoder does.
    if not raw:
        return None
    return bytes(raw[0] if i % 4 == 0 else value for i, value in enumerate(raw))


def flowing(actual,expected,room,rom):
    import json
    rep=json.loads((ROOT/'build/plains-art/runtime-report.json').read_text())[room]
    frames=rom[16+0x50*8192+0x1000:16+0x50*8192+0x1200]
    for phase in range(8):
        want=bytearray(expected)
        for tile,pid in rep['water']:want[tile*16:tile*16+16]=frames[phase*64+pid*16:phase*64+pid*16+16]
        if actual==bytes(want):return True
    return False

def live(rom):
    bg=[rom[16+(0x6E+r//2)*8192+(r%2)*4096:16+(0x6E+r//2)*8192+(r%2)*4096+4096] for r in range(10)]
    palettes=[bytes(v for p in art.PALS[name] for v in (15,*p)) for name in ('out','cave')]
    for cp in (0,1,2):
        room=(0,6,8)[cp]
        q = Run().start_stage('drill', checkpoint=cp).wait(12)
        q.chr('bg', 0, 4095).chr('pal', 0, 15, 'nesPaletteRam').snap('arrival').read('alive', 0x30, 0xB0)
        q.tap('start', after=80).tap('start', after=120).chr('menu', 0, 4095).chr('menu_pal', 0, 15, 'nesPaletteRam').snap('after-menu')
        z = q.go()
        check(f'checkpoint {cp}: live outdoor background', z.code == 0 and not z.timeout and z.chr.get('bg') == bg[room])
        check(f'checkpoint {cp}: menu restores every background pattern', z.chr.get('menu') == bg[room])
        check(f'checkpoint {cp}: visible background colours survive arrival and menu',
              visible_palette(z.chr.get('pal')) == palettes[0] and visible_palette(z.chr.get('menu_pal')) == palettes[0])
        check(f'checkpoint {cp}: Quote lands alive', z.reads.get('alive') == [0, 0x9C])
        z.save_grid(str(OUT / f'checkpoint{cp}.png'), cols=2)

    # Production checkpoints are outside. Start at screen 4's real down ladder;
    # align its arrival-relative screen counter, then let native transition code run.
    data = bytearray(rom)
    for bank in (0x3E, 0x7E, 0xFE):
        p = 16 + bank * 8192 + 0x8BB
        data[p:p + 4] = bytes([4, 2, 0x43, 0])
    with tempfile.TemporaryDirectory(prefix='plains-scenery-') as tmp:
        path = Path(tmp) / 'entry.nes'
        path.write_bytes(data)
        q = Run(str(path)).start_stage('drill', checkpoint=1)
        q.write(0x2E, 1).write(0x330, 216).write(0x378, 176)
        q.hold(96, 'down').until(0x2B, 0x43, limit=180, what='cave entry').wait(3)
        q.chr('bg', 0, 4095).snap('cave-transition')
        q.wait(140).chr('pal', 0, 15, 'nesPaletteRam').tap('start', after=80).tap('start', after=100)
        q.chr('menu', 0, 4095).chr('menu_pal', 0, 15, 'nesPaletteRam').snap('after-menu').read('alive', 0x30, 0xB0)
        for phase in range(16):q.wait(8).chr('water'+str(phase),0,4095)
        z = q.go()
        animated=[z.chr.get('water'+str(i)) for i in range(16)]
        check('waterfalls animate coherently without changing fixed scenery',all(flowing(v,bg[3],3,rom) for v in animated) and len(set(animated))>=4,len(set(animated)))
        check('native outdoor-to-cave transition loads all cave patterns',
              z.code == 0 and not z.timeout and flowing(z.chr.get('bg'),bg[3],3,rom), z.timeout)
        check('cave menu preserves every cave pattern', flowing(z.chr.get('menu'),bg[3],3,rom))
        check('cave palette survives transition and menu',
              visible_palette(z.chr.get('pal')) == palettes[1] and visible_palette(z.chr.get('menu_pal')) == palettes[1])
        check('cave arrival stays alive', z.reads.get('alive', [7])[0] not in (7, 9), z.reads.get('alive'))
        z.save_grid(str(OUT / 'cave-transition.png'), cols=2)

    # Start inside the final cave screen using the real checkpoint loader. The
    # fixture selects cave data/CHR before drawing; the climb and CHR swap are live.
    data = bytearray(rom)
    for bank in (0x3E, 0x7E, 0xFE):
        p = 16 + bank * 8192 + 0x8BB
        data[p:p + 4] = bytes([9, 4, 0x43, 1])
    with tempfile.TemporaryDirectory(prefix='plains-scenery-') as tmp:
        path = Path(tmp) / 'exit.nes'
        path.write_bytes(data)
        q = Run(str(path)).start_stage('drill', checkpoint=1).chr('cave', 0, 4095)
        q.write(0x2E, 2).write(0x330, 216).write(0x378, 36).hold(240, 'up')
        q.wait(60).read('exit', 0x2B, 0x30, 0xB0).chr('out', 0, 4095).chr('pal', 0, 15, 'nesPaletteRam').snap('outdoor-return')
        q.tap('start', after=80).tap('start', after=100).chr('menu', 0, 4095).chr('menu_pal', 0, 15, 'nesPaletteRam').snap('after-menu')
        z = q.go()
        values = z.reads.get('exit', [])
        check('cave fixture begins with correct patterns', flowing(z.chr.get('cave'),bg[4],4,rom))
        check('native cave climb returns outdoors alive', z.code == 0 and not z.timeout and
              len(values) == 3 and values[0] & 15 == 5 and values[1] not in (7, 9), values)
        check('cave-to-outdoor transition restores all outdoor patterns', z.chr.get('out') == bg[5])
        check('cave exit and menu restore the outdoor palette',
              visible_palette(z.chr.get('pal')) == palettes[0] and visible_palette(z.chr.get('menu_pal')) == palettes[0])
        check('menu after cave exit restores outdoor patterns', z.chr.get('menu') == bg[5])
        z.save_grid(str(OUT / 'cave-exit.png'), cols=2)

    q = Run().goto_boss('drill').wait(20).chr('bg', 0, 4095).snap('arena')
    q.read('boss', 0x2B, 0xBF, 0x30)
    z = q.go()
    check('both boss gates lead to living 31-HP Shovel Knight',
          z.code == 0 and not z.timeout and z.reads.get('boss', [0])[0] & 15 == 9 and
          z.reads.get('boss', [0, 0])[1] & 31 == 31, z.reads.get('boss'))
    check('arena retains the outdoor background', z.chr.get('bg') == bg[9])
    z.save_grid(str(OUT / 'arena.png'), cols=1)

    # horizontal scroll (user, 2026-12-18: "scrolling doesn't work properly"): with the
    # split's IRQ index (90) MM4's NMI scrolls by $69/$6A, which Plains_SplitTick copies
    # from the camera $FC/$FD (the NMI's $66 trails it by a frame); before, $66 stayed 0
    q = Run().start_stage('drill', checkpoint=0).wait(12)
    for k in range(6):
        q.write(0xB0, 0x9C).hold(15, 'right').read(f'scroll{k}', 0xFC, 0xFD, 0x66, 0x69, 0x6A)
    z = q.go()
    rows = [z.reads.get(f'scroll{k}', []) for k in range(6)]
    check('outdoor horizontal scroll follows the camera',
          all(len(v) == 5 and (v[0] - v[2]) & 255 <= 2 and v[3:] == v[:2] for v in rows) and
          len({v[0] for v in rows if v}) > 3, rows)


def underground_scroll(rom):
    # Start in the lower cave and line up the first horizontal spike jump.
    # After positioning Mega Man, controller input drives the camera through
    # the screen 7/8 seam. Enemy spawning and waterfall updates are live.
    data = bytearray(rom)
    for bank in (0x3E, 0x7E, 0xFE):
        p = 16 + bank * 8192 + 0x8BB
        data[p:p + 4] = bytes([7, 4, 0x43, 1])
    with tempfile.TemporaryDirectory(prefix='plains-cave-scroll-') as tmp:
        path = Path(tmp) / 'cave-scroll.nes'
        path.write_bytes(data)
        q = Run(path, zero_ram=True).start_stage('drill', checkpoint=1)
        q.prefix.append("""
local function read(a) return emu.read(a, emu.memType.nesDebug) end
emu.addMemoryCallback(function(a, v)
  if v == 0 or read(0x22) ~= 2 or (read(0x2B) & 15) ~= 4 then return end
  local otherFlag = (a == 0x19) and 0x1A or 0x19
  print(string.format("READ caveQueue%d_%d %d,%d,%d",
    wframe, a, a, read(otherFlag), read(0x0780)))
end, emu.callbackType.write, 0x19, 0x1A)
""")
        slots = range(8, 24)
        q.read('arrival', 0x2B, 0xF9, *(0x300 + s for s in slots), *(0x510 + s for s in slots))
        q.write(0x330, 0xAC).write(0x378, 0xB4).write(0x3C, 0x7F)
        for i in range(34):
            buttons = ('right', 'a') if 8 <= i < 16 else ('right',)
            q.hold(4, *buttons).read(f'cavePos{i}', 0x66, 0x348, 0x30, 0xB0)
            q.chr(f'caveAttrs{i}', 0x3C0, 0x3FF, 'nesNametableRam')
            if i in (0, 10, 15, 20, 25, 33):
                q.snap(f'caveScroll{i}')
        z = q.go()
    positions = [z.reads[f'cavePos{i}'] for i in range(34) if f'cavePos{i}' in z.reads]
    check('controller drives the lower cave camera across a screen seam',
          z.code == 0 and not z.timeout and len(positions) == 34 and positions[-1][0] > 128
          and positions[-1][1] == 8 and positions[-1][2] < 7 and (positions[-1][3] & 31) > 0,
          z.timeout or positions[-1:] or z.code)
    arrival = z.reads.get('arrival', [])
    actors = [species for kind, species in zip(arrival[2:18], arrival[18:34]) if kind == 0x7A]
    check('sole Boneclang spawns naturally on the lower cave approach',
          len(arrival) == 34 and arrival[:2] == [0x24, 7] and actors == [2], actors)
    writes = [v for k, v in z.reads.items() if k.startswith('caveQueue')]
    waterfalls = [v for v in writes if v[0] == 0x19 and v[2] < 0x10]
    columns = [v for v in writes if v[0] == 0x1A]
    collisions = sum(bool(v[1]) for v in writes)
    check('cave waterfall and scroll columns both update without sharing a frame',
          len(columns) > 5 and len(waterfalls) > 5 and not collisions,
          f'{len(columns)} columns, {len(waterfalls)} waterfall uploads, {collisions} conflicts')
    # The incoming page in this fixture is nametable 0. Check every visible
    # palette quadrant against screen 8, even when only its first pixels show.
    bank = rom[16 + 0x68 * 8192:16 + 0x69 * 8192]
    layout = 0x900 + bank[0x1508] * 64
    palette_errors = 0
    sampled_partial_column = False
    for i, (scroll, *_) in enumerate(positions):
        attrs = z.chr[f'caveAttrs{i}']
        sampled_partial_column |= 0 < scroll % 16 <= 8
        for y in range(15):
            for x in range((scroll + 15) // 16):
                block = bank[layout + (y // 2) * 8 + x // 2]
                mt = bank[0x500 + block * 4 + (y % 2) * 2 + x % 2]
                attr = attrs[(y // 2) * 8 + x // 2] >> ((y % 2) * 4 + (x % 2) * 2)
                palette_errors += (attr & 3) != (bank[0x400 + mt] & 3)
    check('incoming cave tiles have the right palette from their first visible pixels',
          sampled_partial_column and palette_errors == 0, f'{palette_errors} stale quadrants')
    if z.shots:
        z.save_grid(str(OUT / 'underground-scroll.png'), cols=3)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--static-only', action='store_true')
    parser.add_argument('--underground-scroll-only', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    rom = ROM.read_bytes()
    print('ROM SHA1 ' + hashlib.sha1(rom).hexdigest(), flush=True)
    if not args.underground_scroll_only:
        static(rom)
        if not args.static_only:
            live(rom)
    if not args.static_only:
        underground_scroll(rom)
    print('all passed' if not fails else f'{fails} FAILED', flush=True)
    raise SystemExit(bool(fails))
