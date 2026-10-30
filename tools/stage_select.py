"""The four-boss stage select (user, 2026-10-30): portraits, names, intro names, credits.
Writes hack/gen/stage_select.asm, used by hack/shovel_names.asm. Sources (none of the
third-party art is committed; without all of them the committed file is kept):
  SHOVEL_PORTRAIT  the user's 32x32 Shovel Knight helmet close-up (16x PNG)
  SMB3_DIR         a checkout of github.com/captainsouthbird/smb3: CHR/chr083.pcx, small
                   Mario standing (sprite pairs 2-3), pixel-doubled
  METROID_SRC      the user's Metroid source folder: MetroidGraphicsPage.txt, Samus facing
                   forward (Brinstar frame $8802: tiles $09/$09 mirrored, $19, $1A), doubled
  Misery           CSE2/game_english/data/Face.pbm (in the repo), her face (col 3, row 2),
                   48 -> 32 px (nearest)
Slots (MM4's grid): Shovel Knight = Drill (bottom middle), Misery = Toad (bottom left),
Mario = Pharaoh (middle left), Samus = Skull (top right).
Palettes: background 1 Mario (0F 37 16 30; the centre logo uses it too: skin, red, white star),
2 Misery (0F 0A 10 30), 3 Shovel (0F 1C 2C 30). Samus is all sprites (sprite palette 2,
0F 16 19 27: Metroid's own) over a blank frame; Misery's red eyes are sprites (palette 1),
Shovel's orange horns too (palette 3). Overlay lists replace MM4's per-boss lists, so MM4
still drops them once that boss is beaten.
    SHOVEL_PORTRAIT=... SMB3_DIR=... METROID_SRC=... python3 -I tools/stage_select.py [preview.png]
"""
import os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageOps
import plains2chr as P

OUT = "hack/gen/stage_select.asm"
A = lambda s: [0x9A if c == " " else ord(c) - ord("A") + 0x80 for c in s]   # MM4 font
BLANK = 0x10                                                              # stage-select blank tile

# --- palettes (bank $39 $872E + 2 * 32: background 0-3, sprite 0-3) -------------------
BG_PAL = {1: (0x0F, 0x37, 0x16, 0x30), 2: (0x0F, 0x0A, 0x10, 0x30), 3: (0x0F, 0x1C, 0x2C, 0x30)}
SPR_PAL = {1: (0x0F, 0x16, 0x30, 0x0F), 2: (0x0F, 0x16, 0x19, 0x27), 3: (0x0F, 0x27, 0x30, 0x1C)}

def nes(c): return tuple(P.NES[c])

def quantize(img, pal):
    """RGB image -> index grid by nearest colour of pal (list of RGB, index 0 = black)"""
    out = []
    for y in range(img.height):
        row = []
        for x in range(img.width):
            p = img.getpixel((x, y))
            row.append(min(range(len(pal)), key=lambda i: sum((a - b) ** 2 for a, b in zip(p, pal[i]))))
        out.append(row)
    return out

def chr_tile(px):
    lo = bytes(sum(((px[y][x] & 1) << (7 - x)) for x in range(8)) for y in range(8))
    hi = bytes(sum((((px[y][x] >> 1) & 1) << (7 - x)) for x in range(8)) for y in range(8))
    return lo + hi

def cells(grid):
    """32x32 index grid -> 16 8x8 cells, row-major"""
    return [[[grid[ty * 8 + y][tx * 8 + x] for x in range(8)] for y in range(8)] for ty in range(4) for tx in range(4)]

# --- the four portraits: 32x32 index grids ------------------------------------------
def shovel(path):
    COL = {(0, 0, 0): 0, (0, 102, 120): 1, (56, 180, 204): 2, (236, 238, 236): 3, (212, 136, 32): "o"}
    s = Image.open(path).convert("RGB").resize((32, 32), Image.NEAREST)
    return [[COL[s.getpixel((x, y))] for x in range(32)] for y in range(32)]

def mario(smb3):
    im = Image.open(Path(smb3) / "CHR" / "chr083.pcx")
    t = [im.crop((x, y, x + 8, y + 8)) for y in range(0, im.height, 8) for x in range(0, im.width, 8)]
    g = [[0] * 16 for _ in range(16)]
    for j, k in enumerate((2, 3)):                    # 8x16 sprite pairs: tile 2k over 2k+1
        for q in range(2):
            for y in range(8):
                for x in range(8):
                    g[q * 8 + y][j * 8 + x] = t[2 * k + q].getpixel((x, y))
    # SMB3 colours: 1 red, 2 skin, 3 black -> background palette 1 (37 skin, 16 red; 30 white: logo)
    remap = {0: 0, 1: 2, 2: 1, 3: 0}                  # his black = the backdrop; 3 stays the logo's white
    return [[remap[g[y // 2][x // 2]] for x in range(32)] for y in range(32)]

def samus(metroid):
    data = {}
    for line in open(Path(metroid) / "MetroidGraphicsPage.txt", encoding="latin1"):
        m = re.match(r"L([0-9A-F]{4}):\s*\.byte\s+(.*)", line)
        if m:
            for i, v in enumerate(x.strip() for x in m[2].split(";")[0].split(",") if x.strip()):
                data[int(m[1], 16) + i] = int(v[1:], 16)
    def tile(n):
        a = 0x8000 + n * 16
        return [[((data[a + y] >> (7 - x)) & 1) | (((data[a + 8 + y] >> (7 - x)) & 1) << 1) for x in range(8)] for y in range(8)]
    g = [[0] * 16 for _ in range(16)]
    for n, ox, oy, flip in ((0x09, 0, 0, False), (0x09, 8, 0, True), (0x19, 0, 8, False), (0x1A, 8, 8, False)):
        px = tile(n)
        for y in range(8):
            for x in range(8):
                g[oy + y][ox + x] = px[y][7 - x if flip else x]
    return [[g[y // 2][x // 2] for x in range(32)] for y in range(32)]      # Metroid palette 0 order

def misery():
    f = Image.open("CSE2/game_english/data/Face.pbm").convert("RGB").crop((144, 96, 192, 144)).resize((32, 32), Image.NEAREST)
    pal = [nes(0x0F), nes(0x0A), nes(0x10), nes(0x30)]
    g = quantize(f, pal)
    for y in range(32):
        for x in range(32):
            p = f.getpixel((x, y))
            if p in ((82, 53, 86),): g[y][x] = 0                              # her backdrop
            elif p[0] > 110 and p[1] < 80: g[y][x] = "r"                       # red eyes
    return g

# --- layout -----------------------------------------------------------------------
# name, MM4 grid slot's portrait cell (row, col), background tile ids, overlay
SLOTS = {
    "shovel":  dict(stage=2, rc=(20, 14), ids=[0x48, 0x49, 0x4A, 0x4B, 0xC1, 0x9D, 0x9E, 0x9F, 0xAC, 0xAD, 0xAE, 0xAF, 0xBC, 0xBD, 0xBE, 0xBF],
                    spr=dict(key="o", pal=3, ids=[0x22, 0x23, 0x24, 0x25], at=0x93EF)),
    "misery":  dict(stage=1, rc=(20, 4), ids=[0xA0, 0xA1, 0xA2, 0xA3, 0xB0, 0xB1, 0xB2, 0xB3, 0x9B, 0x65, 0x66, 0x67, 0x9C, 0x75, 0x76, 0x77],
                    spr=dict(key="r", pal=1, ids=[0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3C], at=0x94A2)),
    "mario":   dict(stage=3, rc=(12, 4), ids=[0x20, 0x21, 0x22, 0x23, 0x30, 0x31, 0x32, 0x33, 0x40, 0x41, 0x42, 0x43, 0x70, 0x71, 0x72, 0x73]),
    "samus":   dict(stage=7, rc=(4, 24), ids=None,          # all sprites, frame blank
                    spr=dict(key="all", pal=2, ids=list(range(0x09, 0x12)) + list(range(0x30, 0x37)), at=0x9418)),
}
# stage-select name rows: (ppu address, text) - the six cells under each frame
NAMES = [(0x232D, "SHOVEL"), (0x234D, "KNIGHT"),
         (0x2323, "MISERY"), (0x2343, "      "),
         (0x2222, " MARIO "), (0x2243, "      "),
         (0x2137, "SAMUS "), (0x2157, "      "),
         # the cut bosses' names
         (0x2123, "      "), (0x2143, "      "), (0x212D, "      "), (0x214D, "      "),
         (0x2237, "      "), (0x2257, "      "), (0x2337, "      "), (0x2357, "      ")]
# boss intro (bank $39 text entries, in place) and ending roll call (bank $1B, in place)
INTRO = [(0x947D, 11, "MISERY"), (0x9494, 14, "MARIO"), (0x94C3, 12, "SAMUS")]
CREDITS = [(0x8CC7, 40, (0xF1, 0xF5), "MISERY", "STUDIO PIXEL"), (0x8D17, 42, (0xF1, 0xF7), "MARIO", "NINTENDO"),
           (0x8DB6, 41, (0xF2, 0xF1), "SAMUS", "NINTENDO")]

def build(env):
    grids = {"shovel": shovel(env["SHOVEL_PORTRAIT"]), "mario": mario(env["SMB3_DIR"]),
             "samus": samus(env["METROID_SRC"]), "misery": misery()}
    groups, overlays = [], {}
    for name, s in SLOTS.items():
        g, (r0, c0) = grids[name], s["rc"]
        chunks = []
        sp = s.get("spr")
        cs = cells(g)
        if s["ids"]:
            for tid, cell in zip(s["ids"], cs):
                px = [[0 if not isinstance(v, int) else v for v in row] for row in cell]
                chunks.append((tid * 16, chr_tile(px)))
            for r in range(4):
                chunks.append((0x2000 + (r0 + r) * 32 + c0, bytes(s["ids"][r * 4:r * 4 + 4])))
        else:
            for r in range(4):
                chunks.append((0x2000 + (r0 + r) * 32 + c0, bytes(4)))
        if sp:
            ov, k = [], 0
            for i, cell in enumerate(cs):
                if sp["key"] == "all":
                    px = cell
                elif any(v == sp["key"] for row in cell for v in row):
                    px = [[1 if v == sp["key"] else 0 for v in row] for row in cell]
                else:
                    continue
                if not any(v for row in px for v in row): continue
                tid = sp["ids"][k]; k += 1
                chunks.append((0x1000 + tid * 16, chr_tile(px)))
                ty, tx = divmod(i, 4)
                ov += [(r0 + ty) * 8 - 1, tid, sp["pal"], (c0 + tx) * 8]
            overlays[name] = (sp["at"], ov)
        groups.append((1 << s["stage"], chunks))
    common = [(a, bytes(A(t))) for a, t in NAMES] + [(0x23DB, bytes([0x44, 0x11]))]   # centre logo -> palette 1
    groups.append((0, common))
    return grids, groups, overlays

def db(L, data, per=16):
    data = list(data)
    for i in range(0, len(data), per):
        L.append("  db " + ", ".join(f"${v:02X}" for v in data[i:i + per]))

def emit(groups, overlays):
    L = ["; generated by tools/stage_select.py - do not edit (sources: see the script)", "",
         "; (included by hack/shovel_names.asm inside its bank $49 code)",
         "; groups: $A9 mask (0 = always; skipped once that boss is beaten), then chunks",
         "; [PPU hi, lo, count - 1, bytes], $FE; $FF ends. Written with the screen off.",
         "Select_Writes:"]
    for mask, chunks in groups:
        out = [mask]
        for a, data in chunks:
            for o in range(0, len(data), 256):
                part = data[o:o + 256]
                out += [(a + o) >> 8, (a + o) & 255, len(part) - 1] + list(part)
        out.append(0xFE)
        db(L, out)
    L += ["  db $FF", "  warnpc $9E00", "", "bank $39"]
    ptr_lo, ptr_hi = 0x8C3F, 0x8C47                      # MM4's overlay list pointers, by stage
    for name, (at, ov) in overlays.items():
        st = SLOTS[name]["stage"]
        L += [f"org ${at:04X}                       ; {name}: overlay sprites (y, tile, attr, x)"]
        db(L, ov + [0xFF])
        L += [f"org ${ptr_lo + st:04X}", f"  db ${at & 255:02X}", f"org ${ptr_hi + st:04X}", f"  db ${at >> 8:02X}"]
    misery_end = overlays["misery"][0] + len(overlays["misery"][1])
    L += [f"org ${ptr_lo + 3:04X}                       ; Mario: no overlay (the FF ending Misery's)", f"  db ${misery_end & 255:02X}",
          f"org ${ptr_hi + 3:04X}", f"  db ${misery_end >> 8:02X}"]
    assert overlays["samus"][0] + len(overlays["samus"][1]) + 1 <= 0x9457
    assert misery_end + 1 <= 0x94C3                     # Ring/Dust/Dive's old intro names
    # the cut bosses' intro names (entries 11, 15, 16, 17) -> Shovel Knight's record
    for e in (11, 15, 16, 17):
        L += [f"org ${0x94D9 + e:04X}", "  db $DF", f"org ${0x94F1 + e:04X}", "  db $93"]
    for at, room, text in INTRO:
        rec = [0x22, 0x50 - (len(text) + 1) // 2 - 0x50 + 0x4D + (0 if len(text) % 2 == 0 else 0)] + A(text) + [0xFF]
        rec[1] = 0x40 + 16 - (len(text) + 1) // 2        # centred like MM4's names
        assert len(rec) <= room, text
        L += [f"org ${at:04X}                       ; boss intro: {text}"]
        db(L, rec)
    L += ["", "; palettes (bank $39 $872E + 2 * 32)"]
    for p, cols in BG_PAL.items():
        L += [f"org ${0x876E + 4 * p:04X}"]; db(L, cols)
    for p, cols in SPR_PAL.items():
        L += [f"org ${0x876E + 16 + 4 * p:04X}"]; db(L, cols)
    L += ["", "; ending roll call (bank $1B records, in place): number line, name, credit", "bank $1B"]
    for at, room, num, name, credit in CREDITS:
        rec = [0x21, 0x90, 0x04, 0x8D, 0x8E, 0xF9, num[0], num[1], 0x21, 0xD0, len(name) - 1] + A(name) + \
              [0x22, 0x10, len(credit) - 1] + A(credit) + [0xFF]
        assert len(rec) <= room, name
        L += [f"org ${at:04X}"]; db(L, rec)
    open(OUT, "w").write("\n".join(L) + "\n")

def preview(grids, path):
    pals = {"shovel": [(0, 0, 0)] + [nes(c) for c in BG_PAL[3][1:]], "mario": [(0, 0, 0)] + [nes(c) for c in BG_PAL[1][1:]],
            "misery": [(0, 0, 0)] + [nes(c) for c in BG_PAL[2][1:]], "samus": [(0, 0, 0)] + [nes(c) for c in SPR_PAL[2][1:]]}
    extra = {"o": nes(0x27), "r": nes(0x16)}
    im = Image.new("RGB", (4 * 36, 36), (24, 96, 200))
    for i, n in enumerate(("shovel", "misery", "mario", "samus")):
        for y in range(32):
            for x in range(32):
                v = grids[n][y][x]
                im.putpixel((i * 36 + 2 + x, 2 + y), extra[v] if v in extra else pals[n][v])
    im.resize((im.width * 6, im.height * 6), Image.NEAREST).save(path)

if __name__ == "__main__":
    need = ("SHOVEL_PORTRAIT", "SMB3_DIR", "METROID_SRC")
    if not all(os.environ.get(k) for k in need):
        if not os.path.exists(OUT): sys.exit("Set " + ", ".join(need))
        print("stage select: using committed generated data"); sys.exit(0)
    grids, groups, overlays = build(os.environ)
    emit(groups, overlays)
    if len(sys.argv) > 1: preview(grids, sys.argv[1])
    print("stage select: groups", [(hex(m), sum(len(d) for _, d in c)) for m, c in groups],
          "overlay sprites", {k: len(v[1]) // 4 for k, v in overlays.items()})
