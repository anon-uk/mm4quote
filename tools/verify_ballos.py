"""Mesen: the Ballos fight (hack/ballos.asm), phase by phase.
    python3 -I tools/verify_ballos.py [humanoid lightning head roll spikes kill]      (needs build/mm4quote_wire.nes: tools/debug_rom.py --with-wire)
The fight is reached as in tools/verify_last_battle.py. Phases before the one under test are passed by lowering his energy (fixture);
`kill` beats all four with the buster, shoots the orbiting eyes and goes on until the ending has begun. Mega Man is kept alive.
$3C (invulnerable) stays below 128: above it Mega Man's first step never ends."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).parent))
from verify_last_battle import Film, fight

STATE, TICK, COUNT, X, Y, FLAGS, HP, ANIM, TYPE, PHASE = 0x47F, 0x497, 0x4AF, 0x347, 0x38F, 0x41F, 0x467, 0x56F, 0x317, 0x60F8
SUBS = range(8, 0x17)
FIELDS = [STATE, TICK, COUNT, X, Y, FLAGS, HP, ANIM, TYPE, PHASE, 0x30, 0x330, 0x378, 0xB0, 0x95]
for s in SUBS: FIELDS += [0x300 + s, 0x330 + s, 0x378 + s, 0x408 + s, 0x558 + s]
OUT = Path("build/doctor-sections"); bad = []


def check(what, ok, detail=""):
    print("PASS" if ok else "FAIL", what, detail if not ok else ""); ok or bad.append(what)


class Frame:
    def __init__(self, v):
        self.v = dict(zip(FIELDS, v))
        self.subs = [tuple(v[15 + 5 * i:20 + 5 * i]) for i in range(len(SUBS))]
    def __getitem__(self, a): return self.v[a]
    def of(self, *anims): return [s for s in self.subs if s[0] == 0xC4 and s[4] in anims]


class Fight:
    def __init__(self, folder, name, phase=1):
        self.f = Film(folder, name, ("select", "b", "a"), (0x923, [19, 1])); self.r, _ = fight(self.f, []); self.name = name; self.n = 0
        for _ in range(phase - 1): self.r.write(HP, 32).write(0x3C, 100).wait(8)
    def step(self, frames, *buttons, safe=True):
        if safe: self.r.write(0x3C, 100).write(0xB0, 0x9C)
        self.r.hold(frames, *buttons).read(f"f{self.n:05d}", *FIELDS); self.n += 1; return self
    def go(self):
        res = self.r.go(timeout=100); assert not res.timeout, (self.name, res.timeout)
        if res.shots: OUT.mkdir(parents=True, exist_ok=True); res.save_grid(str(OUT / f"ballos_{self.name}.png"), 4)
        self.res = res; return [Frame(v) for k, v in res.reads.items() if k[0] == "f" and k[1:].isdigit()]


def lasted(frames, a, b):
    """game frames from sample a to b (the test's own steps can take longer): $95 counts them"""
    return sum((q[0x95] - p[0x95]) & 255 for p, q in zip(frames[a:b], frames[a + 1:b + 1]))


def runs(frames, key):
    """[(value, first index, last index)]"""
    out = []
    for i, f in enumerate(frames):
        k = key(f)
        if out and out[-1][0] == k: out[-1][2] = i
        else: out.append([k, i, i])
    return out


def humanoid(d):
    b = Fight(d, "humanoid")
    for i in range(700):
        b.step(2)
        if i % 60 == 0: b.r.snap(str(i))
    F = b.go(); st = runs(F, lambda f: f[STATE]); seq = [s[0] for s in st]
    check("humanoid: stands, prepares, rushes across, up and down, rests", {0, 1, 2, 3, 4, 6} <= set(seq), seq)
    check("humanoid: inside the room", all(40 <= f[X] <= 216 and 40 <= f[Y] <= 140 for f in F))
    check("humanoid: stands only on the floor", all(f[Y] == 140 for f in F if f[STATE] == 0))
    slide = [abs(F[e][X] - F[a][X]) for s, a, e in st[1:-1] if s == 1]
    check("humanoid: slides on after a rush past Mega Man", max(slide) >= 24, slide)
    check("humanoid: rests 30 ticks after a slam", all(lasted(F, a, e + 1) >= 34 for s, a, e in st[:-1] if s == 6), [lasted(F, a, e + 1) for s, a, e in st[:-1] if s == 6])
    count = max(len(f.of(0x17, 0x18)) for f in F); check("humanoid: at most 10 waves and bones at once", 0 < count <= 10, count)
    check("humanoid: bones stay above the floor", all(s[2] <= 153 or s[2] >= 240 for f in F for s in f.of(0x17)))


def lightning(d):
    b = Fight(d, "lightning"); b.r.write(0x4C7, 4)                              # the fifth round
    b.r.until(STATE, 5, limit=400)
    for i in range(170):
        b.step(1)
        if i % 14 == 0: b.r.snap(str(i))
    F = b.go(); seen = {}
    for i, f in enumerate(F):
        for s in f.of(0x19): seen.setdefault(s[1], []).append((i, s[2], s[3]))
    check("lightning: three bolts, then two between them", sorted(seen) == [48, 88, 128, 168, 208], sorted(seen))
    check("lightning: the two come later", min(seen.get(88, [(0,)]))[0] > min(seen.get(48, [(999,)]))[0] + 30)
    for x, t in sorted(seen.items()):
        warn = [q for q in t if not q[2] & 0x80]; n = lasted(F, warn[0][0], warn[-1][0] + 1) if warn else 0
        check(f"lightning: bolt at {x} shows itself 30 frames, harmless, then falls", 29 <= n <= 32 and all(q[1] == 36 for q in warn) and max(q[1] for q in t) >= 140, n)


def head(d):
    b = Fight(d, "head", 2)
    for i in range(420):                                                        # against the left wall, then the right one
        b.step(2, *(("left",) if i < 120 else ("right", "a") if i < 200 and i % 24 < 12 else ("right",)))
        if i % 35 == 0: b.r.snap(str(i))
    F = b.go(); hits = [f[X] for f in F]
    check("head: inside the room", all(40 <= x <= 216 for x in hits) and all(f[Y] <= 136 for f in F), (min(hits), max(hits)))
    check("head: follows Mega Man from wall to wall", min(hits) < 60 and max(hits) > 190, (min(hits), max(hits)))
    opened = runs(F, lambda f: f[STATE] == 2)
    check("head: opens its eyes on the floor after 4 jumps, about 108 frames", any(k and 104 <= lasted(F, a, e + 1) <= 112 for k, a, e in opened[:-1]), [(k, lasted(F, a, e + 1)) for k, a, e in opened[:-1]])
    check("head: can be shot only with open eyes", all((f[FLAGS] & 0x40 != 0) == (f[STATE] == 2) for f in F))
    check("head: skulls stay above the floor", any(f.of(0x1F) for f in F) and all(s[2] <= 153 for f in F for s in f.of(0x1F)))


def roll(d):
    b = Fight(d, "roll", 3)
    for i in range(400):
        b.step(2, *(("right",) if i < 60 else ()))
        if i % 33 == 0: b.r.snap(str(i))
    b.r.write(0x3C, 100)
    F = b.go(); far = lambda f: [max(abs(s[1] - f[X]), abs(s[2] - f[Y])) for s in f.of(0x1E)]
    jump = max(max(abs(p[X] - q[X]), abs(p[Y] - q[Y])) for p, q in zip(F, F[1:]))
    check("roll: no jump in his way, from the head's place on", jump <= 6, jump)
    check("roll: goes round: floor, right wall, ceiling, left wall", {0, 1, 2, 3} <= {f[STATE] for f in F} and all(40 <= f[X] <= 220 and 36 <= f[Y] <= 138 for f in F))
    check("roll: four eyes", all(len(f.of(0x1E)) == 4 for f in F[2:]))
    other = [f for f in F[2:] if f[STATE] in (1, 2, 3)]
    follows = [f for o, p, f in zip(F, F[1:], F[2:]) if o[STATE] == p[STATE] == f[STATE] == 0]      # (they follow his state a frame later)
    check("roll: on the floor the eyes are close and harmless", all(max(far(f)) <= 24 and not any(s[3] & 0x80 for s in f.of(0x1E)) for f in follows) , [(f[X], far(f), [hex(s[3]) for s in f.of(0x1E)]) for f in follows if max(far(f)) > 24 or any(s[3] & 0x80 for s in f.of(0x1E))][:4])
    check("roll: elsewhere they orbit and hurt", sum(max(far(f)) >= 25 and all(s[3] & 0x80 for s in f.of(0x1E)) for f in other) > .9 * len(other))
    # in time with him on the floor: a jump towards him clears him
    b = Fight(d, "roll_jump", 3); b.r.until(STATE, 3, limit=600)
    b.step(30, "right").step(26, "right"); b.r.until(STATE, 0, limit=200, what="the floor").write(0x3C, 0).write(0xB0, 0x9C)
    b.r.until(X, 77, limit=60, what="near") if False else b.r.wait(12)
    b.step(30, "left", "a", safe=False)
    for i in range(12): b.step(2, "left", safe=False)
    F = b.go(); passed = [f for f in F if f[STATE] == 0 and f[0x330] < f[X] - 24]
    check("roll: a jump clears him and his eyes", bool(passed) and all(f[0x30] != 6 for f in F[2:]) and F[-1][0xB0] == 0x9C, [(f[0x330], f[0x378], f[X], f[0x30], hex(f[0xB0])) for f in F])


def spikes(d):
    b = Fight(d, "spikes", 4); r = b.r
    b.step(20, "right", "a").step(20, "right")
    for i in range(45): b.step(2)
    nt = lambda n: r.chr(n + "n", 0x2000, 0x27FF, "nesPpuMemory").chr(n + "c", 0, 0xFFF, "nesPpuMemory")
    nt("up"); r.snap("up"); r.tap("start", after=60).snap("menu").tap("start", after=60); nt("back"); r.wait(40); nt("later"); r.snap("after the menu")
    r.write(0xB0, 0x9C)
    mark = b.n
    for i in range(100): b.step(2)
    # onto a spike, no longer invulnerable
    r.write(0x330, 104).write(0x3C, 0).write(0xB0, 0x9C); hurt = b.n
    for i in range(6): b.step(1, safe=False)
    r.snap("hurt")
    # between two: safe from them
    b2 = Fight(d, "gap", 4); r2 = b2.r
    r2.wait(100).write(0x330, 80)
    for i in range(30): b2.step(1); r2.write(0x3C, 0)
    F = b.go(); G = b2.go(); C = b.res.chr
    where = [0x2000 + 32 * 18 + x // 8 - 1 for x in (56, 104, 152, 200)]
    tiles = lambda k: [bytes(C[k + "n"])[a - 0x2000:a - 0x2000 + 2] for a in where]
    check("spikes: four on the floor, as background", tiles("up") == [b"\x04\x05"] * 4, tiles("up"))
    pat = lambda k: bytes(C[k + "c"])[0x40:0x80]
    check("spikes: their patterns are back after the pause menu", pat("up") == pat("later") and any(pat("up")))
    safe = [f for f in F if f[STATE] == 0xFE]
    check("spikes: he goes to the middle first, harmless", bool(safe) and all(f[FLAGS] == 0x32 for f in safe), [hex(f[FLAGS]) for f in safe][:4])
    check("spikes: they hurt", any(f[0x30] == 6 for f in F[hurt:]) or F[-1][0xB0] < 0x9C, [(f[0x30], f[0x330], hex(f[0xB0])) for f in F[hurt:]])
    check("spikes: between them is safe", all(f[0x30] == 0 for f in G), [(f[0x30], f[0x330]) for f in G][:6])
    H = F[2:]
    check("spikes: no fake platforms, few objects", max(len(f.of(*range(0x11, 0x25))) for f in H) <= 4 and not any(f.of(0x20, 0x21) for f in H))
    check("spikes: eyes open and shut, bats and a bolt", {0, 1} <= {f[STATE] for f in H} and any(f.of(0x22) for f in H) and any(f.of(0x23) for f in H))


def kill(d):
    """buster only: each phase from its own full energy to the next, then the ending"""
    b = Fight(d, "kill"); r = b.r; b.step(2)
    r.write(HP, 34); b.r.until(FLAGS, 0xD0, limit=300)
    def shoot(n, up):
        for i in range(n): b.step(2, "b", *up(i)).step(6, *up(i))
    jump = lambda i: ("a",) if i % 6 < 3 else ()
    side = lambda i: (("right",) if i % 40 < 3 else ("left",) if 20 <= i % 40 < 23 else ()) + jump(i)
    shoot(60, side)
    b.r.until(PHASE, 1, limit=10, what="phase 2").write(HP, 33); shoot(110, side)
    b.r.until(PHASE, 2, limit=10, what="phase 3").wait(30)
    for s in SUBS: r.write(0x450 + s, 96)                                       # one shot from bursting (slots without an eye: no matter)
    shoot(110, side); r.snap("roll"); r.write(HP, 32); b.step(8)
    b.r.until(PHASE, 3, limit=10, what="phase 4").until(STATE, 1, limit=400).write(HP, 2)
    last = b.n; b.step(12, "a", "b").step(6); shoot(60, side)
    r.until(0x30, 0x12, limit=900, what="the ending scene"); r.wait(120).snap("ending"); b.step(1)
    F = b.go(); P = {f[PHASE] for f in F}
    check("kill: shots bring him through all phases to the ending", {0, 1, 2, 3} <= P)
    rolls = [f for f in F if f[PHASE] == 2 and f[TYPE] == 0xC4]; eyes = [len(f.of(0x1E)) for f in rolls[1:]]
    check("kill: eyes can be shot", min(eyes) < 4, (max(eyes), min(eyes)))
    check("kill: no eye becomes the ending's Doctor", not any(s[0] == 0xCB for f in F for s in f.subs))
    check("kill: nothing of his is left at the end", F[-1][0x30] in (0x12, 0x13) and not any(s[0] in (0xC4, 0xCB, 0x9D, 0x2E) for s in F[-1].subs), [hex(s[0]) for s in F[-1].subs])


if __name__ == "__main__":
    parts = dict(humanoid=humanoid, lightning=lightning, head=head, roll=roll, spikes=spikes, kill=kill)
    with TemporaryDirectory() as folder:
        for name in sys.argv[1:] or parts: parts[name](folder)
    print("FAILED: " + ", ".join(bad) if bad else "all Ballos checks passed"); sys.exit(bool(bad))
