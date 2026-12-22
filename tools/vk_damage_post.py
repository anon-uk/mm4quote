"""Build the whip's damage table from the assembled Mega Buster table.

MM4 triples the buster's damage for a charged shot in Enemy_HitByWeapon.
Both whip forms use that damage, including the buster's zero-damage entries.
"""
import sys
VK_BANK, H, B = 0x44, 16, 0x2000

def table(r, bank):
    o = H + bank * B + 0x1700
    return r[o:o + 256]

def main(path):
    r = bytearray(open(path, "rb").read())
    vk = bytes(3 * damage for damage in table(r, 0x20))
    o = H + VK_BANK * B + 0x1700
    assert not any(r[o:o + 256]) or r[o:o + 256] == vk, "bank $44 $B700 not free"
    r[o:o + 256] = vk
    open(path, "wb").write(r)
    print(f"vampire killer damage: {sum(1 for x in vk if x)} types, bank ${VK_BANK:02X}")

if __name__ == "__main__":
    main(sys.argv[1])
