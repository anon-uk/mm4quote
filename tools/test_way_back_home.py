"""The credits' song (tools/way_back_home.py) on the built ROM, played by MM4's own driver on the CPU interpreter: storage,
every melody, chord and bass note of CSE2's Ending.org, the loop, and that the other songs' data did not move.
    python3 -I tools/test_way_back_home.py [--baseline build/base.nes]"""
import contextlib, importlib, io, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
import cpu6502, music, heard, way_back_home as W

ROM_PATH = 'build/mm4quote.nes'
fails = 0


def check(name, ok, detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + (f' ({detail})' if detail != '' else ''), flush=True)
    fails += not ok


org = music.read_org(W.ORG)
with contextlib.redirect_stdout(io.StringIO()): blobs, starts = W.pack_song(org)
rom = Path(ROM_PATH).read_bytes()[16:]
check('the source is the credits song: 96 steps of intro, loop to 1248', org['loop'] == (W.INTRO, W.END), org['loop'])
head = W.HEADER_BANK * 0x2000 + W.HEADER - 0xC000
check('track $13 header selects the four channels',
      rom[head:head + 9] == bytes([0] + [v for a in starts for v in (a >> 8, a & 255)]), rom[head:head + 9].hex())
check('channel data is where the generator put it',
      all(rom[W.BINS[i][0] * 0x2000 + W.BINS[i][1] - 0xA000 + off:][:len(b)] == bytes(b) for i, off, b in blobs))

N = W.parts(org)
n = W.END - W.INTRO
count = int((W.END + n) * W.FPS) + 12
frames, regs = heard.frames(ROM_PATH, W.TRACK, count)


def on(ch, s, l, k):
    """does channel ch play pitch k during the note (steps s..s+l)?"""
    a = round(s * W.FPS) + 1
    w = frames[a:a + max(2, round(l * W.FPS))]
    return sum(f[ch] is not None and abs(f[ch] - k) < .45 for f in w) >= min(3, max(1, len(w) // 2))


def apu(path, track, stage, count):
    """the APU writes of each frame"""
    os.environ['ROM'] = path
    importlib.reload(cpu6502)
    c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = stage
    c.a = track; c.call(0x8003, limit=5000000)
    out = []
    for _ in range(count):
        m = len(c.apu); c.call(0x8000, limit=2000000); out.append([w[1:] for w in c.apu[m:]])
    return out


def both(part):
    return list(part) + [(s + n, l, k) for s, l, k in part if s >= W.INTRO]


lost = [x for x in both(N[3]) if not on(0, *x)]
check(f'all {len(N[3])} melody notes on pulse 1, at source pitch, on both passes', not lost, (len(lost), lost[:5]))
bass = both(N[2])
lost = [x for x in bass if not on(2, *x)]
check(f'all {len(N[2])} bass notes on the triangle (an octave up), on both passes', not lost, (len(lost), lost[:5]))
A = W.arrangement(org)
for ch, name in enumerate(('p1', 'p2', 'tri')):
    ev = [(t / W.T, d / W.T, k) for t, d, k, st in A[name] if st not in ('tom',)]
    lost = [x for x in both(ev) if not on(ch, *x)]
    check(f'every arranged note of {name} sounds', not lost, (len(lost), lost[:5]))
# both chord voices are in the intro and bridge as written
for name, part, ch in (('upper chord voice', N[4], 0), ('lower chord voice', N[1], 1)):
    some = [x for x in part if x[0] < W.INTRO or 864 <= x[0] < 1008]
    lost = [x for x in some if not on(ch, *x)]
    check(f'{name} sounds in the intro and bridge', not lost, (len(lost), lost[:5]))

# the loop: the second pass is the first, the loop's length later
loop = round(n * W.FPS)
a = round(W.INTRO * W.FPS)
span = range(a + 8, int(W.END * W.FPS) - 8)
# the loop is not a whole number of frames, so a note may start a frame or two apart on the second pass
toms = [(int(t / W.T * W.FPS) - 2, int((t + d) / W.T * W.FPS) + 3) for t, d, k, st in W.arrangement(org)['tri'] if st == 'tom']
# (a tom's pitch falls every frame: left out, on the triangle only)
diff = [(f, q) for f in span for q in range(3) if frames[f][q] is not None and
        not (q == 2 and any(x <= f <= y for x, y in toms)) and
        all(frames[g][q] is None or abs(frames[g][q] - frames[f][q]) > .45 for g in range(f + loop - 2, f + loop + 3))]
check('second pass repeats the first', not diff, (len(diff), diff[:5]))
check('one pass of intro and loop is 87 s', abs(W.END * W.FPS / 60.0988 - 87.2) < 1, f'{W.END * W.FPS / 60.0988:.1f} s')
p = [r[14] & 15 for r, s in zip(regs, regs[1:]) if r[12] & 15]
check('drums play on the noise channel', len(p) > 1500 and len(set(p)) >= 4, (len(p), sorted(set(p))))
check('the song keeps off the sample channel, as the stock song does', all(f[3] is None for f in frames))

# nothing left over from a song cut off halfway
check('starting it twice gives the same output', apu(ROM_PATH, W.TRACK, 0, 900) == apu(ROM_PATH, W.TRACK, 0, 900))

if '--baseline' in sys.argv:
    old = sys.argv[sys.argv.index('--baseline') + 1]
    other = []
    for track, stage in ((0x01, 1), (0x03, 3), (0x05, 6), (0x08, 8), (0x09, 12), (0x11, 0), (0x11, 8), (0x16, 15), (0x0B, 0),
                         (0x0A, 0), (0x12, 0), (0x2A, 0)):
        x, y = (apu(r, track, stage, 900) for r in (old, ROM_PATH))
        if x != y: other.append((track, stage))
    check('the other songs sound exactly as before (900 frames each)', not other, other)

print('all passed' if not fails else f'{fails} FAILED', flush=True)
sys.exit(bool(fails))
