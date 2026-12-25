# Runs the ROM in Mesen 2 (the user's emulator) headless, for accuracy checks.
# tools/setup.sh installs it on Linux into tools/mesen/; it needs an X display, so this
# starts Xvfb when $DISPLAY is unset. Mesen runs a whole script per launch, so steps are
# queued and then run in one go (tools/emu.py is the step-by-step, faster alternative):
#
#   from mesen import Run
#   r = Run("build/mm4quote.nes").start_stage("bright")
#   r.hold(40, "right").snap("run").read("hp", 0xB0)
#   res = r.go()            # res.shots: [(label, PIL image)], res.reads: {label: [values]}
#
# CLI:  python3 -I tools/mesen.py bright [--rom build/vanilla.nes] [--out build/shots/mesen_bright.png]
import atexit, io, os, re, shutil, subprocess, sys, tempfile, time
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MESEN = os.path.join(ROOT, "tools", "mesen", "Mesen")
LIBSTDCXX = "/usr/lib/x86_64-linux-gnu/libstdc++.so.6"   # Mesen 2.1.1's own clashes at load
sys.path.insert(0, os.path.dirname(__file__))
from emu import STAGES, CUT, ST_TELEPORT, ST_STAND, BOSS_WALK_LIMIT

BUTTON = {"a": "a", "b": "b", "select": "select", "start": "start",
          "up": "up", "down": "down", "left": "left", "right": "right"}

LUA_HEAD = r"""
local steps, i, left, pad = STEPS, 1, -1, {}
local stuck, lastx, t = 0, -1, 0
local hex = function(s) return (s:gsub(".", function(c) return string.format("%02x", c:byte()) end)) end
local rd = function(a) return emu.read(a, emu.memType.nesDebug) end
-- a test's own Lua (Run.prefix) may set PAD = {right=true, ...} to press what depends on the game
emu.addEventCallback(function() emu.setInput(PAD or pad, 0) end, emu.eventType.inputPolled)
emu.addEventCallback(function()
  while true do
    local s = steps[i]
    if s == nil then emu.stop(0) return end
    if s[1] == "hold" then       -- the pad is polled during the next s[2] frames
      if left < 0 then left = s[2]; pad = s[3]; return end
      left = left - 1
      if left > 0 then return end
      left, pad, i = -1, {}, i + 1
    elseif s[1] == "pad" then   -- buttons held through the following "until" steps
      pad = s[2]; i = i + 1
    elseif s[1] == "until" then
      if left < 0 then left = s[4] end
      if rd(s[2]) == s[3] then left, i = -1, i + 1
      else
        left = left - 1
        if left <= 0 then print("TIMEOUT " .. s[5]); emu.stop(3) return end
        return
      end
    elseif s[1] == "write" then
      emu.write(s[2], s[3], emu.memType.nesDebug); i = i + 1
    elseif s[1] == "play" then   -- recorded pads, one a frame; energy held, enemy type s[4] harmless
      if left < 0 then left = 0 end
      left = left + 1
      if s[3] then
        emu.write(0xB0, 0x9C, emu.memType.nesDebug)
        for k = 1, 23 do if rd(0x300 + k) == s[4] then emu.write(0x408 + k, 0, emu.memType.nesDebug) end end
      end
      local b = s[2]:byte(left)
      if b == nil then left, pad, i = -1, {}, i + 1
      else
        b = b - 48
        pad = {right = b & 1 > 0, left = b & 2 > 0, down = b & 4 > 0, up = b & 8 > 0, a = b & 16 > 0, b = b & 32 > 0}
        return
      end
    elseif s[1] == "boss" then   -- emu.Game.goto_boss's walk, one frame per call
      if left < 0 then left, stuck, lastx, t = s[2], 0, -1, 0 end
      local x = rd(0x348) * 256 + rd(0x330)
      if x == lastx then stuck = stuck + 1 else stuck = 0 end
      lastx, t = x, t + 1
      if (rd(0xBF) & 0x1F) == s[4] and rd(0x30) == 0 and t > 1 then
        left, pad, i = -1, {}, i + 1
      else
        left = left - 1
        if left <= 0 then print("TIMEOUT " .. s[3]); emu.stop(3) return end
        emu.write(0xB0, 0x9C, emu.memType.nesDebug)
        pad = {right=true}
        if stuck > 8 and (t // 20) % 2 == 1 then pad.a = true end
        return
      end
    elseif s[1] == "chr" then
      local t = {}
      local mt = emu.memType[s[5] or "nesChrRam"]
      for a = s[3], s[4] do t[#t + 1] = string.format("%02x", emu.read(a, mt)) end
      print("CHR " .. s[2] .. " " .. table.concat(t)); i = i + 1
    elseif s[1] == "snap" then
      print("SNAP " .. s[2] .. " " .. hex(emu.takeScreenshot())); i = i + 1
    elseif s[1] == "read" then
      local v = {}
      for k = 3, #s do v[#v + 1] = tostring(rd(s[k])) end
      print("READ " .. s[2] .. " " .. table.concat(v, ",")); i = i + 1
    end
  end
end, emu.eventType.endFrame)
"""


class Result:
    def __init__(self, out, code, stderr=""):
        self.code, self.log, self.shots, self.reads, self.chr = code, out, [], {}, {}
        self.stderr = stderr
        for line in out.splitlines():
            if m := re.match(r"SNAP (\S*) ([0-9a-f]+)$", line):
                self.shots.append((m[1], Image.open(io.BytesIO(bytes.fromhex(m[2]))).convert("RGB")))
            elif m := re.match(r"CHR (\S+) ([0-9a-f]*)$", line):
                self.chr[m[1]] = bytes.fromhex(m[2])
            elif m := re.match(r"READ (\S+) (.*)$", line):
                self.reads[m[1]] = [int(v) for v in m[2].split(",")]
        self.timeout = next((l[8:] for l in out.splitlines() if l.startswith("TIMEOUT ")), None)
        # Run.log_writes: [(frame, address, value)] of every CPU write in the watched range
        self.writes = [tuple(int(v, 16) if i else int(v) for i, v in enumerate(l.split()[1:]))
                       for l in out.splitlines() if l.startswith("W ")]

    def save_grid(self, path, cols=4):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        w, h = self.shots[0][1].size if self.shots else (256, 240)
        rows = (len(self.shots) + cols - 1) // cols
        grid = Image.new("RGB", (w * cols, h * max(rows, 1)))
        for i, (_, im) in enumerate(self.shots):
            grid.paste(im, ((i % cols) * w, (i // cols) * h))
        grid.save(path)
        return path


_own = {}
def own_copy(rom):
    """MESEN_OWN=1: this process plays a copy of the ROM, and so has a battery save of its own: several tests can run side by side."""
    if not os.environ.get("MESEN_OWN") or str(rom) in _own.values(): return rom
    if str(rom) not in _own:
        stem = f"own{os.getpid()}_{os.path.basename(str(rom))}"; new = os.path.join(ROOT, "build", stem); _own[str(rom)] = new
        def tidy(files=(new, os.path.join(ROOT, "tools", "mesen", "Saves", stem[:-4] + ".sav"))):
            for f in files:
                if os.path.exists(f): os.remove(f)
        atexit.register(tidy)
    shutil.copyfile(os.path.join(ROOT, str(rom)), _own[str(rom)])           # each time: a test may have written another ROM under this name
    return _own[str(rom)]

class Run:
    def __init__(self, rom="build/mm4quote.nes", fresh_save=False, zero_ram=False):
        """fresh_save: delete Mesen's battery save for this ROM first, so it boots cold
        like cynes (a save skips the first-boot SRAM setup, which shifts boot timing and
        so MM4's random enemy behaviour).
        zero_ram: power on with RAM all zeros for this run, like cynes (Mesen's default
        power-on RAM is random, which can shift MM4's frame counter by a frame from run
        to run)."""
        rom = own_copy(rom)
        self.rom, self.steps, self.zero_ram = os.path.abspath(rom), [], zero_ram
        self.prefix = []
        if fresh_save:
            sav = os.path.join(os.path.dirname(MESEN), "Saves",
                               os.path.splitext(os.path.basename(self.rom))[0] + ".sav")
            if os.path.exists(sav):
                os.remove(sav)
        self.boss_max = open(self.rom, "rb").read()[16 + 0x3D * 8192 + 0x1207]

    def log_writes(self, lo, hi):
        """log every CPU write to lo-hi (e.g. the APU, $4000-$4017) as Result.writes
        [(frame, address, value)], frames counted from power-on"""
        self.prefix.append(f'emu.addMemoryCallback(function(a, v) print(string.format("W %d %04x %02x", wframe, a, v)) end, '
                           f'emu.callbackType.write, {lo}, {hi})')
        return self

    def hold(self, frames, *buttons):
        pad = "{" + ",".join(f"{BUTTON[b]}=true" for b in buttons) + "}"
        self.steps.append(f'{{"hold",{frames},{pad}}}')
        return self

    def wait(self, frames): return self.hold(frames)
    def press(self, *buttons):
        """hold these buttons through the following until() steps (the next hold/wait releases them)"""
        self.steps.append('{"pad",{' + ",".join(f"{BUTTON[b]}=true" for b in buttons) + '}}')
        return self
    def tap(self, *buttons, after=30): return self.hold(6, *buttons).wait(after)

    def play(self, pads, protect=0x7A):
        """pads: one $16-style byte a frame (tools/emu.py PAD; no Start/Select). protect: hold the
        energy and make this object type harmless to touch, so that enemies cannot change a
        recorded route (spikes, lava and pits still kill). None: play it for real."""
        text = "".join(chr(48 + (p & 15 | (p & 0xC0 == 0x80) * 16 | (p & 0x40 > 0) * 32 | (p & 0xC0 == 0xC0) * 16)) for p in pads)
        self.steps.append(f'{{"play","{text}",{"true" if protect else "false"},{protect or 0}}}'.replace("\\", "\\\\"))
        return self

    def until(self, addr, value, limit=1200, what="condition"):
        self.steps.append(f'{{"until",{addr},{value},{limit},"{what}"}}')
        return self

    def snap(self, label=""):
        self.steps.append(f'{{"snap","{label}"}}')
        return self

    def read(self, label, *addrs):
        self.steps.append('{"read","%s",%s}' % (label, ",".join(map(str, addrs))))
        return self

    def write(self, addr, value):
        self.steps.append(f'{{"write",{addr},{value}}}')
        return self

    def chr(self, label, start, end, memtype="nesChrRam"):
        """bytes start..end of a Mesen memory type (default CHR-RAM, i.e. PPU pattern
        memory; e.g. "nesNametableRam", "nesPaletteRam") -> res.chr[label]"""
        self.steps.append(f'{{"chr","{label}",{start},{end},"{memtype}"}}')
        return self

    def start_stage(self, name, checkpoint=0, stage=None):
        """Same route as emu.Game.start_stage: power-on to Quote standing in the stage.
        stage: load that stage number ($22) instead (8-11 Dr. Cossack, 12+ Dr. Wily)."""
        self.wait(60 * 14)
        for _ in range(2):
            self.tap("start", after=90)
        self.wait(96)  # A third Start selects the fortress in debug builds.
        for d in STAGES[name]:
            self.tap(d)
        self.tap("start", after=60).write(0x1F, checkpoint)
        if stage is None: stage = CUT.get(name)            # (emu.py CUT)
        if stage is not None:
            self.write(0x22, stage)
        self.until(0x30, ST_TELEPORT, what=f"{name}: teleport")
        return self.until(0x30, ST_STAND, what=f"{name}: landing")

    def boss_pin(self, name):
        """Fixture for weapon/boss-bar tests of a flying boss: hold Misery (Toad's slot,
        hack/misery.asm) hovering, shootable, at floor height, so floor-level shots
        measure weapon damage rather than her AI; Fire Mario (Pharaoh's slot) standing.
        Other bosses: nothing."""
        if name == "toad":
            # 64 px in front of Quote (the Polar Star has Cave Story's short range), at shot height
            self.write(0x480 + 23, 1).write(0x468 + 23, 200).write(0x378 + 23, 184).write(0x330 + 23, 104).write(0x408 + 23, 0xC1)
        elif name == "pharaoh":
            # Fire Mario (hack/mario.asm): held in his landing pause (state 4), standing on the
            # low floor in front of the hump's first step (x 58; rolling shots stop at the step)
            # with Quote held at x 24 against the wall, so his shots have room to reach him;
            # no jump speed (he jumps over floor-level shots)
            self.write(0x480 + 23, 4).write(0x468 + 23, 200).write(0x378 + 23, 176).write(0x330 + 23, 58).write(0x498 + 23, 0).write(0x330, 24)
        return self

    def goto_boss(self, name):
        """Same as emu.Game.goto_boss: standing in the boss room with the boss bar full."""
        self.start_stage(name, checkpoint=2)
        self.steps.append(f'{{"boss",{BOSS_WALK_LIMIT},"{name}: boss",{self.boss_max}}}')
        return self

    def go(self, timeout=600):
        if not os.path.exists(MESEN):
            sys.exit("Mesen not installed: run tools/setup.sh (Linux)")
        env = dict(os.environ, LD_PRELOAD=LIBSTDCXX, HOME=os.path.dirname(MESEN))
        xvfb = None
        if not env.get("DISPLAY"):
            env["DISPLAY"] = ":97"
            xvfb = subprocess.Popen(["Xvfb", ":97", "-screen", "0", "640x480x24"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1)
        with tempfile.NamedTemporaryFile("w", suffix=".lua", delete=False) as f:
            pre = ("local wframe = 0\nemu.addEventCallback(function() wframe = wframe + 1 end, emu.eventType.endFrame)\n"
                   + "\n".join(self.prefix) + "\n") if self.prefix else ""
            f.write(pre + LUA_HEAD.replace("STEPS", "{" + ",\n".join(self.steps) + "}", 1))
        cfg = os.path.join(os.path.dirname(MESEN), "settings.json")
        saved = open(cfg).read() if self.zero_ram and os.path.exists(cfg) else None
        if saved is not None:
            import json
            c = json.loads(saved)
            c.setdefault("Nes", {})["RamPowerOnState"] = "AllZeros"
            open(cfg, "w").write(json.dumps(c))
        try:
            # Mesen2.1.1 has its own100-second default deadline, independent
            # of subprocess.run. Let long audits use the caller's budget, with
            # time left for Mesen shutdown and stderr capture.
            runner_timeout = max(1, int(timeout) - 5)
            p = subprocess.run([MESEN, "--testrunner", f"--timeout={runner_timeout}", self.rom, f.name], env=env,
                               capture_output=True, text=True, timeout=timeout)
        finally:
            os.unlink(f.name)
            if xvfb: xvfb.terminate()
            if saved is not None:
                open(cfg, "w").write(saved)
        return Result(p.stdout, p.returncode, p.stderr)


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    stage, rom = a[0], opt("--rom", "build/mm4quote.nes")
    r = Run(rom).start_stage(stage).snap("landed")
    r.hold(40, "right").snap("run").hold(20, "right", "a").snap("jump").hold(3, "b").wait(6).snap("fire")
    res = r.go()
    if res.timeout: sys.exit(f"timed out waiting for {res.timeout}")
    print(res.save_grid(opt("--out", f"build/shots/mesen_{stage}.png")))
