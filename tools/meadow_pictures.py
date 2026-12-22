"""Pictures of tools/meadow_tiles.py's art: tiles_sheet.png (every tile, labelled) and tiles_mock.png (meadow, cave and ruin screens).
MEGAMAN_SHEET=<the user's sheet> puts Mega Man in the mock.   python3 -I tools/meadow_tiles.py <directory>"""
import os
import numpy as np
from PIL import Image, ImageDraw
import meadow_tiles as M

MOCK = {
 "meadow": ("out", "plain", ["................"] * 7 + [
    "..===...........", "................", "................", "..............##", "....====......##", ",.............##", "####..#####^^^##", "####..##########", "####..##########"]),
 "stones": ("out", "stones", ["................"] * 6 + [
    ".###............", "................", "................", "................", "............##..", "...........###..", ".,.r,.,..,.###.,", "##WW##########H#", "##WW##########H#", "##WW##########H#"]),
 "ruin": ("out", "plain", ["................", "................", "RR............RR", "RO............OR", "RRR(......)RRRRR", "IIRP......P..III", "R.RP......P....I", "..RP..==..P.....",
    "..RP......P.....", "....H.....P..R..", "....H.....P.RR..", "R...H..RRRRRIR..", "RR,.H.,RRRRRIR,.", "################", "################", "################"]),
 "cave": ("cave", None, ["################", "######..FF..####", "####....FF....##", "#.......FF.....#", "#..,....FF..==.#", "####....FF......", "#.......FF......", "#....#..FF..###H",
    "#.......FF....#H", "#..==...FF....#H", "#.......FF.,..#H", "##...##WFFW####H", "##...##WWWW####.", "##^^^###########", "################", "################"]),
 "cave2": ("cave", None, ["################", "################", "RRRRR#vvvv######", "R...R......#####", "R...R.........##", "R)........==...#", "P..............#", "P...###........#",
    "P..........,...#", "P.........###..#", "P...,.....###...", "RRRRRR...####...", "##########^^####", "################", "################", "################"]),
 "trees": ("out", "trees", ["................"] * 5 + ["......====......", "................", "................", "................", "..........====..", "................", "......###.......", ".m,..#####..r.,.", "############WWW#", "############WWW#", "############WWW#"]),
}

def hero(im, x, foot, scale=1):
    path = os.environ.get("MEGAMAN_SHEET")
    if path:
        f = Image.open(path).convert("RGBA").crop((58, 8, 77, 32)); im.paste(f, (x, foot - 24), f)

HERO = {"meadow": (28, 208), "stones": (100, 208), "ruin": (150, 176), "cave": (190, 176), "cave2": (64, 176), "trees": (100, 176)}

def main(out):
    os.makedirs(out, exist_ok=True)
    cells = [(t, n, p, q) for t in ("out", "cave") for n, (p, q) in M.TILES[t].items()]; cols = 12; rows = -(-len(cells) // cols)
    sheet = Image.new("RGB", (cols * 100, rows * 68), (40, 40, 48)); d = ImageDraw.Draw(sheet)
    for i, (t, n, p, q) in enumerate(cells):
        x, y = i % cols * 100, i // cols * 68; im = Image.fromarray(M.rgb(q, np.full((1, 1), p, np.uint8), t)).resize((48, 48), 0)
        sheet.paste(im, (x + 26, y + 2)); d.text((x + 2, y + 52), ("c:" if t == "cave" else "") + n, fill=(255, 255, 255))
    sheet.save(f"{out}/tiles_sheet.png")
    ims = []; done = {}
    for k, (t, l, r) in MOCK.items():
        img, pal = M.compose(r, t, l or "trees"); im = Image.fromarray(M.rgb(img, pal, t)).crop((0, 0, 256, 240)); hero(im, *HERO[k]); ims.append(im); done[k] = img
        n = min((max(len(M.patterns(img, (0, j + 1))), len(M.patterns(img, (j, 16)))), j) for j in range(2, 14))
        print(k, f"{len(M.patterns(img))} patterns" + (f", split at row {n[1]}: {n[0]} in the fuller half" if t == "out" else ""), "landmark clashes:", M.clashes(r, l) if l else [])
    for a in (("meadow", "trees"), ("stones", "trees"), ("meadow", "ruin"), ("ruin", "trees")): print("one room with", " + ".join(a), "-> sky set, ground set, split row:", M.room([done[k] for k in a]))
    m = Image.new("RGB", (3 * 256 + 16, 2 * 240 + 8), (40, 40, 48))
    for i, im in enumerate(ims): m.paste(im, (i % 3 * 264, i // 3 * 248))
    m.resize((m.width * 3, m.height * 3), 0).save(f"{out}/tiles_mock.png")

ARENA = ["R..............R"] * 12 + ["RRRRRRRRRRRRRRRR"] * 3
CORRIDOR = ["R..............R"] * 8 + ["R..............D"] * 4 + ["RRRRRRRRRRRRRRRR"] * 3
def arena_gif(out, scale=3):
    """the arena at its real speed: 10 game frames a step (10 / 60 s; a GIF counts in 1 / 100 s)"""
    ims = []
    for k in range(M.STEPS):
        im = Image.fromarray(M.rgb(*M.compose(ARENA, "out", "arena", 22, k), "out")).crop((0, 0, 256, 240)); hero(im, 52, 192); ims.append(im.resize((256 * scale, 240 * scale), 0))
    ref = ims[0].quantize(64, dither=0); ims = [i.quantize(palette=ref, dither=0) for i in ims]
    ims[0].save(f"{out}/arena_mill.gif", save_all=True, append_images=ims[1:], duration=170, loop=0); return ims
