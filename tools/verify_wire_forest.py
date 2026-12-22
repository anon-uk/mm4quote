"""Exercise hostile whip reach and held CV3 attacks at Mad Forest checkpoint 2."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesen import Run

r = Run(fresh_save=True, zero_ram=True).start_stage("dive", checkpoint=2)
r.write(0x3C, 0).write(0xB0, 156).write(0x330, 130)
for i in range(46):
    r.wait(1).read(f"reach{i}", 0x30, 0xB0, 0x7901, 0x7939, 0x330, 0xFC)
r.write(0x3C, 100).write(0xA0, 5).write(0xB5, 156).write(0x30, 0)
r.write(0x330, 128).write(0x378, 164).hold(9, "right", "b")
# Second skeleton in reach of the extended whip, outside body contact.
for addr, value in [(0x7A50, 0x4E), (0x7902, 0xA8), (0x793A, 196), (0x791E, 164),
                    (0x7972, 32), (0x7AF1, 10), (0x7B7D, 2), (0x7B59, 16), (0x798E, 8)]:
    r.write(addr, value)
for i in range(44):
    r.write(0x793A, 196).write(0x791E, 164).wait(3)
    r.read(f"held{i}", 0x7FC0, 0x7901, 0x7D84, 0x7A50, 0xB0)
# Switch the held script to the bone thrower. Its own child must stay friendly.
for addr, value in [(0x7A4F, 0x4D), (0x7901, 0x92), (0x7AF0, 9), (0x7AC2, 0), (0x7B7C, 2)]:
    r.write(addr, value)
for i in range(90):
    r.wait(3).read(f"bone{i}", 0xB0, *range(0x7DD1, 0x7DDD), *range(0x7D71, 0x7D7D))
z = r.go(timeout=120)
assert not z.code and not z.timeout, z.stderr[-400:]
d = z.reads
assert any(state == 6 and hp == 154 and pose == 238 and x - (player - scroll) > 20
           for state, hp, pose, x, player, scroll in (d[f"reach{i}"] for i in range(46)))
assert any(d[f"held{i}"][:3] == [3, 238, 1] for i in range(44))
assert d["held43"][3:] == [0x68, 154], d["held43"]
bones = [row[13 + j] for key, row in d.items() if key.startswith("bone")
         for j, kind in enumerate(row[1:13]) if kind == 0x43]
assert bones and not any(bones) and d["bone89"][0] == 154
print("PASS hostile whip reach, allied whip kill and native friendly bones")
