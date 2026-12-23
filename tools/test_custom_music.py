"""The sample channel and the three songs arranged from MIDI files, in the built ROM's own output (CPU level).
Always: the sample level byte, the table of songs with a sample part and their streams, the bass playing in every song
and again after its loop. With the source MIDIs (not committed) in MMZ3_BOSS_MID, STRAIGHT_AHEAD_MID and LAST_CAVE_MID:
every part of each song against tools/heard.py, note by note, in every section.
    MMZ3_BOSS_MID=... STRAIGHT_AHEAD_MID=... LAST_CAVE_MID=... python3 -I tools/test_custom_music.py"""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import dmc_bass, heard, last_cave, mmz3_boss, straight_ahead

ROM = "build/mm4quote.nes"
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail != "" else ""), flush=True)
    fails += not ok

rom = open(ROM, "rb").read()[16:]
b1e = rom[0x1E * 8192:0x1F * 8192]
# 2026-12-22: used before its define, the level assembled as 0: a click at every bass note
at = [m.start() for m in re.finditer(rb"\xA9(.)\x8D\x11\x40", b1e, re.S)]
check("the samples start from their resting level", at and all(b1e[i + 1] == dmc_bass.LEVEL for i in at), [hex(b1e[i + 1]) for i in at])

SONGS = {   # name: (tool, track, stage, frames a sixteenth, steps, parts, moved parts, sections, exceptions to 90%)
    "MMZ3 boss": (mmz3_boss, 0x11, 0, 6.0, "MMZ3_BOSS_MID", dict(bass="BASS", hits="HITS", gtr="GTR", stab="STAB", lead="LEAD"), None,
                  (0, 14, 72, 246, 310, 366, 502, 618), {"hits": 75}),        # the opening run has notes shorter than two frames
    "Straight Ahead": (straight_ahead, 0x08, 8, 6 * 256 / straight_ahead.TEMPO, "STRAIGHT_AHEAD_MID",
                       dict(gtr="GTR", brass="BRASS", charang="CHARANG", saw="SAW", bass="BASS", ebass="EBASS"), {"saw": 12},
                       (0, 128, 256, 384, 512, 640, 768), {}),
    "Last Cave": (last_cave, 0x09, 12, 6 * 256 / last_cave.TEMPO, "LAST_CAVE_MID",
                  dict(square="SQUARE", bass="BASS", saw="SAW", lead="LEAD", ctrlow="CTR_LOW", ctr="CTR"), None,
                  (0, 128, 256, 384, 512, 640, 768), {})}

for name, (tool, track, stage, step, env, parts, shift, cuts, below) in SONGS.items():
    steps = cuts[-1]; n = int(steps * step * 1.5)
    out, regs = heard.frames(ROM, track, n, stage)
    on = [f[3] is not None for f in out]; end = round(steps * step)
    for what, a, b in (("the song", 0, end), ("after its loop", end, n)):
        x = 100 * sum(on[a:b]) // (b - a); check(f"{name}: a bass on the sample channel, {what}", x >= 40, f"{x}% of frames")
    mid = os.environ.get(env)
    if not mid or not os.path.exists(mid): print(f"SKIP {name}: note by note against the source (set {env})"); continue
    N, _ = tool.midi_notes(mid)
    P = {k: [x[:3] for x in N[getattr(tool, v)] if x[0] < steps] for k, v in parts.items()}
    sec = tuple((f"{a}-{b}", a, b) for a, b in zip(cuts, cuts[1:]))
    lost = heard.heard(ROM, track, stage, P, step, 1, sec, shift, show=0, join=True)
    miss = collections.Counter(x[1] for x in lost)
    for k, p in P.items():
        got = 100 * (1 - miss[k] / len(p)); check(f"{name}: {k} heard", got >= below.get(k, 97 if k == "bass" else 88), f"{got:.0f}% of {len(p)} notes")
print("all passed" if not fails else f"{fails} FAILED", flush=True)
sys.exit(bool(fails))
