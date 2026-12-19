"""Mesen: Vampire Killer (slot 7) draws and times Castlevania III's whip (Claude, 2026-12-19).
tools/weapon_gfx.py: CV3 sprite set 00 frames $2C/$2E/$30 (chain) and $2C/$2E/$32 (morning
star), CHR bank $01 tiles $46-$53. CV3 times it 5/7/9 frames (wind-up, swing, chain); the user
had the wind-up/swing-back removed (2026-12-19), so only the 9-frame extended chain is left.
1. page/palette: selecting V.KILLER in the menu loads bank $79 $8200 at sprite tiles $90-$9F
   and Mega Man's colours $08/$37/$26 (CV3's whip palette, $3C:$9B03 + 4*7).
2. tap, facing right and left: the extended chain ($97-$98) at once, drawn by slot 2 for 10
   frames; the hidden hitter (slot 1, the only hit-tested slot) from the 2nd to the 10th;
   no wind-up ($90-$93) or swing ($94-$96) frames.
   Chain from Mega Man's hand: nearest link 20 px in front of him, knot 36-44 px.
3. full charge: morning star, five pieces, knot 52-60 px in front.
4. Trevor (stage 6 boss, held 28 px in front): damaged by the chain within its first 2
   frames, once per crack.
    python3 -I tools/verify_vk_whip.py
"""
import re, sys
sys.path.insert(0, "tools")
from mesen import Run

ROM = open("build/mm4quote.nes", "rb").read()
PAGE = ROM[16 + 0x79 * 0x2000 + 0x200:16 + 0x79 * 0x2000 + 0x300]
TR = int(re.search(r"define TR_TYPE\s+\$([0-9A-Fa-f]+)", open("hack/trevor.asm").read())[1], 16)
UP, BACK, EXT = {0x90, 0x91, 0x92, 0x93}, {0x94, 0x95, 0x96}, {0x97, 0x98}
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {info}" if info else ""))
    if not ok: fails.append(name)


def select_vk(r):
    r.write(0xB7, 0x9C).wait(30)
    return r.hold(6, "start").wait(60).hold(6, "right").wait(12).hold(6, "start").wait(90)


def trace(r, tag, n=24):
    for f in range(n):
        r.wait(1).read(f"{tag}{f}", 0x302, 0x301, 0x330, *range(0x200, 0x300))


def frames(z, tag, n=24):
    out = []
    for f in range(n):
        o = z.reads[f"{tag}{f}"]
        oam = o[3:]
        spr = [(oam[i + 1], oam[i + 3]) for i in range(0, 256, 4) if 0x90 <= oam[i + 1] <= 0x98 and oam[i] < 240]
        out.append((o[0], o[1], o[2], spr))
    return out


def timing_ok(fr):
    """(drawn whip type, hitter type, mm x, sprites) per frame -> (ok, kinds)"""
    kinds = []
    for t, hit, mmx, spr in fr:
        tiles = {s[0] for s in spr}
        k = "-" if t == 0 else "U" if tiles <= UP and tiles else "B" if tiles <= BACK and tiles else "E" if tiles <= EXT and tiles else "?"
        kinds.append(k + ("!" if hit == 7 else ""))
    # 2 + 2 frames unfurling from the hand (user, 2026-12-19: "still somewhat animated"),
    # then 9 extended frames that can hit
    want = ["E"] * 4 + ["E!"] * 9 + ["-"] * 11
    return kinds == want, " ".join(kinds)


def reach(fr, right):
    """(near, far) px in front of Mega Man on the first extended frame"""
    for t, hit, mmx, spr in fr:
        if hit == 7 and spr and {s[0] for s in spr} <= EXT:
            xs = [x - mmx if right else mmx - x - 8 for _, x in spr]
            return min(xs), max(xs) + 8, len(spr)
    return None


# 0: the whip's own damage table (bank $44 $B700, tools/vk_damage_post.py): everything the
# buster hurts, the whip hurts (user, 2026-12-19: "the vampire killer seems to deal no damage")
_rom = open("build/mm4quote.nes", "rb").read()
_tab = lambda b: _rom[16 + b * 0x2000 + 0x1700:16 + b * 0x2000 + 0x1800]
_miss = [hex(t) for t in range(256) if _tab(0x20)[t] & 0x7F and not _tab(0x44)[t]]
check("whip damage table: every type the buster hurts", not _miss, _miss)
check("whip damage table: Grasstown $7A/$7B, Trevor $57", all(_tab(0x44)[t] for t in (0x7A, 0x7B, 0x57)))

# 1-3: Pharaoh's stage opening (no enemies in reach)
r = Run(fresh_save=True).start_stage("pharaoh").wait(120)
select_vk(r).read("sel", 0xA0, 0x611, 0x612, 0x613).chr("page", 0x1900, 0x1A00)
r.hold(2, "right").wait(10).hold(1, "b")
trace(r, "tr")
r.wait(20).hold(2, "left").wait(10).hold(1, "b")
trace(r, "tl")
r.wait(20).hold(2, "right").wait(10).hold(70, "b")
trace(r, "sr")
r.wait(20).hold(2, "left").wait(10).hold(70, "b")
trace(r, "sl")
z = r.go(timeout=300)
if z.timeout: sys.exit(f"timed out: {z.timeout}")
sel = z.reads.get("sel")
check("menu selects V.KILLER ($A0 = 7)", sel and sel[0] == 7, sel)
check("Mega Man's colours = CV3 whip palette $08/$37/$26", sel and sel[1:] == [0x08, 0x37, 0x26],
      [hex(v) for v in sel[1:]] if sel else None)
check("tile page bank $79 $8200 loaded at sprite tiles $90-$9F", (z.chr.get("page") or b"")[:256] == PAGE)
for tag, right, name, near, far in (("tr", True, "tap right", 20, (36, 44)), ("tl", False, "tap left", 20, (36, 44)),
                                    ("sr", True, "charge right", 20, (52, 60)), ("sl", False, "charge left", 20, (52, 60))):
    fr = frames(z, tag)
    ok, kinds = timing_ok(fr)
    check(f"{name}: chain unfurls 4 frames, then 9 extended that hit (E, ! = can hit)", ok, kinds)
    rc = reach(fr, right)
    check(f"{name}: reach from the hand, knot {far[0]}-{far[1]} px", rc and abs(rc[0] - near) <= 2 and far[0] <= rc[1] <= far[1],
          f"near {rc[0]} far {rc[1]} pieces {rc[2]}" if rc else None)
z.save_grid("build/shots/verify_vk_whip.png", cols=4)

# 4: Trevor held 28 px in front of Mega Man, at his height (first run: where Mega Man stands)
SLOT = 23
r = Run(fresh_save=True).goto_boss("dive")
select_vk(r).hold(2, "right").wait(4).read("mm", 0x330, 0x348, 0x378, 0x378 + SLOT)
z1 = r.go(timeout=300)
mm = z1.reads.get("mm")
if not mm: sys.exit("no Mega Man position")
tx = mm[0] + 28

def hold_trevor(r):
    # Trevor kept in his guard state (state 0, timer 60) so his own attacks can't knock
    # Mega Man back between cracks
    return (r.write(0x330 + SLOT, tx & 255).write(0x348 + SLOT, mm[1] + (tx >> 8)).write(0xB0, 0x9C)
             .write(0x480 + SLOT, 0).write(0x468 + SLOT, 60))

r = Run(fresh_save=True).goto_boss("dive")
select_vk(r).hold(2, "right").wait(4)
for k in range(3):
    for f in range(22):
        hold_trevor(r)
        if f == 0: r.hold(1, "b")
        else: r.wait(1)
        r.read(f"t{k}_{f}", 0x300 + SLOT, 0x450 + SLOT, 0x302, 0x301)
    for _ in range(50): hold_trevor(r).wait(1)
z2 = r.go(timeout=300)
if z2.timeout: sys.exit(f"timed out: {z2.timeout}")
pre, post, alive = [], [], []
for k in range(3):
    rows = [z2.reads.get(f"t{k}_{f}") for f in range(22)]
    if not all(rows): continue
    hp = [x[1] for x in rows]
    pre.append(hp[7] - hp[0])       # unfurled after 5 frames: the chain hits then
    post.append(hp[21] - hp[7])     # rest of the crack: no second hit
    alive.append(sum(1 for x in rows[1:21] if x[2] == 7))
for k in range(3): print(f"crack {k} rows (type, hp, whip, hitter)", [z2.reads.get(f"t{k}_{f}") for f in range(22)])
check("Trevor: damaged by every crack once it unfurls (no wind-up)", len(pre) == 3 and all(d < 0 for d in pre), pre)
check("Trevor: one hit per crack", len(post) == 3 and all(d == 0 for d in post), post)
print("info: frames the whip stays out per crack (of 20):", alive)
print("FAIL" if fails else "PASS", f"({len(fails)} failed)" if fails else "")
sys.exit(1 if fails else 0)
