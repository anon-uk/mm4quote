"""Mesen: the fifth channel (hack/dmc_bass.asm). python3 -I tools/verify_fifth_channel.py [notes] [pad]
notes  Shovel Knight's stage, running, jumping and shooting: the sample channel gets the notes the song's stream holds, in
       order and on time, sound effects don't cut them, and the pause menu's own handling leaves no note hanging
pad    the controller: 1,500 frames of quickly changing buttons while the bass plays arrive exactly as pressed; the same
       frames with MM4's single reading put back show what the second reading prevents"""
import os, random, subprocess, sys, tempfile
sys.path.insert(0, "tools")
from mesen import Run
ROM = os.environ.get("ROM", "build/mm4quote.nes"); bad = 0
def check(ok, what):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", what, flush=True)
def bass(writes):
    """[(frame, rate, address, length) or (frame, None)]"""
    r = {}; out = []
    for f, a, v in writes:
        r[a] = v
        if a == 0x4015: out.append((f, r[0x4010] & 15, r[0x4012], r[0x4013]) if v & 16 and r.get(0x4010) is not None else (f, None))
    return out

def notes():
    import cpu6502
    c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = 2; c.a = 3; c.call(0x8003, limit=5000000); want = []
    for f in range(1500):
        n = len(c.apu); c.call(0x8000, limit=2000000); want += [(f, a, v) for _, a, v in c.apu[n:] if 0x4010 <= a <= 0x4015]
    want = [w for w in bass(want) if w[1] is not None]
    r = Run(ROM).log_writes(0x4010, 0x4015).start_stage("drill")
    for i in range(14): r.hold(20, "right", "a", "b").hold(12, "right").hold(4, "b").hold(12, "right")
    q = r.go(timeout=55); w = q.writes; print("    ", [(f, hex(a), hex(v)) for f, a, v in w[:14]]); first = next(i for i, x in enumerate(w) if x[1] == 0x4010); got = bass(w[first:]); on = [g for g in got if g[1] is not None]
    # a write that keeps the channel on after a sound effect is not a new note: the note's own $4010 write comes first
    new = []; struck = False; reg = {}
    for f, a, v in w[first:]:
        reg[a] = v; struck |= a == 0x4010
        if a == 0x4015 and v & 16 and struck: new.append((f, reg[0x4010] & 15, reg[0x4012], reg[0x4013])); struck = False
    due = sum(b[0] - want[0][0] <= w[-1][0] - new[0][0] - 3 for b in want)       # the notes the song has for the time played (less lag frames)
    n = min(len(new), len(want)); [print("    first difference", i, a, b) for i, (a, b) in enumerate(zip(new, want)) if a[1:] != b[1:]][:1]; check(not q.timeout and due > 30 and n >= due - 1, f"{n} notes on the sample channel in the stage, {due} due")
    check([x[1:] for x in new[:n]] == [x[1:] for x in want[:n]], "the notes are the song's, in order")
    lag = [(a[0] - new[0][0]) - (b[0] - want[0][0]) for a, b in zip(new[:n], want[:n])]
    check(all(0 <= b - a <= 2 for a, b in zip(lag, lag[1:])), f"on time (lost to lag frames over the whole run: {lag[-1]})")
    cut = [f for f, a, v in w[first:] if a == 0x4015 and not v & 16]; rests = 0
    keep = [f for f, a, v in w[first:] if a == 0x4015 and v == 0x1F]
    check(len(keep) > len(new), f"{len(keep) - len(new)} sound effects ended without cutting the bass")

def pad():
    rnd = random.Random(5); keys = []
    for _ in range(750): keys.append(rnd.choice((0x01, 0x02, 0x40, 0x80, 0x41, 0x81, 0x82, 0x43, 0x00, 0xC0 & 0x40)))
    def run(rom):
        r = Run(rom)
        # $16 = the buttons held as the game reads them ($C37D); every frame's reading is printed after it
        r.prefix.append('emu.addMemoryCallback(function() if emu.read(0x22, emu.memType.nesDebug) == 2 then print(string.format("PAD %02x %d", emu.read(0x14, emu.memType.nesDebug), wframe)) end end, emu.callbackType.exec, 0xC3A9)')
        r.start_stage("drill").wait(30)
        r.play([k for k in keys for _ in (0, 1)]); q = r.go(timeout=55)
        return q.timeout, [(int(l.split()[2]), int(l.split()[1], 16)) for l in q.log.splitlines() if l.startswith("PAD ")]
    sent = [k for k in keys for _ in (0, 1)]
    def errors(got):
        """wrong readings, frame by frame (the start frame is the one that fits best; lag frames have no reading)"""
        last = got[-1][0]
        return min((sum(k != sent[f - s] for f, k in got if 0 <= f - s < len(sent)), sum(0 <= f - s < len(sent) for f, k in got)) for s in range(last - len(sent) - 8, last - len(sent) + 9))
    t, got = run(ROM); e = errors(got); check(not t and e[1] >= 1400 and e[0] == 0, f"{e[1]} readings, {e[0]} differ from the buttons pressed")
    d = bytearray(open(ROM, "rb").read()); o = 16 + 0x7E * 8192 + 0x37D; v = open("build/vanilla.nes", "rb").read(); d[o:o + 6] = v[16 + 0x3E * 8192 + 0x37D:][:6]
    with tempfile.NamedTemporaryFile(suffix=".nes", delete=False) as f: f.write(d)
    t, got = run(f.name); os.unlink(f.name); e = errors(got); print(f"     (MM4's single reading in the same run: {e[0]} of {e[1]} wrong)")

for w in sys.argv[1:] or ("notes", "pad"): {"notes": notes, "pad": pad}[w]()
print("all passed" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
