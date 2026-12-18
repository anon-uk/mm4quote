# Headless play-testing on the cynes NES emulator (install it with tools/setup.sh).
# The emulator is deterministic, so the same inputs always give the same frames.
#
#   from emu import Game
#   g = Game()                      # build/mm4quote.nes; Game("build/vanilla.nes") for MM4
#   g.start_stage("ring")           # intro -> title -> stage select -> Quote standing in the stage
#   g.goto_boss("ring")             # ... or standing in the boss room, boss bar full
#   g.hold(40, "right"); g.hold(20, "right", "a"); g.tap("b")
#   g.ram[0xB0], g.snap("after jump"), g.save_grid("build/shots/demo.png")
#
# CLI:  python3 -I tools/emu.py ring [--rom build/vanilla.nes] [--out build/shots/ring.png]
#       python3 -I tools/emu.py --check-emulator
#
# Emulator accuracy is below Mesen's: check anything odd against the vanilla ROM first.
import os, sys, tempfile
from cynes import NES
from PIL import Image

PAD = {"a": 0x80, "b": 0x40, "select": 0x20, "start": 0x10,   # same bits as MM4's $14/$16
       "up": 0x08, "down": 0x04, "left": 0x02, "right": 0x01}
# stage select: the cursor starts on the centre square
STAGES = {"ring": ("up", "left"), "dive": ("up",), "skull": ("up", "right"),
          "pharaoh": ("left",), "bright": ("right",),
          "toad": ("down", "left"), "drill": ("down",), "dust": ("down", "right")}
# Four bosses (user, 2026-10-30): Bright, Ring, Dust and Dive Man are cut and their slots
# can't be picked. Test fixture: pick Drill's slot, then load the cut stage ($22) before
# stage init, as for the fortress stages (their content is still in the ROM). They count
# as beaten, so their boss fights don't run: boss tests use KEPT.
KEPT = ("toad", "drill", "pharaoh", "skull")
CUT = {"bright": 0, "ring": 4, "dust": 5, "dive": 6}
for _name in CUT: STAGES[_name] = STAGES["drill"]
ST_TELEPORT, ST_STAND = 0x0A, 0x00          # player state $30
BOSS_HP = 0xBF
BOSS_WALK_LIMIT = 3000                       # frames; every stage takes about 550


class Ram:
    def __init__(self, nes): self.nes = nes
    def __getitem__(self, a): return self.nes[a]
    def __setitem__(self, a, v): self.nes[a] = v


class Game:
    def __init__(self, rom="build/mm4quote.nes"):
        self.boss_max = open(rom, "rb").read()[16 + 0x3D * 8192 + 0x1207]
        self.nes = NES(rom)
        self.ram = Ram(self.nes)
        self.frame, self.image, self.shots = 0, None, []

    def hold(self, frames, *buttons):
        self.nes.controller = sum(PAD[b] for b in buttons)
        for _ in range(frames):
            self.image = self.nes.step()
            self.frame += 1
        self.nes.controller = 0
        return self

    def wait(self, frames): return self.hold(frames)
    def tap(self, *buttons, after=30): return self.hold(6, *buttons).wait(after)

    def wait_until(self, cond, limit=1200):
        for _ in range(limit):
            if cond(self): return True
            self.wait(1)
        return False

    def snap(self, label=""):
        self.shots.append((label, Image.fromarray(self.image.copy())))
        return self.shots[-1][1]

    def save_grid(self, path, cols=4, scale=1):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        w, h = 256 * scale, 240 * scale
        rows = (len(self.shots) + cols - 1) // cols
        grid = Image.new("RGB", (w * cols, h * rows))
        for i, (_, im) in enumerate(self.shots):
            grid.paste(im.resize((w, h), Image.NEAREST), ((i % cols) * w, (i // cols) * h))
        grid.save(path)
        return path

    def start_stage(self, name, checkpoint=0, stage=None):
        """New game from power-on; returns once the player has landed and can be controlled.
        checkpoint 1/2 starts from the stage's mid/late checkpoint ($1F, table $3EC8A7)."""
        self.wait(60 * 14)                            # Capcom logo and story intro
        for _ in range(3):
            self.tap("start", after=90)               # skip intro, title -> stage select
        for d in STAGES[name]:
            self.tap(d)
        self.tap("start", after=60)                   # boss intro screen: stage init hasn't run yet
        self.ram[0x1F] = checkpoint
        if stage is None: stage = CUT.get(name)
        if stage is not None:
            self.ram[0x22] = stage                    # 8-11 Dr. Cossack, 12+ Dr. Wily
        ok = (self.wait_until(lambda g: g.ram[0x30] == ST_TELEPORT)
              and self.wait_until(lambda g: g.ram[0x30] == ST_STAND))
        if not ok:
            raise RuntimeError(f"player never became controllable in {name} (frame {self.frame})")
        return self

    def goto_boss(self, name):
        """Checkpoint 2 is the boss corridor in every stage: walk right (jumping when stuck,
        HP kept full) until the boss's bar has filled and Quote can move again."""
        self.start_stage(name, checkpoint=2)
        stuck, lastx = 0, self.x()
        for t in range(BOSS_WALK_LIMIT):
            self.ram[0xB0] = 0x80 | 28
            self.hold(1, "right", "a") if stuck > 8 and t // 20 % 2 == 0 else self.hold(1, "right")
            stuck, lastx = (stuck + 1 if self.x() == lastx else 0), self.x()
            if self.ram[BOSS_HP] & 0x1F == self.boss_max and self.ram[0x30] == ST_STAND:
                return self
        raise RuntimeError(f"never reached {name}'s boss (frame {self.frame})")

    def boss_hp(self): return self.ram[BOSS_HP] & 0x1F

    # player (object slot 0) and shots
    def x(self): return self.ram[0x348] << 8 | self.ram[0x330]
    def y(self): return self.ram[0x378]
    def hp(self): return self.ram[0xB0] & 0x1F
    def shots_alive(self): return sum(1 for s in (1, 2, 3) if self.ram[0x300 + s])


def check_emulator():
    """Upstream cynes wraps MMC3 PRG banks at 512 KB; make sure bank $45 really maps $45."""
    prg = b"".join(bytes([b]) * 0x2000 for b in range(128))           # 1 MB, bank n full of n
    hdr = bytes([0x4E, 0x45, 0x53, 0x1A, 64, 1, 0x40, 0]) + bytes(8)  # mapper 4
    with tempfile.NamedTemporaryFile(suffix=".nes", delete=False) as f:
        f.write(hdr + prg + bytes(0x2000))
    try:
        nes = NES(f.name)
        nes.step()
        nes[0x8000], nes[0x8001] = 0x06, 0x45
        got = nes[0x8000]
    finally:
        os.unlink(f.name)
    if got != 0x45:
        sys.exit(f"cynes maps bank $45 as ${got:02X}: run tools/setup.sh to install the patched build")
    # 32 KB CHR-RAM: upstream gives CHR-RAM carts 8 KB, and CHR banks 8-15 then write into
    # PRG-RAM (Plains' sky set and Grasstown's rain copies use units 8-15)
    with tempfile.NamedTemporaryFile(suffix=".nes", delete=False) as f:
        f.write(bytes([0x4E, 0x45, 0x53, 0x1A, 64, 0, 0x42, 0]) + bytes(8) + prg)
    try:
        nes = NES(f.name)
        nes.step()
        nes[0xA001] = 0x80
        for a in range(0x6000, 0x8000, 0x100): nes[a] = 0x55
        for unit in range(8, 16, 2):
            nes[0x8000], nes[0x8001] = 0x00, unit
            nes[0x2006], nes[0x2006] = 0x00, 0x00
            for _ in range(0x800): nes[0x2007] = 0xAA
        bad = [a for a in range(0x6000, 0x8000, 0x100) if nes[a] != 0x55]
    finally:
        os.unlink(f.name)
    if bad:
        sys.exit(f"cynes CHR banks 8+ write PRG-RAM (${bad[0]:04X}): run tools/setup.sh to install the patched build")
    print("cynes OK: 1 MB MMC3 banking, 32 KB CHR-RAM")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--check-emulator"]:
        check_emulator(); sys.exit()
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    stage, rom = a[0], opt("--rom", "build/mm4quote.nes")
    out = opt("--out", f"build/shots/{stage}.png")
    g = Game(rom).start_stage(stage)
    g.snap("landed")
    g.hold(40, "right").snap("run")
    g.hold(20, "right", "a").snap("jump")
    g.hold(3, "b").wait(6).snap("fire")
    print(g.save_grid(out))
