"""Doc Robot's paired weapons (user, 2026-11-06: "add the mega man 3 boss weapons, using those
as the pair weapon"): below half HP each MM4 pattern also fires one MM3 Robot Master's weapon.
This extracts each weapon's frames (MM3 bank $15 anims, tools/mm3spr.py) and the tile art
and colours the MM3 fight actually shows (the Mesen recordings of tools/mm3_boss_probe.py
--chr: PPU $1000-$1FFF and palette RAM in each boss room), and places the tiles in the slots
of its paired MM4 pattern that the pattern does not use (docrobot_native.py streams them).
Colours: MM4's boss sprite palettes 2 ($0F $27 $15) / 3 ($0F $30 $37) hold Doc Robot's own
body / face, and palettes 0/1 are Quote's: each weapon takes the one of 2/3, and the
mapping of its three colours onto it, nearest to its MM3 colours (NES RGB distance).
Writes hack/gen/docrobot_mm3_weapons.json (read by docrobot2chr.py and docrobot_native.py).
Without the recordings (build/mm3/bosses/*_chr.json) the committed file is kept.
    python3 -I tools/docrobot_mm3weapons.py
"""
import json, sys, itertools
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mm3spr

OUT = Path("hack/gen/docrobot_mm3_weapons.json")
REC = Path("build/mm3/bosses")
# kind: (name, the MM4 pattern it pairs with, [(Doc sprite-bank anim id, duration, MM3 frames)])
# MM3 anims (bank $15) as the recorded fights use them: Needle Cannon $27, Magnet Missile $4D
# (flying) / $51 (diving), Gemini Laser $4A (level) / $4B (diagonal), Top Spin top $46,
# Search Snake $52 (crawling) / $53 (climbing), Spark Shock $3A (the small spark), Shadow
# Blade $43 (the spinning blade), Hard Knuckle $2D.
WEAPONS = [
    ("needle", "drill",   [(0x76, 8, [0x3A])]),
    ("magnet", "dive",    [(0x77, 8, [0x7D]), (0x78, 8, [0x83])]),
    ("gemini", "ring",    [(0x79, 8, [0xAA]), (0x7A, 8, [0xAB])]),
    ("top",    "pharaoh", [(0x7B, 2, [0x9D, 0x9E, 0x9F, 0x9E])]),
    ("snake",  "toad",    [(0x7C, 8, [0x85, 0x86]), (0x7D, 8, [0x87, 0x88])]),
    ("spark",  "dust",    [(0x7E, 2, [0x6A, 0x6B])]),
    ("shadow", "bright",  [(0x7F, 2, [0x9A, 0x9B])]),
    ("hard",   "skull",   [(0x80, 8, [0x4E])]),
]
# free tile slots of each MM4 pattern (docrobot_native.py USES): page $85-$8F or $F0-$FF
FREE = {"bright": range(0xF0, 0x100), "toad": range(0x85, 0x90), "drill": range(0x85, 0x90),
        "pharaoh": range(0xF0, 0x100), "ring": range(0x85, 0x90), "dust": range(0x85, 0x90),
        "dive": range(0xF0, 0x100), "skull": range(0xF0, 0xFD)}
MM4_PALS = {2: (0x0F, 0x27, 0x15), 3: (0x0F, 0x30, 0x37)}       # colours 1-3

def nes_rgb():
    import plains2chr
    return plains2chr.NES

def build():
    mm3, rgb = mm3spr.MM3(), nes_rgb()
    dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(rgb[a], rgb[b]))
    out = []
    for kind, (name, pattern, anims) in enumerate(WEAPONS):
        rec = json.load(open(REC / f"{name}_chr.json"))
        chr_, pal = bytes.fromhex(rec["chr"]["100"]), bytes.fromhex(rec["pal"]["100"])
        frames = {f: mm3.frame(f) for _, _, fs in anims for f in fs}
        pals = {at & 3 for fr in frames.values() for _, at, _, _ in fr}
        assert len(pals) == 1, (name, pals)           # one MM3 palette per weapon
        src = pal[16 + 4 * pals.pop():][:4]
        tiles = list(dict.fromkeys(t for fr in frames.values() for t, _, _, _ in fr))
        count = [0, 0, 0, 0]
        for t in tiles:
            raw = chr_[t * 16:t * 16 + 16]
            for y in range(8):
                for x in range(8):
                    count[((raw[y] >> (7 - x)) & 1) | (((raw[y + 8] >> (7 - x)) & 1) << 1)] += 1
        best = min(((sum(count[i + 1] * dist(src[i + 1], MM4_PALS[p][m[i] - 1]) for i in range(3)), p, m)
                    for p in MM4_PALS for m in itertools.product((1, 2, 3), repeat=3)))
        _, p, m = best
        remap = (0,) + m
        free = list(FREE[pattern])
        assert len(tiles) <= len(free), (name, len(tiles))
        ids, art = {}, []
        for k, t in enumerate(tiles):
            raw = chr_[t * 16:t * 16 + 16]
            lo, hi = bytearray(8), bytearray(8)
            for y in range(8):
                for x in range(8):
                    v = remap[((raw[y] >> (7 - x)) & 1) | (((raw[y + 8] >> (7 - x)) & 1) << 1)]
                    lo[y] |= (v & 1) << (7 - x); hi[y] |= (v >> 1) << (7 - x)
            ids[t] = free[k]; art.append((free[k], (bytes(lo) + bytes(hi)).hex()))
        fdefs = {}
        for f in frames:
            fdefs[f] = dict(sprites=[(ids[t], (at & 0xE0) | p) for t, at, _, _ in mm3.frame(f)],
                            offsets=[[(dy, dx) for _, _, dy, dx in mm3.frame(f, flip)] for flip in (0, 1)])
        out.append(dict(kind=kind, name=name, pattern=pattern, palette=p,
                        colours=[MM4_PALS[p][c - 1] for c in m], mm3_colours=list(src[1:]),
                        tiles=art, anims=[(a, d, fs) for a, d, fs in anims],
                        frames={f"{f:02X}": v for f, v in fdefs.items()}))
        print(f"  {name:7s} -> {pattern:7s} {len(tiles):2d} tiles from ${free[0]:02X}, palette {p}, "
              f"MM3 {' '.join(f'{c:02X}' for c in src[1:])} -> {' '.join(f'{MM4_PALS[p][c - 1]:02X}' for c in m)}")
    return out

if __name__ == "__main__":
    if not (mm3spr.available() and all((REC / f"{n}_chr.json").exists() for n, _, _ in WEAPONS)):
        print("Doc Robot MM3 weapons: recordings absent (tools/mm3_boss_probe.py --chr); keeping", OUT)
        sys.exit(0)
    OUT.write_text(json.dumps(build(), indent=1) + "\n")
    print("Doc Robot MM3 weapons:", OUT)
