# After assembly: the cave stage-data bank gets the shared tables of bank $22 ($B100-$BFFF:
# enemies, screen list, rooms, palettes, doors, MM4's own data), so both banks agree
# (hack/plains.asm). Run on the assembled ROM before tools/expand.py.
import sys
path = sys.argv[1]
d = bytearray(open(path, "rb").read())
B, H = 0x2000, 16
src=0x22*B+H
# Room-specific art banks keep their own layouts/palettes; only native routing,
# converted enemies and door tables are shared with the stage's base bank.
for room in range(10):
    target=(0x64+room)*B+H
    for lo,hi in ((0x1100,0x1500),(0x1530,0x1550),(0x1560,0x1590),(0x15CC,0x2000)):
        d[target+lo:target+hi]=d[src+lo:src+hi]
open(path, "wb").write(bytes(d))
print("plains: room banks $64-$6D share routing/spawns; legacy $51/$52 reclaimed")
