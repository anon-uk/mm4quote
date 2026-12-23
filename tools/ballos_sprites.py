"""Compile Ballos: the humanoid (NpcPriest.pbm) and the stone head of phases 2-4 (NpcBallos.pbm).

Layered sprites on paged tiles (docs/SPRITE_WORKFLOW.md). Colours: source_palette.py BALLOS_P1, _P2 (phases 2-3), _P4
(hack/ballos.asm Ballos_P2Pal and Ballos_P4Pal are the last two in the ROM).
"""
from pathlib import Path
import numpy as np
from PIL import Image
from egg_corridor import SOURCE
from misery_stage import encode
from nes_palette import MESEN
from source_palette import BALLOS_P1, BALLOS_P2, BALLOS_P4
from layered_sprites import convert_all, Pose, paged, pixels
from boss_pages import SpriteBank, numbers
import boss_pages

# Exact CSE2 ActNpc340 (Ballos Phase 1) left-facing rects in NpcPriest.pbm.
PHASE1_POSES = [
    (0, 0, 48, 40),      # 0: seated / intro
    (48, 0, 48, 40),     # 1: hover 1
    (96, 0, 48, 40),     # 2: hover 2
    (144, 0, 48, 40),    # 3: prepare / charge telegraph
    (192, 0, 48, 40),    # 4: dive down 1
    (240, 0, 48, 40),    # 5: dive down 2
    (0, 80, 48, 40),     # 6: horizontal rush 1
    (48, 80, 48, 40),    # 7: horizontal rush 2
    (96, 80, 48, 40),    # 8: vertical rush up 1
    (144, 80, 48, 40),   # 9: vertical rush up 2
    (192, 80, 48, 40),   # 10: defeated / kneeling
]

# ActNpc331 (bone, NpcPriest), 332 (shockwave) and 333/146 (lightning): the last two are on the Caret sheet.
PHASE1_EFFECTS = [
    ('Npc/NpcPriest', 288, 80, 16, 16),   # 11: bone 0
    ('Npc/NpcPriest', 304, 80, 16, 16),   # 12: bone 1
    ('Caret', 144, 96, 24, 24),           # 13: shockwave 0
    ('Caret', 192, 96, 24, 24),           # 14: shockwave 1
    ('Caret', 288, 172, 16, 24),          # 15: falling lightning
]


def sheet(name):
    return Image.open(SOURCE.parent / f'{name}.pbm').convert('RGB')


def shrink(image, size):
    """Average the source pixels under each target pixel; the outline stays the nearest source pixel's."""
    out = np.array(image.resize((size, size), Image.Resampling.BOX), int)
    out[np.array(image.resize((size, size), Image.Resampling.NEAREST)).max(axis=2) == 0] = 0
    return out


def head(sheet_, top, closed):
    """The 120x120 body, with the two eyelids of BossBallos.cpp's ActBossChar_Eye for the closed state."""
    body = sheet_.crop((0, top, 120, top + 120))
    if closed:
        px = np.array(body)
        for x, u in ((24, 272), (72, 296)):
            lid = np.array(sheet_.crop((u, 0, u + 24, 16)))
            px[16:32, x:x + 24] = np.where(lid.max(axis=2, keepdims=True) > 0, lid, px[16:32, x:x + 24])
        body = Image.fromarray(px)
    return shrink(body, 48)


def art():
    """{frame: picture} of the humanoid (0-15) and of phases 2-4 (16-27)"""
    first = {i: np.array(sheet(name).crop((u, v, u + w, v + h)), int) for i, (name, u, v, w, h) in
             enumerate([('Npc/NpcPriest', *pose) for pose in PHASE1_POSES] + PHASE1_EFFECTS)}
    ballos, hell, dr, caret = map(sheet, ('Npc/NpcBallos', 'Stage/PrtHell', 'Npc/NpcDr', 'Caret'))
    # 0..3: head whole, closed/open eyes, then wounded (phase 4) closed/open; the sheet's red copies are damage flashes.
    images = [head(ballos, top, closed) for top in (0, 120) for closed in (True, False)]
    # 4: ActNpc342 orbiting eye (40x40 -> 16x16)
    images.append(shrink(ballos.crop((240, 48, 280, 88)), 16))
    # 5..6: ActNpc345 falling skull
    images += [np.array(hell.crop((x, 176, x + 16, 192)), int) for x in (128, 144)]
    # 7: ActNpc346 platform, both ends of its 32 pixels
    images.append(np.concatenate([np.array(ballos.crop((x, 0, x + 12, 16)), int) for x in (240, 260)], axis=1))
    # 8: ActNpc348 floor spikes: the shorter pair, two plain rows of its shafts left out to fit 16x16
    images.append(np.concatenate([np.array(hell.crop((176, y, 192, y + 8)), int) for y in (158, 168)]))
    # 9..10: ActNpc269 red bat
    images += [np.array(dr.crop((x, 0, x + 16, 16)), int) for x in (232, 248)]
    # 11: ActNpc146 falling lightning
    images.append(np.array(caret.crop((288, 172, 304, 196)), int))
    return first, {16 + i: np.array(im, int) for i, im in enumerate(images)}


# Poses that share a page (each animation's poses together), then the always loaded effects.
P1_PAGES, P1_FIXED = [(1, 2), (3, 0), (4, 5), (6, 7), (8, 9), (10,)], (11, 12, 13, 14, 15)
P2_PAGES, P2_FIXED = [(16, 17, 20), (18, 19, 23, 24, 25, 26)], (21, 22, 27)


SPIKES_X, SPIKE_TILE, SPIKE_PALETTE = (56, 104, 152, 200), 0x04, 3    # middles (their attribute cells); 4 tiles that no room here uses


def floor_spikes():
    """hack/gen/ballos_spikes.asm: PPU messages that put the spikes on the arena's floor, as background tiles"""
    art_ = art()[1][24]
    lum = art_.max(axis=2); q = np.where(lum == 0, 0, np.where(lum < 100, 1, np.where(lum < 190, 2, 3))).astype('u1')
    messages = []
    for i, (y, x) in enumerate(((0, 0), (0, 8), (8, 0), (8, 8))):
        messages.append([0, (SPIKE_TILE + i) * 16, 15, *encode(q[y:y + 8, x:x + 8])])
    for row in (0, 1):
        messages.append([v for x in SPIKES_X for a in (0x2000 + 32 * (18 + row) + x // 8 - 1,) for v in
                         (a >> 8, a & 255, 1, SPIKE_TILE + 2 * row, SPIKE_TILE + 2 * row + 1)])
    attributes = [0] * 8
    for x in SPIKES_X: attributes[x // 32] |= SPIKE_PALETTE << (6 if x % 32 >= 16 else 4)
    messages.append([0x23, 0xE0, 7, *attributes])
    row = lambda v: '  db ' + ','.join(f'${b:02X}' for b in v)
    text = ['; generated by tools/ballos_sprites.py', 'Ballos_SpikeX:', '  db ' + ','.join(map(str, SPIKES_X)),
            'Ballos_SpikeMsgs:               ; length, message (PPU address, bytes - 1, bytes); 0 = no more']
    text += [row([len(m), *m]) for m in messages] + ['  db 0']
    Path('hack/gen/ballos_spikes.asm').write_text('\n'.join(text) + '\n')


def compile_phase(frames, colours, groups, fixed, **options):
    """{frame: Pose}, the fixed tiles, the tiles of each page. colours: one Colours, or {frame: Colours}"""
    of = colours if isinstance(colours, dict) else {i: colours for i in frames}
    poses = {}
    for group in [*groups, fixed]:
        for some in ([i for i in group if frames[i].shape[0] >= 40], [i for i in group if frames[i].shape[0] < 40]):
            if some:
                # Phase 4 shows many small objects at once: one layer, but the eyes and skulls get a second for the pupils
                small = {'cost': 5000, 'most': 99 if some[0] < 16 else int(some[0] in (20, 21, 22))}
                parts = convert_all([frames[i] for i in some], of[some[0]], **(options if frames[some[0]].shape[0] >= 40 else small))
                poses.update({i: Pose(frames[i], p, of[i]) for i, p in zip(some, parts)})
    base, pages = paged([[poses[i] for i in g] for g in groups], [poses[i] for i in fixed])
    return poses, base, pages


def compile_phase1():
    """Phase 1 poses (NpcPriest.pbm) and projectiles"""
    return compile_phase(art()[0], BALLOS_P1, P1_PAGES, P1_FIXED, cost=11000, row=7, low=(24, 6))


def compile_phase2_to_4():
    """The 48x48 stone head of phases 2-3 and its wounded copy of phase 4, with eyes, skulls, platforms, spikes, bats"""
    frames = art()[1]
    wounded = P2_PAGES[1]
    return compile_phase(frames, {i: BALLOS_P4 if i in wounded else BALLOS_P2 for i in frames}, P2_PAGES, P2_FIXED, cost=9000)


ANIMATIONS = {                  # number: delay, frames; $11 on, below are the whip's (bank $4A)
    0x24: (10, [1, 2]),         # P1 hover
    0x11: (4, [3]),             # P1 prepare
    0x12: (2, [4, 5]),          # P1 dive down
    0x13: (2, [6, 7]),          # P1 horizontal rush
    0x14: (2, [8, 9]),          # P1 vertical rush up
    0x15: (4, [10]),            # P1 kneeling/defeat
    0x16: (4, [0]),             # P1 seated
    0x17: (3, [11, 12]),        # P1 bone (ActNpc331)
    0x18: (2, [13, 14]),        # P1 shockwave (ActNpc332)
    0x19: (2, [15]),            # P1 lightning (ActNpc333)
    0x1A: (4, [16]),            # P2/3 stone head closed
    0x1B: (4, [17]),            # P2/3 stone head open eyes
    0x1C: (4, [18]),            # P4 crimson head closed
    0x1D: (4, [19]),            # P4 crimson head open eyes
    0x1E: (4, [20]),            # P3 orbiting eye (ActNpc342)
    0x1F: (4, [21, 22]),        # P2/3/4 falling skull (ActNpc345)
    0x20: (4, [23]),            # P4 orbiting platform (ActNpc346)
    0x21: (4, [24]),            # P4 floor spike (ActNpc348)
    0x22: (3, [25, 26]),        # P4 red bat (ActNpc269)
    0x23: (2, [27]),            # P4 lightning bolt (ActNpc146)
}


def ballos_boss(emit, store):
    """Sprite tables in bank $4A (sprites $10-$2B), palettes, overlay $03 (bank $29 $B8D8) and the tile pages."""
    bank = SpriteBank(emit, 0x4A, [[0xA090, 0xA200], [0xA294, 0xA400], [0xB82C, 0xBA00], [0xBA2C, 0xBC00],
                                   [0xBC58, 0xBD00], [0xBD58, 0xBE00], [0xBE25, 0xBF00], [0xBF25, 0xC000], [0x9500, 0x9A00]])
    for name, unit, (poses, fixed, pages), groups in (
            ('BALLOS1', 8, compile_phase1(), P1_PAGES), ('BALLOS2', 14, compile_phase2_to_4(), P2_PAGES)):
        for i, pose in poses.items():
            page = next((p for g, p in zip(groups, pages) if i in g), ())
            bank.sprite(0x10 + i, pose.parts, numbers(fixed, page), far=i in (10, 16, 17, 18, 19))
        animations = [[a for a, (_, seq) in ANIMATIONS.items() if seq[0] in g] for g in groups]
        if unit == 8:
            fixed += [bytes(64)] * (32 - len(fixed))
            emit(41, 0xB8D8, [*BALLOS_P1.nes[0], *BALLOS_P1.nes[1], 0x6F, 32, 0x9B, 0x1A, 0xFF])
            emit(0x6F, 0xBB00, b''.join(encode(np.frombuffer(t, 'u1').reshape(8, 8)) for t in fixed))
        store.load(name, 0xC4, (0x6F, 0, 0x9B) if unit == 8 else fixed, pages, unit, boss_pages.BALLOS, animations)
        print(name, 'fixed', len(set(fixed)), 'pages', [len(p) for p in pages], 'sprites', [len(p.parts) for p in poses.values()])
    for a, (delay, seq) in ANIMATIONS.items():
        bank.animation(a, delay, [0x10 + f for f in seq])
    floor_spikes()
    print('Ballos sprite tables: bytes left', bank.left())


def audit_phase2_to_4():
    """Audit NpcBallos.pbm 120x120 giant head frames for BG-layer CHR tile count."""
    sheet = Image.open(SOURCE.parent / 'Npc/NpcBallos.pbm').convert('RGB')
    unique_tiles = set()
    per_frame = []
    for fx, fy in [(0, 0), (120, 0), (0, 120), (120, 120)]:
        arr = np.array(sheet.crop((fx, fy, fx + 120, fy + 120)), int)
        frame_tiles = set()
        for y in range(0, 120, 8):
            for x in range(0, 120, 8):
                sub = arr[y:y + 8, x:x + 8]
                lum = sub.mean(axis=2)
                px = np.where(sub.sum(axis=2) == 0, 0, np.digitize(lum, [70, 135, 195])).astype('u1')
                frame_tiles.add(px.tobytes())
        per_frame.append(len(frame_tiles))
        unique_tiles.update(frame_tiles)
    return per_frame, len(unique_tiles)


def render(pose, size=64):
    """RGB of a pose as the ROM shows it"""
    out = np.zeros((size, size, 3), 'u1')
    for tile, attr, dy, dx in reversed(pose.parts):
        for j, i in zip(*np.nonzero(px := pixels(tile, attr))):
            out[size // 2 + dy + j, size // 2 + dx + i] = MESEN[pose.colours.palettes[attr & 3][px[j, i] - 1]]
    return out


def render_preview(out_path):
    rows = []
    for poses in (compile_phase1()[0], compile_phase2_to_4()[0]):
        images = [render(p) for p in poses.values()]
        images += [images[0] * 0] * (16 - len(images))
        rows.append(np.concatenate(images, 1))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.concatenate(rows)).save(out_path)
