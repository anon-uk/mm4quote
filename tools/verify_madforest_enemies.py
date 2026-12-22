"""Mad Forest (stage 6): Castlevania III's enemies in Mesen (hack/madforest_cv3.asm).

For each start point (opening R0, checkpoint 1 = R3, checkpoint 2 = R9):
  * the sprite patterns $1A00-$1FFF hold the room's CV3 patterns (tools/cv3_sprites.py
    upload list) and sprite palettes 2/3 the room's colours, on arrival and after a pause-menu
    cycle;
  * walking right (Mega Man kept alive and invincible: this checks drawing, not survival),
    CV3 objects are drawn: OAM sprites with tiles $A0-$FF appear, each one a tile of a CV3
    object that is active and visible in CV3's RAM that frame;
  * the buster kills a CV3 enemy at least once (CV3's death flame, object $68, appears).
    At the opening, stay by the ledge and keep firing after the initial approach so
    the check catches bats on a later pass as well.
The full route with enemies: tools/verify_madforest_route.py. Usage:
python3 -I tools/verify_madforest_enemies.py   (Mesen, ~2 min)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from mesen import Run

GEN = ROOT / "hack/gen/cv3_sprites.asm"
C_ANIM, C_FLAGS, C_ID, C_HP = 0x7900, 0x7970, 0x7A4E, 0x7B7B


def room_data():
    """per room: {ppu address: 16 pattern bytes}, palettes 2/3 (8 bytes)"""
    text = GEN.read_text()
    pool = bytearray()
    m = re.search(r"CBS_Pool:.*?\n(.*?)CBS_Up:", text, re.S)
    for line in m.group(1).splitlines():
        line = line.split(";")[0].strip()
        if line.startswith("db"):
            pool += bytes(int(v.strip()[1:], 16) for v in line[2:].split(","))
    ups = {}
    for r in range(10):
        blk = re.search(rf"CBS_Up{r}:\n(.*?)(?:CBS_Up{r + 1}:|CBS_UpLo:)", text, re.S).group(1)
        lines = [l.strip() for l in blk.splitlines() if l.strip()]
        ent = {}
        for a, b in zip(lines[1::2], lines[2::2]):
            lo, hi = (int(v.strip()[1:], 16) for v in a[2:].split(","))
            off = int(b.split("+")[1])
            ent[hi << 8 | lo] = bytes(pool[off:off + 16])
        assert len(ent) == int(lines[0][2:]), r
        ups[r] = ent
    pals = []
    blk = re.search(r"CBS_Pal:.*?\n(.*?)CBS_R0:", text, re.S).group(1)
    for line in blk.splitlines():
        line = line.split(";")[0].strip()
        if line.startswith("db"):
            pals.append(bytes(int(v.strip()[1:], 16) for v in line[2:].split(",")))
    return ups, pals


def main():
    ups, pals = room_data()
    bad, notes = [], []
    rooms = {0: 0, 1: 3, 2: 9}
    killed_any = False
    shots = []
    for cp, room in rooms.items():
        r = Run(zero_ram=True, fresh_save=True).start_stage("dive", checkpoint=cp)
        r.log_writes(C_ID + 1, C_ID + 18)
        r.write(0x3C, 0x10).wait(2)
        r.read("rm", 0x2B, 0x7D60, 0x7D69)
        r.chr("spr", 0x1A00, 0x1FFF).chr("pal", 0, 31, "nesPaletteRam")
        r.hold(6, "start").wait(90).hold(6, "start").wait(90)
        r.chr("spr2", 0x1A00, 0x1FFF).chr("pal2", 0, 31, "nesPaletteRam").snap(f"cp{cp}_menu")
        samples = 60 if cp == 0 else 36
        for i in range(samples):
            for k in range(10):
                frame = i * 10 + k
                r.write(0x3C, 0x10).write(0xB0, 0x9C)
                if cp == 0:
                    buttons = ["right"] if frame < 200 else []
                    if frame % 7 < 2:
                        buttons.append("b")
                    if frame >= 400 and frame % 37 < 14:
                        buttons.append("a")
                    r.hold(1, *buttons)
                else:
                    r.hold(1, "right", "b") if (i + k) % 4 < 2 else r.hold(1, "right")
            r.chr(f"o{i}", 0, 255, "nesSpriteRam")
            r.read(f"c{i}", *[C_ANIM + s for s in range(1, 19)], *[C_FLAGS + s for s in range(1, 19)],
                   *[C_ID + s for s in range(1, 19)], *[C_HP + s for s in range(1, 19)], 0x7D60, 0x7D69)
            if i in (8, 20, 32):
                if cp != 0:
                    r.write(0x3C, 0).wait(1)
                r.snap(f"cp{cp}_walk{i}")
        res = r.go(timeout=400)
        killed_any |= any(value == 0x68 for _, _, value in res.writes)  # CV3 death flame
        shots += res.shots
        rm = res.reads.get("rm")
        if not rm:
            bad.append(f"cp{cp}: Mesen stopped")
            continue
        if rm[1] != room or rm[2] != room:
            bad.append(f"cp{cp}: CB_ROOM {rm[1]} CB_CHR {rm[2]}, room {room} expected")
        for key, when in (("spr", "on arrival"), ("spr2", "after the pause menu")):
            chr_ = res.chr[key]
            wrong = [hex(a) for a, b in ups[room].items() if chr_[a - 0x1A00:a - 0x1A00 + 16] != b]
            if wrong:
                bad.append(f"cp{cp} room {room}: {len(wrong)} enemy patterns wrong {when} ({wrong[:4]})")
            pal = res.chr["pal" if key == "spr" else "pal2"]
            want = pals[room]
            got = bytes(pal[0x18:0x20])
            if got[1:4] != want[1:4] or got[5:8] != want[5:8]:
                bad.append(f"cp{cp}: sprite palettes 2/3 {got.hex()} {when}, {want.hex()} expected")
        drawn = 0
        for i in range(samples):
            o, c = res.chr.get(f"o{i}"), res.reads.get(f"c{i}")
            if o is None or c is None:
                bad.append(f"cp{cp}: Mesen stopped at sample {i}")
                break
            anim, flags, ids, hp = c[0:18], c[18:36], c[36:54], c[54:72]
            live = [s for s in range(18) if anim[s] and not flags[s] & 0x80 and ids[s]]
            spr = [q for q in range(0, 256, 4) if o[q] < 0xF0 and o[q + 1] >= 0xA0]
            if spr:
                drawn += 1
                if not live:
                    bad.append(f"cp{cp} sample {i}: {len(spr)} enemy sprites with no live CV3 object")
                tiles = {o[q + 1] for q in spr}
                slots = {a - 0x1A00 >> 4 for a in ups[c[72]]} if c[72] < 10 else set()
                stray = [hex(t) for t in tiles if (t - 0xA0) not in slots]
                if stray:
                    bad.append(f"cp{cp} sample {i}: tiles {stray} not uploaded for room {c[72]}")
        notes.append(f"cp{cp} (room {room}): enemy sprites in {drawn}/{samples} samples")
        if drawn == 0:
            bad.append(f"cp{cp}: no CV3 enemy sprite drawn while walking room {room}")
    if not killed_any:
        bad.append("no CV3 enemy was killed (no death flame $68) during the walks")
    out = ROOT / "build/shots/verify_madforest_enemies.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    from mesen import Result
    res = Result("", 0)
    res.shots = shots
    res.save_grid(str(out), cols=4)
    print("\n".join(notes))
    print(f"screenshots: {out.relative_to(ROOT)}")
    if bad:
        print("FAIL\n" + "\n".join(bad))
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
