# Mesen verification of Curly in place of Eddie (tools/curly2chr.py, hack/curly.asm):
# an Eddie (enemy $31: object type $42) placed beside Quote as MM4's spawner would (fixture:
# reaching his rooms by play is not part of this test) draws Curly's tiles ($E0-$EF, streamed
# in) in palettes 0/1, and walking up to her still gives the item (type $44) as MM4's AI does.
#   python3 -I tools/verify_curly.py          (~1 min)
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from mesen import Run

ROM = open("build/mm4quote.nes", "rb").read()[16:]
VAN = open("build/vanilla.nes", "rb").read()[16:]
b38 = lambda a: VAN[0x38 * 0x2000 + (a & 0x1FFF)]
GEN = open("hack/gen/curly_gfx.asm").read()
TILES = bytes(int(v, 16) for v in re.findall(r"\$([0-9A-F]{2})", GEN.split("Curly_Tiles:")[1].split("bank")[0]))
E, S = 0x31, 20
fails = 0

def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

def eddie(r, scr, y):
    sp = b38(0x844F + E)
    vals = {0x300: b38(0x820F + E), 0x528: b38(0x817F + E), 0x408: b38(0x829F + E), 0x450: b38(0x83BF + E),
            0x3A8: b38(0x84DF + sp), 0x3C0: b38(0x84E6 + sp), 0x438: 0xFE, 0x558: b38(0x832F + E),
            0x330: 180, 0x348: scr, 0x378: y, 0x420: 1}
    for a in (0x588, 0x5A0, 0x540, 0x570, 0x390, 0x318, 0x360, 0x468, 0x480, 0x498, 0x4B0, 0x4C8, 0x4E0, 0x4F8, 0x510, 0x3D8, 0x3F0):
        vals.setdefault(a, 0)
    for a, v in vals.items():
        r.write(a + S, v)
    return r

for st, cp, scr, y in (("ring", 2, 23, 180), ("dive", 1, 14, 180)):   # (Skull Man's spot: terrain stops Quote, vanilla too)
    r = eddie(Run().start_stage(st, checkpoint=cp).wait(10), scr, y).wait(30)
    r.chr("tiles", 0x1E00, 0x1EFF).read("oam", *range(0x200, 0x300)).snap(f"{st}-curly")
    for f in range(150):
        r.hold(1, "right").read(f"o{f}", 0x300 + S, 0x558 + S, *[0x300 + s for s in range(8, 24)])
    res = r.go()
    if res.timeout:
        check(f"{st}: fixture ran", False, res.timeout); continue
    check(f"{st}: Curly's tiles streamed into $E0-$EF", res.chr["tiles"] == TILES[:256], res.chr["tiles"][:8].hex())
    oam = res.reads["oam"]
    spr = [(oam[i + 1], oam[i + 2] & 3) for i in range(0, 256, 4) if oam[i] < 0xEF and 0xE0 <= oam[i + 1] <= 0xEF]
    check(f"{st}: she is drawn with them, hair/face palette 1, outfit palette 0", len(spr) >= 3 and {p for _, p in spr} == {0, 1}, spr)
    rows = [res.reads[f"o{f}"] for f in range(150)]
    anims = [v[1] for v in rows if v[0] == 0x42]
    item = any(0x44 in v[2:] for v in rows)
    check(f"{st}: walking up to her plays the giving anim ($59) and an item (type $44) comes out", 0x59 in anims and item,
          (sorted(set(anims)), item))
    res.save_grid(f"build/shots/curly_{st}.png", cols=1)

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
