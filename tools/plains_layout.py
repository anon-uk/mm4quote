"""Stage 2's own layout (user, 2026-12-22: an original stage, only loosely a grassy knight's-tale one). Nothing here is taken
from MM4's Drill Man map or from Shovel Knight's; only the last three screens (approach, corridor, arena) keep their old shape.
Theme: open meadow -> down a dry well -> flooded gallery -> climb out -> windy hill -> ruined tower and rampart -> boss gate.
Two ideas: gusts that carry Mega Man while he is in the air (hack/plains_wind.asm), and floaty jumps under water. Each is met
where nothing can go wrong (screens 2, 6), then over hazards (13-14, 7), then as a test (19, 9).

16 x 15 cells a screen (row 15 repeats row 14):
  . air   # ground or rock   R masonry   = plank (all solid)   H ladder   ^ spikes   v hanging spikes   W water
  F waterfall (air) in caves   , r O decoration (tools/meadow_tiles.py CELLS)   D gate; E F the wall behind Mega Man in 21 and 22
    python3 -I tools/plains_layout.py plan OUT.png"""
import sys

# first screen, last screen, room flags ($B530: $20 scrolls sideways, $40/$80 entered from above/below, $10 behind a gate), look
ROOMS = [(0, 3, 0x20, "meadow"), (4, 5, 0x40, "cave"), (6, 9, 0x60, "water"), (10, 11, 0x80, "cave"), (12, 14, 0xA0, "hill"),
         (15, 16, 0x20, "ruin"), (17, 17, 0x80, "tower"), (18, 20, 0xA0, "rampart"), (21, 21, 0x30, "rampart"), (22, 22, 0x30, "rampart")]
CHECKPOINTS = [(12, 4), (21, 8)]                       # (screen, room) of the middle and the boss checkpoint
# wind by screen: 1 blows right, 2 left, 3 turns with every gust
WIND = {2: 1, 13: 1, 14: 2, 18: 3, 19: 3}

A = "................"
G = "################"
def grid(text):
    rows = [r.strip() for r in text.strip().splitlines()]
    assert len(rows) == 15 and all(len(r) == 16 for r in rows), text
    return rows + [rows[-1]]
top = lambda n, *rest: "\n".join([A] * n + list(rest))

S = {
0: top(11, "............####", G, G, G),
1: top(8, "................", "......####......", "......####......", "##...,........r.", G, G, G),     # over the outcrop or slide under it
2: top(10, ".,............,.", "#####.....######", "#####.....######", G, G),                    # the first gusts: a ditch, no danger
3: top(6, "..............RR", "..............RR", "..............RR", "..............RR", ".,.........#..RR", "####..,....#H.RR", "############H.##", "############H.##", "############H.##"),   # the old well
4: """############H.##
      ############H.##
      #FF.........H..#
      #FF.........H..#
      #FF............#
      #FF..###########
      #FF..###########
      #FF............#
      ####...........#
      ####....####...#
      #...........####
      #.,.........####
      #######..#######
      #######..#######
      #######..#######""",
5: """#######..#######
      #######..#######
      #............FF#
      #............FF#
      #.....####...FF#
      #............FF#
      #............FF#
      #............FF#
      #...############
      #..............#
      #..............#
      #........^^^...#
      #...############
      #...############
      #...############""",
6: """#...############
      #...############
      #...############
      #.........FF....
      #.........FF.,..
      #.........FF####
      #WWWWWWWWWWW####
      #WWWWWWWWWWW####
      #WWWWWWWWWWW####
      #WWWWWW#########
      #WWWWWW#########
      #WWWWWW#########
      ################
      ################
      ################""",
7: """################
      ################
      ################
      .......#########
      .,.....#########
      ####...#########
      ####WWW#########
      ####WWWvvvvvvv##
      ####WWWWWWWWWWWW
      ####WWWWWWWWWWWW
      ####WWWWWWWWWWWW
      ####WWWWW#WW#WWW
      ################
      ################
      ################""",
8: """################
      ################
      ##########......
      ##########......
      ##########......
      ##########WWWWWW
      ##########WWWWWW
      ##########WWWWWW
      WWWW######WWWWWW
      WWWW######WWWWWW
      WWWW######WWWWWW
      WWWWWWWWWWWWWWWW
      ################
      ################
      ################""",
9: """############H###
      ############H###
      ............H..#
      ............H,.#
      ............####
      WWW##WWWWWWW####
      WWWvvWWWWWWW####
      WWWWWWWWWWWW####
      WWWWWWWWWWWW####
      WWWWWWWWWW######
      WWWW####WW######
      WWWW####^^######
      ################
      ################
      ################""",
10: """###H############
      #..H.........FF#
      #..H.........FF#
      ######.......FF#
      #............FF#
      #.......####.FF#
      #............FF#
      #...........####
      #.......^......#
      #.....#####....#
      #..............#
      #,.............#
      ############H###
      ############H###
      ############H###""",
11: """###########H####
      #..........H...#
      #..........H.,.#
      #.......########
      #............FF#
      #...###......FF#
      #............FF#
      #........####FF#
      #............FF#
      #....###....####
      #...........####
      #..............#
      ###H############
      ###H############
      ###H############""",
12: top(10, ".............,..", ".............###", "###########H####", "###########H####", "###########H####"),
13: top(10, "..,.............", "####...###.....#", "####...###.....#", "####...###.....#", "####...###.....#"),
14: top(10, "......==..==....", "####..........##", "####..........##", "####..........##", "####..........##"),
15: top(4, "...RRR..........", "...ROR..........", "...RRR..........", "...RRR..........", "...RRR..........", "...RRR.......RRR",
         "...RRR.......RRR", ".,...........RRR", G, G, G),
16: """.............HRR
      .............HRR
      .............HRR
      .............HRO
      .............HRR
      .............HRR
      .............HRR
      .............HRR
      .............HRR
      .........RR..HRR
      RRR...RR.RR..HRR
      RRR...RR.RR..HRR
      RRR^^^RR^RR#####
      ################
      ################""",
17: """RRRRRRRRRRRRHRRR
      R...RRR.....H..R
      R...ROR.....H..R
      R...RRR.....H..R
      R...RRR.....H..R
      R...........H..R
      RRHRRRRRRRRRRRRR
      RRH............R
      RRH............R
      RRH............R
      RRH............R
      RRH............R
      RRRRRRRRRRRRRHRR
      RRRRRRRRRRRRRHRR
      RRRRRRRRRRRRRHRR""",
18: top(9, "RRR.............", "ROR.............", "RRR.............", "RRRRRRRRRRRRHRRR", "RRRRRRRRRRRRHRRR", "RRRRRRRRRRRRHRRR"),
19: top(12, "RRR...RR...RR..R", "RRR...RR...RR..R", "RRR...RR...RR..R"),
20: "\n".join(["...............R"] * 8 + ["...............D"] * 4 + ["R" * 16] * 3),
21: "\n".join(["R..............R"] * 8 + ["F..............D"] + ["E..............D"] * 3 + ["R" * 16] * 3),
22: "\n".join(["R..............R"] * 8 + ["F..............R"] + ["E..............R"] * 3 + ["R" * 16] * 3),
}
# backdrop by screen (names: tools/meadow_tiles.py backdrop / cave_backdrop); a room group's sky and ground sets must fit (tools/plains_stage.py)
LANDMARK = {0: "trees", 1: "trees", 2: "stones", 3: "plain",                      # the opening forest
            4: "shaft", 5: "shaft", 6: "gallery", 7: "gallery", 8: "gallery", 9: "gallery", 10: "climb", 11: "climb",
            12: "trees", 13: "trees", 14: "trees", 15: "plain", 16: "plain",      # the windy hill, the ruin
            17: "arcade", 18: "grove", 19: "grove", 20: "grove", 21: "grove",     # the tower, the rampart, the corridor
            22: "arena"}                                                          # the turning windmill
SCREENS = [grid(S[i]) for i in range(23)]
room_of = lambda s: next(i for i, r in enumerate(ROOMS) if r[0] <= s <= r[1])
tileset = lambda room: "cave" if ROOMS[room][3] in ("cave", "water", "tower") else "out"
FLAGS = [f | (b - a) for a, b, f, _ in ROOMS]

# (screen, column, floor row it stands on, who); divedrakes: row they fly at and their habit (tools/shovel_stage_enemies.py)
# pickups: (screen, column, floor row, map id)
PICKUPS = [(5, 13, 12, 0x5A), (15, 4, 4, 0x56), (18, 1, 9, 0x7C)]
BOSS_ENTRANCE = (22, 0xD8, 0, 0x79)
ENEMIES = [(1, 12, 12, "beeto"), (3, 7, 12, "beeto"), (4, 10, 9, "blorb"), (5, 9, 8, "blorb"), (10, 5, 12, "boneclang"), (11, 9, 12, "blorb"),
           (18, 6, 12, "beeto"), (14, 8, 5, "divedrake:updown"), (15, 11, 12, "beeto"), (16, 5, 5, "divedrake:across"), (17, 6, 12, "boneclang"),
           (17, 10, 6, "blorb"), (19, 9, 4, "divedrake:follow"), (20, 9, 12, "beeto")]

HABIT = {"across": 0, "updown": 1, "follow": 2}
def spawns(ids):
    """every map object: (screen, X, Y, map id), in screen order; asserts that each one stands in free air on a floor"""
    out = [BOSS_ENTRANCE]
    for s, c, r, who in [(s, c, r, i) for s, c, r, i in PICKUPS] + ENEMIES:
        g = SCREENS[s]; name, _, habit = str(who).partition(":"); x = c * 16 + 8; free = lambda y, k: g[y][k] in ".,rFWPI()"
        if habit:
            x = x & 0xFC | HABIT[habit]; y = r * 16 + 8; assert all(free(r + a, c + b) for a in (0, 1) for b in (-1, 0, 1)), (s, c, r, who)
        else:
            tall = name == "boneclang"; y = r * 16 - (16 if tall else 8)
            wide = (0,) if isinstance(who, int) else (-1, 0, 1) if tall else (0, 1)
            assert all(free(r - 1 - a, c + b) and g[r][c + b] in "#R=" for a in range(1 + tall) for b in wide), (s, c, r, who)
        out.append((s, x, y, who if isinstance(who, int) else ids[name]))
    return sorted(out)

def places():
    """screen -> (column, row) of the screen on the whole map"""
    out, x, y = {}, 0, 0
    for r, (a, b, f, _) in enumerate(ROOMS):
        for s in range(a, b + 1):
            if s:
                if s == a and f & 0xC0 or not f & 0x20: y += 1 if f & 0x40 else -1
                else: x += 1
            out[s] = (x, y)
    return out

def plan(path):
    from PIL import Image, ImageDraw, ImageFont
    pos = places(); y0 = min(y for _, y in pos.values()); W = max(x for x, _ in pos.values()) + 1; H = max(y for _, y in pos.values()) - y0 + 1
    c, m, head = 10, 14, 70; im = Image.new("RGB", (W * (16 * c + m) + m, H * (15 * c + 30) + m + head), (34, 36, 44)); d = ImageDraw.Draw(im)
    f = lambda n: ImageFont.load_default(n)
    AIR = dict(meadow=(126, 188, 232), hill=(126, 188, 232), ruin=(126, 188, 232), rampart=(150, 178, 214), cave=(22, 20, 30), water=(22, 20, 30), tower=(44, 40, 56))
    SOLID = dict(meadow=(150, 98, 48), hill=(150, 98, 48), ruin=(150, 98, 48), rampart=(132, 128, 138), cave=(96, 74, 62), water=(78, 82, 98), tower=(132, 128, 138))
    who = dict(beeto=(236, 92, 60), blorb=(96, 220, 96), boneclang=(244, 240, 220), divedrake=(244, 120, 220))
    for s, (x, y) in pos.items():
        X, Y = m + x * (16 * c + m), head + (y - y0) * (15 * c + 30) + 16; look = ROOMS[room_of(s)][3]; g = SCREENS[s]
        for r in range(15):
            for k in range(16):
                ch = g[r][k]; q = (X + k * c, Y + r * c, X + k * c + c - 1, Y + r * c + c - 1)
                d.rectangle(q, fill={"#": SOLID[look], "=": (206, 160, 84), "W": (40, 96, 190), "F": (96, 160, 230) if look not in ("rampart",) else (230, 180, 40), "R": (150, 146, 156), "O": (110, 106, 118)}.get(ch, AIR[look]))
                if ch == "#" and r and g[r - 1][k] not in "#" and look in ("meadow", "hill", "ruin"): d.rectangle((q[0], q[1], q[2], q[1] + 3), fill=(92, 188, 60))
                if ch == "H":
                    d.line((q[0] + 1, q[1], q[0] + 1, q[3]), fill=(240, 220, 120)); d.line((q[2] - 1, q[1], q[2] - 1, q[3]), fill=(240, 220, 120)); d.line((q[0] + 1, q[1] + 4, q[2] - 1, q[1] + 4), fill=(240, 220, 120))
                if ch in "^v":
                    if look == "water": d.rectangle(q, fill=(40, 96, 190))
                    a, b = (q[3], q[1]) if ch == "^" else (q[1], q[3]); d.polygon([(q[0], a), (q[2], a), (q[0] + 4, b)], fill=(250, 250, 250))
                if ch in "DE": d.rectangle(q, fill=(230, 180, 40))
        for e, k, r, n in ENEMIES:
            if e == s:
                n0 = n.split(":")[0]; cy = Y + r * c - 6; d.ellipse((X + k * c - 5, cy - 5, X + k * c + 5, cy + 5), fill=who[n0], outline=(0, 0, 0))
        if s in WIND:
            for i in range(3):
                yy = Y + 22 + i * 12; xx = X + 40 + i * 14; d.line((xx, yy, xx + 46, yy), fill=(255, 255, 255), width=2)
                if WIND[s] & 1: d.polygon([(xx + 46, yy - 5), (xx + 46, yy + 5), (xx + 54, yy)], fill=(255, 255, 255))
                if WIND[s] & 2: d.polygon([(xx, yy - 5), (xx, yy + 5), (xx - 8, yy)], fill=(255, 255, 255))
        cp = {CHECKPOINTS[0][0]: "  CHECKPOINT", CHECKPOINTS[1][0]: "  BOSS CHECKPOINT"}.get(s, "")
        d.text((X, Y - 14), f"{s}  {look}{cp}", fill=(255, 236, 150), font=f(11))
    d.text((m, 8), "Stage 2, new layout: meadow - well - flooded gallery - climb - windy hill - ruin - rampart - boss", fill=(255, 255, 255), font=f(20))
    x = m
    for n, col in list(who.items()) + [("wind", (255, 255, 255)), ("water", (40, 96, 190)), ("plank", (206, 160, 84)), ("boss gate", (230, 180, 40))]:
        d.ellipse((x, 42, x + 12, 54), fill=col, outline=(0, 0, 0)); d.text((x + 17, 41), n, fill=(230, 230, 230), font=f(13)); x += 34 + 9 * len(n)
    im.save(path); print(path, im.size)

if __name__ == "__main__" and sys.argv[1:2] == ["plan"]: plan(sys.argv[2])
