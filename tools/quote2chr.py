# Convert Cave Story's Quote (CSE2 MyChar.pbm + the Polar Star from Arms.pbm)
# into MM4 player graphics, and write hack/gen/quote_gfx.asm.
#
# What it produces:
#   * Quote's tiles, written over CHR slots in bank $00 that only Mega Man's
#     own poses use (slots shared with shots, Rush, effects... are kept).
#   * A complete sprite bank for the player (object type $01) at $2D:$B800-$BFFF:
#     the 8 lookup tables Obj_Draw reads, with the data packed into their unused tails.
#     MM4's animation ids/timings are kept; each MM pose maps to a Quote frame (POSE_MAP).
#   * Quote's colours as the default (buster) player palette.
#   * docs/quote_preview.png, every frame both ways with NES colours.
#
# Coordinates are relative to the player's position, like MM4's: feet on the
# floor at y+FEET (MM4's terrain probe; Phase 3 changes this to Quote's +8).

import sys, os, zlib, struct
sys.path.insert(0, os.path.dirname(__file__))
from pbm import Bmp
from mm4spr import Mapper, anim, sprite

FEET = 12            # floor is at y+12 for MM4's probe set 0
CS = "CSE2/game_english/data/"
OUT_ASM = "hack/gen/quote_gfx.asm"
OUT_PNG = "docs/quote_preview.png"

PLAYER_TYPE = 0x01
NEW_BANK = 0x41      # $A000 half of Quote's sprite bank pair ($40/$41, expanded ROM)
REWARD_BANK = 0x4A   # isolated weapon-get sprite CHR, loaded only by set $16
CUT_BANK = 0x45      # $A000 half of the cutscene sprite bank pair ($44/$45)
# cutscene Mega Man (bank $0B anims $23 standing, $24 arms raised) -> Quote
CUTSCENE_POSES = {0x70: "stand", 0x71: "stand", 0x72: "upStand"}

# Quote's sheet (row 0 = facing left), column -> pose; gun: None / "fwd" / "up" / "down"
QUOTE_FRAMES = {
    # name        col  gun     bob (CS raises the gun 1px on these frames)
    "stand":     (0, "fwd",  False),
    "walkA":     (1, "fwd",  True),
    "walkB":     (2, "fwd",  True),
    "upStand":   (3, "up",   False),
    "upWalkA":   (4, "up",   True),
    "upWalkB":   (5, "up",   True),
    "down":      (6, "down", False),
    "back":      (7, None,   False),
    "hurt":      (8, "fwd",  False),
}
GUN_ROW = {"fwd": 0, "up": 2, "down": 4}      # rows in Arms.pbm (16px each, left-facing)
GUN_DY = {"fwd": 0, "up": -4, "down": 4}      # CS arms_offset_y
POLAR_STAR_X = 2 * 24                         # Arms.pbm column for weapon code 2

# MM4 player sprite id -> Quote frame (None = keep MM4's own sprite: effects, beam)
POSE_MAP = {
    0x01: "walkA", 0x02: "walkB", 0x03: "stand",        # walk + shoot
    0x07: "walkA", 0x08: "walkB", 0x09: "stand",        # walk
    0x0A: "stand", 0x0B: "stand",                       # stand / blink
    0x0C: "walkA",                                      # inch step
    0x0D: "hurt",                                       # hurt
    0x0E: None,                                         # hurt burst (effect tiles)
    0x0F: "walkB", 0x11: "walkB", 0x1F: "walkB",        # jump, jump + shoot/throw
    0x10: "stand", 0x18: "stand",                       # stand + shoot / throw
    0x12: None, 0x13: None, 0x14: None,                 # teleport beam
    0x15: None, 0x16: None, 0x17: None,                 # teleport sparks (anim $12)
    0x1C: None, 0x1D: None, 0x1E: None,                 # explosion bits (anim $17)
    0x04: "back", 0x05: "back~", 0x06: "back",          # ladder climb (~ = mirrored), ladder top
    0x19: "stand", 0x1A: "stand",                       # ladder + shoot
    0x1B: "walkA",                                      # slide (removed in Phase 3)
    0x5D: "walkB", 0x5E: "walkB",                       # throw poses
}
# New animations for Phase 4's aiming (anim id -> (duration, frames))
EXTRA_ANIMS = {
    0x40: (8, ["upStand"]),
    0x41: (6, ["upWalkA", "upStand", "upWalkB", "upStand"]),
    0x42: (8, ["upWalkA"]),      # in the air, aiming up
    0x43: (8, ["down"]),         # in the air, aiming down
}
# Polar Star bullets (Bullet.pbm, 16x16 cells), drawn by shot objects (types 2/3)
SHOTS = {"shot1h": (128, 32), "shot1v": (144, 32), "shot2h": (160, 32),
         "shot2v": (176, 32), "shot3h": (128, 48), "shot3v": (144, 48)}
SHOT_PAL = {5: 2, 9: 3, 8: 1}       # white core, pale tips -> palette 1 (black, white, skin)
EXTRA_ANIMS.update({0x44 + i: (8, [n]) for i, n in enumerate(SHOTS)})   # $44-$49: Lv1-3 x (h, v)
# HUD tiles (Phase 5b), palette indices 1 black, 2 white, 3 yellow/skin (or weapon colours)
def hud_tiles():
    tb = Bmp(CS + "TextBox.pbm")
    tiles = {}
    for d in range(10):                                   # Cave Story's 8 px digit font
        tiles[f"d{d}"] = tuple(tuple({6: 2, 9: 1}.get(tb.px(d * 8 + x, 56 + y), 0) for x in range(8)) for y in range(8))
    lv = ["........", "22......", "221..2.2", "221..2.2", "221..2.2", "22222.2.", ".11111..", "........"]
    tiles["lv"] = tuple(tuple(".12".index(c) if c in ".12" else 0 for c in r) for r in lv)
    for f in range(0, 9, 2):                              # bar segment with f px filled (EXP box style)
        tiles[f"bar{f}"] = tuple(
            tuple(2 for _ in range(8)) if y in (0, 6) else
            tuple(1 for _ in range(8)) if y == 7 else
            tuple(3 if x < f else 1 for x in range(8)) for y in range(8))
    def cut(x0, y0, cmap):                                # 8x8 of TextBox.pbm
        return tuple(tuple(cmap.get(tb.px(x0 + x, y0 + y), 0) for x in range(8)) for y in range(8))
    tiles["slash"] = cut(72, 48, {6: 2, 9: 1})            # rcPer, between the ammo and its maximum
    tiles["dash"] = cut(80, 48, {6: 2, 9: 1})             # rcNone (one of its two dashes): no ammo
    tiles["heart"] = cut(0, 40, {8: 3, 7: 1})             # rcCase's heart (palette 0: the weapon's colour)
    return tiles
FONT3x5 = {
    "L": ["2..", "2..", "2..", "2..", "222"], "E": ["222", "2..", "22.", "2..", "222"],
    "V": ["2.2", "2.2", "2.2", "2.2", ".2."], "U": ["2.2", "2.2", "2.2", "2.2", "222"],
    "P": ["222", "2.2", "222", "2..", "2.."], "!": [".2.", ".2.", ".2.", "...", ".2."],
    "D": ["22.", "2.2", "2.2", "2.2", "22."], "O": ["222", "2.2", "2.2", "2.2", "222"],
    "W": ["2.2", "2.2", "2.2", "222", "2.2"], "N": ["22.", "2.2", "2.2", "2.2", "2.2"],
    "+": ["...", ".2.", "222", ".2.", "..."], " ": ["...", "...", "...", "...", "..."],
    "B": ["22.", "2.2", "22.", "2.2", "22."], "S": [".22", "2..", ".2.", "..2", "22."],
}
def text_tile(pair):
    """two 3x5 letters in one 8x8 tile, white with a black shadow (Cave Story's caret text)"""
    px = [[0] * 8 for _ in range(8)]
    for k, ch in enumerate(pair):
        for y, row in enumerate(FONT3x5[ch]):
            for x, c in enumerate(row):
                if c == "2":
                    px[y + 1][k * 4 + x] = 2
    for y in range(7, -1, -1):
        for x in range(7, -1, -1):
            if px[y][x] == 2:
                for dy, dx in ((1, 0), (0, 1), (1, 1)):
                    if y + dy < 8 and x + dx < 8 and px[y + dy][x + dx] == 0:
                        px[y + dy][x + dx] = 1
    return tuple(tuple(r) for r in px)
# The HUD's existing Lv tile supplies the prefix. Compact notices free three
# old bar tiles for the Star and the terminal's distinct right-hand halves.
TEXT_PAIRS = ["UP", "! ", "DO", "WN", "+ "]
HUD_ORDER = [f"d{d}" for d in range(10)] + ["lv"] + [f"bar{f}" for f in range(0, 9, 2)] + ["slash", "dash", "heart"]

# EXP crystal (Npc/NpcSym.pbm row y=16, 6 spinning frames), drawn by crystal objects (type 2)
CRYSTALS = {"exp0": (0, 16)}     # 1 of the 6 spin frames (tile budget: the HUD, user 2026-10-29)
CRYSTAL_PAL = {4: 3, 3: 1}         # light orange -> pale yellow, orange edge -> black (palette 1)
EXTRA_ANIMS[0x4A] = (4, list(CRYSTALS))

# Phase 8 weapons: their bullets use the weapon page, sprite tiles $90-$9F (PPU $1900),
# which MM4 reloads per weapon (graphics set $30 + weapon, bank $28). A weapon whose
# levels look different gets one 16-tile page per look; weapons.asm streams the right
# page in when the level changes. Pages go in bank WEAPON_BANK from $8000.
WEAPON_BANK = 0x48                   # (bank $46 holds the weapon code from $8800)
WEAPON_TILE0 = 0x90
# Fireball (Bullet.pbm): Lv1 4 spin frames; Lv2/3 3 frames. Palette 0 = the weapon's
# colours: 2 white, 3 the level's fire colour (weapons.asm sets it).
FIRE_PAL = {5: 2, 10: 3, 11: 3, 9: 2, 8: 3}
# Snake (Bullet.pbm): Lv1 3 frames of a turning green square (colour 3 = green);
# Lv2/3 use the Fireball's Lv2/3 page (Cave Story draws both from the same cells).
SNAKE_PAL = {2: 3, 3: 3, 4: 3}
# Missile Launcher (Bullet.pbm, ActBullet_Missile rect1-3): one 16x16 cell per direction
# (left, up, right, down). Lv1 and Lv3 share the thin missile (Lv3 is the same shape but
# for a 1 px tail; its blue comes from the level colour), Lv2 is the fat one. Outline and
# dark green -> black, white -> white, the body colour -> the level colour.
MISSILE_PAL = {7: 1, 3: 1, 5: 2, 9: 2, 4: 3, 8: 3}
# Explosion smoke (NpcSym.pbm, ActNpc004 rcUp): 2 of its 7 frames fit beside the missile,
# the full white puff and the breaking one, in palette 1 (black, white, skin): white ->
# white, the oranges -> skin, brown and dark red -> black.
SMOKE = {"sheet": "Npc/NpcSym.pbm", "cmap": {15: 2, 4: 3, 3: 3, 2: 1, 12: 1}, "pal": 1}
MISSILE_DIRS = ("l", "u", "r", "d")
def missile_page(row):
    cells = {f"mis{row}{d}": (16 * i, 16 * row, {"cut": "bbox"}) for i, d in enumerate(MISSILE_DIRS)}
    if row == 0:        # (page space for the HUD icon: right / down drawn as left / up mirrored)
        cells["mis0r"] = (0, 0, {"mirror": ("mis0l", "h")})
        cells["mis0d"] = (16, 0, {"mirror": ("mis0u", "v")})
    cells[f"smoke{row}a"] = (80, 48, SMOKE)
    cells[f"smoke{row}b"] = (32, 128, SMOKE)
    return cells
# Bubbler (Bullet.pbm, ActBullet_Bubblin1-3 / Spine rects): 8x8 frames. Lv1 green rings and
# Lv2 blue bubbles on one page, Lv3's bubbles and the spines on the other. Dark green
# -> black, white and pale blue -> white, the light green / blue -> the level colour.
BUBBLE_PAL = {3: 1, 4: 3, 5: 2, 8: 3, 9: 2}
B8 = {"size": 8}
# Blade (Bullet.pbm, ActBullet_Sword1-3 / Edge rects): Lv1 16x16, Lv2 / Lv3 / slashes 24x24.
# Facing right is the left frames mirrored (exact for Lv1 and the slashes). Tiles holding a
# single pixel are left out (1 px each, to fit the 14 tiles); since the HUD icon (10 tiles
# a page) also Lv2's tiles under 4 px, the King's blade's under 6, the slashes' under 12.
BLADE_PAL = {6: 1, 7: 1, 2: 1, 3: 1, 5: 2, 9: 2, 8: 3, 4: 3}   # navy, dark blue/green -> black; pale -> white; blue / light green -> the level colour
B24 = {"size": 24, "min_px": 2}
B24_4, B24_6, B24_12 = ({"size": 24, "min_px": n} for n in (4, 6, 12))   # (page space for the HUD icon)
# Spur trail (Bullet.pbm, ActBullet_SpurTail rects, 8x8): frames 0 and 1 of the three per
# level (the laser head is the Polar Star's shot, ActBullet_Spur), in the shots' palette 1
SPUR_PAL = {5: 2, 8: 3, 7: 1}
SPUR8 = {"size": 8, "pal": 1}
def spur_cells():
    cells = {}
    for name, x, y in (("t1h", 192, 32), ("t1v", 192, 40), ("t2h", 216, 32), ("t2v", 216, 40), ("t3", 240, 32)):
        cells[f"spur_{name}0"] = (x, y, SPUR8)          # (frame 1, the fade, left out: page space)
    return cells
# Mirrored: Rush Jet's unflipped frame faces left (MM4 flips it going right), the sheet's
# rcRight faces right. 8 px lower: his head where Rush's back was, so Quote stands on it
# (MM4's own riding height; user's recording, 2026-10-29)
BALROG = {"sheet": "Npc/NpcGuest.pbm", "size": (40, 24), "min_px": 9, "flipx": True, "down": 8}
WEAPON_PAGES = {            # page -> (Bullet.pbm colour map, frames: name -> cell), in bank order from $8000
    "fire1": (FIRE_PAL, {f"fire1_{i}": (128 + 16 * i, 0) for i in range(4)}),
    "fire2": (FIRE_PAL, {f"fire2_{i}": (192 + 16 * i, 16) for i in range(3)}),
    "snake1": (SNAKE_PAL, {"snake1_a": (120, 80), "snake1_b": (136, 64), "snake1_c": (120, 64)}),
    "missile1": (MISSILE_PAL, missile_page(0)),      # Lv1 / Lv3
    "missile2": (MISSILE_PAL, missile_page(1)),      # Lv2
    "bubbler1": (BUBBLE_PAL, {**{f"bub1_{i}": (192 + 8 * i, 0, B8) for i in range(4)},
                              **{f"bub2_{i}": (192 + 8 * i, 8, B8) for i in range(4)}}),
    "bubbler2": (BUBBLE_PAL, {**{f"bub3_{i}": (240 + 8 * (i % 2), 16 + 8 * (i // 2), B8) for i in range(4)},
                              "spineh_0": (224, 0, B8), "spineh_1": (232, 0, B8),
                              "spinev_0": (224, 8, B8), "spinev_1": (232, 8, B8)}),
    "blade1": (BLADE_PAL, {f"blade1_{i}": (16 * i, 48) for i in range(4)}),          # Lv1 (right: mirrored)
    "blade2": (BLADE_PAL, {f"blade2_{i}": (160 + 24 * i, 48, B24_4) for i in range(4)}),  # Lv2 (right: mirrored)
    "blade3": (BLADE_PAL, {"blade3_k": (272, 0, B24_6),                                   # Lv3 King's blade
                           "edge_a": (24, 64, B24_12), "edge_b": (72, 64, B24_12)}),           # its slashes (2 of 5 frames)
    "spur1": (SPUR_PAL, spur_cells()),
    # Balrog (Npc/NpcGuest.pbm, ActNpc356 "Balrog rescue" rcRight, 2 frames), in Rush Jet's
    # set: Cossack 2's Rush Jet section (user). Palette E (docs/balrog_preview.png):
    # outline and navy -> black, greys and white -> white, orange / red -> orange
    "balrog1": ({97: 1, 98: 1, 99: 2, 100: 2, 101: 2, 102: 3, 103: 3},
                {"balrog_0": (240, 128, BALROG),
                 "balrog_1": (240, 152, {**BALROG, "alt": (128, (0,))})}),   # (16 tiles: only the
                                                    # left wing flaps; specks under 9 px left out)
}
# the weapon each page belongs to ($A0): its HUD icon (ArmsImage.pbm cell) goes in tiles
# $9A-$9D of every page (hud.asm), so a page holds 10 tiles of its own
PAGE_WEAPON = {"fire1": 5, "fire2": 5, "snake1": 4, "missile1": 6, "missile2": 6, "bubbler1": 7, "bubbler2": 7,
               "blade1": 10, "blade2": 10, "blade3": 10, "spur1": 11}   # (the Polar Star's
# icon goes in MM4's own page for it, tiles 10-13 of which are unused)
ARMS_CELL = {0: 2, 4: 1, 5: 3, 6: 5, 7: 7, 10: 9, 11: 13}
PAGE_OWN = 10
BLANK_TILE = 0x6F           # empty in MM4's player page, which keeps it (a spacer some effects use)
def icon_tiles(a0):
    """ArmsImage.pbm 16x16 -> 4 tiles in palette 0 (1 black, 2 white, 3 the weapon's colour):
    the navy box and dark lines black, pale ones white, the rest the weapon colour"""
    b = Bmp(CS + "ArmsImage.pbm")
    def c(x, y):
        r, g, bl = b.rgb(16 * ARMS_CELL[a0] + x, y)
        if x in (0, 15) or y in (0, 15) or max(r, g, bl) < 110:
            return 1
        if min(r, g, bl) > 140:
            return 2
        return 3
    return [tuple(tuple(c(tx + x, ty + y) for x in range(8)) for y in range(8)) for ty in (0, 8) for tx in (0, 8)]
# MM4 graphics sets now loading one of these pages (the weapon's Lv1 look)
WEAPON_SETS = {0x32: "balrog1", 0x34: "snake1", 0x35: "fire1", 0x36: "missile1", 0x37: "bubbler1", 0x3A: "blade1", 0x3B: "spur1"}   # graphics set $30 + $A0 (hack/weapons.asm)
CS_SLOTS = [0, 4, 5, 6, 7, 10, 11]                # $A0 of the Cave Story weapons
# The boss bar's "Boss" label (Cave Story's caret-text style) sits in the last two
# tiles of every weapon page that has them free; weapons.asm's Quote_HasLabel says which.
LABEL_TILES = (0x9E, 0x9F)
LABEL_PAIRS = ("BO", "SS")
# $53-$60 all point at one dummy anim in MM4's bank: free
EXTRA_ANIMS[0x53] = (1, [f"fire1_{i}" for i in range(4)])          # Lv1 (mirrored when facing right)
EXTRA_ANIMS[0x54] = (1, [f"fire2_{i}" for i in range(3)])          # Lv2/3 moving left
EXTRA_ANIMS[0x55] = (1, [f"fire2_{i}" for i in (2, 1, 0)])         # Lv2/3 moving right (spins back, unmirrored)
# Snake Lv1: Cave Story's rcLeft / rcRight, unmirrored, with its empty frame (None)
# (frame id 0 ends an MM4 anim and deletes the object, so the empty frame is a real
# frame of one blank tile from the Snake's page)
EXTRA_ANIMS[0x56] = (1, ["snake1_blank", "snake1_a", "snake1_b", "snake1_c"])  # moving left
EXTRA_ANIMS[0x57] = (1, ["snake1_c", "snake1_b", "snake1_a", "snake1_blank"])  # moving right / up / down
EXTRA_ANIMS[0x58] = (1, [f"fire2_{i}" for i in range(3)])          # Lv2/3 (same cells as the Fireball's)
# Missile Launcher: $59-$5C the thin missile (Lv1/3) left/up/right/down, $5D-$60 the fat
# one (Lv2); smoke puff frames (weapons.asm picks them by ActNpc004's frame number)
# $64/$65 on the Lv1/3 page, $66/$67 on the Lv2 page; $68/$69 blank (the explosion
# itself, which the smoke shows, and the puff's empty first frame)
for row in (0, 1):
    for i, d in enumerate(MISSILE_DIRS):
        EXTRA_ANIMS[0x59 + 4 * row + i] = (8, [f"mis{row}{d}"])
    EXTRA_ANIMS[0x64 + 2 * row] = (8, [f"smoke{row}a"])
    EXTRA_ANIMS[0x65 + 2 * row] = (8, [f"smoke{row}b"])
    EXTRA_ANIMS[0x68 + row] = (8, [f"missile{row + 1}_blank"])
# Bubbler: a frame every 4 Cave Story frames (5 here), the last one held for the bubble's
# life (Lv1 49, Lv2 73, Lv3 up to 121 frames); spines flip every 2 Cave Story frames
EXTRA_ANIMS[0x6A] = (5, ["bub1_0", "bub1_1", "bub1_2"] + ["bub1_3"] * 8)
EXTRA_ANIMS[0x6B] = (5, ["bub2_0", "bub2_1", "bub2_2"] + ["bub2_3"] * 13)
EXTRA_ANIMS[0x6C] = (5, ["bub3_0", "bub3_1", "bub3_2"] + ["bub3_3"] * 23)
EXTRA_ANIMS[0xA1] = (2, ["spineh_0", "spineh_1"])
EXTRA_ANIMS[0xA2] = (2, ["spinev_0", "spinev_1"])
# Blade: spin frames every 2 Cave Story frames; the King's blade and the slash frames are
# picked by weapons code (blade.asm)
EXTRA_ANIMS[0xA3] = (2, [f"blade1_{i}" for i in range(4)])
EXTRA_ANIMS[0xA4] = (2, [f"blade2_{i}" for i in range(4)])
EXTRA_ANIMS[0xA5] = (8, ["blade3_k"])
EXTRA_ANIMS[0xA6] = (8, ["edge_a"])
EXTRA_ANIMS[0xA7] = (8, ["edge_b"])
# Spur trail ($AD-$B6: MM4's entries there point at nothing): level 1-3 x (h, v) x frame 0/1
# (spur.asm picks them), $B7 blank (the beam's invisible hit boxes)
for i, n in enumerate(("t1h0", "t1h1", "t1v0", "t1v1", "t2h0", "t2h1", "t2v0", "t2v1", "t30", "t31")):
    EXTRA_ANIMS[0xAD + i] = (8, [f"spur_{n[:-1]}0"])
EXTRA_ANIMS[0xB7] = (8, ["spur1_blank"])
# Rush Jet ($24, slot 2) -> Balrog. Slot 3 / anim $26 remains Rush Marine.
EXTRA_ANIMS[0x24] = (6, ["balrog_0", "balrog_1"])
# Spur laser heads ($BB-$C0, unused by MM4): Bullet.cpp's rects are the Polar Star's
EXTRA_ANIMS.update({0xBB + i: (8, [n]) for i, n in enumerate(SHOTS)})

# Reward anim $70 keeps its original nine frame IDs and timing.
POSE_MAP.update({i: "rewardQuote" for i in range(0xBF, 0xC8)})

# --- palettes ------------------------------------------------------------
# palette 0 = body, recoloured per weapon: 1 outline, 2 light, 3 dark
# palette 1 = MM4's shared face palette: 1 black, 2 white ($30), 3 skin ($37)
QUOTE_BUSTER_PAL = (0x0F, 0x30, 0x16)
NES_RGB = {0x0F: (0, 0, 0), 0x30: (255, 254, 255), 0x16: (181, 49, 32), 0x37: (255, 239, 166)}
PREVIEW_PAL = {0: [None, NES_RGB[0x0F], NES_RGB[0x30], NES_RGB[0x16]],
               1: [None, NES_RGB[0x0F], NES_RGB[0x30], NES_RGB[0x37]]}
# MyChar.pbm index -> body colour (1 white, 2 face shading, 3 outline/hair,
# 4 red, 5/6 green, 7 eyes). Face pixels are also drawn by the overlay.
Q_BODY = {0: 0, 1: 2, 2: 2, 3: 1, 4: 3, 5: 2, 6: 2, 7: 1, 10: 1}   # 10 = dark hand (hurt pose)
# face overlay (palette 1): white -> white, shading -> skin, eyes -> black
Q_FACE = {1: 2, 2: 3, 7: 1}
FACE_ROWS = range(3, 8)      # head rows below the cap brim, same on every frame
GUN_BODY = {0: 0, 1: 2, 2: 2}


def load_frame(q, arms, col, gun, bob):
    """Composite one left-facing frame. Returns {(x, y): (body, overlay)}."""
    px = {}
    cell_x, cell_y = -8, FEET - 16
    if gun:
        gy = GUN_ROW[gun] * 16 + (1 if bob else 0)
        for y in range(16):
            for x in range(24):
                if gy + y >= arms.h:
                    continue
                c = GUN_BODY.get(arms.px(POLAR_STAR_X + x, gy + y), 0)
                if c:
                    px[(cell_x - 8 + x, cell_y + GUN_DY[gun] + y)] = (c, 0)
    src = [[q.px(col * 16 + x, y) for x in range(16)] for y in range(16)]
    # only frames that show a face (eyes or shading) get the overlay; the back view has none
    has_face = any(src[y][x] in (2, 7) for y in FACE_ROWS for x in range(16))
    for y in range(16):
        for x in range(16):
            i = src[y][x]
            if i == 0:
                continue
            ov = Q_FACE.get(i, 0) if has_face and y in FACE_ROWS else 0
            px[(cell_x + x, cell_y + y)] = (Q_BODY.get(i, 1), ov)
    return px


def tiles_from(pixels, layer):
    """Cut one layer into 8x8 tiles placed from its bounding box. -> [(dx, dy, rows)]"""
    pts = {p: v[layer] for p, v in pixels.items() if v[layer]}
    if not pts:
        return []
    x0 = min(x for x, _ in pts); y0 = min(y for _, y in pts)
    x1 = max(x for x, _ in pts); y1 = max(y for _, y in pts)
    out = []
    for ty in range(y0, y1 + 1, 8):
        for tx in range(x0, x1 + 1, 8):
            rows = tuple(tuple(pts.get((tx + x, ty + y), 0) for x in range(8)) for y in range(8))
            if any(any(r) for r in rows):
                out.append((tx, ty, rows))
    return out


def chr_bytes(rows):
    lo = bytes(sum(((rows[y][x] & 1) << (7 - x)) for x in range(8)) for y in range(8))
    hi = bytes(sum(((rows[y][x] >> 1) << (7 - x)) for x in range(8)) for y in range(8))
    return lo + hi


def hflip(rows):
    return tuple(tuple(reversed(r)) for r in rows)


def vflip(rows):
    return tuple(reversed(rows))


def bank_base():
    """CPU address each bank is assembled at, from the disassembly's 'bank'/'org' lines."""
    import glob, re
    base, cur = {}, None
    for f in glob.glob("megaman4-disassembly/bank*.asm"):
        for line in open(f, encoding="latin-1"):
            mb = re.match(r"bank \$([0-9A-F]+)", line)
            if mb:
                cur = int(mb.group(1), 16)
                continue
            mo = re.match(r"org \$([0-9A-F]+)", line)
            if mo and cur is not None and cur not in base:
                base[cur] = int(mo.group(1), 16)
    return base


def free_tile_slots(m):
    """CHR slots $00-$7F that only Mega Man's own (replaced) poses use."""
    keep_ids = {k for k, v in POSE_MAP.items() if v is None}
    used_by_player, reserved = set(), set()
    for a in range(0x00, 0x40):
        p, hdr, dur, frames = anim(m, a)
        for f in frames:
            if not f:
                continue
            tiles = {t for t, _ in sprite(m, f, bool(hdr & 0x80))[2]}
            if f in POSE_MAP and f not in keep_ids:
                used_by_player |= tiles
            else:
                reserved |= tiles
    return sorted(t for t in used_by_player - reserved if t < 0x80)


def main():
    q = Bmp(CS + "MyChar.pbm")
    arms = Bmp(CS + "Arms.pbm")
    m = Mapper(0x0C, 0x0D)

    # --- frames -> tiles + sprite lists ---
    frames = {}
    for name, (col, gun, bob) in QUOTE_FRAMES.items():
        frames[name] = load_frame(q, arms, col, gun, bob)

    bullets = Bmp(CS + "Bullet.pbm")
    for name, (bx, by) in SHOTS.items():
        frames[name] = {(x - 8, y - 8): (0, SHOT_PAL[bullets.px(bx + x, by + y)])
                        for y in range(16) for x in range(16) if bullets.px(bx + x, by + y)}

    sym = Bmp(CS + "Npc/NpcSym.pbm")
    for name, (cx, cy) in CRYSTALS.items():
        pts = {(x, y): sym.px(cx + x, cy + y) for y in range(16) for x in range(16) if sym.px(cx + x, cy + y)}
        x0 = (min(x for x, _ in pts) + max(x for x, _ in pts) + 1) // 2      # centre each frame
        y0 = (min(y for _, y in pts) + max(y for _, y in pts) + 1) // 2
        frames[name] = {(x - x0, y - y0): (0, CRYSTAL_PAL.get(c, 1)) for (x, y), c in pts.items()}

    # weapon pages: their own tile numbering from WEAPON_TILE0, one page each
    weapon_lists, weapon_pages, sheets = {}, {}, {"Bullet.pbm": bullets}
    for page, (cmap, cells) in WEAPON_PAGES.items():
        ids, data = {}, []
        def wtile(rows):
            for variant, bits in ((rows, 0), (hflip(rows), 0x40), (vflip(rows), 0x80), (vflip(hflip(rows)), 0xC0)):
                if variant in ids:
                    i, f = ids[variant]
                    return i, f ^ bits
            if len(data) >= (PAGE_OWN if page in PAGE_WEAPON else 16):
                sys.exit(f"quote2chr: weapon page {page} needs more than {PAGE_OWN} tiles (4 are its HUD icon, 2 the boss label)")
            ids[rows] = (WEAPON_TILE0 + len(data), 0)
            data.append(rows)
            return ids[rows]
        for name, cell in cells.items():
            bx, by = cell[:2]
            opt = cell[2] if len(cell) > 2 else {}
            sheet = sheets.setdefault(opt.get("sheet", "Bullet.pbm"), Bmp(CS + opt.get("sheet", "Bullet.pbm")))
            if "mirror" in opt:             # another frame of this page, flipped (same tiles)
                src, how = opt["mirror"]
                weapon_lists[name] = [(t, f ^ 0x40, dy, -dx - 8) if how == "h" else (t, f ^ 0x80, -dy - 8, dx)
                                      for t, f, dy, dx in weapon_lists[src]]
                continue
            cm, pal = opt.get("cmap", cmap), opt.get("pal", 0)
            px = lambda x, y: cm[sheet.px(bx + x, by + y)] if 0 <= x < 16 and 0 <= y < 16 and sheet.px(bx + x, by + y) else 0
            if opt.get("size") == (40, 24):  # a 40x24 cell (Balrog): 5x3 tiles around its centre
                alt_y, alt_cols = opt.get("alt", (by, ()))   # tile columns read from another frame
                mir = opt.get("flipx", False)               # the sheet's frame faces the other way
                def px(x, y):
                    if not (0 <= x < 40 and 0 <= y < 24):
                        return 0
                    sx = 39 - x if mir else x
                    return cm.get(sheet.px(bx + sx, (by if sx // 8 in alt_cols else alt_y) + y), 0)
                down = opt.get("down", 0)                   # drawn this many px lower
                lst = []
                for dy in (-12, -4, 4):
                    for dx in (-20, -12, -4, 4, 12):
                        rows = tuple(tuple(px(20 + dx + x, 12 + dy + y) for x in range(8)) for y in range(8))
                        if sum(1 for r in rows for v in r if v) >= opt.get("min_px", 1):
                            t, f = wtile(rows)
                            lst.append((t, f | pal, dy + down, dx))
                weapon_lists[name] = lst
                continue
            if opt.get("size") == 24:       # a 24x24 cell: 3x3 tiles around its centre
                px = lambda x, y: cm[sheet.px(bx + x, by + y)] if 0 <= x < 24 and 0 <= y < 24 and sheet.px(bx + x, by + y) else 0
                grid = [(dy, dx) for dy in (-12, -4, 4) for dx in (-12, -4, 4)]
                lst = []
                for dy, dx in grid:
                    rows = tuple(tuple(px(12 + dx + x, 12 + dy + y) for x in range(8)) for y in range(8))
                    if sum(1 for r in rows for v in r if v) >= opt.get("min_px", 1):
                        t, f = wtile(rows)
                        lst.append((t, f | pal, dy, dx))
                weapon_lists[name] = lst
                continue
            if opt.get("size") == 8:        # an 8x8 cell: one tile, centred
                px = lambda x, y: cm[sheet.px(bx + x - 4, by + y - 4)] if 4 <= x < 12 and 4 <= y < 12 and sheet.px(bx + x - 4, by + y - 4) else 0
                grid = [(-4, -4)]
            elif opt.get("cut") == "bbox":  # tiles from the drawing's own corner (thin shapes: fewer tiles)
                pts = [(x, y) for y in range(16) for x in range(16) if px(x, y)]
                x0, y0 = min(x for x, _ in pts), min(y for _, y in pts)
                x1, y1 = max(x for x, _ in pts), max(y for _, y in pts)
                grid = [(y - 8, x - 8) for y in range(y0, y1 + 1, 8) for x in range(x0, x1 + 1, 8)]
            else:                           # cut on the 16x16 cell's own grid (shares more tiles)
                grid = [(dy, dx) for dy in (-8, 0) for dx in (-8, 0)]
            lst = []
            for dy, dx in grid:
                rows = tuple(tuple(px(8 + dx + x, 8 + dy + y) for x in range(8)) for y in range(8))
                if any(any(r) for r in rows):
                    t, f = wtile(rows)
                    lst.append((t, f | pal, dy, dx))
            weapon_lists[name] = lst
        weapon_lists[f"{page}_blank"] = [(BLANK_TILE, 0, -4, -4)]
        if page in PAGE_WEAPON:
            data += [()] * (PAGE_OWN - len(data)) + icon_tiles(PAGE_WEAPON[page]) + [text_tile(p) for p in LABEL_PAIRS]
        else:                               # (an MM4 slot's page: all 16 tiles its own)
            data += [()] * (16 - len(data))
        weapon_pages[page] = data

    # Large reward-screen Quote: source stand pose at 3x, facing the text.
    # One palette and at most six pieces/scanline; no face-overlay sprite layer.
    reward_chr = bytearray(0x1000)
    reward_list = []
    for ty in range(6):
        for tx in range(6):
            rows = tuple(tuple(Q_BODY.get(q.px(15 - (tx * 8 + x) // 3,
                                                (ty * 8 + y) // 3), 0)
                               for x in range(8)) for y in range(8))
            tile = ty * 6 + tx
            reward_chr[tile * 16:(tile + 1) * 16] = chr_bytes(rows)
            if any(any(r) for r in rows):
                reward_list.append((tile, 0, ty * 8 - 24, tx * 8 - 24))
    weapon_lists["rewardQuote"] = reward_list

    tile_ids, tile_data = {}, []        # rows -> (slot, flip bits)
    slots = free_tile_slots(m)

    def tile_for(rows):
        """-> (slot, attr flip bits) reusing a stored tile flipped either way"""
        for variant, bits in ((rows, 0), (hflip(rows), 0x40), (vflip(rows), 0x80), (vflip(hflip(rows)), 0xC0)):
            if variant in tile_ids:
                i, f = tile_ids[variant]
                return i, f ^ bits
        if len(tile_data) >= len(slots):
            sys.exit(f"quote2chr: needs more than the {len(slots)} free CHR slots")
        tile_ids[rows] = (slots[len(tile_data)], 0)
        tile_data.append(rows)
        return tile_ids[rows]

    sprite_lists = {}                   # name -> [(tile, attr, dy, dx)]
    for name, px in frames.items():
        lst = []
        for layer, pal in ((1, 1), (0, 0)):     # face overlay first = drawn on top
            for dx, dy, rows in tiles_from(px, layer):
                t, flip = tile_for(rows)
                lst.append((t, pal | flip, dy, dx))
        sprite_lists[name] = lst
    # mirrored variant for the ladder climb
    sprite_lists["back~"] = [(t, a ^ 0x40, dy, -dx - 8) for t, a, dy, dx in sprite_lists["back"]]

    # HUD tiles take the remaining player-page slots (only cutscene Mega Man used them)
    hud = hud_tiles()
    left = slots[len(tile_data):]
    if len(left) < len(HUD_ORDER):
        sys.exit(f"quote2chr: HUD needs {len(HUD_ORDER)} tiles, only {len(left)} slots left")
    hud_slot = dict(zip(HUD_ORDER, left))
    # caret text: what's left, then MM4's vertical HUD bar tiles $80-$84 (the boss bar
    # now uses the HUD's horizontal bar tiles)
    text_slots = left[len(HUD_ORDER):] + [0x80, 0x81, 0x82, 0x83, 0x84]
    if len(text_slots) < len(TEXT_PAIRS):
        sys.exit("quote2chr: not enough tiles for the LEVEL UP text")
    text_slot = dict(zip(TEXT_PAIRS, text_slots))

    # --- sprite bank copies: MM4's banks with Quote merged in ---
    # Everything MM4 draws from the copy keeps working byte-for-byte; only the
    # given pose ids are repointed at Quote's frames, and new anims / frames go
    # into space the replaced poses no longer use.
    def merge_bank(src_bank, pose_map, extra_anims, frames):
        rom = open("build/vanilla.nes", "rb").read()[16:]
        copy = bytearray(rom[(src_bank - 1) * 0x2000: (src_bank + 1) * 0x2000])          # CPU $8000-$BFFF
        def rd(a): return copy[a - 0x8000]
        HI = {0xB800: 0xBA00, 0xB900: 0xBB00, 0xBC00: 0xBD00, 0xBE00: 0xBF00}
        def ptr(lo, i): return rd(lo + i) | rd(HI[lo] + i) << 8
        def setp(lo, i, a):
            copy[lo + i - 0x8000] = a & 0xFF
            copy[HI[lo] + i - 0x8000] = a >> 8

        repointed = {k for k, v in pose_map.items() if v}
        override = set(extra_anims)
        used = set(range(0xB800, 0xC000))
        used_norm, used_osets, used_hi = set(), set(), set()
        for a in range(256):
            if a in override:
                continue
            ap = ptr(0xBE00, a)
            if not 0x8000 <= ap < 0xC000:
                continue
            hdr = rd(ap)
            n = (hdr & 0x7F) + 1
            used.update(range(ap, ap + 2 + n))
            tbl = 0xB900 if hdr & 0x80 else 0xB800
            for f in copy[ap + 2 - 0x8000: ap + 2 + n - 0x8000]:
                if not f:
                    continue
                if tbl == 0xB800:
                    used_norm.add(f)
                    if f in repointed:
                        continue
                else:
                    used_hi.add(f)
                sp = ptr(tbl, f)
                if not 0x8000 <= sp < 0xC000:
                    continue
                cnt = rd(sp) + 1
                used.update(range(sp, sp + 2 + 2 * cnt))
                for k in (rd(sp + 1), rd(sp + 1) + 1):
                    used_osets.add(k & 0xFF)
                    op = ptr(0xBC00, k & 0xFF)
                    if 0x8000 <= op < 0xC000:
                        used.update(range(op, op + 2 * cnt))
        runs = []
        for a in (a for a in range(0x8000, 0xC000) if a not in used):
            if runs and runs[-1][1] == a:
                runs[-1][1] = a + 1
            else:
                runs.append([a, a + 1])

        def put(data):
            for r in runs:
                if r[1] - r[0] >= len(data):
                    a = r[0]
                    r[0] += len(data)
                    copy[a - 0x8000: a - 0x8000 + len(data)] = data
                    return a
            sys.exit("quote2chr: out of space in the sprite bank copy")

        free_ids = [i for i in range(1, 256) if i not in used_norm]
        free_hi = [i for i in range(1, 256) if i not in used_hi]     # MM4's second frame table ($B900)
        free_osets = [k for k in range(0, 255) if k not in used_osets and k + 1 not in used_osets]
        def s(v): return v & 0xFF

        names = list(frames)
        frame_def = {}
        oset_of = {}                    # frames with the same piece offsets share an offset set
        for n in names:
            lst = frames[n]
            key = tuple((dy, dx) for _, _, dy, dx in lst)
            if key not in oset_of:
                k = free_osets.pop(0)
                free_osets[:] = [x for x in free_osets if x not in (k, k + 1, k - 1)]
                setp(0xBC00, k, put(bytes(b for dy, dx in key for b in (s(dy), s(dx)))))
                setp(0xBC00, k + 1, put(bytes(b for dy, dx in key for b in (s(dy), s(-dx - 8)))))
                oset_of[key] = k
            k = oset_of[key]
            frame_def[n] = put(bytes([len(lst) - 1, k]) + bytes(b for t, a, _, _ in lst for b in (t, a)))
        frame_id = {}
        for mm, n in pose_map.items():
            if n:
                setp(0xB800, mm, frame_def[n])
                frame_id.setdefault(n, mm)
        hi = set()                      # frames in the $B900 table (an anim's header bit 7 picks it)
        for n in names:
            if n not in frame_id:
                if free_ids:
                    frame_id[n] = free_ids.pop(0)
                    setp(0xB800, frame_id[n], frame_def[n])
                else:
                    frame_id[n] = free_hi.pop(0)
                    setp(0xB900, frame_id[n], frame_def[n])
                    hi.add(n)
        for a, (dur, fr) in extra_anims.items():
            inhi = {n in hi for n in fr}
            assert len(inhi) == 1, f"anim ${a:02X} mixes frame tables"
            setp(0xBE00, a, put(bytes([(len(fr) - 1) | (0x80 if True in inhi else 0), dur]) + bytes(frame_id[n] for n in fr)))

        return copy, frame_id, sum(r[1] - r[0] for r in runs)

    copy, frame_id, spare = merge_bank(0x0D, POSE_MAP, EXTRA_ANIMS, {**sprite_lists, **weapon_lists})
    # Existing E-tank metasprite $29 keeps its 16x16 layout but now needs four
    # distinct terminal tiles, rather than mirrored halves of the MM4 E icon.
    ep = copy[0x3829] | copy[0x3A29] << 8
    assert copy[ep - 0x8000] == 3, "E-tank must retain its four-sprite layout"
    copy[ep - 0x8000 + 2:ep - 0x8000 + 10] = bytes([0x8F, 1, 0x83, 1, 0x8E, 1, 0x84, 1])
    # cutscenes: Mega Man's standing / arms-raised poses in bank $0B (anims $23/$24)
    cut_frames = {n: sprite_lists[n] for n in sorted(set(CUTSCENE_POSES.values()))}
    cut_copy, _, cut_spare = merge_bank(0x0B, CUTSCENE_POSES, {}, cut_frames)

    # --- write asm ---
    os.makedirs(os.path.dirname(OUT_ASM), exist_ok=True)
    L = ["; generated by tools/quote2chr.py - do not edit", ""]
    L.append("; Quote's tiles over Mega Man-only CHR slots (bank $00 = PPU sprite tiles $00-$7F)")
    for rows in tile_data:
        t = tile_ids[rows][0]
        L += [f"bank $00", f"org ${0x8000 + t * 16:04X}",
              "  db " + ", ".join(f"${b:02X}" for b in chr_bytes(rows))]
    L += ["", "; HUD tiles (Phase 5b)"]
    for name in HUD_ORDER:
        L += ["bank $00", f"org ${0x8000 + hud_slot[name] * 16:04X}",
              "  db " + ", ".join(f"${b:02X}" for b in chr_bytes(hud[name]))]
    L += ["define HUD_DIGITS \"" + ",".join(f"${hud_slot[f'd{d}']:02X}" for d in range(10)) + "\""]
    L += ["define HUD_BARS \"" + ",".join(f"${hud_slot[f'bar{f}']:02X}" for f in range(0, 9, 2)) + "\""]
    L += [f"define HUD_LV ${hud_slot['lv']:02X}"]
    L += [f"define HUD_{n.upper()} ${hud_slot[n]:02X}" for n in ("slash", "dash", "heart")]
    L += ["", "; LEVEL UP / LEVEL DOWN / + text tiles"]
    for pair in TEXT_PAIRS:
        L += ["bank $00", f"org ${0x8000 + text_slot[pair] * 16:04X}",
              "  db " + ", ".join(f"${b:02X}" for b in chr_bytes(text_tile(pair)))]
    # One Whimsical Star frame from Star.cpp/MyChar.pbm. $82-$84 are retired
    # vertical HUD tiles freed by the compact notices; $85-$87 remain MM4's 1-up.
    star = tuple(tuple(0 if not q.px(192 + x, y) else
                       3 if max(q.rgb(192 + x, y)) >= 128 else 1 for x in range(8)) for y in range(8))
    reward_tiles = {0x82: star}
    for tile_id, sx, sy in ((0x8F, 288, 0), (0x83, 296, 0), (0x8E, 288, 8), (0x84, 296, 8)):
        reward_tiles[tile_id] = tuple(tuple(0 if not sym.px(sx + x, sy + y) else
            1 if sum(sym.rgb(sx + x, sy + y)) <= 100 else
            2 if sum(sym.rgb(sx + x, sy + y)) >= 450 else 3 for x in range(8)) for y in range(8))
    L += ["define HUD_STAR $82"]
    for tile_id, rows in reward_tiles.items():
        L += ["bank $00", f"org ${0x8000 + tile_id * 16:04X}",
              "  db " + ", ".join(f"${b:02X}" for b in chr_bytes(rows))]
    # boss rooms reload tiles $80-$8F from per-boss pages that start with the same
    # MM4 bar tiles: the text tiles there go into those pages too
    vr = open("build/vanilla.nes", "rb").read()[16:]
    bars = vr[0x0800:0x0850]
    bases = bank_base()
    for o in range(0, len(vr), 0x100):
        if o != 0x0800 and vr[o:o + 0x50] == bars:
            bank = o // 0x2000
            for tile_id, rows in reward_tiles.items():
                L += [f"bank ${bank:02X}", f"org ${bases[bank] + (o % 0x2000) + (tile_id - 0x80) * 16:04X}",
                      "  db " + ", ".join(f"${b:02X}" for b in chr_bytes(rows))]
            for pair in TEXT_PAIRS:
                if 0x80 <= text_slot[pair] < 0x85:
                    L += [f"bank ${bank:02X}", f"org ${bases[bank] + (o % 0x2000) + (text_slot[pair] - 0x80) * 16:04X}",
                          "  db " + ", ".join(f"${b:02X}" for b in chr_bytes(text_tile(pair)))]
    t = lambda *ps: ",".join(f"${text_slot[p]:02X}" for p in ps)
    L += [f'define TXT_UP "${hud_slot["lv"]:02X},{t("UP", "! ")},$6F,$6F"',
          f'define TXT_DOWN "${hud_slot["lv"]:02X},{t("DO", "WN")},$6F,$6F"',
          f"define TXT_PLUS ${text_slot['+ ']:02X}"]
    L += ["", f"; Quote's sprite bank pair ${NEW_BANK - 1:02X}/${NEW_BANK:02X}: MM4's $0C/$0D with Quote merged in"]
    for half, (bank, org) in enumerate(((NEW_BANK - 1, 0x8000), (NEW_BANK, 0xA000))):
        L += [f"bank ${bank:02X}", f"org ${org:04X}"]
        part = copy[half * 0x2000:(half + 1) * 0x2000]
        for i in range(0, 0x2000, 16):
            L.append("  db " + ", ".join(f"${b:02X}" for b in part[i:i + 16]))
    L += ["", "; player, shots/crystals, deflected shots and Rush/Balrog use the merged bank",
          "bank $3E", f"org ${0xDFFA + PLAYER_TYPE:04X}", f"  db ${NEW_BANK:02X}, ${NEW_BANK:02X}, ${NEW_BANK:02X}, ${NEW_BANK:02X}"]
    # World pickups still draw from MM4's original pair $0C/$0D. Update only the
    # E-tank's tile/attribute pairs there as well; no other metasprite changes.
    original_ep = m.b1(0xB800 + 0x29) | m.b1(0xBA00 + 0x29) << 8
    L += ["bank $0C", f"org ${original_ep + 2:04X}",
          "  db $8F,$01,$83,$01,$8E,$01,$84,$01"]
    L += ["", f"; cutscene sprite bank pair ${CUT_BANK - 1:02X}/${CUT_BANK:02X}: MM4's $0A/$0B, Mega Man's poses -> Quote"]
    for half, (bank, org) in enumerate(((CUT_BANK - 1, 0x8000), (CUT_BANK, 0xA000))):
        L += [f"bank ${bank:02X}", f"org ${org:04X}"]
        part = cut_copy[half * 0x2000:(half + 1) * 0x2000]
        for i in range(0, 0x2000, 16):
            L.append("  db " + ", ".join(f"${b:02X}" for b in part[i:i + 16]))
    vrom = open("build/vanilla.nes", "rb").read()[16:]
    def dffa(t):
        a = 0xDFFA + t
        return vrom[(0x3E if a < 0xE000 else 0x3F) * 0x2000 + (a & 0x1FFF)], a
    for t in range(0xD0):
        v, a = dffa(t)
        if v == 0x0B:
            L += [f"bank ${0x3E if a < 0xE000 else 0x3F:02X}", f"org ${a:04X}", f"  db ${CUT_BANK:02X}"]
    L += ["", f"; weapon tile pages (bank ${WEAPON_BANK:02X}), streamed into sprite tiles ${WEAPON_TILE0:02X}+",
          f"bank ${WEAPON_BANK:02X}"]
    for k, (page, data) in enumerate(weapon_pages.items()):
        L += [f"org ${0x8000 + k * 0x100:04X}", f"Quote_Page_{page}:"]
        for rows in data:
            L.append("  db " + ", ".join(f"${b:02X}" for b in (chr_bytes(rows) if rows else bytes(16))))
    L += ["Quote_PagesEnd:"]
    # the label in MM4's own weapon pages, where their last two tiles are empty
    L += ["", "; boss bar label in the Cave Story slots' MM4 weapon pages with tiles $9E/$9F free"]
    bases = bank_base()
    labels = [0] * 16
    for w in CS_SLOTS:
        r = lambda a: vrom[0x28 * 0x2000 + (a & 0x1FFF)]
        p = r(0xB800 + 0x30 + w) | r(0xB870 + 0x30 + w) << 8
        bank, _, src = r(p + 1), r(p + 2), r(p + 3)
        labels[w] = 1
        if w in PAGE_WEAPON.values():
            continue                    # the weapon's own pages (above) have the label
        if src >= 0xA0:
            bank, src = bank + 1, src - 0x20
        o = bank * 0x2000 + (src - 0x80) * 0x100
        if any(vrom[o + 0xA0: o + 0x100]):
            labels[w] = 0
            continue                    # MM4 uses them: no label until the slot is converted
        org = bases[bank] + (src - 0x80) * 0x100 + 0xA0
        L += [f"bank ${bank:02X}", f"org ${org:04X}  ; weapon {w}: HUD icon, boss label"]
        for rows in icon_tiles(w):
            L.append("  db " + ", ".join(f"${b:02X}" for b in chr_bytes(rows)))
        for pair in LABEL_PAIRS:
            L.append("  db " + ", ".join(f"${b:02X}" for b in chr_bytes(text_tile(pair))))
    L += ['define WEAPON_LABELS "' + ",".join(map(str, labels)) + '"   ; by $A0: page has the label']
    # Reward graphics set $16: preserve its background load, replace only the
    # sprite load (original bank $04, sixteen pages at $80 -> PPU $1000).
    assert vrom[0x28 * 0x2000 + 0x1B1F:][:11] == bytes.fromhex("ff 18 10 90 00 04 10 80 10 ff 14")
    L += ["", "; isolated reward portrait CHR", f"bank ${REWARD_BANK:02X}", "org $8000"]
    for i in range(0, len(reward_chr), 16):
        L.append("  db " + ", ".join(f"${b:02X}" for b in reward_chr[i:i + 16]))
    L += ["bank $28", "org $BB24", f"  db ${REWARD_BANK:02X}"]
    # Initial portrait palette and all eight boss-colour flash records. Other
    # sprite palettes, background, font and all transition timing remain native.
    for record in range(9):
        L += ["bank $39", f"org ${0x92F0 + record * 16:04X}", "  db $0F,$30,$16"]

    # MM4 graphics sets that now load one of the weapon pages (WEAPON_SETS)
    vrom28 = lambda a: vrom[0x28 * 0x2000 + (a & 0x1FFF)]
    pages = list(WEAPON_PAGES)
    for st, page in WEAPON_SETS.items():
        sp = vrom28(0xB800 + st) | vrom28(0xB870 + st) << 8
        others = {vrom28(0xB800 + k) | vrom28(0xB870 + k) << 8 for k in range(0x70) if k != st}
        assert sp not in others and vrom28(sp) & 0x80, f"graphics set ${st:02X} is shared or has a palette"
        L += ["", f"; graphics set ${st:02X} (weapon {st - 0x30}): bank, pages, source page, PPU page",
              "bank $28", f"org ${sp + 1:04X}", f"  db ${WEAPON_BANK:02X}, $01, ${0x80 + pages.index(page):02X}, $19"]
    L += ["", "; Quote's colours as the buster palette (outline, light, dark)"]
    for bank, addr in ((0x3C, 0x9B04),):
        L += [f"bank ${bank:02X}", f"org ${addr:04X}", "  db " + ", ".join(f"${c:02X}" for c in QUOTE_BUSTER_PAL)]
    # stage-start palette sets: "0F 0F 2C 11 | 0F 0F 30 37" (player, face)
    rom = open("build/vanilla.nes", "rb").read()[16:]
    pat = bytes([0x0F, 0x0F, 0x2C, 0x11, 0x0F, 0x0F, 0x30, 0x37])
    i = rom.find(pat)
    while i >= 0:
        b, a = i // 0x2000, i % 0x2000
        base = bank_base()[b]
        L += [f"bank ${b:02X}", f"org ${base + a + 1:04X}", "  db " + ", ".join(f"${c:02X}" for c in QUOTE_BUSTER_PAL)]
        i = rom.find(pat, i + 1)
    open(OUT_ASM, "w").write("\r\n".join(L) + "\r\n")

    preview(sprite_lists, tile_ids)
    names = list(sprite_lists)
    print(f"cutscene bank copy: {cut_spare} bytes still free")
    print(f"{len(tile_data)} + {len(HUD_ORDER)} HUD tiles in {len(slots)} free slots; {len(names)} Quote frames; "
          f"{spare} bytes still free in the sprite bank copy")
    for n in names:
        print(f"  {n:8s} id ${frame_id[n]:02X}  {len(sprite_lists[n])} sprites")


def preview(sprite_lists, tile_ids):
    rows_by_tile = {v[0]: r for r, v in tile_ids.items()}
    S, CW, CH = 4, 40, 36
    names = list(sprite_lists)
    W, H = CW * len(names), CH * 2
    img = [[(90, 140, 200) if (x // CW) % 2 else (70, 120, 180) for x in range(W)] for y in range(H)]
    for i, n in enumerate(names):
        for facing in (0, 1):
            ox, oy = i * CW + 20, facing * CH + 18
            for t, a, dy, dx in reversed(sprite_lists[n]):
                if facing:
                    a ^= 0x40; dx = -dx - 8
                r = rows_by_tile[t]
                for y in range(8):
                    for x in range(8):
                        c = r[7 - y if a & 0x80 else y][7 - x if a & 0x40 else x]
                        col = PREVIEW_PAL[a & 3][c]
                        if col and 0 <= ox + dx + x < W and 0 <= oy + dy + y < H:
                            img[oy + dy + y][ox + dx + x] = col
    raw = b"".join(b"\0" + b"".join(bytes(c) * S for c in row) for row in img for _ in range(S))
    def chunk(k, d): return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
    open(OUT_PNG, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W * S, H * S, 8, 2, 0, 0, 0))
                              + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    main()
