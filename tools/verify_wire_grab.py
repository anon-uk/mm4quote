"""Mesen regressions for the real Peterchy and Beeto AIs, no full stage runs."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_doc_joins import mesen, patched
from verify_shovel_stage_enemies import fixture, placements

# Select the first Peterchy room with its own graphics, as in verify_shadow_enemies.
path = Path(patched(7, 3, 3))
rom = bytearray(path.read_bytes())
for bank in (0x3E, 0x7E, 0xFE):
    rom[16 + bank*8192 + 0x8E5] = 0
path.write_bytes(rom)
r = mesen.Run(str(path), fresh_save=True, zero_ram=True).start_stage("skull", checkpoint=1)
r.write(0xB5, 156).tap("start", after=55)
for direction in ("down", "down", "right"):
    r.tap(direction, after=16)
r.tap("start", after=55).chr("wire", 0x1900, 0x19FF)

# Stand on the lip above the spike bed. The enemy walks naturally.
r.write(0x330, 92).write(0x378, 148).write(0x528, 0x80).write(0x30, 1).write(0x3C, 80)
fields = (0x317, 0x467, 0x41F, 0x7FC0, 0x7FC5, 0x38F)
# Sample the open claw before its wider reach catches Peterchy.
r.hold(4, "b", "left", "down").read("tiles", *range(0x201, 0x300, 4))
r.hold(2, "b", "left", "down").read("caught", *fields)
# Release and tap again during the short pull. Do not throw into the spikes.
r.hold(1, "left", "down").hold(11, "b", "left", "down").read("held", *fields)
r.hold(10, "up").read("raised", *fields)
r.hold(1, "b").read("throw", 0x7FC0, 0x7FDA)
z = r.go(timeout=120)
assert not z.timeout and not z.code, z.stderr[-500:]
assert z.chr["wire"] == rom[16+0x46*8192+0x1800:16+0x46*8192+0x1900]
assert set(range(0x98, 0x9C)) | {0x9E} <= set(z.reads["tiles"]), z.reads
for label in ("caught", "held", "raised"):
    assert z.reads[label][:5] == [0x40, 3, 0, 3, 23], z.reads
assert z.reads["raised"][-1] < z.reads["held"][-1] <= 184, z.reads
assert z.reads["throw"] == [4, 3], z.reads
print("PASS Peterchy, diagonal claw and links, pull, shield rotation and deliberate throw")

with tempfile.TemporaryDirectory() as tmp:
    r = fixture("beeto", tmp)
    index = next(i for i, row in enumerate(placements()) if row[3] == 0x8A)
    r.write(0x440, index).write(0xA0, 5).write(0xB5, 156).wait(2)
    r.hold(20, "right", "b").read("beeto", 0x308, 0x458, 0x488, 0x7FC0, 0x7FDA)
    z = r.go()
    assert not z.timeout and not z.code, z.stderr[-500:]
    assert z.reads["beeto"] == [0x7A, 1, 0, 3, 1], z.reads
    print("PASS Beeto retains one real HP and never enters its flip/death state")
