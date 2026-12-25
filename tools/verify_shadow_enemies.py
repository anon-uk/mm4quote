"""Focused Mesen tests. Temporary checkpoint rows select one Doc Shadow room at a time."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mm4spr
from verify_doc_joins import ROMP, mesen, patched


def start(screen, room):
    path = Path(patched(7, screen, room))
    # The real checkpoint starts after the mid-boss with Hammer Joe graphics.
    data = bytearray(path.read_bytes())
    for bank in (0x3E, 0x7E, 0xFE):
        data[16+bank*8192+0x8E5] = 0
    path.write_bytes(data)
    return mesen.Run(str(path), zero_ram=True, fresh_save=True).start_stage(
        "skull", checkpoint=1)


def ladder(r, x, y, key):
    # Start within grabbing distance. Protect against adjacent spikes during positioning.
    r.write(0x330, x).write(0x378, y).write(0x30, 1).write(0x3C, 80)
    r.write(0x3F0, 0).write(0x3D8, 0)
    for n in (3, 14):
        r.hold(n, key).read(f"{x}_{n}", 0x30, 0x330, 0x348, 0x378)


def verify_ladders(z, screen, columns):
    assert not z.code and not z.timeout, (z.timeout, z.stderr)
    for x in columns:
        a, b = (z.reads[f"{x}_{n}"] for n in (3, 14))
        assert a[:3] == b[:3] == [3, x, screen], (a, b)
        assert (b[3]-a[3]) * (1 if x == 216 else -1) >= 15, (a, b)
    print("PASS ladder grabs and movement", screen, columns)


rom = ROMP.read_bytes()[16:]
mm4spr.rom = rom


def check_feet(bank, art, animations, y, ground):
    mapper = mm4spr.Mapper(bank-1, bank)
    for aid in animations:
        _, flags, _, frames = mm4spr.anim(mapper, aid)
        for frame in set(frames):
            _, _, tiles, offsets = mm4spr.sprite(mapper, frame, flags & 128)
            bottom = -128
            for (tile, attr), (dy, _) in zip(tiles, offsets):
                addr = art + (tile-160)*16
                for i in range(8):
                    if rom[addr+i] | rom[addr+i+8]:
                        bottom = max(bottom, y + dy + 1 + (7-i if attr & 128 else i))
            assert bottom == ground-1, (hex(aid), frame, bottom, ground)


check_feet(0x62, 0xC6600, [0x50], 184, 192)
check_feet(0x62, 0xC6600, [0x51, 0x52], 180, 192)
check_feet(0x62, 0xC6C00, [0x72], 164, 192)
check_feet(0x62, 0xC7200, [0x26, 0x27], 176, 192)
check_feet(0x62, 0xC7800, [0x29, 0x2A, 0x2B], 184, 192)
check_feet(0x62, 0xBC600, [0xBB, 0xBC, 0xC2], 96, 112)
for art in (0xA2000, 0xBCC00):
    check_feet(0x51, art, [5, 0x70, 0x71, 0x73], 180, 192)
print("PASS visible feet meet the floor in grounded enemy and Doc Robot poses")

stage = rom[0x27*8192:0x28*8192]
screens = [3,4,4,5,6,7,7,7,8,8,9,9,9,10,11,12,12,13,13,15,17,17,18,19,19,20,20,20,20,21,21,21,21,21,23,25,255]
ids = [4,4,4,5,4,4,4,4,7,6,7,6,6,7,7,6,6,4,4,12,8,8,8,10,10,9,10,10,9,10,10,9,10,9,11,0x79,255]
assert stage[0x1100:0x1125] == bytes(screens)
assert stage[0x1280:0x12A5] == bytes(ids)
for bank in [*range(0x20, 0x30), *range(0x64, 0x6E)]:
    if bank == 0x27:
        continue
    off = bank*8192
    for i in range(128):
        if rom[off+0x1100+i] == 255:
            break
        mid = rom[off+0x1280+i]
        assert mid not in range(4,13) and rom[0x38*8192+0x20F+mid] not in (0x40,0x42,0x49,0x52), (bank, mid)
print("PASS 34 enemies, mid-boss, boss trigger and map isolation")

r = start(3, 3)
r.chr("art", 0x1A00, 0x1BFF)
for label, frames in (("start", 0), ("walk", 16), ("turn", 48)):
    if frames:
        r.wait(frames)
    r.read(label, 0x317, 0x347, 0x38F, 0x437, 0x467)
r.snap("turn")
# Slot 23 spawns naturally. Put Mega Man in its firing lane and use Buster inputs.
r.write(0x330, 120).write(0x378, 180).write(0x528, 0x80).write(0x30, 1).write(0x3C, 80)
for i in range(3):
    r.hold(2, "b").wait(12).read(f"hit{i}", 0x467)
# Carry the camera to screen 4 before testing all three ladders there.
for x in range(128, 473, 2):
    r.write(0x330, x & 255).write(0x348, 3+(x >> 8)).write(0x378, 136)
    r.write(0x3C, 50).write(0x3F0, 0).write(0x3D8, 0).wait(1)
for args in [(216, 180, "down"), (24, 130, "up"), (136, 130, "up")]:
    ladder(r, *args)
z = r.go()
assert not z.code and not z.timeout, (z.timeout, z.stderr)
assert z.chr["art"] == rom[0xC6600:0xC6800]
a, b, c = (z.reads[k] for k in ("start", "walk", "turn"))
assert all(t[0] == 64 and t[2] == 184 and t[4] == 3 for t in (a,b,c)), (a,b,c)
assert a[1]-b[1] == 8 and b[3] == 2 and c[3] == 1, (a,b,c)
assert [z.reads[f"hit{i}"][0] for i in range(3)] == [2,1,0], z.reads
print("PASS CHR, speed, floor, wall turn, three Buster hits")
verify_ladders(z, 4, [216,24,136])
r = start(12, 5)
ladder(r, 216, 116, "down")
verify_ladders(r.go(), 12, [216])

# Enter through the hallway. Reduce HP only after the real boss has spawned.
r = start(14, 7).hold(310, "right")
r.read("fight", 0xF9, 0x317, 0x467, 0xBF, 0x60DE, 0xB5, 0xA9)
r.write(0x467, 1).write(0xBF, 1)
for i in range(26):
    r.write(0x3C, 90).hold(2, "right", "b").hold(13, "right")
    r.read(str(i), 0x60DE, 0xB5, 0xBF, 0x22, 0xA9, 0xF9, 0x605, 0x606, 0x607)
    if i < 6:
        r.snap(str(i))
z = r.go(timeout=100)
assert not z.code and not z.timeout, (z.timeout, z.stderr)
fight = z.reads["fight"]
assert fight[:6] == [15, 0x71, 31, 31, 1, 0], fight
rows = [z.reads[str(i)] for i in range(26)]
assert all(row[3:5] == [7, fight[6]] for row in rows), rows
assert any(row[:3] == [3, 0, 0] for row in rows), rows
assert any(row[:3] == [4, 0x9C, 0] and row[5] == 15 for row in rows), rows
assert rows[-1][:2] == [4, 0x9C] and rows[-1][5] == 16, rows
print("PASS mid-boss, lethal Buster shot, scrap, Wire and onward door")
assert {tuple(row[6:]) for row in rows[:6]} == {(38,22,6), (22,6,38), (6,38,22)}
# The lava behind the lower left window must visibly change on the PPU.
assert len({im.crop((36, 226, 78, 236)).tobytes() for _, im in z.shots}) == 3
print("PASS three rendered lava phases")

# Hold the opening rest through the charge and the initial pellet's invulnerability.
# At 2 HP the base shot is nonlethal, but MM4 triples damage at $82FE on release.
r = start(14, 7).hold(310, "right").write(0x60DF, 200).hold(115, "b")
r.write(0x467, 2).write(0xBF, 2).wait(60)
r.read("drop", 0x317, 0x60DE, 0x146, 0xBF, 0xB5, 0x56F, 0x38F)
r.chr("wire", 0x1F00, 0x1F7F).snap("drop")
r.wait(90).read("waiting", 0x60DE, 0xB5, 0x56F)
r.hold(64, "right").wait(12).snap("scrap").read("scrap", 0x60DE, 0xB5, 0x56F)
r.hold(260, "right").read("beyond", 0x22, 0xF9, 0xB5, 0x30)
z = r.go(timeout=120)
assert not z.code and not z.timeout, (z.timeout, z.stderr)
assert z.reads["drop"] == [0x71, 3, 0, 0, 0, 0x84, 180], z.reads
assert z.reads["waiting"] == [3, 0, 0x84], z.reads
assert z.reads["scrap"] == [4, 0x9C, 0x86], z.reads
assert z.reads["beyond"][:3] == [7, 16, 0x9C] and z.reads["beyond"][3] < 7, z.reads
source = Path("build/vanilla.nes").read_bytes()[16+3*8192+0x1900:]
assert z.chr["wire"] == source[:64] + source[128:192]
print("PASS charged overkill, grounded MM4 Wire, persistent scrap and stage continuation")

# Select Skull Man as the first pattern. A directional input triggers its volley.
for screen in (15, 25):
    if screen == 15:
        r = start(14, 7).hold(260, "right")
    else:
        r = mesen.Run(str(ROMP), fresh_save=True, zero_ram=True)
        r.start_stage("skull", checkpoint=2).hold(300, "right")
    r.until(0x60B4, 1).write(0x60B6, 7).until(0x60B4, 2)
    r.hold(3, "right").until(0x316, 0x72, limit=140, what="Skull shot")
    r.read("muzzle", 0xF9, 0x347, 0x38F, 0x346, 0x38E, 0x56F, 0x557)
    z = r.go(timeout=120)
    assert not z.code and not z.timeout, (z.timeout, z.stderr)
    room, x, y, sx, sy, pose, frame = z.reads["muzzle"]
    assert (room, x-sx, y, sy, pose, frame) == (screen, 20, 180, 172, 5, 3), z.reads
    print("PASS Skull Man volley at Doc Robot's barrel", screen)
