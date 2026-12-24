"""Static checks for the Castlevania III stage (stage 6: Mad Forest, Trevor Belmont,
Vampire Killer). Claude, 2026-12-19, after the review of 6804a90:
- every object type the stage's code owns is created only by stage 6's map IDs or by bank
  $45 itself: no other stage's spawn list and no code elsewhere creates it (the first
  version took $38/$45/$5D/$83/$87, live MM4 types: fortress enemies and MM4's "poof"
  object ran Castlevania code);
- the types it gave back keep MM4's own table entries;
- init pointers are real labels in bank $45 / $4A (xkas assembles undefined labels as $0000);
- Trevor and the Castlevania enemies can be damaged by the buster and Vampire Killer;
- no code in the stage's files writes facing into $0390 (the Y screen; facing is $0528 bit 6).
    python3 -I tools/test_madforest.py
"""
import re, sys
B = 8192
ROM = open("build/mm4quote.nes", "rb").read()[16:]
VAN = open("build/vanilla.nes", "rb").read()[16:]
def rd(r, bank, addr): return r[bank * B + (addr & 0x1FFF)]
def defines(path):
    return {m[1]: int(m[2], 16) for m in re.finditer(r"define (\w+)\s+\$([0-9A-Fa-f]+)", open(path).read())}

fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {info}" if info and not ok else ""))
    if not ok: fails.append(name)

MF = defines("hack/madforest_enemies.asm")
TR = defines("hack/trevor.asm")
ENEMY = {k: v for k, v in MF.items() if k.startswith("MF_T_")}
OWN = dict(ENEMY, TR_TYPE=TR["TR_TYPE"], TR_SUB_TYPE=TR["TR_SUB_TYPE"])
def spawn_ids(r, bank):
    """map IDs of a stage's spawn list (screen $B100, x $B180, y $B200, id $B280), up to the
    first $FF screen: the bytes after it are other data"""
    ids = []
    for i in range(128):
        if rd(r, bank, 0xB100 + i) == 0xFF: break
        ids.append(rd(r, bank, 0xB280 + i))
    return ids
other_maps = set()
for bank in list(range(0x20, 0x30)) + list(range(0x64, 0x6E)):    # stages 0-15 (5 has no map: hack/datacenter.asm, agents.asm), Plains rooms
    if bank not in (0x25, 0x26): other_maps |= set(spawn_ids(ROM, bank))

def code_creates(t):
    """LDA #t then STA $0300,x / $0300,y / $03xx within a few bytes, outside bank $45"""
    out = []
    for i in range(len(ROM) - 10):
        if i // B == 0x45 or ROM[i] != 0xA9 or ROM[i + 1] != t: continue
        for j in range(i + 2, i + 10):
            if (ROM[j] in (0x9D, 0x99) and ROM[j + 1] == 0 and ROM[j + 2] == 3) or \
               (ROM[j] == 0x8D and ROM[j + 1] < 0x18 and ROM[j + 2] == 3):
                out.append(f"${i // B:02X}:{0x8000 + i % B:04X}")
                break
    return out

for name, t in sorted(OWN.items(), key=lambda kv: kv[1]):
    maps = [m for m in range(0xF0) if rd(ROM, 0x38, 0x820F + m) == t]
    bad = [f"${m:02X}" for m in maps if m in other_maps]
    check(f"{name} ${t:02X}: no other stage's map ID creates it", not bad, bad)
    sites = code_creates(t)
    check(f"{name} ${t:02X}: no code outside bank $45 creates it", not sites, sites)
    init = rd(ROM, 0x3A, 0x8683 + t) | rd(ROM, 0x3A, 0x8753 + t) << 8
    check(f"{name} ${t:02X}: AI bank $45, init inside it", rd(ROM, 0x3A, 0x85B3 + t) == 0x45 and 0xA000 <= init < 0xC000,
          f"bank ${rd(ROM, 0x3A, 0x85B3 + t):02X} init ${init:04X}")

GIVEN_BACK = (0x38, 0x45, 0x5D, 0x83, 0x87)
for t in GIVEN_BACK:
    tabs = [(0x3A, a) for a in (0x85B3, 0x8683, 0x8753, 0x8413, 0x84E3)] + [(0x3F, 0xDFFA)]
    diff = [f"${a:04X}" for b, a in tabs if rd(ROM, b, a + t) != rd(VAN, b, a + t)]
    check(f"type ${t:02X} keeps MM4's tables", not diff, diff)
check("map IDs $37-$3A/$45 are stage 6's own (vanilla: only Dive Man's stage)",
      not ({0x37, 0x38, 0x39, 0x3A, 0x45} & other_maps))

for name, t in sorted(OWN.items(), key=lambda kv: kv[1]):
    if name in ("MF_T_BONE", "TR_SUB_TYPE"): continue
    buster, whip = rd(ROM, 0x20, 0xB700 + t), rd(ROM, 0x44, 0xB700 + t)
    check(f"{name} ${t:02X}: whip matches a charged buster", buster > 0 and whip == 3 * buster, (buster, whip))
for m in (0x37, 0x38, 0x39, 0x3A, 0x45):          # map descriptor: bit 7 hurts, bit 6 shootable
    check(f"map ${m:02X}: shootable and harmful", rd(ROM, 0x38, 0x829F + m) & 0xC0 == 0xC0, hex(rd(ROM, 0x38, 0x829F + m)))
check("Trevor: boss death response $77", rd(ROM, 0x3A, 0x84E3 + TR["TR_TYPE"]) == 0x77)
check("stage 6's boss spawn is Trevor's type", rd(ROM, 0x35, 0xA8C2) == TR["TR_TYPE"])
vk = rd(ROM, 0x3A, 0x8683 + 7) | rd(ROM, 0x3A, 0x8753 + 7) << 8
check("Vampire Killer type $07: bank $4A, init inside it", rd(ROM, 0x3A, 0x85B3 + 7) == 0x4A and 0xA000 <= vk < 0xC000, hex(vk))

for path in ("hack/trevor.asm", "hack/madforest_enemies.asm", "hack/vampire_killer.asm"):
    code = [l.split(";")[0] for l in open(path)]
    bad = [i + 1 for i, l in enumerate(code) if "$0390" in l]
    check(f"{path}: no $0390 (Y screen) used as facing", not bad, bad)

print("all passed" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
