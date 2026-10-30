# After assembly: the cave stage-data bank gets the shared tables of bank $22 ($B100-$BFFF:
# enemies, screen list, rooms, palettes, doors, MM4's own data), so both banks agree
# (hack/plains.asm). Run on the assembled ROM before tools/expand.py.
import sys
path = sys.argv[1]
d = bytearray(open(path, "rb").read())
B, H = 0x2000, 16
src, dst = 0x22 * B + H, 0x51 * B + H
if len(d) < dst + B:
    d += b"\xFF" * (dst + B - len(d))
d[dst + 0x1100:dst + B] = d[src + 0x1100:src + B]
open(path, "wb").write(bytes(d))
print("plains: bank $51 shares bank $22's $B100-$BFFF")
