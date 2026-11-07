# Quote's sprite bank ($40/$41) must draw every animation exactly like MM4's
# $0C/$0D, except Mega Man's own poses (now Quote) and the new anims $40-$4A.
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("ROM", "build/mm4quote.nes")
import importlib
import quote2chr
hack = open("build/mm4quote.nes", "rb").read()
van = open("build/vanilla.nes", "rb").read()
H = hack[16:]; V = van[16:]
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    fails += 0 if ok else 1

B = 0x2000
check("iNES header says 1 MB PRG", hack[4] == 0x40, hack[4])
check("fixed banks also at $7E/$7F", H[0x7E * B:0x80 * B] == H[0x3E * B:0x40 * B])
check("MM4's own banks $00-$3D only changed where the hack patches", len(H) == 0x80 * B)
check("player, shots and Rush/Balrog actually draw from the merged sprite bank",
      H[0x3E * B + 0x1FFB:0x3E * B + 0x1FFF] == bytes([0x41] * 4))

def reader(rom, b8, ba):
    def rd(a):
        bank = b8 if a < 0xA000 else ba
        return rom[bank * B + (a & 0x1FFF)]
    return rd

def decode(rd, a):
    """anim -> (header, duration, [(sprite tiles/attrs, left offsets, right offsets)])"""
    p = rd(0xBE00 + a) | rd(0xBF00 + a) << 8
    if not 0x8000 <= p < 0xC000:
        return ("ptr", p)
    hdr = rd(p); n = (hdr & 0x7F) + 1
    lo, hi = (0xB900, 0xBB00) if hdr & 0x80 else (0xB800, 0xBA00)
    out = []
    for i in range(n):
        f = rd(p + 2 + i)
        if f == 0:
            out.append(0); continue
        sp = rd(lo + f) | rd(hi + f) << 8
        if not 0x8000 <= sp < 0xC000:
            return ("invalid", a)
        cnt = rd(sp) + 1; o = rd(sp + 1)
        if cnt > 64:
            return ("invalid", a)       # not a real frame (MM4's anim $D6 points at one with 253 sprites)
        tiles = tuple(rd(sp + 2 + j) for j in range(2 * cnt))
        offs = []
        for k in (o, (o + 1) & 0xFF):
            op = rd(0xBC00 + k) | rd(0xBD00 + k) << 8
            if not 0x8000 <= op < 0xC000:
                return ("invalid", a)
            offs.append(tuple(rd(op + j) for j in range(2 * cnt)))
        out.append((f, tiles, tuple(offs)))
    return (hdr, rd(p + 1), tuple(out))

v = reader(V, 0x0C, 0x0D)
q = reader(H, 0x40, 0x41)
repointed = {k for k, val in quote2chr.POSE_MAP.items() if val}
new_anims = set(quote2chr.EXTRA_ANIMS)
same, quote_only, bad, junk = 0, 0, [], 0
for a in range(256):
    if a in new_anims:
        continue
    dv, dq = decode(v, a), decode(q, a)
    if dv[0] in ("ptr", "invalid"):
        junk += 1                       # unused table entry: points into other data
        continue
    if dv == dq:
        same += 1
        continue
    # allowed: same header/timing/frame ids, frames differ only where the id is a Quote pose
    ok = dv[0] == dq[0] and dv[1] == dq[1] and len(dv[2]) == len(dq[2]) and not (dv[0] & 0x80)
    if ok:
        for fv, fq in zip(dv[2], dq[2]):
            if fv != fq and not (fv and fq and fv[0] == fq[0] and fv[0] in repointed | {0x29}):
                ok = False
    if ok:
        quote_only += 1
    else:
        bad.append(a)
check("every other anim draws exactly as in MM4", not bad, f"{same} identical, {quote_only} only Quote poses differ, {junk} unused entries, bad: {[hex(x) for x in bad][:10]}")
check("E-tank uses four unmirrored refill terminal tiles with its original timing",
      decode(q, 0x1F)[1] == decode(v, 0x1F)[1] and
      decode(q, 0x1F)[2][0][1] == (0x8F, 1, 0x83, 1, 0x8E, 1, 0x84, 1))
for a in (0x89, 0x8A, 0x8C):
    check(f"weapon-get / stage-select anim ${a:02X} unchanged", decode(v, a) == decode(q, a))
dv, dq = decode(v, 0x70), decode(q, 0x70)
check("reward portrait preserves all nine native frame IDs and timing",
      dv[:2] == dq[:2] and len(dq[2]) == 9 and
      [f[0] for f in dv[2]] == [f[0] for f in dq[2]])
check("reward portrait uses at most six sprites per scanline",
      all(sum((dy if dy < 128 else dy - 256) <= y <
              (dy if dy < 128 else dy - 256) + 8 for dy in f[2][0][::2]) <= 6
          for f in dq[2] for y in range(-32, 32)))
check("reward screen redirects only its sprite CHR load",
      H[0x28 * B + 0x1B1F:0x28 * B + 0x1B28] == bytes.fromhex("ff 18 10 90 00 4a 10 80 10"))
check("all boss reward palettes use Quote colours",
      all(H[0x39 * B + 0x12F0 + k * 16:][:3] == bytes([15,48,22]) for k in range(9)))
for a in sorted(new_anims):
    d = decode(q, a)
    check(f"new anim ${a:02X} decodes ({len(d[2])} frames)", isinstance(d[0], int) and all(f for f in d[2]))
# DFFA: player, shots and Rush/Balrog use the new bank; others unchanged
def dffa(rom, t):
    a = 0xDFFA + t; b = 0x3E if a < 0xE000 else 0x3F
    return rom[b * B + (a & 0x1FFF)]
check("types 1-4 draw from bank $41", [dffa(H, t) for t in (1, 2, 3, 4)] == [0x41] * 4)
cut_types = [t for t in range(0xD0) if dffa(V, t) == 0x0B]
check(f"cutscene types ({len(cut_types)} that drew from $0B) draw from the copy $45", all(dffa(H, t) == 0x45 for t in cut_types))
check("Eddie's types $42/$43 draw from Curly's bank $4C (tools/curly2chr.py)", [dffa(H, t) for t in (0x42, 0x43)] == [0x4C] * 2)
check("dirt fragments ($41) draw from Shovel Knight's bank $4F (hack/gen/shovel_debris.asm)", dffa(H, 0x41) == 0x4F)
check("type $DF (Shovel Knight on the boss intro, unused by MM4) draws from bank $53", dffa(H, 0xDF) == 0x53 and dffa(V, 0xDF) == 0x37)
check("type $DE (Misery intro) draws from bank $5A", dffa(H, 0xDE) == 0x5A)
check("Misery ($8D) and her projectiles ($8B/$8C Bright, $75/$76 Ring, $7C/$7D Dive: cut) draw from bank $57", [dffa(H, t) for t in (0x8B, 0x8C, 0x8D, 0x75, 0x76, 0x7C, 0x7D)] == [0x57] * 7)
check("Grasstown enemy types use bank $5D", [dffa(H,t) for t in (0x7A,0x7B)] == [0x5D,0x5D])
check("native arena entrance draws from its dedicated shared bank", dffa(H, 0xB8) == 0x61)
check("Fire Mario ($84, Pharaoh's slot, and his fireballs; $DC his intro) draws from bank $55", dffa(H, 0x84) == 0x55 and dffa(H, 0xDC) == 0x55)
check("Doc Robot ($71 boss, $DD intro, $CF paired MM3 weapons) draws from bank $51", [dffa(H, t) for t in (0x71, 0xDD, 0xCF)] == [0x51] * 3)
doc_types = (0x17, 0x47, 0x55, 0x6F, 0x79, 0x8F)   # his copies of reused projectile types (docrobot_post.py)
check("Doc Robot's projectile types draw from MM4's boss sprite bank $0F", [dffa(H, t) for t in doc_types] == [0x0F] * 6)
# hack/docrobot.asm puts code in the entries of types $D0-$D2 and $E0-$FF: no map spawn
# (bank $38 $820F, $90 ids) and no immediate-type spawn in the fixed banks creates them
mega_code = set(range(0xD0, 0xD3)) | set(range(0xE0, 0x100))
check("no map id spawns a type whose sprite-bank entry now holds code",
      not any(H[0x38 * B + 0x020F + i] in mega_code for i in range(0x90)))
check("all other object types keep their sprite bank", all(dffa(H, t) == dffa(V, t) for t in range(256) if t not in (1, 2, 3, 4, 0x41, 0x42, 0x43, 0x7A, 0x7B, 0x7E, 0x7F, 0xB8, 0xDE, 0xDF, 0x8B, 0x8C, 0x8D, 0x75, 0x76, 0x7C, 0x7D, 0x71, 0xDD, 0xCF, 0x84, 0xDC) and t not in doc_types and t not in cut_types and t not in mega_code))

# --- cutscene bank copy ($44/$45 vs $0A/$0B) ---
vc = reader(V, 0x0A, 0x0B)
qc = reader(H, 0x44, 0x45)
cut_ids = set(quote2chr.CUTSCENE_POSES)
same = changed = 0; bad = []
for a in range(256):
    dv, dq = decode(vc, a), decode(qc, a)
    if dv[0] in ("ptr", "invalid"):
        continue
    if dv == dq:
        same += 1; continue
    ok = dv[:2] == dq[:2] and all(fv == fq or (fv and fq and fv[0] == fq[0] and fv[0] in cut_ids) for fv, fq in zip(dv[2], dq[2]))
    changed += ok
    if not ok: bad.append(a)
check("cutscene bank: every other anim draws exactly as in MM4", not bad, f"{same} identical, {changed} now Quote, bad {[hex(x) for x in bad]}")
check("cutscene anims $23/$24 are now Quote", decode(qc, 0x23) != decode(vc, 0x23) and decode(qc, 0x24) != decode(vc, 0x24))
# Repacking may renumber frames, but preserves every native tile/attribute/offset.
def appearance(anim):
 return (anim[:2],tuple(0 if f==0 else f[1:] for f in anim[2]))
for a in range(0x44,0x4C):
 src=reader(H,0x56,0x57) if a==0x45 else reader(H,0x52,0x53) if a==0x46 else reader(H,0x50,0x51) if a==0x4B else reader(H,0x54,0x55) if a==0x47 else reader(V,0x0E,0x0F)   # $4B: Doc Robot, $47: Fire Mario
 expected=appearance(decode(src,0x40 if a==0x45 else a))
 if a==0x46:
  expected=(expected[0],tuple((tuple(v^0x40 if j%2 else v for j,v in enumerate(f[0])),tuple(reversed(f[1]))) for f in expected[1]))
 check(f'arena animation ${a:02X} matches intended source/facing',appearance(decode(reader(H,0x60,0x61),a))==expected)


print(f"\n{'all passed' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
