# Compare a reference recording of a song against its Organya score: align by
# onsets, then measure which score parts (and at which octave) are audible.
#   python3 tools/ref_analysis.py ref.wav score.org
import sys, os, wave, struct, math, cmath
sys.path.insert(0, os.path.dirname(__file__))
import music

def load_mono(path, target=12000):
    w = wave.open(path)
    ch, rate, n = w.getnchannels(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    vals = struct.unpack("<%dh" % (n * ch), raw)
    step = rate // target
    mono = [sum(vals[i * ch + c] for c in range(ch)) / (ch * 32768.0) for i in range(0, n, step)]
    return mono, rate / step

def fft(x):
    n = len(x)
    if n == 1: return x
    even, odd = fft(x[0::2]), fft(x[1::2])
    tw = [cmath.exp(-2j * math.pi * k / n) * odd[k] for k in range(n // 2)]
    return [even[k] + tw[k] for k in range(n // 2)] + [even[k] - tw[k] for k in range(n // 2)]

def spectrum(sig, rate, t, size=1024):
    i0 = int(t * rate)
    seg = sig[i0:i0 + size]
    if len(seg) < size: seg = seg + [0.0] * (size - len(seg))
    win = [seg[i] * (0.5 - 0.5 * math.cos(2 * math.pi * i / size)) for i in range(size)]
    return [abs(v) for v in fft(win)[:size // 2]], rate / size

def note_energy(spec, binhz, midi):
    f = 440 * 2 ** ((midi - 69) / 12)
    e = 0.0
    for h in (1, 2):
        b = f * h / binhz
        i = int(b)
        if i + 1 < len(spec): e += max(spec[i], spec[i + 1]) / h
    return e

if __name__ == "__main__":
    sig, rate = load_mono(sys.argv[1])
    org = music.read_org(sys.argv[2])
    step_s = org["wait"] / 1000.0
    dur = len(sig) / rate
    # onset envelope (10 ms frames)
    hop = int(rate * 0.01)
    env = [sum(abs(v) for v in sig[i:i + hop]) for i in range(0, len(sig) - hop, hop)]
    flux = [max(0.0, env[i] - env[i - 1]) for i in range(1, len(env))]
    kicks = [s for s, l, k, v in music.org_notes(org["tracks"][8]) if s < 400]
    best = None
    for tempo_scale in (1.0, 0.98, 1.02, 0.95, 1.05):
        for off in range(0, 300):                      # start offset 0-3 s
            sc = sum(flux[int(off + s * step_s * tempo_scale * 100)] for s in kicks
                     if off + s * step_s * tempo_scale * 100 < len(flux))
            if best is None or sc > best[0]:
                best = (sc, off / 100.0, tempo_scale)
    _, offset, ts = best
    st = step_s * ts
    print(f"reference: {dur:.1f} s; aligned: starts at {offset:.2f} s, step {st * 1000:.1f} ms "
          f"({60 / (st * 4):.1f} BPM; Organya {60 / (step_s * 4):.1f})")
    # per part: average presence of its notes at octave shifts -24..+24
    for tr, name in ((6, "lead"), (7, "lead echo"), (5, "strings"), (3, "chord top"), (4, "chord low"), (1, "bass")):
        notes = [n for n in music.org_notes(org["tracks"][tr]) if 128 <= n[0] < 384][::3][:40] or \
                [n for n in music.org_notes(org["tracks"][tr]) if n[0] < 384][::3][:40]
        res = {}
        for shift in (-24, -12, 0, 12, 24):
            hit = tot = 0.0
            for s, l, k, v in notes:
                t = offset + (s + min(l, 2) / 2) * st
                if t + 0.1 > dur: continue
                spec, binhz = spectrum(sig, rate, t)
                m = k + 24 + shift
                e = note_energy(spec, binhz, m)
                # compare with the energy of the neighbouring semitones (is this note really there?)
                ref = (note_energy(spec, binhz, m - 1) + note_energy(spec, binhz, m + 1)) / 2 + 1e-9
                hit += min(e / ref, 10); tot += 1
            res[shift] = hit / tot if tot else 0
        bestshift = max(res, key=res.get)
        print(f"  {name:10s}: strongest at octave shift {bestshift:+d} (salience {res[bestshift]:.2f}; "
              + ", ".join(f"{k:+d}:{v:.2f}" for k, v in res.items()) + ")")
