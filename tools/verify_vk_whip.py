"""Mesen: Vampire Killer (slot 7) draws and times Castlevania III's whip (Claude, 2026-12-19).
tools/weapon_gfx.py: CV3 sprite set 00 frames $2C/$2E/$30 (chain) and $2C/$2E/$32 (morning
star), CHR bank $01 tiles $46-$53. CV3 times it 5/7/9 frames (wind-up, swing, chain); the user
had the wind-up/swing-back removed (2026-12-19), so only the 9-frame extended chain is left.
1. page/palette: selecting V.KILLER in the menu loads bank $79 $8200 at sprite tiles $90-$9F
   and Mega Man's colours $08/$37/$26 (CV3's whip palette, $3C:$9B03 + 4*7).
2. tap, facing right and left: the extended chain ($97-$98) at once, drawn by slot 2 for 10
   frames; the hidden hitter (slot 1, the only hit-tested slot) from the 2nd to the 10th;
   no wind-up ($90-$93) or swing ($94-$96) frames.
   Chain from Mega Man's hand: nearest link 17 px in front of him (where his arm ends), knot 33-41 px.
3. full charge: morning star, five pieces, knot 49-57 px in front.
4. A mixed set of four taps and charges spends one unit. Empty energy blocks the next crack.
5. Trevor (held 28 px in front): takes the damage of a charged buster from either whip
   form, once per crack.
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


def damage_table(bank):
    start = 16 + bank * 0x2000 + 0x1700
    return ROM[start:start + 256]


miss = [hex(t) for t, (buster, whip) in enumerate(zip(damage_table(0x20), damage_table(0x44)))
        if 3 * buster != whip]
check("whip damage table: same damage as a charged buster for every type", not miss, miss)

# 1-3: Pharaoh's stage opening (no enemies in reach)
r = Run(fresh_save=True).start_stage("pharaoh").wait(120)
select_vk(r).read("sel", 0xA0, 0x611, 0x612, 0x613).chr("page", 0x1900, 0x1A00)
r.write(0xB7, 0x81)
r.hold(2, "right").wait(10).hold(1, "b")
trace(r, "tr")
r.read("energy1", 0xB7)
r.wait(20).hold(2, "left").wait(10).hold(1, "b")
trace(r, "tl")
r.read("energy2", 0xB7)
r.wait(20).hold(2, "right").wait(10).hold(70, "b")
trace(r, "sr")
r.read("energy3", 0xB7)
r.wait(20).hold(2, "left").wait(10).hold(70, "b")
trace(r, "sl")
r.read("energy4", 0xB7)
r.wait(20).hold(70, "b")
trace(r, "empty")
z = r.go(timeout=300)
if z.timeout: sys.exit(f"timed out: {z.timeout}")
sel = z.reads.get("sel")
check("menu selects V.KILLER ($A0 = 7)", sel and sel[0] == 7, sel)
check("Mega Man's colours = CV3 whip palette $08/$37/$26", sel and sel[1:] == [0x08, 0x37, 0x26],
      [hex(v) for v in sel[1:]] if sel else None)
check("tile page bank $79 $8200 loaded at sprite tiles $90-$9F", (z.chr.get("page") or b"")[:256] == PAGE)
for tag, right, name, near, far in (("tr", True, "tap right", 17, (33, 41)), ("tl", False, "tap left", 17, (33, 41)),
                                    ("sr", True, "charge right", 17, (49, 57)), ("sl", False, "charge left", 17, (49, 57))):
    fr = frames(z, tag)
    ok, kinds = timing_ok(fr)
    check(f"{name}: chain unfurls 4 frames, then 9 extended that hit (E, ! = can hit)", ok, kinds)
    rc = reach(fr, right)
    check(f"{name}: reach from the hand, knot {far[0]}-{far[1]} px", rc and abs(rc[0] - near) <= 2 and far[0] <= rc[1] <= far[1],
          f"near {rc[0]} far {rc[1]} pieces {rc[2]}" if rc else None)
energy = [z.reads[f"energy{i}"][0] & 0x7F for i in range(1, 5)]
check("four mixed cracks spend exactly one energy", energy == [1, 1, 1, 0], energy)
check("empty energy blocks another crack", all(t == hit == 0 for t, hit, _, _ in frames(z, "empty")))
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
for mode, charge_frames in (("tap", 1), ("star", 70), ("buster", 110)):
    if mode == "buster":
        r.write(0xA0, 0)
    for _ in range(charge_frames):
        hold_trevor(r).hold(1, "b")
    r.read(f"{mode}_before", 0x450 + SLOT)
    for f in range(22):
        hold_trevor(r).wait(1).read(f"{mode}_{f}", 0x450 + SLOT)
    for _ in range(50):
        hold_trevor(r).wait(1)
z2 = r.go(timeout=300)
if z2.timeout: sys.exit(f"timed out: {z2.timeout}")
damage = {}
for mode in ("tap", "star", "buster"):
    hp = [z2.reads[f"{mode}_before"][0]] + [z2.reads[f"{mode}_{f}"][0] for f in range(22)]
    hits = [before - after for before, after in zip(hp, hp[1:]) if before != after]
    check(f"Trevor: {mode} hits once on release", len(hits) == 1 and hits[0] > 0, hits)
    damage[mode] = hp[0] - hp[-1]
check("tap and charged whip both match the charged buster", damage["tap"] == damage["star"] == damage["buster"] == 3, damage)
print("FAIL" if fails else "PASS", f"({len(fails)} failed)" if fails else "")
sys.exit(1 if fails else 0)
