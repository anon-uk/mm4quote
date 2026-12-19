"""Post-assembly (after expand.py): the Vampire Killer's own damage table, bank VK_BANK $B700.
Weapon slot 7 reused Dive Missile's table (bank $27 $B700), which is 0 for enemies Dive
Missile never hit (Grasstown's $7A/$7B among them) and, from type $C0 on, runs into the
hack's code at $27:$B7C0 (user, 2026-12-19: "the vampire killer seems to deal no damage").
Wpn_DmgBank (hack/weapons_mm.asm) maps slot 7 here. Built from the assembled ROM so every
patch to bank $27's table (Trevor, Mad Forest enemies, ...) carries over:
  types $00-$BF: bank $27's entry; 0 where the buster hurts -> VK_MIN
  types $C0-$FF: VK_MIN where the buster hurts, else 0
"""
import sys
VK_BANK, VK_MIN, H, B = 0x44, 2, 16, 0x2000

def table(r, bank):
    o = H + bank * B + 0x1700
    return r[o:o + 256]

def main(path):
    r = bytearray(open(path, "rb").read())
    bus, dive = table(r, 0x20), table(r, 0x27)
    vk = bytearray(256)
    for t in range(256):
        if t < 0xC0 and dive[t]:
            vk[t] = dive[t]
        elif bus[t] & 0x7F:
            vk[t] = VK_MIN
    o = H + VK_BANK * B + 0x1700
    assert not any(r[o:o + 256]) or r[o:o + 256] == vk, "bank $44 $B700 not free"
    r[o:o + 256] = vk
    open(path, "wb").write(r)
    print(f"vampire killer damage: {sum(1 for x in vk if x)} types, bank ${VK_BANK:02X}")

if __name__ == "__main__":
    main(sys.argv[1])
