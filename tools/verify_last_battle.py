"""Mesen: Last Battle is Ballos's theme. It starts at his fight, carries through the four phases, loops, stops when Mega Man
dies or Ballos is beaten, and starts again from the top at the next try; before the fight the stage's own song plays.
    python3 -I tools/verify_last_battle.py [death defeat]      (needs build/mm4quote_wire.nes: tools/debug_rom.py --with-wire)
The fight is reached as in tools/verify_boss_sprites.py; phases are passed by lowering Ballos's energy. What the APU gets in
Mesen is compared frame by frame with the driver's own run on the 6502 interpreter (sound effects take channels now and then)."""
import os, sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).parent))
import cpu6502, last_battle as L, dmc_bass
from verify_boss_sprites import Film

ROM = "build/mm4quote_wire.nes"
HEAD = L.HEADER
RUNNING_HELL = 0x9A33

def reference(n):
    c = cpu6502.CPU(banks=(0x1E, 0x1F), rom=Path(ROM).read_bytes()[16:]); c.ram[0x22] = 15; c.a = 0x45; c.call(0x8003, limit=5000000)
    out = []; regs = {}
    for _ in range(n):
        c.apu.clear(); c.call(0x8000, limit=2000000)
        for _, a, v in c.apu: regs[a] = v
        out.append(state(regs))
    return out

def state(r):
    """what is heard: each pulse's period (0 = silent), the triangle's, the noise pitch"""
    p = lambda b: (r.get(b + 2, 0) | (r.get(b + 3, 0) & 7) << 8) if r.get(b, 0) & 15 else 0
    return (p(0x4000), p(0x4004), (r.get(0x400A, 0) | (r.get(0x400B, 0) & 7) << 8) if r.get(0x4008, 0) & 127 else 0,
            r.get(0x400E, 0) & 15 if r.get(0x400C, 0) & 15 else -1)

def fight(f, marks):
    r = f.run.log_writes(0x4000, 0x4017).log_writes(0x60EA, 0x60EB).log_writes(0x60B3, 0x60B3)
    def mark(name): r.read(name, 0x22, 0x60EA, 0x60EB, 0x60B3, 0x467, 0xBF, 0x30, 0x72F9).write(0x1E, 0); marks.append(name)
    r.write(0x2D, 0); mark("before")
    for _ in range(6): r.write(0x3C, 60).hold(26, "right", "a").hold(39, "right")
    r.wait(262); mark("phase1")
    return r, mark

def phases(r, mark, wait):
    for k in range(2, 5):
        r.write(0x467, 32).write(0x3C, 250).wait(wait); mark(f"phase{k}")

def analyse(res, label, ref):
    words = lambda name: res.reads[name][1] | res.reads[name][2] << 8
    check(f"{label}: the stage's song before the fight", words("before") == RUNNING_HELL, hex(words("before")))
    for k in range(1, 5):
        if f"phase{k}" in res.reads: check(f"{label}: Last Battle in phase {k}", words(f"phase{k}") == HEAD and res.reads[f"phase{k}"][3] == 12)

def stretches(res):
    """-> [(first frame, last frame)] in which the song's header is set"""
    head = {}; out = []; last = max(w[0] for w in res.writes); start = None
    for f, a, v in res.writes:
        if a in (0x60EA, 0x60EB):
            head[a] = v
            if a == 0x60EB:
                on = head.get(0x60EA, 0) | v << 8 == HEAD
                if on and start is None: start = f
                if not on and start is not None: out.append((start, f)); start = None
    return out + ([(start, last)] if start is not None else [])

def compare(res, a, b, ref):
    """the share of frames a..b of the run that sound as the driver alone does, per channel, at the best alignment"""
    regs = {}; got = []; it = [w for w in res.writes if 0x4000 <= w[1] <= 0x4017]; i = 0
    for frame in range(a - 2, b):
        while i < len(it) and it[i][0] <= frame: regs[it[i][1]] = it[i][2]; i += 1
        got.append(state(regs))
    n = min(len(got) - 8, len(ref) - 8)
    share = lambda off: [sum(got[j + off][c] == ref[j][c] for j in range(n)) / n for c in range(4)]
    return max((share(o) for o in range(8)), key=sum), n

def bass_starts(res, a, b):
    return [(f, v) for f, ad, v in res.writes if ad == 0x4012 and a <= f < b]

fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True); fails += not ok

def expected_bass(org):
    return [dmc_bass.BASE and k for t, n, k in L.bass(org)]

def addresses(org, n):
    """the sample addresses ($4012) the bass line's first n notes use"""
    import re
    src = Path("hack/gen/dmc_bass.asm").read_text().split("Bass_Addr:")[1].split("Bass_Len:")[0]
    table = [int(x, 16) for x in re.findall(r"\$([0-9A-F]{2})", src)]
    return [table[k - dmc_bass.LOW] for t, _, k in L.bass(org)][:n]

def death(folder, org, ref):
    f = Film(folder, "death", ("select", "b", "a"), (0x923, [19, 1])); marks = []
    r, mark = fight(f, marks); phases(r, mark, 150); r.wait(2900); mark("looped"); r.snap("fight")
    r.write(0xB0, 0x80).wait(90); mark("dead"); r.wait(540); mark("respawn")
    for _ in range(6): r.write(0x3C, 60).hold(26, "right", "a").hold(39, "right")
    r.wait(262); mark("again"); r.wait(300); r.snap("again")
    res = r.go(timeout=110); assert not res.timeout, res.timeout
    analyse(res, "first try", ref)
    words = lambda name: res.reads[name][1] | res.reads[name][2] << 8
    s = stretches(res)
    check("the song is set up twice: each try at the fight", len(s) == 2, str(s))
    share, n = compare(res, s[0][0], s[0][1] - 260, ref)
    check("phases 1-4 and past the loop's end, the APU follows the song", all(x > .85 for x in share) and n > org["loop"][1] * 4.741, f"{n} frames; pulse 1, pulse 2, triangle, noise: " + ", ".join(f"{x:.0%}" for x in share))
    got = [v for f_, v in bass_starts(res, s[0][0], s[0][0] + min(n, 3500))]; want = addresses(org, len(got))
    check("the bass plays its line in order", len(got) > 250 and got == want, f"{len(got)} notes")
    dead = [f_ for f_, a, v in res.writes if a == 0x4012 and v and s[0][1] - 200 <= f_ < s[1][0]]
    silent, _ = silence(res, s[0][1] - 300, s[1][0])
    check("it stops when Mega Man dies", silent is not None, f"all channels quiet from frame {silent}")
    check("after the death the stage's song is back", words("respawn") == RUNNING_HELL, hex(words("respawn")))
    check("the next try starts it again from the top", words("again") == HEAD and [v for _, v in bass_starts(res, s[1][0], s[1][0] + 500)][:30] == addresses(org, 30))
    res.shots and res.save_grid("build/shots/last_battle_death.png", 2)

def silence(res, a, b):
    """the first frame in a..b from which the music's notes are gone for 30 frames"""
    regs = {}; run = 0; i = 0; w = [x for x in res.writes if 0x4000 <= x[1] <= 0x4017]
    for frame in range(b):
        while i < len(w) and w[i][0] <= frame: regs[w[i][1]] = w[i][2]; i += 1
        if frame < a: continue
        st = state(regs); quiet = st[0] == 0 and st[1] == 0 and st[2] == 0
        run = run + 1 if quiet else 0
        if run == 30: return frame - 29, True
    return None, False

def defeat(folder, org, ref):
    f = Film(folder, "defeat", ("select", "b", "a"), (0x923, [19, 1])); marks = []
    r, mark = fight(f, marks); phases(r, mark, 100)
    r.wait(100); r.write(0x467, 0); r.wait(60); mark("beaten"); r.snap("beaten"); r.wait(420); mark("later"); r.snap("later")
    res = r.go(timeout=110); assert not res.timeout, res.timeout
    analyse(res, "to the end", ref)
    print("  after the last blow:", {k: (hex(res.reads[k][1] | res.reads[k][2] << 8), res.reads[k][4:]) for k in ("beaten", "later")})
    res.save_grid("build/shots/last_battle_defeat.png", 2)
    end = max(w[0] for w in res.writes); silent, ok = silence(res, stretches(res)[0][0] + 600, end)
    check("it stops when Ballos is beaten", ok, f"quiet from frame {silent}; the run ends at {end}")

if __name__ == "__main__":
    org = L.music.read_org(L.ORG); ref = reference(6000)
    with TemporaryDirectory() as folder:
        for name in sys.argv[1:] or ("death", "defeat"): globals()[name](folder, org, ref)
    print("all passed" if not fails else f"{fails} FAILED"); sys.exit(bool(fails))
